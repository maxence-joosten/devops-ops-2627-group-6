pipeline {
    agent any
    stages {
        stage('Checkout Ops Repository') {
            steps {
                git branch: 'main', 
                    url: 'git@github.com-ops:HOGENT-RISE/devops-ops-2627-group-6.git'
            }
        }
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
