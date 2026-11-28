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
                test -n "$API_USERNAME" && echo "Username is available"
                test -n "$API_PASSWORD" && echo "Password is available"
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
