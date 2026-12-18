<!-- github-only -->

[Home](../../README.md) / [Phase 6: CI/CD and GitOps](README.md) / CI/CD with GitHub Actions

[← Previous: ECS and EKS](../05-containers/03-ecs-and-eks.md) · [Phase index](README.md) · [Next: Jenkins →](02-jenkins.md)

<!-- /github-only -->

# CI/CD with GitHub Actions

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 1 of 3** in Phase 6: CI/CD and GitOps\
> **Know first:** Docker, Git, the load balancer guide and Session Manager.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. What CI/CD is](#1-what-cicd-is)
  - [2. GitHub Actions basics](#2-github-actions-basics)
  - [3. Before you start](#3-before-you-start)
  - [4. The plan](#4-the-plan)
- [Part A: Put the app on GitHub and run CI](#part-a-put-the-app-on-github-and-run-ci)
  - [Step 1. Create the repository and push the app](#step-1-create-the-repository-and-push-the-app)
  - [Step 2. Write the CI workflow](#step-2-write-the-ci-workflow)
  - [Step 3. Watch it run and read the logs](#step-3-watch-it-run-and-read-the-logs)
  - [Step 4. Protect main so broken code can't be merged](#step-4-protect-main-so-broken-code-cant-be-merged)
- [Part B: Connect GitHub to AWS without keys (OIDC)](#part-b-connect-github-to-aws-without-keys-oidc)
  - [Step 5. Add GitHub as an identity provider in IAM](#step-5-add-github-as-an-identity-provider-in-iam)
  - [Step 6. Create the deploy role](#step-6-create-the-deploy-role)
  - [Step 7. Give the role only what it needs](#step-7-give-the-role-only-what-it-needs)
  - [Step 8. Store the settings in GitHub](#step-8-store-the-settings-in-github)
  - [Step 9. Test the connection](#step-9-test-the-connection)
- [Part C: Build, push and deploy](#part-c-build-push-and-deploy)
  - [Step 10. Get app-private ready](#step-10-get-app-private-ready)
  - [Step 11. The deploy workflow](#step-11-the-deploy-workflow)
  - [Step 12. Environments and manual approval](#step-12-environments-and-manual-approval)
  - [Step 13. Ship a change and watch it go live](#step-13-ship-a-change-and-watch-it-go-live)
- [Part D: Rollback, caching and other options](#part-d-rollback-caching-and-other-options)
  - [Step 14. Roll back to an earlier version](#step-14-roll-back-to-an-earlier-version)
  - [Step 15. Make runs faster with caching](#step-15-make-runs-faster-with-caching)
  - [Step 16. Optional: AWS CodeDeploy instead of Run Command](#step-16-optional-aws-codedeploy-instead-of-run-command)
  - [Step 17. Self-hosted runners](#step-17-self-hosted-runners)
- [Part E: Security, costs and troubleshooting](#part-e-security-costs-and-troubleshooting)
  - [18. Security tips](#18-security-tips)
  - [19. Costs](#19-costs)
  - [20. Troubleshooting](#20-troubleshooting)
  - [21. Related guides](#21-related-guides)
  - [22. Quick reference](#22-quick-reference)

<!-- /github-only -->

This guide sets up automatic testing and deploys for the myapp container from your Docker guide. Every push to GitHub runs the tests. Every change merged into main is built into an image, pushed to Amazon ECR and started on app-private behind lab-alb, with no SSH and no AWS access keys stored in GitHub. It uses the same names as your AWS lab in Mumbai (ap-south-1) and your other guides. Replace 123456789012 with your AWS account ID and YOUR-GITHUB-USER with your GitHub user name wherever they appear.

### 1. What CI/CD is

- **CI (continuous integration):** every push or pull request is checked automatically: lint, tests and a test build. A broken change is caught before it reaches main.
- **CD (continuous delivery or deployment):** every change that passes CI is packaged and shipped to a server the same way each time. Delivery stops for a person to approve; deployment goes all the way by itself.
- **Why it helps:** no more copying files or typing docker commands on the server by hand. Every release is repeatable, logged, and easy to roll back to an earlier image.

### 2. GitHub Actions basics

| Term | What it means |
| --- | --- |
| Workflow | A YAML file in .github/workflows/ in your repository. It says when to run and what to do. |
| Event (on:) | What starts the workflow: push, pull_request, workflow_dispatch (a Run workflow button), schedule and more. |
| Job | A group of steps that runs on one runner. Jobs run in parallel unless one needs another (needs:). |
| Step | One command (run:) or one ready-made action (uses:). Steps in a job run in order and share the same disk. |
| Runner | The machine that runs a job. ubuntu-latest is a fresh GitHub-hosted Linux VM for each job. You can also run your own (self-hosted). |
| Action | A reusable step from GitHub Marketplace, such as actions/checkout or aws-actions/configure-aws-credentials. |
| Secret | An encrypted value (Settings, Secrets and variables, Actions). Hidden in logs. Read it as secrets.NAME. |
| Variable | A plain setting that is not secret, such as the AWS region. Read it as vars.NAME. |
| Environment | A named target such as production, with its own secrets, branch limits and required reviewers. |
| Artifact / output | Files or small values one job passes to the next job. |

Expressions are written with a dollar sign and double curly braces, for example ${{ vars.AWS_REGION }}. GitHub fills them in before the step runs.

### 3. Before you start

- The lab from your study guide: lab-vpc, app-private in private-subnet-1a with EC2-SSM-Role, the NAT gateway, and lab-alb with web-tg (health check path /health), as in your load balancer guide.
- The Docker guide done up to Part D: the ECR repository myapp (tag mutability Immutable), and Docker plus the AWS CLI installed on app-private.
- EC2-SSM-Role has AmazonSSMManagedInstanceCore and AmazonEC2ContainerRegistryReadOnly, so app-private can take Run Command and pull from ECR.
- A GitHub account, git on your laptop, and Node.js 26 if you want to run the tests locally.
- The AWS CLI on your laptop signed in as bayazid-admin (only for the test commands in this guide).

### 4. The plan

This is the path every change takes:

1. You push a branch and open a pull request. The CI workflow runs lint and tests and builds the image as a test.
2. You merge into main. The deploy workflow runs the tests again.
3. GitHub proves who it is to AWS with OIDC and gets short-lived credentials for the role github-actions-deploy.
4. The workflow builds the image, tags it with the commit ID and pushes it to ECR.
5. The production environment waits for your approval (optional).
6. The workflow sends an SSM Run Command to app-private: log in to ECR, pull the new image, replace the container, check /health.
7. lab-alb keeps checking /health on web-tg and sends traffic to app-private again.

Why SSM Run Command: app-private has no public IP and you already reach it with Session Manager. Run Command uses the same SSM agent, so the deploy needs no SSH key, no open port 22 and no bastion.

## Part A: Put the app on GitHub and run CI

### Step 1. Create the repository and push the app

**1.1** On github.com, click New repository. Name: myapp. Choose Private or Public. Leave it empty (no README), and click Create repository.

**1.2** On your laptop, use the myapp folder from the Docker guide (package.json, server.js, Dockerfile, .dockerignore). Add a lint and a test script to package.json:

```json
{
  "name": "myapp",
  "version": "1.0.0",
  "main": "server.js",
  "scripts": {
    "start": "node server.js",
    "lint": "node --check server.js",
    "test": "node --test"
  }
}
```

node --check only checks the syntax. In a real project, use ESLint for lint (npm install --save-dev eslint) and point the lint script at it.

**1.3** Add a test. Create the file test/health.test.js:

```
const { test } = require("node:test");
const assert = require("node:assert");
const { spawn } = require("node:child_process");
test("GET /health returns ok", async () => {
  const server = spawn("node", ["server.js"], {
    env: { ...process.env, PORT: "3099" },
  });
  await new Promise((resolve) => setTimeout(resolve, 500));
  try {
    const res = await fetch("http://localhost:3099/health");
    assert.strictEqual(res.status, 200);
    assert.strictEqual(await res.text(), "ok\n");
  } finally {
    server.kill();
  }
});
```

**1.4** Create package-lock.json and run the checks locally. The workflows use npm ci, which needs this lock file:

```bash
cd ~/myapp
npm install
npm run lint
npm test
```

**1.5** Add a .gitignore and push:

```
printf "node_modules/\n.env\n*.pem\n" > .gitignore
git init -b main
git add .
git commit -m "First commit"
git remote add origin git@github.com:YOUR-GITHUB-USER/myapp.git
git push -u origin main
```

### Step 2. Write the CI workflow

This workflow runs on every pull request and every push. It does not touch AWS, so it needs no credentials. Create .github/workflows/ci.yml:

```
name: CI
on:
  pull_request:
  push:
    branches-ignore: [main] # main is tested by the deploy workflow
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with:
          node-version: 26
          cache: npm # reuses downloaded packages between runs
      - run: npm ci
      - run: npm run lint
      - run: npm test
  docker-build:
    needs: test
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v7
      - name: Build the image
        run: docker build -t myapp:ci .
      - name: Run it and check /health
        run: |
          docker run -d --name myapp -p 8080:3000 myapp:ci
          for i in 1 2 3 4 5 6 7 8 9 10; do
            curl -fsS http://localhost:8080/health && exit 0
            sleep 2
          done
          docker logs myapp
          exit 1
```

Version tags such as @v7 move forward over time. Before you copy a workflow, open each action's page on GitHub (for example github.com/actions/checkout) and use its newest major version.

Push it on a branch and open a pull request:

```bash
git checkout -b add-ci
git add .github
git commit -m "Add CI workflow"
git push -u origin add-ci
```

On GitHub, open the pull request that GitHub offers for add-ci.

### Step 3. Watch it run and read the logs

1. Open the repository, Actions tab. Click the CI run for your branch.
2. Click a job (test or docker-build) to see each step. Click a step to open its log.
3. A red cross means a step failed. The last lines of that step's log show why.
4. On the pull request page, the checks appear at the bottom. Merge only when they are green.

### Step 4. Protect main so broken code can't be merged

1. Repository Settings, Rules, Rulesets, New ruleset, New branch ruleset (or Settings, Branches, Add branch protection rule).
2. Name: protect-main. Enforcement status: Active. Target branches: Add target, Include default branch.
3. Tick Require a pull request before merging.
4. Tick Require status checks to pass, Add checks, and pick test and docker-build.
5. Tick Block force pushes. Click Create.

Now every change reaches main through a pull request with green checks. Rulesets on private repositories may need a paid GitHub plan; on public repositories they are free.

## Part B: Connect GitHub to AWS without keys (OIDC)

The old way was to create an IAM user with an access key and paste the key into GitHub secrets. That key never expires and works from anywhere if it leaks. With OIDC, GitHub gives each workflow run a signed token, and AWS swaps it for credentials that last about an hour and work only for the role you name, from the repository and branch you allow.

### Step 5. Add GitHub as an identity provider in IAM

1. Open IAM, Identity providers, Add provider.
2. Provider type: OpenID Connect.
3. Provider URL: https://token.actions.githubusercontent.com
4. Audience: sts.amazonaws.com
5. Click Add provider. You do this once per AWS account; every repository can use it.

Or with the AWS CLI:

```bash
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com
```

Older guides ask you to type a thumbprint. The console fills it in for you. AWS normally checks GitHub's certificate directly and uses the thumbprint only as a fallback ([IAM docs](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html)).

### Step 6. Create the deploy role

1. IAM, Roles, Create role.
2. Trusted entity type: Web identity. Identity provider: token.actions.githubusercontent.com. Audience: sts.amazonaws.com.
3. GitHub organization: YOUR-GITHUB-USER. GitHub repository: myapp. GitHub branch: main. Click Next.
4. Skip the permissions page for now (Step 7 adds an inline policy). Click Next.
5. Role name: github-actions-deploy. Click Create role.
6. Open the role, Trust relationships tab, Edit trust policy, and make it match the policy below. Click Update policy.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
          "token.actions.githubusercontent.com:sub": [
            "repo:YOUR-GITHUB-USER/myapp:ref:refs/heads/main",
            "repo:YOUR-GITHUB-USER/myapp:environment:production"
          ]
        }
      }
    }
  ]
}
```

**What the sub lines mean.** GitHub puts the place the run comes from into the token's sub claim. A job on the main branch sends repo:USER/myapp:ref:refs/heads/main. A job that uses an environment sends repo:USER/myapp:environment:production instead, so you need both lines (the deploy job in Step 11 uses the production environment). Pull requests and other branches match neither line, so they can never get these credentials.

**New repositories use a longer sub format.** GitHub says repositories created after 15 July 2026 send an immutable form that includes the numeric owner and repository IDs, for example repo:YOUR-GITHUB-USER@OWNER-ID/myapp@REPO-ID:ref:refs/heads/main. Older repositories keep the short form unless they opt in ([GitHub OIDC reference](https://docs.github.com/en/actions/reference/security/oidc)). If your repository is new, use the long form in both sub lines. Find the two IDs with the GitHub CLI:

```bash
gh api repos/YOUR-GITHUB-USER/myapp --jq '{repo_id: .id, owner_id: .owner.id}'
```

If you are not sure which form your repository sends, try the short form first. When the test in Step 9 fails with "Not authorized to perform sts:AssumeRoleWithWebIdentity", switch to the long form (see the troubleshooting table).

Never use a wildcard such as repo:\* or a sub condition left out. That would let any GitHub repository in the world use your role.

Copy the role ARN from the role's Summary, for example arn:aws:iam::123456789012:role/github-actions-deploy.

### Step 7. Give the role only what it needs

Open github-actions-deploy, Permissions tab, Add permissions, Create inline policy, JSON tab. Paste this, then name it deploy-myapp and click Create policy:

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

The role can push only to myapp, and can run commands only on a server tagged Name = app-private, only with the AWS-RunShellScript document. It can't create servers, read other repositories or change IAM.

### Step 8. Store the settings in GitHub

None of these values is a secret, so store them as variables. Repository Settings, Secrets and variables, Actions, Variables tab, New repository variable:

| Name | Value |
| --- | --- |
| AWS_REGION | ap-south-1 |
| AWS_ROLE_ARN | arn:aws:iam::123456789012:role/github-actions-deploy |
| ECR_REPOSITORY | myapp |
| APP_INSTANCE_NAME | app-private |
| APP_URL | http:// plus the DNS name of lab-alb, or your domain from the Route 53 guide |

Use the Secrets tab only for real secrets, such as a database password or an API key your build needs. Secrets are hidden in logs and are not given to workflows started from pull requests of forked repositories. App secrets the running container needs belong in AWS (Parameter Store or Secrets Manager), not in GitHub.

### Step 9. Test the connection

Create .github/workflows/aws-test.yml on main (through a pull request), then run it from the Actions tab, AWS connection test, Run workflow:

```
name: AWS connection test
on:
  workflow_dispatch:
permissions:
  id-token: write # lets the job ask GitHub for an OIDC token
  contents: read
jobs:
  whoami:
    runs-on: ubuntu-latest
    steps:
      - uses: aws-actions/configure-aws-credentials@v6
        with:
          role-to-assume: ${{ vars.AWS_ROLE_ARN }}
          aws-region: ${{ vars.AWS_REGION }}
      - run: aws sts get-caller-identity
```

The log shows an Arn like arn:aws:sts::123456789012:assumed-role/github-actions-deploy/GitHubActions. If it fails, see the troubleshooting table in section 20. You can delete this workflow once it works.

## Part C: Build, push and deploy

### Step 10. Get app-private ready

1. Check that SSM sees the server: Systems Manager, Fleet Manager (or Session Manager, Start session). app-private must be listed as online. If not, fix it first with your Session Manager guide.
2. Check the tag: EC2, Instances, app-private, Tags tab. Name must be exactly app-private, because the policy in Step 7 matches it.
3. Connect with Session Manager and check: docker --version, aws --version, and sudo docker ps.
4. If Nginx from the Nginx guide still runs on app-private and holds port 80, stop it: sudo systemctl disable --now nginx.
5. Check EC2-SSM-Role has AmazonEC2ContainerRegistryReadOnly (Docker guide, Step 11).

Test Run Command from your laptop before GitHub uses it:

```bash
ID=$(aws ec2 describe-instances --region ap-south-1 \
  --filters "Name=tag:Name,Values=app-private" "Name=instance-state-name,Values=running" \
  --query "Reservations[0].Instances[0].InstanceId" --output text)
CMD=$(aws ssm send-command --region ap-south-1 \
  --instance-ids "$ID" \
  --document-name AWS-RunShellScript \
  --parameters 'commands=["docker ps","aws --version"]' \
  --query Command.CommandId --output text)
sleep 5
aws ssm get-command-invocation --region ap-south-1 \
  --command-id "$CMD" --instance-id "$ID" \
  --query "[Status, StandardOutputContent, StandardErrorContent]" --output text
```

Run Command runs as root, so docker works without sudo. If aws is not found but works in your Session Manager shell, it is installed with snap: the deploy script below adds /snap/bin to PATH for that reason.

### Step 11. The deploy workflow

This is the full sample. Create .github/workflows/deploy.yml and merge it into main through a pull request. It runs on every push to main, and also has a Run workflow button with an optional image tag for rollbacks (Step 14).

```yaml
name: Deploy to app-private
on:
  push:
    branches: [main]
  workflow_dispatch:
    inputs:
      image_tag:
        description: "Existing image tag to deploy (leave empty to build this commit)"
        required: false
        type: string
permissions:
  id-token: write
  contents: read
# Only one deploy at a time; a new one waits for the running one
concurrency:
  group: deploy-production
  cancel-in-progress: false
env:
  AWS_REGION: ${{ vars.AWS_REGION }}
  ECR_REPOSITORY: ${{ vars.ECR_REPOSITORY }}
  APP_INSTANCE_NAME: ${{ vars.APP_INSTANCE_NAME }}
jobs:
  test:
    if: inputs.image_tag == ''
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with:
          node-version: 26
          cache: npm
      - run: npm ci
      - run: npm run lint
      - run: npm test
  build:
    needs: test
    if: ${{ !failure() && !cancelled() }} # also runs when test was skipped
    runs-on: ubuntu-latest
    timeout-minutes: 20
    outputs:
      image_tag: ${{ steps.tag.outputs.image_tag }}
    steps:
      - uses: actions/checkout@v7
      - name: Choose the image tag
        id: tag
        env:
          INPUT_TAG: ${{ inputs.image_tag }}
        run: |
          TAG="$INPUT_TAG"
          if [ -z "$TAG" ]; then TAG="${GITHUB_SHA::12}"; fi
          echo "image_tag=$TAG" >> "$GITHUB_OUTPUT"
          echo "Image tag: $TAG"
      - uses: aws-actions/configure-aws-credentials@v6
        with:
          role-to-assume: ${{ vars.AWS_ROLE_ARN }}
          aws-region: ${{ vars.AWS_REGION }}
      - name: Log in to ECR
        id: ecr
        uses: aws-actions/amazon-ecr-login@v2
      - name: Check whether the image is already in ECR
        id: exists
        env:
          TAG: ${{ steps.tag.outputs.image_tag }}
        run: |
          if aws ecr describe-images --repository-name "$ECR_REPOSITORY" \
               --image-ids imageTag="$TAG" > /dev/null 2>&1; then
            echo "found=true" >> "$GITHUB_OUTPUT"
          else
            echo "found=false" >> "$GITHUB_OUTPUT"
          fi
      - name: Stop if a requested tag is missing
        if: inputs.image_tag != '' && steps.exists.outputs.found == 'false'
        run: |
          echo "That image tag is not in ECR. Pick one from the repository's Images list."
          exit 1
      - uses: docker/setup-buildx-action@v4
        if: steps.exists.outputs.found == 'false'
      - name: Build and push
        if: steps.exists.outputs.found == 'false'
        uses: docker/build-push-action@v7
        with:
          context: .
          platforms: linux/amd64
          push: true
          provenance: false
          tags: ${{ steps.ecr.outputs.registry }}/${{ env.ECR_REPOSITORY }}:${{ steps.tag.outputs.image_tag }}
          cache-from: type=gha
          cache-to: type=gha,mode=max
  deploy:
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 15
    environment:
      name: production
      url: ${{ vars.APP_URL }}
    steps:
      - uses: aws-actions/configure-aws-credentials@v6
        with:
          role-to-assume: ${{ vars.AWS_ROLE_ARN }}
          aws-region: ${{ vars.AWS_REGION }}
      - name: Find app-private
        id: instance
        run: |
          ID=$(aws ec2 describe-instances \
            --filters "Name=tag:Name,Values=$APP_INSTANCE_NAME" "Name=instance-state-name,Values=running" \
            --query "Reservations[0].Instances[0].InstanceId" --output text)
          if [ -z "$ID" ] || [ "$ID" = "None" ]; then
            echo "No running server named $APP_INSTANCE_NAME"; exit 1
          fi
          echo "id=$ID" >> "$GITHUB_OUTPUT"
      - name: Deploy with SSM Run Command
        env:
          INSTANCE_ID: ${{ steps.instance.outputs.id }}
          TAG: ${{ needs.build.outputs.image_tag }}
        run: |
          ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
          REGISTRY="$ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com"
          IMAGE="$REGISTRY/$ECR_REPOSITORY:$TAG"
          cat > commands.json <<EOF
          {"commands": [
            "set -e",
            "export PATH=\$PATH:/snap/bin",
            "aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $REGISTRY",
            "docker pull $IMAGE",
            "docker rm -f myapp || true",
            "docker run -d --name myapp -p 80:3000 --restart unless-stopped --memory 512m --log-opt max-size=10m --log-opt max-file=3 $IMAGE",
            "for i in 1 2 3 4 5 6 7 8 9 10; do curl -fsS http://localhost/health && exit 0; sleep 3; done; docker logs --tail 50 myapp; exit 1"
          ]}
          EOF
          CMD_ID=$(aws ssm send-command \
            --instance-ids "$INSTANCE_ID" \
            --document-name AWS-RunShellScript \
            --comment "Deploy myapp $TAG" \
            --timeout-seconds 600 \
            --parameters file://commands.json \
            --query Command.CommandId --output text)
          echo "SSM command: $CMD_ID"
          for i in $(seq 1 60); do
            STATUS=$(aws ssm get-command-invocation --command-id "$CMD_ID" \
              --instance-id "$INSTANCE_ID" --query Status --output text 2>/dev/null || echo Pending)
            case "$STATUS" in
              Pending|InProgress|Delayed) sleep 5 ;;
              *) break ;;
            esac
          done
          aws ssm get-command-invocation --command-id "$CMD_ID" --instance-id "$INSTANCE_ID" \
            --query "[StandardOutputContent, StandardErrorContent]" --output text
          if [ "$STATUS" != "Success" ]; then
            echo "Deploy failed with status $STATUS"; exit 1
          fi
          echo "Deployed $IMAGE"
```

**What each part does:**

- **permissions: id-token: write** lets jobs ask for the OIDC token. Without it, configure-aws-credentials can't log in.
- **concurrency** stops two deploys from replacing the container at the same time.
- **test** runs lint and tests. It is skipped when you deploy an existing tag by hand.
- **build** tags the image with the first 12 characters of the commit ID. Your ECR repository is Immutable, so a tag can never be overwritten, and every image points back to one exact commit. If the image already exists (for example when you re-run an old run), it skips the build instead of failing.
- **platforms: linux/amd64** matches t3 servers. Use linux/arm64 if app-private is a Graviton (t4g) server.
- **deploy** works out the registry address itself from the account ID. It does not pass it from the build job, because GitHub drops job outputs that look like they hold a hidden value such as the account ID.
- **The SSM commands** log in to ECR with the server's role, pull, replace the container with the same flags as the Docker guide, and check /health. If /health doesn't answer within about 30 seconds, the command fails, the job turns red, and you see the container's last log lines in the job log.
- **Inputs and outputs go through env:** instead of straight into run: scripts. This stops a crafted value (such as a branch name) from being run as a shell command.

The container's name, ports and memory limit come from your Docker guide, Step 12. If you changed them there, change them here too.

### Step 12. Environments and manual approval

An environment adds a gate in front of the deploy job.

1. Repository Settings, Environments, New environment. Name: production (must match environment: name in deploy.yml). Click Configure environment.
2. Tick Required reviewers and add yourself. The deploy job then waits until you click Review deployments, Approve and deploy.
3. Optional: Wait timer, to pause a set number of minutes before the deploy starts.
4. Deployment branches and tags: Selected branches and tags, Add deployment branch or tag rule, main. Only main can deploy to production.
5. Click Save protection rules.

Required reviewers are free on public repositories. On private repositories some protection rules need a paid GitHub plan; check the Environments page in GitHub Docs for your plan. If you can't use them, the deploy still works without the approval step.

For a staging server later, add a second environment (staging), a second sub line in the trust policy (repo:YOUR-GITHUB-USER/myapp:environment:staging), and a deploy-staging job that runs before production.

### Step 13. Ship a change and watch it go live

1. Change the greeting in server.js, for example to Hello from CI/CD.
2. Commit on a branch, push, and open a pull request. CI runs. Merge when it is green.
3. Actions tab, Deploy to app-private. Watch test, then build, then deploy.
4. If you set required reviewers, click Review deployments, tick production, Approve and deploy.
5. When deploy turns green, open the APP_URL link on the run's page (or the lab-alb DNS name). You see the new greeting.
6. In ECR, myapp, Images: the new tag is the commit ID. In Systems Manager, Run Command, Command history: the deploy command and its output.

With one server in web-tg there are a few seconds of downtime while the container is replaced. With two app servers, deploy to one at a time (run the SSM command per instance, waiting for web-tg to show healthy in between), or move to ECS with rolling deploys later (ECS and EKS guide).

## Part D: Rollback, caching and other options

### Step 14. Roll back to an earlier version

Every deployed version is still in ECR under its commit ID, so a rollback is a deploy of an older tag. No rebuild is needed.

1. ECR, myapp, Images. Copy the tag of the last good image (or find the commit ID on GitHub, Commits, and take its first 12 characters).
2. Actions, Deploy to app-private, Run workflow. Branch: main. Image tag: paste the tag. Click Run workflow.
3. test is skipped, build finds the image already in ECR and skips the build, deploy starts that image.

By hand, if GitHub is down: connect to app-private with Session Manager and run the docker pull and docker run commands from the Docker guide, Step 12.5, with the old tag.

Then fix the bug with a normal pull request. The next merge into main deploys the fix as usual. Keep your ECR lifecycle rule (Docker guide, 10.5) at 10 or more images so there is always something to roll back to.

### Step 15. Make runs faster with caching

- **npm packages:** cache: npm in actions/setup-node saves the npm download cache between runs, keyed on package-lock.json.
- **Docker layers:** cache-from and cache-to: type=gha in the build step save image layers in the GitHub Actions cache. When only server.js changes, the base image and npm layers are reused.
- **Layer order in the Dockerfile:** copy package\*.json and install dependencies before COPY . . (as your Docker guide already does), so the dependency layer only rebuilds when packages change.
- **Other dependencies:** for anything else, use actions/cache with a key from a hash of the lock file, for example key: deps-${{ hashFiles('composer.lock') }} for a PHP project.

The GitHub Actions cache has a size limit per repository and removes old entries by itself. If a build behaves oddly, delete the caches under Actions, Caches and run again.

### Step 16. Optional: AWS CodeDeploy instead of Run Command

CodeDeploy is AWS's own deploy service. It is worth learning when you have several servers or an Auto Scaling group, because it can deploy one server at a time, take each one out of the load balancer while it updates, and roll back by itself when a health check fails. For one lab server, Run Command is simpler.

The outline, if you want to try it:

1. Install the CodeDeploy agent on app-private (it downloads from an S3 bucket in ap-south-1 through the NAT gateway), and add the AmazonEC2RoleforAWSCodeDeploy policy (or an S3 read policy for your bundle bucket) to EC2-SSM-Role.
2. Create an IAM service role for CodeDeploy with the AWSCodeDeployRole policy.
3. CodeDeploy, Applications, Create application (Compute platform: EC2/On-premises), then a deployment group that targets instances tagged Name = app-private, with In-place deployment and the load balancer web-tg ticked.
4. Add an appspec.yml and small scripts to the repository (example below). The workflow zips them, uploads the zip to S3 and calls aws deploy create-deployment.
5. Give github-actions-deploy permission to put the zip in that bucket and to create deployments for this application.

```
# appspec.yml
version: 0.0
os: linux
hooks:
  ApplicationStop:
    - location: scripts/stop.sh
      timeout: 60
  ApplicationStart:
    - location: scripts/start.sh # docker pull and docker run, as in Step 11
      timeout: 300
  ValidateService:
    - location: scripts/health.sh # curl http://localhost/health
      timeout: 120
```

### Step 17. Self-hosted runners

A self-hosted runner is your own server that picks up jobs instead of GitHub's VMs. You need one only when jobs must reach private resources directly or need special hardware. Never attach a self-hosted runner to a public repository: anyone who opens a pull request could run code on your server. For this lab, GitHub-hosted runners plus OIDC and Run Command are the safer choice.

## Part E: Security, costs and troubleshooting

### 18. Security tips

- **No long-lived keys.** Use OIDC roles. If an old AWS access key sits in GitHub secrets, delete the secret and deactivate the key in IAM.
- **Tight trust policy.** Match the sub claim to one repository and to main or the production environment. Never a wildcard over the whole repository name.
- **Least privilege.** Keep permissions: at the top of each workflow, and give id-token: write only to workflows that talk to AWS.
- **Pin actions.** At least pin a major version from a trusted publisher. For the strictest setup, pin the full commit ID (uses: owner/action@\<40-character commit ID\>) and let Dependabot update it.
- **Keep actions up to date.** Add .github/dependabot.yml with package-ecosystem: github-actions so you get pull requests for new versions.
- **Never echo secrets** or write them into files that become artifacts or images.
- **Pass untrusted values through env:** (branch names, pull request titles, inputs), never straight into a run: script.
- **Protect production** with a required reviewer and the main-only deployment branch rule.
- **Audit trail.** CloudTrail records each AssumeRoleWithWebIdentity and SendCommand call, and Run Command keeps the output of every deploy.

### 19. Costs

- **GitHub Actions:** standard GitHub-hosted runners are free for public repositories. Private repositories get a monthly allowance of minutes that depends on your plan; see Settings, Billing and plans for what you have used.
- **ECR:** charged per GB stored and for data out. The lifecycle rule from the Docker guide keeps it small. Images pulled by app-private also travel through the NAT gateway, which charges per GB.
- **IAM, OIDC and STS:** no charge.
- **Systems Manager Run Command:** check the Systems Manager pricing page for your region before relying on it at scale.

I did not check current prices for this guide, so check each service's pricing page before you plan a budget.

### 20. Troubleshooting

| What you see | Likely cause | Fix |
| --- | --- | --- |
| Credentials could not be loaded, or Could not load credentials from any providers | The job has no permission to ask for an OIDC token | Add permissions: id-token: write (and contents: read) to the workflow or the job. |
| Not authorized to perform sts:AssumeRoleWithWebIdentity | The token's sub or aud does not match the trust policy | Check the repository name and owner spelling, the branch, that the repository is new and needs the long sub form with owner and repository IDs (Step 6), and that jobs with environment: production have the environment line in the trust policy (Step 6). |
| No OpenIDConnect provider found in your account | Step 5 not done, or done in another AWS account | Add the provider in the account that owns github-actions-deploy. |
| denied: User ... is not authorized to perform ecr:InitiateLayerUpload | The role policy is missing ECR actions or names the wrong repository or region | Check the EcrPushMyapp statement in Step 7: region ap-south-1, repository myapp, your account ID. |
| tag invalid: The image tag ... already exists ... immutable | Pushing a tag that is already in ECR | Use the workflow from Step 11, which skips the build when the tag exists. Never reuse tags such as latest with an immutable repository. |
| InvalidInstanceId on send-command | app-private is not managed by SSM, is stopped, or is in another region | Check Fleet Manager shows it online, the SSM agent runs, EC2-SSM-Role is attached and the NAT route works (Session Manager guide). |
| AccessDenied on ssm:SendCommand | The Name tag is not exactly app-private, or the document statement is missing | Fix the tag on the server or the condition in Step 7. |
| Deploy job: Status Failed, with aws: command not found | The AWS CLI is not installed or not in PATH on app-private | Install it (sudo snap install aws-cli --classic); the script adds /snap/bin to PATH. |
| no basic auth credentials or pull access denied on docker pull | EC2-SSM-Role can't read from ECR, or the ECR login failed | Attach AmazonEC2ContainerRegistryReadOnly to EC2-SSM-Role and check the registry address. |
| Bind for 0.0.0.0:80 failed: port is already allocated | Nginx or another container is using port 80 | sudo systemctl disable --now nginx, or docker ps to find and remove the other container. |
| health check failed in the SSM output | The app crashed or listens on another port | Read the docker logs lines in the job log. Check the app listens on 3000 and -p 80:3000. |
| The ALB shows 502 or web-tg shows unhealthy after a green deploy | The ALB checks before the container is ready, or a security group is wrong | Wait a minute; check web-tg targets, port 80 and path /health, and the alb-sg to web-target-sg rule. |
| Skip output ... since it may contain secret | A job output holds a value GitHub hides, such as the account ID | Pass only the image tag between jobs and work out the registry in the deploy job, as Step 11 does. |
| Dependencies lock file is not found | cache: npm and npm ci need package-lock.json | Run npm install locally and commit package-lock.json. |
| The workflow never starts | The file is not in .github/workflows/, the YAML is invalid, or the branch filter doesn't match | Check the path and the Actions tab for a YAML error; for workflow_dispatch the file must be on the default branch. |
| The deploy job waits and does nothing | The production environment needs approval | Open the run and click Review deployments. |
| exec format error when the container starts | Image built for ARM, server is x86 (or the other way) | Set platforms: linux/amd64 (or linux/arm64 for t4g) in the build step. |

### 21. Related guides

- **Docker on AWS, step by step:** the Dockerfile, ECR repository and container flags this guide deploys.
- **Session Manager (zero trust access):** getting app-private online in SSM, which Run Command needs.
- **AWS load balancer setup guide:** lab-alb, web-tg and the /health check.
- **Route 53 and SSL guides:** a domain and HTTPS for APP_URL.
- **CloudWatch guide:** alarms on web-tg's unhealthy host count, so a bad deploy pages you.
- **Terraform, ECS and EKS, Kubernetes guides:** the next steps after this one (infrastructure from code, and rolling deploys without downtime).

### 22. Quick reference

**Files in the repository:**

```
myapp/
  .github/workflows/ci.yml # lint, test, test build on every pull request
  .github/workflows/deploy.yml # build, push to ECR, deploy to app-private
  test/health.test.js
  Dockerfile
  .dockerignore
  package.json
  package-lock.json
  server.js
```

**AWS pieces:** OIDC provider token.actions.githubusercontent.com, role github-actions-deploy (trust: main and environment production; policy deploy-myapp), ECR repository myapp, app-private tagged Name = app-private with EC2-SSM-Role.

**GitHub pieces:** variables AWS_REGION, AWS_ROLE_ARN, ECR_REPOSITORY, APP_INSTANCE_NAME, APP_URL; environment production with required reviewers; ruleset protect-main.

**Useful commands:**

```bash
# Which images are in ECR
aws ecr describe-images --repository-name myapp --region ap-south-1 \
  --query "sort_by(imageDetails,&imagePushedAt)[-5:].imageTags" --output text
# Last deploy commands on app-private
aws ssm list-commands --region ap-south-1 --max-results 5 \
  --query "Commands[].[CommandId,Comment,Status]" --output table
# What is running on app-private (in a Session Manager shell)
sudo docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}"
```

**Order to remember:** push the app to GitHub, add CI and protect main, add the OIDC provider, create github-actions-deploy with a tight trust policy and a small policy, store the variables, test with get-caller-identity, check app-private in SSM, add deploy.yml, add the production environment, merge and watch it deploy, roll back by running the workflow with an old tag.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: ECS and EKS](../05-containers/03-ecs-and-eks.md) · [Phase index](README.md) · [Next: Jenkins →](02-jenkins.md)

<!-- /github-only -->
