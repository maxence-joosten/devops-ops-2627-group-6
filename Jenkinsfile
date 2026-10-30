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
                        script: 'if [ -f /var/lib/jenkins/dev_branch.txt ]; then cat /var/lib/jenkins/dev_branch.txt | tr -d "\\n\\r "; else echo "main"; fi',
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
                    python3 -c '
import json, os, urllib.request

console_url = f"{os.environ.get(\"BUILD_URL\", \"\")}console"
payload = {
    "embeds": [{
        "title": "✅ Build & Deploy Geslaagd",
        "url": console_url,
        "description": (
            f"**Job:** {os.environ.get(\"JOB_NAME\")} (#{os.environ.get(\"BUILD_NUMBER\")})\\n"
            f"**Branch:** {os.environ.get(\"DEV_BRANCH\")}\\n"
            f"**Status:** SUCCESS\\n\\n"
            f"🔍 **[Klik hier om naar de console output te gaan]({console_url})**"
        ),
        "color": 3066993
    }]
}

req = urllib.request.Request(
    os.environ["DISCORD_WEBHOOK"],
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json", "User-Agent": "Jenkins-CI"}
)
urllib.request.urlopen(req)
'
                '''
            }
        }
        failure {
            withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                sh '''
                    python3 -c '
import json, os, urllib.request

job_name = os.environ.get("JOB_NAME", "")
build_num = os.environ.get("BUILD_NUMBER", "")
console_url = f"{os.environ.get(\"BUILD_URL\", \"\")}console"
log_path = f"/var/lib/jenkins/jobs/{job_name}/builds/{build_num}/log"

log_snippet = "Geen log gevonden."
if os.path.exists(log_path):
    with open(log_path, "r", errors="replace") as f:
        lines = [line.strip() for line in f.readlines() if not line.startswith("[Pipeline]")]
        log_snippet = "\\n".join(lines[-15:])[-800:]

payload = {
    "embeds": [{
        "title": "❌ Build of Deploy Gefaald",
        "url": console_url,
        "description": (
            f"**Job:** {job_name} (#{build_num})\\n"
            f"**Branch:** {os.environ.get(\"DEV_BRANCH\")}\\n"
            f"**Status:** FAILURE\\n\\n"
            f"🔍 **[Klik hier om direct naar de console output te gaan]({console_url})**\\n\\n"
            f"**Laatste logregels:**\\n```text\\n{log_snippet}\\n```"
        ),
        "color": 15158332
    }]
}

req = urllib.request.Request(
    os.environ["DISCORD_WEBHOOK"],
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json", "User-Agent": "Jenkins-CI"}
)
urllib.request.urlopen(req)
'
                '''
            }
        }
    }                def payload = groovy.json.JsonOutput.toJson([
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
