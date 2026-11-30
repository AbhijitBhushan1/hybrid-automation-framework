
pipeline {

    agent any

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

                    docker create \
                        --name "$CONTAINER_NAME" \
                        automation-image \
                        python -m pytest --ignore=test_create_user_api_publishes_kafka_event\
                        --alluredir=/allure-results 

                    set +e

                    docker start -a "$CONTAINER_NAME"
                    TEST_EXIT_CODE=$?

                    mkdir -p "$WORKSPACE/allure-results"

                    docker cp \
                        "$CONTAINER_NAME:/allure-results/." \
                        "$WORKSPACE/allure-results/"

                    COPY_EXIT_CODE=$?

                    docker rm -f "$CONTAINER_NAME"

                    if [ "$TEST_EXIT_CODE" -ne 0 ]; then
                        exit "$TEST_EXIT_CODE"
                    fi

                    if [ "$COPY_EXIT_CODE" -ne 0 ]; then
                        exit "$COPY_EXIT_CODE"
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
