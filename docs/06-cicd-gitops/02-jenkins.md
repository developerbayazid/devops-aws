<!-- github-only -->

[Home](../../README.md) / [Phase 6: CI/CD and GitOps](README.md) / Jenkins

[← Previous: CI/CD with GitHub Actions](01-github-actions.md) · [Phase index](README.md) · [Next: Helm and Argo CD on EKS →](03-helm-and-argo-cd.md)

<!-- /github-only -->

# Jenkins

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 2 of 3** in Phase 6: CI/CD and GitOps\
> **Know first:** CI/CD with GitHub Actions, so you can compare the two.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Part A: What Jenkins is](#part-a-what-jenkins-is)
  - [1. Jenkins in one page](#1-jenkins-in-one-page)
  - [2. Jenkins or GitHub Actions: when to use which](#2-jenkins-or-github-actions-when-to-use-which)
  - [3. The plan](#3-the-plan)
- [Part B: Install Jenkins on EC2](#part-b-install-jenkins-on-ec2)
  - [Step 1. Before you start](#step-1-before-you-start)
  - [Step 2. Create the IAM role jenkins-role](#step-2-create-the-iam-role-jenkins-role)
  - [Step 3. Create the security group jenkins-sg](#step-3-create-the-security-group-jenkins-sg)
  - [Step 4. Launch jenkins-private](#step-4-launch-jenkins-private)
  - [Step 5. Install Java 21, Jenkins, Docker and the AWS CLI](#step-5-install-java-21-jenkins-docker-and-the-aws-cli)
  - [Step 6. Open Jenkins from your laptop (Session Manager port forwarding)](#step-6-open-jenkins-from-your-laptop-session-manager-port-forwarding)
  - [Step 7. First-time setup and plugins](#step-7-first-time-setup-and-plugins)
- [Part C: Credentials and jobs](#part-c-credentials-and-jobs)
  - [Step 8. Credentials: IAM role for AWS, a token for GitHub](#step-8-credentials-iam-role-for-aws-a-token-for-github)
  - [Step 9. A freestyle job, then why Pipeline is better](#step-9-a-freestyle-job-then-why-pipeline-is-better)
  - [Step 10. The Jenkinsfile: test, build, push to ECR, deploy to app-private](#step-10-the-jenkinsfile-test-build-push-to-ecr-deploy-to-app-private)
  - [Step 11. Create the Pipeline job and run it](#step-11-create-the-pipeline-job-and-run-it)
  - [Step 12. GitHub webhooks through lab-alb with HTTPS (optional)](#step-12-github-webhooks-through-lab-alb-with-https-optional)
- [Part D: Rollback, agents and shared libraries](#part-d-rollback-agents-and-shared-libraries)
  - [Step 13. Roll back to an earlier version](#step-13-roll-back-to-an-earlier-version)
  - [Step 14. Run builds on an agent, not on the controller](#step-14-run-builds-on-an-agent-not-on-the-controller)
  - [Step 15. Agents on demand: EC2 and Kubernetes (overview)](#step-15-agents-on-demand-ec2-and-kubernetes-overview)
  - [Step 16. Shared libraries (basics)](#step-16-shared-libraries-basics)
- [Part E: Backups, security and upkeep](#part-e-backups-security-and-upkeep)
  - [Step 17. Secure Jenkins](#step-17-secure-jenkins)
  - [Step 18. Keep Jenkins and its plugins up to date](#step-18-keep-jenkins-and-its-plugins-up-to-date)
  - [Step 19. Back up JENKINS_HOME](#step-19-back-up-jenkins_home)
  - [Step 20. Costs and clean-up](#step-20-costs-and-clean-up)
- [Part F: Troubleshooting and reference](#part-f-troubleshooting-and-reference)
  - [21. Troubleshooting](#21-troubleshooting)
  - [22. Related guides](#22-related-guides)
  - [23. Quick reference](#23-quick-reference)

<!-- /github-only -->

This guide sets up Jenkins in your AWS lab in Mumbai (ap-south-1) and builds a pipeline that tests the myapp container, builds the image, pushes it to Amazon ECR and deploys it to app-private, the same result your GitHub Actions guide gets, but run from your own Jenkins server. Jenkins lives on a new private server, jenkins-private, with no public IP. You reach it through Session Manager port forwarding, or through lab-alb with HTTPS if you want GitHub webhooks. AWS access comes from an IAM role on the server, so no access keys are stored anywhere.

It uses the names from your study guide and other guides: lab-vpc, private-subnet-1a, the NAT gateway, lab-alb, alb-sg, app-private, EC2-SSM-Role, and the myapp app and ECR repository from your Docker guide. Replace 123456789012 with your AWS account ID, YOUR-GITHUB-USER with your GitHub user name and jenkins.example.com with your own domain wherever they appear.

Checked on jenkins.io on December 15, 2026: the newest LTS (long-term support) release is 2.580.3, released November 25, 2026. Jenkins 2.555.1 and later need Java 21 or Java 25 and no longer run on Java 17. This guide uses Java 21.

Related guides, so this one doesn't repeat them: [CI/CD with GitHub Actions on AWS](01-github-actions.md) (the same pipeline in GitHub Actions, and the myapp test setup) and [Docker on AWS](../05-containers/01-docker.md) (the Dockerfile, ECR repository myapp and container flags).

## Part A: What Jenkins is

### 1. Jenkins in one page

Jenkins is an open-source automation server written in Java. You install it on a server you own, and it runs jobs: build, test, package and deploy, started by a push, a schedule or a click.

- **Controller:** the Jenkins server itself. It holds the settings, the jobs, the build history and the web interface on port 8080.
- **Agent:** a machine that runs build steps for the controller. The controller has a built-in node that can run builds too, but on a shared Jenkins that is a security risk, so real setups use agents.
- **Executor:** one build slot on a node. Two executors means two builds at the same time.
- **Job (item):** what to run. Freestyle jobs are set up in the web interface. Pipeline jobs are written as code in a Jenkinsfile.
- **Jenkinsfile:** a text file in your repository that describes the pipeline, written in a Groovy-based syntax. Declarative syntax (pipeline { ... }) is the one to learn first.
- **Plugin:** almost every feature, Git, GitHub, credentials, pipelines, agents on EC2, comes from a plugin. Plugins need updates like the core does.
- **Credentials:** passwords, tokens and keys stored encrypted inside Jenkins and given to builds without showing them in the logs.
- **JENKINS_HOME:** the folder where Jenkins keeps everything (/var/lib/jenkins on Ubuntu). Back it up and you can rebuild the server.

### 2. Jenkins or GitHub Actions: when to use which

|  | Jenkins | GitHub Actions |
| --- | --- | --- |
| Where it runs | Your own server: you install, patch, secure and back it up | GitHub's runners, managed for you, or your own self-hosted runners |
| Pipeline file | Jenkinsfile (Groovy-based) plus settings in the web interface | YAML files in .github/workflows |
| Code hosts | GitHub, GitLab, Bitbucket, plain Git and more | Built for GitHub |
| Reaching private servers | Runs inside your VPC, so it reaches private servers and databases directly | GitHub-hosted runners are outside your VPC; they use AWS APIs (OIDC plus SSM) or a self-hosted runner |
| AWS access | IAM role on the Jenkins server or agent | OIDC role per repository |
| Extras | About two thousand community plugins; quality and upkeep vary | Marketplace actions; versions to keep up to date |
| Cost | The server, storage and your time to look after it | Free for public repositories; private ones get free minutes, then pay per minute |
| Upkeep | Core and plugin updates every few weeks, backups, users | Almost none |

Use Jenkins when:

- The company already runs it. Many do, so it is still a common skill in DevOps job posts.
- Code lives in several places (GitHub, GitLab, an internal Git server), or builds must stay inside your network.
- Pipelines need long builds, special hardware, or direct access to private resources.

Use GitHub Actions when:

- The code is on GitHub and the team is small.
- You don't want to run and patch a CI server.
- Builds can reach AWS through APIs, as in your GitHub Actions guide.

For this lab, learn both: the pipeline in this guide does the same steps as deploy.yml in your GitHub Actions guide, so you can compare them line by line.

### 3. The plan

1. A new Ubuntu 24.04 server, jenkins-private, in private-subnet-1a with no public IP. It reaches the internet through the NAT gateway for packages and plugins.
2. An IAM role, jenkins-role, on that server: Session Manager access, push to ECR repository myapp, and SSM Run Command only on app-private.
3. Jenkins LTS with Java 21, Docker and the AWS CLI on jenkins-private.
4. You open Jenkins through Session Manager port forwarding (http://localhost:8080 on your laptop). Optional: through lab-alb at https://jenkins.example.com, limited to your IP, so GitHub webhooks can reach it.
5. A Pipeline job reads the Jenkinsfile from your myapp repository on GitHub: test, build, push to ECR, approve, deploy to app-private with SSM Run Command, check /health.
6. Later: move builds to an agent, add a shared library, back up JENKINS_HOME and lock down security.

## Part B: Install Jenkins on EC2

### Step 1. Before you start

- The lab from your study guide: lab-vpc, private-subnet-1a, the NAT gateway with its route in the private route table, and the Session Manager setup from your Session Manager guide.
- The Docker guide done up to the ECR part: the ECR repository myapp (tag mutability Immutable), and app-private with Docker, the AWS CLI and EC2-SSM-Role including AmazonEC2ContainerRegistryReadOnly.
- The myapp repository on GitHub with package.json, package-lock.json, the test in test/health.test.js and the Dockerfile, as in your GitHub Actions guide, Part A.
- On your laptop: the AWS CLI signed in as bayazid-admin and the Session Manager plugin for the AWS CLI.

### Step 2. Create the IAM role jenkins-role

The Jenkins server gets AWS access from this role. Jenkins and the AWS CLI on the server pick it up by themselves, so you never paste an access key into Jenkins.

1. IAM, Roles, Create role.
2. Trusted entity type: AWS service. Use case: EC2. Click Next.
3. Tick AmazonSSMManagedInstanceCore. Click Next.
4. Role name: jenkins-role. Click Create role.
5. Open jenkins-role, Permissions tab, Add permissions, Create inline policy, JSON tab. Paste the policy below, name it jenkins-deploy-myapp, and click Create policy.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "EcrLogin",
      "Effect": "Allow",
      "Action": "ecr:GetAuthorizationToken",
      "Resource": "*"
    },
    {
      "Sid": "EcrPushMyapp",
      "Effect": "Allow",
      "Action": [
        "ecr:BatchCheckLayerAvailability",
        "ecr:BatchGetImage",
        "ecr:CompleteLayerUpload",
        "ecr:DescribeImages",
        "ecr:GetDownloadUrlForLayer",
        "ecr:InitiateLayerUpload",
        "ecr:PutImage",
        "ecr:UploadLayerPart"
      ],
      "Resource": "arn:aws:ecr:ap-south-1:123456789012:repository/myapp"
    },
    {
      "Sid": "RunShellScriptDocument",
      "Effect": "Allow",
      "Action": "ssm:SendCommand",
      "Resource": "arn:aws:ssm:ap-south-1::document/AWS-RunShellScript"
    },
    {
      "Sid": "OnlyOnAppPrivate",
      "Effect": "Allow",
      "Action": "ssm:SendCommand",
      "Resource": "arn:aws:ec2:ap-south-1:123456789012:instance/*",
      "Condition": {
        "StringEquals": { "ssm:resourceTag/Name": "app-private" }
      }
    },
    {
      "Sid": "ReadResults",
      "Effect": "Allow",
      "Action": [
        "ssm:GetCommandInvocation",
        "ec2:DescribeInstances"
      ],
      "Resource": "*"
    }
  ]
}
```

This is the same policy as deploy-myapp in your GitHub Actions guide. Jenkins can push only to myapp and can run commands only on a server tagged Name = app-private.

Note that jenkins-role also lets anyone who can run a job on this server use these permissions. That is why Step 17 limits who can log in and run jobs.

### Step 3. Create the security group jenkins-sg

1. EC2, Security Groups, Create security group.
2. Name: jenkins-sg. Description: Jenkins controller. VPC: lab-vpc.
3. Inbound rules: none for now. Session Manager needs no inbound rule. Step 12 adds port 8080 from alb-sg if you use the load balancer, and Step 14 adds it from the agent.
4. Outbound rules: leave All traffic to 0.0.0.0/0, so the server can reach the package sites, plugins, GitHub, ECR and SSM through the NAT gateway.
5. Click Create security group.

### Step 4. Launch jenkins-private

1. EC2, Instances, Launch instances.
2. Name: jenkins-private.
3. AMI: Ubuntu Server 24.04 LTS, 64-bit (x86).
4. Instance type: t3.medium (2 vCPU, 4 GB memory). Jenkins runs on less, but Docker builds next to it need the memory. jenkins.io suggests 4 GB or more for a small team.
5. Key pair: Proceed without a key pair. You connect with Session Manager.
6. Network settings, Edit: VPC lab-vpc, Subnet private-subnet-1a, Auto-assign public IP Disable, Select existing security group jenkins-sg.
7. Storage: 30 GiB gp3. Builds, Docker images and build history fill a small disk fast.
8. Advanced details: IAM instance profile jenkins-role. Metadata version: V2 only (token required).
9. Click Launch instance.
10. Wait until the status checks pass, then Systems Manager, Fleet Manager: jenkins-private must show as online. If not, check the NAT route and your Session Manager guide.

### Step 5. Install Java 21, Jenkins, Docker and the AWS CLI

Connect: EC2, Instances, select jenkins-private, Connect, Session Manager tab, Connect. Then switch to your normal user:

```bash
sudo -i -u ubuntu
```

**5.1 Java 21.** Install Java first, so Jenkins can start the moment it is installed:

```bash
sudo apt update
sudo apt install -y fontconfig openjdk-21-jre
java -version
```

The output must say version 21.

**5.2 Jenkins LTS.** These are the commands from the Debian/Ubuntu page on jenkins.io for the stable (LTS) line. The signing key file changes name when Jenkins renews its key (it is jenkins.io-2026.key now), so if apt reports a signature error later, get the current command from that page.

```bash
sudo wget -O /etc/apt/keyrings/jenkins-keyring.asc \
  https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key
echo "deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc]" \
  https://pkg.jenkins.io/debian-stable binary/ | sudo tee \
  /etc/apt/sources.list.d/jenkins.list > /dev/null
sudo apt update
sudo apt install -y jenkins
```

**5.3 Check it runs:**

```bash
sudo systemctl status jenkins --no-pager
sudo ss -ltnp | grep 8080
curl -sI http://localhost:8080/login | head -1
```

You should see active (running), Java listening on 8080, and HTTP/1.1 200 OK. If it failed, read the log with sudo journalctl -u jenkins -n 50 --no-pager.

**5.4 Docker.** The pipeline builds images and runs the tests in a Node.js container, so the Jenkins user needs Docker:

```bash
sudo apt install -y docker.io docker-buildx
sudo systemctl enable --now docker
sudo usermod -aG docker jenkins
sudo systemctl restart jenkins
sudo -u jenkins docker ps
```

The last command must print an empty container list, not permission denied. Being in the docker group is the same as having root on this server, which is fine for your own lab but one more reason to run builds on an agent later (Step 14). If you set Docker up another way in your Docker guide, that works too.

**5.5 AWS CLI v2.** Install it in /usr/local/bin, so the Jenkins service finds it on its normal PATH:

```bash
sudo apt install -y unzip
cd /tmp
curl -sSo awscliv2.zip https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip
unzip -q awscliv2.zip
sudo ./aws/install
aws --version
sudo -u jenkins aws sts get-caller-identity
```

The last command must show an Arn ending in assumed-role/jenkins-role/ followed by the instance ID. That proves the Jenkins user gets AWS access from the role.

Tip: to try Jenkins on your laptop first, the official container works too: docker run -p 8080:8080 -v jenkins_home:/var/jenkins_home jenkins/jenkins:lts-jdk21. Everything below works the same way, except AWS access.

### Step 6. Open Jenkins from your laptop (Session Manager port forwarding)

jenkins-private has no public IP and jenkins-sg has no inbound rule. Session Manager carries the traffic for you, so nothing is open to the internet.

On your laptop, find the instance ID and start the tunnel:

```bash
ID=$(aws ec2 describe-instances --region ap-south-1 \
  --filters "Name=tag:Name,Values=jenkins-private" "Name=instance-state-name,Values=running" \
  --query "Reservations[0].Instances[0].InstanceId" --output text)

aws ssm start-session --region ap-south-1 --target "$ID" \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["8080"],"localPortNumber":["8080"]}'
```

Leave that terminal open and browse to http://localhost:8080. Press Ctrl+C to close the tunnel when you're done. If port 8080 is busy on your laptop, use another local port, such as 9090, and browse to http://localhost:9090.

### Step 7. First-time setup and plugins

1. The Unlock Jenkins page asks for the first admin password. In your Session Manager shell on jenkins-private, run the command below and paste the result into the page:

```bash
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
```

2. Click Install suggested plugins. This adds Git, Pipeline, GitHub Branch Source, Credentials Binding, Timestamper, Workspace Cleanup, Matrix Authorization Strategy and others. It takes a few minutes.
3. Create First Admin User: user name bayazid, a strong password, your full name and email. Click Save and Continue.
4. Instance Configuration: for now leave http://localhost:8080/. Change it to https://jenkins.example.com/ in Step 12 if you use the load balancer. Click Save and Finish, then Start using Jenkins.
5. Manage Jenkins, Plugins, Installed plugins: check that Pipeline, Git, GitHub and Timestamper are listed and enabled. If one is missing, install it from Available plugins.
6. Manage Jenkins, Plugins, Updates: update everything listed, then tick Restart Jenkins when installation is complete and no jobs are running.

Only install plugins you need. Every plugin is more code to update and a possible security hole. Useful later, all optional: Amazon EC2 (agents on demand, Step 15), Kubernetes (agents as pods, Step 15), Configuration as Code (Jenkins settings in a YAML file), Pipeline Graph View (a clearer pipeline picture, often already included).

## Part C: Credentials and jobs

### Step 8. Credentials: IAM role for AWS, a token for GitHub

**AWS: no credentials in Jenkins.** The AWS CLI on jenkins-private uses jenkins-role by itself (you checked this in Step 5.5). Don't create an IAM user, don't store access keys in Jenkins and don't install a plugin to hold them. If an old access key is stored somewhere, delete it and deactivate the key in IAM.

**GitHub: a read-only token.** Jenkins needs to read your myapp repository. A public repository needs nothing. For a private one:

1. On github.com: your picture, Settings, Developer settings, Personal access tokens, Fine-grained tokens, Generate new token.
2. Token name: jenkins-myapp-read. Expiration: 90 days (set a reminder to renew it).
3. Repository access: Only select repositories, myapp.
4. Permissions, Repository permissions: Contents Read-only. Metadata Read-only is added by itself.
5. Click Generate token and copy it.
6. In Jenkins: Manage Jenkins, Credentials, System, Global credentials (unrestricted), Add Credentials.
7. Kind: Username with password. Username: YOUR-GITHUB-USER. Password: the token. ID: github-myapp. Description: GitHub read token for myapp. Click Create.

For a team, a GitHub App (supported by the GitHub Branch Source plugin) is better than a personal token, because it is not tied to one person and its tokens expire by themselves.

**Credentials in a pipeline.** When a build needs a secret, use withCredentials. Jenkins hides the value in the log:

```
withCredentials([string(credentialsId: 'api-token', variable: 'API_TOKEN')]) {
  sh 'curl -fsS -H "Authorization: Bearer $API_TOKEN" https://api.example.com/status'
}
```

Keep the secret inside single quotes in sh steps, as above, so the shell reads it from the environment. Never put it in double quotes with ${...} in Groovy, which writes the value into the command and can leak it. App secrets the running container needs belong in AWS (Parameter Store or Secrets Manager), not in Jenkins.

### Step 9. A freestyle job, then why Pipeline is better

A freestyle job is set up with forms in the web interface. Make one to see how Jenkins runs a build:

1. Dashboard, New Item. Name: hello-freestyle. Type: Freestyle project. Click OK.
2. Build Steps, Add build step, Execute shell. Paste:

```bash
echo "Hello from Jenkins on $(hostname)"
whoami
docker --version
aws sts get-caller-identity
```

3. Click Save, then Build Now.
4. Click the build number (#1) in Build History, then Console Output. You see each command and its output, run as the jenkins user.

Freestyle jobs are fine for one small task, but the settings live only inside Jenkins: nobody reviews changes, there is no history in Git, and a lost server means lost jobs. A Pipeline job keeps the steps in a Jenkinsfile in your repository, so they are reviewed in pull requests, versioned with the code and easy to rebuild. Use Pipeline for anything real. Delete hello-freestyle when you're done.

|  | Freestyle | Pipeline |
| --- | --- | --- |
| Where steps live | Jenkins web forms | Jenkinsfile in the repository |
| Stages and approvals | No (only with extra plugins) | Yes: stages, input, parallel, post |
| Survives a rebuilt server | Only with a JENKINS_HOME backup | Yes, it is in Git |
| Code review | No | Yes, through pull requests |

### Step 10. The Jenkinsfile: test, build, push to ECR, deploy to app-private

Add this file as Jenkinsfile at the top of your myapp repository (next to the Dockerfile) and push it to main through a pull request.

```
pipeline {
  agent any

  options {
    timestamps()
    disableConcurrentBuilds()
    buildDiscarder(logRotator(numToKeepStr: '20'))
    timeout(time: 45, unit: 'MINUTES')
  }

  parameters {
    string(name: 'IMAGE_TAG_OVERRIDE', defaultValue: '',
           description: 'Existing image tag to deploy (rollback). Leave empty to build this commit.')
  }

  environment {
    AWS_REGION = 'ap-south-1'
    ECR_REPOSITORY = 'myapp'
    APP_INSTANCE_NAME = 'app-private'
  }

  stages {
    stage('Test') {
      when { expression { params.IMAGE_TAG_OVERRIDE == '' } }
      steps {
        // Runs npm in a Node.js 26 container, as your own user, so files stay yours
        sh '''
          docker run --rm -u "$(id -u):$(id -g)" \
            -e npm_config_cache=/tmp/.npm \
            -v "$PWD":/app -w /app node:26 \
            sh -c "npm ci && npm run lint && npm test"
        '''
      }
    }

    stage('Set image tag') {
      steps {
        script {
          env.IMAGE_TAG = params.IMAGE_TAG_OVERRIDE ?: env.GIT_COMMIT.substring(0, 12)
          env.ACCOUNT_ID = sh(script: 'aws sts get-caller-identity --query Account --output text',
                              returnStdout: true).trim()
          env.REGISTRY = "${env.ACCOUNT_ID}.dkr.ecr.${env.AWS_REGION}.amazonaws.com"
          env.IMAGE = "${env.REGISTRY}/${env.ECR_REPOSITORY}:${env.IMAGE_TAG}"
          currentBuild.description = env.IMAGE_TAG
        }
      }
    }

    stage('Build and push') {
      steps {
        sh '''
          aws ecr get-login-password --region "$AWS_REGION" | \
            docker login --username AWS --password-stdin "$REGISTRY"

          if aws ecr describe-images --region "$AWS_REGION" \
               --repository-name "$ECR_REPOSITORY" \
               --image-ids imageTag="$IMAGE_TAG" > /dev/null 2>&1; then
            echo "Image $IMAGE_TAG is already in ECR, skipping the build"
          elif [ -n "$IMAGE_TAG_OVERRIDE" ]; then
            echo "Tag $IMAGE_TAG_OVERRIDE is not in ECR"; exit 1
          else
            docker build --platform linux/amd64 -t "$IMAGE" .
            docker push "$IMAGE"
          fi
        '''
      }
    }

    stage('Approve') {
      // Delete this stage for fully automatic deploys
      steps {
        timeout(time: 15, unit: 'MINUTES') {
          input message: "Deploy ${env.IMAGE_TAG} to app-private?", ok: 'Deploy'
        }
      }
    }

    stage('Deploy to app-private') {
      steps {
        sh '''
          INSTANCE_ID=$(aws ec2 describe-instances --region "$AWS_REGION" \
            --filters "Name=tag:Name,Values=$APP_INSTANCE_NAME" "Name=instance-state-name,Values=running" \
            --query "Reservations[0].Instances[0].InstanceId" --output text)
          if [ -z "$INSTANCE_ID" ] || [ "$INSTANCE_ID" = "None" ]; then
            echo "No running server named $APP_INSTANCE_NAME"; exit 1
          fi

# The lines up to EOF must start at the left edge, or the shell won't find EOF
cat > commands.json <<EOF
{"commands": [
  "set -e",
  "export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/snap/bin",
  "aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $REGISTRY",
  "docker pull $IMAGE",
  "docker rm -f myapp || true",
  "docker run -d --name myapp -p 80:3000 --restart unless-stopped --memory 512m --log-opt max-size=10m --log-opt max-file=3 $IMAGE",
  "for i in 1 2 3 4 5 6 7 8 9 10; do curl -fsS http://localhost/health && exit 0; sleep 3; done; docker logs --tail 50 myapp; exit 1"
]}
EOF

          CMD_ID=$(aws ssm send-command --region "$AWS_REGION" \
            --instance-ids "$INSTANCE_ID" \
            --document-name AWS-RunShellScript \
            --comment "Jenkins deploy myapp $IMAGE_TAG" \
            --timeout-seconds 600 \
            --parameters file://commands.json \
            --query Command.CommandId --output text)
          echo "SSM command: $CMD_ID"

          STATUS=Pending
          for i in $(seq 1 60); do
            STATUS=$(aws ssm get-command-invocation --region "$AWS_REGION" \
              --command-id "$CMD_ID" --instance-id "$INSTANCE_ID" \
              --query Status --output text 2>/dev/null || echo Pending)
            case "$STATUS" in
              Pending|InProgress|Delayed) sleep 5 ;;
              *) break ;;
            esac
          done

          aws ssm get-command-invocation --region "$AWS_REGION" \
            --command-id "$CMD_ID" --instance-id "$INSTANCE_ID" \
            --query "[StandardOutputContent, StandardErrorContent]" --output text

          if [ "$STATUS" != "Success" ]; then
            echo "Deploy failed with status $STATUS"; exit 1
          fi
        '''
      }
    }
  }

  post {
    success {
      echo "Deployed ${env.IMAGE}"
    }
    failure {
      echo 'The build failed. Open the failed stage log to see why.'
    }
    always {
      sh 'docker logout "$REGISTRY" > /dev/null 2>&1 || true'
    }
  }
}
```

**What each part does:**

- **agent any** runs the build on any node with a free executor. At first that is the built-in node on jenkins-private. Step 14 changes it to agent { label 'docker' }.
- **options:** timestamps() adds a time to each log line (Timestamper plugin), disableConcurrentBuilds() stops two deploys from replacing the container at the same time, buildDiscarder keeps the last 20 builds so the disk doesn't fill, and timeout stops a stuck build.
- **parameters:** IMAGE_TAG_OVERRIDE gives the job a Build with Parameters button for rollbacks (Step 13). Jenkins learns the parameters on the first run, so the first build of a new job always runs with the defaults.
- **environment:** fixed settings for every stage. They are environment variables inside sh steps.
- **Test** runs lint and tests in the official node:26 image, so jenkins-private doesn't need Node.js. -u runs npm as the jenkins user, so node_modules is not owned by root and Jenkins can clean the workspace later. It is skipped for a rollback.
- **Set image tag** uses the first 12 characters of the Git commit ID, the same tag style as your GitHub Actions guide. Your ECR repository is Immutable, so a tag always points to one commit. It works out the account ID from jenkins-role.
- **Build and push** logs in to ECR, skips the build if the tag is already there (for example when you rebuild an old commit), and fails if a rollback tag doesn't exist. linux/amd64 matches t3 servers; use linux/arm64 if app-private is a Graviton (t4g) server.
- **Approve** pauses until you click Deploy in Jenkins. While it waits, it holds an executor. Delete the stage when you trust the pipeline.
- **Deploy to app-private** finds the server by its Name tag and sends the same SSM Run Command as your GitHub Actions guide: log in to ECR with EC2-SSM-Role, pull, replace the container, check /health. If /health doesn't answer within about 30 seconds, the stage turns red and the log shows the container's last lines. No SSH key and no open port on app-private.
- **post** runs after the stages: always logs Docker out of ECR, and prints a short result.

Why the sh blocks use triple single quotes ('''): Groovy then leaves every $NAME for the shell, which reads it from the environment. In double quotes, Groovy fills ${...} in itself before the shell runs, which is fine for plain settings (as in Set image tag) but never for secrets.

The container name, ports and memory limit come from your Docker guide. If you changed them there, change them here too.

### Step 11. Create the Pipeline job and run it

1. Dashboard, New Item. Name: myapp-deploy. Type: Pipeline. Click OK.
2. General: leave Discard old builds unticked. The Jenkinsfile already keeps the last 20 builds.
3. Triggers: tick GitHub hook trigger for GITScm polling if you will set up the webhook (Step 12). Without a webhook, tick Poll SCM and enter H/5 \* \* \* \* (Jenkins checks GitHub about every 5 minutes).
4. Pipeline, Definition: Pipeline script from SCM. SCM: Git.
5. Repository URL: https://github.com/YOUR-GITHUB-USER/myapp.git. Credentials: github-myapp (leave as none for a public repository).
6. Branches to build: \*/main. Script Path: Jenkinsfile. Leave Lightweight checkout ticked.
7. Click Save, then Build Now.
8. Open the build, then Console Output (or Pipeline Overview) and watch Test, Set image tag, Build and push.
9. At Approve, click Deploy on the build page (or in the console log). Approving needs a logged-in user with build rights.
10. When the build is green, open the lab-alb DNS name (or your domain from the Route 53 guide). You see the app. In ECR, myapp, Images: the new tag is the commit ID. In Systems Manager, Run Command, Command history: the deploy and its output.

Then ship a change the normal way: edit the greeting in server.js on a branch, open a pull request, merge it into main. Jenkins picks it up by webhook or by polling, and the pipeline runs again.

If myapp-deploy and the GitHub Actions deploy workflow both deploy on every push to main, they race each other. Use one of them at a time: disable the GitHub workflow (Actions tab, the workflow, the three-dot menu, Disable workflow) while you practice with Jenkins, or the other way round.

### Step 12. GitHub webhooks through lab-alb with HTTPS (optional)

A webhook makes GitHub tell Jenkins about each push at once, instead of Jenkins asking every few minutes. GitHub must reach Jenkins over the internet for that, so this step puts Jenkins behind lab-alb with HTTPS, opens only the webhook address to everyone, and keeps the rest of Jenkins open only to your own IP. If you prefer to keep Jenkins completely private, skip this step and keep Poll SCM.

**12.1 Target group.**

1. EC2, Target Groups, Create target group. Target type: Instances.
2. Name: jenkins-tg. Protocol HTTP, port 8080. VPC: lab-vpc. Protocol version HTTP1.
3. Health checks: path /login. Advanced: Success codes 200. Click Next.
4. Tick jenkins-private, Include as pending below, Create target group.

**12.2 Let the load balancer in.** EC2, Security Groups, jenkins-sg, Edit inbound rules, Add rule: Custom TCP, port 8080, Source alb-sg. Save. If your load balancer guide limited the outbound rules of alb-sg, add an outbound rule to jenkins-sg on 8080 as well.

**12.3 Certificate.** Request or reuse an ACM certificate in ap-south-1 that covers jenkins.example.com (a wildcard \*.example.com works), as in your SSL guide. If the HTTPS:443 listener on lab-alb uses a certificate that doesn't cover it, open the listener, Certificates tab, Add certificate.

**12.4 Listener rules.** EC2, Load Balancers, lab-alb, Listeners and rules, HTTPS:443, Manage rules, Add rule. Add three rules:

| Priority | Conditions | Action |
| --- | --- | --- |
| 10 | Host header is jenkins.example.com, and Path is /github-webhook/\* | Forward to jenkins-tg |
| 20 | Host header is jenkins.example.com, and Source IP is YOUR-PUBLIC-IP/32 | Forward to jenkins-tg |
| 30 | Host header is jenkins.example.com | Return fixed response 403, text Forbidden |

Find your public IP by searching what is my IP. Home IPs change, so update rule 20 when Jenkins stops opening. GitHub publishes the IP ranges its webhooks come from (the hooks list in its meta API), so you can limit rule 10 to those ranges as well.

**12.5 DNS.** Route 53, your hosted zone, Create record: name jenkins, type A, Alias on, Alias to Application and Classic Load Balancer, Asia Pacific (Mumbai), lab-alb. As in your Route 53 guide.

**12.6 Tell Jenkins its address.** Open https://jenkins.example.com from your home network and log in. Manage Jenkins, System, Jenkins URL: https://jenkins.example.com/. Save. Jenkins uses this address in links, emails and webhooks, and a wrong value causes the reverse proxy warning in the troubleshooting table.

**12.7 Webhook secret.**

1. Make a random secret on your laptop: openssl rand -hex 32.
2. Jenkins: Manage Jenkins, Credentials, System, Global credentials, Add Credentials. Kind: Secret text. Secret: the value. ID: github-webhook-secret. Create.
3. Manage Jenkins, System, GitHub section, Advanced, Shared secrets, Add, choose github-webhook-secret. Save. Jenkins then refuses webhook calls that aren't signed with this secret. Labels can move between plugin versions; look for Shared secrets in the GitHub section.

**12.8 Add the webhook in GitHub.**

1. The myapp repository, Settings, Webhooks, Add webhook.
2. Payload URL: https://jenkins.example.com/github-webhook/ (the slash at the end is needed).
3. Content type: application/json. Secret: the same value as in 12.7.
4. Which events: Just the push event. Active: ticked. Click Add webhook.
5. Open the webhook, Recent Deliveries tab. The ping must show a green tick and response 200.
6. In the myapp-deploy job, check GitHub hook trigger for GITScm polling is ticked and Poll SCM is not.

Push a small change to main. A new build starts within seconds.

## Part D: Rollback, agents and shared libraries

### Step 13. Roll back to an earlier version

Every deployed version is still in ECR under its commit ID, so a rollback deploys an older tag without rebuilding.

1. ECR, myapp, Images. Copy the tag of the last good image. Or open an older green build in Jenkins: its description shows the tag.
2. myapp-deploy, Build with Parameters. IMAGE_TAG_OVERRIDE: paste the tag. Click Build.
3. Test is skipped, Build and push finds the image in ECR and skips the build, then you approve and Deploy starts that image.

Then fix the bug with a normal pull request. The next push to main deploys the fix. Keep your ECR lifecycle rule from the Docker guide at 10 or more images, so there is always something to roll back to.

### Step 14. Run builds on an agent, not on the controller

The built-in node runs builds with full access to JENKINS_HOME, including every stored credential. jenkins.io advises against building there. A separate agent keeps builds away from the controller and lets you add more build machines later.

**14.1 The agent server.**

1. Create a security group jenkins-agent-sg in lab-vpc with no inbound rules and all outbound traffic allowed.
2. Add an inbound rule to jenkins-sg: Custom TCP, port 8080, Source jenkins-agent-sg. The agent connects to the controller, never the other way.
3. Move the AWS permissions to the agent: create a role jenkins-agent-role exactly like jenkins-role in Step 2 (AmazonSSMManagedInstanceCore plus the jenkins-deploy-myapp policy). Later you can remove jenkins-deploy-myapp from jenkins-role, so the controller holds no deploy rights.
4. Launch jenkins-agent-1: Ubuntu 24.04, t3.medium, private-subnet-1a, no public IP, jenkins-agent-sg, jenkins-agent-role, 30 GiB gp3, IMDSv2 only.
5. Connect with Session Manager and install Java 21, Docker and the AWS CLI with the commands in Steps 5.1, 5.4 and 5.5, but make a jenkins user first, so the docker group command works:

```bash
sudo useradd -m -s /bin/bash jenkins
sudo apt update && sudo apt install -y fontconfig openjdk-21-jre docker.io docker-buildx unzip
sudo usermod -aG docker jenkins
```

**14.2 The node in Jenkins.**

1. Manage Jenkins, Nodes, New Node. Name: agent-1. Type: Permanent Agent. Create.
2. Number of executors: 2. Remote root directory: /home/jenkins/agent. Labels: docker linux. Usage: Only build jobs with label expressions matching this node.
3. Launch method: Launch agent by connecting it to the controller. Tick Use WebSocket, so the agent needs only port 8080.
4. Save. Open agent-1: Jenkins shows the commands to start the agent, with a secret. Keep that page open.

**14.3 Start the agent as a service.** In the Session Manager shell on jenkins-agent-1, replace JENKINS-PRIVATE-IP with the private IP of jenkins-private (EC2 console, Details tab), and paste the secret from the node page into the secret file:

```bash
sudo -u jenkins mkdir -p /home/jenkins/agent
sudo -u jenkins curl -sSo /home/jenkins/agent.jar http://JENKINS-PRIVATE-IP:8080/jnlpJars/agent.jar
echo "PASTE-THE-SECRET-HERE" | sudo -u jenkins tee /home/jenkins/secret-file > /dev/null
sudo chmod 600 /home/jenkins/secret-file

sudo tee /etc/systemd/system/jenkins-agent.service > /dev/null <<'EOF'
[Unit]
Description=Jenkins agent
After=network-online.target docker.service

[Service]
User=jenkins
WorkingDirectory=/home/jenkins
ExecStart=/usr/bin/java -jar /home/jenkins/agent.jar -url http://JENKINS-PRIVATE-IP:8080/ -secret @/home/jenkins/secret-file -name agent-1 -webSocket -workDir /home/jenkins/agent
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now jenkins-agent
sudo journalctl -u jenkins-agent -n 20 --no-pager
```

The log ends with Connected. In Jenkins, Manage Jenkins, Nodes shows agent-1 online.

**14.4 Point the pipeline at the agent and stop building on the controller.**

1. In the Jenkinsfile, change agent any to:

```
agent { label 'docker' }
```

2. Manage Jenkins, Nodes, Built-In Node, Configure. Number of executors: 0. Save.
3. Push the change and run myapp-deploy. The log shows Running on agent-1.
4. When it works, remove jenkins-deploy-myapp from jenkins-role. If you don't need Docker on the controller any more, remove the jenkins user from the docker group there (sudo gpasswd -d jenkins docker, then restart Jenkins).

### Step 15. Agents on demand: EC2 and Kubernetes (overview)

A static agent costs money even when idle. Two plugins start agents only when builds wait:

- **Amazon EC2 plugin:** Jenkins launches an EC2 instance from an AMI (for example one you built from jenkins-agent-1 with Java, Docker and the AWS CLI), runs the build and stops or terminates it after an idle time. You give Jenkins a cloud configuration: region ap-south-1, AMI ID, instance type, private-subnet-1a, jenkins-agent-sg, jenkins-agent-role as the instance profile, label docker, and an idle termination time. The controller's role then needs EC2 permissions to start and stop instances (the plugin's page on plugins.jenkins.io lists them), and you can use Spot instances to cut cost.
- **Kubernetes plugin:** each build runs in a new pod in a Kubernetes cluster (such as the EKS cluster from your ECS and EKS guide) and the pod is deleted afterwards. The Jenkinsfile can say which containers the pod has:

```
agent {
  kubernetes {
    yaml '''
      apiVersion: v1
      kind: Pod
      spec:
        containers:
        - name: node
          image: node:26
          command: ["sleep"]
          args: ["infinity"]
    '''
  }
}
```

Steps then run in a container with container('node') { sh 'npm test' }. Building Docker images inside Kubernetes needs a tool such as Kaniko or BuildKit instead of the Docker socket, so treat this as a next step after EKS.

### Step 16. Shared libraries (basics)

When several repositories use the same steps, put them in one Git repository and share them. A shared library is a repository with a vars folder; each file there becomes a step you can call from any Jenkinsfile.

**16.1 Create the library repository** jenkins-shared-lib on GitHub with this file, vars/ecrLogin.groovy:

```
// vars/ecrLogin.groovy
// Usage in a Jenkinsfile: ecrLogin(region: 'ap-south-1', registry: env.REGISTRY)
def call(Map args) {
  withEnv(["ECR_REGION=${args.region}", "ECR_REGISTRY=${args.registry}"]) {
    sh '''
      aws ecr get-login-password --region "$ECR_REGION" | \
        docker login --username AWS --password-stdin "$ECR_REGISTRY"
    '''
  }
}
```

**16.2 Register it in Jenkins.** Manage Jenkins, System, Global Trusted Pipeline Libraries (called Global Pipeline Libraries in older versions), Add. Name: lab-lib. Default version: main. Retrieval method: Modern SCM, Git, the repository URL, credentials github-myapp if the library repository is private (the token must then cover jenkins-shared-lib too). Save.

**16.3 Use it.** Put this on the first line of the Jenkinsfile, before pipeline {:

```
@Library('lab-lib') _
```

Then in the Build and push stage, replace the two ECR login lines with:

```
ecrLogin(region: env.AWS_REGION, registry: env.REGISTRY)
```

Libraries set up at the global level are trusted: their code runs without the Groovy sandbox. Only people who may administer Jenkins should be able to push to that repository. Keep the logic in sh steps and small, readable Groovy.

## Part E: Backups, security and upkeep

### Step 17. Secure Jenkins

1. **Users.** Manage Jenkins, Security. Security Realm: Jenkins' own user database. Untick Allow users to sign up. Create other users only under Manage Jenkins, Users.
2. **Matrix authorization.** Authorization: Matrix-based security (Matrix Authorization Strategy plugin). Add user bayazid with Administer. Give Authenticated Users only Overall Read, Job Read and Job Build if a teammate needs to run builds. Give Anonymous nothing. Save, then log out and back in to check you still have access. If you lock yourself out, see the troubleshooting table.
3. **No builds on the controller.** Built-in node executors 0 once agent-1 works (Step 14).
4. **Keep the defaults on:** CSRF protection (Crumb Issuer), Agent to controller security and the Groovy sandbox. Under In-process Script Approval, approve only what you understand; it is usually better to move the logic into an sh step.
5. **Network.** No public IP, no port 22, no 8080 from 0.0.0.0/0. Reach it through Session Manager or the IP-limited ALB rule from Step 12.
6. **Credentials.** Read-only GitHub tokens with an expiry, IAM roles instead of AWS keys, withCredentials for anything secret, never echo secrets.
7. **Plugins.** Install only what you use, uninstall the rest, and watch Manage Jenkins for security warnings (a red banner with the plugin names).
8. **Audit.** CloudTrail records every ECR push and SSM SendCommand made with jenkins-role, and Run Command keeps the output of every deploy.

### Step 18. Keep Jenkins and its plugins up to date

The LTS line gets a new release about every four weeks and a new baseline about every twelve weeks. Security fixes also come out between them, announced on the security advisories page on jenkins.io.

Before an update, take a snapshot or backup (Step 19). Then, in Session Manager on jenkins-private:

```bash
sudo apt update
apt list --upgradable 2>/dev/null | grep jenkins
sudo apt install -y --only-upgrade jenkins
sudo systemctl status jenkins --no-pager
```

Then Manage Jenkins, Plugins, Updates: update all plugins and restart when no jobs are running. Read the LTS upgrade guide on jenkins.io for each new baseline (for example 2.580.x): it lists changes that need action, such as the Java 21 requirement that came with 2.555.1. Update Java packages with the rest of the system (sudo apt upgrade), and the agent too.

### Step 19. Back up JENKINS_HOME

Everything Jenkins knows lives in /var/lib/jenkins: settings, jobs, build history, users, plugins and the encrypted credentials with the keys to decrypt them (the secrets folder and secret.key). Two layers of backup work well:

**19.1 EBS snapshots of the whole server.** Tag jenkins-private with Backup = daily. The plan from the [AWS Backup and snapshots guide](../03-storage-databases-monitoring/06-aws-backup-and-snapshots.md) (lab-daily-plan) then snapshots it every day. To restore, create a volume or a new instance from the latest recovery point.

**19.2 A nightly archive of JENKINS_HOME to S3.** Smaller, and easy to restore onto a new server.

1. Create an S3 bucket in ap-south-1, for example bayazid-lab-jenkins-backups (names are global, so add something unique if it is taken). Keep Block all public access on and default encryption on. Add a lifecycle rule that deletes objects after 30 days.
2. Add an inline policy to jenkins-role, named jenkins-backup-s3:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::bayazid-lab-jenkins-backups/*"
    }
  ]
}
```

3. In Session Manager on jenkins-private, create the script:

```bash
sudo tee /usr/local/bin/jenkins-backup.sh > /dev/null <<'EOF'
#!/bin/bash
set -euo pipefail
FILE=/tmp/jenkins-home-$(date +%F).tar.gz
tar --exclude='./workspace' --exclude='./caches' --exclude='./war' \
    --exclude='./logs' -czf "$FILE" -C /var/lib/jenkins .
aws s3 cp "$FILE" s3://bayazid-lab-jenkins-backups/ --only-show-errors
rm -f "$FILE"
EOF
sudo chmod 755 /usr/local/bin/jenkins-backup.sh
sudo /usr/local/bin/jenkins-backup.sh
aws s3 ls s3://bayazid-lab-jenkins-backups/
```

4. Run it every night at 02:00 server time (UTC on a new Ubuntu server): sudo crontab -e and add this line:

```text
PATH=/usr/local/bin:/usr/bin:/bin:/snap/bin
0 2 * * * /usr/local/bin/jenkins-backup.sh
```

The PATH line matters when the AWS CLI is installed with snap, because cron's default PATH does not include /snap/bin.

Workspaces are left out because each build checks the code out again. The archive holds the credential keys, so treat the bucket like a password store: private, encrypted and readable by few.

**19.3 Restore onto a new server.**

1. Install the same Jenkins and Java versions (Step 5) and stop Jenkins: sudo systemctl stop jenkins.
2. Copy the archive down with aws s3 cp (the new server's role needs s3:GetObject on the bucket).
3. Unpack it into /var/lib/jenkins with sudo tar -xzf FILE -C /var/lib/jenkins, then sudo chown -R jenkins:jenkins /var/lib/jenkins.
4. Start Jenkins and log in with your old user. Jobs, history and credentials are back.

Test a restore once on a spare instance. A backup you have never restored is only a hope.

For Jenkins settings as code, the Configuration as Code plugin can export the current settings to a jenkins.yaml file (Manage Jenkins, Configuration as Code, View Configuration). Keep that file in Git as well.

### Step 20. Costs and clean-up

Costs come from: the jenkins-private and jenkins-agent-1 instances while they run, their EBS volumes and snapshots, the load balancer rules and traffic if you use Step 12, data through the NAT gateway (plugin downloads, image pushes and pulls), ECR storage and the S3 backups. Jenkins itself is free. I did not check current prices for this guide, so check the EC2, ELB, NAT gateway, S3 and ECR pricing pages for Mumbai before you plan a budget. Stop jenkins-private and jenkins-agent-1 when you are not studying; Jenkins starts again with everything in place.

To remove everything from this guide, in this order:

1. Disable or delete the webhook in the myapp repository.
2. lab-alb, HTTPS:443 listener: delete rules 10, 20 and 30 for jenkins.example.com. Delete jenkins-tg.
3. Route 53: delete the jenkins A record.
4. Terminate jenkins-agent-1 and jenkins-private.
5. Delete jenkins-agent-sg, then jenkins-sg (remove rules that point at each other first).
6. Empty and delete the backup bucket. Delete Jenkins snapshots or recovery points you no longer need.
7. IAM: delete jenkins-role and jenkins-agent-role.
8. GitHub: delete the jenkins-myapp-read token (Settings, Developer settings, Fine-grained tokens).

## Part F: Troubleshooting and reference

### 21. Troubleshooting

| What you see | Likely cause | Fix |
| --- | --- | --- |
| Jenkins fails to start; journalctl mentions an unsupported class file version or the Java version | Java 17 or older is the default | Install openjdk-21-jre (Step 5.1), choose it with sudo update-alternatives --config java, then sudo systemctl restart jenkins. |
| apt update says NO_PUBKEY or the signature for pkg.jenkins.io is invalid | The Jenkins signing key changed | Download the current key file named on the Debian/Ubuntu install page on jenkins.io, then apt update again. |
| Port forwarding starts but http://localhost:8080 doesn't load | Jenkins is not running, the instance is not online in SSM, or the local port is busy | systemctl status jenkins on the server; check Fleet Manager; use another local port such as 9090. |
| SessionManagerPlugin is not found | The Session Manager plugin is not installed on your laptop | Install it (AWS documentation, Install the Session Manager plugin for the AWS CLI). |
| permission denied while trying to connect to the Docker daemon socket | The jenkins user is not in the docker group, or Jenkins was not restarted after adding it | sudo usermod -aG docker jenkins, then sudo systemctl restart jenkins (or the agent service). |
| Unable to locate credentials in a build | No IAM role on the instance, or the build runs on a node without one | Attach jenkins-role (Actions, Security, Modify IAM role) and check sudo -u jenkins aws sts get-caller-identity. |
| denied: not authorized to perform ecr:InitiateLayerUpload | The role policy names the wrong repository, region or account | Check the EcrPushMyapp statement in Step 2. |
| tag invalid: The image tag already exists and is immutable | Pushing a tag that is already in ECR | Use the Jenkinsfile from Step 10, which skips the build when the tag exists. Never reuse tags such as latest. |
| InvalidInstanceId or AccessDenied on ssm SendCommand | app-private is offline in SSM, or its Name tag is not exactly app-private | Check Fleet Manager and the tag; see the [Session Manager guide](../02-website-on-ec2/02-session-manager.md). |
| EACCES errors in Test, or the next checkout can't delete node_modules | npm ran as root inside the container | Keep -u with id -u and id -g as in Step 10; clean once with sudo rm -rf the job's workspace folder under /var/lib/jenkins/workspace. |
| Scripts not permitted to use method | The Groovy sandbox blocked a method | Move the logic into an sh step, or approve it under Manage Jenkins, In-process Script Approval if you understand it. |
| The build doesn't start after a push | Webhook not delivered, trigger not ticked, or wrong branch | GitHub webhook Recent Deliveries; tick GitHub hook trigger for GITScm polling; Branches to build \*/main. |
| Webhook delivery shows 403 | The ALB rule blocked it, or the shared secret doesn't match | Check rule 10 (path /github-webhook/\*, priority above the IP and 403 rules) and the secret in both places. |
| Webhook delivery shows 404 or 302 | Payload URL is missing the trailing slash or has a typo | Use https://jenkins.example.com/github-webhook/ exactly. |
| jenkins-tg shows unhealthy, or the ALB returns 502 or 504 | jenkins-sg doesn't allow 8080 from alb-sg, or the health check path is wrong | Add the rule from 12.2; health check path /login, port 8080, success code 200. |
| It appears that your reverse proxy set up is broken | The Jenkins URL doesn't match the address you use | Manage Jenkins, System, Jenkins URL: https://jenkins.example.com/. |
| agent-1 stays offline | jenkins-sg doesn't allow 8080 from jenkins-agent-sg, wrong secret, or Use WebSocket not ticked | journalctl -u jenkins-agent on the agent; check the rule, the secret file and the node settings. |
| Builds wait with Waiting for next available executor | No node has the docker label, or built-in executors are 0 with no agent online | Bring agent-1 online or fix the label in agent { label 'docker' }. |
| Locked out after changing security | No user has Administer | On the server, edit /var/lib/jenkins/config.xml, set useSecurity to false, restart Jenkins, fix the matrix, then turn security on again. |
| Disk full, builds fail at random steps | Old builds, workspaces and Docker images | Keep buildDiscarder; run docker system prune -af on build nodes; grow the EBS volume. |
| Jenkins is slow or restarts by itself | Not enough memory for Jenkins and Docker builds | Use t3.medium or bigger, move builds to an agent, check sudo journalctl -u jenkins for OutOfMemoryError. |

### 22. Related guides

- [CI/CD with GitHub Actions on AWS](01-github-actions.md): the myapp tests, the OIDC role and the same deploy steps in GitHub Actions.
- [Docker on AWS](../05-containers/01-docker.md): the Dockerfile, ECR repository myapp and the container flags the deploy uses.
- [Nginx on AWS](../02-website-on-ec2/01-nginx-public-and-private.md): if Nginx still holds port 80 on app-private, stop it before deploying the container.
- [AWS load balancer setup guide](../02-website-on-ec2/05-load-balancer.md): lab-alb, alb-sg, listeners and target groups.
- [SSL certificate setup on AWS](../02-website-on-ec2/04-ssl-certificates.md) and the [Route 53 guide](../02-website-on-ec2/03-route-53.md): the certificate and the jenkins record for Step 12.
- [Session Manager](../02-website-on-ec2/02-session-manager.md): getting servers online in SSM, which port forwarding and Run Command need.
- [AWS Backup and snapshots](../03-storage-databases-monitoring/06-aws-backup-and-snapshots.md): the daily backup plan for jenkins-private.
- [ECS and EKS on AWS](../05-containers/03-ecs-and-eks.md): a cluster for Kubernetes agents.

### 23. Quick reference

**AWS pieces:** jenkins-private (Ubuntu 24.04, t3.medium, private-subnet-1a, jenkins-sg, jenkins-role), jenkins-agent-1 (jenkins-agent-sg, jenkins-agent-role), policy jenkins-deploy-myapp, ECR repository myapp, app-private tagged Name = app-private, optional jenkins-tg and three rules on lab-alb HTTPS:443, backup bucket bayazid-lab-jenkins-backups.

**Jenkins pieces:** admin user bayazid, credentials github-myapp and github-webhook-secret, job myapp-deploy (Pipeline script from SCM, \*/main, Jenkinsfile), node agent-1 with label docker, built-in node with 0 executors, library lab-lib.

**Paths on the server:**

| Path | What it is |
| --- | --- |
| /var/lib/jenkins | JENKINS_HOME: jobs, settings, plugins, credentials |
| /var/lib/jenkins/secrets/initialAdminPassword | The first unlock password |
| /var/lib/jenkins/workspace | Build workspaces (safe to delete when no build runs) |
| /etc/apt/sources.list.d/jenkins.list | The Jenkins package source |
| /usr/local/bin/jenkins-backup.sh | The nightly backup script |

**Useful commands:**

```bash
# Service
sudo systemctl status jenkins --no-pager
sudo systemctl restart jenkins
sudo journalctl -u jenkins -n 100 --no-pager

# Version of Jenkins and Java
apt-cache policy jenkins | head -3
java -version

# Open Jenkins from your laptop
aws ssm start-session --region ap-south-1 --target INSTANCE-ID \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["8080"],"localPortNumber":["8080"]}'

# Disk use of JENKINS_HOME
sudo du -sh /var/lib/jenkins/* | sort -h | tail
```

**Order to remember:** role and security group, private server, Java 21 then Jenkins LTS, Docker and the AWS CLI, port forwarding, unlock and suggested plugins, GitHub token, Jenkinsfile in the repository, Pipeline job, run and approve, webhook through the ALB (optional), rollback with a parameter, move builds to an agent, lock down security, back up JENKINS_HOME, update every few weeks.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: CI/CD with GitHub Actions](01-github-actions.md) · [Phase index](README.md) · [Next: Helm and Argo CD on EKS →](03-helm-and-argo-cd.md)

<!-- /github-only -->
