pipeline {
    agent any

    environment {
        IMAGE_NAME = "attendance-app"
        IMAGE_TAG  = "v1"
        SONAR_HOST = "http://host.docker.internal:9000"
        SONAR_KEY  = "student-attendance-devops"
        SONAR_TOKEN = "sqp_42ae421ba8bf8a88be497aa2c023e623d96c0d59"
    }

    stages {
        stage('1. Checkout Code') {
            steps {
                git branch: 'main', url: 'https://github.com/madhusudhancm18/student-attendance-devops.git'
            }
        }

        stage('2. Unit Tests & Coverage') {
            steps {
                sh '''
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install -r requirements.txt
                    pytest --cov=app --cov-report=xml
                '''
            }
        }

        stage('3. SonarQube Quality Analysis') {
            steps {
                sh '''
                    docker run --rm \
                      -e SONAR_HOST_URL="${SONAR_HOST}" \
                      -e SONAR_TOKEN="${SONAR_TOKEN}" \
                      -v "${WORKSPACE}:/usr/src" \
                      sonarsource/sonar-scanner-cli \
                      -Dsonar.projectKey=${SONAR_KEY} \
                      -Dsonar.sources=app \
                      -Dsonar.tests=tests \
                      -Dsonar.python.coverage.reportPaths=coverage.xml
                '''
            }
        }

        stage('4. Build Docker Image') {
            steps {
                sh 'docker build -t ${IMAGE_NAME}:${IMAGE_TAG} .'
            }
        }

        stage('5. Trivy Vulnerability Scan') {
            steps {
                sh '''
                    docker run --rm \
                      -v /var/run/docker.sock:/var/run/docker.sock \
                      aquasec/trivy:latest image \
                      --severity HIGH,CRITICAL ${IMAGE_NAME}:${IMAGE_TAG}
                '''
            }
        }

        stage('6. Deploy Container') {
            steps {
                sh '''
                    docker stop attendance-app || true
                    docker rm attendance-app || true
                    docker run -d \
                      --name attendance-app \
                      --network student-attendance-devops_default \
                      -p 5000:5000 \
                      -v attendance_data:/app/data \
                      -e DATABASE_PATH=/app/data/attendance.db \
                      --restart unless-stopped \
                      ${IMAGE_NAME}:${IMAGE_TAG}
                '''
            }
        }
    }

    post {
        success {
            echo 'CI/CD Pipeline completed: Tests, SonarQube, Trivy, and Deployment succeeded.'
        }
        failure {
            echo 'CI/CD Pipeline failed. Check stage logs.'
        }
    }
}
