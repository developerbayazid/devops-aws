<!-- github-only -->

[Home](../../README.md) / [Phase 3: Storage, databases and monitoring](README.md) / DynamoDB

[← Previous: Secrets Manager](03-secrets-manager.md) · [Phase index](README.md) · [Next: ElastiCache →](05-elasticache.md)

<!-- /github-only -->

# DynamoDB

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/dynamodb/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/dynamodb/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 4 of 7** in Phase 3: Storage, databases and monitoring\
> **Know first:** The IAM basics from the study guide.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Part A: Understand DynamoDB first](#part-a-understand-dynamodb-first)
- [Part B: Create the table](#part-b-create-the-table)
- [Part C: Let app-private reach DynamoDB privately](#part-c-let-app-private-reach-dynamodb-privately)
- [Part D: Read and write data from the CLI](#part-d-read-and-write-data-from-the-cli)
- [Part E: Use DynamoDB from your app on app-private](#part-e-use-dynamodb-from-your-app-on-app-private)
- [Part F: Secondary indexes](#part-f-secondary-indexes)
- [Part G: TTL and Streams](#part-g-ttl-and-streams)
- [Part H: Backups and recovery](#part-h-backups-and-recovery)
- [Part I: Monitoring and throttling](#part-i-monitoring-and-throttling)
- [Costs and clean-up](#costs-and-clean-up)
- [Troubleshooting](#troubleshooting)
- [Quick reference](#quick-reference)
- [What else DynamoDB can do](#what-else-dynamodb-can-do)
- [Related guides](#related-guides)

<!-- /github-only -->

This guide takes you from "what is DynamoDB" to a working table that your private app server reads and writes without any access keys. Every step fits your Mumbai lab (ap-south-1): `lab-vpc` with public and private subnets, `lab-nat`, `lab-alb`, the `app-private` EC2 (Ubuntu 24.04, 10.0.2.15) with Nginx, and the `EC2-SSM-Role` instance role.

Things other guides already cover in depth are linked, not repeated: relational databases in the [RDS guide](02-rds.md), functions in the [Lambda guide](../07-serverless/01-lambda.md), backup plans in the [AWS Backup guide](06-aws-backup-and-snapshots.md), and alarms in the [CloudWatch guide](07-cloudwatch.md).

**Names used in this guide.** Table `lab-shop`, inline policy `lab-dynamodb-access`, VPC endpoint `lab-dynamodb-endpoint`, Lambda function `lab-shop-stream` with role `lab-shop-stream-role`, Laravel cache table `lab-laravel-cache`. The account ID `123456789012` is a placeholder: put your own in its place.

Facts in this guide were checked on AWS's own documentation on December 15, 2026. No prices are quoted. Check the DynamoDB pricing page for Asia Pacific (Mumbai) before you leave anything running.

## Part A: Understand DynamoDB first

### What DynamoDB is

DynamoDB is AWS's fully managed NoSQL database. You create a table and start writing: there are no servers, no engine versions, no patching and no connection pools. Data is stored across three Availability Zones in the Region, and reads and writes take single-digit milliseconds at almost any size.

The trade-off is that you don't write free SQL queries. You get items fast by their key, so you design the keys around the questions your app asks. That is the one big mental shift from MySQL.

### When to pick DynamoDB over RDS

| Question | DynamoDB | RDS (MySQL, PostgreSQL) |
| --- | --- | --- |
| Shape of data | Items looked up by key, flexible attributes per item | Tables with fixed columns, joins between them |
| Queries | Known access patterns: get by key, query a key range | Ad hoc SQL, reports, joins, aggregates |
| Scaling | Automatic, no instance size to choose | You pick an instance class and scale it |
| Operations | Nothing to patch or fail over | Engine upgrades, maintenance windows, Multi-AZ |
| Network | Public AWS endpoint, reached over a VPC endpoint or NAT | Lives inside your private subnets |
| Good fits | Sessions, carts, user profiles, orders by customer, event logs, IoT, game state | Accounting, inventory with complex joins, reporting, existing Laravel Eloquent apps |

Many real apps use both: RDS for the relational core and DynamoDB for high-traffic, key-based data such as sessions and carts. For the RDS side, see the [RDS guide](02-rds.md).

### Core terms

| Term | Meaning |
| --- | --- |
| Table | A collection of items. No fixed schema except the key. |
| Item | One record, like a row. Maximum size 400 KB. |
| Attribute | A field on an item: String (S), Number (N), Binary (B), Boolean, Null, List (L), Map (M), and sets. |
| Partition key (PK) | Decides which internal partition holds the item. Every query must give one exact value. |
| Sort key (SK) | Optional second key. Items with the same PK are stored in SK order, so you can ask for a range: begins_with, between, greater than. |
| Primary key | PK alone (simple) or PK + SK (composite). Must be unique per item. |
| Item collection | All items that share one partition key value. |
| Read consistency | Eventually consistent by default (cheaper, may miss a write from the last second). Strongly consistent if you ask for it on the base table. |

### Capacity modes: on-demand or provisioned

|  | On-demand | Provisioned |
| --- | --- | --- |
| How you pay | Per read and write request | Per hour for the read and write capacity units you set |
| Planning | None, scales instantly with traffic | You set capacity, ideally with auto scaling |
| Best for | New apps, labs, spiky or unknown traffic | Steady, predictable traffic you can forecast |
| Limits | Default table quota of 40,000 read and 40,000 write request units per second (adjustable). You can also set a maximum to cap cost. | What you set; requests above it are throttled |

**For this lab, use on-demand.** You pay only for what you send, and an idle table costs only its storage.

### Design the keys from your access patterns

In DynamoDB you list the questions first, then design keys that answer each one with a single GetItem or Query. This guide uses a small shop as the example. Its access patterns are:

| # | Access pattern | How it is answered |
| --- | --- | --- |
| 1 | Get a customer's profile | GetItem PK = CUSTOMER#c1, SK = PROFILE |
| 2 | List a customer's orders, newest first | Query PK = CUSTOMER#c1, SK begins_with ORDER#, descending |
| 3 | Get one order | GetItem PK = CUSTOMER#c1, SK = ORDER#2026-12-15#o1001 |
| 4 | List all orders with a status, by date | Query index GSI1: GSI1PK = STATUS#PENDING |
| 5 | Find a customer by email (for login) | Query index EmailIndex: email = a@example.com |

This leads to **single-table design**: customers and orders live in one table, with generic key names `PK` and `SK` and a prefix that says what each item is.

| Item | PK | SK | GSI1PK | GSI1SK | Other attributes |
| --- | --- | --- | --- | --- | --- |
| Customer profile | CUSTOMER#c1 | PROFILE |  |  | name, email, orderCount |
| Order | CUSTOMER#c1 | ORDER#2026-12-15#o1001 | STATUS#PENDING | 2026-12-15#o1001 | total, status, version |

Rules of thumb that keep this working:

- Pick a partition key with many distinct values (customer ID, order ID), never one with a handful (status, date alone). A few hot keys means throttling.
- Put a date or ID in the sort key so ranges come back in order.
- Copy data where a read needs it. Joins don't exist, so a little duplication is normal.
- Store money as a Number in the smallest unit (paisa or cents), or as a String, never as a float.
- Keep items small. Large blobs belong in S3, with the S3 key stored on the item.
- If you need many ad hoc queries or joins, that is a sign the data belongs in RDS.

## Part B: Create the table

### Step 1: Create lab-shop in the console

1. Open the DynamoDB console, check the Region at the top right says **Asia Pacific (Mumbai) ap-south-1**.
2. Choose **Tables**, then **Create table**.
3. **Table name:**  `lab-shop`.
4. **Partition key:**  `PK`, type **String**. **Sort key:**  `SK`, type **String**.
5. Under **Table settings**, choose **Customize settings** so you can see each choice.
6. **Table class:** DynamoDB Standard. **Read/write capacity settings:**  **On-demand**.
7. Under **Secondary indexes**, choose **Create global index**. Partition key `GSI1PK` (String), sort key `GSI1SK` (String), index name `GSI1`, projection **All**. Create the index.
8. **Encryption at rest:** keep **Owned by Amazon DynamoDB** for the lab. Choose an AWS managed or customer managed KMS key only if you need key-level audit or control.
9. Turn on **Deletion protection**, so the table can't be deleted by mistake.
10. Add the tag `Project = devops-lab`, then choose **Create table**. Wait until **Status** shows **Active**.

### Step 2: Or create the same table with the CLI

Run this from AWS CloudShell or your laptop with an admin profile. If you already made the table in Step 1, skip this.

```bash
aws dynamodb create-table \
  --region ap-south-1 \
  --table-name lab-shop \
  --attribute-definitions \
      AttributeName=PK,AttributeType=S \
      AttributeName=SK,AttributeType=S \
      AttributeName=GSI1PK,AttributeType=S \
      AttributeName=GSI1SK,AttributeType=S \
  --key-schema AttributeName=PK,KeyType=HASH AttributeName=SK,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST \
  --global-secondary-indexes '[{
      "IndexName": "GSI1",
      "KeySchema": [
        {"AttributeName": "GSI1PK", "KeyType": "HASH"},
        {"AttributeName": "GSI1SK", "KeyType": "RANGE"}
      ],
      "Projection": {"ProjectionType": "ALL"}
    }]' \
  --deletion-protection-enabled \
  --tags Key=Project,Value=devops-lab

aws dynamodb wait table-exists --table-name lab-shop --region ap-south-1
aws dynamodb describe-table --table-name lab-shop --region ap-south-1 \
  --query 'Table.[TableStatus,BillingModeSummary.BillingMode,TableArn]'
```

You only declare in `--attribute-definitions` the attributes used in a key or index. Every other attribute (name, total, status) is added freely when you write items.

## Part C: Let app-private reach DynamoDB privately

DynamoDB is a Regional AWS service with a public endpoint, not something inside your VPC. Today `app-private` reaches it through `lab-nat`. A **gateway VPC endpoint** sends that traffic over AWS's own network instead. It has no extra charge (AWS VPC docs, checked today), and NAT data processing for DynamoDB traffic stops.

### Step 3: Create the gateway endpoint

1. Open the VPC console, choose **Endpoints**, then **Create endpoint**.
2. **Name tag:**  `lab-dynamodb-endpoint`. **Type:** AWS services.
3. In **Services**, search `dynamodb` and pick `com.amazonaws.ap-south-1.dynamodb` with type **Gateway**. Don't pick the Interface one: that is PrivateLink, which has an hourly charge.
4. **VPC:**  `lab-vpc`. **Route tables:** tick `private-rt`.
5. **Policy:** choose **Custom** and paste the policy below. It lets this endpoint reach only the lab-shop table and its indexes.
6. Choose **Create endpoint**.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "LabShopOnly",
      "Effect": "Allow",
      "Principal": "*",
      "Action": "dynamodb:*",
      "Resource": [
        "arn:aws:dynamodb:ap-south-1:123456789012:table/lab-shop",
        "arn:aws:dynamodb:ap-south-1:123456789012:table/lab-shop/*"
      ]
    }
  ]
}
```

The endpoint policy is a second gate. It never grants access by itself: the IAM role in Step 4 still has to allow each action. If you add more tables later, add them here too, or use `"Resource": "*"` in the lab.

CLI version (look up your VPC and route table IDs first):

```bash
aws ec2 describe-vpcs --filters Name=tag:Name,Values=lab-vpc --query 'Vpcs[0].VpcId' --output text
aws ec2 describe-route-tables --filters Name=tag:Name,Values=private-rt --query 'RouteTables[0].RouteTableId' --output text

aws ec2 create-vpc-endpoint \
  --region ap-south-1 \
  --vpc-id vpc-0123456789abcdef0 \
  --vpc-endpoint-type Gateway \
  --service-name com.amazonaws.ap-south-1.dynamodb \
  --route-table-ids rtb-0123456789abcdef0 \
  --policy-document file://endpoint-policy.json \
  --tag-specifications 'ResourceType=vpc-endpoint,Tags=[{Key=Name,Value=lab-dynamodb-endpoint}]'
```

**Check it:** open `private-rt`, **Routes** tab. A new route has a destination like `pl-xxxxxxxx` (the DynamoDB prefix list) and target `vpce-...`. The `0.0.0.0/0` route to `lab-nat` stays: Session Manager, apt and other services still need it.

Limits to know: a gateway endpoint works only in its own Region, only for IPv4, and not for traffic coming from on-premises, a VPN, peering or a transit gateway. Those cases need the interface endpoint.

### Step 4: Give EC2-SSM-Role least-privilege access to one table

No access keys go on the server. The app uses the instance role, and the role gets only what the app needs on `lab-shop`.

1. Open the IAM console, **Roles**, choose `EC2-SSM-Role`.
2. **Add permissions**, **Create inline policy**, switch to **JSON**, paste the policy below.
3. **Policy name:**  `lab-dynamodb-access`, then **Create policy**.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "LabShopItems",
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:BatchGetItem",
        "dynamodb:Query",
        "dynamodb:PutItem",
        "dynamodb:UpdateItem",
        "dynamodb:DeleteItem",
        "dynamodb:BatchWriteItem",
        "dynamodb:ConditionCheckItem",
        "dynamodb:DescribeTable",
        "dynamodb:Scan"
      ],
      "Resource": [
        "arn:aws:dynamodb:ap-south-1:123456789012:table/lab-shop",
        "arn:aws:dynamodb:ap-south-1:123456789012:table/lab-shop/index/*"
      ]
    }
  ]
}
```

What this leaves out on purpose: `CreateTable`, `DeleteTable`, `UpdateTable` and backup actions. The app server should never be able to drop the table. `Scan` is here only for the practice steps; take it out for a real app. For multi-tenant apps you can go further with the `dynamodb:LeadingKeys` condition key, which limits a caller to items whose partition key matches a value such as their user ID.

### Step 5: Connect to app-private and check the role

Connect with Session Manager, as in the [Session Manager guide](../02-website-on-ec2/02-session-manager.md):

```bash
aws ssm start-session --target i-0123456789abcdef0 --region ap-south-1
sudo -iu ubuntu
```

Ubuntu 24.04 doesn't ship the AWS CLI. If `aws --version` fails, install AWS CLI v2:

```bash
sudo apt update && sudo apt install -y unzip curl
curl -sSL "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip
# On a Graviton (arm64) instance use awscli-exe-linux-aarch64.zip instead
unzip -q awscliv2.zip && sudo ./aws/install && rm -rf aws awscliv2.zip
aws --version

aws configure set region ap-south-1
aws sts get-caller-identity
aws dynamodb describe-table --table-name lab-shop --query 'Table.TableStatus'
```

`get-caller-identity` should show an ARN with `assumed-role/EC2-SSM-Role`. If `describe-table` prints `"ACTIVE"`, the role, the endpoint and the route all work.

## Part D: Read and write data from the CLI

Run these on `app-private`. The CLI uses DynamoDB JSON, where every value carries its type: `{"S": "text"}` for a string and `{"N": "123"}` for a number (numbers are sent as strings).

### Step 6: Put items (create only, never overwrite)

A plain `put-item` replaces any item with the same key. The condition `attribute_not_exists(PK)` turns it into create-only.

```bash
aws dynamodb put-item --table-name lab-shop \
  --item '{
    "PK": {"S": "CUSTOMER#c1"},
    "SK": {"S": "PROFILE"},
    "name": {"S": "Rahim Uddin"},
    "email": {"S": "rahim@example.com"},
    "orderCount": {"N": "0"}
  }' \
  --condition-expression 'attribute_not_exists(PK)'

aws dynamodb put-item --table-name lab-shop \
  --item '{
    "PK": {"S": "CUSTOMER#c1"},
    "SK": {"S": "ORDER#2026-12-15#o1001"},
    "GSI1PK": {"S": "STATUS#PENDING"},
    "GSI1SK": {"S": "2026-12-15#o1001"},
    "status": {"S": "PENDING"},
    "totalPaisa": {"N": "125000"},
    "version": {"N": "1"}
  }' \
  --condition-expression 'attribute_not_exists(PK)'
```

Run the first command a second time: it fails with `ConditionalCheckFailedException`. That is the condition doing its job.

To add several items at once, put them in a file and use `batch-write-item` (up to 25 put or delete requests per call):

```bash
cat > orders.json <<'EOF'
{
  "lab-shop": [
    {"PutRequest": {"Item": {
      "PK": {"S": "CUSTOMER#c1"}, "SK": {"S": "ORDER#2026-12-14#o1000"},
      "GSI1PK": {"S": "STATUS#SHIPPED"}, "GSI1SK": {"S": "2026-12-14#o1000"},
      "status": {"S": "SHIPPED"}, "totalPaisa": {"N": "89000"}, "version": {"N": "1"}}}},
    {"PutRequest": {"Item": {
      "PK": {"S": "CUSTOMER#c2"}, "SK": {"S": "PROFILE"},
      "name": {"S": "Nusrat Jahan"}, "email": {"S": "nusrat@example.com"}, "orderCount": {"N": "0"}}}}
  ]
}
EOF
aws dynamodb batch-write-item --request-items file://orders.json
```

If the output has anything under `UnprocessedItems`, send those again. SDKs do this retry for you.

### Step 7: Get, query and scan

```bash
# Pattern 1: one item by its full key (eventually consistent)
aws dynamodb get-item --table-name lab-shop \
  --key '{"PK": {"S": "CUSTOMER#c1"}, "SK": {"S": "PROFILE"}}'

# Same read, strongly consistent
aws dynamodb get-item --table-name lab-shop --consistent-read \
  --key '{"PK": {"S": "CUSTOMER#c1"}, "SK": {"S": "PROFILE"}}'

# Pattern 2: a customer's orders, newest first
aws dynamodb query --table-name lab-shop \
  --key-condition-expression 'PK = :pk AND begins_with(SK, :prefix)' \
  --expression-attribute-values '{":pk": {"S": "CUSTOMER#c1"}, ":prefix": {"S": "ORDER#"}}' \
  --no-scan-index-forward

# Pattern 4: all pending orders, by date, from the GSI
aws dynamodb query --table-name lab-shop --index-name GSI1 \
  --key-condition-expression 'GSI1PK = :s' \
  --expression-attribute-values '{":s": {"S": "STATUS#PENDING"}}'

# Only some attributes back (status is a reserved word, so use a placeholder)
aws dynamodb query --table-name lab-shop \
  --key-condition-expression 'PK = :pk AND begins_with(SK, :prefix)' \
  --expression-attribute-values '{":pk": {"S": "CUSTOMER#c1"}, ":prefix": {"S": "ORDER#"}}' \
  --projection-expression 'SK, #st, totalPaisa' \
  --expression-attribute-names '{"#st": "status"}'

# Scan reads the whole table. Fine for 5 items, slow and costly for 5 million.
aws dynamodb scan --table-name lab-shop --select COUNT
```

Key points: a Query must give one exact partition key value. A `--filter-expression` runs after the read, so you still pay for every item read before the filter. One Query or Scan page returns at most 1 MB; the CLI follows `LastEvaluatedKey` for you, and in code you loop on it.

### Step 8: Update and delete

```bash
# SET changes attributes, ADD increments a number
aws dynamodb update-item --table-name lab-shop \
  --key '{"PK": {"S": "CUSTOMER#c1"}, "SK": {"S": "PROFILE"}}' \
  --update-expression 'SET #n = :name ADD orderCount :one' \
  --expression-attribute-names '{"#n": "name"}' \
  --expression-attribute-values '{":name": {"S": "Rahim U."}, ":one": {"N": "1"}}' \
  --return-values UPDATED_NEW

# Remove an attribute
aws dynamodb update-item --table-name lab-shop \
  --key '{"PK": {"S": "CUSTOMER#c2"}, "SK": {"S": "PROFILE"}}' \
  --update-expression 'REMOVE email'

# Delete only if the order is still pending
aws dynamodb delete-item --table-name lab-shop \
  --key '{"PK": {"S": "CUSTOMER#c1"}, "SK": {"S": "ORDER#2026-12-14#o1000"}}' \
  --condition-expression '#st = :p' \
  --expression-attribute-names '{"#st": "status"}' \
  --expression-attribute-values '{":p": {"S": "PENDING"}}'
```

The last command fails, because that order is SHIPPED. Conditions are how you keep data safe without locks.

### Step 9: Conditional writes for safe concurrent updates

Two workers might update the same order at once. **Optimistic locking** stops the second one from silently overwriting the first: every item carries a `version` number, and each update succeeds only if the version is still the one you read.

```bash
# Read the order, note version = 1, then:
aws dynamodb update-item --table-name lab-shop \
  --key '{"PK": {"S": "CUSTOMER#c1"}, "SK": {"S": "ORDER#2026-12-15#o1001"}}' \
  --update-expression 'SET #st = :new, GSI1PK = :gpk, version = version + :one' \
  --condition-expression 'version = :expected' \
  --expression-attribute-names '{"#st": "status"}' \
  --expression-attribute-values '{
    ":new": {"S": "PAID"}, ":gpk": {"S": "STATUS#PAID"},
    ":one": {"N": "1"}, ":expected": {"N": "1"}}'
```

Run the same command again: it fails, because the version is now 2. In code, catch `ConditionalCheckFailedException`, read the item again and retry. Note that the update also moves `GSI1PK`, so the order moves from the PENDING list to the PAID list in GSI1.

When several items must change together (for example, mark an order paid and add to the customer's orderCount), use `transact-write-items`: all writes succeed or none do.

## Part E: Use DynamoDB from your app on app-private

Both SDKs below find the credentials of `EC2-SSM-Role` by themselves through the instance metadata service. Don't set `AWS_ACCESS_KEY_ID` or `AWS_SECRET_ACCESS_KEY` anywhere on this server: if they are set, they win over the role.

### Step 10: Node.js with the AWS SDK v3

```bash
# Install a current LTS Node.js with nvm, as the ubuntu user
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/master/install.sh | bash
source ~/.bashrc
nvm install --lts

mkdir -p ~/ddb-node && cd ~/ddb-node
npm init -y
npm install @aws-sdk/client-dynamodb @aws-sdk/lib-dynamodb
```

Save this as `orders.mjs`. The Document client lets you use plain JavaScript values instead of DynamoDB JSON.

```
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import {
  DynamoDBDocumentClient, GetCommand, PutCommand, QueryCommand, UpdateCommand
} from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({ region: "ap-south-1" }));
const TABLE = "lab-shop";

async function createOrder(customerId, orderId, date, totalPaisa) {
  await client.send(new PutCommand({
    TableName: TABLE,
    Item: {
      PK: "CUSTOMER#" + customerId,
      SK: "ORDER#" + date + "#" + orderId,
      GSI1PK: "STATUS#PENDING",
      GSI1SK: date + "#" + orderId,
      status: "PENDING",
      totalPaisa: totalPaisa,
      version: 1
    },
    ConditionExpression: "attribute_not_exists(PK)"
  }));
}

async function listOrders(customerId) {
  const items = [];
  let lastKey;
  do {
    const res = await client.send(new QueryCommand({
      TableName: TABLE,
      KeyConditionExpression: "PK = :pk AND begins_with(SK, :p)",
      ExpressionAttributeValues: { ":pk": "CUSTOMER#" + customerId, ":p": "ORDER#" },
      ScanIndexForward: false,
      ExclusiveStartKey: lastKey
    }));
    items.push(...res.Items);
    lastKey = res.LastEvaluatedKey;
  } while (lastKey);
  return items;
}

async function markPaid(customerId, sk, expectedVersion) {
  try {
    await client.send(new UpdateCommand({
      TableName: TABLE,
      Key: { PK: "CUSTOMER#" + customerId, SK: sk },
      UpdateExpression: "SET #st = :s, GSI1PK = :g, version = version + :one",
      ConditionExpression: "version = :v",
      ExpressionAttributeNames: { "#st": "status" },
      ExpressionAttributeValues: { ":s": "PAID", ":g": "STATUS#PAID", ":one": 1, ":v": expectedVersion }
    }));
    return true;
  } catch (err) {
    if (err.name === "ConditionalCheckFailedException") return false; // someone else changed it
    throw err;
  }
}

await createOrder("c3", "o2001", "2026-12-15", 45000);
console.log(await listOrders("c3"));
console.log("paid:", await markPaid("c3", "ORDER#2026-12-15#o2001", 1));
const profile = await client.send(new GetCommand({
  TableName: TABLE, Key: { PK: "CUSTOMER#c1", SK: "PROFILE" }
}));
console.log(profile.Item);
```

Run it:

```bash
node orders.mjs
```

For a real service, run it under systemd or PM2 behind Nginx as in the [Nginx guide](../02-website-on-ec2/01-nginx-public-and-private.md), and create the client once per process, not per request.

### Step 11: PHP and Laravel with the AWS SDK for PHP

Install the SDK in your Laravel project (PHP 8.3 and PHP-FPM are set up in the [Nginx guide](../02-website-on-ec2/01-nginx-public-and-private.md)):

```bash
cd /var/www/myapp
composer require aws/aws-sdk-php
```

A small repository class, `app/Services/OrderRepository.php`. The `Marshaler` converts between PHP arrays and DynamoDB JSON.

```
<?php

namespace App\Services;

use Aws\DynamoDb\DynamoDbClient;
use Aws\DynamoDb\Exception\DynamoDbException;
use Aws\DynamoDb\Marshaler;

class OrderRepository
{
    private DynamoDbClient $db;
    private Marshaler $m;
    private string $table = 'lab-shop';

    public function __construct()
    {
        // No key or secret: the SDK uses the EC2-SSM-Role instance role
        $this->db = new DynamoDbClient(['region' => 'ap-south-1']);
        $this->m = new Marshaler();
    }

    public function create(string $customerId, string $orderId, string $date, int $totalPaisa): void
    {
        $this->db->putItem([
            'TableName' => $this->table,
            'Item' => $this->m->marshalItem([
                'PK' => "CUSTOMER#{$customerId}",
                'SK' => "ORDER#{$date}#{$orderId}",
                'GSI1PK' => 'STATUS#PENDING',
                'GSI1SK' => "{$date}#{$orderId}",
                'status' => 'PENDING',
                'totalPaisa' => $totalPaisa,
                'version' => 1,
            ]),
            'ConditionExpression' => 'attribute_not_exists(PK)',
        ]);
    }

    public function forCustomer(string $customerId): array
    {
        $items = [];
        $params = [
            'TableName' => $this->table,
            'KeyConditionExpression' => 'PK = :pk AND begins_with(SK, :p)',
            'ExpressionAttributeValues' => $this->m->marshalItem([
                ':pk' => "CUSTOMER#{$customerId}",
                ':p' => 'ORDER#',
            ]),
            'ScanIndexForward' => false,
        ];
        foreach ($this->db->getPaginator('Query', $params) as $page) {
            foreach ($page['Items'] as $item) {
                $items[] = $this->m->unmarshalItem($item);
            }
        }
        return $items;
    }

    public function markPaid(string $customerId, string $sk, int $expectedVersion): bool
    {
        try {
            $this->db->updateItem([
                'TableName' => $this->table,
                'Key' => $this->m->marshalItem(['PK' => "CUSTOMER#{$customerId}", 'SK' => $sk]),
                'UpdateExpression' => 'SET #st = :s, GSI1PK = :g, version = version + :one',
                'ConditionExpression' => 'version = :v',
                'ExpressionAttributeNames' => ['#st' => 'status'],
                'ExpressionAttributeValues' => $this->m->marshalItem([
                    ':s' => 'PAID', ':g' => 'STATUS#PAID', ':one' => 1, ':v' => $expectedVersion,
                ]),
            ]);
            return true;
        } catch (DynamoDbException $e) {
            if ($e->getAwsErrorCode() === 'ConditionalCheckFailedException') {
                return false;
            }
            throw $e;
        }
    }
}
```

Try it from Tinker:

```
php artisan tinker
>>> $repo = new App\Services\OrderRepository();
>>> $repo->create('c4', 'o3001', '2026-12-15', 99000);
>>> $repo->forCustomer('c4');
```

**Laravel cache in DynamoDB (optional).** Laravel has a built-in `dynamodb` cache driver. Create a separate table whose partition key is `key` (String), and turn on TTL on the attribute `expires_at`:

```bash
aws dynamodb create-table --table-name lab-laravel-cache \
  --attribute-definitions AttributeName=key,AttributeType=S \
  --key-schema AttributeName=key,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST
aws dynamodb wait table-exists --table-name lab-laravel-cache
aws dynamodb update-time-to-live --table-name lab-laravel-cache \
  --time-to-live-specification "Enabled=true,AttributeName=expires_at"
```

Then in `.env` set the lines below, leave `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` empty so the role is used, and add `lab-laravel-cache` to both the `lab-dynamodb-access` policy and the endpoint policy. For a busy cache, the [ElastiCache guide](05-elasticache.md) is usually the faster choice.

```
CACHE_STORE=dynamodb
AWS_DEFAULT_REGION=ap-south-1
DYNAMODB_CACHE_TABLE=lab-laravel-cache
```

## Part F: Secondary indexes

A secondary index is a second copy of selected attributes with a different key, kept up to date by DynamoDB. It answers an access pattern the base table's key can't.

|  | Global secondary index (GSI) | Local secondary index (LSI) |
| --- | --- | --- |
| Key | Any partition key and sort key | Same partition key as the table, different sort key |
| When you can add it | Any time, with update-table | Only when the table is created |
| How many | 20 per table by default (adjustable) | 5 per table |
| Consistency | Eventually consistent only | Eventually or strongly consistent |
| Capacity | Its own; on-demand bills its writes separately | Shares the table's |
| Size limit | None per key | 10 GB per partition key value, table plus its LSIs |
| Use it for | Almost everything | Rare cases needing a strongly consistent alternate sort order |

### Step 12: Add a sparse GSI to find customers by email

Only profile items have an `email` attribute, so an index on `email` holds only profiles. That is a **sparse index**: small, cheap, and exactly the items you want.

```bash
aws dynamodb update-table --table-name lab-shop \
  --attribute-definitions AttributeName=email,AttributeType=S \
  --global-secondary-index-updates '[{
    "Create": {
      "IndexName": "EmailIndex",
      "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}],
      "Projection": {"ProjectionType": "KEYS_ONLY"}
    }
  }]'

# Wait until IndexStatus is ACTIVE (backfilling takes a little while)
aws dynamodb describe-table --table-name lab-shop \
  --query 'Table.GlobalSecondaryIndexes[].[IndexName,IndexStatus]'

aws dynamodb query --table-name lab-shop --index-name EmailIndex \
  --key-condition-expression 'email = :e' \
  --expression-attribute-values '{":e": {"S": "rahim@example.com"}}'
```

`KEYS_ONLY` stores just the table keys, so you take the PK and SK it returns and call GetItem for the full profile. Use `ALL` when a query needs every attribute and you accept the extra storage and write cost. A GSI key doesn't have to be unique, so if two profiles share an email you get both back: enforce uniqueness in your app, for example with a separate `EMAIL#address` item written in the same transaction.

### An LSI example, for reference

An LSI has to be declared in `create-table`. This example, on a separate practice table, lets you sort one customer's items by total instead of by date:

```bash
aws dynamodb create-table --table-name lab-lsi-demo \
  --attribute-definitions AttributeName=PK,AttributeType=S \
      AttributeName=SK,AttributeType=S AttributeName=totalPaisa,AttributeType=N \
  --key-schema AttributeName=PK,KeyType=HASH AttributeName=SK,KeyType=RANGE \
  --local-secondary-indexes '[{
    "IndexName": "ByTotal",
    "KeySchema": [
      {"AttributeName": "PK", "KeyType": "HASH"},
      {"AttributeName": "totalPaisa", "KeyType": "RANGE"}
    ],
    "Projection": {"ProjectionType": "ALL"}
  }]' \
  --billing-mode PAY_PER_REQUEST
```

Delete `lab-lsi-demo` when you're done with it.

## Part G: TTL and Streams

### Step 13: Expire items automatically with TTL

Time to Live deletes items after a time you store on them, with no delete requests from you and no write capacity used. It suits sessions, carts, one-time codes and old logs.

```bash
aws dynamodb update-time-to-live --table-name lab-shop \
  --time-to-live-specification "Enabled=true,AttributeName=expiresAt"

# A cart session that expires in one hour (epoch seconds, as a Number)
EXPIRES=$(( $(date +%s) + 3600 ))
aws dynamodb put-item --table-name lab-shop --item '{
  "PK": {"S": "CUSTOMER#c1"},
  "SK": {"S": "CART"},
  "items": {"L": [{"S": "sku-101"}, {"S": "sku-205"}]},
  "expiresAt": {"N": "'"$EXPIRES"'"}
}'
```

Things that surprise people:

- The TTL attribute must be a **Number** holding Unix epoch time in **seconds**. Milliseconds or a date string are ignored, and the item never expires.
- Deletion isn't exact. AWS says expired items are typically deleted within a few days of expiry. Until then they still show up in reads.
- So filter them out yourself, for example `--filter-expression 'attribute_not_exists(expiresAt) OR expiresAt > :now'`.
- TTL deletes appear in DynamoDB Streams, marked as done by the DynamoDB service, so a Lambda can archive expired items to S3.

### Step 14: DynamoDB Streams with a Lambda trigger

A stream is an ordered log of every change to the table, kept for 24 hours. A Lambda function can read it and react. Here, each new order adds one to the customer's `orderCount`. Lambda basics are in the [Lambda guide](../07-serverless/01-lambda.md).

**1. Turn on the stream** (console: table, **Exports and streams** tab, **DynamoDB stream details**, **Turn on**, view type **New and old images**):

```bash
aws dynamodb update-table --table-name lab-shop \
  --stream-specification StreamEnabled=true,StreamViewType=NEW_AND_OLD_IMAGES

aws dynamodb describe-table --table-name lab-shop \
  --query 'Table.LatestStreamArn' --output text
```

**2. Create the function's role.** In IAM, create role `lab-shop-stream-role` for the Lambda service, attach the AWS managed policy `AWSLambdaDynamoDBExecutionRole` (it reads the stream and writes logs), then add this inline policy named `lab-shop-stream-update`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:UpdateItem",
      "Resource": "arn:aws:dynamodb:ap-south-1:123456789012:table/lab-shop"
    }
  ]
}
```

**3. Create the function**  `lab-shop-stream`, runtime Python 3.14, using that role. Code:

```
import boto3

table = boto3.resource("dynamodb").Table("lab-shop")

def lambda_handler(event, context):
    for record in event["Records"]:
        keys = record["dynamodb"]["Keys"]
        pk = keys["PK"]["S"]
        print("new order", pk, keys["SK"]["S"])
        table.update_item(
            Key={"PK": pk, "SK": "PROFILE"},
            UpdateExpression="ADD orderCount :one",
            ExpressionAttributeValues={":one": 1},
        )
    return {"processed": len(event["Records"])}
```

**4. Connect the stream to the function**, with a filter so only inserts of order items reach it. Without the filter, the function's own update to the profile would be a stream event too.

```bash
aws lambda create-event-source-mapping \
  --function-name lab-shop-stream \
  --event-source-arn arn:aws:dynamodb:ap-south-1:123456789012:table/lab-shop/stream/2026-12-15T00:00:00.000 \
  --starting-position LATEST \
  --batch-size 50 \
  --maximum-retry-attempts 3 \
  --bisect-batch-on-function-error \
  --filter-criteria '{"Filters": [{"Pattern": "{\"eventName\": [\"INSERT\"], \"dynamodb\": {\"Keys\": {\"SK\": {\"S\": [{\"prefix\": \"ORDER#\"}]}}}}"}]}'
```

Use the real stream ARN from step 1. In the console, the same is the function's **Add trigger**, source **DynamoDB**, table `lab-shop`, plus the filter under **Additional settings**.

**5. Test it:** put a new order for `CUSTOMER#c1` (Step 6), wait a few seconds, then get the PROFILE item. `orderCount` has gone up by one, and the function's log group `/aws/lambda/lab-shop-stream` shows the "new order" line.

Retries: if the function fails, Lambda retries the batch and the stream shard waits behind it. `--maximum-retry-attempts` and `--bisect-batch-on-function-error` stop one bad record from blocking everything; add an on-failure destination (an SQS queue) to keep the failed records.

## Part H: Backups and recovery

### Step 15: Point-in-time recovery (PITR)

PITR keeps continuous backups, so you can restore the table to any second inside the recovery period. You choose the period, from 1 to 35 days. It is off until you turn it on.

```bash
aws dynamodb update-continuous-backups --table-name lab-shop \
  --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true,RecoveryPeriodInDays=7

aws dynamodb describe-continuous-backups --table-name lab-shop
```

Restore always creates a **new** table; it never overwrites the old one:

```bash
aws dynamodb restore-table-to-point-in-time \
  --source-table-name lab-shop \
  --target-table-name lab-shop-restored \
  --restore-date-time 2026-12-15T10:30:00Z
# or: --use-latest-restorable-time
```

The restore brings back the data, the indexes, the capacity settings and the encryption. You set these again yourself on the new table: auto scaling, IAM policies, CloudWatch alarms, tags, Streams, TTL and PITR. Your app then points at the new table name, or you copy the data back.

### On-demand backups and AWS Backup

```bash
aws dynamodb create-backup --table-name lab-shop --backup-name lab-shop-before-change
aws dynamodb list-backups --table-name lab-shop
aws dynamodb restore-table-from-backup \
  --target-table-name lab-shop-from-backup \
  --backup-arn arn:aws:dynamodb:ap-south-1:123456789012:table/lab-shop/backup/01234567890123-abcdefgh
```

Take an on-demand backup before any risky change. For scheduled backups, retention rules and copies to another Region, put the table in a backup plan as in the [AWS Backup guide](06-aws-backup-and-snapshots.md).

With PITR on, you can also export the table to S3 for analytics (Exports and streams tab, **Export to S3**). It reads from the backup, so it uses none of the table's capacity.

### Global tables, in a line

A global table keeps full read-write copies of a table in several Regions, for example Mumbai and Singapore, replicated within seconds. You can also choose multi-Region strong consistency, and replicas can live in different AWS accounts. Check the [global tables documentation](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GlobalTables.html) for the limits of each mode, for example that multi-Region strong consistency works within one account. It is for apps that must keep running if a whole Region fails; the lab doesn't need it.

## Part I: Monitoring and throttling

### Step 16: Watch the right metrics in CloudWatch

DynamoDB sends metrics to CloudWatch automatically, under **DynamoDB**, **Table Metrics**. The ones that matter most:

| Metric | What it tells you | Worry when |
| --- | --- | --- |
| ConsumedReadCapacityUnits / ConsumedWriteCapacityUnits | How much you are actually using (on-demand too) | It climbs fast with no traffic growth: a Scan or a loop |
| ReadThrottleEvents / WriteThrottleEvents | Requests DynamoDB slowed down | Any non-zero value that keeps showing up |
| ThrottledRequests | Requests rejected by throttling, per operation | Above zero for more than a few minutes |
| SuccessfulRequestLatency | Time DynamoDB took, per operation | Average well above 10 ms |
| SystemErrors | HTTP 500s on AWS's side | Above zero for a while (your SDK retries) |
| UserErrors | HTTP 400s in the Region: bad requests, missing permissions | Rises after a deploy |
| ConditionalCheckFailedRequests | Failed conditions | Not an error by itself; a spike means many write conflicts |
| ReplicationLatency | Global tables only | Grows steadily |

An alarm on write throttling, sent to the `lab-alerts` SNS topic from the [CloudWatch guide](07-cloudwatch.md):

```bash
aws cloudwatch put-metric-alarm \
  --alarm-name lab-shop-write-throttles \
  --namespace AWS/DynamoDB \
  --metric-name WriteThrottleEvents \
  --dimensions Name=TableName,Value=lab-shop \
  --statistic Sum --period 300 --evaluation-periods 1 \
  --threshold 0 --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching \
  --alarm-actions arn:aws:sns:ap-south-1:123456789012:lab-alerts
```

To find the exact keys causing trouble, turn on CloudWatch Contributor Insights for the table. It shows the most-used and most-throttled partition keys. It is billed per event, so switch it off after you find the cause.

```bash
aws dynamodb update-contributor-insights --table-name lab-shop --contributor-insights-action ENABLE
aws dynamodb update-contributor-insights --table-name lab-shop --contributor-insights-action DISABLE
```

### Why throttling happens and what to do

| Cause | Fix |
| --- | --- |
| Hot partition: one key gets most of the traffic | Spread the key (add a suffix such as #0 to #9 and query all), or cache the hot item |
| Provisioned capacity set too low | Raise it, turn on auto scaling, or switch to on-demand |
| On-demand table hits the maximum you set, or its account quota | Raise the maximum, or request a higher quota |
| Traffic jumps far above recent peaks in seconds | Retry with backoff (SDKs do), pre-warm with warm throughput before a known launch |
| A GSI is throttled, which also throttles writes to the table | Check the index's own metrics; fix its key design or capacity |
| Scans on a big table | Replace with a Query on a GSI; use Limit and paginate |

## Costs and clean-up

### What you are billed for

- On-demand read and write request units (or, in provisioned mode, the capacity you set, per hour).
- Storage per GB-month, for the table and for each GSI.
- PITR, per GB of table size, while it is on. On-demand backups and AWS Backup, per GB stored. Restores, per GB restored.
- Streams read requests, exports to S3, Contributor Insights, and global table replicated writes.
- Data transfer out of the Region. The gateway endpoint itself has no extra charge; NAT gateway processing applies only to traffic that still goes through `lab-nat`.

No prices are quoted here because they weren't checked today. See the DynamoDB pricing page for Asia Pacific (Mumbai), and set budgets as in the [Billing alerts guide](../01-foundations/01-billing-alerts-and-cost-control.md). A lab table with a few hundred items costs very little; the things that run up a bill are a forgotten Scan loop, Contributor Insights left on, and provisioned capacity set high.

### Clean-up order

1. Delete the event source mapping, then the `lab-shop-stream` function, its log group and `lab-shop-stream-role`.
2. Delete the `lab-shop-write-throttles` alarm and turn off Contributor Insights.
3. Delete the restored tables: `lab-shop-restored`, `lab-shop-from-backup`, `lab-lsi-demo`, and `lab-laravel-cache` if you made it.
4. Delete on-demand backups: `aws dynamodb delete-backup --backup-arn ...`. Remove the table from any AWS Backup plan.
5. Turn off deletion protection on `lab-shop`, then delete it.
6. Remove the `lab-dynamodb-access` inline policy from `EC2-SSM-Role`.
7. Delete the `lab-dynamodb-endpoint` VPC endpoint (it costs nothing, but tidy up).

```bash
aws dynamodb update-table --table-name lab-shop --no-deletion-protection-enabled
aws dynamodb delete-table --table-name lab-shop
aws iam delete-role-policy --role-name EC2-SSM-Role --policy-name lab-dynamodb-access
aws ec2 delete-vpc-endpoints --vpc-endpoint-ids vpce-0123456789abcdef0
```

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| AccessDeniedException ... is not authorized to perform: dynamodb:PutItem | The role's policy lacks the action or the table ARN | Check lab-dynamodb-access lists the action and the exact table ARN; use table/lab-shop/index/\* for index queries |
| AccessDeniedException ... because no VPC endpoint policy allows | The gateway endpoint policy doesn't include this table | Add the table ARN to the lab-dynamodb-endpoint policy |
| Unable to locate credentials on app-private | No instance profile, or IMDS blocked | Check the EC2 has EC2-SSM-Role attached; curl the metadata endpoint; raise the IMDS hop limit to 2 if the app runs in Docker |
| The app uses the wrong identity | Access keys in .env, environment or ~/.aws/credentials win over the role | Remove them; run aws sts get-caller-identity |
| Connection timeout to dynamodb.ap-south-1.amazonaws.com | No route: endpoint not on private-rt and no NAT route | Associate private-rt with the endpoint; check the subnet uses private-rt |
| ResourceNotFoundException: Requested resource not found | Wrong table name or wrong Region | Set region ap-south-1 in the SDK and CLI; check the exact table name |
| ValidationException: The provided key element does not match the schema | Missing SK, or the key type is wrong | Give both PK and SK as Strings for lab-shop |
| ValidationException ... reserved keyword: status (or name, date, count) | Reserved word used directly in an expression | Use #st with --expression-attribute-names |
| ConditionalCheckFailedException | The condition was false: item exists, or version changed | Expected for create-only and optimistic locking; read again and retry |
| Query returns nothing but the item exists | Wrong prefix or case in the key; or querying a GSI that is still CREATING | Print the exact keys with get-item; wait for IndexStatus ACTIVE |
| GSI query misses a write from a moment ago | GSIs are eventually consistent | Read the base table with --consistent-read when you need the latest |
| ProvisionedThroughputExceededException or ThrottlingException | Hot key, low capacity, or a sudden spike | See the throttling table in Part I; turn on Contributor Insights |
| Items with an old expiresAt are still there | TTL deletion runs in the background | Normal for a few days; filter with expiresAt \> now; check the attribute is a Number in seconds |
| Lambda trigger never runs | Stream off, mapping disabled, or filter doesn't match | Check the stream is on, the mapping State is Enabled, and test without the filter |
| Lambda runs in a loop, orderCount keeps rising | The function's own writes trigger it | Filter on INSERT and the ORDER# prefix, as in Step 14 |
| Cannot delete table: deletion protection is enabled | Deletion protection is on | Turn it off with --no-deletion-protection-enabled, then delete |
| ItemCollectionSizeLimitExceededException | A partition key with an LSI passed 10 GB | Redesign the key, or use a GSI instead of the LSI |

## Quick reference

| Task | Command |
| --- | --- |
| Describe table | `aws dynamodb describe-table --table-name lab-shop` |
| One item | `aws dynamodb get-item --table-name lab-shop --key '{...}'` |
| Range of items | `aws dynamodb query --key-condition-expression 'PK = :pk AND begins_with(SK, :p)'` |
| Query an index | `aws dynamodb query --index-name GSI1 ...` |
| Create only | `--condition-expression 'attribute_not_exists(PK)'` |
| Increment | `--update-expression 'ADD orderCount :one'` |
| Turn on TTL | `aws dynamodb update-time-to-live ...` |
| Turn on stream | `aws dynamodb update-table --stream-specification StreamEnabled=true,StreamViewType=NEW_AND_OLD_IMAGES` |
| Turn on PITR | `aws dynamodb update-continuous-backups ... RecoveryPeriodInDays=7` |
| Backup now | `aws dynamodb create-backup --table-name lab-shop --backup-name NAME` |
| Count items (small tables only) | `aws dynamodb scan --table-name lab-shop --select COUNT` |

## What else DynamoDB can do

- **Transactions:** TransactWriteItems and TransactGetItems for all-or-nothing changes across items and tables.
- **PartiQL:** SQL-like syntax over the same API (`aws dynamodb execute-statement`). It still needs a key to be efficient.
- **Standard-Infrequent Access table class:** for big tables that are rarely read.
- **Import from S3 and bulk put items from S3:** load large data sets without writing a loader.
- **Vector search:** for storing and searching embeddings next to your items.
- **Zero-ETL integrations:** to analytics services such as OpenSearch and Redshift.

## Related guides

- [RDS guide](02-rds.md): relational databases, when DynamoDB isn't the fit.
- [Lambda guide](../07-serverless/01-lambda.md): functions, roles and logs behind Step 14.
- [AWS Backup guide](06-aws-backup-and-snapshots.md): backup plans and vaults for this table.
- [CloudWatch guide](07-cloudwatch.md): alarms, dashboards and the lab-alerts topic.
- [Session Manager guide](../02-website-on-ec2/02-session-manager.md): connecting to app-private without SSH.
- [Nginx guide](../02-website-on-ec2/01-nginx-public-and-private.md): the web server in front of your Node.js or Laravel app.
- [ElastiCache guide](05-elasticache.md): a cache in front of DynamoDB or RDS.
- [Billing alerts guide](../01-foundations/01-billing-alerts-and-cost-control.md): budgets and cost alerts.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/dynamodb/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/dynamodb/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Secrets Manager](03-secrets-manager.md) · [Phase index](README.md) · [Next: ElastiCache →](05-elasticache.md)

<!-- /github-only -->
