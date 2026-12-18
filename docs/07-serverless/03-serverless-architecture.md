<!-- github-only -->

[Home](../../README.md) / [Phase 7: Serverless and event-driven](README.md) / Serverless architecture

[← Previous: SQS and SNS](02-sqs-and-sns.md) · [Phase index](README.md) · [Next: Prometheus and Grafana →](../08-observability-reliability/01-prometheus-and-grafana.md)

<!-- /github-only -->

# Serverless architecture

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 3 of 3** in Phase 7: Serverless and event-driven\
> **Know first:** Lambda, DynamoDB, SQS and SNS, S3 and CloudFront, and CI/CD.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Part A: What serverless means](#part-a-what-serverless-means)
  - [1. Serverless in plain words](#1-serverless-in-plain-words)
  - [2. When serverless fits, and when EC2 or containers fit better](#2-when-serverless-fits-and-when-ec2-or-containers-fit-better)
  - [3. Common serverless patterns](#3-common-serverless-patterns)
  - [4. The Lab Orders architecture](#4-the-lab-orders-architecture)
- [Part B: Set up your laptop](#part-b-set-up-your-laptop)
  - [Step 1. Install the tools](#step-1-install-the-tools)
  - [Step 2. Create the project](#step-2-create-the-project)
- [Part C: Write the app](#part-c-write-the-app)
  - [Step 3. The SAM template](#step-3-the-sam-template)
  - [Step 4. The API functions](#step-4-the-api-functions)
  - [Step 5. The background worker (SQS)](#step-5-the-background-worker-sqs)
  - [Step 6. The workflow (Step Functions)](#step-6-the-workflow-step-functions)
  - [Step 7. The scheduled job](#step-7-the-scheduled-job)
  - [Step 8. The website](#step-8-the-website)
- [Part D: Test locally, then deploy](#part-d-test-locally-then-deploy)
  - [Step 9. Validate and build](#step-9-validate-and-build)
  - [Step 10. Run functions on your laptop with sam local](#step-10-run-functions-on-your-laptop-with-sam-local)
  - [Step 11. First deploy](#step-11-first-deploy)
  - [Step 12. Upload the website and create a test user](#step-12-upload-the-website-and-create-a-test-user)
  - [Step 13. Test the whole app](#step-13-test-the-whole-app)
  - [Step 14. Faster changes with sam sync](#step-14-faster-changes-with-sam-sync)
- [Part E: Deploy with GitHub Actions](#part-e-deploy-with-github-actions)
  - [Step 15. Create the pipeline roles with sam pipeline bootstrap](#step-15-create-the-pipeline-roles-with-sam-pipeline-bootstrap)
  - [Step 16. The deploy workflow](#step-16-the-deploy-workflow)
  - [Step 17. Other ways to write the infrastructure](#step-17-other-ways-to-write-the-infrastructure)
- [Part F: Run it well](#part-f-run-it-well)
  - [18. Observability: logs, traces and metrics](#18-observability-logs-traces-and-metrics)
  - [19. Security](#19-security)
  - [20. Performance: cold starts, memory and concurrency](#20-performance-cold-starts-memory-and-concurrency)
  - [21. Cost model and limits in plain words](#21-cost-model-and-limits-in-plain-words)
  - [22. Clean up](#22-clean-up)
  - [23. Troubleshooting](#23-troubleshooting)
  - [24. Related guides](#24-related-guides)
  - [25. Quick reference](#25-quick-reference)

<!-- /github-only -->

This guide designs and builds a whole serverless app on AWS, not just one function. You build Lab Orders: a small shop where a signed-in user places an order from a web page, the order is saved, a confirmation job runs in the background, a payment workflow runs in several steps, and a report runs every night. Every piece is a managed service, so there is no server to patch, and the whole app is one AWS SAM template that you deploy from your laptop and later from GitHub Actions.

It uses your lab region, Mumbai (ap-south-1), and builds on your other guides instead of repeating them: [AWS Lambda, step by step](01-lambda.md), [DynamoDB on AWS, step by step](../03-storage-databases-monitoring/04-dynamodb.md), [SQS and SNS on AWS, step by step](02-sqs-and-sns.md), [S3 and CloudFront on AWS, step by step](../03-storage-databases-monitoring/01-s3-and-cloudfront.md) and [CI/CD with GitHub Actions on AWS, step by step](../06-cicd-gitops/01-github-actions.md). Replace 123456789012 with your AWS account ID and YOUR-GITHUB-USER with your GitHub user name wherever they appear.

Versions and features were checked on AWS's own documentation on December 15, 2026. No prices are quoted: check each pricing page before you plan a budget.

## Part A: What serverless means

### 1. Serverless in plain words

- **No servers to run.** You never pick an instance, patch an OS or plan disk space. AWS runs the machines; you send code and settings.
- **Pay for use.** Most serverless services charge per request, per millisecond of run time, per message or per GB stored. When nobody uses the app, the bill is close to zero (storage and a few fixed items aside).
- **Scales by itself.** Ten requests or ten thousand: Lambda starts more copies of your function, and DynamoDB, SQS and API Gateway grow with the load, up to account limits.
- **Built from managed parts.** A serverless app is mostly wiring: API Gateway receives the request, Lambda runs your code, DynamoDB stores data, SQS and EventBridge carry messages, Step Functions runs multi-step work.
- **Event driven.** Code runs because something happened: an HTTP request, a file landing in S3, a message in a queue, a schedule, a database change.

### 2. When serverless fits, and when EC2 or containers fit better

| Question | Serverless (Lambda and friends) | Containers (ECS, EKS) | EC2 |
| --- | --- | --- | --- |
| Traffic shape | Spiky, unpredictable, or quiet most of the day | Steady, medium to high | Steady, high, long-running |
| Run time per request | Short (seconds to a few minutes) | Any | Any |
| Ops work | Lowest: no OS, no cluster | Medium: images, tasks, scaling rules | Highest: OS, patches, disks, scaling |
| Cost when idle | Close to zero | You pay for running tasks | You pay for running instances |
| Cost at constant high load | Can be higher than containers | Usually lower | Usually lowest per unit |
| Long connections (WebSockets, streaming) | Possible with API Gateway WebSocket APIs or response streaming, with limits | Natural fit | Natural fit |
| Special needs (GPU, custom kernel, big local disk) | No | Partly (GPU on EC2-backed ECS or EKS) | Yes |
| Existing app (Laravel, Next.js server) | Needs changes, or a container image on Lambda | Runs as is in a container | Runs as is |

A common mix: the website and API are serverless, a heavy background job runs on ECS, and the database is DynamoDB or RDS. Pick per part of the app, not for the whole company.

### 3. Common serverless patterns

| Pattern | How it is built | Example in Lab Orders |
| --- | --- | --- |
| API backend | API Gateway (HTTP API) calls Lambda, Lambda reads and writes DynamoDB | GET /orders, POST /orders |
| Event driven | A service publishes an event; rules on EventBridge send it to whoever cares. The sender does not know the receivers. | OrderPlaced event on the lab-orders bus |
| Fan-out | One event goes to several targets at once (EventBridge rule targets or SNS to several SQS queues) | OrderPlaced goes to the email queue and to the payment workflow |
| Queue-based background work | SQS holds jobs; a Lambda worker takes them in batches; failures go to a dead-letter queue | Order confirmation email worker |
| Scheduled jobs | EventBridge Scheduler runs a Lambda on a cron or rate, in your time zone | Nightly order report at 11 PM Dhaka time |
| Workflow (orchestration) | Step Functions runs steps in order with retries, branches and error handling | Validate order, take payment, mark PAID or FAILED |
| Static frontend | S3 holds the files, CloudFront serves them over HTTPS worldwide | The Lab Orders web page |

Two words you will meet: choreography is when services react to events on their own (EventBridge fan-out); orchestration is when one coordinator tells each step what to do (Step Functions). Lab Orders uses both.

### 4. The Lab Orders architecture

This is what you build, end to end:

1. The user opens the website, served by CloudFront from a private S3 bucket.
2. Sign in redirects to the Amazon Cognito managed login page. Cognito sends the user back with a code, and the page swaps it for tokens (authorization code flow with PKCE).
3. The page calls the HTTP API with the access token. API Gateway checks the token itself (JWT authorizer) before any Lambda runs.
4. POST /orders runs the create-order function: it saves the order in DynamoDB with status NEW and puts an OrderPlaced event on the EventBridge bus lab-orders-bus.
5. Rule 1 sends OrderPlaced to the SQS queue lab-orders-email. The email-worker function reads it in batches and sends the confirmation (simulated with a log line). Failed messages go to a dead-letter queue.
6. Rule 2 starts the Step Functions workflow lab-order-workflow: validate the order, take a pretend payment, then write PAID or FAILED straight to DynamoDB.
7. GET /orders and GET /orders/{id} run the orders-read function, which can only read the table.
8. EventBridge Scheduler runs the daily-report function every night at 11 PM Asia/Dhaka.
9. Logs, metrics and traces go to CloudWatch and X-Ray through Powertools for AWS Lambda.

| Piece | Name (dev stage) | Service |
| --- | --- | --- |
| Website | bucket lab-orders-web-123456789012-dev, a CloudFront distribution | S3, CloudFront with origin access control |
| Sign-in | user pool lab-orders-users-dev, app client lab-orders-web | Amazon Cognito (Essentials plan, managed login) |
| API | HTTP API with a JWT authorizer | API Gateway |
| Functions | lab-orders-read-dev, lab-orders-create-dev, lab-orders-validate-dev, lab-orders-charge-dev, lab-orders-email-worker-dev, lab-orders-daily-report-dev | Lambda, Python 3.14, arm64 |
| Data | table lab-orders-dev (pk, sk) | DynamoDB on-demand |
| Events | bus lab-orders-bus-dev | EventBridge |
| Background jobs | queues lab-orders-email-dev and lab-orders-email-dlq-dev | SQS |
| Workflow | state machine lab-order-workflow-dev | Step Functions (Standard) |
| Schedule | lab-orders-daily-report-dev | EventBridge Scheduler |
| Infrastructure as code | stack lab-orders-dev | AWS SAM on CloudFormation |

Every name ends with the stage (dev or prod), so you can deploy two copies side by side from the same template.

## Part B: Set up your laptop

### Step 1. Install the tools

You need the AWS CLI v2, the AWS SAM CLI, Python 3.14 (the same version as the Lambda runtime), Docker (for sam local) and git.

**1.1** AWS CLI: you have it from your earlier guides. Check that it is signed in as bayazid-admin and points at Mumbai:

```bash
aws sts get-caller-identity
aws configure get region # should print ap-south-1
```

**1.2** AWS SAM CLI. On Linux (x86_64), from AWS's installer:

```bash
curl -L -o /tmp/sam.zip https://github.com/aws/aws-sam-cli/releases/latest/download/aws-sam-cli-linux-x86_64.zip
unzip -q /tmp/sam.zip -d /tmp/sam-installation
sudo /tmp/sam-installation/install
sam --version
```

On macOS use the .pkg installer from the SAM CLI install page in the AWS docs, or brew install aws-sam-cli. On Windows use the .msi installer. Any recent version works for this guide.

**1.3** Python 3.14: python3.14 --version. sam build uses your local Python to install packages, so it must match the runtime. If you can't install 3.14, add --use-container to sam build and it builds inside an AWS build image instead.

**1.4** Docker: docker --version, and make sure the Docker daemon is running (sam local starts your functions in containers).

### Step 2. Create the project

You could start from sam init (it offers ready templates), but here you write the files yourself so you know every line. Create this layout:

```
lab-orders/
  template.yaml
  samconfig.toml
  statemachine/order.asl.json
  src/orders_read/app.py
  src/create_order/app.py
  src/validate_order/app.py
  src/charge_payment/app.py
  src/email_worker/app.py
  src/daily_report/app.py
  events/create-order.json
  events/validate.json
  web/index.html
  web/app.js
  scripts/upload-web.sh
  .github/workflows/deploy.yml
```

```bash
mkdir -p ~/lab-orders && cd ~/lab-orders
mkdir -p statemachine events web scripts .github/workflows
for f in orders_read create_order validate_order charge_payment email_worker daily_report; do
  mkdir -p src/$f && touch src/$f/requirements.txt
done
git init -b main
printf ".aws-sam/\nweb/config.js\nenv.json\n__pycache__/\n" > .gitignore
```

Each function folder gets an empty requirements.txt. The functions need only boto3 (already in the Lambda runtime) and Powertools for AWS Lambda, which comes from an AWS-managed Lambda layer, so there is nothing to install.

## Part C: Write the app

### Step 3. The SAM template

AWS SAM is CloudFormation with shortcuts for serverless resources. The line Transform: AWS::Serverless-2016-10-31 tells CloudFormation to expand each AWS::Serverless::Function, HttpApi and StateMachine into the plain resources it needs (roles, permissions, event source mappings, rules). Anything else in the template is normal CloudFormation.

Create template.yaml. It is long because it is the whole app; the sections below explain each part.

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: Lab Orders, a small serverless app (ap-south-1)

Parameters:
  Stage:
    Type: String
    Default: dev
    AllowedValues: [dev, prod]

Globals:
  Function:
    Runtime: python3.14
    Architectures: [arm64]
    Handler: app.lambda_handler
    MemorySize: 512
    Timeout: 10
    Tracing: Active
    LoggingConfig:
      LogFormat: JSON
    Layers:
      - !Sub arn:aws:lambda:${AWS::Region}:017000801446:layer:AWSLambdaPowertoolsPythonV3-python314-arm64:46
    Environment:
      Variables:
        TABLE_NAME: !Ref OrdersTable
        POWERTOOLS_SERVICE_NAME: lab-orders
        POWERTOOLS_METRICS_NAMESPACE: LabOrders

Resources:
  # ---------- Data ----------
  OrdersTable:
    Type: AWS::DynamoDB::Table
    Properties:
      TableName: !Sub lab-orders-${Stage}
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - AttributeName: pk
          AttributeType: S
        - AttributeName: sk
          AttributeType: S
      KeySchema:
        - AttributeName: pk
          KeyType: HASH
        - AttributeName: sk
          KeyType: RANGE
      PointInTimeRecoverySpecification:
        PointInTimeRecoveryEnabled: true

  # ---------- Events and background work ----------
  OrdersBus:
    Type: AWS::Events::EventBus
    Properties:
      Name: !Sub lab-orders-bus-${Stage}

  EmailDLQ:
    Type: AWS::SQS::Queue
    Properties:
      QueueName: !Sub lab-orders-email-dlq-${Stage}
      MessageRetentionPeriod: 1209600 # 14 days

  EmailQueue:
    Type: AWS::SQS::Queue
    Properties:
      QueueName: !Sub lab-orders-email-${Stage}
      VisibilityTimeout: 60 # 6 x the function timeout
      RedrivePolicy:
        deadLetterTargetArn: !GetAtt EmailDLQ.Arn
        maxReceiveCount: 3

  OrderPlacedToEmailRule:
    Type: AWS::Events::Rule
    Properties:
      EventBusName: !Ref OrdersBus
      EventPattern:
        source: [lab.orders]
        detail-type: [OrderPlaced]
      Targets:
        - Id: email-queue
          Arn: !GetAtt EmailQueue.Arn

  EmailQueuePolicy:
    Type: AWS::SQS::QueuePolicy
    Properties:
      Queues: [!Ref EmailQueue]
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: events.amazonaws.com
            Action: sqs:SendMessage
            Resource: !GetAtt EmailQueue.Arn
            Condition:
              ArnEquals:
                aws:SourceArn: !GetAtt OrderPlacedToEmailRule.Arn

  # ---------- Sign-in ----------
  UserPool:
    Type: AWS::Cognito::UserPool
    Properties:
      UserPoolName: !Sub lab-orders-users-${Stage}
      UserPoolTier: ESSENTIALS
      UsernameAttributes: [email]
      AutoVerifiedAttributes: [email]
      Policies:
        PasswordPolicy:
          MinimumLength: 12

  UserPoolClient:
    Type: AWS::Cognito::UserPoolClient
    Properties:
      UserPoolId: !Ref UserPool
      ClientName: lab-orders-web
      GenerateSecret: false
      AllowedOAuthFlowsUserPoolClient: true
      AllowedOAuthFlows: [code]
      AllowedOAuthScopes: [openid, email]
      SupportedIdentityProviders: [COGNITO]
      CallbackURLs:
        - !Sub https://${WebDistribution.DomainName}/
        - http://localhost:8080/
      LogoutURLs:
        - !Sub https://${WebDistribution.DomainName}/
        - http://localhost:8080/
      ExplicitAuthFlows:
        - ALLOW_USER_SRP_AUTH
        - ALLOW_USER_PASSWORD_AUTH # only for curl tests in this lab
        - ALLOW_REFRESH_TOKEN_AUTH

  UserPoolDomain:
    Type: AWS::Cognito::UserPoolDomain
    Properties:
      UserPoolId: !Ref UserPool
      Domain: !Sub lab-orders-${AWS::AccountId}-${Stage}
      ManagedLoginVersion: 2

  ManagedLoginStyle:
    Type: AWS::Cognito::ManagedLoginBranding
    Properties:
      UserPoolId: !Ref UserPool
      ClientId: !Ref UserPoolClient
      UseCognitoProvidedValues: true

  # ---------- API ----------
  OrdersApi:
    Type: AWS::Serverless::HttpApi
    Properties:
      CorsConfiguration:
        AllowOrigins:
          - !Sub https://${WebDistribution.DomainName}
          - http://localhost:8080
        AllowHeaders: [authorization, content-type]
        AllowMethods: [GET, POST, OPTIONS]
        MaxAge: 600
      DefaultRouteSettings:
        ThrottlingBurstLimit: 50
        ThrottlingRateLimit: 20
      Auth:
        DefaultAuthorizer: CognitoJwt
        Authorizers:
          CognitoJwt:
            IdentitySource: $request.header.Authorization
            JwtConfiguration:
              issuer: !Sub https://cognito-idp.${AWS::Region}.amazonaws.com/${UserPool}
              audience:
                - !Ref UserPoolClient

  # ---------- Functions ----------
  OrdersReadFunction:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: !Sub lab-orders-read-${Stage}
      CodeUri: src/orders_read/
      Policies:
        - DynamoDBReadPolicy:
            TableName: !Ref OrdersTable
      Events:
        ListOrders:
          Type: HttpApi
          Properties:
            ApiId: !Ref OrdersApi
            Path: /orders
            Method: GET
        GetOrder:
          Type: HttpApi
          Properties:
            ApiId: !Ref OrdersApi
            Path: /orders/{id}
            Method: GET
        Health:
          Type: HttpApi
          Properties:
            ApiId: !Ref OrdersApi
            Path: /health
            Method: GET
            Auth:
              Authorizer: NONE

  CreateOrderFunction:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: !Sub lab-orders-create-${Stage}
      CodeUri: src/create_order/
      Environment:
        Variables:
          BUS_NAME: !Ref OrdersBus
      Policies:
        - DynamoDBWritePolicy:
            TableName: !Ref OrdersTable
        - EventBridgePutEventsPolicy:
            EventBusName: !Ref OrdersBus
      Events:
        CreateOrder:
          Type: HttpApi
          Properties:
            ApiId: !Ref OrdersApi
            Path: /orders
            Method: POST

  EmailWorkerFunction:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: !Sub lab-orders-email-worker-${Stage}
      CodeUri: src/email_worker/
      Events:
        EmailJobs:
          Type: SQS
          Properties:
            Queue: !GetAtt EmailQueue.Arn
            BatchSize: 10
            MaximumBatchingWindowInSeconds: 5
            FunctionResponseTypes: [ReportBatchItemFailures]
            ScalingConfig:
              MaximumConcurrency: 5

  ValidateOrderFunction:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: !Sub lab-orders-validate-${Stage}
      CodeUri: src/validate_order/

  ChargePaymentFunction:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: !Sub lab-orders-charge-${Stage}
      CodeUri: src/charge_payment/

  DailyReportFunction:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: !Sub lab-orders-daily-report-${Stage}
      CodeUri: src/daily_report/
      Timeout: 60
      Policies:
        - DynamoDBReadPolicy:
            TableName: !Ref OrdersTable
      Events:
        Nightly:
          Type: ScheduleV2
          Properties:
            Name: !Sub lab-orders-daily-report-${Stage}
            ScheduleExpression: cron(0 23 * * ? *)
            ScheduleExpressionTimezone: Asia/Dhaka

  # ---------- Workflow ----------
  OrderWorkflow:
    Type: AWS::Serverless::StateMachine
    Properties:
      Name: !Sub lab-order-workflow-${Stage}
      Type: STANDARD
      DefinitionUri: statemachine/order.asl.json
      DefinitionSubstitutions:
        ValidateOrderFunctionArn: !GetAtt ValidateOrderFunction.Arn
        ChargePaymentFunctionArn: !GetAtt ChargePaymentFunction.Arn
        TableName: !Ref OrdersTable
      Policies:
        - LambdaInvokePolicy:
            FunctionName: !Ref ValidateOrderFunction
        - LambdaInvokePolicy:
            FunctionName: !Ref ChargePaymentFunction
        - DynamoDBWritePolicy:
            TableName: !Ref OrdersTable
      Events:
        OrderPlaced:
          Type: EventBridgeRule
          Properties:
            EventBusName: !Ref OrdersBus
            Pattern:
              source: [lab.orders]
              detail-type: [OrderPlaced]

  # ---------- Website ----------
  WebBucket:
    Type: AWS::S3::Bucket
    Properties:
      BucketName: !Sub lab-orders-web-${AWS::AccountId}-${Stage}
      PublicAccessBlockConfiguration:
        BlockPublicAcls: true
        BlockPublicPolicy: true
        IgnorePublicAcls: true
        RestrictPublicBuckets: true

  WebOAC:
    Type: AWS::CloudFront::OriginAccessControl
    Properties:
      OriginAccessControlConfig:
        Name: !Sub lab-orders-web-oac-${Stage}
        OriginAccessControlOriginType: s3
        SigningBehavior: always
        SigningProtocol: sigv4

  WebDistribution:
    Type: AWS::CloudFront::Distribution
    Properties:
      DistributionConfig:
        Enabled: true
        Comment: !Sub lab-orders-web-${Stage}
        DefaultRootObject: index.html
        HttpVersion: http2and3
        Origins:
          - Id: web-bucket
            DomainName: !GetAtt WebBucket.RegionalDomainName
            OriginAccessControlId: !GetAtt WebOAC.Id
            S3OriginConfig:
              OriginAccessIdentity: ""
        DefaultCacheBehavior:
          TargetOriginId: web-bucket
          ViewerProtocolPolicy: redirect-to-https
          CachePolicyId: 658327ea-f89d-4fab-a63d-7e88639e58f6 # Managed-CachingOptimized
          Compress: true

  WebBucketPolicy:
    Type: AWS::S3::BucketPolicy
    Properties:
      Bucket: !Ref WebBucket
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: cloudfront.amazonaws.com
            Action: s3:GetObject
            Resource: !Sub ${WebBucket.Arn}/*
            Condition:
              StringEquals:
                AWS:SourceArn: !Sub arn:aws:cloudfront::${AWS::AccountId}:distribution/${WebDistribution}

Outputs:
  ApiUrl:
    Value: !GetAtt OrdersApi.ApiEndpoint
  WebUrl:
    Value: !Sub https://${WebDistribution.DomainName}
  WebBucketName:
    Value: !Ref WebBucket
  DistributionId:
    Value: !Ref WebDistribution
  UserPoolId:
    Value: !Ref UserPool
  UserPoolClientId:
    Value: !Ref UserPoolClient
  AuthDomain:
    Value: !Sub https://lab-orders-${AWS::AccountId}-${Stage}.auth.${AWS::Region}.amazoncognito.com
  StateMachineArn:
    Value: !Ref OrderWorkflow
```

What each block does:

- **Globals:** settings every function shares: Python 3.14 on arm64 (Graviton, cheaper per millisecond than x86), JSON logs, X-Ray tracing, the Powertools layer and the table name. A function can override any of them, as DailyReportFunction does with Timeout.
- **The Powertools layer ARN** is the one AWS publishes for ap-south-1, arm64, Python 3.14, version 46. The getting-started page of Powertools for AWS Lambda (Python) lists the newest version for your Region; change the number at the end to upgrade.
- **OrdersTable:** one DynamoDB table, on-demand. Orders are stored as pk = USER#\<user id\> and sk = ORDER#\<order id\>, so one Query returns all orders of one user. Your DynamoDB guide explains this key design.
- **OrdersBus, the rule and EmailQueue:** the fan-out. The rule sends every OrderPlaced event to the queue; the queue policy lets only that rule send to it. After 3 failed tries a message moves to the dead-letter queue.
- **UserPool, client, domain and branding:** Cognito sign-in. The client is a public client (no secret), because a browser can't keep a secret; PKCE protects the code instead. ManagedLoginVersion 2 turns on managed login, and ManagedLoginStyle gives the client the default look. Managed login needs the Essentials or Plus plan; Essentials is the default for new user pools.
- **OrdersApi:** an HTTP API (cheaper and simpler than a REST API) with CORS for the website and localhost, a rate limit, and a JWT authorizer that checks the Cognito token on every route unless the route says Authorizer: NONE.
- **Policies on each function:** SAM policy templates. Each function gets its own IAM role with only what it needs: orders-read can only read the table, create-order can only write the table and put events on one bus. Part F explains this.
- **Events on each function:** what triggers it. SAM creates the API routes, the SQS event source mapping, the EventBridge Scheduler schedule and their permissions for you.
- **OrderWorkflow:** the Step Functions state machine. DefinitionSubstitutions fills the placeholders in order.asl.json with real ARNs, and the EventBridgeRule event starts one run per OrderPlaced.
- **WebBucket and WebDistribution:** a private bucket that only this CloudFront distribution can read, through origin access control. Your S3 and CloudFront guide covers custom domains and certificates for it.
- **Outputs:** values you need after deploying: the API URL, the website URL, the Cognito IDs. scripts/upload-web.sh reads them.

### Step 4. The API functions

Both API functions use the Powertools event handler, which routes requests by method and path, and the Logger, Tracer and Metrics utilities. Create src/orders_read/app.py:

```
import os

import boto3
from boto3.dynamodb.conditions import Key
from aws_lambda_powertools import Logger, Tracer
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver
from aws_lambda_powertools.event_handler.exceptions import NotFoundError
from aws_lambda_powertools.logging import correlation_paths

logger = Logger()
tracer = Tracer()
app = APIGatewayHttpResolver()

# Created once per execution environment, reused by every request it serves
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def current_user_id() -> str:
    # API Gateway already checked the token; read the user's ID (sub) from its claims
    return app.current_event.request_context.authorizer.jwt_claim["sub"]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/orders")
@tracer.capture_method
def list_orders():
    resp = table.query(
        KeyConditionExpression=Key("pk").eq(f"USER#{current_user_id()}")
        & Key("sk").begins_with("ORDER#"),
        Limit=50,
    )
    return {"orders": resp["Items"]}


@app.get("/orders/<order_id>")
@tracer.capture_method
def get_order(order_id: str):
    resp = table.get_item(
        Key={"pk": f"USER#{current_user_id()}", "sk": f"ORDER#{order_id}"}
    )
    if "Item" not in resp:
        raise NotFoundError("Order not found")
    return resp["Item"]


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
@tracer.capture_lambda_handler
def lambda_handler(event, context):
    return app.resolve(event, context)
```

A user can only ever read their own orders, because the partition key is built from the sub claim in the token, never from anything the browser sends.

Create src/create_order/app.py:

```
import json
import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from aws_lambda_powertools import Logger, Metrics, Tracer
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver
from aws_lambda_powertools.event_handler.exceptions import BadRequestError
from aws_lambda_powertools.logging import correlation_paths
from aws_lambda_powertools.metrics import MetricUnit

logger = Logger()
tracer = Tracer()
metrics = Metrics()
app = APIGatewayHttpResolver()

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
events = boto3.client("events")
BUS_NAME = os.environ["BUS_NAME"]


def clean_items(raw_items):
    if not isinstance(raw_items, list) or not raw_items or len(raw_items) > 20:
        raise BadRequestError("items must be a list of 1 to 20 items")
    items = []
    for raw in raw_items:
        try:
            name = str(raw["name"])[:100]
            qty = int(raw["qty"])
            price = Decimal(str(raw["price"]))
        except (KeyError, TypeError, ValueError, ArithmeticError):
            raise BadRequestError("each item needs name, qty and price")
        if qty < 1 or price < 0:
            raise BadRequestError("qty must be 1 or more, price 0 or more")
        items.append({"name": name, "qty": qty, "price": price})
    return items


@app.post("/orders")
@tracer.capture_method
def create_order():
    items = clean_items((app.current_event.json_body or {}).get("items"))
    total = sum(i["qty"] * i["price"] for i in items)
    user_id = app.current_event.request_context.authorizer.jwt_claim["sub"]
    order_id = str(uuid.uuid4())

    table.put_item(
        Item={
            "pk": f"USER#{user_id}",
            "sk": f"ORDER#{order_id}",
            "orderId": order_id,
            "userId": user_id,
            "items": items,
            "total": total,
            "status": "NEW",
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
    )

    result = events.put_events(
        Entries=[
            {
                "EventBusName": BUS_NAME,
                "Source": "lab.orders",
                "DetailType": "OrderPlaced",
                "Detail": json.dumps(
                    {"orderId": order_id, "userId": user_id, "total": str(total)}
                ),
            }
        ]
    )
    if result.get("FailedEntryCount"):
        # The order is saved but nobody heard about it. A real app retries
        # here or uses an outbox (a DynamoDB stream that publishes the event).
        logger.error("OrderPlaced event not sent", extra={"entries": result["Entries"]})

    metrics.add_metric(name="OrdersCreated", unit=MetricUnit.Count, value=1)
    logger.info("Order created", extra={"order_id": order_id, "total": str(total)})
    return {"orderId": order_id, "status": "NEW", "total": str(total)}, 201


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
@tracer.capture_lambda_handler
@metrics.log_metrics
def lambda_handler(event, context):
    return app.resolve(event, context)
```

Money is kept as Decimal, never float, because DynamoDB numbers and money both need exact values. The function answers 201 as soon as the order is saved; everything after that (email, payment) happens in the background, so the user never waits for it.

### Step 5. The background worker (SQS)

Create src/email_worker/app.py. Powertools' batch utility processes each message on its own and tells SQS which ones failed, so one bad message doesn't make the whole batch run again (that is what ReportBatchItemFailures in the template turns on):

```
import json

from aws_lambda_powertools import Logger, Tracer
from aws_lambda_powertools.utilities.batch import (
    BatchProcessor,
    EventType,
    process_partial_response,
)
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord

processor = BatchProcessor(event_type=EventType.SQS)
logger = Logger()
tracer = Tracer()


@tracer.capture_method
def record_handler(record: SQSRecord):
    event = json.loads(record.body) # the whole EventBridge event
    order = event["detail"]
    # A real app sends the email here, for example with Amazon SES.
    # Raise an exception to mark just this message as failed.
    logger.info(
        "Order confirmation sent",
        extra={"order_id": order["orderId"], "user_id": order["userId"]},
    )


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def lambda_handler(event, context):
    return process_partial_response(
        event=event, record_handler=record_handler, processor=processor, context=context
    )
```

Rules for SQS workers, from your SQS and SNS guide: the queue's visibility timeout is at least 6 times the function timeout (60 and 10 here), every queue has a dead-letter queue, and the work must be safe to run twice, because SQS delivers at least once. MaximumConcurrency 5 stops a flood of messages from starting hundreds of workers at once.

### Step 6. The workflow (Step Functions)

Create the two step functions. src/validate_order/app.py:

```python
from aws_lambda_powertools import Logger

logger = Logger()


class InvalidOrder(Exception):
    pass


@logger.inject_lambda_context
def lambda_handler(event, context):
    # event is the "detail" of the OrderPlaced event
    if float(event["total"]) <= 0:
        raise InvalidOrder("Order total must be more than 0")
    logger.info("Order is valid", extra={"order_id": event["orderId"]})
    return {"orderId": event["orderId"], "userId": event["userId"], "total": event["total"]}
```

src/charge_payment/app.py (a pretend payment: anything over 1000 is declined, so you can test the failure path):

```
import uuid
from decimal import Decimal

from aws_lambda_powertools import Logger

logger = Logger()


class PaymentDeclined(Exception):
    pass


@logger.inject_lambda_context
def lambda_handler(event, context):
    if Decimal(event["total"]) > 1000:
        raise PaymentDeclined("Amount is over the lab limit of 1000")
    payment_id = f"pay_{uuid.uuid4().hex[:12]}"
    logger.info("Payment taken", extra={"order_id": event["orderId"], "payment_id": payment_id})
    return {**event, "paymentId": payment_id}
```

Now the state machine. Create statemachine/order.asl.json. It uses JSONata, the newer query language for Step Functions: anything between {% and %} is an expression, and the state's input is $states.input. The ${...} placeholders are filled in by SAM from DefinitionSubstitutions.

```json
{
  "Comment": "Lab Orders: validate, take payment, record the result",
  "QueryLanguage": "JSONata",
  "StartAt": "ValidateOrder",
  "States": {
    "ValidateOrder": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Arguments": {
        "FunctionName": "${ValidateOrderFunctionArn}",
        "Payload": "{% $states.input.detail %}"
      },
      "Output": "{% $states.result.Payload %}",
      "Retry": [
        {
          "ErrorEquals": ["Lambda.ServiceException", "Lambda.TooManyRequestsException"],
          "IntervalSeconds": 2,
          "MaxAttempts": 3,
          "BackoffRate": 2
        }
      ],
      "Catch": [
        {
          "ErrorEquals": ["States.ALL"],
          "Output": "{% $merge([$states.input.detail, {'error': $states.errorOutput.Error}]) %}",
          "Next": "MarkFailed"
        }
      ],
      "Next": "ChargePayment"
    },
    "ChargePayment": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Arguments": {
        "FunctionName": "${ChargePaymentFunctionArn}",
        "Payload": "{% $states.input %}"
      },
      "Output": "{% $states.result.Payload %}",
      "Retry": [
        {
          "ErrorEquals": ["Lambda.ServiceException", "Lambda.TooManyRequestsException"],
          "IntervalSeconds": 2,
          "MaxAttempts": 3,
          "BackoffRate": 2
        }
      ],
      "Catch": [
        {
          "ErrorEquals": ["States.ALL"],
          "Output": "{% $merge([$states.input, {'error': $states.errorOutput.Error}]) %}",
          "Next": "MarkFailed"
        }
      ],
      "Next": "MarkPaid"
    },
    "MarkPaid": {
      "Type": "Task",
      "Resource": "arn:aws:states:::dynamodb:updateItem",
      "Arguments": {
        "TableName": "${TableName}",
        "Key": {
          "pk": { "S": "{% 'USER#' & $states.input.userId %}" },
          "sk": { "S": "{% 'ORDER#' & $states.input.orderId %}" }
        },
        "UpdateExpression": "SET #s = :s, paymentId = :p",
        "ExpressionAttributeNames": { "#s": "status" },
        "ExpressionAttributeValues": {
          ":s": { "S": "PAID" },
          ":p": { "S": "{% $states.input.paymentId %}" }
        }
      },
      "End": true
    },
    "MarkFailed": {
      "Type": "Task",
      "Resource": "arn:aws:states:::dynamodb:updateItem",
      "Arguments": {
        "TableName": "${TableName}",
        "Key": {
          "pk": { "S": "{% 'USER#' & $states.input.userId %}" },
          "sk": { "S": "{% 'ORDER#' & $states.input.orderId %}" }
        },
        "UpdateExpression": "SET #s = :s, failReason = :r",
        "ExpressionAttributeNames": { "#s": "status" },
        "ExpressionAttributeValues": {
          ":s": { "S": "FAILED" },
          ":r": { "S": "{% $states.input.error %}" }
        }
      },
      "Next": "OrderFailed"
    },
    "OrderFailed": {
      "Type": "Fail",
      "Error": "OrderFailed",
      "Cause": "Validation or payment failed; see the MarkFailed step"
    }
  }
}
```

- **Retry** repeats a step on short-lived Lambda errors, waiting 2, 4 and 8 seconds. Your own errors (InvalidOrder, PaymentDeclined) are not retried: they go straight to Catch.
- **Catch** sends any error to MarkFailed, carrying the order IDs and the error name.
- **MarkPaid and MarkFailed** call DynamoDB directly (an AWS SDK service integration), so no Lambda is needed just to write one item. Fewer functions means less code, fewer cold starts and lower cost.
- **Standard vs Express:** Standard workflows keep a full visual history of every run and can run for up to a year; Express workflows are for high-volume, short runs (up to 5 minutes) and are billed differently. Use Standard while learning.

Newer option: Lambda durable functions (check the Lambda documentation for the Regions and runtimes they support) let you write a multi-step workflow as ordinary code with checkpoints, inside one function. Step Functions is still the better choice when you want to see each run as a diagram and wire AWS services without code.

### Step 7. The scheduled job

Create src/daily_report/app.py. It counts the orders of the last 24 hours by status and logs the result:

```
import os
from collections import Counter
from datetime import datetime, timedelta, timezone

import boto3
from boto3.dynamodb.conditions import Attr
from aws_lambda_powertools import Logger, Metrics
from aws_lambda_powertools.metrics import MetricUnit

logger = Logger()
metrics = Metrics()
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


@logger.inject_lambda_context
@metrics.log_metrics
def lambda_handler(event, context):
    since = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    counts = Counter()
    kwargs = {
        "FilterExpression": Attr("createdAt").gte(since),
        "ProjectionExpression": "#s, createdAt",
        "ExpressionAttributeNames": {"#s": "status"},
    }
    while True:
        page = table.scan(**kwargs)
        counts.update(item["status"] for item in page["Items"])
        if "LastEvaluatedKey" not in page:
            break
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]

    logger.info("Daily order report", extra={"counts": dict(counts)})
    metrics.add_metric(name="OrdersLastDay", unit=MetricUnit.Count, value=sum(counts.values()))
    return dict(counts)
```

The ScheduleV2 event in the template creates an EventBridge Scheduler schedule with the time zone Asia/Dhaka, so cron(0 23 \* \* ? \*) means 11 PM in Dhaka, not UTC. A Scan reads the whole table, which is fine for a lab; for a big table, add a GSI on a date key and Query it instead (DynamoDB guide).

### Step 8. The website

The website is three static files. Create web/index.html:

```
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Lab Orders</title>
</head>
<body>
  <h1>Lab Orders</h1>
  <button id="login">Sign in</button>
  <button id="logout">Sign out</button>
  <button id="create">Place a test order</button>
  <button id="list">My orders</button>
  <pre id="out"></pre>
  <script src="config.js"></script>
  <script src="app.js"></script>
</body>
</html>
```

Create web/app.js. It runs the authorization code flow with PKCE against Cognito managed login, keeps the tokens in sessionStorage (gone when the tab closes), and calls the API:

```
const cfg = window.APP_CONFIG;
const out = document.getElementById("out");

function b64url(bytes) {
  return btoa(String.fromCharCode(...new Uint8Array(bytes)))
    .replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function login() {
  const verifier = b64url(crypto.getRandomValues(new Uint8Array(32)));
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier));
  const state = b64url(crypto.getRandomValues(new Uint8Array(16)));
  sessionStorage.setItem("pkce_verifier", verifier);
  sessionStorage.setItem("oauth_state", state);
  const params = new URLSearchParams({
    response_type: "code",
    client_id: cfg.clientId,
    redirect_uri: cfg.redirectUri,
    scope: "openid email",
    code_challenge_method: "S256",
    code_challenge: b64url(digest),
    state,
  });
  location.assign(`${cfg.authDomain}/oauth2/authorize?${params}`);
}

async function finishLogin() {
  const q = new URLSearchParams(location.search);
  if (!q.has("code")) return;
  if (q.get("state") !== sessionStorage.getItem("oauth_state")) {
    out.textContent = "Sign-in state did not match. Please sign in again.";
    return;
  }
  const res = await fetch(`${cfg.authDomain}/oauth2/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "authorization_code",
      client_id: cfg.clientId,
      code: q.get("code"),
      redirect_uri: cfg.redirectUri,
      code_verifier: sessionStorage.getItem("pkce_verifier"),
    }),
  });
  const tokens = await res.json();
  history.replaceState({}, "", cfg.redirectUri);
  if (!res.ok) {
    out.textContent = JSON.stringify(tokens, null, 2);
    return;
  }
  sessionStorage.setItem("access_token", tokens.access_token);
  out.textContent = "Signed in.";
}

async function api(path, options = {}) {
  const res = await fetch(cfg.apiUrl + path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${sessionStorage.getItem("access_token")}`,
    },
  });
  out.textContent = `${res.status}\n` + JSON.stringify(await res.json(), null, 2);
}

function logout() {
  sessionStorage.clear();
  const params = new URLSearchParams({ client_id: cfg.clientId, logout_uri: cfg.redirectUri });
  location.assign(`${cfg.authDomain}/logout?${params}`);
}

document.getElementById("login").onclick = login;
document.getElementById("logout").onclick = logout;
document.getElementById("list").onclick = () => api("/orders");
document.getElementById("create").onclick = () =>
  api("/orders", {
    method: "POST",
    body: JSON.stringify({ items: [{ name: "Notebook", qty: 2, price: 150 }] }),
  });

finishLogin();
```

web/config.js holds the URLs and IDs of one deployed stack. You don't write it by hand: the upload script in Step 12 creates it from the stack outputs. That is also why it is in .gitignore.

Create scripts/upload-web.sh, which writes config.js, uploads the site and clears the CloudFront cache:

```bash
#!/usr/bin/env bash
# Usage: scripts/upload-web.sh lab-orders-dev
set -euo pipefail
STACK="${1:?stack name}"
REGION="${AWS_REGION:-ap-south-1}"

out() {
  aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}

cat > web/config.js <<EOF
window.APP_CONFIG = {
  apiUrl: "$(out ApiUrl)",
  authDomain: "$(out AuthDomain)",
  clientId: "$(out UserPoolClientId)",
  redirectUri: window.location.origin + "/"
};
EOF

aws s3 sync web/ "s3://$(out WebBucketName)/" --delete --region "$REGION"
aws cloudfront create-invalidation --distribution-id "$(out DistributionId)" --paths "/*" \
  --query Invalidation.Id --output text
echo "Website: $(out WebUrl)"
```

```bash
chmod +x scripts/upload-web.sh
```

## Part D: Test locally, then deploy

### Step 9. Validate and build

```bash
cd ~/lab-orders
sam validate --lint --region ap-south-1
sam build
```

sam validate --lint checks the template with cfn-lint and catches typos before CloudFormation does. sam build copies each function's code (and anything in its requirements.txt) into .aws-sam/build. Run sam build again after every code change.

### Step 10. Run functions on your laptop with sam local

sam local runs a function in a Docker container that copies the Lambda runtime. The first run downloads the Python 3.14 image and the Powertools layer, so it needs your AWS credentials and takes a minute.

**10.1** Test a step function on its own. Create events/validate.json:

```json
{ "orderId": "test-1", "userId": "local-user", "total": "300" }
```

```bash
sam local invoke ValidateOrderFunction -e events/validate.json
sam local invoke ChargePaymentFunction -e events/validate.json
```

Change total to 5000 and run ChargePaymentFunction again: you see the PaymentDeclined error.

**10.2** Make sample events for other services with sam local generate-event, for example an SQS message or an EventBridge event:

```bash
sam local generate-event sqs receive-message > events/sqs.json
sam local generate-event eventbridge event > events/eventbridge.json
```

**10.3** Functions that call DynamoDB or EventBridge reach the real AWS services from your laptop, so test them after the first deploy (Step 11), with the real table and bus names in env.json:

```json
{
  "CreateOrderFunction": { "TABLE_NAME": "lab-orders-dev", "BUS_NAME": "lab-orders-bus-dev" },
  "OrdersReadFunction": { "TABLE_NAME": "lab-orders-dev" }
}
```

And an API Gateway HTTP API event with a fake signed-in user, events/create-order.json:

```json
{
  "version": "2.0",
  "routeKey": "POST /orders",
  "rawPath": "/orders",
  "rawQueryString": "",
  "headers": { "content-type": "application/json" },
  "requestContext": {
    "http": { "method": "POST", "path": "/orders", "protocol": "HTTP/1.1",
              "sourceIp": "127.0.0.1", "userAgent": "sam-local" },
    "authorizer": { "jwt": { "claims": { "sub": "local-user" }, "scopes": [] } },
    "requestId": "local-1",
    "routeKey": "POST /orders",
    "stage": "$default"
  },
  "body": "{\"items\": [{\"name\": \"Notebook\", \"qty\": 2, \"price\": 150}]}",
  "isBase64Encoded": false
}
```

```bash
sam local invoke CreateOrderFunction -e events/create-order.json --env-vars env.json
```

sam local start-api also exists and serves the whole API on http://127.0.0.1:3000, but it does not check JWT authorizers, so routes that read the token's claims fail there. Invoking with a prepared event, as above, is the reliable way to test them.

### Step 11. First deploy

```bash
sam deploy --guided
```

Answer the questions:

| Question | Answer |
| --- | --- |
| Stack Name | lab-orders-dev |
| AWS Region | ap-south-1 |
| Parameter Stage | dev |
| Confirm changes before deploy | y (you see the change set and type y to apply it) |
| Allow SAM CLI IAM role creation | y (SAM creates one role per function and one for the state machine) |
| Disable rollback | n |
| ... has no authentication. Is this okay? | Asked for /health only, which is public on purpose: y |
| Save arguments to configuration file | y (writes samconfig.toml) |
| SAM configuration environment | default |

SAM creates a bucket for build artifacts (the aws-sam-cli-managed-default stack) the first time, then deploys lab-orders-dev. The first deploy takes several minutes, mostly for CloudFront. From now on, sam build && sam deploy is enough. Your samconfig.toml looks like this:

```
version = 0.1

[default.global.parameters]
stack_name = "lab-orders-dev"

[default.deploy.parameters]
region = "ap-south-1"
capabilities = "CAPABILITY_IAM"
confirm_changeset = true
resolve_s3 = true
parameter_overrides = "Stage=\"dev\""
```

When it finishes, SAM prints the Outputs. You can see them again any time:

```bash
aws cloudformation describe-stacks --stack-name lab-orders-dev --region ap-south-1 \
  --query "Stacks[0].Outputs" --output table
```

### Step 12. Upload the website and create a test user

```
scripts/upload-web.sh lab-orders-dev
```

Create a test user from the CLI (or open the website, click Sign in, then Create an account on the managed login page; Cognito emails a code):

```
STACK=lab-orders-dev
out() { aws cloudformation describe-stacks --stack-name $STACK --region ap-south-1 \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }

POOL=$(out UserPoolId)
CLIENT=$(out UserPoolClientId)

aws cognito-idp admin-create-user --region ap-south-1 --user-pool-id "$POOL" \
  --username you@example.com \
  --user-attributes Name=email,Value=you@example.com Name=email_verified,Value=true \
  --message-action SUPPRESS

aws cognito-idp admin-set-user-password --region ap-south-1 --user-pool-id "$POOL" \
  --username you@example.com --password 'Pick-A-Long-Passw0rd' --permanent
```

Use a password without commas: the curl test below passes it in a comma-separated list.

### Step 13. Test the whole app

**13.1** With curl. Get an access token and call the API:

```bash
TOKEN=$(aws cognito-idp initiate-auth --region ap-south-1 --client-id "$CLIENT" \
  --auth-flow USER_PASSWORD_AUTH \
  --auth-parameters USERNAME=you@example.com,PASSWORD='Pick-A-Long-Passw0rd' \
  --query AuthenticationResult.AccessToken --output text)
API=$(out ApiUrl)

curl -s "$API/health" # {"status":"ok"}
curl -s "$API/orders" # {"message":"Unauthorized"}

curl -s -X POST "$API/orders" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"items":[{"name":"Notebook","qty":2,"price":150}]}'

curl -s "$API/orders" -H "Authorization: Bearer $TOKEN"
```

Run the last command again after a few seconds: the order's status has changed from NEW to PAID, written by the workflow.

**13.2** The failure path. Place an order over 1000:

```bash
curl -s -X POST "$API/orders" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"items":[{"name":"Laptop","qty":1,"price":1500}]}'
```

A few seconds later that order shows status FAILED and failReason PaymentDeclined.

**13.3** In the console:

1. Step Functions, State machines, lab-order-workflow-dev, Executions. Open a run: the graph shows each step in green or red, and each step's input and output.
2. CloudWatch, Log groups, /aws/lambda/lab-orders-email-worker-dev: one Order confirmation sent line per order.
3. DynamoDB, Tables, lab-orders-dev, Explore table items: your orders with their status.
4. EventBridge, Schedules: lab-orders-daily-report-dev with its next run time in Asia/Dhaka. To try it now, run sam remote invoke DailyReportFunction --stack-name lab-orders-dev.

**13.4** In the browser. Open the WebUrl output, click Sign in, sign in with your test user, then Place a test order and My orders.

### Step 14. Faster changes with sam sync

While you develop in the dev stack, sam sync watches your files and updates the cloud in seconds: code-only changes go straight to Lambda without a full CloudFormation deploy.

```bash
sam sync --watch --stack-name lab-orders-dev
```

Use it only for dev stacks. It skips the change set review and can leave the stack different from the template for a while. Production always goes through sam deploy (or the pipeline in Part E). In another terminal, follow the logs while you work:

```bash
sam logs --stack-name lab-orders-dev --name CreateOrderFunction --tail
```

## Part E: Deploy with GitHub Actions

Your [CI/CD guide](../06-cicd-gitops/01-github-actions.md) already set up the GitHub OIDC identity provider in IAM and explains workflows, variables and environments. Here you add a pipeline for this SAM app with its own roles.

### Step 15. Create the pipeline roles with sam pipeline bootstrap

SAM can create the AWS side of a pipeline for you: a pipeline execution role that GitHub assumes through OIDC, a CloudFormation execution role that actually creates the resources, and an artifacts bucket. GitHub's role can then only start deploys; it can't create resources itself.

```bash
cd ~/lab-orders
sam pipeline bootstrap --stage prod --region ap-south-1
```

Answer the questions:

| Question | Answer |
| --- | --- |
| Permissions provider | OpenID Connect (OIDC) |
| OIDC provider | GitHub Actions |
| OIDC provider URL / client ID | Accept the defaults (token.actions.githubusercontent.com, sts.amazonaws.com). It finds the provider you created in the CI/CD guide. |
| GitHub organization | YOUR-GITHUB-USER |
| GitHub repository | lab-orders |
| Deployment branch | main |
| Pipeline execution role, CloudFormation execution role, artifacts bucket | Press Enter to create new ones |
| Image repository | No (this app uses zip packages, not container images) |

At the end it prints the ARNs of the two roles and the bucket name (also saved in .aws-sam/pipeline/pipelineconfig.toml). Note them.

The CloudFormation execution role it creates has wide permissions, because it must be able to create any resource your template asks for. Only CloudFormation can assume it, and only GitHub runs on main can start a deploy, so that is acceptable for a lab. For a real team, replace its policy with one that allows only the services in your template.

The pipeline also uploads the website, which the bootstrap roles can't do. Open IAM, Roles, the pipeline execution role, Add permissions, Create inline policy, JSON, and paste this (name it lab-orders-web-upload):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:ListBucket", "s3:PutObject", "s3:DeleteObject"],
      "Resource": [
        "arn:aws:s3:::lab-orders-web-123456789012-prod",
        "arn:aws:s3:::lab-orders-web-123456789012-prod/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": "cloudfront:CreateInvalidation",
      "Resource": "arn:aws:cloudfront::123456789012:distribution/*"
    },
    {
      "Effect": "Allow",
      "Action": "cloudformation:DescribeStacks",
      "Resource": "arn:aws:cloudformation:ap-south-1:123456789012:stack/lab-orders-prod/*"
    }
  ]
}
```

### Step 16. The deploy workflow

In GitHub, create the repository lab-orders and add three repository variables (Settings, Secrets and variables, Actions, Variables): PIPELINE_ROLE_ARN, CFN_EXECUTION_ROLE_ARN and ARTIFACTS_BUCKET, with the values from Step 15. Then create .github/workflows/deploy.yml:

```
name: Deploy lab-orders

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  id-token: write
  contents: read

concurrency:
  group: deploy-lab-orders-prod
  cancel-in-progress: false

jobs:
  deploy:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v7

      - uses: actions/setup-python@v7
        with:
          python-version: "3.14"

      - uses: aws-actions/setup-sam@v2
        with:
          use-installer: true

      - uses: aws-actions/configure-aws-credentials@v6
        with:
          role-to-assume: ${{ vars.PIPELINE_ROLE_ARN }}
          aws-region: ap-south-1

      - run: sam validate --lint
      - run: sam build

      - name: Deploy the stack
        env:
          CFN_ROLE: ${{ vars.CFN_EXECUTION_ROLE_ARN }}
          BUCKET: ${{ vars.ARTIFACTS_BUCKET }}
        run: |
          sam deploy \
            --stack-name lab-orders-prod \
            --parameter-overrides Stage=prod \
            --s3-bucket "$BUCKET" \
            --capabilities CAPABILITY_IAM \
            --role-arn "$CFN_ROLE" \
            --no-confirm-changeset --no-fail-on-empty-changeset

      - name: Upload the website
        run: scripts/upload-web.sh lab-orders-prod
```

- **id-token: write** lets the job get the OIDC token; without it the credentials step fails.
- **setup-sam with use-installer** installs the SAM CLI from AWS's installer, which is faster than pip.
- **--role-arn** makes CloudFormation create resources with the CloudFormation execution role, not with the GitHub role.
- **--no-fail-on-empty-changeset** keeps the job green when a push changes nothing in the stack.
- **Version tags** such as @v7 move forward over time. Before you copy the workflow, check each action's GitHub page for its newest major version.

Commit everything, push to main, and watch the run in the Actions tab. The first run creates the lab-orders-prod stack, a second copy of the whole app with its own table, user pool and website. To add a test stage that runs before prod, or a manual approval, follow Steps 12 and 13 of the CI/CD guide; remember to add the environment's sub line to the role's trust policy.

If you prefer, sam pipeline init writes a ready two-stage workflow (test and prod) from the bootstrap output. It is longer but follows the same idea.

### Step 17. Other ways to write the infrastructure

| Tool | What it is | When to pick it |
| --- | --- | --- |
| AWS SAM | YAML on CloudFormation with serverless shortcuts, plus a CLI for local testing and sync | Lambda-centred apps; best local testing story; this guide |
| AWS CDK | Write the infrastructure in TypeScript or Python; it generates CloudFormation | You prefer code to YAML, want loops and reusable constructs, or have many stacks |
| Terraform | HashiCorp's tool with its own state, covering AWS and many other providers | Your team already uses Terraform for VPCs and EC2 (your Terraform guide); one tool for everything |
| Serverless Framework | A third-party framework with plugins, popular for years | Existing projects that already use it. Version 4 needs a paid licence for larger organizations, so check its terms first. |

You can mix them: for example Terraform for the network and shared resources, SAM or CDK per app. The concepts in this guide (functions, events, roles, queues) stay the same in every tool.

## Part F: Run it well

### 18. Observability: logs, traces and metrics

- **Structured logs.** Powertools Logger writes JSON with the function name, cold start flag, request ID and a correlation ID taken from the API request. In CloudWatch Logs Insights, pick all lab-orders log groups and run: fields @timestamp, level, message, order_id | filter level = "ERROR" | sort @timestamp desc.
- **Traces.** Tracing: Active plus Powertools Tracer send traces to AWS X-Ray. Open CloudWatch, Trace Map (or X-Ray traces) to see API Gateway, each Lambda, and the DynamoDB and EventBridge calls with their timings. Slow steps stand out at once.
- **Metrics.** Powertools Metrics writes custom metrics (OrdersCreated, OrdersLastDay) in the namespace LabOrders through the log stream, with no extra API calls. Lambda, API Gateway, SQS and Step Functions publish their own metrics too.
- **X-Ray SDK status.** AWS put the X-Ray SDKs and daemon into maintenance mode on February 25, 2026 (security fixes only) and recommends OpenTelemetry for new instrumentation. Powertools Tracer uses the X-Ray SDK, so it is fine for learning; for new production work, look at the AWS Distro for OpenTelemetry (ADOT) Lambda layer or CloudWatch Application Signals.

Add alarms for the things that mean a user is affected. The dead-letter queue is the most important one: any message there is a job that failed 3 times. This sends to the lab-alerts SNS topic from the [CloudWatch guide](../03-storage-databases-monitoring/07-cloudwatch.md):

```bash
aws cloudwatch put-metric-alarm --region ap-south-1 \
  --alarm-name lab-orders-email-dlq-not-empty \
  --namespace AWS/SQS --metric-name ApproximateNumberOfMessagesVisible \
  --dimensions Name=QueueName,Value=lab-orders-email-dlq-dev \
  --statistic Maximum --period 300 --evaluation-periods 1 \
  --threshold 0 --comparison-operator GreaterThanThreshold \
  --alarm-actions arn:aws:sns:ap-south-1:123456789012:lab-alerts

aws cloudwatch put-metric-alarm --region ap-south-1 \
  --alarm-name lab-order-workflow-failures \
  --namespace AWS/States --metric-name ExecutionsFailed \
  --dimensions Name=StateMachineArn,Value=arn:aws:states:ap-south-1:123456789012:stateMachine:lab-order-workflow-dev \
  --statistic Sum --period 300 --evaluation-periods 1 \
  --threshold 0 --comparison-operator GreaterThanThreshold \
  --alarm-actions arn:aws:sns:ap-south-1:123456789012:lab-alerts
```

Also worth an alarm: the Errors metric of each API function, and API Gateway 5xx. Once you are comfortable, move these alarms into template.yaml as AWS::CloudWatch::Alarm resources so every stage gets them.

Lambda log groups keep logs forever by default. Set a retention period on each one, for example:

```bash
for f in read create email-worker validate charge daily-report; do
  aws logs put-retention-policy --region ap-south-1 \
    --log-group-name /aws/lambda/lab-orders-$f-dev --retention-in-days 14
done
```

### 19. Security

- **One role per function, least privilege.** Each function in the template has its own role with SAM policy templates scoped to one table, one bus or one function. Never share one big role across functions: if one function is tricked into doing something, the damage stays inside what that one role allows.
- **Read what a policy template grants.** Open IAM, Roles, the role SAM made for a function, and read its policies. DynamoDBReadPolicy, for example, allows only read actions on the one table you named.
- **Check tokens at the edge.** The JWT authorizer rejects bad or expired tokens before any function runs, so you pay nothing for them and the code never sees them.
- **Never trust IDs from the client.** The user ID comes from the verified token (sub), never from the request body or a query string.
- **Validate input.** create-order checks every field and limits the list size. Powertools also has a Parser utility (Pydantic models) when inputs get bigger.
- **Secrets.** Never put API keys or passwords in environment variables in the template, because anyone who can read the function's configuration sees them. Store them in Secrets Manager (the [Secrets Manager guide](../03-storage-databases-monitoring/03-secrets-manager.md)), give the function AWSSecretsManagerGetSecretValuePolicy for that one secret, and read it with Powertools Parameters, which caches it between requests:

```
# template.yaml, under the function's Policies:
#   - AWSSecretsManagerGetSecretValuePolicy:
#       SecretArn: arn:aws:secretsmanager:ap-south-1:123456789012:secret:lab-orders/payment-key-AbCdEf

from aws_lambda_powertools.utilities import parameters

payment_key = parameters.get_secret("lab-orders/payment-key", max_age=300) # cached for 5 minutes
```

- **Throttling.** DefaultRouteSettings in the HttpApi limits requests per second for the whole API. Reserved concurrency on a function (ReservedConcurrentExecutions) caps how many copies of it can run, which also protects anything behind it.
- **Protect the website.** Attach an AWS WAF web ACL to the CloudFront distribution (the [WAF and Shield guide](../09-security-networking/01-waf-and-shield.md)) for rate limits and common attack rules.
- **Protect production data.** For the prod table, set DeletionProtectionEnabled: true and add DeletionPolicy: Retain, so deleting the stack can't delete the data. Point-in-time recovery is already on.
- **Remove lab shortcuts.** Take ALLOW_USER_PASSWORD_AUTH and the localhost URLs out of the app client before real users arrive.

### 20. Performance: cold starts, memory and concurrency

- **What a cold start is.** When no warm copy of a function is free, Lambda creates a new execution environment: it downloads your code, starts Python, and runs everything outside the handler (imports, boto3 clients). That first request is slower, often a few hundred milliseconds for a small Python function. Later requests reuse the warm environment.
- **Keep cold starts small.** Few and small packages, imports only of what you use, clients created once outside the handler (as all functions in this guide do), and arm64.
- **Memory sets CPU too.** Lambda gives CPU in proportion to memory, so more memory often makes a function finish faster and can cost the same or less. Measure instead of guessing: the open-source AWS Lambda Power Tuning tool (a Step Functions app from the Serverless Application Repository) runs your function at several memory sizes and shows time and cost for each.
- **Provisioned concurrency** keeps a set number of environments initialized all the time, so those requests never see a cold start. You pay for them while they wait, even with no traffic, so use it only for latency-sensitive production APIs.
- **SnapStart** takes a snapshot of the initialized function when you publish a version, and resumes new environments from it. It supports Python 3.12 and later and is available in Mumbai. For Python there are charges for caching and restoring snapshots, it can't be combined with provisioned concurrency, and code that creates unique values or network connections during init needs care (see the SnapStart uniqueness page in the Lambda docs).
- **Concurrency limits.** All functions in a region share one account concurrency limit (see Service Quotas, AWS Lambda, Concurrent executions; new accounts can start lower than the usual default). A busy function can starve the others, which is another reason for reserved concurrency and the SQS MaximumConcurrency setting.

To try provisioned concurrency or SnapStart on the API function, add an alias. SAM then points the API at the alias automatically:

```
CreateOrderFunction:
  Type: AWS::Serverless::Function
  Properties:
    # ... as before, plus:
    AutoPublishAlias: live
    # either this (always warm, charged while idle):
    ProvisionedConcurrencyConfig:
      ProvisionedConcurrentExecutions: 2
    # or this instead (snapshot restore; not both):
    # SnapStart:
    #   ApplyOn: PublishedVersions
```

Two newer Lambda options to know about: Lambda Managed Instances run your functions on EC2 capacity that Lambda manages for you (useful for steady, heavy load), and Lambda Web Functions serve HTTP straight from a web server in your function. Both are covered in the Lambda docs; this guide sticks to the classic model.

### 21. Cost model and limits in plain words

No prices here; check each service's pricing page for Mumbai. What you pay for:

| Service | You pay for | Watch out for |
| --- | --- | --- |
| Lambda | Number of requests plus run time times memory (GB-seconds); arm64 is cheaper per second than x86 | Functions that wait on slow calls still bill while waiting; provisioned concurrency bills while idle |
| API Gateway HTTP API | Per million requests, plus data out | Requests rejected by the JWT authorizer are not passed to Lambda |
| DynamoDB on-demand | Per read and write request, plus storage, PITR and backups | Scans read the whole table and charge for all of it |
| SQS | Per request (each 64 KB chunk counts), with a monthly free amount | Empty polls also count; SAM's Lambda poller uses long polling |
| EventBridge | Per custom event published; Scheduler per invocation | Events that match no rule are still charged when published |
| Step Functions Standard | Per state transition | Long loops with many states; use Express for high volume |
| Cognito | Per monthly active user, by plan (Lite, Essentials, Plus) | Plus plan features cost more per user |
| CloudFront and S3 | Data out and requests; storage | Invalidations beyond the free number per month |
| CloudWatch | Log ingestion and storage, custom metrics, alarms, traces | Often the biggest serverless bill item: set log retention and avoid noisy debug logs |

Most of these have a free tier or free monthly amount, so a lab like this usually costs very little while idle. Your [billing alerts guide](../01-foundations/01-billing-alerts-and-cost-control.md) shows how to get warned before a surprise.

Limits that shape the design:

- **HTTP API** waits at most 30 seconds for the integration and takes up to 10 MB per request (see the [API Gateway quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/limits.html)). Anything slower belongs in the background (queue or workflow), with the API returning at once, as POST /orders does.
- **Lambda** has a maximum run time, memory size and payload size per invocation (your Lambda guide lists the current values). Long jobs go to Step Functions or ECS.
- **DynamoDB** items are at most 400 KB; store files in S3 and keep the S3 key in the item.
- **Step Functions** passes at most 256 KiB of data between states; pass IDs, not whole documents.
- **SQS** delivers each message at least once, so workers must handle duplicates; a standard queue does not keep order.
- **Account limits** such as Lambda concurrency and API throttling are soft quotas: raise them in Service Quotas before a launch, not during one.

### 22. Clean up

Delete everything when you finish practising. The web bucket must be empty first, or the stack delete fails:

```
STACK=lab-orders-dev
BUCKET=$(aws cloudformation describe-stacks --stack-name $STACK --region ap-south-1 \
  --query "Stacks[0].Outputs[?OutputKey=='WebBucketName'].OutputValue" --output text)

aws s3 rm "s3://$BUCKET" --recursive
sam delete --stack-name $STACK --region ap-south-1

# Log groups are not part of the stack; delete them too
for f in read create email-worker validate charge daily-report; do
  aws logs delete-log-group --region ap-south-1 --log-group-name /aws/lambda/lab-orders-$f-dev
done

aws cloudwatch delete-alarms --region ap-south-1 \
  --alarm-names lab-orders-email-dlq-not-empty lab-order-workflow-failures
```

Do the same for lab-orders-prod if the pipeline created it. The SAM artifacts stack (aws-sam-cli-managed-default) and the pipeline bootstrap stack can stay; they cost almost nothing. To remove them, empty their buckets, then delete the stacks in CloudFormation.

### 23. Troubleshooting

| What you see | Likely cause | Fix |
| --- | --- | --- |
| sam build: Binary validation failed for python, could not find python3.14 | Local Python version differs from the runtime | Install Python 3.14, or run sam build --use-container. |
| sam local: Error: Running AWS SAM projects locally requires Docker | Docker is not installed or not running | Start Docker Desktop or the Docker service, then try again. |
| Deploy fails: Requires capabilities : \[CAPABILITY_IAM\] | SAM creates IAM roles | Add --capabilities CAPABILITY_IAM, or keep it in samconfig.toml. |
| Deploy fails on WebBucket: already exists | Bucket names are global and an earlier stack left it behind | Empty and delete the old bucket, or change the bucket name pattern. |
| Deploy fails on UserPoolDomain: domain already exists | Cognito domain prefixes are unique per region | Delete the old domain, or change the prefix in Domain and in the AuthDomain output. |
| 401 Unauthorized from the API | No token, expired token (access tokens last 1 hour by default), or the token is for another app client | Sign in again; check the Authorization header is Bearer plus the access token, and that audience in the template is this app client. |
| Browser console: blocked by CORS policy | The page's origin is not in AllowOrigins, or a header is missing from AllowHeaders | Check the CloudFront URL (https, no trailing slash) in CorsConfiguration and redeploy. |
| Cognito page: redirect_mismatch | redirect_uri is not exactly one of the CallbackURLs | The page uses its origin plus a slash; the callback URL must match exactly, trailing slash included. |
| Managed login page shows an error about the style or branding | Managed login (version 2) needs a style for the app client | Make sure ManagedLoginStyle deployed, or set ManagedLoginVersion: 1 for the classic hosted UI. |
| 502 Internal Server Error from the API | The function threw an unhandled error or returned a bad response | Read its log group or sam logs --tail; the Powertools log shows the stack trace. |
| Orders stay NEW forever | The OrderPlaced event never reached the workflow | Check create-order logs for OrderPlaced event not sent, the rule's event pattern (source lab.orders, detail-type OrderPlaced), and the state machine's Executions list. |
| Workflow run fails at ValidateOrder with States.TaskFailed but no clear error | Wrong input shape, for example detail missing | Open the run, click the step, and compare its input with what the function expects. |
| Messages pile up in lab-orders-email-dlq | The worker raised errors 3 times for those messages | Read the worker's errors, fix the code, then use Start DLQ redrive on the dead-letter queue in the SQS console. |
| Same email sent twice | SQS at-least-once delivery, or the function timed out after doing the work | Make the worker idempotent, for example store sent order IDs (Powertools Idempotency utility with a DynamoDB table). |
| Task timed out after 10.00 seconds | A slow call or too little memory | Find the slow call in the X-Ray trace; raise memory or Timeout; keep the queue's visibility timeout at 6 times the timeout. |
| AccessDeniedException in a function's log | Its role lacks one action | Add the right SAM policy template for that one resource; don't give the function a wide policy. |
| Daily report never runs | Schedule disabled or wrong time zone | EventBridge, Schedules: check State is Enabled and the time zone is Asia/Dhaka. |
| GitHub Actions: Not authorized to perform sts:AssumeRoleWithWebIdentity | Repository, branch or environment doesn't match the role's trust policy | Compare the sub condition with your repository and branch (CI/CD guide, Step 6). |
| GitHub Actions: deploy fails with AccessDenied on iam:PassRole | --role-arn is missing or wrong | Pass the CloudFormation execution role ARN from Step 15 in --role-arn. |

### 24. Related guides

- [AWS Lambda, step by step](01-lambda.md): runtimes, permissions, layers, versions and aliases, VPC access.
- [DynamoDB on AWS, step by step](../03-storage-databases-monitoring/04-dynamodb.md): key design, GSIs, TTL, streams, backups.
- [SQS and SNS on AWS, step by step](02-sqs-and-sns.md): queues, dead-letter queues, FIFO, SNS fan-out.
- [S3 and CloudFront on AWS, step by step](../03-storage-databases-monitoring/01-s3-and-cloudfront.md): custom domains, certificates, cache settings for the website.
- [CI/CD with GitHub Actions on AWS, step by step](../06-cicd-gitops/01-github-actions.md): OIDC, environments, approvals.
- [CloudWatch monitoring on AWS, step by step](../03-storage-databases-monitoring/07-cloudwatch.md): dashboards, alarms, Logs Insights.
- [Secrets Manager on AWS](../03-storage-databases-monitoring/03-secrets-manager.md): storing and rotating secrets.
- [Terraform on AWS, step by step](../04-iam-and-iac/02-terraform.md): the same infrastructure in Terraform.

### 25. Quick reference

```bash
# Build and deploy
sam validate --lint
sam build # after every code change
sam deploy # uses samconfig.toml
sam deploy --guided # first time, or to change answers

# Local testing
sam local invoke ValidateOrderFunction -e events/validate.json
sam local invoke CreateOrderFunction -e events/create-order.json --env-vars env.json
sam local generate-event sqs receive-message

# Dev loop and logs
sam sync --watch --stack-name lab-orders-dev
sam logs --stack-name lab-orders-dev --name CreateOrderFunction --tail
sam remote invoke DailyReportFunction --stack-name lab-orders-dev

# Website
scripts/upload-web.sh lab-orders-dev

# Clean up
aws s3 rm s3://lab-orders-web-123456789012-dev --recursive
sam delete --stack-name lab-orders-dev
```

Order to remember: design the flow (API, events, queue, workflow, schedule), write template.yaml, write the functions, sam build, test pieces with sam local, sam deploy --guided, upload the website, create a user and test end to end, add alarms and log retention, then move deploys to GitHub Actions with sam pipeline bootstrap.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: SQS and SNS](02-sqs-and-sns.md) · [Phase index](README.md) · [Next: Prometheus and Grafana →](../08-observability-reliability/01-prometheus-and-grafana.md)

<!-- /github-only -->
