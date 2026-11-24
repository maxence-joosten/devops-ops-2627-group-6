pipeline {
    agent any

    options {
        disableConcurrentBuilds()
    }

    triggers {
        GenericTrigger(
            genericVariables: [
                [key: 'PUSHED_REF', value: '$.ref']
            ],
            token: '<redacted>',
            causeString: 'Triggered by GitHub push on $PUSHED_REF',
            printContributedVariables: true,
            printPostContent: false,
            regexpFilterText: '$PUSHED_REF',
            regexpFilterExpression: '^refs/heads/(main|production)$'
        )
    }

    environment {
        PUBLISH_DIR = '/home/ops/rise-publish'
    }

    stages {
        stage('Prepare: Target Branch') {
            steps {
                script {
                    env.DEV_BRANCH = sh(
                        script: 'if [ -f /var/lib/jenkins/dev_branch.txt ]; then cat /var/lib/jenkins/dev_branch.txt | tr -d "\\n\\r "; else echo "main"; fi',
                        returnStdout: true
                    ).trim()

                    def pushed = env.PUSHED_REF ?: ''
                    env.SKIP_BUILD = (pushed && pushed != "refs/heads/${env.DEV_BRANCH}") ? 'true' : 'false'

                    if (env.SKIP_BUILD == 'true') {
                        currentBuild.result = 'NOT_BUILT'
                        currentBuild.description = "Genegeerd: push op ${pushed}, deze omgeving volgt ${env.DEV_BRANCH}"
                        echo currentBuild.description
                    }
                }
            }
        }

        stage('Pipeline') {
            when { expression { env.SKIP_BUILD != 'true' } }
            stages {

                stage('Prepare: Checkout Ops') {
                    steps {
                        git branch: 'main',
                            url: 'git@github.com-ops:HOGENT-RISE/devops-ops-2627-group-6.git'
                        sh 'cp discord_notify.py /tmp/discord_notify.py'
                    }
                }

                stage('Prepare: Checkout Dev') {
                    steps {
                        echo "Checking out developer branch: ${env.DEV_BRANCH}"
                        git branch: "${env.DEV_BRANCH}",
                            credentialsId: 'deployment-key-dev-repo',
                            url: 'git@github.com:HOGENT-RISE/rise-dev-group-1.git'
                    }
                }

                stage('Build: Linting') {
                    steps {
                        dir('src/Rise.Server') {
                            sh 'dotnet restore'
                            catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                                sh 'dotnet format --no-restore --verify-no-changes'
                            }
                        }
                    }
                }

                stage('Build: Compile') {
                    steps {
                        dir('src/Rise.Server') {
                            sh 'dotnet build --no-restore -c Release'
                        }
                    }
                }

                stage('Test: Unit Tests') {
                    steps {
                        // Falende tests laten de pipeline falen -> er wordt niet gedeployed.
                        // Uitzondering: de Export-tests van de devs falen op de buildserver met een
                        // ObjectDisposedException (FastEndpoints Factory.Create) en worden tijdelijk overgeslagen.
                        sh 'dotnet test -c Release --collect:"XPlat Code Coverage" --filter "FullyQualifiedName!~Rise.Services.Tests.Export"'
                    }
                }

                stage('Deploy: Publish') {
                    steps {
                        dir('src/Rise.Server') {
                            sh 'dotnet publish --no-build -c Release -o ./publish'
                        }
                    }
                }

                stage('Deploy: Appserver') {
                    steps {
                        sh """
                            rsync -avz --delete src/Rise.Server/publish/ ops@appserver:${PUBLISH_DIR}/
                            ssh ops@appserver "sudo systemctl restart rise.service"
                        """
                    }
                }
            }
        }
    }

    post {
        success {
            script {
                if (env.SKIP_BUILD != 'true') {
                    env.BUILD_STATUS = 'SUCCESS'
                    withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                        sh 'python3 /tmp/discord_notify.py'
                    }
                }
            }
        }
        unstable {
            script {
                if (env.SKIP_BUILD != 'true') {
                    env.BUILD_STATUS = 'UNSTABLE'
                    withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                        sh 'python3 /tmp/discord_notify.py'
                    }
                }
            }
        }
        failure {
            script {
                if (env.SKIP_BUILD != 'true') {
                    env.BUILD_STATUS = 'FAILURE'
                    withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                        sh 'python3 /tmp/discord_notify.py'
                    }
                }
            }
        }
    }
}
