<!-- github-only -->

[Home](../../README.md) / [Phase 3: Storage, databases and monitoring](README.md) / CloudWatch monitoring

[← Previous: AWS Backup and snapshots](06-aws-backup-and-snapshots.md) · [Phase index](README.md) · [Next: AWS IAM in depth →](../04-iam-and-iac/01-iam-in-depth.md)

<!-- /github-only -->

# CloudWatch monitoring

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/cloudwatch/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/cloudwatch/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 7 of 7** in Phase 3: Storage, databases and monitoring\
> **Know first:** The load balancer guide.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. What each part of CloudWatch does](#1-what-each-part-of-cloudwatch-does)
  - [2. Before you start](#2-before-you-start)
- [Part A: Metrics](#part-a-metrics)
  - [Step 1. Look at the EC2 metrics you already have](#step-1-look-at-the-ec2-metrics-you-already-have)
  - [Step 2. Give the servers permission to send data](#step-2-give-the-servers-permission-to-send-data)
  - [Step 3. Install the CloudWatch agent](#step-3-install-the-cloudwatch-agent)
  - [Step 4. Write the agent configuration](#step-4-write-the-agent-configuration)
  - [Step 5. Start the agent and check it](#step-5-start-the-agent-and-check-it)
  - [Step 6. See memory and disk in the console](#step-6-see-memory-and-disk-in-the-console)
- [Part B: Logs](#part-b-logs)
  - [Step 7. Check that the logs arrive](#step-7-check-that-the-logs-arrive)
  - [Step 8. Search the logs with Logs Insights](#step-8-search-the-logs-with-logs-insights)
  - [Step 9. Turn 5xx log lines into a metric](#step-9-turn-5xx-log-lines-into-a-metric)
  - [Step 10. Set log retention](#step-10-set-log-retention)
- [Part C: Alarms and email notifications](#part-c-alarms-and-email-notifications)
  - [Step 11. Create an SNS topic for alarm emails](#step-11-create-an-sns-topic-for-alarm-emails)
  - [Step 12. Alarm on high CPU](#step-12-alarm-on-high-cpu)
  - [Step 13. Alarm on failed status checks, with automatic recovery](#step-13-alarm-on-failed-status-checks-with-automatic-recovery)
  - [Step 14. Alarms on memory, disk and Nginx 5xx](#step-14-alarms-on-memory-disk-and-nginx-5xx)
  - [Step 15. Alarms on the load balancer](#step-15-alarms-on-the-load-balancer)
  - [Step 16. Test an alarm](#step-16-test-an-alarm)
- [Part D: Dashboards and EventBridge](#part-d-dashboards-and-eventbridge)
  - [Step 17. Build a dashboard for the lab](#step-17-build-a-dashboard-for-the-lab)
  - [Step 18. EventBridge: email when a server stops](#step-18-eventbridge-email-when-a-server-stops)
- [Part E: Costs, clean-up and troubleshooting](#part-e-costs-clean-up-and-troubleshooting)
  - [19. What this costs](#19-what-this-costs)
  - [20. Clean up after practice](#20-clean-up-after-practice)
  - [21. Troubleshooting](#21-troubleshooting)
  - [22. Related guides](#22-related-guides)
  - [23. Quick reference](#23-quick-reference)

<!-- /github-only -->

This guide sets up Amazon CloudWatch for the lab you already built: metrics, memory and disk numbers from the CloudWatch agent, Nginx and system logs, log searches, alarms that email you, a dashboard and a first EventBridge rule. It uses the same names as your other AWS guides, so every step matches your console.

- **Region:** ap-south-1 (Mumbai)
- **VPC:** lab-vpc, 10.0.0.0/16
- **Public server:** web-public in public-subnet-1a, security group public-web-sg
- **Private server:** app-private in private-subnet-1a, private IP 10.0.2.15 in the examples, security group private-app-sg
- **Instance role:** EC2-SSM-Role (already on both servers for Session Manager)
- **Load balancer:** lab-alb with target group web-tg, from the load balancer guide
- **Web server:** Nginx, logs in /var/log/nginx/

Replace these with your own values wherever they differ. Commands are given for Ubuntu 24.04 and Amazon Linux 2023. Keep the console on Asia Pacific (Mumbai) for every step: CloudWatch metrics, alarms and logs belong to one region.

### 1. What each part of CloudWatch does

| Part | What it does | Used in this guide for |
| --- | --- | --- |
| **Metrics** | Numbers over time, such as CPU percent or request count | CPU, network, status checks, memory, disk, ALB errors |
| **CloudWatch agent** | A program on the server that sends what AWS can't see from outside | Memory and disk use, Nginx and system log files |
| **Logs** | Stores log lines in log groups, one log stream per server | Nginx access and error logs, syslog, auth.log |
| **Logs Insights** | A query language to search and count log lines | Top pages, 5xx errors, failed SSH logins |
| **Alarms** | Watch one metric and act when it crosses a line | Email on high CPU, failed checks, full disk, ALB 5xx |
| **SNS** | Sends the alarm's message to email, SMS or other targets | Email to you |
| **Dashboards** | One page of graphs you choose | The lab at a glance |
| **EventBridge** | Reacts to events, such as a server stopping | Email when an EC2 server stops or is terminated |

### 2. Before you start

1. Both servers are running and show all status checks passed.
2. Both have the instance profile EC2-SSM-Role attached (EC2, select the server, **Security** tab, **IAM Role**).
3. Nginx is installed and serving on web-public (and on app-private if you followed Part B of the Nginx guide).
4. The private server can reach the internet through lab-nat. The agent needs that path, or VPC endpoints, to send data (see the troubleshooting table).
5. Optional: lab-alb and web-tg exist, for Step 15.
6. An email address you can open now, for the alarm subscription.

## Part A: Metrics

### Step 1. Look at the EC2 metrics you already have

EC2 sends some metrics to CloudWatch for free, with no setup. These are seen from outside the server, by the hypervisor.

1. Open **CloudWatch**, then **Metrics**, **All metrics**.
2. Click **EC2**, then **Per-Instance Metrics**.
3. Type the instance ID of web-public in the search box (copy it from the EC2 console).
4. Tick **CPUUtilization**. The graph appears at the top.
5. Open the **Graphed metrics** tab and set **Statistic** to Average and **Period** to 5 minutes.

Faster view: EC2 console, select the server, **Monitoring** tab.

| Metric (namespace AWS/EC2) | What it means |
| --- | --- |
| **CPUUtilization** | Percent of CPU in use |
| **NetworkIn / NetworkOut** | Bytes in and out |
| **EBSReadBytes / EBSWriteBytes** | Disk reads and writes (not how full the disk is) |
| **StatusCheckFailed_System** | 1 when AWS's host or network has a problem |
| **StatusCheckFailed_Instance** | 1 when your OS has a problem (full disk, kernel panic, network config) |
| **CPUCreditBalance** | On t2, t3 and t4g servers: credits left for bursting |

**Basic and detailed monitoring.** By default EC2 sends a data point every 5 minutes (basic monitoring). Detailed monitoring sends one every minute and is charged as custom metrics, so leave it off in the lab. To change it: EC2, select the server, **Actions**, **Monitor and troubleshoot**, **Manage detailed monitoring**.

**What is missing:** memory use and how full the disk is. AWS can't see inside the server's operating system, so those need the CloudWatch agent (Steps 2 to 6).

### Step 2. Give the servers permission to send data

The agent signs its requests with the instance role, so add one AWS managed policy to EC2-SSM-Role. Both servers use that role, so both get the permission at once.

1. Open **IAM**, **Roles**, click **EC2-SSM-Role**.
2. **Permissions** tab, **Add permissions**, **Attach policies**.
3. Search for **CloudWatchAgentServerPolicy**, tick it, click **Add permissions**.
4. Check that the role now lists AmazonSSMManagedInstanceCore and CloudWatchAgentServerPolicy.

No restart is needed. The servers pick up the new permission within a few minutes.

### Step 3. Install the CloudWatch agent

Connect to each server with SSH or Session Manager and run the commands for its OS. On app-private the download goes out through the NAT gateway.

**Ubuntu 24.04 (x86_64):**

```bash
cd /tmp
wget https://amazoncloudwatch-agent.s3.amazonaws.com/ubuntu/amd64/latest/amazon-cloudwatch-agent.deb
sudo dpkg -i -E ./amazon-cloudwatch-agent.deb
```

On a Graviton (arm64) server, use ubuntu/arm64 in the address instead of ubuntu/amd64.

**Amazon Linux 2023:**

```bash
sudo dnf install -y amazon-cloudwatch-agent
```

**Both servers at once, with Systems Manager:** this skips logging in.

1. Open **Systems Manager**, **Run Command**, **Run command**.
2. Search for and select the document **AWS-ConfigureAWSPackage**.
3. **Action:** Install. **Name:** AmazonCloudWatchAgent. Leave **Version** empty for the latest.
4. **Target selection:** Choose instances manually, tick web-public and app-private.
5. Untick **Enable an S3 bucket** under Output options, then click **Run**. Wait until both show **Success**.

The agent is installed in /opt/aws/amazon-cloudwatch-agent/. Check it with:

```bash
ls /opt/aws/amazon-cloudwatch-agent/bin/
```

### Step 4. Write the agent configuration

The configuration is one JSON file. It says which metrics to collect and which log files to send. Create it on each server:

```bash
sudo nano /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json
```

Paste this. It is written for Ubuntu; the changes for Amazon Linux are below it.

```json
{
  "agent": {
    "metrics_collection_interval": 60,
    "run_as_user": "root",
    "omit_hostname": true
  },
  "metrics": {
    "namespace": "CWAgent",
    "append_dimensions": {
      "InstanceId": "${aws:InstanceId}"
    },
    "metrics_collected": {
      "mem": {
        "measurement": ["mem_used_percent"]
      },
      "disk": {
        "measurement": ["used_percent"],
        "resources": ["/"],
        "drop_device": true
      }
    }
  },
  "logs": {
    "logs_collected": {
      "files": {
        "collect_list": [
          {
            "file_path": "/var/log/nginx/access.log",
            "log_group_name": "/lab/nginx/access",
            "log_stream_name": "{instance_id}",
            "retention_in_days": 14
          },
          {
            "file_path": "/var/log/nginx/error.log",
            "log_group_name": "/lab/nginx/error",
            "log_stream_name": "{instance_id}",
            "retention_in_days": 14
          },
          {
            "file_path": "/var/log/syslog",
            "log_group_name": "/lab/system/syslog",
            "log_stream_name": "{instance_id}",
            "retention_in_days": 14
          },
          {
            "file_path": "/var/log/auth.log",
            "log_group_name": "/lab/system/auth",
            "log_stream_name": "{instance_id}",
            "retention_in_days": 14
          }
        ]
      }
    }
  }
}
```

What the parts mean:

- **metrics_collection_interval 60:** one data point a minute for memory and disk.
- **run_as_user root:** lets the agent read Nginx and system logs, which normal users can't open. For a tighter setup, keep the default user cwagent and add it to the adm group with sudo usermod -aG adm cwagent.
- **append_dimensions InstanceId:** labels each metric with the server's instance ID, so you can tell web-public and app-private apart.
- **disk resources /:** only the root disk. drop_device keeps the device name out of the labels, so the metric stays the same if the device name changes.
- **log_group_name:** the log group is created on first use. **{instance_id}** makes one stream per server inside each group.
- **retention_in_days 14:** CloudWatch deletes log lines older than 14 days. Without it, logs are kept forever and the storage keeps growing.

**Amazon Linux 2023:** there is no /var/log/syslog or /var/log/auth.log, because system logs live in the journal. Remove those two entries, or install rsyslog (sudo dnf install -y rsyslog, then sudo systemctl enable --now rsyslog) and use /var/log/messages and /var/log/secure instead.

Check that the file is valid JSON before you start the agent:

```bash
python3 -m json.tool /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json > /dev/null && echo OK
```

Prefer questions to JSON? The agent has a wizard that writes the same kind of file: sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-config-wizard

### Step 5. Start the agent and check it

```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
  -a fetch-config -m ec2 -s \
  -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json
```

-a fetch-config loads the file, -m ec2 says it runs on EC2, and -s starts (or restarts) the agent. Run the same command after every change to the file.

Check it:

```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status
systemctl status amazon-cloudwatch-agent --no-pager
sudo tail -n 50 /opt/aws/amazon-cloudwatch-agent/logs/amazon-cloudwatch-agent.log
```

The status should show "status": "running". In the log, look for lines with E! (error) or W! (warning). An AccessDenied error means Step 2 is missing or hasn't reached the server yet.

The agent starts by itself after a reboot. Repeat Steps 4 and 5 on app-private.

### Step 6. See memory and disk in the console

1. **CloudWatch**, **Metrics**, **All metrics**. Wait 2 to 5 minutes after starting the agent.
2. Under **Custom namespaces**, click **CWAgent**.
3. Click **InstanceId** and tick **mem_used_percent** for both servers.
4. Go back to CWAgent, click **InstanceId, fstype, path** and tick **disk_used_percent**.

Test it: on web-public run free -m and df -h /. The percentages in the console should be close to what these commands show.

## Part B: Logs

### Step 7. Check that the logs arrive

1. Open your site in a browser a few times, so the access log gets new lines.
2. **CloudWatch**, **Logs**, **Log groups**.
3. You should see /lab/nginx/access, /lab/nginx/error, /lab/system/syslog and /lab/system/auth, each with **Retention** set to 2 weeks.
4. Click /lab/nginx/access, then the stream named after web-public's instance ID. The newest lines are at the bottom.

Follow a log live from your laptop with the AWS CLI:

```bash
aws logs tail /lab/nginx/access --follow --region ap-south-1
aws logs tail /lab/nginx/error --since 1h --region ap-south-1
```

The agent only sends lines written after it started. Older lines in the files are not sent.

### Step 8. Search the logs with Logs Insights

1. **CloudWatch**, **Logs**, **Logs Insights**.
2. **Select log groups:** /lab/nginx/access.
3. Set the time range at the top right, for example 1h.
4. Paste a query below and click **Run query**.

Each query scans the log data in the time range, and scanned data is charged after the free allowance, so pick short time ranges.

**Newest 50 requests:**

```
fields @timestamp, @message
| sort @timestamp desc
| limit 50
```

**Split Nginx's default access log line into fields, then count by status code:**

```
parse @message '* - * [*] "* * *" * * "*" "*"' as ip, user, time, method, path, protocol, status, bytes, referrer, agent
| stats count(*) as requests by status
| sort requests desc
```

**Most requested pages:**

```
parse @message '* - * [*] "* * *" * * "*" "*"' as ip, user, time, method, path, protocol, status, bytes, referrer, agent
| stats count(*) as hits by path
| sort hits desc
| limit 20
```

**Server errors (5xx), newest first:**

```
parse @message '* - * [*] "* * *" * * "*" "*"' as ip, user, time, method, path, protocol, status, bytes, referrer, agent
| filter status like /^5/
| sort @timestamp desc
| limit 50
```

**Requests per 5 minutes (shows a graph on the Visualization tab):**

```
stats count(*) as requests by bin(5m)
```

**Failed SSH logins** (select /lab/system/auth instead):

```
fields @timestamp, @message
| filter @message like /Failed password|Invalid user/
| sort @timestamp desc
| limit 50
```

**Nginx errors** (select /lab/nginx/error):

```
fields @timestamp, @message
| filter @message like /error|crit|emerg/
| sort @timestamp desc
| limit 50
```

Click **Save** above a query to keep it in the Queries list for next time.

If your requests come through lab-alb, the first field in the access log is the load balancer's private IP, not the visitor's. Add the real IP lines from the Nginx guide (set_real_ip_from 10.0.0.0/16 and real_ip_header X-Forwarded-For) to log the visitor's address.

### Step 9. Turn 5xx log lines into a metric

A metric filter counts matching log lines and publishes the count as a metric, so you can put an alarm on it (Step 14).

1. **CloudWatch**, **Logs**, **Log groups**, tick /lab/nginx/access.
2. **Actions**, **Create metric filter**.
3. **Filter pattern:** paste the pattern below.
4. Under **Test pattern**, pick a log stream and click **Test pattern** to see which lines match. Click **Next**.
5. **Filter name:** nginx-5xx. **Metric namespace:** Lab/Nginx. **Metric name:** Nginx5xxCount. **Metric value:** 1. **Default value:** 0. **Unit:** Count.
6. Click **Next**, then **Create metric filter**.

```
[ip, ident, user, timestamp, request, status_code=5*, bytes, referrer, agent]
```

The pattern splits the line on spaces, treating text in \[ \] and " " as one field, and matches lines whose sixth field (the status code) starts with 5. The metric only counts lines that arrive after the filter is created.

### Step 10. Set log retention

The agent config already sets 14 days on the four log groups. For any other log group:

1. **CloudWatch**, **Logs**, **Log groups**.
2. Look at the **Retention** column. "Never expire" means the logs are kept and stored forever.
3. Tick the group, **Actions**, **Edit retention setting(s)**, pick a value such as 2 weeks, **Save**.

With the CLI:

```bash
aws logs put-retention-policy --log-group-name /lab/nginx/access --retention-in-days 14 --region ap-south-1
aws logs describe-log-groups --region ap-south-1 --query "logGroups[].[logGroupName,retentionInDays]" --output table
```

Other AWS services create their own log groups, for example /aws/lambda/... or the Session Manager session logs. Check them too.

## Part C: Alarms and email notifications

### Step 11. Create an SNS topic for alarm emails

1. Open **Simple Notification Service** (SNS), **Topics**, **Create topic**.
2. **Type:** Standard. **Name:** lab-alerts. Click **Create topic**.
3. On the topic page, **Create subscription**.
4. **Protocol:** Email. **Endpoint:** your email address. Click **Create subscription**.
5. Open the email from AWS Notifications and click **Confirm subscription**.
6. Back on the topic, the subscription's **Status** should read Confirmed. Click **Publish message** and send a test to check that it reaches you.

Every alarm below sends to lab-alerts. An unconfirmed subscription gets nothing, so check this first if no alarm email arrives.

### Step 12. Alarm on high CPU

1. **CloudWatch**, **Alarms**, **All alarms**, **Create alarm**.
2. Click **Select metric**, then **EC2**, **Per-Instance Metrics**. Search for web-public's instance ID, tick **CPUUtilization**, click **Select metric**.
3. **Statistic:** Average. **Period:** 5 minutes.
4. **Threshold type:** Static. **Whenever CPUUtilization is:** Greater than **80**.
5. Open **Additional configuration**. **Datapoints to alarm:** 2 out of 2. **Missing data treatment:** Treat missing data as missing. Click **Next**.
6. **Notification:** Alarm state trigger **In alarm**, **Select an existing SNS topic**, lab-alerts.
7. Click **Add notification**, choose **OK** and lab-alerts again, so you also get an email when it recovers. Click **Next**.
8. **Alarm name:** web-public-cpu-high. Click **Next**, then **Create alarm**.

2 out of 2 periods of 5 minutes means the CPU must stay above 80 percent for 10 minutes. A short spike doesn't wake you up. Repeat for app-private if you want it watched too.

An alarm has three states: **OK**, **In alarm**, and **Insufficient data** (no data yet, normal for the first minutes).

### Step 13. Alarm on failed status checks, with automatic recovery

**System check (AWS's side):** recover the server onto healthy hardware.

1. **Create alarm**, **Select metric**, **EC2**, **Per-Instance Metrics**, web-public's ID, tick **StatusCheckFailed_System**, **Select metric**.
2. **Statistic:** Maximum. **Period:** 1 minute.
3. **Static**, **Greater/Equal** than **1**. **Datapoints to alarm:** 2 out of 2. Click **Next**.
4. **Notification:** In alarm, lab-alerts.
5. Under **EC2 action**, click **Add EC2 action**, **In alarm**, choose **Recover this instance**. Click **Next**.
6. **Alarm name:** web-public-system-check. **Create alarm**.

**Instance check (your OS):** the same steps with **StatusCheckFailed_Instance**, and the EC2 action **Reboot this instance**. Name it web-public-instance-check.

Recover keeps the instance ID, private IP, Elastic IP and EBS data. It works on most current instance types with EBS storage.

### Step 14. Alarms on memory, disk and Nginx 5xx

These use the metrics from Part A and Step 9. The steps are the same as Step 12, with these values:

| Alarm name | Metric | Statistic and period | Condition |
| --- | --- | --- | --- |
| web-public-memory-high | CWAgent, InstanceId, mem_used_percent | Average, 5 minutes | Greater than 85, 2 out of 2 |
| web-public-disk-high | CWAgent, InstanceId, fstype, path (path /), disk_used_percent | Maximum, 5 minutes | Greater than 80, 1 out of 1 |
| nginx-5xx-high | Lab/Nginx, Metrics with no dimensions, Nginx5xxCount | Sum, 5 minutes | Greater/Equal 5, 1 out of 1 |

For nginx-5xx-high set **Missing data treatment** to **Treat missing data as good (not breaching)**, because a quiet site sends no lines.

### Step 15. Alarms on the load balancer

The ALB sends its own metrics in the AWS/ApplicationELB namespace, with no agent. Three alarms cover most problems:

| Alarm name | Metric | Statistic and period | Condition | What it catches |
| --- | --- | --- | --- | --- |
| lab-alb-target-5xx | ApplicationELB, Per AppELB Metrics, lab-alb, HTTPCode_Target_5XX_Count | Sum, 5 minutes | Greater/Equal 10, 1 out of 1 | Your app (Nginx, PHP, Node) returns errors |
| lab-alb-elb-5xx | ApplicationELB, Per AppELB Metrics, lab-alb, HTTPCode_ELB_5XX_Count | Sum, 5 minutes | Greater/Equal 10, 1 out of 1 | The ALB itself returns 502, 503 or 504, often because no target is healthy |
| web-tg-unhealthy | ApplicationELB, Per AppELB, per TG Metrics, web-tg, UnHealthyHostCount | Maximum, 1 minute | Greater/Equal 1, 3 out of 3 | A server fails its /health check |

Set **Missing data treatment** to **Treat missing data as good (not breaching)** on the two 5xx alarms. The ALB sends nothing when there are no errors.

### Step 16. Test an alarm

**Quick test without load:** force the alarm state from your laptop. An email should arrive within a minute, and the alarm goes back to its real state at the next check.

```bash
aws cloudwatch set-alarm-state --alarm-name web-public-cpu-high \
  --state-value ALARM --state-reason "Testing the email" --region ap-south-1
```

**Real test with load:** run this on web-public, then watch the alarm turn red after about 10 minutes.

```bash
sudo apt install -y stress-ng            # Amazon Linux: sudo dnf install -y stress-ng
stress-ng --cpu 0 --timeout 15m          # 0 means every CPU
```

Press Ctrl+C to stop early. On a t3 server a long stress test uses CPU credits, so keep it short.

List your alarms and their states:

```bash
aws cloudwatch describe-alarms --region ap-south-1 \
  --query "MetricAlarms[].[AlarmName,StateValue]" --output table
```

## Part D: Dashboards and EventBridge

### Step 17. Build a dashboard for the lab

1. **CloudWatch**, **Dashboards**, **Create dashboard**. **Name:** lab-dashboard.
2. Choose **Line**, **Next** (Metrics). Pick EC2, Per-Instance Metrics, tick CPUUtilization for both servers, **Create widget**.
3. **Add widget** (the + button), **Line**, CWAgent, InstanceId, tick mem_used_percent for both servers, **Create widget**.
4. **Add widget**, **Number**, CWAgent, InstanceId, fstype, path, tick disk_used_percent, **Create widget**.
5. **Add widget**, **Line**, ApplicationELB, Per AppELB Metrics, tick RequestCount, HTTPCode_Target_5XX_Count and TargetResponseTime for lab-alb, **Create widget**.
6. **Add widget**, **Alarm status**, tick all your alarms, **Create widget**.
7. **Add widget**, **Logs table**, select /lab/nginx/error, keep the default query, **Create widget**.
8. Drag the widgets into place, set the time range at the top (for example 3h), and click **Save**.

Shortcut: **CloudWatch**, **Dashboards**, **Automatic dashboards**, **EC2** shows AWS's ready-made view of all your servers, with nothing to build.

### Step 18. EventBridge: email when a server stops

EventBridge reacts to events instead of watching numbers. AWS services send events by themselves, such as "this EC2 instance changed state". A rule matches some events and sends them to a target.

1. Open **Amazon EventBridge**, **Rules** (under Buses), **Create rule**.
2. **Name:** ec2-stopped-alert. **Event bus:** default. **Rule type:** Rule with an event pattern. Click **Next**.
3. **Event source:** AWS events or EventBridge partner events.
4. **Creation method:** Custom pattern (JSON editor). Paste the pattern below. Click **Next**.
5. **Target types:** AWS service. **Select a target:** SNS topic. **Topic:** lab-alerts. Click **Next** twice.
6. Click **Create rule**.

```json
{
  "source": ["aws.ec2"],
  "detail-type": ["EC2 Instance State-change Notification"],
  "detail": {
    "state": ["stopped", "terminated"]
  }
}
```

Test it: stop app-private from the EC2 console. An email with the event's JSON arrives within a minute or two. Start the server again afterwards.

Other events worth a rule later: "AWS Health Event" (planned AWS maintenance on your servers), and "Object Created" from S3. EventBridge can also run on a schedule, like cron, to start a Lambda function or a Systems Manager command.

## Part E: Costs, clean-up and troubleshooting

### 19. What this costs

Checked on the AWS CloudWatch pricing page on 15 December 2026. The CloudWatch free tier covers each month:

- 10 metrics, shared between custom metrics (such as the agent's) and EC2 detailed monitoring. The free EC2 metrics from Step 1 don't count.
- 10 alarm metrics (standard resolution alarms).
- 3 custom dashboards, each with up to 50 metrics.
- 5 GB of log data, shared between ingestion, archive storage and data scanned by Logs Insights.
- 1 million API requests (some read calls excluded).

Beyond that, the page's US East examples showed 0.30 USD per custom metric per month (first tier) and 0.10 USD per alarm metric per month. The page didn't show Mumbai prices; pick Asia Pacific (Mumbai) on the pricing page for those, and for log prices.

How this guide fits the free tier:

- **Custom metrics:** memory and disk for two servers plus Nginx5xxCount make 5. Adding more disks, more agent measurements or detailed monitoring raises the count.
- **Alarms:** Steps 12 to 15 make about 9 for web-public plus the ALB. Copying them all for app-private goes past 10.
- **Logs:** a lab site sends little. Keep 14-day retention, and use short time ranges in Logs Insights.

Check what you actually pay in **Billing and Cost Management**, **Bills**, under CloudWatch, and set a budget alert there.

### 20. Clean up after practice

1. **Alarms:** CloudWatch, Alarms, tick them, **Actions**, **Delete**.
2. **Dashboard:** CloudWatch, Dashboards, tick lab-dashboard, **Delete**.
3. **Metric filter:** Log groups, /lab/nginx/access, **Metric filters** tab, tick nginx-5xx, **Delete**.
4. **Log groups:** tick the four /lab/... groups, **Actions**, **Delete log group(s)**.
5. **EventBridge rule:** EventBridge, Rules, tick ec2-stopped-alert, **Delete**.
6. **SNS:** SNS, Topics, tick lab-alerts, **Delete** (this removes its subscription too).
7. **Agent:** on each server, stop it so it doesn't recreate the log groups:

```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a stop
sudo apt remove -y amazon-cloudwatch-agent     # optional; Amazon Linux: sudo dnf remove -y amazon-cloudwatch-agent
```

Metrics can't be deleted. Custom metrics stop costing once nothing sends new data, and they disappear from the console after 15 months.

### 21. Troubleshooting

Commands to run first, on the server:

```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status
sudo tail -n 100 /opt/aws/amazon-cloudwatch-agent/logs/amazon-cloudwatch-agent.log
sudo cat /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json
curl -s http://169.254.169.254/latest/meta-data/iam/info -H "X-aws-ec2-metadata-token: $(curl -s -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')"
```

The last command shows which instance role the server has. It should name EC2-SSM-Role.

| What you see | Usual cause and fix |
| --- | --- |
| No CWAgent namespace in Metrics | Wait 5 minutes. Then check the agent status and its log. Make sure the console is on Asia Pacific (Mumbai). |
| Agent log: AccessDenied or not authorized | CloudWatchAgentServerPolicy is missing from EC2-SSM-Role, or the server has no role. Fix Step 2 and restart the agent. |
| Agent log: timeout or no such host, on app-private only | The private server can't reach CloudWatch. Check the route 0.0.0.0/0 to lab-nat on private-rt. Without a NAT, create VPC interface endpoints for monitoring and logs (com.amazonaws.ap-south-1.monitoring and com.amazonaws.ap-south-1.logs) in the private subnet. |
| Agent won't start, config error | The JSON is broken. Run python3 -m json.tool on the file to find the line. |
| Metrics arrive, logs don't | Wrong file path, the agent can't read the file (use run_as_user root, or add cwagent to adm), or no new lines were written since the agent started. |
| Log group exists but is empty | Nginx writes to another file (check access_log in your server block, for example /var/log/nginx/mysite.access.log) and update file_path. |
| Logs Insights parse gives empty fields | Your access log format isn't Nginx's default combined format. Change the parse pattern to match one real line. |
| Alarm stays in Insufficient data | No data for that metric and dimensions yet, the period is shorter than the data interval (basic EC2 metrics come every 5 minutes), or the metric has wrong dimensions. |
| Alarm went red but no email | The SNS subscription is still Pending confirmation, the email is in spam, or the alarm's action points at another topic. |
| EventBridge rule matches but no email | The topic's access policy must allow events.amazonaws.com to publish. The console adds this when you pick the topic as a target; if you made the topic with a custom policy, add an SNS:Publish statement for that service. |
| Disk alarm never changes | The alarm uses a different path or fstype than the metric. Pick the metric from the console list instead of typing it. |
| Bill shows CloudWatch charges | More than 10 custom metrics or alarms, detailed monitoring turned on, or logs with Never expire retention. Check the list in section 19. |

### 22. Related guides

These topics have their own guides:

- **Nginx on AWS:** server blocks, log file locations, real visitor IP behind a proxy.
- **Load balancer:** lab-alb, web-tg and the /health check used by the alarms in Step 15.
- **Session Manager:** connecting without SSH, and Run Command used in Step 3.
- **Linux commands for AWS servers:** free, df, tail, journalctl and systemctl.
- **SSL and Route 53:** HTTPS on the ALB, which adds more ALB metrics to watch.

### 23. Quick reference

```bash
# agent
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -s -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a stop
sudo tail -f /opt/aws/amazon-cloudwatch-agent/logs/amazon-cloudwatch-agent.log

# logs, from your laptop
aws logs tail /lab/nginx/access --follow --region ap-south-1
aws logs describe-log-groups --region ap-south-1 --output table
aws logs put-retention-policy --log-group-name /lab/nginx/access --retention-in-days 14 --region ap-south-1

# metrics and alarms
aws cloudwatch list-metrics --namespace CWAgent --region ap-south-1
aws cloudwatch describe-alarms --state-value ALARM --region ap-south-1
aws cloudwatch set-alarm-state --alarm-name web-public-cpu-high --state-value ALARM --state-reason test --region ap-south-1
```

Order to remember: role permission, install the agent, write the config, start and check it, see the metrics and logs, then SNS topic, alarms, dashboard and EventBridge. Set log retention the day you create a log group.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/cloudwatch/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/cloudwatch/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: AWS Backup and snapshots](06-aws-backup-and-snapshots.md) · [Phase index](README.md) · [Next: AWS IAM in depth →](../04-iam-and-iac/01-iam-in-depth.md)

<!-- /github-only -->
