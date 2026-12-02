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
    }

    environment {
        SERVICES = 'gateway profile collection retrieval guardrails agents orchestration scoring verdict agentops'
    }

    stages {
        stage('Prepare') {
            steps {
                script {
                    env.IMAGE_TAG = sh(script: 'git rev-parse HEAD', returnStdout: true).trim()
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
                sh 'python -m pytest -q'
                sh 'npm ci'
                sh 'npm run check:web'
                sh 'npm audit --audit-level=low'
                sh 'python -m scripts.evaluate_retrieval'
                sh 'python scripts/verify_delivery.py'
                sh 'python scripts/verify_network_policy.py'
                sh 'python scripts/verify_rollout_policy.py'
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
                    : "${IV_STAGING_CONTEXT:?Configure the staging context on the Jenkins agent}"
                    : "${IV_STAGING_SMOKE_NICHE:?Configure a niche covered by the staging corpus}"
                    python -m scripts.render_staging_release --registry "$REGISTRY" --commit "$IMAGE_TAG" --output staging-release
                    python -m scripts.deploy_staging_release --context "$IV_STAGING_CONTEXT" --release staging-release --niche "$IV_STAGING_SMOKE_NICHE"
                '''
            }
        }

        stage('Nightly evaluation') {
            when {
                triggeredBy 'TimerTrigger'
            }
            steps {
                sh 'python -m scripts.evaluate_retrieval --report "nightly-results/$BUILD_NUMBER/retrieval.json"'
                sh 'python -m pytest -q --junitxml="nightly-results/$BUILD_NUMBER/pytest.xml"'
            }
            post {
                always {
                    archiveArtifacts artifacts: "nightly-results/${env.BUILD_NUMBER}/*", allowEmptyArchive: true
                }
            }
        }
    }

}
