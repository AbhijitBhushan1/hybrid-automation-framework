
    pipeline {

        agent any
        parameters {
        choice(
            name: 'ENV',
            choices: ['AUTO', 'qa', 'staging', 'prod'],
            description: 'Target environment'
        )

        choice(
            name: 'TEST_TYPE',
            choices: ['AUTO', 'smoke', 'regression', 'release-verification'],
            description: 'Test suite to execute'
        )
    }

        stages {

            stage('Checkout') {
                steps {
                    echo 'Repository checkout successful'
                }
            }

            stage('Pipeline Verification') {
                steps {
                    echo 'Jenkins pipeline is running successfully'
                }
            }

            stage('Resolve Pipeline Strategy') {
        steps {
            script {
                def branch = env.BRANCH_NAME
                def effectiveEnv = 'qa'
                def effectiveTestType = 'smoke'

                if (branch == 'main') {
                    effectiveEnv = 'staging'
                    effectiveTestType = 'release-verification'
                } else if (branch.startsWith('release/')) {
                    effectiveEnv = 'staging'
                    effectiveTestType = 'regression'
                } else if (branch == 'develop') {
                    effectiveEnv = 'qa'
                    effectiveTestType = 'smoke'
                }

                if (params.ENV != 'AUTO') {
                    effectiveEnv = params.ENV
                }

                if (params.TEST_TYPE != 'AUTO') {
                    effectiveTestType = params.TEST_TYPE
                }

                env.EFFECTIVE_ENV = effectiveEnv
                env.EFFECTIVE_TEST_TYPE = effectiveTestType

                echo "Branch: ${branch}"
                echo "Environment: ${env.EFFECTIVE_ENV}"
                echo "Test Type: ${env.EFFECTIVE_TEST_TYPE}"
            }
        }
    }

            stage('Docker Environment Check') {
                steps {
                    sh 'docker version'
                }
            }

            stage('Build Image') {
                steps {
                    sh 'docker build -t automation-image ./api-automation'
                }
            }
            stage('Tag image'){
                steps {
                    script{
                        env.DOCKERHUB_IMAGE='abhijitbhushan/hybrid-automation'
                        env.IMAGE_TAG=env.BUILD_NUMBER

                        sh'''
                        docker tag automation-image \
                        "${DOCKERHUB_IMAGE}:${IMAGE_TAG}"
                        '''
                        echo "Image tagged as: $DOCKERHUB_IMAGE:$IMAGE_TAG"
                    }
                }
            }
            stage('Push image to repo'){
                steps{
                    withCredentials([usernamePassword(
                        credentialsId:'dockerhub-credentials',
                        usernameVariable:'DOCKERHUB_USERNAME',
                        passwordVariable:'DOCKERHUB_TOKEN'
                    )]) {
                        sh '''
                        set +x
                        echo "$DOCKERHUB_TOKEN"|docker login \
                        -u "$DOCKERHUB_USERNAME" \
                        --password-stdin
                        docker push "$DOCKERHUB_IMAGE:$IMAGE_TAG"
                        docker logout
                        '''

                    }
                }
            }

            stage('Verify Credential') {
    steps {
        withCredentials([usernamePassword(
            credentialsId: 'demo-api-credentials',
            usernameVariable: 'API_USERNAME',
            passwordVariable: 'API_PASSWORD'
        )]) {
            sh '''
                docker run --rm \
                    -e API_USERNAME \
                    -e API_PASSWORD \
                    automation-image \
                    python -c "import os; assert os.getenv('API_USERNAME'); assert os.getenv('API_PASSWORD'); print('Credentials available inside Docker')"
            '''
        }
    }
}

            
    stage('Run API Tests') {
        steps {
            sh '''
                rm -rf "$WORKSPACE/allure-results"
                mkdir -p "$WORKSPACE/allure-results"

                CONTAINER_NAME="api-test-${BUILD_NUMBER}"

                # Select pytest suite
                case "$EFFECTIVE_TEST_TYPE" in
                    smoke)
                        PYTEST_MARKER="-m smoke"
                        ;;
                    regression)
                        PYTEST_MARKER="-m regression"
                        ;;
                    release-verification)
                        PYTEST_MARKER=""
                        ;;
                    *)
                        echo "Unsupported test type: $EFFECTIVE_TEST_TYPE"
                        exit 2
                        ;;
                esac

                # Ensure cleanup even if the shell exits unexpectedly
                trap 'docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true' EXIT

                # Create test container
                docker create \
                    --name "$CONTAINER_NAME" \
                    -e EFFECTIVE_ENV \
                    automation-image \
                    python -m pytest \
                    --env "$EFFECTIVE_ENV" \
                    $PYTEST_MARKER \
                    --ignore=test_kafka_consumer_integration.py \
                    --alluredir=/allure-results

                set +e

                # Run tests and capture the original pytest exit code
                docker start -a "$CONTAINER_NAME"
                TEST_EXIT_CODE=$?

                # Copy Allure results even when tests fail
                docker cp \
                    "$CONTAINER_NAME:/allure-results/." \
                    "$WORKSPACE/allure-results/"
                COPY_EXIT_CODE=$?

                # Explicit cleanup
                docker rm -f "$CONTAINER_NAME"
                CLEANUP_EXIT_CODE=$?

                # Disable the EXIT trap after explicit cleanup
                trap - EXIT

                set -e

                # Preserve test failure as the primary failure
                if [ "$TEST_EXIT_CODE" -ne 0 ]; then
                    exit "$TEST_EXIT_CODE"
                fi

                if [ "$COPY_EXIT_CODE" -ne 0 ]; then
                    exit "$COPY_EXIT_CODE"
                fi

                if [ "$CLEANUP_EXIT_CODE" -ne 0 ]; then
                    exit "$CLEANUP_EXIT_CODE"
                fi
            '''
        }
    }
        }


    post {
        always {
            sh 'mkdir -p /var/jenkins_home/allure-history/hybrid-framework-job'

            allure(
                allureVersion: 'allure-report',
                results: [[path: 'allure-results']],
                configPath: 'allurerc.json'
            )
            archiveArtifacts(
                artifacts: 'allure-results/**',
                allowEmptyArchive: true,
                fingerprint: true
            )
        }
    }
    }
