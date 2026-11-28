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

    }
}