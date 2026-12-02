
pipeline {
    agent any

    environment {
        KUBECONFIG = '/var/jenkins_home/kubeconfig'
        DOCKERHUB_IMAGE = 'abhijitbhushan/hybrid-automation'
        ALLURE_READER_POD = 'allure-reader'
    }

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
                checkout scm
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
                    def branch = env.BRANCH_NAME ?: env.GIT_BRANCH ?: 'develop'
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
            environment {
                DOCKER_BUILDKIT = '1'
            }
            steps {
                sh '''
                    docker build \\
                        -t automation-image \\
                        ./api-automation
                '''
            }
        }

        stage('Tag Image') {
            steps {
                script {
                    env.IMAGE_TAG = env.BUILD_NUMBER

                    sh '''
                        docker tag automation-image \
                            "${DOCKERHUB_IMAGE}:${IMAGE_TAG}"
                    '''

                    echo "Image tagged: ${DOCKERHUB_IMAGE}:${IMAGE_TAG}"
                }
            }
        }

        stage('Push Image to Docker Hub') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-credentials',
                        usernameVariable: 'DOCKERHUB_USERNAME',
                        passwordVariable: 'DOCKERHUB_TOKEN'
                    )
                ]) {
                    sh '''
                        set +x

                        echo "$DOCKERHUB_TOKEN" | docker login \
                            -u "$DOCKERHUB_USERNAME" \
                            --password-stdin

                        docker push "${DOCKERHUB_IMAGE}:${IMAGE_TAG}"

                        docker logout
                    '''
                }
            }
        }

        stage('Create Kubernetes API Secret') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'demo-api-credentials',
                        usernameVariable: 'API_USERNAME',
                        passwordVariable: 'API_PASSWORD'
                    )
                ]) {
                    sh '''
                        set +x

                        kubectl create secret generic demo-api-credentials \
                            --from-literal=API_USERNAME="$API_USERNAME" \
                            --from-literal=API_PASSWORD="$API_PASSWORD" \
                            --dry-run=client \
                            -o yaml |
                        kubectl apply -f -
                    '''
                }
            }
        }

        stage('Prepare Kubernetes Job') {
            steps {
                script {
                    env.K8S_JOB = "qa-smoke-tests-${env.BUILD_NUMBER}"
                }

                sh '''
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

                    echo "Cleaning previous Allure results"

                    kubectl wait \
                        --for=condition=Ready \
                        "pod/$ALLURE_READER_POD" \
                        --timeout=120s

                    kubectl exec "$ALLURE_READER_POD" -- \
                        sh -c 'rm -rf /allure-results/*'

                    echo "Rendering Kubernetes Job manifest"

                    sed \
                        -e "s|\\\${BUILD_NUMBER}|${BUILD_NUMBER}|g" \
                        -e "s|\\\${IMAGE_TAG}|${IMAGE_TAG}|g" \
                        -e "s|\\\${EFFECTIVE_ENV}|${EFFECTIVE_ENV}|g" \
                        -e "s|\\\${PYTEST_MARKER}|${PYTEST_MARKER}|g" \
                        infrastructure/kubernetes/test-job.yaml \
                        > test-job-rendered.yaml

                    echo "Applying Job: $K8S_JOB"

                    kubectl apply -f test-job-rendered.yaml
                '''
            }
        }

        stage('Verify Kubernetes Image Pull') {
            steps {
                sh '''
                    echo "Waiting for Kubernetes to pull Docker Hub image"

                    for i in $(seq 1 60); do
                        POD_NAME=$(kubectl get pods \
                            -l job-name="$K8S_JOB" \
                            -o jsonpath='{.items[0].metadata.name}' \
                            2>/dev/null)

                        if [ -n "$POD_NAME" ]; then
                            IMAGE_ID=$(kubectl get pod "$POD_NAME" \
                                -o jsonpath='{.status.containerStatuses[0].imageID}' \
                                2>/dev/null)

                            if [ -n "$IMAGE_ID" ]; then
                                echo "Image pulled successfully"
                                echo "Image ID: $IMAGE_ID"
                                exit 0
                            fi

                            REASON=$(kubectl get pod "$POD_NAME" \
                                -o jsonpath='{.status.containerStatuses[0].state.waiting.reason}' \
                                2>/dev/null)

                            if [ "$REASON" = "ErrImagePull" ] || \
                               [ "$REASON" = "ImagePullBackOff" ]; then
                                kubectl describe pod "$POD_NAME"
                                exit 1
                            fi
                        fi

                        sleep 3
                    done

                    echo "Image pull verification timed out"

                    kubectl get pods -l job-name="$K8S_JOB"

                    if [ -n "$POD_NAME" ]; then
                        kubectl describe pod "$POD_NAME"
                    fi

                    exit 1
                '''
            }
        }

        stage('Verify Kubernetes Pod Running') {
            steps {
                sh '''
                    POD_NAME=$(kubectl get pods \
                        -l job-name="$K8S_JOB" \
                        -o jsonpath='{.items[0].metadata.name}')

                    echo "Kubernetes Pod: $POD_NAME"

                    kubectl wait \
                        --for=condition=Ready \
                        "pod/$POD_NAME" \
                        --timeout=180s

                    kubectl get pod "$POD_NAME" -o wide
                '''
            }
        }

        stage('Execute API Tests in Kubernetes') {
            steps {
                sh '''
                    set +e

                    kubectl wait \
                        --for=condition=complete \
                        "job/$K8S_JOB" \
                        --timeout=20m

                    JOB_EXIT_CODE=$?

                    echo "Kubernetes test logs"

                    kubectl logs \
                        "job/$K8S_JOB" \
                        --all-containers=true

                    if [ "$JOB_EXIT_CODE" -ne 0 ]; then
                        echo "Kubernetes test Job failed"

                        kubectl describe job "$K8S_JOB"
                        kubectl get pods -l job-name="$K8S_JOB"

                        exit "$JOB_EXIT_CODE"
                    fi

                    echo "Kubernetes test Job completed successfully"
                '''
            }
        }
    }

    post {
        always {
            script {
                sh '''
                    mkdir -p "$WORKSPACE/allure-results"

                    echo "Collecting Allure results from Kubernetes PVC"

                    kubectl wait \
                        --for=condition=Ready \
                        "pod/$ALLURE_READER_POD" \
                        --timeout=120s \
                        || echo "Warning: Reader Pod is not Ready"

                    kubectl cp \
                        "default/$ALLURE_READER_POD:/allure-results/." \
                        "$WORKSPACE/allure-results/" \
                        || echo "Warning: Allure result copy failed"
                '''

                if (fileExists('allure-results')) {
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
    }
}
