pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout(false)
    }

    triggers {
        cron('H 2 * * *')
    }

    parameters {
        string(name: 'REGISTRY', defaultValue: 'registry.example.invalid/idea-validator', description: 'Registry/repository prefix supplied by the Jenkins job')
        choice(name: 'DEPLOY_ENV', choices: ['none', 'staging'], description: 'Deploy only when the staging cluster is explicitly selected')
        booleanParam(name: 'PUSH_IMAGES', defaultValue: false, description: 'Push images using the configured Jenkins registry credential')
        booleanParam(name: 'EXERCISE_ROLLBACK', defaultValue: false, description: 'Run the controlled bad-rollout, undo and smoke evidence exercise in staging')
        booleanParam(name: 'OBSERVE_HPA', defaultValue: false, description: 'Poll HPA status and archive bounded scaling evidence in staging')
        choice(name: 'FAILURE_MODE', choices: ['none', 'scan', 'deploy', 'smoke'], description: 'Controlled failure exercise; non-none modes must be used only for gate verification')
    }

    environment {
        SERVICES = 'gateway profile collection retrieval guardrails agents orchestration scoring verdict agentops'
        DEPLOYMENTS = 'gateway profile collection retrieval guardrails agents orchestration scoring verdict agentops tool-gateway'
        CORPUS_SNAPSHOT = 'data/local/corpus/cards.jsonl'
        IMAGE_TAG = ''
        DEPLOYMENT_STARTED = 'false'
    }

    stages {
        stage('Prepare') {
            steps {
                script {
                    sh 'mkdir -p ci-artifacts'
                    env.IMAGE_TAG = sh(
                        script: 'git rev-parse --verify HEAD',
                        returnStdout: true
                    ).trim()
                    if (!(env.IMAGE_TAG ==~ /[0-9a-f]{40}/)) {
                        error('Jenkins requires a full commit SHA for image tags')
                    }
                    writeFile file: 'ci-artifacts/commit-sha.txt', text: "${env.IMAGE_TAG}\n"
                    if (params.DEPLOY_ENV == 'staging' && !params.PUSH_IMAGES) {
                        error('Staging requires publication of the scanned commit images.')
                    }
                }
            }
        }

        stage('Validate') {
            steps {
                sh 'python -m ruff check .'
                sh 'python -m mypy schemas services scripts'
                sh 'python -m pytest -q --junitxml=ci-artifacts/python-tests.xml'
                sh 'python -m pytest -q tests/verdict --junitxml=ci-artifacts/verdict-tests.xml'
                sh 'python -m scripts.evaluate_retrieval --report ci-artifacts/retrieval.json'
                sh 'python scripts/verify_docker.py > ci-artifacts/docker-contract.json'
                sh 'python scripts/verify_delivery.py > ci-artifacts/delivery-contract.json'
                sh 'python scripts/verify_scheduled_evaluation.py > ci-artifacts/scheduled-evaluation-contract.json'
                sh 'python scripts/verify_network_policy.py > ci-artifacts/network-policy.json'
                sh 'python scripts/verify_rollout_policy.py > ci-artifacts/rollout-policy.json'
                sh 'npm ci'
                sh 'npm run check:web'
                sh 'npm audit --audit-level=low'
            }
        }

        stage('Build') {
            steps {
                sh '''
                    set -eu
                    for service in ${SERVICES}; do
                      docker build --file "services/${service}/Dockerfile" \
                        --tag "${REGISTRY}/${service}:${IMAGE_TAG}" .
                    done
                '''
            }
        }

        stage('Scan') {
            steps {
                sh '''
                    set -eu
                    command -v trivy
                    for service in ${SERVICES}; do
                      trivy image --ignore-unfixed --severity HIGH,CRITICAL \
                        --exit-code 1 "${REGISTRY}/${service}:${IMAGE_TAG}"
                    done
                '''
                script {
                    if (params.FAILURE_MODE == 'scan') {
                        error('Controlled scan failure: promotion must stop before registry push')
                    }
                }
            }
        }

        stage('Push') {
            when {
                expression { return params.PUSH_IMAGES }
            }
            steps {
                withCredentials([usernamePassword(credentialsId: 'idea-validator-registry', usernameVariable: 'REGISTRY_USER', passwordVariable: 'REGISTRY_PASSWORD')]) {
                    sh '''
                        set +x
                        set -eu
                        export DOCKER_CONFIG=$(mktemp -d)
                        trap 'docker logout "${REGISTRY%%/*}" >/dev/null 2>&1 || true; rm -rf -- "$DOCKER_CONFIG"' EXIT
                        printf '%s' "$REGISTRY_PASSWORD" | docker login "${REGISTRY%%/*}" --username "${REGISTRY_USER}" --password-stdin
                        for service in ${SERVICES}; do
                          docker push "${REGISTRY}/${service}:${IMAGE_TAG}"
                        done
                    '''
                }
            }
        }

        stage('Deploy and smoke') {
            when {
                expression { return params.DEPLOY_ENV == 'staging' }
            }
            steps {
                sh '''
                    set -eu
                    mkdir -p ci-artifacts
                    : > ci-artifacts/previous-revisions.tsv
                    kubectl_target() {
                      if [ -n "${IV_STAGING_CONTEXT:-}" ]; then
                        kubectl --context "$IV_STAGING_CONTEXT" "$@"
                      else
                        kubectl "$@"
                      fi
                    }
                    for service in ${DEPLOYMENTS}; do
                      revision=$(kubectl_target -n idea-validator get deployment/${service} \
                        -o 'jsonpath={.metadata.annotations.deployment\\.kubernetes\\.io/revision}' \
                        2>/dev/null || true)
                      printf '%s\t%s\n' "$service" "$revision" >> ci-artifacts/previous-revisions.tsv
                    done
                '''
                script {
                    env.DEPLOYMENT_STARTED = 'true'
                }
                sh '''
                    set -eu
                    if [ -n "${IV_STAGING_CONTEXT:-}" ]; then
                      : "${IV_STAGING_SMOKE_NICHE:?Configure a niche covered by the staging corpus}"
                      python -m scripts.render_staging_release --registry "$REGISTRY" --commit "$IMAGE_TAG" --output staging-release
                      python -m scripts.deploy_staging_release --context "$IV_STAGING_CONTEXT" --release staging-release --niche "$IV_STAGING_SMOKE_NICHE"
                    else
                      kubectl apply -f k8s/
                      for service in ${DEPLOYMENTS}; do
                        image_service=${service}
                        if [ "$service" = "tool-gateway" ]; then
                          image_service=collection
                        fi
                        kubectl -n idea-validator set image deployment/${service} \
                          ${service}=${REGISTRY}/${image_service}:${IMAGE_TAG}
                      done
                      kubectl -n idea-validator set image cronjob/collection-refresh \
                        collection-refresh=${REGISTRY}/collection:${IMAGE_TAG}
                      kubectl -n idea-validator set image cronjob/retrieval-evaluation \
                        retrieval-evaluation=${REGISTRY}/retrieval:${IMAGE_TAG}
                    fi
                '''
                script {
                    if (params.FAILURE_MODE == 'deploy') {
                        error('Controlled deployment failure: staging promotion must roll back')
                    }
                }
                sh '''
                    set -eu
                    kubectl_target() {
                      if [ -n "${IV_STAGING_CONTEXT:-}" ]; then
                        kubectl --context "$IV_STAGING_CONTEXT" "$@"
                      else
                        kubectl "$@"
                      fi
                    }
                    for service in ${DEPLOYMENTS}; do
                      kubectl_target -n idea-validator rollout status deployment/${service} --timeout=120s
                    done
                    python scripts/verify_network_policy.py --live \
                      --output ci-artifacts/network-policy-live.json
                '''
            }
        }

        stage('Runtime verification') {
            when {
                expression { return params.DEPLOY_ENV == 'staging' }
            }
            steps {
                sh 'python scripts/verify_cluster.py --namespace idea-validator > ci-artifacts/cluster-live.json'
                sh 'python scripts/verify_rollout_policy.py --live --namespace idea-validator --output ci-artifacts/rollout-live.json'
            }
        }

        stage('Rollback verification') {
            when {
                allOf {
                    expression { return params.DEPLOY_ENV == 'staging' }
                    expression { return params.EXERCISE_ROLLBACK }
                }
            }
            steps {
                sh 'python scripts/verify_rollout_policy.py --live --exercise-rollback --namespace idea-validator --output ci-artifacts/rollback-live.json'
            }
        }

        stage('HPA observation') {
            when {
                allOf {
                    expression { return params.DEPLOY_ENV == 'staging' }
                    expression { return params.OBSERVE_HPA }
                }
            }
            steps {
                sh 'python scripts/verify_rollout_policy.py --live --observe-hpa --hpa-observation-seconds 60 --namespace idea-validator --output ci-artifacts/hpa-live.json'
            }
        }

        stage('Smoke') {
            when {
                expression { return params.DEPLOY_ENV == 'staging' }
            }
            steps {
                sh '''
                    set -eu
                    if [ -n "${IV_STAGING_CONTEXT:-}" ]; then
                      kubectl --context "$IV_STAGING_CONTEXT" -n idea-validator run smoke --rm --restart=Never --image=curlimages/curl:8.11.1 -- curl --fail http://gateway:8000/health
                    else
                      kubectl -n idea-validator run smoke --rm --restart=Never --image=curlimages/curl:8.11.1 -- curl --fail http://gateway:8000/health
                    fi
                '''
                script {
                    if (params.FAILURE_MODE == 'smoke') {
                        error('Controlled smoke failure: staging promotion must roll back')
                    }
                }
            }
        }

        stage('Nightly evaluation') {
            when {
                triggeredBy 'TimerTrigger'
            }
            steps {
                sh 'python -m scripts.evaluate_retrieval --input "${CORPUS_SNAPSHOT}" --report ci-artifacts/nightly-retrieval.json'
                sh 'python scripts/verify_scheduled_evaluation.py > ci-artifacts/nightly-schedule-contract.json'
                sh 'python -m scripts.evaluate_retrieval --input "${CORPUS_SNAPSHOT}" --report "nightly-results/$BUILD_NUMBER/retrieval.json"'
                sh 'python -m pytest -q --junitxml="nightly-results/$BUILD_NUMBER/pytest.xml"'
            }
            post {
                always {
                    archiveArtifacts artifacts: "nightly-results/${env.BUILD_NUMBER}/*", allowEmptyArchive: true
                }
            }
        }
    }

    post {
        failure {
            script {
                if (params.DEPLOY_ENV == 'staging' && env.DEPLOYMENT_STARTED == 'true') {
                    sh '''
                        set -eu
                        kubectl_target() {
                          if [ -n "${IV_STAGING_CONTEXT:-}" ]; then
                            kubectl --context "$IV_STAGING_CONTEXT" "$@"
                          else
                            kubectl "$@"
                          fi
                        }
                        while IFS="\t" read -r service revision; do
                          if [ -n "$revision" ]; then
                            kubectl_target -n idea-validator rollout undo deployment/${service} --to-revision=${revision}
                            kubectl_target -n idea-validator rollout status deployment/${service} --timeout=120s
                          fi
                        done < ci-artifacts/previous-revisions.tsv
                    '''
                }
            }
        }
        always {
            archiveArtifacts artifacts: 'ci-artifacts/**', allowEmptyArchive: true, fingerprint: true
            sh 'docker image prune --force || true'
        }
    }
}
