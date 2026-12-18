<!-- github-only -->

[Home](../../README.md) / [Phase 7: Serverless and event-driven](README.md) / SQS and SNS

[← Previous: AWS Lambda](01-lambda.md) · [Phase index](README.md) · [Next: Serverless architecture →](03-serverless-architecture.md)

<!-- /github-only -->

# SQS and SNS

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 2 of 3** in Phase 7: Serverless and event-driven\
> **Know first:** Lambda.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Names used in this guide](#names-used-in-this-guide)
- [Part A: Queues and pub/sub](#part-a-queues-and-pubsub)
  - [What SQS and SNS do](#what-sqs-and-sns-do)
  - [When to use which](#when-to-use-which)
  - [Standard or FIFO queue](#standard-or-fifo-queue)
  - [Settings you will meet](#settings-you-will-meet)
- [Part B: SQS step by step](#part-b-sqs-step-by-step)
  - [Step 1: Create the dead-letter queue](#step-1-create-the-dead-letter-queue)
  - [Step 2: Create the main queue](#step-2-create-the-main-queue)
  - [Step 3: Send and receive a message from your laptop](#step-3-send-and-receive-a-message-from-your-laptop)
  - [Step 4: Let app-private use SQS and SNS through its IAM role](#step-4-let-app-private-use-sqs-and-sns-through-its-iam-role)
  - [Step 5: Use SQS from app-private](#step-5-use-sqs-from-app-private)
  - [Step 6 (optional): Keep SQS traffic inside AWS with a VPC endpoint](#step-6-optional-keep-sqs-traffic-inside-aws-with-a-vpc-endpoint)
  - [Step 7: Run a small worker on app-private](#step-7-run-a-small-worker-on-app-private)
  - [Step 8: See the visibility timeout at work](#step-8-see-the-visibility-timeout-at-work)
  - [Step 9: Test the dead-letter queue](#step-9-test-the-dead-letter-queue)
  - [Step 10: Long polling and short polling](#step-10-long-polling-and-short-polling)
  - [Step 11: Create a FIFO queue](#step-11-create-a-fifo-queue)
- [Part C: SNS step by step](#part-c-sns-step-by-step)
  - [Step 12: Create the topic](#step-12-create-the-topic)
  - [Step 13: Subscribe your email and publish a test](#step-13-subscribe-your-email-and-publish-a-test)
  - [Step 14: Subscribe the queues to the topic](#step-14-subscribe-the-queues-to-the-topic)
  - [Step 15: Test fan-out](#step-15-test-fan-out)
  - [Step 16: Filter messages per subscriber](#step-16-filter-messages-per-subscriber)
  - [Step 17: Publish from app-private](#step-17-publish-from-app-private)
- [Part D: Trigger Lambda from SQS](#part-d-trigger-lambda-from-sqs)
  - [Step 18: Connect lab-orders to a Lambda function](#step-18-connect-lab-orders-to-a-lambda-function)
- [Part E: Monitoring, access and clean-up](#part-e-monitoring-access-and-clean-up)
  - [Step 19: Watch queues and topics in CloudWatch](#step-19-watch-queues-and-topics-in-cloudwatch)
  - [Step 20: Access policies and encryption](#step-20-access-policies-and-encryption)
  - [Costs](#costs)
  - [Clean-up](#clean-up)
- [Troubleshooting](#troubleshooting)
- [Quick reference](#quick-reference)
- [Related guides](#related-guides)

<!-- /github-only -->

Queues, notifications and fan-out for your Mumbai lab (ap-south-1). Every step below uses the same lab as your other guides: lab-vpc with public and private subnets, lab-nat, lab-alb, the app-private server running Nginx, and the EC2-SSM-Role instance role.

Account ID 123456789012 is a placeholder. Replace it with your own 12-digit account ID everywhere you see it. The AWS CLI shows yours with aws sts get-caller-identity.

Prices are not quoted in this guide. Check the SQS and SNS pricing pages before you leave anything running.

## Names used in this guide

| Name | What it is |
| --- | --- |
| lab-orders | Standard SQS queue, the main work queue |
| lab-orders-dlq | Dead-letter queue for lab-orders |
| lab-payments.fifo | FIFO SQS queue (strict order, no duplicates) |
| lab-payments-dlq.fifo | Dead-letter queue for lab-payments.fifo |
| lab-events | SNS standard topic that fans out to the queues |
| lab-audit | Second SQS queue that gets every event |
| lab-alerts | SNS topic with your email, from the CloudWatch guide |
| lab-sqs-sns-access | Inline IAM policy added to EC2-SSM-Role |
| sqs-endpoint-sg | Security group for the optional SQS VPC endpoint |
| lab-orders-worker | Lambda function that reads lab-orders |

## Part A: Queues and pub/sub

### What SQS and SNS do

**SQS (Simple Queue Service)** is a queue. A producer puts a message in, and one consumer takes it out, does the work and deletes it. Consumers pull messages when they are ready, so a slow or stopped worker never loses work. The messages wait in the queue.

**SNS (Simple Notification Service)** is publish and subscribe. A producer publishes one message to a topic, and SNS pushes a copy to every subscriber at once: SQS queues, Lambda functions, HTTPS endpoints, email addresses or phone numbers. SNS does not store messages for later. If nobody is subscribed, the message is gone.

| Question | SQS queue | SNS topic |
| --- | --- | --- |
| How many receivers get each message? | One consumer | Every subscriber gets a copy |
| Push or pull? | Consumers pull | SNS pushes |
| Does it keep messages? | Yes, up to 14 days | No |
| Typical use | Background jobs, buffering spikes, decoupling two services | Fan-out, alerts, telling many systems about one event |

### When to use which

- Use **SQS alone** when one kind of worker handles each job: sending order emails, resizing images, running a report.
- Use **SNS alone** for simple alerts to people, such as the lab-alerts email topic.
- Use **SNS in front of several SQS queues (fan-out)** when one event must reach several independent systems, and each needs its own buffer and retries. Example: an order event goes to a billing queue, an email queue and an audit queue.
- Consider **EventBridge** instead of SNS when you need rich routing rules across many AWS services or SaaS apps. It is not covered here.

### Standard or FIFO queue

|  | Standard queue | FIFO queue |
| --- | --- | --- |
| Order | Best effort, can arrive out of order | Strict order within each message group |
| Delivery | At least once, a message can arrive twice | Exactly-once processing, duplicates removed within 5 minutes |
| Throughput | Nearly unlimited | Lower, plan for it if you have heavy traffic |
| Name | Any name | Must end in .fifo |
| Use it for | Most background jobs | Payments, stock counts, anything where order or duplicates matter |

Because a standard queue can deliver the same message twice, write workers so that doing a job twice is harmless (idempotent). For example, check whether order 1001 is already marked paid before you charge it.

### Settings you will meet

These values were checked on the SQS quotas page on December 15, 2026.

| Setting | Default | Range | What it means |
| --- | --- | --- | --- |
| Visibility timeout | 30 seconds | 0 seconds to 12 hours | How long a received message stays hidden from other consumers while one works on it |
| Message retention | 4 days | 1 minute to 14 days | How long an unread message waits before SQS deletes it |
| Receive wait time | 0 seconds (short polling) | 0 to 20 seconds | How long a receive call waits for a message to arrive (long polling) |
| Delivery delay | 0 seconds | 0 to 15 minutes | Hides every new message for this long after it is sent |
| Maximum message size | 1 MiB |  | Larger payloads go to S3, with a pointer in the message |
| Batch size |  | Up to 10 messages | Per send, receive or delete call |

## Part B: SQS step by step

### Step 1: Create the dead-letter queue

A dead-letter queue (DLQ) catches messages that fail again and again, so one bad message does not block the queue forever. Create it first, because the main queue points to it.

1. Open the AWS console, check that the region at the top right is **Asia Pacific (Mumbai) ap-south-1**, and open **Simple Queue Service**.
2. Click **Create queue**.
3. **Type:** Standard. **Name:** lab-orders-dlq.
4. Under **Configuration**, set **Message retention period** to 14 days, so failed messages wait long enough for you to look at them.
5. Leave **Encryption** on the default, server-side encryption with SQS-managed keys (SSE-SQS).
6. Click **Create queue**.

### Step 2: Create the main queue

1. **Create queue**, **Type:** Standard, **Name:** lab-orders.
2. **Visibility timeout:** 60 seconds.
3. **Message retention period:** 4 days.
4. **Receive message wait time:** 20 seconds. This turns on long polling for every consumer.
5. Leave **Delivery delay** at 0 seconds and encryption on SSE-SQS.
6. Open **Dead-letter queue**, choose **Enabled**, pick lab-orders-dlq, and set **Maximum receives** to 3. After a message has been received 3 times without being deleted, SQS moves it to the DLQ.
7. Click **Create queue**. Copy the **URL** shown on the queue's page. It looks like https://sqs.ap-south-1.amazonaws.com/123456789012/lab-orders.

The same two queues from the CLI on your laptop (with your admin profile):

```bash
aws sqs create-queue --region ap-south-1 --queue-name lab-orders-dlq \
  --attributes MessageRetentionPeriod=1209600

cat > orders-attrs.json <<'EOF'
{
  "VisibilityTimeout": "60",
  "MessageRetentionPeriod": "345600",
  "ReceiveMessageWaitTimeSeconds": "20",
  "RedrivePolicy": "{\"deadLetterTargetArn\":\"arn:aws:sqs:ap-south-1:123456789012:lab-orders-dlq\",\"maxReceiveCount\":\"3\"}"
}
EOF

aws sqs create-queue --region ap-south-1 --queue-name lab-orders \
  --attributes file://orders-attrs.json
```

### Step 3: Send and receive a message from your laptop

Every consumer follows the same three moves: receive, do the work, delete. A message that is received but never deleted comes back after the visibility timeout.

1. Send a message:

```bash
aws sqs send-message --region ap-south-1 \
  --queue-url https://sqs.ap-south-1.amazonaws.com/123456789012/lab-orders \
  --message-body '{"orderId": 1001, "item": "keyboard"}'
```

2. Receive it. The call waits up to 20 seconds for a message:

```bash
aws sqs receive-message --region ap-south-1 \
  --queue-url https://sqs.ap-south-1.amazonaws.com/123456789012/lab-orders \
  --max-number-of-messages 10 --wait-time-seconds 20 \
  --attribute-names ApproximateReceiveCount
```

3. The answer shows the Body and a long ReceiptHandle. Copy the receipt handle and delete the message:

```bash
aws sqs delete-message --region ap-south-1 \
  --queue-url https://sqs.ap-south-1.amazonaws.com/123456789012/lab-orders \
  --receipt-handle PASTE_THE_RECEIPT_HANDLE_HERE
```

In the console you can do the same on the queue's page: **Send and receive messages**, type a body, **Send message**, then **Poll for messages**, open the message and **Delete**.

### Step 4: Let app-private use SQS and SNS through its IAM role

app-private already has EC2-SSM-Role. Add permissions to that role, and the server gets short-lived credentials automatically. Never put access keys on the server.

1. Open **IAM**, **Roles**, and click EC2-SSM-Role.
2. **Add permissions**, **Create inline policy**, then the **JSON** tab.
3. Paste this policy. It allows the lab queues and the lab-events topic only:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "LabQueues",
      "Effect": "Allow",
      "Action": [
        "sqs:SendMessage",
        "sqs:ReceiveMessage",
        "sqs:DeleteMessage",
        "sqs:ChangeMessageVisibility",
        "sqs:GetQueueAttributes",
        "sqs:GetQueueUrl"
      ],
      "Resource": "arn:aws:sqs:ap-south-1:123456789012:lab-*"
    },
    {
      "Sid": "LabTopic",
      "Effect": "Allow",
      "Action": "sns:Publish",
      "Resource": "arn:aws:sns:ap-south-1:123456789012:lab-events"
    }
  ]
}
```

4. Click **Next**, name it lab-sqs-sns-access, and click **Create policy**. The server picks up the new permissions within a few minutes, with no restart.

### Step 5: Use SQS from app-private

app-private has no public IP, so connect with Session Manager (see your Session Manager guide). Its calls to SQS leave through lab-nat, the same way package updates do.

1. In the EC2 console select app-private, click **Connect**, **Session Manager**, **Connect**. Or from your laptop: aws ssm start-session --target \<instance-id\> --region ap-south-1.
2. Check that the AWS CLI is installed with aws --version. If it is missing on Ubuntu 24.04, install it:

```bash
sudo apt update && sudo apt install -y unzip
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip
unzip awscliv2.zip
sudo ./aws/install
aws --version
```

3. Check which identity the server uses. The Arn should end in assumed-role/EC2-SSM-Role/i-...:

```bash
aws sts get-caller-identity
```

4. Send and receive exactly as in Step 3, with --region ap-south-1. You did not configure any keys: the CLI found the role on its own.

### Step 6 (optional): Keep SQS traffic inside AWS with a VPC endpoint

Without an endpoint, app-private reaches SQS through the NAT gateway. An interface VPC endpoint gives SQS a private address inside lab-vpc, so the traffic never leaves the AWS network and does not go through NAT. It has an hourly charge plus a data charge, so delete it when you finish the lab.

1. **VPC**, **Security groups**, **Create security group**. **Name:** sqs-endpoint-sg. **VPC:** lab-vpc. **Inbound rule:** HTTPS, port 443, source private-app-sg. **Create security group**.
2. **VPC**, **Endpoints**, **Create endpoint**. **Name:** lab-sqs-endpoint. **Type:** AWS services.
3. Search for sqs and pick com.amazonaws.ap-south-1.sqs.
4. **VPC:** lab-vpc. Under **Additional settings**, keep **Enable DNS name** ticked.
5. **Subnets:** tick ap-south-1a and choose private-subnet-1a (add private-subnet-1b too if you built it in the load balancer guide).
6. **Security groups:** sqs-endpoint-sg. **Policy:** Full access. **Create endpoint**.
7. When it shows **Available**, run this on app-private. The answer should be a private 10.0.x.x address:

```bash
nslookup sqs.ap-south-1.amazonaws.com
```

The same works for SNS with com.amazonaws.ap-south-1.sns.

### Step 7: Run a small worker on app-private

This Python worker long-polls lab-orders, prints each order and deletes it. It uses the role, so it needs no keys.

1. Install the AWS SDK for Python:

```bash
sudo apt install -y python3-boto3
mkdir -p ~/worker && cd ~/worker
nano worker.py
```

2. Paste this and save:

```
import json
import time
import boto3

QUEUE_URL = "https://sqs.ap-south-1.amazonaws.com/123456789012/lab-orders"
sqs = boto3.client("sqs", region_name="ap-south-1")

def handle(order):
    # Do the real work here. Make it safe to run twice for the same order.
    print("Processing order", order.get("orderId"), order.get("item"))
    time.sleep(2)

while True:
    resp = sqs.receive_message(
        QueueUrl=QUEUE_URL,
        MaxNumberOfMessages=10,
        WaitTimeSeconds=20,
        MessageSystemAttributeNames=["ApproximateReceiveCount"],
    )
    for msg in resp.get("Messages", []):
        try:
            handle(json.loads(msg["Body"]))
            sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=msg["ReceiptHandle"])
        except Exception as err:
            # Not deleted: the message comes back after the visibility timeout.
            print("Failed, will retry:", err)
```

3. Run it with python3 worker.py. From your laptop, send a few messages (Step 3) and watch them print on the server. Press Ctrl+C to stop.
4. To keep it running after you disconnect, run it as a service:

```bash
sudo tee /etc/systemd/system/lab-worker.service > /dev/null <<'EOF'
[Unit]
Description=lab-orders worker
After=network-online.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/worker
ExecStart=/usr/bin/python3 /home/ubuntu/worker/worker.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now lab-worker
journalctl -u lab-worker -f
```

Your Laravel app on this server can do the same: set QUEUE_CONNECTION=sqs in .env with the queue's URL prefix and region, leave the key settings empty so the SDK uses the role, and run php artisan queue:work sqs as a service.

### Step 8: See the visibility timeout at work

1. Stop the worker. Send one message from your laptop.
2. Receive it (Step 3) but do not delete it.
3. Receive again straight away. You get nothing: the message is hidden for 60 seconds.
4. Wait 60 seconds and receive again. It is back, and ApproximateReceiveCount is now 2.
5. If a job needs more time, a worker can extend the timeout for one message:

```bash
aws sqs change-message-visibility --region ap-south-1 \
  --queue-url https://sqs.ap-south-1.amazonaws.com/123456789012/lab-orders \
  --receipt-handle PASTE_THE_RECEIPT_HANDLE_HERE --visibility-timeout 300
```

Rule of thumb: set the visibility timeout longer than your slowest job. If it is too short, a second worker picks up the same message while the first is still busy, and the job runs twice.

### Step 9: Test the dead-letter queue

1. Send a message with the body poison test.
2. Receive it without deleting it, three times, waiting 60 seconds between tries.
3. Receive a fourth time. Instead of returning it, SQS moves it to lab-orders-dlq. Open lab-orders-dlq, **Send and receive messages**, **Poll for messages**, and you will find it there.
4. After you fix the cause of a failure, send the messages back: open lab-orders-dlq, click **Start DLQ redrive**, choose **Redrive to source queue(s)**, and click **DLQ redrive**. From the CLI:

```bash
aws sqs start-message-move-task --region ap-south-1 \
  --source-arn arn:aws:sqs:ap-south-1:123456789012:lab-orders-dlq
```

Keep the DLQ's retention longer than the main queue's. A message keeps its original send time when it moves, so a short DLQ retention can delete it almost at once.

### Step 10: Long polling and short polling

With short polling (wait time 0), a receive call answers at once, often empty, and you pay for every empty call. With long polling (wait time up to 20 seconds), SQS holds the call open until a message arrives or the wait ends. You get fewer empty answers, fewer requests and messages sooner.

You turned long polling on for the whole queue in Step 2. A consumer can also ask for it on each call with --wait-time-seconds 20 (CLI) or WaitTimeSeconds=20 (Python), as the worker does. Check the queue's setting:

```bash
aws sqs get-queue-attributes --region ap-south-1 \
  --queue-url https://sqs.ap-south-1.amazonaws.com/123456789012/lab-orders \
  --attribute-names ReceiveMessageWaitTimeSeconds VisibilityTimeout RedrivePolicy
```

### Step 11: Create a FIFO queue

1. Create the DLQ first. The dead-letter queue of a FIFO queue must also be a FIFO queue ([SQS dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)). **Create queue**, **Type:** FIFO, **Name:** lab-payments-dlq.fifo, retention 14 days, **Create queue**.
2. **Create queue**, **Type:** FIFO, **Name:** lab-payments.fifo.
3. Tick **Content-based deduplication**. SQS then treats two messages with the same body, sent within 5 minutes, as one.
4. **Visibility timeout:** 60 seconds. **Receive message wait time:** 20 seconds.
5. **Dead-letter queue:** Enabled, lab-payments-dlq.fifo, **Maximum receives** 3. **Create queue**.
6. Send messages. Every FIFO message needs a message group ID. Messages in one group come out in order, one batch at a time, while different groups are processed in parallel. Use something like a customer or account ID:

```bash
aws sqs send-message --region ap-south-1 \
  --queue-url https://sqs.ap-south-1.amazonaws.com/123456789012/lab-payments.fifo \
  --message-group-id customer-42 \
  --message-body '{"paymentId": "p-1", "amount": 500}'
```

7. Send the same command again within 5 minutes. The answer looks normal, but only one copy is in the queue. Receive to check. To control deduplication yourself instead, add --message-deduplication-id p-1.

## Part C: SNS step by step

### Step 12: Create the topic

1. Open **Simple Notification Service** in ap-south-1, **Topics**, **Create topic**.
2. **Type:** Standard. **Name:** lab-events. **Display name:** Lab events.
3. Leave encryption off for this lab (Step 20 explains the key rules if you turn it on), and click **Create topic**. Copy the topic **ARN**: arn:aws:sns:ap-south-1:123456789012:lab-events.

A FIFO topic (name ending in .fifo) keeps order and removes duplicates, and delivers to FIFO queues. Use one only when your subscribers need that.

### Step 13: Subscribe your email and publish a test

1. On lab-events, click **Create subscription**. **Protocol:** Email. **Endpoint:** your email address. **Create subscription**.
2. Open the email from AWS Notifications and click **Confirm subscription**. Until you do, the subscription shows **Pending confirmation** and gets nothing.
3. Back on the topic, click **Publish message**, type a subject and body, and click **Publish message**. The email arrives in a minute or so.

From the CLI:

```bash
aws sns publish --region ap-south-1 \
  --topic-arn arn:aws:sns:ap-south-1:123456789012:lab-events \
  --subject "Test" --message "Hello from lab-events"
```

### Step 14: Subscribe the queues to the topic

1. Create a second standard queue named lab-audit (defaults are fine, receive wait 20 seconds).
2. Open the lab-orders queue, click **Subscribe to Amazon SNS topic**, pick lab-events, and click **Save**. Do the same for lab-audit. The console adds a queue policy that lets this topic, and only this topic, send to the queue.
3. In SNS, open each new SQS subscription, click **Edit**, tick **Enable raw message delivery**, and **Save**. Without it, each message arrives wrapped in an SNS JSON envelope, and your worker has to unwrap it.

If you subscribe from the CLI instead, you add the queue policy yourself. This is the policy for lab-orders. The aws:SourceArn condition stops any other topic, in any account, from writing to your queue:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowLabEventsTopic",
      "Effect": "Allow",
      "Principal": { "Service": "sns.amazonaws.com" },
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:ap-south-1:123456789012:lab-orders",
      "Condition": {
        "ArnEquals": { "aws:SourceArn": "arn:aws:sns:ap-south-1:123456789012:lab-events" }
      }
    }
  ]
}
```

```bash
aws sns subscribe --region ap-south-1 \
  --topic-arn arn:aws:sns:ap-south-1:123456789012:lab-events \
  --protocol sqs \
  --notification-endpoint arn:aws:sqs:ap-south-1:123456789012:lab-orders \
  --attributes RawMessageDelivery=true
```

### Step 15: Test fan-out

1. Stop the worker on app-private so it does not take the message first.
2. Publish once to lab-events:

```bash
aws sns publish --region ap-south-1 \
  --topic-arn arn:aws:sns:ap-south-1:123456789012:lab-events \
  --message '{"orderId": 1002, "item": "mouse"}'
```

3. Receive from lab-orders and from lab-audit. Each queue has its own copy, and your email gets one too. Deleting the copy in one queue does not touch the others. That is fan-out: each system works and retries at its own pace.

### Step 16: Filter messages per subscriber

A filter policy on a subscription lets that subscriber get only the messages it cares about. Here lab-orders takes only order events, while lab-audit keeps getting everything.

1. In SNS, open the lab-orders subscription, **Edit**, open **Subscription filter policy**, turn it on, keep **Message attributes** as the scope, and paste:

```json
{
  "eventType": ["order_placed"]
}
```

2. **Save changes**. A new filter can take a few minutes to apply everywhere.
3. Publish two messages with an eventType attribute:

```bash
aws sns publish --region ap-south-1 \
  --topic-arn arn:aws:sns:ap-south-1:123456789012:lab-events \
  --message '{"orderId": 1003}' \
  --message-attributes '{"eventType":{"DataType":"String","StringValue":"order_placed"}}'

aws sns publish --region ap-south-1 \
  --topic-arn arn:aws:sns:ap-south-1:123456789012:lab-events \
  --message '{"userId": 7}' \
  --message-attributes '{"eventType":{"DataType":"String","StringValue":"user_signed_up"}}'
```

4. Receive from both queues. lab-orders has only order 1003. lab-audit has both messages.
5. To filter on fields inside the message body instead, set the filter policy scope to **Message body** and match on the JSON keys.

### Step 17: Publish from app-private

The inline policy from Step 4 already allows sns:Publish on lab-events. On app-private, run the publish command from Step 16. In Python:

```
import json
import boto3

sns = boto3.client("sns", region_name="ap-south-1")
sns.publish(
    TopicArn="arn:aws:sns:ap-south-1:123456789012:lab-events",
    Message=json.dumps({"orderId": 1004, "item": "monitor"}),
    MessageAttributes={"eventType": {"DataType": "String", "StringValue": "order_placed"}},
)
```

## Part D: Trigger Lambda from SQS

Instead of a worker on a server, Lambda can poll the queue for you and run a function for each batch. Your Lambda guide covers functions in depth. This part is only the SQS connection.

### Step 18: Connect lab-orders to a Lambda function

1. Stop the worker on app-private (sudo systemctl stop lab-worker). Lambda and the worker would otherwise compete for the same messages.
2. Open **Lambda**, **Create function**, **Author from scratch**. **Name:** lab-orders-worker. **Runtime:** Python 3.14. Under **Execution role**, keep **Create a new role with basic Lambda permissions**. **Create function**.
3. Paste this code in lambda_function.py and click **Deploy**. It reports which messages failed, so only those are retried:

```
import json

def lambda_handler(event, context):
    failures = []
    for record in event["Records"]:
        try:
            order = json.loads(record["body"])
            print("Processing order", order.get("orderId"))
        except Exception as err:
            print("Failed:", record["messageId"], err)
            failures.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failures}
```

4. **Configuration**, **Permissions**, click the role name to open it in IAM. **Add permissions**, **Attach policies**, tick AWSLambdaSQSQueueExecutionRole, **Add permissions**. This lets Lambda read and delete from SQS and write logs.
5. Back in Lambda, **Configuration**, **General configuration**, **Edit**: **Timeout** 30 seconds. **Save**.
6. AWS recommends a queue visibility timeout of at least six times the function timeout. Edit lab-orders and set **Visibility timeout** to 180 seconds.
7. In the function, **Add trigger**, choose **SQS**, pick lab-orders. **Batch size:** 10. Tick **Report batch item failures**. Optionally set **Maximum concurrency** (for example 5) so a flood of messages cannot open too many database connections. Click **Add**.
8. Publish to lab-events or send to lab-orders, then open **Monitor**, **View CloudWatch logs**. Each order shows up in the log.

To pause processing without deleting anything, open the trigger and click **Disable**. Messages wait in the queue until you turn it on again.

## Part E: Monitoring, access and clean-up

### Step 19: Watch queues and topics in CloudWatch

Your [CloudWatch guide](../03-storage-databases-monitoring/07-cloudwatch.md) explains alarms, dashboards and the lab-alerts topic. These are the SQS and SNS metrics worth watching:

| Metric | Namespace | What it tells you |
| --- | --- | --- |
| ApproximateNumberOfMessagesVisible | AWS/SQS | Messages waiting. Rising steadily means consumers cannot keep up |
| ApproximateAgeOfOldestMessage | AWS/SQS | Seconds the oldest message has waited. The best single sign that work is stuck |
| ApproximateNumberOfMessagesNotVisible | AWS/SQS | Messages being worked on right now |
| NumberOfEmptyReceives | AWS/SQS | Empty receive calls. High numbers mean long polling is off |
| NumberOfMessagesPublished | AWS/SNS | Messages published to the topic |
| NumberOfNotificationsFailed | AWS/SNS | Deliveries SNS gave up on |
| NumberOfNotificationsFilteredOut | AWS/SNS | Messages dropped by filter policies |

Two alarms to create, both sending to lab-alerts:

1. **CloudWatch**, **Alarms**, **Create alarm**, **Select metric**, **SQS**, **Queue Metrics**, lab-orders-dlq with ApproximateNumberOfMessagesVisible. **Statistic:** Maximum, **Period:** 1 minute. **Greater/Equal** than 1. Notification to lab-alerts. Name it lab-orders-dlq-not-empty. Any message in a DLQ means something failed three times.
2. Same steps for lab-orders with ApproximateAgeOfOldestMessage, **Maximum**, 5 minutes, **Greater** than 300. Name it lab-orders-stuck.

SQS sends its metrics every minute while a queue is active and can stop sending for an idle queue, so set **Missing data** to **Treat as not breaching** on both alarms.

### Step 20: Access policies and encryption

Two kinds of policy decide who can use a queue or topic:

- **IAM policies** sit on a user or role and say what it can do. That is the inline policy on EC2-SSM-Role in Step 4 and the managed policy on the Lambda role.
- **Resource policies** sit on the queue or topic and say who may use it. The SQS queue policy in Step 14 lets the lab-events topic send to lab-orders. Within one account, an IAM allow is enough for your own roles. A resource policy is needed for AWS services (such as SNS, S3 or EventBridge) and for other accounts.

Rules that keep it tight:

1. Give each role only the actions and the exact queue or topic ARNs it needs.
2. When a resource policy allows an AWS service, always add an aws:SourceArn condition, and aws:SourceAccount too for S3, so another account's topic or bucket cannot write to your queue.
3. Refuse calls that are not over HTTPS by adding a deny statement with the condition "Bool": { "aws:SecureTransport": "false" } to the queue policy.
4. SSE-SQS encryption is on by default and needs no setup. If you switch a queue or topic to a KMS key, use a customer managed key and allow the services that send to it (for example sns.amazonaws.com) to use the key with kms:GenerateDataKey and kms:Decrypt in its key policy. The AWS managed key alias/aws/sqs cannot be used for a queue that SNS sends to, because you cannot change that key's policy.

### Costs

Prices are not quoted here because they were not checked today. Check the SQS and SNS pricing pages for ap-south-1. What drives the bill:

- SQS charges per request. A request can carry up to 10 messages, and each 64 KB chunk of payload counts as one request, so batching saves money. FIFO requests cost more than standard.
- Empty receives are requests too. Long polling keeps them down.
- SNS charges per publish and per delivery, and email and SMS deliveries cost more than deliveries to SQS or Lambda.
- Both have a monthly free tier. A lab like this one stays small if you clean up.
- The VPC endpoint from Step 6 costs per hour while it exists, even with no traffic.
- Lambda bills per request and per run time, and CloudWatch alarms bill per alarm.

### Clean-up

1. Lambda: open lab-orders-worker, remove the SQS trigger, then **Actions**, **Delete** the function. In IAM, delete the role Lambda created for it.
2. CloudWatch: delete the alarms lab-orders-dlq-not-empty and lab-orders-stuck.
3. SNS: delete the subscriptions on lab-events, then delete the topic.
4. SQS: delete lab-orders, lab-audit, lab-payments.fifo, then the DLQs lab-orders-dlq and lab-payments-dlq.fifo.
5. VPC: delete the endpoint lab-sqs-endpoint, then the security group sqs-endpoint-sg.
6. IAM: open EC2-SSM-Role and remove the inline policy lab-sqs-sns-access.
7. On app-private: sudo systemctl disable --now lab-worker and sudo rm /etc/systemd/system/lab-worker.service.

From the CLI:

```bash
aws sqs delete-queue --region ap-south-1 --queue-url https://sqs.ap-south-1.amazonaws.com/123456789012/lab-orders
aws sqs delete-queue --region ap-south-1 --queue-url https://sqs.ap-south-1.amazonaws.com/123456789012/lab-audit
aws sqs delete-queue --region ap-south-1 --queue-url https://sqs.ap-south-1.amazonaws.com/123456789012/lab-payments.fifo
aws sqs delete-queue --region ap-south-1 --queue-url https://sqs.ap-south-1.amazonaws.com/123456789012/lab-orders-dlq
aws sqs delete-queue --region ap-south-1 --queue-url https://sqs.ap-south-1.amazonaws.com/123456789012/lab-payments-dlq.fifo
aws sns delete-topic --region ap-south-1 --topic-arn arn:aws:sns:ap-south-1:123456789012:lab-events
aws iam delete-role-policy --role-name EC2-SSM-Role --policy-name lab-sqs-sns-access
```

A deleted queue's name can only be used again after about 60 seconds.

## Troubleshooting

| Problem | Likely cause | Fix |
| --- | --- | --- |
| AccessDenied on send or receive from app-private | The inline policy is missing, has a typo in the ARN, or has not reached the server yet | Check lab-sqs-sns-access on EC2-SSM-Role, check the account ID and region in the ARN, wait a few minutes |
| Unable to locate credentials on app-private | The instance has no role, or the CLI cannot reach the metadata service | Check **Actions**, **Security**, **Modify IAM role** shows EC2-SSM-Role. Run aws sts get-caller-identity |
| CLI hangs or times out from app-private | No route out: NAT gateway missing or deleted, or a broken VPC endpoint | Check private-rt has 0.0.0.0/0 to lab-nat. If you made the endpoint, check sqs-endpoint-sg allows 443 from private-app-sg |
| AWS.SimpleQueueService.NonExistentQueue | Wrong region, wrong URL, or a typo in the name | Add --region ap-south-1 and copy the URL from the queue's page |
| The same message is processed twice | Standard queue at-least-once delivery, or the visibility timeout is shorter than the job | Make jobs idempotent, raise the visibility timeout, or use a FIFO queue |
| Messages keep coming back | The consumer never deletes them, often because it crashes after processing | Delete after the work succeeds. Check the worker's logs |
| Messages land in the DLQ | A message failed Maximum receives times | Read the message in the DLQ, fix the bug, then use **Start DLQ redrive** |
| Receive returns nothing but the queue shows messages | They are in flight, hidden by the visibility timeout, or a delivery delay is set | Wait for the timeout, or check **Messages in flight** and **Delivery delay** on the queue |
| FIFO send fails with a missing parameter | No message group ID, or no deduplication ID with content-based deduplication off | Add --message-group-id, and turn on content-based deduplication or pass --message-deduplication-id |
| SNS publishes but the queue gets nothing | The queue policy does not allow the topic, or the filter policy drops the message | Use **Subscribe to Amazon SNS topic** from the queue page, check aws:SourceArn, check NumberOfNotificationsFilteredOut |
| Queue messages are wrapped in extra JSON | Raw message delivery is off | Edit the SQS subscription and tick **Enable raw message delivery** |
| No email arrives | The subscription is still Pending confirmation, or the mail went to spam | Confirm from the AWS Notifications email, check spam, or create the subscription again |
| SNS cannot deliver to an encrypted queue | The queue uses the AWS managed key alias/aws/sqs, or the key policy does not allow SNS | Use SSE-SQS, or a customer managed key whose policy allows sns.amazonaws.com |
| Lambda trigger will not save | The Lambda role lacks SQS permissions, or the queue visibility timeout is shorter than the function timeout | Attach AWSLambdaSQSQueueExecutionRole, set the queue's visibility timeout to at least the function timeout (six times is recommended) |
| One bad message makes Lambda retry the whole batch | Partial batch responses are off | Tick **Report batch item failures** and return batchItemFailures as in Step 18 |

## Quick reference

| Task | Command |
| --- | --- |
| List queues | aws sqs list-queues --region ap-south-1 |
| Get a queue URL | aws sqs get-queue-url --region ap-south-1 --queue-name lab-orders |
| Queue counts | aws sqs get-queue-attributes --region ap-south-1 --queue-url URL --attribute-names All |
| Send | aws sqs send-message --region ap-south-1 --queue-url URL --message-body TEXT |
| Receive (long poll) | aws sqs receive-message --region ap-south-1 --queue-url URL --wait-time-seconds 20 |
| Delete one message | aws sqs delete-message --region ap-south-1 --queue-url URL --receipt-handle HANDLE |
| Empty a queue | aws sqs purge-queue --region ap-south-1 --queue-url URL |
| Redrive a DLQ | aws sqs start-message-move-task --region ap-south-1 --source-arn DLQ_ARN |
| List topics | aws sns list-topics --region ap-south-1 |
| List subscriptions | aws sns list-subscriptions-by-topic --region ap-south-1 --topic-arn TOPIC_ARN |
| Publish | aws sns publish --region ap-south-1 --topic-arn TOPIC_ARN --message TEXT |

purge-queue deletes every message in the queue and cannot be undone.

## Related guides

- [CloudWatch monitoring on AWS, step by step](../03-storage-databases-monitoring/07-cloudwatch.md): alarms, dashboards and the lab-alerts topic.
- [Nginx on AWS: setup guide for public and private servers](../02-website-on-ec2/01-nginx-public-and-private.md): the app-private server this guide uses.
- [Secrets Manager guide](../03-storage-databases-monitoring/03-secrets-manager.md): for any passwords your workers need.
- [Terraform on AWS, step by step](../04-iam-and-iac/02-terraform.md): to build these queues and topics as code with aws_sqs_queue, aws_sns_topic and aws_sns_topic_subscription.
- Your Session Manager guide: connecting to app-private with no SSH key.
- Your Lambda guide: functions in depth.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: AWS Lambda](01-lambda.md) · [Phase index](README.md) · [Next: Serverless architecture →](03-serverless-architecture.md)

<!-- /github-only -->
