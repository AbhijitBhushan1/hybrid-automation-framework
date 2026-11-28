pipeline {

    agent any

    stages{
        stage('checkout'){
            steps {
                echo 'Repository checkout successful'
            }
        }
        stage('Pipeline Verification'){
            steps{
                 echo 'Jenkins pipeline is running successfully'
            }
        }
        stage('Docker Environment Check'){
            steps{
                sh 'docker version'
            }
        }

        stage('Build Image'){
            steps{
                sh 'docker build -t automation-image ./api-automation'
            }
        }
        stage('verify credential'){
            steps{
                withCredentials([usernamePassword(
                    credentialsId:'demo-api-credentials',
                    usernameVariable: 'API_USERNAME',
                    passwordVariable: 'API_PASSWORD'
                )]){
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
        stage('Run Api Test'){
            steps{
                sh 'docker run --rm automation-image python -m pytest --ignore=tests/api/test_kafka_consumer_integration.py'
            }
        }
    }
}
