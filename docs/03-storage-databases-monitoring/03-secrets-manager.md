<!-- github-only -->

[Home](../../README.md) / [Phase 3: Storage, databases and monitoring](README.md) / Secrets Manager

[← Previous: RDS](02-rds.md) · [Phase index](README.md) · [Next: DynamoDB →](04-dynamodb.md)

<!-- /github-only -->

# Secrets Manager

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/secrets-manager/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/secrets-manager/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 3 of 7** in Phase 3: Storage, databases and monitoring\
> **Know first:** RDS.\
> **Author:** Bayazid Hasan

<!-- github-only -->

## Contents

- [1. Why secrets don't belong in code or .env files](#1-why-secrets-dont-belong-in-code-or-env-files)
- [2. Secrets Manager or SSM Parameter Store](#2-secrets-manager-or-ssm-parameter-store)
- [3. The plan](#3-the-plan)
- [Step 1. Create a KMS key for your secrets (optional)](#step-1-create-a-kms-key-for-your-secrets-optional)
- [Step 2. Create a secret in the console](#step-2-create-a-secret-in-the-console)
- [Step 3. Create and update secrets with the CLI](#step-3-create-and-update-secrets-with-the-cli)
- [Step 4. Let only the app server's role read its secrets](#step-4-let-only-the-app-servers-role-read-its-secrets)
- [Step 5. Reach Secrets Manager from private subnets without the internet (optional)](#step-5-reach-secrets-manager-from-private-subnets-without-the-internet-optional)
- [Step 6. Read secrets from your app](#step-6-read-secrets-from-your-app)
- [Step 7. Rotate the appuser password automatically](#step-7-rotate-the-appuser-password-automatically)
- [Step 8. Secrets in ECS task definitions (brief)](#step-8-secrets-in-ecs-task-definitions-brief)
- [Step 9. Secrets in GitHub Actions (brief)](#step-9-secrets-in-github-actions-brief)
- [4. Resource policies and cross-account access](#4-resource-policies-and-cross-account-access)
- [5. Auditing with CloudTrail](#5-auditing-with-cloudtrail)
- [6. Deleting and restoring a secret](#6-deleting-and-restoring-a-secret)
- [7. Costs and clean-up](#7-costs-and-clean-up)
- [8. Common errors](#8-common-errors)
- [9. Quick reference](#9-quick-reference)
- [10. Related guides](#10-related-guides)

<!-- /github-only -->

This guide moves passwords, API keys and tokens out of your code and .env files and into AWS Secrets Manager. It shows how to create a secret, lock it down so only your app server can read it, read it from the server and from code, rotate a database password automatically, use secrets in ECS and GitHub Actions, audit who read them, and delete them safely. It uses the same names as your AWS lab.

- **Region:** ap-south-1 (Mumbai)
- **VPC:** lab-vpc, 10.0.0.0/16, with private-subnet-1a (and private-subnet-1b if you made it)
- **App server:** app-private, security group private-app-sg, instance profile EC2-SSM-Role
- **Database:** lab-db with database labdb and app user appuser, from the [RDS on AWS, step by step](02-rds.md) guide
- **New in this guide:** KMS key alias/lab-secrets, secrets lab/app/db and lab/app/api-keys, inline policy read-lab-app-secrets, endpoint security group endpoint-sg
- **Account ID in examples:** 123456789012. Replace it with your own (top right of the console).

The RDS guide already covers the master password that RDS keeps in Secrets Manager (the secret whose name starts with rds!db-). This guide builds on it and covers secrets you create yourself.

## 1. Why secrets don't belong in code or .env files

- **Git remembers everything.** A key committed once stays in the history even after you delete the line, and bots scan public repos for AWS keys within minutes.
- **.env files get copied.** They end up in backups, Docker images, zip files, chat messages and laptops. Every copy is a possible leak.
- **No record of who read it.** A file on disk gives no audit trail. Secrets Manager logs every read in CloudTrail.
- **Changing a password is painful.** With the password in five .env files, nobody rotates it. Secrets Manager can rotate it for you on a schedule.
- **Too many people can see it.** Anyone with server or repo access sees the .env. With Secrets Manager, IAM decides exactly which role can read which secret.

The rule: code and config files hold only the secret's name (for example lab/app/db). The value lives in Secrets Manager and is read at run time by a role that is allowed to read it. Keep .env out of Git with .gitignore, and keep only non-secret settings in it.

## 2. Secrets Manager or SSM Parameter Store

AWS has two places for configuration and secrets. Both encrypt with KMS and both are controlled by IAM.

|  | Secrets Manager | SSM Parameter Store |
| --- | --- | --- |
| Built for | Passwords, API keys, tokens | Any config value; SecureString type for secrets |
| Automatic rotation | Yes, built in, with ready-made functions for RDS | No; you build it yourself |
| Cost | A charge per secret per month plus API calls | Standard parameters have no monthly charge; Advanced parameters are charged |
| Size limit | 64 KB per secret | 4 KB (Standard), 8 KB (Advanced) |
| Cross-account access | Yes, with a resource policy | Only Advanced parameters, shared through AWS RAM |
| Copy to another region | Yes, replica secrets | No |
| Good for | Database passwords, third-party API keys, anything you want rotated | Feature flags, URLs, non-secret settings, cheap static secrets |

A simple split for your projects: database passwords and payment or API keys go in Secrets Manager; settings like APP_ENV, bucket names and URLs go in Parameter Store (Standard, String type). Parameter Store can also read a Secrets Manager secret through the path /aws/reference/secretsmanager/lab/app/db, so an app that already uses Parameter Store can reach both with one API.

## 3. The plan

1. A KMS key for your secrets (optional, but needed for cross-account access).
2. A secret for the app's database user and one for API keys.
3. An IAM policy so only EC2-SSM-Role can read those two secrets.
4. A VPC endpoint so private servers reach Secrets Manager without the NAT gateway (optional).
5. Read the secrets on app-private from the CLI and from code.
6. Automatic rotation for the appuser password.
7. Auditing, deleting and clean-up.

## Step 1. Create a KMS key for your secrets (optional)

Every secret is encrypted with a KMS key. If you do nothing, Secrets Manager uses the AWS managed key aws/secretsmanager, which has no monthly charge and works for everything inside one account. Create your own key (a customer managed key) when you want to control the key policy, share secrets with another account, or see key use separately in CloudTrail. A customer managed key has a monthly charge.

1. **KMS**, **Customer managed keys**, **Create key**.
2. **Key type:** Symmetric. **Key usage:** Encrypt and decrypt. Click **Next**.
3. **Alias:** lab-secrets. **Description:** Key for lab secrets. **Next**.
4. **Key administrators:** tick your admin user (bayazid-admin). **Next**.
5. **Key users:** tick EC2-SSM-Role. This lets the server's role decrypt secrets made with this key. **Next**, **Finish**.

Key rotation for this KMS key is a different thing from secret rotation. Open the key, **Key rotation** tab, and tick **Automatically rotate this KMS key** if you want AWS to change the key material yearly. Your secrets keep working.

## Step 2. Create a secret in the console

**A secret for the database user.** This stores appuser's login from the RDS guide, in the format RDS rotation expects.

1. **Secrets Manager**, **Store a new secret**.
2. **Secret type:** Credentials for Amazon RDS database.
3. **User name:** appuser. **Password:** appuser's current password.
4. **Encryption key:** alias/lab-secrets (or keep aws/secretsmanager).
5. **Database:** select lab-db. Click **Next**.
6. **Secret name:** lab/app/db. **Description:** Laravel app database login. Add a tag Project = lab. **Next**.
7. **Configure rotation:** leave it off for now. Step 7 turns it on. **Next**, then **Store**.

Open the secret and click **Retrieve secret value**. It is stored as JSON with engine, host, username, password, dbname and port. Copy the **Secret ARN**. It ends with the name plus a dash and six random characters, for example lab/app/db-AbCdEf.

**A secret for API keys.** Several related values can live in one secret as key/value pairs.

1. **Store a new secret**, **Secret type:** Other type of secret.
2. Under **Key/value pairs**, add rows such as STRIPE_SECRET_KEY, MAIL_PASSWORD and SMS_API_KEY with their values.
3. **Encryption key:** alias/lab-secrets. **Next**.
4. **Secret name:** lab/app/api-keys. **Next**, **Next**, **Store**.

Naming tip: use a path like project/environment/purpose, for example shop/prod/db and shop/staging/db. IAM policies can then allow a whole folder with one wildcard, such as shop/staging/\*.

## Step 3. Create and update secrets with the CLI

Run these from your laptop or from app-private as a user that can manage secrets. Put the value in a file instead of on the command line, so it doesn't land in your shell history.

```bash
cat > api-keys.json <<'EOF'
{"STRIPE_SECRET_KEY":"sk_test_xxx","MAIL_PASSWORD":"xxx","SMS_API_KEY":"xxx"}
EOF
```

```bash
aws secretsmanager create-secret --region ap-south-1 \
  --name lab/app/api-keys \
  --description "Third-party API keys for the lab app" \
  --kms-key-id alias/lab-secrets \
  --secret-string file://api-keys.json \
  --tags Key=Project,Value=lab
```

```
shred -u api-keys.json
```

Other everyday commands:

```
# list secrets (names only, no values)
aws secretsmanager list-secrets --region ap-south-1 --query "SecretList[].Name"
```

```
# show details, rotation and versions (no value)
aws secretsmanager describe-secret --region ap-south-1 --secret-id lab/app/api-keys
```

```
# store a new value (creates a new version, the old one becomes AWSPREVIOUS)
aws secretsmanager put-secret-value --region ap-south-1 \
  --secret-id lab/app/api-keys --secret-string file://api-keys.json
```

```
# change the description or the KMS key
aws secretsmanager update-secret --region ap-south-1 \
  --secret-id lab/app/api-keys --description "Lab app API keys"
```

```
# make a strong random password
aws secretsmanager get-random-password --password-length 32 \
  --exclude-punctuation --query RandomPassword --output text
```

Each secret keeps versions with labels. AWSCURRENT is the value apps get by default, AWSPREVIOUS is the one before it, and AWSPENDING appears only while a rotation is running. To go back to the previous value, move the AWSCURRENT label to the AWSPREVIOUS version with update-secret-version-stage.

## Step 4. Let only the app server's role read its secrets

Give EC2-SSM-Role read access to exactly two secrets and nothing else. Never use secretsmanager:\* or Resource \* for an app.

1. **IAM**, **Roles**, EC2-SSM-Role, **Add permissions**, **Create inline policy**, **JSON**.
2. Paste the policy below. The -?????? at the end matches the six random characters AWS adds to every secret ARN, and nothing more.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadLabAppSecrets",
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": [
        "arn:aws:secretsmanager:ap-south-1:123456789012:secret:lab/app/db-??????",
        "arn:aws:secretsmanager:ap-south-1:123456789012:secret:lab/app/api-keys-??????"
      ]
    },
    {
      "Sid": "DecryptWithLabKey",
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "arn:aws:kms:ap-south-1:123456789012:key/<KEY_ID_OF_lab-secrets>",
      "Condition": {
        "StringEquals": { "kms:ViaService": "secretsmanager.ap-south-1.amazonaws.com" }
      }
    }
  ]
}
```

Click **Next**, name it read-lab-app-secrets and click **Create policy**. Leave out the second statement if your secrets use the default aws/secretsmanager key. The kms:ViaService condition means the role can use the key only through Secrets Manager, not to decrypt anything else directly.

**Test from app-private** (connect with Session Manager):

```bash
aws secretsmanager get-secret-value --region ap-south-1 --secret-id lab/app/db \
  --query SecretString --output text | jq -r .username
```

```bash
aws secretsmanager list-secrets --region ap-south-1 # should fail: AccessDenied
```

The first command prints appuser. The second should fail, because the role may read only those two secrets, not list them. That is what you want.

To let a person (not a server) read one secret, attach the same kind of policy to their IAM user or group instead, with just that secret's ARN.

## Step 5. Reach Secrets Manager from private subnets without the internet (optional)

app-private reaches the Secrets Manager API through the NAT gateway today. An interface VPC endpoint keeps that traffic inside AWS and lets servers in subnets with no NAT read secrets. An interface endpoint is charged per hour per Availability Zone, so for the lab this is optional.

1. **EC2**, **Security Groups**, **Create security group**. **Name:** endpoint-sg. **VPC:** lab-vpc. **Inbound:** HTTPS 443 from private-app-sg. **Create**.
2. **VPC**, **Endpoints**, **Create endpoint**. **Name:** lab-secretsmanager-endpoint.
3. **Type** (or **Service category**): AWS services. Search secretsmanager and pick com.amazonaws.ap-south-1.secretsmanager.
4. **VPC:** lab-vpc. Under **Additional settings**, keep **Enable DNS name** ticked.
5. **Subnets:** tick private-subnet-1a (and private-subnet-1b). **Security groups:** endpoint-sg.
6. **Policy:** Full access. Click **Create endpoint** and wait for **Available**.

Check it from app-private. The name should now resolve to 10.0.x.x addresses:

```
dig +short secretsmanager.ap-south-1.amazonaws.com
```

Nothing in your app changes: the same API name now goes to the endpoint. Add a KMS endpoint (com.amazonaws.ap-south-1.kms) the same way only if your code calls KMS directly.

## Step 6. Read secrets from your app

**Shell, for scripts and quick checks:**

```bash
sudo apt install -y jq # Ubuntu; on Amazon Linux: sudo dnf install -y jq
aws secretsmanager get-secret-value --region ap-south-1 \
  --secret-id lab/app/api-keys --query SecretString --output text \
  | jq -r .STRIPE_SECRET_KEY
```

Don't write the value into a file or echo it into logs. Read it where you need it.

**Node.js or Next.js (AWS SDK v3).** Install with npm install @aws-sdk/client-secrets-manager. On EC2 the SDK picks up EC2-SSM-Role by itself; no access keys are needed.

```
import {
  SecretsManagerClient,
  GetSecretValueCommand,
} from "@aws-sdk/client-secrets-manager";
```

```
const client = new SecretsManagerClient({ region: "ap-south-1" });
let cached = null;
let cachedAt = 0;
```

```
export async function getDbSecret() {
  if (cached && Date.now() - cachedAt < 5 * 60 * 1000) return cached; // 5 minutes
  const res = await client.send(
    new GetSecretValueCommand({ SecretId: "lab/app/db" })
  );
  cached = JSON.parse(res.SecretString);
  cachedAt = Date.now();
  return cached; // { username, password, host, port, dbname, engine }
}
```

**Laravel (AWS SDK for PHP).** Install with composer require aws/aws-sdk-php. Put this in the boot method of app/Providers/AppServiceProvider.php, so the database password never sits in .env:

```
use Aws\SecretsManager\SecretsManagerClient;
use Illuminate\Support\Facades\Cache;
```

```
public function boot(): void
{
    $secret = Cache::store('file')->remember('lab-app-db-secret', 600, function () {
        $client = new SecretsManagerClient(['region' => 'ap-south-1', 'version' => 'latest']);
        $result = $client->getSecretValue(['SecretId' => 'lab/app/db']);
        return json_decode($result['SecretString'], true);
    });
```

```
    config([
        'database.connections.mysql.host'     => $secret['host'],
        'database.connections.mysql.username' => $secret['username'],
        'database.connections.mysql.password' => $secret['password'],
    ]);
}
```

Use the file or Redis cache store here, not the database store, because the database login is what you are fetching. Keep the cache short (Step 7 explains why), and after a rotation run php artisan cache:forget lab-app-db-secret or wait for it to expire.

**Caching without code changes.** AWS also offers the Secrets Manager Agent, a small local service on the server that caches secrets and serves them on localhost, and caching libraries for Python, Java, Go and .NET. Look at them when many processes read the same secret.

**Docker containers on EC2** (see [Docker on AWS, step by step](../05-containers/01-docker.md)): if the SDK inside a container can't find credentials, raise the instance metadata hop limit to 2 (EC2, select the instance, Actions, Instance settings, Modify instance metadata options, Metadata response hop limit 2).

## Step 7. Rotate the appuser password automatically

Rotation means Secrets Manager changes the database password on a schedule and stores the new one in the secret. It runs a Lambda function in four stages: create a new password (AWSPENDING), set it in the database, test it, then make it AWSCURRENT.

**Two strategies:**

- **Single user:** the user changes its own password. Simple, but for a few seconds during rotation, an app holding the old password can fail to log in. Fine for the lab.
- **Alternating users:** two database users (appuser and appuser_clone) take turns, using a separate admin secret to change passwords. No login gap. Use it for production.

**Turn it on:**

1. **Secrets Manager**, open lab/app/db, **Rotation** tab, **Edit rotation**.
2. Tick **Automatic rotation**. **Rotation schedule:** Schedule expression builder, every 30 days (the shortest allowed is every 4 hours). Optionally set a **Window duration** so it happens at night Dhaka time.
3. **Rotation function:** Create a rotation function. **Function name:** lab-app-db-rotation.
4. **Use separate credentials to rotate this secret:** No (single user). For alternating users, choose Yes and pick the RDS master secret (rds!db-...).
5. Untick **Rotate immediately when the secret is stored** until the network checks below are done. Click **Save**.

**Network checks so rotation can work.** The rotation function runs inside lab-vpc and needs to reach two things:

1. **The database.** Open **Lambda**, lab-app-db-rotation, **Configuration**, **VPC** and note its security group. If it uses db-sg, add an inbound rule to db-sg: MYSQL/Aurora 3306 from db-sg itself. If it uses another group, allow that group instead.
2. **The Secrets Manager API.** Through the NAT gateway (private-rt already has it) or the endpoint from Step 5. If you use the endpoint, add the function's security group to endpoint-sg's inbound 443 rule.
3. appuser was created with host 10.0.%, so the function's private address can log in. Nothing to change there.

**Test it:** on the **Rotation** tab click **Rotate secret immediately**. After a minute, **Retrieve secret value** shows a new password, and on app-private this works with it:

```
mysql -h lab-db.xxxxxxxxxxxx.ap-south-1.rds.amazonaws.com -u appuser -p labdb
```

If rotation fails, the function's log in CloudWatch Logs (log group /aws/lambda/lab-app-db-rotation) says which stage broke. See section 8.

**What your app must do:** never copy the password into .env. Read the secret at start-up and keep a short cache (5 to 15 minutes), and if the database refuses the login, fetch the secret again once and retry. The code in Step 6 does the first part.

The RDS-managed master secret (rds!db-...) rotates on its own every 7 days by default; you don't need a Lambda for that one. See Step 6 of the [RDS on AWS, step by step](02-rds.md) guide.

## Step 8. Secrets in ECS task definitions (brief)

ECS can read a secret when a task starts and pass it to the container as an environment variable, so the image and the task definition hold only the ARN. The ECS and EKS guide covers ECS itself.

```
"containerDefinitions": [
  {
    "name": "app",
    "image": "123456789012.dkr.ecr.ap-south-1.amazonaws.com/lab-app:latest",
    "secrets": [
      {
        "name": "DB_PASSWORD",
        "valueFrom": "arn:aws:secretsmanager:ap-south-1:123456789012:secret:lab/app/db-AbCdEf:password::"
      },
      {
        "name": "STRIPE_SECRET_KEY",
        "valueFrom": "arn:aws:secretsmanager:ap-south-1:123456789012:secret:lab/app/api-keys-AbCdEf:STRIPE_SECRET_KEY::"
      }
    ]
  }
]
```

- The part after the ARN picks one JSON key (password, STRIPE_SECRET_KEY). Leave it off to get the whole JSON.
- The **task execution role** (for example ecsTaskExecutionRole), not the task role, needs secretsmanager:GetSecretValue on these ARNs, plus kms:Decrypt for alias/lab-secrets.
- The value is read only when the task starts. After a rotation, start new tasks (Update service, Force new deployment) to pick up the new password.

## Step 9. Secrets in GitHub Actions (brief)

Two different needs:

- **The workflow needs a secret** (for example an API key for tests). Let GitHub Actions sign in to AWS with OIDC (no stored access keys; the CI/CD guide sets up the role github-actions-deploy), then read the secret with AWS's action. The values are masked in the logs.
- **The deployed app needs a secret.** Don't pass it through GitHub at all. The app reads it from Secrets Manager at run time with its own role (Step 6 or Step 8).

```
permissions:
  id-token: write
  contents: read
```

```
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: aws-actions/configure-aws-credentials@v6
        with:
          role-to-assume: arn:aws:iam::123456789012:role/github-actions-deploy
          aws-region: ap-south-1
      - uses: aws-actions/aws-secretsmanager-get-secrets@v4
        with:
          secret-ids: |
            LAB,lab/app/api-keys
          parse-json-secrets: true
      - run: npm test # sees LAB_STRIPE_SECRET_KEY, LAB_MAIL_PASSWORD, ...
```

Use the newest version tags shown on each action's GitHub page. Give github-actions-deploy GetSecretValue on only the secrets the workflow needs.

## 4. Resource policies and cross-account access

An IAM policy is attached to a user or role and says what it may do. A **resource policy** is attached to the secret itself and says who may use it. Inside one account you rarely need one. You need it to let another AWS account read a secret, or to add a hard deny.

**Let a role in another account read lab/app/api-keys:**

1. The secret must use a customer managed key (alias/lab-secrets). Secrets encrypted with aws/secretsmanager can't be shared across accounts.
2. Open the secret, **Overview**, **Resource permissions**, **Edit permissions**, paste the policy below, and save. The console checks that the policy doesn't make the secret public.
3. In the KMS key policy of lab-secrets, allow the other account kms:Decrypt (KMS, the key, **Other AWS accounts**, **Add other AWS accounts**).
4. In the other account, give the role an IAM policy that allows GetSecretValue on this secret's full ARN and kms:Decrypt on the key. Both sides must allow it.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::210987654321:role/reporting-app" },
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "*"
    }
  ]
}
```

In a resource policy, Resource \* means this secret only. The other account reads it by full ARN, not by name.

**A deny example:** add a statement with Effect Deny, Principal \*, Action secretsmanager:GetSecretValue and a condition StringNotEquals on aws:PrincipalArn listing the ARN of EC2-SSM-Role and your admin. Test carefully: a wrong deny can lock you out too.

## 5. Auditing with CloudTrail

Every call to Secrets Manager is recorded in CloudTrail, including who read which secret and from where. The value itself is never logged.

1. **CloudTrail**, **Event history** (the last 90 days, at no charge).
2. **Lookup attributes:** Event source, secretsmanager.amazonaws.com. Or Resource name, lab/app/db.
3. Open an event such as GetSecretValue, PutSecretValue, RotationSucceeded or DeleteSecret. **userIdentity** shows the role or user, **sourceIPAddress** shows where the call came from.

```bash
aws cloudtrail lookup-events --region ap-south-1 \
  --lookup-attributes AttributeKey=EventName,AttributeValue=GetSecretValue \
  --max-results 20 --query "Events[].[EventTime,Username]" --output table
```

To get an email when someone deletes a secret or rotation fails, create an EventBridge rule on these events and send it to the lab-alerts SNS topic from the [CloudWatch monitoring on AWS, step by step](07-cloudwatch.md) guide. To keep logs longer than 90 days, create a trail that writes to S3.

## 6. Deleting and restoring a secret

A secret is never deleted at once unless you force it. You schedule the deletion with a recovery window of 7 to 30 days (30 by default). During that window the secret can't be read, apps fail, and you can still restore it.

1. **Secrets Manager**, open the secret, **Actions**, **Delete secret**.
2. **Waiting period:** 7 days for the lab. Click **Schedule deletion**.
3. To undo: show secrets scheduled for deletion in the list (settings icon on the Secrets list), open the secret, **Cancel deletion**.

```bash
aws secretsmanager delete-secret --region ap-south-1 \
  --secret-id lab/app/api-keys --recovery-window-in-days 7
```

```bash
aws secretsmanager restore-secret --region ap-south-1 --secret-id lab/app/api-keys
```

```
# lab only: delete with no recovery window (cannot be undone)
aws secretsmanager delete-secret --region ap-south-1 \
  --secret-id lab/app/api-keys --force-delete-without-recovery
```

While a secret waits for deletion, its name can't be reused. Before you delete, check CloudTrail for recent GetSecretValue calls to see whether anything still reads it.

## 7. Costs and clean-up

Prices change and can differ by region, so check the Secrets Manager pricing page and the AWS Pricing Calculator for ap-south-1. The pricing page's worked examples (looked at in December 2026) use 0.40 USD per secret per month and 0.05 USD per 10,000 API calls. New AWS accounts may have free plan credits that cover this.

- **Secrets:** a monthly charge per secret, including each replica in another region. New versions made by rotation are not charged.
- **API calls:** every GetSecretValue. Caching in your app keeps this small.
- **Rotation:** the Lambda runs, which costs very little.
- **KMS:** a customer managed key has a monthly charge plus a charge per request; aws/secretsmanager has no monthly charge.
- **VPC endpoint:** an hourly charge per Availability Zone plus data processed.
- **Parameter Store:** Standard parameters have no monthly charge, which is why it suits non-secret settings.

**Clean-up after practice:**

1. Turn off rotation on lab/app/db: **Rotation** tab, **Edit rotation**, untick **Automatic rotation**.
2. Delete the secrets you made (lab/app/db, lab/app/api-keys) with a 7-day window. RDS removes its own rds!db- secret when you delete lab-db.
3. Delete the rotation function: in **CloudFormation**, delete the stack the console made for it (it holds the function and its role). If there is no stack, delete lab-app-db-rotation in Lambda and its role in IAM.
4. Remove the inline policy read-lab-app-secrets from EC2-SSM-Role.
5. Delete lab-secretsmanager-endpoint (VPC, Endpoints) and then endpoint-sg.
6. Remove the db-sg self rule you added for rotation.
7. KMS: open lab-secrets, **Key actions**, **Schedule key deletion**, 7 days. Do this last, after the secrets are gone, because a deleted key makes its secrets unreadable forever.

## 8. Common errors

Run these first on app-private:

```bash
aws sts get-caller-identity # which role am I?
aws secretsmanager describe-secret --region ap-south-1 --secret-id lab/app/db
curl -sI https://secretsmanager.ap-south-1.amazonaws.com | head -1 # can I reach the API?
```

| What you see | Usual cause and fix |
| --- | --- |
| AccessDeniedException ... secretsmanager:GetSecretValue | The role's policy doesn't cover this secret. Check the ARN, region and account, and that it ends with -?????? or the real suffix. |
| AccessDeniedException ... kms:Decrypt, or Access to KMS is not allowed | The secret uses alias/lab-secrets and the role can't use the key. Add the kms:Decrypt statement, or add the role as a key user. |
| ResourceNotFoundException | Wrong secret name or wrong region. Add --region ap-south-1. |
| Unable to locate credentials | No role on the instance. Attach EC2-SSM-Role. Inside Docker, raise the metadata hop limit to 2. |
| The call hangs, then times out | The private server can't reach the API. Check the NAT route on private-rt, or the endpoint's security group and private DNS. |
| You can't create this secret because a secret with this name is already scheduled for deletion | Restore it with restore-secret, or pick another name. |
| Rotation failed, secret stuck with an AWSPENDING version | The function can't reach the database or the API. Read /aws/lambda/lab-app-db-rotation in CloudWatch Logs, then fix db-sg or the endpoint rule. Rotate again. |
| App worked, then Access denied for appuser a while later | The password rotated and the app kept the old one. Read the secret at start-up, cache briefly, re-fetch on a login failure. |
| ECS task stops with ResourceInitializationError: unable to pull secrets | The task execution role lacks GetSecretValue or kms:Decrypt, or the task's subnet has no route to Secrets Manager. |
| GitHub Actions: Could not load credentials from any providers | The workflow lacks permissions id-token: write, or the role's trust policy doesn't match the repo or branch. |
| bash: !db: event not found | An rds!db- secret ID is in double quotes. Use single quotes. |
| Cross-account read fails although both policies look right | The secret uses aws/secretsmanager. Re-encrypt it with a customer managed key and allow the other account on that key. |

## 9. Quick reference

```
# read one field
aws secretsmanager get-secret-value --region ap-south-1 --secret-id lab/app/db \
  --query SecretString --output text | jq -r .password
```

```
# create from a file, then update
aws secretsmanager create-secret --region ap-south-1 --name lab/app/api-keys \
  --kms-key-id alias/lab-secrets --secret-string file://api-keys.json
aws secretsmanager put-secret-value --region ap-south-1 \
  --secret-id lab/app/api-keys --secret-string file://api-keys.json
```

```
# rotation
aws secretsmanager rotate-secret --region ap-south-1 --secret-id lab/app/db
aws secretsmanager describe-secret --region ap-south-1 --secret-id lab/app/db \
  --query "{Rotation:RotationEnabled,Last:LastRotatedDate,Next:NextRotationDate}"
```

```
# delete safely, or undo
aws secretsmanager delete-secret --region ap-south-1 --secret-id lab/app/api-keys \
  --recovery-window-in-days 7
aws secretsmanager restore-secret --region ap-south-1 --secret-id lab/app/api-keys
```

Order to remember: create the secret, allow one role to read one secret, read it at run time, rotate it, and watch it in CloudTrail. Code holds the name, never the value.

## 10. Related guides

- [RDS on AWS, step by step](02-rds.md): the RDS-managed master secret, appuser and db-sg used here.
- **Session Manager:** connecting to app-private to run the commands in this guide.
- [Docker on AWS, step by step](../05-containers/01-docker.md): containers on EC2 that read secrets with the server's role.
- [CloudWatch monitoring on AWS, step by step](07-cloudwatch.md): the lab-alerts topic and Lambda logs used for rotation problems.
- **CI/CD with GitHub Actions:** the OIDC role github-actions-deploy used in Step 9.
- **ECS and EKS:** running the task definition from Step 8.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/secrets-manager/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/secrets-manager/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: RDS](02-rds.md) · [Phase index](README.md) · [Next: DynamoDB →](04-dynamodb.md)

<!-- /github-only -->
