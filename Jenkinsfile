pipeline {
    agent any

    environment {
        APPSERVER_IP = '192.168.56.20'
        DBSERVER_IP  = '192.168.56.40'
        PUBLISH_DIR  = '/home/ops/rise-publish'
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
                git branch: 'production',
                    credentialsId: 'deployment-key-dev-repo',
                    url: 'git@github.com:HOGENT-RISE/rise-dev-group-1.git'
            }
        }

        stage('Build') {
            steps {
                dir('src/Rise.Server') {
                    sh 'dotnet restore'
                    sh 'dotnet build --no-restore -c Release'
                }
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
                    rsync -avz --delete src/Rise.Server/publish/ ops@${APPSERVER_IP}:${PUBLISH_DIR}/
                    ssh ops@${APPSERVER_IP} "sudo systemctl restart rise.service"
                """
            }
        }

        stage('Seed Database') {
            steps {
                dir('src/Rise.Server') {
                    sh """
                        echo "Installing/Updating dotnet-ef tool..."
                        export PATH="\$PATH:/var/lib/jenkins/.dotnet/tools"
                        dotnet tool install --global dotnet-ef --version 10.0.12 || dotnet tool update --global dotnet-ef --version 10.0.12
                        
                        echo "Applying EF Core migrations..."
                        dotnet-ef database update \
                            --connection "Server=${DBSERVER_IP};Port=3306;Database=kaagent;User=Rise;Password=<redacted>;AllowPublicKeyRetrieval=True;" \
                            --project ../Rise.Persistence/Rise.Persistence.csproj \
                            --startup-project ../Rise.Persistence/Rise.Persistence.csproj
                    """
                }
                sh """
                    echo "Starting database seeding on ${DBSERVER_IP}..."
                    for sql_file in src/Rise.Persistence/SeedData/*.sql; do
                        if [ -f "\$sql_file" ]; then
                            echo "Executing \$sql_file..."
                            mysql -h ${DBSERVER_IP} -u Rise -pDevOps kaagent < "\$sql_file"
                        fi
                    done
                    echo "Database seeding completed successfully!"
                """
            }
        }
    }
}
