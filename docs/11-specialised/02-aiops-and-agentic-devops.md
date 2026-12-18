<!-- github-only -->

[Home](../../README.md) / [Phase 11: Specialised topics](README.md) / AIOps and agentic DevOps

[← Previous: MLOps on AWS](01-mlops.md) · [Phase index](README.md)

<!-- /github-only -->

# AIOps and agentic DevOps

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 2 of 2** in Phase 11: Specialised topics\
> **Know first:** CloudWatch and SRE.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. What AIOps and agentic DevOps mean](#1-what-aiops-and-agentic-devops-mean)
  - [2. AWS services for AIOps in December 2026](#2-aws-services-for-aiops-in-december-2026)
- [Part A: AIOps on your lab](#part-a-aiops-on-your-lab)
  - [Step 1. Before you start](#step-1-before-you-start)
  - [Step 2. An alarm that learns normal response time](#step-2-an-alarm-that-learns-normal-response-time)
  - [Step 3. Find unusual log lines with log anomaly detection](#step-3-find-unusual-log-lines-with-log-anomaly-detection)
  - [Step 4. Ask the logs a question in plain English](#step-4-ask-the-logs-a-question-in-plain-english)
  - [Step 5. Fewer, better alerts with a composite alarm](#step-5-fewer-better-alerts-with-a-composite-alarm)
  - [Step 6. Let AI help find the root cause](#step-6-let-ai-help-find-the-root-cause)
- [Part B: Agentic DevOps with guardrails](#part-b-agentic-devops-with-guardrails)
  - [Step 7. The guardrails, before any agent touches the account](#step-7-the-guardrails-before-any-agent-touches-the-account)
  - [Step 8. A runbook that waits for your approval](#step-8-a-runbook-that-waits-for-your-approval)
  - [Step 9. A least-privilege role for AI agents](#step-9-a-least-privilege-role-for-ai-agents)
  - [Step 10. Run an AI agent with that role](#step-10-run-an-ai-agent-with-that-role)
  - [Step 11. Try AWS Ops Agent on the lab (optional)](#step-11-try-aws-ops-agent-on-the-lab-optional)
  - [Step 12. Agents that open pull requests](#step-12-agents-that-open-pull-requests)
  - [Step 13. Check what the agent did](#step-13-check-what-the-agent-did)
  - [Step 14. Where AIOps meets your other guides](#step-14-where-aiops-meets-your-other-guides)
- [Part C: Costs, clean-up and troubleshooting](#part-c-costs-clean-up-and-troubleshooting)
  - [15. What this costs](#15-what-this-costs)
  - [16. Clean up after practice](#16-clean-up-after-practice)
  - [17. Troubleshooting](#17-troubleshooting)
  - [18. Related guides](#18-related-guides)
  - [19. Quick reference](#19-quick-reference)

<!-- /github-only -->

This guide adds AI help to the operations side of your lab. First AIOps: alarms that learn what normal looks like, log anomaly detection, fewer and better alerts, and AI help to find the root cause. Then agentic DevOps: AI agents that read logs, run runbooks and open pull requests, with guardrails so an agent can look at everything but change nothing without your approval.

It uses the same names as your other AWS guides:

- **Region:** ap-south-1 (Mumbai)
- **VPC:** lab-vpc, with public-subnet-1a, private-subnet-1a and lab-nat
- **Load balancer:** lab-alb with target group web-tg and the /health check
- **Private server:** app-private running Nginx, instance role EC2-SSM-Role, reached only through Session Manager
- **From the CloudWatch guide:** the CloudWatch agent, the log group /lab/nginx/access, the SNS topic lab-alerts and the alarm lab-alb-target-5xx
- **Your IAM user:** bayazid-admin

Replace these with your own values wherever they differ. ACCOUNT_ID means your 12-digit AWS account number. Commands are for Ubuntu 24.04 on the server and the AWS CLI v2 on your laptop. Service names and Region support change often, so check each service's own AWS page before you rely on a row in the tables below.

### 1. What AIOps and agentic DevOps mean

**AIOps** uses machine learning on your metrics, logs and events to do three jobs that people find slow:

| Job | The problem without it | What the AI does | Where in this guide |
| --- | --- | --- | --- |
| Alert noise reduction | Ten alarms fire for one fault, so you start ignoring email | Groups related signals and alerts only when several agree | Step 5 |
| Anomaly detection | A fixed threshold such as 1 second is wrong at 3 AM and at peak hour | Learns the normal pattern for each hour and day and alerts on what is unusual | Steps 2 and 3 |
| Root-cause help | You open six consoles to find what changed | Correlates alarms, logs, deployments and topology and suggests likely causes | Steps 4 and 6 |

**Agentic DevOps** goes one step further. An AI agent does not only answer questions: it calls tools. It can run AWS CLI commands, query logs, start a runbook, write code and open a pull request. That is useful and risky at the same time, so Part B is about letting an agent do the reading and the preparing while a person stays in charge of every change.

The rule for the whole guide: **the agent reads freely, proposes changes, and a human approves them.**

### 2. AWS services for AIOps in December 2026

| Service or feature | What it does | In Mumbai |
| --- | --- | --- |
| CloudWatch anomaly detection (metrics) | Builds a band of expected values for one metric and alarms when the value leaves it | Yes |
| CloudWatch Logs anomaly detection and patterns | Groups log lines into patterns and flags new or unusual ones | Yes |
| Logs Insights query generator and result summaries | Writes a Logs Insights query from a plain-English question and summarizes the results | Check the [query generator page](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CloudWatchLogs-Insights-Query-Assist.html) for your Region; it is a Regional feature and some Regions call the United States |
| CloudWatch investigations | An AI-assisted investigation started from an alarm: it gathers related metrics, logs and changes and suggests hypotheses | Yes |
| CloudWatch Omni | A newer CloudWatch experience with team spaces, a discovered application map and shared investigations. Needs IAM Identity Center | Yes |
| AWS Ops Agent (called AWS DevOps Agent until re:Invent, December 2026) | An AI operations agent: investigates incidents on its own, proposes mitigation plans, reviews code changes for risk, runs custom agents | Yes, Mumbai is a supported Region. An Agent Space and its data are stored in the Region where you create it ([supported Regions](https://docs.aws.amazon.com/devopsagent/latest/userguide/about-aws-devops-agent-supported-regions.html)) |
| Amazon Q Developer in the AWS console | Chat about your account inside the console | Continues. AWS is ending the Q Developer IDE plugins and paid subscriptions; check the Q Developer page for the date |
| Kiro CLI | Terminal AI agent from AWS, the successor to the Amazon Q Developer CLI | Runs on your laptop |
| AWS MCP Server | One managed endpoint that lets any MCP-capable AI agent call AWS APIs, with IAM permissions and CloudTrail logging (check its page for the current status) | Check its page for the endpoint Regions (when this guide was written: US East (N. Virginia) and Europe (Frankfurt)) |

**Do not start new work on these:** Amazon DevOps Guru has stopped accepting new customers and AWS plans to end it; check its availability page for the dates. AWS points to CloudWatch anomaly detection and the Ops Agent instead. AWS Systems Manager Incident Manager and Change Manager have also stopped accepting new customers; check the Systems Manager availability page for the dates.

## Part A: AIOps on your lab

### Step 1. Before you start

1. You finished the [CloudWatch guide](../03-storage-databases-monitoring/07-cloudwatch.md) up to Step 15: the agent sends Nginx logs to /lab/nginx/access, the SNS topic lab-alerts has a confirmed email, and lab-alb-target-5xx exists.
2. lab-alb is serving the site and web-tg shows healthy targets.
3. You can connect to app-private with Session Manager, as in the [Session Manager guide](../02-website-on-ec2/02-session-manager.md).
4. The AWS CLI on your laptop works: aws sts get-caller-identity shows bayazid-admin.
5. Keep the console on Asia Pacific (Mumbai) for every step.

Some steps need traffic. This loop on your laptop sends one request a second to the site. Leave it running in a second terminal and stop it with Ctrl+C:

```bash
while true; do curl -s -o /dev/null http://YOUR-ALB-DNS-NAME/; sleep 1; done
```

Copy the DNS name from EC2, Load Balancers, lab-alb, **DNS name**.

### Step 2. An alarm that learns normal response time

A static alarm needs you to guess a line. An anomaly detection alarm learns the usual value for each hour and weekday and draws a band around it. It alarms when the metric leaves the band. The band is rough for the first hours and improves as it sees up to two weeks of data.

1. Open **CloudWatch**, **Alarms**, **All alarms**, **Create alarm**.
2. Click **Select metric**, **ApplicationELB**, **Per AppELB Metrics**. Tick **TargetResponseTime** for lab-alb, click **Select metric**.
3. **Statistic:** Average. **Period:** 5 minutes.
4. **Threshold type:** Anomaly detection.
5. **Whenever TargetResponseTime is:** Greater than the band. **Anomaly detection threshold:** 2. A smaller number makes a narrower band and more alarms.
6. Open **Additional configuration**. **Datapoints to alarm:** 3 out of 3. **Missing data treatment:** Treat missing data as missing. Click **Next**.
7. **Notification:** In alarm, **Select an existing SNS topic**, lab-alerts. Click **Next**.
8. **Alarm name:** lab-alb-latency-anomaly. Click **Next**, then **Create alarm**.

Open the alarm and look at the graph: the grey band is what CloudWatch expects, the line is the real value.

**The same alarm with the CLI.** The load balancer's metric dimension is the end of its ARN, after loadbalancer/:

```bash
LB_ARN=$(aws elbv2 describe-load-balancers --names lab-alb \
  --query "LoadBalancers[0].LoadBalancerArn" --output text --region ap-south-1)
LB_DIM=${LB_ARN#*loadbalancer/}
echo $LB_DIM          # looks like app/lab-alb/1234567890abcdef
```

Save this as alarm-metrics.json, with your own value from the echo line:

```json
[
  {
    "Id": "m1",
    "ReturnData": true,
    "MetricStat": {
      "Metric": {
        "Namespace": "AWS/ApplicationELB",
        "MetricName": "RequestCount",
        "Dimensions": [{"Name": "LoadBalancer", "Value": "app/lab-alb/1234567890abcdef"}]
      },
      "Period": 300,
      "Stat": "Sum"
    }
  },
  {
    "Id": "ad1",
    "Expression": "ANOMALY_DETECTION_BAND(m1, 2)",
    "Label": "RequestCount (expected)",
    "ReturnData": true
  }
]
```

This one watches the number of requests in both directions, so it also catches traffic that suddenly drops to almost nothing, which a static alarm on errors never sees:

```bash
aws cloudwatch put-metric-alarm --region ap-south-1 \
  --alarm-name lab-alb-requests-anomaly \
  --comparison-operator LessThanLowerOrGreaterThanUpperThreshold \
  --evaluation-periods 3 --datapoints-to-alarm 3 \
  --threshold-metric-id ad1 \
  --metrics file://alarm-metrics.json \
  --alarm-actions arn:aws:sns:ap-south-1:ACCOUNT_ID:lab-alerts
```

The three comparison choices for anomaly alarms are GreaterThanUpperThreshold, LessThanLowerThreshold and LessThanLowerOrGreaterThanUpperThreshold.

**Teach it what to ignore.** If a nightly job or a load test makes a spike that is not a problem, open the alarm, **Edit**, and under the anomaly detection model choose **Edit model** to exclude that time range from training. Otherwise the model learns the spike as normal.

### Step 3. Find unusual log lines with log anomaly detection

CloudWatch Logs groups similar lines into patterns, such as "GET /\<\*\> HTTP/1.1 200". Anomaly detection watches those patterns and flags a pattern that is new, much more frequent than usual, or missing.

1. **CloudWatch**, **Logs**, **Log Anomalies**, **Create anomaly detector**.
2. Select the log group /lab/nginx/access.
3. **Anomaly detector name:** nginx-access-anomalies.
4. Leave **Evaluation frequency** at 5 minutes.
5. Click **Enable Anomaly Detection**. It trains on the lines arriving now and starts showing anomalies after about 15 minutes.
6. Repeat for /lab/nginx/error with the name nginx-error-anomalies.

**Make something unusual happen.** After the detector has trained for an hour with your traffic loop running, request pages that don't exist for two minutes:

```bash
for i in $(seq 1 300); do curl -s -o /dev/null http://YOUR-ALB-DNS-NAME/wp-login.php; done
```

Then open **Logs**, **Log Anomalies**. A new pattern with status 404 should be listed, with its time, how often it appeared and sample lines. Mark ones that don't matter with **Suppress** so they stop showing.

**See the patterns yourself.** In **Logs Insights**, select /lab/nginx/access and run:

```
pattern @message
| sort @sampleCount desc
| limit 20
```

Each row is one pattern with a count. A pattern you have never seen before, or one whose count jumped, is where to look first. The **Patterns** tab next to the results shows the same grouping for any query.

### Step 4. Ask the logs a question in plain English

Logs Insights can write the query for you. This is AIOps for people who don't remember the query language.

1. **CloudWatch**, **Logs**, **Logs Insights**. Select /lab/nginx/access and a time range of 1 hour.
2. Click **Generate query**.
3. Type a question, for example: *count requests by HTTP status code in 5 minute bins*.
4. Click **Generate new query**. Read the query it wrote before you run it: check the log group, the time range and the fields.
5. Click **Run query**.
6. Above the results, choose **Summarize results** for a short written summary of what the rows show.

Good questions to try:

- Which 10 paths returned the most 404 errors?
- Show requests that took longer than 1 second, newest first. This needs request_time in your log format, see the [Nginx guide](../02-website-on-ec2/01-nginx-public-and-private.md).
- For /lab/system/auth: which IP addresses had failed SSH logins?

The generated query is a starting point. If it parses the line wrongly, use the parse pattern from Step 8 of the CloudWatch guide and ask the generator again with that pattern in the question. Each query scans log data, which is charged after the free allowance, so keep the time range short.

### Step 5. Fewer, better alerts with a composite alarm

One fault often trips several alarms: 5xx errors, slow responses, an unhealthy target. A composite alarm combines alarms with AND, OR and NOT, and only it sends email. That is the simplest form of alert noise reduction.

1. **CloudWatch**, **Alarms**, **All alarms**. Tick lab-alb-target-5xx and lab-alb-latency-anomaly.
2. Click **Create composite alarm**.
3. In **Conditions**, change the operator so the rule reads as below. Click **Next**.
4. **Notification:** In alarm, lab-alerts. Click **Next**.
5. **Name:** lab-site-degraded. Click **Next**, then **Create composite alarm**.
6. Open each of the two child alarms, **Actions**, **Edit**, go to the notification step and click **Remove** on the lab-alerts notification, then **Update alarm**. Now one fault sends one email.

```
ALARM("lab-alb-target-5xx") OR (ALARM("lab-alb-latency-anomaly") AND ALARM("lab-alb-requests-anomaly"))
```

This reads: errors always matter; slowness matters only when traffic is also unusual.

With the CLI:

```bash
aws cloudwatch put-composite-alarm --region ap-south-1 \
  --alarm-name lab-site-degraded \
  --alarm-rule 'ALARM("lab-alb-target-5xx") OR (ALARM("lab-alb-latency-anomaly") AND ALARM("lab-alb-requests-anomaly"))' \
  --alarm-actions arn:aws:sns:ap-south-1:ACCOUNT_ID:lab-alerts
```

**Quiet hours for planned work.** A composite alarm can have an actions suppressor: another alarm that, while it is in ALARM, stops the composite from sending email. Point it at an alarm you set to ALARM yourself during maintenance (with aws cloudwatch set-alarm-state), so a planned restart doesn't page you.

### Step 6. Let AI help find the root cause

CloudWatch investigations looks at an alarm the way an engineer would: what else changed around that time, which related metrics and logs moved, and which recent deployments or configuration changes line up. It writes hypotheses that you accept or discard. It only reads; it changes nothing.

**Break something on purpose.** Connect to app-private with Session Manager and stop Nginx:

```bash
sudo systemctl stop nginx
```

Within a few minutes web-tg marks the target unhealthy, lab-alb returns 502 or 503, and lab-site-degraded goes to ALARM if the target 5xx or ELB 5xx alarms fire.

**Start an investigation:**

1. **CloudWatch**, **Alarms**, open the alarm that is in ALARM.
2. Choose **Investigate**, then **Start new investigation**.
3. The first time, CloudWatch asks you to set up an investigation group. Choose the option that creates a new IAM role with the recommended permissions (it uses the AWS managed policy AIOpsAssistantPolicy, which is read-only). Keep the default retention.
4. Give the investigation a title such as *lab-alb 5xx at 14:00* and start it.
5. Watch the **Feed**: it adds observations (the alarm, related metrics, CloudTrail events). Under **Suggestions**, accept the hypotheses that match what you see and discard the rest. Accepted ones become part of the record.

Here it should point at web-tg's unhealthy target and the 5xx errors on lab-alb. It cannot see "systemctl stop" inside the server unless that shows up in a log you send, which is a good lesson: AI root-cause help is only as good as the telemetry you collect.

Fix it when you are done looking:

```bash
sudo systemctl start nginx
curl -s -o /dev/null -w "%{http_code}\n" http://localhost/health
```

**CloudWatch Omni.** If your console offers **Try CloudWatch Omni**, it is a newer front end for the same idea: a team space, an application map that CloudWatch discovers, and investigations that teammates can join, with the Ops Agent taking part. It needs IAM Identity Center for sign-in, so it is optional for a one-person lab. Your existing alarms and dashboards keep working either way.

## Part B: Agentic DevOps with guardrails

### Step 7. The guardrails, before any agent touches the account

| Guardrail | How you set it up in this lab |
| --- | --- |
| Separate identity for each agent | The role lab-ai-agent-role (Step 9). Never give an agent your own user's keys. |
| Read by default | The role can describe, list and query logs. It cannot create, change or delete resources. |
| Writes only through reviewed runbooks | The one write the agent can do is start the runbook lab-RestartNginx (Step 8), which you wrote and tested. |
| A human approves every change | The runbook stops at an approval step. Only bayazid-admin can approve, and the agent's role is denied the approve call. |
| No shell on servers | The agent's role is denied ssm:StartSession and ssm:SendCommand, so it can't open a shell or run commands of its own. |
| Code changes go through pull requests | The agent can push branches and open PRs, but branch protection means only you can merge (Step 12). |
| Everything is logged | Every AWS call the agent makes is in CloudTrail under its own session name (Step 13). |
| Nothing secret in prompts | No passwords, keys or customer data in what you paste to an agent. Keep secrets in Secrets Manager and let the app read them. |

### Step 8. A runbook that waits for your approval

A Systems Manager Automation runbook is a list of steps AWS runs for you. This one checks Nginx on app-private, waits for your approval, restarts Nginx and checks the health page.

**8a. An SNS topic for approval requests.** AWS requires the topic name to start with Automation.

1. **SNS**, **Topics**, **Create topic**. **Type:** Standard. **Name:** AutomationLabApproval. **Create topic**.
2. **Create subscription**, **Protocol:** Email, your address. Confirm it from the email.

**8b. A role the runbook runs as.**

1. **IAM**, **Roles**, **Create role**. **Trusted entity type:** AWS service. **Use case:** Systems Manager. Click **Next**.
2. Don't tick any policy. Click **Next**. **Role name:** lab-automation-role. **Create role**.
3. Open the role, **Permissions**, **Add permissions**, **Create inline policy**, **JSON**. Paste the policy below, name it lab-automation-policy, **Create policy**.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "ssm:SendCommand",
      "Resource": [
        "arn:aws:ssm:ap-south-1::document/AWS-RunShellScript",
        "arn:aws:ec2:ap-south-1:ACCOUNT_ID:instance/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "ssm:ListCommands",
        "ssm:ListCommandInvocations",
        "ssm:GetCommandInvocation",
        "ssm:DescribeInstanceInformation",
        "ec2:DescribeInstances"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": "sns:Publish",
      "Resource": "arn:aws:sns:ap-south-1:ACCOUNT_ID:AutomationLabApproval"
    }
  ]
}
```

**8c. The runbook.**

1. **Systems Manager**, **Documents** (under Shared resources), **Create document**, **Automation**.
2. Name it lab-RestartNginx. Switch to the **Code** view, choose YAML, and paste the runbook below.
3. Click **Create automation**.

```
description: Check Nginx, wait for human approval, restart it and check /health.
schemaVersion: '0.3'
assumeRole: '{{ AutomationAssumeRole }}'
parameters:
  InstanceId:
    type: String
    description: The server to fix, for example app-private's instance ID.
  AutomationAssumeRole:
    type: String
    default: arn:aws:iam::ACCOUNT_ID:role/lab-automation-role
  Reason:
    type: String
    description: Why the restart is needed. Shown in the approval request.
mainSteps:
  - name: diagnose
    action: aws:runCommand
    inputs:
      DocumentName: AWS-RunShellScript
      InstanceIds:
        - '{{ InstanceId }}'
      Parameters:
        commands:
          - systemctl is-active nginx || true
          - nginx -t 2>&1 || true
          - tail -n 20 /var/log/nginx/error.log || true
          - df -h / ; free -m
  - name: approve
    action: aws:approve
    timeoutSeconds: 3600
    onFailure: Abort
    inputs:
      NotificationArn: arn:aws:sns:ap-south-1:ACCOUNT_ID:AutomationLabApproval
      Message: 'Restart Nginx on {{ InstanceId }}? Reason: {{ Reason }}. Check the diagnose step output first.'
      MinRequiredApprovals: 1
      Approvers:
        - arn:aws:iam::ACCOUNT_ID:user/bayazid-admin
  - name: restart
    action: aws:runCommand
    inputs:
      DocumentName: AWS-RunShellScript
      InstanceIds:
        - '{{ InstanceId }}'
      Parameters:
        commands:
          - nginx -t
          - systemctl restart nginx
  - name: verify
    action: aws:runCommand
    inputs:
      DocumentName: AWS-RunShellScript
      InstanceIds:
        - '{{ InstanceId }}'
      Parameters:
        commands:
          - sleep 3
          - curl -fsS -o /dev/null -w '%{http_code}\n' http://localhost/health
```

What it does: **diagnose** gathers facts without changing anything. **approve** stops for up to an hour and emails you. **restart** runs only after you approve, and only if the Nginx config test passes. **verify** fails the run if /health doesn't answer.

**8d. Try it yourself first.** Stop Nginx again on app-private (sudo systemctl stop nginx), then:

1. **Systems Manager**, **Automation**, **Execute automation**. Choose **Owned by me**, lab-RestartNginx, **Next**.
2. **Simple execution**. **InstanceId:** app-private's ID. **Reason:** test. Click **Execute**.
3. Open the execution. When **diagnose** shows Success, open its output and read it. The status changes to **Waiting** and the approval email arrives.
4. Click **Approve/Deny**, choose **Approve**, add a comment, **Submit**. The run continues and **verify** should print 200.

Approving from the CLI works too:

```bash
aws ssm send-automation-signal --region ap-south-1 \
  --automation-execution-id EXECUTION-ID \
  --signal-type Approve --payload Comment="Checked the diagnose output"
```

Use --signal-type Reject to stop it. Write a runbook like this for every fix you would trust an agent to suggest; the agent never gets anything wider.

### Step 9. A least-privilege role for AI agents

This role is what any agent uses: Kiro CLI on your laptop, a script, or an MCP client. You assume it from your own user, so the agent never holds long-lived keys.

1. **IAM**, **Roles**, **Create role**. **Trusted entity type:** Custom trust policy. Paste the trust policy below. Click **Next**.
2. Skip the policy list, click **Next**. **Role name:** lab-ai-agent-role. **Maximum session duration** stays at 1 hour. **Create role**.
3. Open the role, **Add permissions**, **Create inline policy**, **JSON**, paste the permissions policy, name it lab-ai-agent-policy, **Create policy**.

Trust policy (only your user can assume it, and only with MFA):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::ACCOUNT_ID:user/bayazid-admin" },
      "Action": "sts:AssumeRole",
      "Condition": { "Bool": { "aws:MultiFactorAuthPresent": "true" } }
    }
  ]
}
```

Permissions policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadOperationalData",
      "Effect": "Allow",
      "Action": [
        "cloudwatch:Describe*",
        "cloudwatch:Get*",
        "cloudwatch:List*",
        "logs:Describe*",
        "logs:Get*",
        "logs:FilterLogEvents",
        "logs:StartQuery",
        "logs:StopQuery",
        "logs:ListAnomalies",
        "ec2:Describe*",
        "elasticloadbalancing:Describe*",
        "ssm:DescribeInstanceInformation",
        "ssm:GetAutomationExecution",
        "ssm:DescribeAutomationExecutions",
        "ssm:DescribeAutomationStepExecutions",
        "cloudtrail:LookupEvents"
      ],
      "Resource": "*",
      "Condition": { "StringEquals": { "aws:RequestedRegion": "ap-south-1" } }
    },
    {
      "Sid": "StartOnlyTheReviewedRunbook",
      "Effect": "Allow",
      "Action": "ssm:StartAutomationExecution",
      "Resource": "arn:aws:ssm:ap-south-1:ACCOUNT_ID:automation-definition/lab-RestartNginx:*"
    },
    {
      "Sid": "PassOnlyTheAutomationRole",
      "Effect": "Allow",
      "Action": "iam:PassRole",
      "Resource": "arn:aws:iam::ACCOUNT_ID:role/lab-automation-role",
      "Condition": { "StringEquals": { "iam:PassedToService": "ssm.amazonaws.com" } }
    },
    {
      "Sid": "NeverTheseEvenIfAddedLater",
      "Effect": "Deny",
      "Action": [
        "ssm:SendAutomationSignal",
        "ssm:SendCommand",
        "ssm:StartSession",
        "ssm:GetParameter*",
        "secretsmanager:GetSecretValue",
        "iam:Create*",
        "iam:Put*",
        "iam:Attach*",
        "iam:Update*",
        "iam:Delete*",
        "ec2:TerminateInstances",
        "ec2:DeleteVpc",
        "ec2:ModifyInstanceAttribute",
        "cloudtrail:StopLogging",
        "cloudtrail:DeleteTrail",
        "logs:DeleteLogGroup"
      ],
      "Resource": "*"
    }
  ]
}
```

Why each part: the first block lets the agent see metrics, logs, servers, the load balancer and recent API activity, in Mumbai only. The second lets it start lab-RestartNginx and nothing else. The third lets that runbook run as lab-automation-role. The Deny block wins over any Allow, so even if someone later attaches a wide policy to this role, the agent still can't approve its own runbook, open a shell, read secrets, change IAM or switch off logging.

**A CLI profile for the agent.** Add this to ~/.aws/config on your laptop. role_session_name puts the agent's name on every CloudTrail event:

```ini
[profile lab-agent]
role_arn = arn:aws:iam::ACCOUNT_ID:role/lab-ai-agent-role
source_profile = default
mfa_serial = arn:aws:iam::ACCOUNT_ID:mfa/YOUR-MFA-DEVICE-NAME
role_session_name = ai-agent
region = ap-south-1
duration_seconds = 3600
```

Copy the MFA ARN from IAM, Users, bayazid-admin, **Security credentials**, **Multi-factor authentication**.

**Test the guardrails.** Each command should give the result in its comment:

```bash
aws sts get-caller-identity --profile lab-agent          # assumed-role/lab-ai-agent-role/ai-agent
aws ec2 describe-instances --profile lab-agent --query "Reservations[].Instances[].[InstanceId,State.Name]" --output table   # works
aws ec2 terminate-instances --instance-ids i-0123456789abcdef0 --dry-run --profile lab-agent   # AccessDenied (UnauthorizedOperation)
aws ssm start-session --target i-0123456789abcdef0 --profile lab-agent      # AccessDenied
aws ssm start-automation-execution --profile lab-agent \
  --document-name lab-RestartNginx \
  --parameters InstanceId=i-0123456789abcdef0,Reason="agent test"         # works, then waits for you
```

If the terminate or start-session command works, stop: check that the Deny block was saved on lab-ai-agent-role.

### Step 10. Run an AI agent with that role

Any terminal AI agent that runs AWS CLI commands now works through lab-ai-agent-role. Kiro CLI is AWS's own; install it from kiro.dev. Start it in a terminal where the agent profile is the default:

```bash
export AWS_PROFILE=lab-agent
aws sts get-caller-identity       # enter the MFA code once; confirm the ai-agent session
kiro-cli
```

Give the agent the rules in your first message, for example:

```
You are helping run my AWS lab in ap-south-1. You may only read: describe
resources, read CloudWatch metrics and alarms, and query the log groups
/lab/nginx/access and /lab/nginx/error. If Nginx on app-private needs a
restart, start the SSM Automation runbook lab-RestartNginx with a Reason,
then stop and tell me the execution ID. Do not try any other change.

Question: lab-alb returned 5xx errors in the last hour. What is the cause?
```

Things to watch while it works:

- Keep the agent's own setting that asks before it runs a command. Read each command before you allow it.
- When it hits AccessDenied, that is the guardrail working. Don't widen the role to make the agent happy; write another reviewed runbook if the fix is one you want to allow.
- When it starts lab-RestartNginx, the run stops at the approval step. Read the diagnose output yourself before you approve.

**MCP instead of the CLI.** Agents that speak MCP can use the AWS MCP Server. Its endpoints are in US East (N. Virginia) and Europe (Frankfurt), but the calls it makes use your role's permissions, so the same Region condition and Deny block still apply. Every call is in CloudTrail. Follow AWS's Agent Toolkit quick start to connect it, and use the lab-agent profile.

### Step 11. Try AWS Ops Agent on the lab (optional)

AWS Ops Agent is a managed AI operations agent. It investigates on its own when you ask or when an alert fires, proposes a mitigation plan, and applies changes only one stage at a time after you approve each stage. Actions it can take on its own are turned off by default.

Before you start, know two things. It is billed per second of agent work, so delete the Agent Space after practice; AWS Support plans include monthly credits, the free Basic plan doesn't. And an Agent Space and its data are stored in the Region where you create it, so create it in Mumbai if you want the data there.

1. In the console search bar, open **AWS Ops Agent** (Mumbai selected). Choose **Create Agent Space**.
2. **Name:** lab-ops. **Description:** Lab VPC, lab-alb and app-private.
3. Under **Give this Agent Space AWS resource access**, choose **Create a new AWS Ops Agent role using a policy template**. Follow the template, and remove services the lab doesn't use, so the agent's role covers EC2, Elastic Load Balancing, CloudWatch, CloudWatch Logs, Systems Manager and CloudTrail. This is the least-privilege option; the auto-created role is wider.
4. Under the web app section, choose **Auto-create a new AWS Ops Agent role** and review its permissions.
5. Leave **Enable content safety guardrail** on. Skip specialists. Click **Create**.
6. On the Agent Space page, click **Operator access**. The web app opens in a new tab.
7. Stop Nginx on app-private again, wait for lab-site-degraded to go to ALARM, then ask in the web app: *lab-alb started returning 5xx errors in the last 15 minutes. Investigate the cause.*
8. Read its findings and the evidence for each one. If it proposes a mitigation plan, check each stage before you approve it, or decline and run lab-RestartNginx yourself.

Clean up: Agent Space page, **Delete**. Then delete the two roles it created in IAM.

### Step 12. Agents that open pull requests

An agent that edits code should work like a new teammate: on a branch, through a pull request, with checks and a review before anything merges. Build on the pipeline from the [CI/CD guide](../06-cicd-gitops/01-github-actions.md).

1. **Protect main.** In GitHub, the repository, **Settings**, **Rules**, **Rulesets**, **New branch ruleset**. Target the default branch. Tick **Restrict deletions**, **Block force pushes**, **Require a pull request before merging** with 1 required approval, and **Require status checks to pass** with your test job. Save it as active.
2. **Give the agent a narrow token.** Create a fine-grained personal access token for this one repository only, with **Contents:** Read and write and **Pull requests:** Read and write, nothing else, and an expiry of 30 days. Without **Workflows** permission it can't change your pipeline files, and without **Administration** it can't change the ruleset.
3. **Branch naming.** Tell the agent to work only on branches named ai/something, for example ai/fix-nginx-timeout, and to open a pull request when done.
4. **Own the sensitive files.** Add a CODEOWNERS file so your review is required on infrastructure and pipeline code:

```
# .github/CODEOWNERS
/.github/      @your-github-username
/terraform/    @your-github-username
/nginx/        @your-github-username
```

The deploy job still runs with the pipeline's own OIDC role, only after you merge. The agent never gets AWS deploy rights.

**A safe first task for the agent:** "Read the last hour of /lab/nginx/error with the lab-agent profile, find the most common error, and open a pull request that changes the Nginx config to fix it. Explain the change in the pull request description." You review the diff and the CI result, then merge or close.

AWS Ops Agent can also review pull requests: its code change risk analysis comments on a PR with the operational risk of the change. It comments; you still decide.

### Step 13. Check what the agent did

Every call made through lab-agent shows the session name ai-agent in CloudTrail.

1. **CloudTrail**, **Event history**.
2. **Lookup attributes:** User name, value ai-agent.
3. Look at **Event name** and **Error code**. A list of AccessDenied errors means the agent tried things the role blocks; that is worth reading.

```bash
aws cloudtrail lookup-events --region ap-south-1 \
  --lookup-attributes AttributeKey=Username,AttributeValue=ai-agent \
  --max-results 50 \
  --query "Events[].[EventTime,EventName]" --output table
```

Runbook runs are under **Systems Manager**, **Automation**, with who started each one and who approved it. For alarms on agent activity, send CloudTrail to a log group and add a metric filter on errorCode AccessDenied with userIdentity.arn containing lab-ai-agent-role, the same way as Step 9 of the CloudWatch guide.

### Step 14. Where AIOps meets your other guides

- **Prometheus and Grafana:** Grafana alerting can use the same ideas: alert on the combination of signals, not each one. See the [Prometheus and Grafana guide](../08-observability-reliability/01-prometheus-and-grafana.md).
- **Lambda:** instead of email, lab-alerts can trigger a Lambda function that posts the alarm to Slack or starts lab-RestartNginx (which still waits for approval). See the [Lambda guide](../07-serverless/01-lambda.md).
- **EventBridge:** a rule on "CloudWatch Alarm State Change" for lab-site-degraded can start the runbook automatically. Keep the approval step in it.

## Part C: Costs, clean-up and troubleshooting

### 15. What this costs

No prices are quoted here; check the AWS pricing pages with Asia Pacific (Mumbai) selected before you leave anything running.

- **Anomaly detection alarms** cost more than a static alarm, and the composite alarm is billed too. They count against the free 10 alarm metrics.
- **Log anomaly detection and Logs Insights** are charged on the log data they process. Keep 14-day retention and short query ranges.
- **CloudWatch investigations:** check the CloudWatch pricing page for how investigations are counted and charged.
- **Systems Manager Automation** steps can be charged once you pass the free allowance; check the Systems Manager pricing page.
- **AWS Ops Agent** is billed per second of agent work. Delete the Agent Space after practice.
- **The AWS MCP Server** has no charge of its own; you pay for what the calls use.

Set a budget alert in Billing and Cost Management before you try Step 11.

### 16. Clean up after practice

1. **Alarms:** CloudWatch, Alarms, delete lab-site-degraded first (a composite alarm must go before its children), then lab-alb-latency-anomaly and lab-alb-requests-anomaly. Add the lab-alerts notification back to lab-alb-target-5xx if you keep it.
2. **Log anomaly detectors:** Logs, Log Anomalies, select each detector, **Delete**.
3. **Investigations:** CloudWatch, investigation group settings, delete the group if you won't use it again.
4. **Ops Agent:** delete the Agent Space lab-ops and its roles.
5. **Runbook:** Systems Manager, Documents, Owned by me, lab-RestartNginx, **Actions**, **Delete**.
6. **SNS:** delete the topic AutomationLabApproval.
7. **IAM:** delete lab-ai-agent-role and lab-automation-role, and remove the lab-agent profile from ~/.aws/config.
8. **GitHub:** revoke the agent's token in your GitHub settings under Developer settings, Personal access tokens.

### 17. Troubleshooting

| What you see | Usual cause and fix |
| --- | --- |
| Anomaly alarm stays in Insufficient data | The model needs data first. Keep the traffic loop running; TargetResponseTime sends nothing when there are no requests. |
| Anomaly alarm fires all the time | The band is too narrow or the model learned from too little data. Raise the threshold from 2 to 3, use 3 out of 3 datapoints, or exclude test periods with Edit model. |
| Anomaly alarm never fires during a real problem | The problem became "normal" in training, or the band is too wide. Exclude bad periods from the model and keep a static alarm (lab-alb-target-5xx) beside it. |
| Log Anomalies page is empty | Wait 15 minutes after creating the detector, and make sure new lines are arriving in /lab/nginx/access (aws logs tail). |
| Generate query button is missing | Check that the console is on Asia Pacific (Mumbai) and that your user has permission for CloudWatch Logs query generation; with AdministratorAccess it is allowed. |
| Composite alarm never changes | An alarm name in the rule is misspelled. Names are case-sensitive and must exist in the same Region. |
| Investigate button missing or investigation fails to start | No investigation group yet, or its role lacks permissions. Create the group with the recommended role, or check that AIOpsAssistantPolicy is attached. |
| Runbook fails at diagnose: InvalidInstanceId | app-private isn't a managed node. Check Fleet Manager in Systems Manager; see the Session Manager guide's troubleshooting. |
| Runbook fails at diagnose: not authorized to perform ssm:SendCommand | lab-automation-policy is missing, or the AutomationAssumeRole default has the wrong account ID. |
| No approval email | The topic name doesn't start with Automation, the subscription isn't confirmed, or lab-automation-role can't publish to the topic. |
| Approve/Deny is greyed out | You are signed in as someone not in Approvers. Approvers takes an IAM user or role ARN; an assumed-role session needs the role ARN in the list. |
| Runbook fails at verify | Nginx restarted but /health doesn't answer on localhost. Check the server block from the Nginx and load balancer guides. |
| aws --profile lab-agent: AccessDenied on AssumeRole | MFA not used (mfa_serial missing or wrong), or the trust policy names another user ARN. |
| The agent can do something it shouldn't | Check the role's policies in IAM. Run the Step 9 tests again. Look for another credential on your laptop: unset AWS_ACCESS_KEY_ID and check aws sts get-caller-identity. |
| Ops Agent findings miss the cause | Its role can't read that service, or the data isn't collected. Add the service to its policy template, or send the missing logs to CloudWatch. |
| Agent's pull request can merge without you | The ruleset isn't active or doesn't target the default branch, or the token belongs to an admin who can bypass rules. Check Rules, Rulesets, and the bypass list. |

### 18. Related guides

- [CloudWatch monitoring on AWS](../03-storage-databases-monitoring/07-cloudwatch.md): the agent, log groups, lab-alerts and the alarms used here.
- [Prometheus and Grafana](../08-observability-reliability/01-prometheus-and-grafana.md): metrics and alerting outside CloudWatch.
- [Lambda](../07-serverless/01-lambda.md): functions that react to alarms.
- [CI/CD](../06-cicd-gitops/01-github-actions.md): the pipeline that agent pull requests go through.
- [Session Manager](../02-website-on-ec2/02-session-manager.md): reaching app-private and the managed node setup the runbook needs.
- [Nginx on AWS](../02-website-on-ec2/01-nginx-public-and-private.md): log format, /health and the config the runbook tests.

### 19. Quick reference

```bash
# anomaly alarm and composite alarm
aws cloudwatch describe-alarms --region ap-south-1 --query "MetricAlarms[].[AlarmName,StateValue]" --output table
aws cloudwatch describe-alarms --region ap-south-1 --alarm-types CompositeAlarm --output table
aws cloudwatch set-alarm-state --alarm-name lab-alb-target-5xx --state-value ALARM --state-reason test --region ap-south-1

# log anomalies
aws logs list-log-anomaly-detectors --region ap-south-1
aws logs list-anomalies --region ap-south-1

# runbook
aws ssm start-automation-execution --document-name lab-RestartNginx --parameters InstanceId=i-0123456789abcdef0,Reason="nginx down" --region ap-south-1
aws ssm describe-automation-executions --region ap-south-1 --max-results 5
aws ssm send-automation-signal --automation-execution-id EXECUTION-ID --signal-type Approve --region ap-south-1

# agent identity and audit
aws sts get-caller-identity --profile lab-agent
aws cloudtrail lookup-events --lookup-attributes AttributeKey=Username,AttributeValue=ai-agent --region ap-south-1 --max-results 20
```

Order to remember: collect good telemetry, add anomaly alarms, group them into one composite alarm, let AI investigate, then let agents read and propose while every change waits for a human.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: MLOps on AWS](01-mlops.md) · [Phase index](README.md)

<!-- /github-only -->
