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
                sh 'echo "Simulatie: Build breekt hier af met een opzettelijke fout!" && exit 1'
                dir('src/Rise.Server') {
                    sh 'dotnet restore'
                    sh 'dotnet format --no-restore --verify-no-changes || true'
                }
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
            script {
                def consoleUrl = "${env.BUILD_URL}console"
                def payload = groovy.json.JsonOutput.toJson([
                    embeds: [[
                        title: "✅ Build & Deploy Geslaagd",
                        url: consoleUrl,
                        description: "**Job:** ${env.JOB_NAME} (#${env.BUILD_NUMBER})\n**Branch:** ${env.DEV_BRANCH}\n**Status:** SUCCESS\n\n🔍 **[Bekijk volledige console output](${consoleUrl})**",
                        color: 3066993
                    ]]
                ])
                writeFile file: 'discord_payload.json', text: payload
                withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                    sh 'curl -s -H "Content-Type: application/json" -X POST -d @discord_payload.json $DISCORD_WEBHOOK'
                }
            }
        }
        failure {
            script {
                def consoleUrl = "${env.BUILD_URL}console"
                def logLines = currentBuild.rawBuild.getLog(15).join('\n')
                if (logLines.length() > 800) {
                    logLines = "...\n" + logLines.substring(logLines.length() - 800)
                }

                def payload = groovy.json.JsonOutput.toJson([
                    embeds: [[
                        title: "❌ Build of Deploy Gefaald",
                        url: consoleUrl,
                        description: "**Job:** ${env.JOB_NAME} (#${env.BUILD_NUMBER})\n**Branch:** ${env.DEV_BRANCH}\n**Status:** FAILURE\n\n🔍 **[Klik hier om direct naar de console output te gaan](${consoleUrl})**\n\n**Laatste logregels:**\n```text\n${logLines}\n```",
                        color: 15158332
                    ]]
                ])
                writeFile file: 'discord_payload.json', text: payload
                withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                    sh 'curl -s -H "Content-Type: application/json" -X POST -d @discord_payload.json $DISCORD_WEBHOOK'
                }
            }
        }
    }
}
