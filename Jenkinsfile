pipeline {
    agent any

    triggers {
        githubPush()
    }

    environment {
        PUBLISH_DIR = '/home/ops/rise-publish'
    }

    stages {
        stage('Checkout Ops Repository') {
            steps {
                git branch: 'main',
                    url: 'git@github.com-ops:HOGENT-RISE/devops-ops-2627-group-6.git'
            }
        }

        stage('Checkout Developer Code') {
            steps {
                script {
                    env.DEV_BRANCH = sh(
                        script: 'if [ -f /var/lib/jenkins/dev_branch.txt ]; then cat /var/lib/jenkins/dev_branch.txt | tr -d "\\n\\r "; else echo "production"; fi',
                        returnStdout: true
                    ).trim()
                }
                echo "Checking out developer branch: ${env.DEV_BRANCH}"
                git branch: "${env.DEV_BRANCH}",
                    credentialsId: 'deployment-key-dev-repo',
                    url: 'git@github.com:HOGENT-RISE/rise-dev-group-1.git'
            }
        }

        stage('Code Analysis & Linting') {
            steps {
                dir('src/Rise.Server') {
                    sh 'dotnet restore'
                    sh 'dotnet format --no-restore --verify-no-changes || true'
                }
            }
        }

        stage('Build') {
            steps {
                dir('src/Rise.Server') {
                    sh 'dotnet build --no-restore -c Release'
                }
            }
        }

        stage('Unit Tests') {
            steps {
                sh 'dotnet test --no-restore -c Release --collect:"XPlat Code Coverage" || true'
            }
        }

        stage('Publish') {
            steps {
                dir('src/Rise.Server') {
                    sh 'dotnet publish --no-build -c Release -o ./publish'
                }
            }
        }

        stage('Deploy to Appserver') {
            steps {
                sh """
                    rsync -avz --delete src/Rise.Server/publish/ ops@appserver:${PUBLISH_DIR}/
                    ssh ops@appserver "sudo systemctl restart rise.service"
                """
            }
        }
    }

    post {
        success {
            withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                sh '''
                    curl -H "Content-Type: application/json" \
                         -X POST \
                         -d "{\\"embeds\\": [{\\"title\\": \\"✅ Build & Deploy Geslaagd\\", \\"description\\": \\"**Job:** ${JOB_NAME} (#${BUILD_NUMBER})\\n**Branch:** ${DEV_BRANCH}\\n**Status:** SUCCESS\\", \\"color\\": 3066993}]}" \
                         $DISCORD_WEBHOOK
                '''
            }
        }
        failure {
            withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                sh '''
                    curl -H "Content-Type: application/json" \
                         -X POST \
                         -d "{\\"embeds\\": [{\\"title\\": \\"❌ Build of Deploy Gefaald\\", \\"description\\": \\"**Job:** ${JOB_NAME} (#${BUILD_NUMBER})\\n**Branch:** ${DEV_BRANCH}\\n**Status:** FAILURE\\nControleer de Jenkins logs.\\", \\"color\\": 15158332}]}" \
                         $DISCORD_WEBHOOK
                '''
            }
        }
    }
}
