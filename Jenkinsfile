pipeline {
    agent any
    stages {
        stage('Checkout Developer Code') {
            steps {
                git branch: 'production', 
                    credentialsId: 'deployment-key-dev-repo', 
                    url: 'git@github.com:HOGENT-RISE/rise-dev-group-1.git'
            }
        }
        stage('Build') {
            steps {
                dir('src/Rise.Server') {
                    sh 'dotnet restore'
                    sh 'dotnet build --no-restore'
                }
            }
        }
    }
}
