<!-- github-only -->

[Home](../../README.md) / [Phase 7: Serverless and event-driven](README.md) / AWS Lambda

[← Previous: Helm and Argo CD on EKS](../06-cicd-gitops/03-helm-and-argo-cd.md) · [Phase index](README.md) · [Next: SQS and SNS →](02-sqs-and-sns.md)

<!-- /github-only -->

# AWS Lambda

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 1 of 3** in Phase 7: Serverless and event-driven\
> **Know first:** IAM in depth and CloudWatch.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Part A: What Lambda is](#part-a-what-lambda-is)
  - [What it does and when to use it](#what-it-does-and-when-to-use-it)
  - [Limits to know](#limits-to-know)
  - [Words you will see](#words-you-will-see)
- [Part B: Your first function](#part-b-your-first-function)
  - [Step 1: Create the execution role](#step-1-create-the-execution-role)
  - [Step 2: Create a function in the console](#step-2-create-a-function-in-the-console)
  - [Step 3: Create and call a function with the CLI](#step-3-create-and-call-a-function-with-the-cli)
  - [Step 4: Environment variables](#step-4-environment-variables)
  - [Step 5: Logs and metrics in CloudWatch](#step-5-logs-and-metrics-in-cloudwatch)
- [Part C: Triggers](#part-c-triggers)
  - [Step 6: Function URL (quickest HTTP endpoint)](#step-6-function-url-quickest-http-endpoint)
  - [Step 7: API Gateway HTTP API](#step-7-api-gateway-http-api)
  - [Step 8: Run a function when a file lands in S3](#step-8-run-a-function-when-a-file-lands-in-s3)
  - [Step 9: Run a function on a schedule](#step-9-run-a-function-on-a-schedule)
- [Part D: Lambda inside your VPC](#part-d-lambda-inside-your-vpc)
  - [Step 10: Reach app-private from a function](#step-10-reach-app-private-from-a-function)
- [Part E: Packaging and releases](#part-e-packaging-and-releases)
  - [Step 11: Add libraries to a zip](#step-11-add-libraries-to-a-zip)
  - [Step 12: Share code with a layer](#step-12-share-code-with-a-layer)
  - [Step 13: Versions and aliases](#step-13-versions-and-aliases)
  - [Step 14: Timeout and memory](#step-14-timeout-and-memory)
  - [Step 15: Deploy a container image from ECR](#step-15-deploy-a-container-image-from-ecr)
- [Part F: Running it well](#part-f-running-it-well)
  - [Costs](#costs)
  - [Clean-up](#clean-up)
  - [Troubleshooting](#troubleshooting)
  - [Quick reference](#quick-reference)
  - [Related guides](#related-guides)

<!-- /github-only -->

This guide builds Lambda functions in your lab in Asia Pacific (Mumbai), **ap-south-1**. It uses the lab you already have: **lab-vpc** with **public-subnet-1a**, **private-subnet-1a** and **private-subnet-1b**, the NAT gateway **lab-nat**, **lab-alb**, and **app-private** (10.0.2.15) running Nginx. Keep the console set to Mumbai for every step.

Names used in this guide: role **lab-lambda-role**, functions **hello-lab**, **s3-logger**, **nightly-job** and **vpc-check**, security group **lambda-sg**, layer **lab-utils**, ECR repository **hello-lab-image**. The account ID **123456789012** is a placeholder: use your own.

Runtimes checked on AWS's Lambda runtimes page on December 15, 2026: the newest Python runtime is **python3.15** and the newest Node.js runtime is **nodejs26.x**, both on Amazon Linux 2023. This guide uses **python3.14**, which AWS projects to support until June 2029 (see the runtimes page). Amazon Linux 2 reached end of life on June 30, 2026, so pick runtimes marked Amazon Linux 2023. AWS's documentation now calls these functions "Event Functions", so the console may show that name.

Related guides: [CloudWatch monitoring](../03-storage-databases-monitoring/07-cloudwatch.md) for alarms and dashboards, [Secrets Manager](../03-storage-databases-monitoring/03-secrets-manager.md) for passwords and keys, [S3 and CloudFront](../03-storage-databases-monitoring/01-s3-and-cloudfront.md) for buckets, and [Docker](../05-containers/01-docker.md) for building images.

## Part A: What Lambda is

### What it does and when to use it

Lambda runs your code when an event happens: an HTTP request, a file landing in S3, a schedule, a message in a queue. You upload the code, pick a runtime, memory and timeout, and AWS runs it on servers you never see. You pay per request and for the time the code runs, measured in GB-seconds (memory times duration). When nothing calls it, it costs nothing to run.

| Good fit for Lambda | Better on EC2 or containers |
| --- | --- |
| Small APIs and webhooks with uneven traffic | A full Laravel or Next.js app that runs all day |
| Reacting to S3 uploads (resize, scan, copy) | Jobs longer than 30 minutes |
| Scheduled jobs (nightly clean-up, reports) | Long-lived connections such as WebSockets held open by the server |
| Glue between AWS services (SQS, SNS, EventBridge) | Software that needs a fixed server, a GPU or special OS packages |
| Automation: start and stop EC2, rotate keys, tag resources | Steady high traffic where a reserved server costs less |

PHP is not a managed runtime. To run PHP or Laravel on Lambda, people use the open-source Bref project, which runs on the OS-only runtime **provided.al2023**. For your Laravel work, keep the app on EC2 or ECS and use Lambda for side jobs written in Python or Node.js.

### Limits to know

From AWS's Lambda quotas page, checked December 15, 2026:

| Setting | Limit |
| --- | --- |
| Memory | 128 MB to 10,240 MB. CPU grows with memory: 1,769 MB equals one vCPU. |
| Timeout | Default 3 seconds, maximum 1,800 seconds (30 minutes) |
| /tmp storage | 512 MB to 10,240 MB |
| Environment variables | 4 KB in total per function |
| Zip upload | 50 MB zipped (larger through S3), 250 MB unzipped including layers |
| Container image | 10 GB uncompressed |
| Layers | 5 per function |
| Payload | 6 MB request and 6 MB response (synchronous), 1 MB (asynchronous) |
| Concurrency | 1,000 per Region by default. New accounts start lower and AWS raises it with use. Check Service Quotas. |

### Words you will see

- **Handler:** the function Lambda calls, written as file.function, for example **app.handler**.
- **Event:** the JSON input. Its shape depends on what called the function.
- **Execution role:** the IAM role the code runs as. It decides what the code may touch.
- **Resource-based policy:** who may call the function (S3, API Gateway, the public through a function URL).
- **Cold start:** the first call on a new execution environment, which takes longer because Lambda loads your code. Later calls reuse it.
- **Synchronous and asynchronous:** API Gateway and function URLs wait for the answer. S3 and EventBridge drop the event off and Lambda retries on failure.

## Part B: Your first function

### Step 1: Create the execution role

1. Open **IAM**, **Roles**, **Create role**.
2. **Trusted entity type:** AWS service. **Use case:** Lambda. Click **Next**.
3. Tick **AWSLambdaBasicExecutionRole**. This lets the function write logs to CloudWatch. Click **Next**.
4. **Role name:** lab-lambda-role. Click **Create role**.

The same with the CLI. Save the trust policy as trust-lambda.json:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "lambda.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

Then run:

```bash
aws iam create-role --role-name lab-lambda-role \
  --assume-role-policy-document file://trust-lambda.json

aws iam attach-role-policy --role-name lab-lambda-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

Give the role only what the code needs. Add more policies to it as later steps say, never AdministratorAccess.

### Step 2: Create a function in the console

1. Open **Lambda**, **Functions**, **Create function**.
2. Choose **Author from scratch**. **Function name:** hello-lab.
3. **Runtime:** Python 3.14. **Architecture:** arm64 (Graviton, cheaper per GB-second than x86_64 for most code).
4. Open **Change default execution role**, choose **Use an existing role**, pick lab-lambda-role.
5. Click **Create function**.
6. In the **Code** tab, replace the code in lambda_function.py with the code below, then click **Deploy**.
7. Click **Test**, create a test event named hello with the body {"name": "Bayazid"}, save it and run it. The result shows the response, the log lines and a REPORT line with duration and memory used.

```
import json
import os


def lambda_handler(event, context):
    name = event.get("name", "world")
    stage = os.environ.get("STAGE", "dev")
    print(f"Request {context.aws_request_id} for {name}")
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"message": f"Hello {name}", "stage": stage}),
    }
```

The console's handler setting is **lambda_function.lambda_handler**: the file name, then the function name. If you rename either, change the handler in **Runtime settings**, **Edit**.

### Step 3: Create and call a function with the CLI

On your laptop or on an EC2 server with the AWS CLI v2. Save the same code as app.py, but rename the function to handler. Then:

```bash
zip function.zip app.py

aws lambda create-function \
  --region ap-south-1 \
  --function-name hello-cli \
  --runtime python3.14 \
  --architectures arm64 \
  --handler app.handler \
  --role arn:aws:iam::123456789012:role/lab-lambda-role \
  --zip-file fileb://function.zip \
  --timeout 10 \
  --memory-size 256

aws lambda invoke --region ap-south-1 \
  --function-name hello-cli \
  --cli-binary-format raw-in-base64-out \
  --payload '{"name": "Bayazid"}' \
  response.json

cat response.json
```

After you change the code, upload it again:

```bash
zip function.zip app.py
aws lambda update-function-code --region ap-south-1 \
  --function-name hello-cli --zip-file fileb://function.zip
```

Without **--cli-binary-format raw-in-base64-out**, CLI v2 expects the payload in base64 and the call fails with an invalid JSON error.

### Step 4: Environment variables

1. Open hello-lab, **Configuration**, **Environment variables**, **Edit**.
2. **Add environment variable:** key STAGE, value lab. Click **Save**.
3. Run the test again. The response now shows "stage": "lab".

```bash
aws lambda update-function-configuration --region ap-south-1 \
  --function-name hello-cli \
  --environment "Variables={STAGE=lab,LOG_LEVEL=INFO}"
```

This command replaces all variables, so list every one each time. Variables are encrypted at rest, but anyone who can view the function in the console can read them. Keep passwords and API keys in Secrets Manager and read them in code; the [Secrets Manager guide](../03-storage-databases-monitoring/03-secrets-manager.md) shows how, and the role then needs secretsmanager:GetSecretValue on that one secret.

### Step 5: Logs and metrics in CloudWatch

Every print() and every error goes to the log group **/aws/lambda/hello-lab**. Lambda creates it on the first run.

1. Open hello-lab, **Monitor** tab, **View CloudWatch logs**.
2. Open the newest log stream. Each call starts with START, ends with END and a REPORT line that shows Duration, Billed Duration, Memory Size, Max Memory Used and, on a cold start, Init Duration.
3. Set retention so old logs don't pile up: **CloudWatch**, **Log groups**, select /aws/lambda/hello-lab, **Actions**, **Edit retention setting**, 14 days.

```bash
aws logs tail /aws/lambda/hello-lab --follow --region ap-south-1

aws logs put-retention-policy --region ap-south-1 \
  --log-group-name /aws/lambda/hello-lab --retention-in-days 14
```

To get logs as JSON, which makes Logs Insights queries easier: **Configuration**, **Monitoring and operations tools**, **Logging configuration**, **Edit**, **Log format:** JSON.

The metrics to watch are Invocations, Errors, Duration, Throttles and ConcurrentExecutions, under **CloudWatch**, **Metrics**, **Lambda**. Put an alarm on Errors (sum at least 1 over 5 minutes) that sends to your **lab-alerts** SNS topic. The [CloudWatch guide](../03-storage-databases-monitoring/07-cloudwatch.md) has the alarm steps and Logs Insights queries.

## Part C: Triggers

### Step 6: Function URL (quickest HTTP endpoint)

A function URL gives the function its own HTTPS address, with no API Gateway. Good for webhooks and quick tests.

1. Open hello-lab, **Configuration**, **Function URL**, **Create function URL**.
2. **Auth type:** NONE for a public test, or AWS_IAM so only signed requests from your IAM users and roles work.
3. Under **Additional settings**, tick **Configure cross-origin resource sharing (CORS)** only if a browser page on another domain calls it.
4. Click **Save** and copy the URL, which ends in lambda-url.ap-south-1.on.aws.

```bash
curl "https://abc123example.lambda-url.ap-south-1.on.aws/"
```

A URL call sends an HTTP event, not your test event, so name comes out as "world". Read query strings from event\["queryStringParameters"\] and the body from event\["body"\].

The console adds the permissions for NONE by itself. With the CLI you add them yourself. Since October 2025 a new function URL needs two permissions, lambda:InvokeFunctionUrl and lambda:InvokeFunction, or every call gets 403 Forbidden:

```bash
aws lambda create-function-url-config --region ap-south-1 \
  --function-name hello-cli --auth-type NONE

aws lambda add-permission --region ap-south-1 \
  --function-name hello-cli \
  --statement-id UrlPolicyInvokeURL \
  --action lambda:InvokeFunctionUrl \
  --principal "*" \
  --function-url-auth-type NONE

aws lambda add-permission --region ap-south-1 \
  --function-name hello-cli \
  --statement-id UrlPolicyInvokeFunction \
  --action lambda:InvokeFunction \
  --principal "*" \
  --invoked-via-function-url
```

Anyone who has a NONE URL can call it and run up your bill. Use NONE only for tests, and delete the URL afterwards. Deleting the URL does not delete those two permissions, so remove them on the **Permissions** tab too.

### Step 7: API Gateway HTTP API

Use API Gateway when you want routes, a custom domain, JWT or Cognito auth, throttling or one API in front of several functions.

1. Open hello-lab, click **Add trigger**, choose **API Gateway**.
2. Choose **Create a new API**, **HTTP API**. **Security:** Open (for the lab). Click **Add**.
3. Back on the function, **Configuration**, **Triggers** shows the API endpoint, something like https://abcd1234.execute-api.ap-south-1.amazonaws.com/default/hello-lab.
4. Call it with curl and check the logs.

```bash
curl "https://abcd1234.execute-api.ap-south-1.amazonaws.com/default/hello-lab?name=Bayazid"
```

To build it by hand instead: **API Gateway**, **Create API**, **HTTP API**, **Build**, add a Lambda integration for hello-lab, add a route such as GET /hello, keep the **$default** stage with auto-deploy. An HTTP API waits at most 30 seconds for the function, so keep API functions well under that even though Lambda itself allows 30 minutes.

The event uses payload format 2.0: the path is in event\["rawPath"\], the method in event\["requestContext"\]\["http"\]\["method"\], query strings in event\["queryStringParameters"\]. Return statusCode, headers and body as in Step 2. For a custom domain with HTTPS, use an ACM certificate in ap-south-1 and a Route 53 alias record, as in your SSL and Route 53 guides.

### Step 8: Run a function when a file lands in S3

Use a separate bucket for this, not your website bucket. Example name: bayazid-lab-uploads-2026.

1. Create the bucket in ap-south-1 with Block Public Access on (see the [S3 and CloudFront guide](../03-storage-databases-monitoring/01-s3-and-cloudfront.md)).
2. Create a function named s3-logger, Python 3.14, arm64, role lab-lambda-role, with the code below. Deploy.
3. Give the role read access to that bucket: **IAM**, **Roles**, lab-lambda-role, **Add permissions**, **Create inline policy**, JSON tab, paste the policy below, name it s3-uploads-read.
4. On s3-logger, click **Add trigger**, choose **S3**. **Bucket:** bayazid-lab-uploads-2026. **Event types:** All object create events. **Prefix:** uploads/. Tick the acknowledgement and click **Add**.
5. Upload any file to uploads/ in the bucket, then check the s3-logger logs.

```python
import urllib.parse
import boto3

s3 = boto3.client("s3")


def lambda_handler(event, context):
    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
        head = s3.head_object(Bucket=bucket, Key=key)
        print(f"New file s3://{bucket}/{key}, {head['ContentLength']} bytes, type {head.get('ContentType')}")
    return {"processed": len(event["Records"])}
```

Policy for the role:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::bayazid-lab-uploads-2026/uploads/*"
    }
  ]
}
```

Never let a function write its output back to the same bucket and prefix that triggers it. Each write fires the function again and the loop runs until you stop it. Write results to another bucket or to a prefix such as processed/ that the trigger does not watch.

S3 calls Lambda asynchronously. If the code fails, Lambda tries twice more. To keep failed events, add a destination under **Configuration**, **Asynchronous invocation**: **On failure** to an SQS queue or SNS topic.

### Step 9: Run a function on a schedule

EventBridge Scheduler is the current way to run a function at set times, and it understands time zones, so 2 AM can mean 2 AM in Dhaka.

1. Create a function named nightly-job (Python 3.14, arm64, lab-lambda-role). Code: print("nightly job ran") and return.
2. Open **Amazon EventBridge**, **Scheduler**, **Schedules**, **Create schedule**.
3. **Schedule name:** lab-nightly-job. **Occurrence:** Recurring schedule, **Cron-based schedule**.
4. **Cron expression:** minutes 0, hours 2, day of month \*, month \*, day of week ?, year \*. **Flexible time window:** Off. **Time zone:** Asia/Dhaka. Click **Next**.
5. **Target:** AWS Lambda Invoke, function nightly-job. Click **Next**.
6. **Permissions:** Create new role for this schedule. Click **Next**, then **Create schedule**.

For a test, use a rate-based schedule of 5 minutes, check the logs, then change it back. The CLI version needs a role that Scheduler can assume with lambda:InvokeFunction on the function. The console made one when you created the schedule, so put its ARN in place of scheduler-lab-role below:

```bash
aws scheduler create-schedule --region ap-south-1 \
  --name lab-nightly-job \
  --schedule-expression "cron(0 2 * * ? *)" \
  --schedule-expression-timezone "Asia/Dhaka" \
  --flexible-time-window Mode=OFF \
  --target Arn=arn:aws:lambda:ap-south-1:123456789012:function:nightly-job,RoleArn=arn:aws:iam::123456789012:role/scheduler-lab-role
```

Useful nightly jobs for your lab: stop app-private and web-public at night and start them in the morning (the role then needs ec2:StopInstances and ec2:StartInstances on those two instances), delete old snapshots, or post a daily cost summary to lab-alerts.

## Part D: Lambda inside your VPC

### Step 10: Reach app-private from a function

By default a function runs outside your VPC. It can reach the internet and public AWS APIs, but not private addresses such as app-private (10.0.2.15) or an RDS database. Attach the function to the VPC to reach them. Lambda then places network interfaces in the subnets you pick.

First check the subnets: open **VPC**, **Route tables**, **private-rt**, **Subnet associations**. Both private-subnet-1a and private-subnet-1b should be listed, so both send internet traffic through lab-nat. If private-subnet-1b is missing, add it with **Edit subnet associations**.

1. Create the security group: **VPC**, **Security groups**, **Create security group**. **Name:** lambda-sg. **Description:** Lambda functions in lab-vpc. **VPC:** lab-vpc. No inbound rules. Keep the default outbound rule (all traffic). Click **Create security group**.
2. Let lambda-sg reach Nginx: open **private-app-sg**, **Inbound rules**, **Edit inbound rules**, **Add rule**. **Type:** HTTP, port 80. **Source:** Custom, lambda-sg. Click **Save rules**.
3. Give the role network rights: **IAM**, **Roles**, lab-lambda-role, **Add permissions**, **Attach policies**, tick **AWSLambdaVPCAccessExecutionRole**.
4. Create a function named vpc-check (Python 3.14, arm64, lab-lambda-role) with the code below. **Timeout:** 10 seconds under **Configuration**, **General configuration**.
5. Open vpc-check, **Configuration**, **VPC**, **Edit**. **VPC:** lab-vpc. **Subnets:** private-subnet-1a and private-subnet-1b. **Security groups:** lambda-sg. Click **Save**. The update takes a minute or two.
6. Run a test. The first result shows the Nginx page from app-private. The second shows that outbound internet works through the NAT gateway.

```
import urllib.request


def lambda_handler(event, context):
    results = {}
    for name, url in [
        ("app-private", "http://10.0.2.15/"),
        ("internet", "https://checkip.amazonaws.com/"),
    ]:
        try:
            with urllib.request.urlopen(url, timeout=4) as resp:
                results[name] = f"{resp.status} {resp.read(80).decode(errors='replace').strip()}"
        except Exception as err:
            results[name] = f"failed: {err}"
    print(results)
    return results
```

The internet result shows the Elastic IP of lab-nat, because all outbound traffic leaves through the NAT gateway.

Rules for VPC functions:

- Use private subnets only. A function never gets a public IP, so in a public subnet it has no internet at all, even with an internet gateway.
- Pick at least two subnets in different Availability Zones, so the function keeps working if one zone has trouble.
- Without a NAT gateway, a VPC function can't reach the internet or public AWS APIs such as Secrets Manager. Either keep lab-nat, or add VPC endpoints: a gateway endpoint for S3 (no hourly charge) and interface endpoints for services such as Secrets Manager.
- To reach RDS, add an inbound rule on db-sg for MySQL port 3306 from lambda-sg, as in the [RDS guide](../03-storage-databases-monitoring/02-rds.md). Many functions opening connections at once can use up the database's connection limit; RDS Proxy pools them.
- Deleting a VPC function can leave its network interfaces for a while. Lambda removes them itself. Wait before you delete lambda-sg or the subnets.

## Part E: Packaging and releases

### Step 11: Add libraries to a zip

The Python runtime includes boto3, but you should package your own copy and any other library. Build for the function's architecture, here Linux arm64:

```bash
mkdir -p build
pip install requests -t build/ \
  --platform manylinux2014_aarch64 \
  --implementation cp \
  --python-version 3.14 \
  --only-binary=:all:
cp app.py build/
cd build
zip -r ../function.zip .
cd ..
aws lambda update-function-code --region ap-south-1 \
  --function-name hello-cli --zip-file fileb://function.zip
```

The files must sit at the top of the zip, not inside a build folder. For an x86_64 function, use manylinux2014_x86_64 instead.

### Step 12: Share code with a layer

A layer is a zip that Lambda unpacks into /opt for every function that uses it. Use one for libraries or helper code that several functions share. For Python, the files must be inside a folder named python.

```bash
mkdir -p layer/python
pip install requests -t layer/python \
  --platform manylinux2014_aarch64 \
  --implementation cp \
  --python-version 3.14 \
  --only-binary=:all:
cd layer
zip -r ../lab-utils.zip python
cd ..

aws lambda publish-layer-version --region ap-south-1 \
  --layer-name lab-utils \
  --zip-file fileb://lab-utils.zip \
  --compatible-runtimes python3.14 \
  --compatible-architectures arm64

aws lambda update-function-configuration --region ap-south-1 \
  --function-name hello-cli \
  --layers arn:aws:lambda:ap-south-1:123456789012:layer:lab-utils:1
```

In the console: **Lambda**, **Layers**, **Create layer**, upload the zip. Then on the function, **Code** tab, scroll to **Layers**, **Add a layer**, **Custom layers**, lab-utils, version 1. Each publish makes a new version number, and functions keep the version they were given until you change it.

### Step 13: Versions and aliases

The code you edit is **$LATEST**. Publishing makes a numbered version that never changes. An alias such as live points to a version, so callers use the alias and you move it to release or roll back.

1. Open hello-lab, **Versions** tab, **Publish new version**, description v1. This creates version 1.
2. **Aliases** tab, **Create alias**. **Name:** live. **Version:** 1. Click **Save**.
3. Point your triggers at the alias (the function URL or API integration of hello-lab:live), not at the function itself.
4. Change the code, deploy, publish version 2.
5. To try version 2 on a share of traffic: edit the alias, **Weighted alias**, version 2 with weight 10. Watch Errors, then move the alias fully to 2. To roll back, point live at 1 again.

```bash
aws lambda publish-version --region ap-south-1 \
  --function-name hello-cli --description "v1"

aws lambda create-alias --region ap-south-1 \
  --function-name hello-cli --name live --function-version 1

aws lambda update-alias --region ap-south-1 \
  --function-name hello-cli --name live --function-version 1 \
  --routing-config AdditionalVersionWeights={"2"=0.1}

aws lambda update-alias --region ap-south-1 \
  --function-name hello-cli --name live --function-version 2 \
  --routing-config AdditionalVersionWeights={}
```

Environment variables are saved inside each version, so publish a new version after you change them.

### Step 14: Timeout and memory

1. Open the function, **Configuration**, **General configuration**, **Edit**.
2. Set **Memory** and **Timeout**, and **Ephemeral storage** if the code writes large files to /tmp. Click **Save**.

```bash
aws lambda update-function-configuration --region ap-south-1 \
  --function-name hello-cli --memory-size 512 --timeout 30
```

- **Timeout:** set it a little above the slowest normal run. The 3-second default is too short for anything that calls a database or another service. A function behind API Gateway should finish in under 30 seconds.
- **Memory:** more memory also gives more CPU, so a slow function often runs faster and costs about the same at 512 MB or 1,024 MB as at 128 MB. Compare Duration and Max Memory Used in the REPORT lines at two or three settings and keep the cheapest that is fast enough. The open-source AWS Lambda Power Tuning tool runs this test for you.
- **Reserved concurrency:** under **Configuration**, **Concurrency**, caps how many copies of one function run at once. Set it on lab functions, such as 5, so a loop or a flood of calls can't run hundreds at once. Setting it to 0 stops the function from running at all.
- **Cold starts:** smaller packages start faster. Provisioned concurrency keeps copies warm but is charged while it is on, so leave it off in the lab.

### Step 15: Deploy a container image from ECR

Use an image when the code needs system packages or is bigger than the 250 MB zip limit. Build on AWS's base image, which already holds the runtime. The [Docker guide](../05-containers/01-docker.md) covers installing Docker and ECR in more depth.

Folder with app.py (handler named handler), requirements.txt and this Dockerfile:

```dockerfile
FROM public.ecr.aws/lambda/python:3.14

COPY requirements.txt /var/task/
RUN pip install -r /var/task/requirements.txt --target /var/task

COPY app.py /var/task/

CMD [ "app.handler" ]
aws ecr create-repository --region ap-south-1 --repository-name hello-lab-image

aws ecr get-login-password --region ap-south-1 | docker login --username AWS \
  --password-stdin 123456789012.dkr.ecr.ap-south-1.amazonaws.com

docker buildx build --platform linux/arm64 --provenance=false \
  -t 123456789012.dkr.ecr.ap-south-1.amazonaws.com/hello-lab-image:v1 --push .

aws lambda create-function --region ap-south-1 \
  --function-name hello-image \
  --package-type Image \
  --code ImageUri=123456789012.dkr.ecr.ap-south-1.amazonaws.com/hello-lab-image:v1 \
  --architectures arm64 \
  --role arn:aws:iam::123456789012:role/lab-lambda-role \
  --timeout 10

aws lambda invoke --region ap-south-1 --function-name hello-image \
  --cli-binary-format raw-in-base64-out --payload '{"name": "Bayazid"}' out.json
```

Notes on images:

- **--provenance=false** stops buildx from pushing a multi-part manifest that Lambda refuses. The **--platform** must match the function's architecture.
- To test on your laptop first: docker run -p 9000:8080 with the image, then post an event to http://localhost:9000/2015-03-31/functions/function/invocations.
- A function does not follow the tag. After pushing a new v2 image, run aws lambda update-function-code with --image-uri pointing at the new tag.
- The repository must be in the same Region and account as the function. Add an ECR lifecycle policy so old images get deleted.

## Part F: Running it well

### Costs

No prices are quoted here; check the AWS Lambda pricing page for ap-south-1 before you rely on a number. What you pay for:

- Requests and compute time (GB-seconds). Lambda has a monthly free tier that covers lab use.
- The NAT gateway, charged by the hour and per GB, if VPC functions reach the internet through it.
- CloudWatch Logs storage, which is why Step 5 sets retention.
- API Gateway requests, ECR image storage and provisioned concurrency, if you use them.

### Clean-up

1. Delete the functions: hello-lab, hello-cli, s3-logger, nightly-job, vpc-check, hello-image (**Lambda**, **Functions**, select, **Actions**, **Delete**).
2. Delete the schedule lab-nightly-job in EventBridge Scheduler, and its role.
3. Delete the HTTP API in API Gateway.
4. Empty and delete bayazid-lab-uploads-2026.
5. Delete the ECR repository hello-lab-image.
6. Delete the layer versions of lab-utils.
7. Delete the log groups /aws/lambda/\*.
8. Remove the lambda-sg rule from private-app-sg, then delete lambda-sg once its network interfaces are gone.
9. Delete lab-lambda-role last.

### Troubleshooting

| Problem | Likely cause | Fix |
| --- | --- | --- |
| Task timed out after 3.00 seconds | Default timeout, or the code waits on something it can't reach | Raise the timeout. If it is a VPC function, check the NAT route, security groups and endpoints. |
| Runtime.ImportModuleError: No module named 'app' | Handler name doesn't match the file, or files are inside a folder in the zip | Set the handler to file.function. Zip from inside the build folder. |
| No module named 'requests' | Library not packaged, or built for the wrong architecture | Install with -t and the right --platform (Step 11), or use a layer. |
| AccessDeniedException in the logs | Execution role lacks a permission | Add only that action and resource to lab-lambda-role. |
| Function URL returns 403 Forbidden | Missing lambda:InvokeFunction or lambda:InvokeFunctionUrl permission | Add both permissions (Step 6), or recreate the URL in the console. |
| API Gateway returns 500 or Internal server error | Function crashed or returned the wrong shape | Check the logs. Return statusCode, headers and a string body. |
| API Gateway returns 503 or 504 after 30 seconds | Function ran past the API's 30-second limit | Make it faster, or hand long work to SQS or a background function. |
| VPC function can't reach the internet or AWS APIs | Subnet has no NAT route, or the function is in a public subnet | Use private subnets routed to lab-nat, or add VPC endpoints. |
| VPC function can't reach app-private | private-app-sg doesn't allow lambda-sg on port 80 | Add the inbound rule (Step 10). Check Nginx is running on app-private. |
| Saving VPC settings fails with an EC2 permission error | Role lacks AWSLambdaVPCAccessExecutionRole | Attach it to lab-lambda-role. |
| S3 trigger fires again and again | Function writes back to the prefix it watches | Set reserved concurrency to 0 to stop it, then write output elsewhere. |
| Nothing in the logs | Role lacks AWSLambdaBasicExecutionRole, or the trigger never fired | Attach the policy. Check the trigger is enabled and the prefix matches. |
| Rate exceeded or TooManyRequestsException | Concurrency limit reached | Check Throttles. Lower the load or request a higher quota. |
| Image function fails with image manifest not supported | Pushed with provenance or wrong platform | Rebuild with --provenance=false and the right --platform. |
| Payload error on aws lambda invoke | CLI v2 expects base64 | Add --cli-binary-format raw-in-base64-out. |
| First request slow, later ones fast | Cold start | Normal. Shrink the package, raise memory, or use provisioned concurrency for production. |

### Quick reference

| Task | Command |
| --- | --- |
| List functions | aws lambda list-functions --region ap-south-1 |
| Show settings | aws lambda get-function-configuration --function-name hello-cli |
| Call a function | aws lambda invoke --function-name hello-cli --cli-binary-format raw-in-base64-out --payload '{}' out.json |
| Upload new code | aws lambda update-function-code --function-name hello-cli --zip-file fileb://function.zip |
| Change memory or timeout | aws lambda update-function-configuration --function-name hello-cli --memory-size 512 --timeout 30 |
| Follow logs | aws logs tail /aws/lambda/hello-cli --follow |
| Publish a version | aws lambda publish-version --function-name hello-cli |
| Move the live alias | aws lambda update-alias --function-name hello-cli --name live --function-version 2 |
| Show who may call it | aws lambda get-policy --function-name hello-cli |
| Cap concurrency | aws lambda put-function-concurrency --function-name hello-cli --reserved-concurrent-executions 5 |
| Delete a function | aws lambda delete-function --function-name hello-cli |

### Related guides

- [CloudWatch monitoring on AWS](../03-storage-databases-monitoring/07-cloudwatch.md): alarms, dashboards, Logs Insights.
- [Secrets Manager](../03-storage-databases-monitoring/03-secrets-manager.md): keeping passwords and API keys out of code and environment variables.
- [S3 and CloudFront](../03-storage-databases-monitoring/01-s3-and-cloudfront.md): buckets, policies and lifecycle rules.
- [RDS](../03-storage-databases-monitoring/02-rds.md): the database a VPC function can connect to.
- [Docker](../05-containers/01-docker.md): building and pushing images to ECR.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Helm and Argo CD on EKS](../06-cicd-gitops/03-helm-and-argo-cd.md) · [Phase index](README.md) · [Next: SQS and SNS →](02-sqs-and-sns.md)

<!-- /github-only -->
