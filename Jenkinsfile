pipeline {
    agent any

    environment {
        GITHUB_TOKEN = credentials('github-token')
        PROJECT_DIR = '/opt/healthchecker'
    }

    stages {
        stage('Clone') {
            steps {
                sh '''
                    git config --global --add safe.directory ${PROJECT_DIR} || true
                    if [ -d "${PROJECT_DIR}/.git" ]; then
                        cd ${PROJECT_DIR} && git pull
                    else
                        git clone https://${GITHUB_TOKEN}@github.com/DatalizeLTD/HealthCheckerBot.git ${PROJECT_DIR}
                    fi
                '''
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    if [ ! -f "${PROJECT_DIR}/venv/bin/python" ]; then
                        python3 -m venv ${PROJECT_DIR}/venv
                    fi
                    ${PROJECT_DIR}/venv/bin/pip install -U pip
                    ${PROJECT_DIR}/venv/bin/pip install -r ${PROJECT_DIR}/requirements.txt
                '''
            }
        }

        stage('Configure env') {
            steps {
                script {
                    try {
                        withCredentials([file(credentialsId: 'healthchecker-dotenv', variable: 'ENV_FILE')]) {
                            sh '''
                                sudo cp "$ENV_FILE" ${PROJECT_DIR}/.env
                                sudo chown healthchecker:healthchecker ${PROJECT_DIR}/.env
                                sudo chmod 600 ${PROJECT_DIR}/.env
                            '''
                        }
                        echo '✅ .env deployed from Jenkins credential'
                    } catch (Exception e) {
                        echo "⚠️ Skipping .env deploy (add credential ID 'healthchecker-dotenv' in Jenkins to deploy .env)"
                    }
                }
            }
        }

        stage('Deploy') {
            steps {
                sh '''
                    sudo cp ${PROJECT_DIR}/deploy/telegram-healthchecker.service /etc/systemd/system/
                    sudo systemctl daemon-reload
                    sudo systemctl restart telegram-healthchecker.service || sudo systemctl start telegram-healthchecker.service
                '''
            }
        }
    }

    post {
        success {
            echo '✅ Telegram Health Checker Bot deployment successful!'
        }
        failure {
            echo '❌ Deployment failed!'
        }
    }
}
