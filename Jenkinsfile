pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout(false)
    }

    triggers {
        pollSCM('H/2 * * * *')
        cron('H 2 * * *')
    }

    parameters {
        string(name: 'REGISTRY', defaultValue: 'registry.example.invalid/idea-validator', description: 'Registry/repository prefix supplied by the Jenkins job')
        choice(name: 'DEPLOY_ENV', choices: ['none', 'staging'], description: 'Deploy only when the staging cluster is explicitly selected')
        booleanParam(name: 'PUSH_IMAGES', defaultValue: false, description: 'Push images using the configured Jenkins registry credential')
        booleanParam(name: 'EXERCISE_ROLLBACK', defaultValue: false, description: 'Run the controlled bad-rollout, undo and smoke evidence exercise in staging')
        booleanParam(name: 'OBSERVE_HPA', defaultValue: false, description: 'Poll HPA status and archive bounded scaling evidence in staging')
        booleanParam(name: 'RUN_EVALUATION', defaultValue: false, description: 'Run the nightly corpus evaluation on demand as well as on timer builds')
        string(name: 'CORPUS_SNAPSHOT', defaultValue: 'data/local/corpus/cards.jsonl', description: 'Persisted public corpus on the Jenkins agent; required for evaluation builds')
        choice(name: 'FAILURE_MODE', choices: ['none', 'scan', 'deploy', 'smoke'], description: 'Controlled failure exercise; non-none modes must be used only for gate verification')
    }

    environment {
        SERVICES = 'gateway profile collection retrieval guardrails agents orchestration scoring verdict agentops'
        DEPLOYMENTS = 'gateway profile collection retrieval guardrails agents orchestration scoring verdict agentops tool-gateway'
    }

    stages {
        stage('Prepare') {
            steps {
                dir('ci-artifacts') {
                    deleteDir()
                }
                script {
                    sh 'mkdir -p ci-artifacts'
                    env.DEPLOYMENT_STARTED = 'false'
                    def commitSha = sh(
                        script: 'git rev-parse --verify HEAD',
                        returnStdout: true
                    ).trim()
                    if (!(commitSha ==~ /[0-9a-f]{40}/)) {
                        error('Jenkins requires a full commit SHA for image tags')
                    }
                    env.IMAGE_TAG = commitSha
                    writeFile file: 'ci-artifacts/commit-sha.txt', text: "${commitSha}\n"
                    if (params.DEPLOY_ENV == 'staging' && !params.PUSH_IMAGES) {
                        error('Staging requires publication of the scanned commit images.')
                    }
                    if (params.DEPLOY_ENV == 'staging') {
                        sh ': "${IV_STAGING_CONTEXT:?Configure the explicit staging context}"; : "${IV_STAGING_SMOKE_NICHE:?Configure a corpus-backed niche}"'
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

        stage('Nightly evaluation') {
            when {
                anyOf {
                    triggeredBy 'TimerTrigger'
                    expression { return params.RUN_EVALUATION }
                }
            }
            steps {
                sh 'python -m scripts.audit_corpus "$CORPUS_SNAPSHOT" --manifest "${CORPUS_SNAPSHOT%.jsonl}.manifest.json" --report ci-artifacts/nightly-corpus-audit.json'
                sh 'python -m scripts.evaluate_retrieval --input "${CORPUS_SNAPSHOT}" --report ci-artifacts/nightly-retrieval.json'
                sh 'python scripts/verify_scheduled_evaluation.py > ci-artifacts/nightly-schedule-contract.json'
                sh 'python -m pytest -q --junitxml=ci-artifacts/nightly-tests.xml'
            }
        }

        stage('Build') {
            steps {
                sh '''
                    set -eu
                    for service in ${SERVICES}; do
                      docker build --build-arg SECURITY_REFRESH="$BUILD_TAG" --file "services/${service}/Dockerfile" \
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
                        --format json --output "ci-artifacts/trivy-${service}.json" \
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
                          report="ci-artifacts/registry-push-${service}.log"
                          if ! docker push "${REGISTRY}/${service}:${IMAGE_TAG}" > "$report" 2>&1; then
                            cat "$report"
                            exit 1
                          fi
                          cat "$report"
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
                    python -m scripts.render_staging_release --registry "$REGISTRY" --commit "$IMAGE_TAG" --suspend-schedules --output "staging-release/$BUILD_NUMBER"
                '''
                script {
                    env.DEPLOYMENT_STARTED = 'true'
                }
                sh '''
                    set -eu
                    mode=none
                    if [ "$FAILURE_MODE" = deploy ] || [ "$FAILURE_MODE" = smoke ]; then
                      mode="$FAILURE_MODE"
                    fi
                    python -m scripts.deploy_staging_release --context "$IV_STAGING_CONTEXT" \
                      --release "staging-release/$BUILD_NUMBER" --niche "$IV_STAGING_SMOKE_NICHE" \
                      --state ".staging-state/$BUILD_NUMBER.json" --failure-mode "$mode" \
                      --corpus "$CORPUS_SNAPSHOT"
                '''
                sh '''
                    set -eu
                    set --
                    for deployment in ${DEPLOYMENTS}; do
                      set -- "$@" --deployment "$deployment"
                    done
                    python scripts/verify_network_policy.py --live --context "$IV_STAGING_CONTEXT" \
                      --output ci-artifacts/network-policy-live.json "$@"
                '''
            }
        }

        stage('Runtime verification') {
            when {
                expression { return params.DEPLOY_ENV == 'staging' }
            }
            steps {
                sh 'python scripts/verify_cluster.py --namespace idea-validator --context "$IV_STAGING_CONTEXT" > ci-artifacts/cluster-live.json'
                sh 'python scripts/verify_rollout_policy.py --live --namespace idea-validator --context "$IV_STAGING_CONTEXT" --output ci-artifacts/rollout-live.json'
                sh '''
                    set -eu
                    for deployment in ${DEPLOYMENTS}; do
                      image_service="$deployment"
                      if [ "$deployment" = tool-gateway ]; then image_service=collection; fi
                      expected="${REGISTRY}/${image_service}:${IMAGE_TAG}"
                      actual=$(kubectl --context "$IV_STAGING_CONTEXT" -n idea-validator \
                        get "deployment/$deployment" -o 'jsonpath={.spec.template.spec.containers[0].image}')
                      printf '%s\t%s\t%s\n' "$deployment" "$expected" "$actual"
                      test "$actual" = "$expected"
                    done > ci-artifacts/staging-deployment-images.tsv
                    kubectl --context "$IV_STAGING_CONTEXT" -n idea-validator get pods \
                      -o 'custom-columns=NAME:.metadata.name,READY:.status.containerStatuses[*].ready,IMAGE:.status.containerStatuses[*].image,IMAGEID:.status.containerStatuses[*].imageID' \
                      > ci-artifacts/staging-pod-image-digests.txt
                '''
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
                sh 'python scripts/verify_rollout_policy.py --live --exercise-rollback --namespace idea-validator --context "$IV_STAGING_CONTEXT" --output ci-artifacts/rollback-live.json'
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
                sh 'python scripts/verify_rollout_policy.py --live --observe-hpa --load-hpa --require-hpa-scale-out --hpa-observation-seconds 180 --namespace idea-validator --context "$IV_STAGING_CONTEXT" --output ci-artifacts/hpa-live.json'
            }
        }

        stage('Smoke') {
            when {
                expression { return params.DEPLOY_ENV == 'staging' }
            }
            steps {
                sh '''
                    set -eu
                    kubectl --context "$IV_STAGING_CONTEXT" -n idea-validator exec deployment/gateway -- python -c 'import urllib.request; urllib.request.urlopen("http://gateway:8000/health", timeout=10).read()'
                '''
            }
        }

        stage('Activate schedules') {
            when {
                expression { return params.DEPLOY_ENV == 'staging' }
            }
            steps {
                sh 'python -m scripts.deploy_staging_release --context "$IV_STAGING_CONTEXT" --activate-schedules --state ".staging-state/$BUILD_NUMBER.json"'
            }
        }
    }

    post {
        failure {
            script {
                if (params.DEPLOY_ENV == 'staging' && env.DEPLOYMENT_STARTED == 'true') {
                    sh '''
                        set -eu
                        if [ -f ".staging-state/$BUILD_NUMBER.json" ]; then
                          python -m scripts.deploy_staging_release --context "$IV_STAGING_CONTEXT" \
                            --rollback --state ".staging-state/$BUILD_NUMBER.json"
                        fi
                    '''
                }
            }
        }
        always {
            archiveArtifacts artifacts: 'ci-artifacts/**', allowEmptyArchive: true, fingerprint: true
        }
    }
}
