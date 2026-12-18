<!-- github-only -->

[Home](../../README.md) / [Phase 1: Foundations](README.md) / Billing alerts and cost control on AWS

[← Previous: AWS console build steps: IAM to EC2](../00-start-here/02-aws-console-build-steps.md) · [Phase index](README.md) · [Next: Linux commands for AWS EC2 servers →](02-linux-commands-for-ec2.md)

<!-- /github-only -->

# Billing alerts and cost control on AWS

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/billing-alerts/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/billing-alerts/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 1 of 3** in Phase 1: Foundations\
> **Know first:** Nothing beyond having an AWS account.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Before you start](#before-you-start)
  - [Step 0: Give your IAM user access to billing](#step-0-give-your-iam-user-access-to-billing)
- [Part A: Alerts before money is spent](#part-a-alerts-before-money-is-spent)
  - [Step 1: Turn on billing alert preferences](#step-1-turn-on-billing-alert-preferences)
  - [Step 2: Create a zero-spend budget](#step-2-create-a-zero-spend-budget)
  - [Step 3: Create a monthly cost budget with three alerts](#step-3-create-a-monthly-cost-budget-with-three-alerts)
  - [Step 4 (optional): Stop the lab servers automatically at 100%](#step-4-optional-stop-the-lab-servers-automatically-at-100)
  - [Step 5: Create a CloudWatch billing alarm in us-east-1](#step-5-create-a-cloudwatch-billing-alarm-in-us-east-1)
  - [Step 6: Free Tier and credit alerts](#step-6-free-tier-and-credit-alerts)
- [Part B: See where the money goes](#part-b-see-where-the-money-goes)
  - [Step 7: Read your costs in Cost Explorer and on the Bills page](#step-7-read-your-costs-in-cost-explorer-and-on-the-bills-page)
  - [Step 8: Tag the lab and turn on cost allocation tags](#step-8-tag-the-lab-and-turn-on-cost-allocation-tags)
  - [Step 9: Turn on Cost Anomaly Detection](#step-9-turn-on-cost-anomaly-detection)
- [Part C: Cost traps in a learning lab](#part-c-cost-traps-in-a-learning-lab)
  - [Step 10: Find what is still running, in every region](#step-10-find-what-is-still-running-in-every-region)
  - [Step 11: Find leftovers in Mumbai with the AWS CLI](#step-11-find-leftovers-in-mumbai-with-the-aws-cli)
- [Part D: Clean-up habits](#part-d-clean-up-habits)
  - [Step 12: End every practice session with this clean-up](#step-12-end-every-practice-session-with-this-clean-up)
  - [Step 13: A short check each morning and each week](#step-13-a-short-check-each-morning-and-each-week)
- [Troubleshooting](#troubleshooting)
- [Quick reference](#quick-reference)
- [Related guides](#related-guides)

<!-- /github-only -->

This guide sets up warnings that reach your inbox before an AWS bill grows, shows you how to see where the money goes, and lists the things in a learning lab that keep charging after you stop using them. It is fitted to the lab in Asia Pacific (Mumbai) ap-south-1: lab-vpc with public and private subnets, lab-nat with its Elastic IP nat-eip, lab-alb, the web-public and app-private servers running Nginx, and Session Manager access through EC2-SSM-Role.

**About prices:** this guide quotes no prices, because they change and differ by region. For a current rate, open the service's own pricing page or the AWS Pricing Calculator. One cost fact is used below, from the AWS Budgets pricing page (read December 2026): watching budgets and getting their alerts costs nothing, and the first two budgets with actions each month are free.

**What you will have at the end:**

- A zero-spend budget that emails you as soon as anything is charged.
- A monthly cost budget with alerts at 50% and 80% of actual spend and at 100% of forecast spend.
- A CloudWatch billing alarm in us-east-1 as a second, independent warning.
- Free Tier or credit alerts, and Cost Anomaly Detection for sudden jumps.
- A Cost Explorer report and a Project cost allocation tag so you can see what each part of the lab costs.
- A clean-up routine that stops the lab charging between practice sessions.

## Before you start

### Step 0: Give your IAM user access to billing

By default only the root user can see billing pages. Your daily user bayazid-admin needs this turned on once.

1. Sign in as the **root user** (the account email address).
2. Click the account name at the top right, then **Account**.
3. Scroll to **IAM user and role access to Billing information**, click **Edit**.
4. Tick **Activate IAM Access**, click **Update**.
5. Sign out, and sign in again as bayazid-admin.

If the DevOps-Lab group has AdministratorAccess, nothing more is needed. If it only has the EC2 and VPC policies, attach the AWS managed policy Billing (a job function policy) to the group: **IAM**, **User groups**, DevOps-Lab, **Permissions**, **Add permissions**, **Attach policies**, search Billing, tick it, **Attach policies**. For read-only access use AWSBillingReadOnlyAccess instead.

## Part A: Alerts before money is spent

### Step 1: Turn on billing alert preferences

1. Open **Billing and Cost Management** (search "Billing" in the top search bar).
2. In the left menu, under **Preferences and Settings**, click **Billing preferences**.
3. In the **Alert preferences** box, click **Edit**.
4. Tick **Receive AWS Free Tier alerts** and enter the email address you read every day.
5. Tick **Receive CloudWatch billing alerts**. Without this, the billing alarm in Step 5 has no data.
6. Click **Update**.

### Step 2: Create a zero-spend budget

AWS describes this template as a budget that notifies you when your spending goes above the Free Tier limits, that is, as soon as you would be charged anything. On a learning account that should stay free, it is the earliest warning you can get.

1. **Billing and Cost Management**, **Budgets**, **Create budget**.
2. **Budget setup:** choose **Use a template (simplified)**.
3. **Templates:** choose **Zero spend budget**.
4. **Budget name:** lab-zero-spend.
5. **Email recipients:** your email address.
6. Click **Create budget**.

### Step 3: Create a monthly cost budget with three alerts

This is the main budget. Pick an amount you would be comfortable losing in a month; 10 USD is used here as an example.

1. **Budgets**, **Create budget**.
2. **Budget setup:**  **Customize (advanced)**. **Budget types:**  **Cost budget - Recommended**. Click **Next**.
3. **Budget name:** lab-monthly-10usd.
4. **Period:** Monthly. **Budget renewal type:** Recurring budget. **Start month:** this month.
5. **Budgeting method:** Fixed. **Enter your budgeted amount (USD):** 10.
6. **Budget scope:**  **All AWS services (Recommended)**.
7. If your account has credits, open **Advanced options** and untick **Credits** if it is shown, so the budget tracks what you use before credits are taken off. Otherwise credits hide your real usage until they run out.
8. Click **Next**.
9. Click **Add an alert threshold**. **Threshold:** 50, **% of budgeted amount**, **Trigger:** Actual. **Email recipients:** your email.
10. Click **Add an alert threshold** again. **Threshold:** 80, %, **Trigger:** Actual, same email.
11. Click **Add an alert threshold** again. **Threshold:** 100, %, **Trigger:** Forecasted, same email. This one warns you early in the month if the current rate would pass the budget by month end.
12. Click **Next**. Skip **Attach actions** for now (Step 4), click **Next**, then **Create budget**.

Budgets are checked a few times a day, not every minute, so an alert can arrive some hours after the spending. The forecast alert needs a few days of data in the month before it means much.

**The same budget with the AWS CLI** (run from your laptop or CloudShell; replace the email):

```bash
aws sts get-caller-identity --query Account --output text

cat > budget.json <<'EOF'
{"BudgetName": "lab-monthly-10usd", "BudgetLimit": {"Amount": "10", "Unit": "USD"}, "TimeUnit": "MONTHLY", "BudgetType": "COST"}
EOF

cat > notify.json <<'EOF'
[{"Notification": {"NotificationType": "ACTUAL", "ComparisonOperator": "GREATER_THAN", "Threshold": 80, "ThresholdType": "PERCENTAGE"}, "Subscribers": [{"SubscriptionType": "EMAIL", "Address": "you@example.com"}]}]
EOF

aws budgets create-budget --account-id 123456789012 --budget file://budget.json --notifications-with-subscribers file://notify.json
```

Put your own 12-digit account ID (printed by the first command) in place of 123456789012.

### Step 4 (optional): Stop the lab servers automatically at 100%

A budget action can stop EC2 or RDS instances when a threshold is reached. Stopping a server ends its compute charge, but its disk and any Elastic IP still cost money, so this slows the bill down rather than ending it.

**Create the role the action uses:**

1. **IAM**, **Roles**, **Create role**.
2. **Trusted entity type:** AWS service. **Use case:**  **Budgets**. Click **Next**.
3. Search for the AWS managed policy that AWS names for budget actions on EC2 and RDS (it starts with AWSBudgetsActions_RolePolicyForResourceAdministration), tick it, click **Next**. Check the exact name in the console.
4. **Role name:** lab-budgets-action-role, click **Create role**.

**Attach the action to the budget:**

1. **Budgets**, click lab-monthly-10usd, **Edit**, go to the **Configure alerts** page.
2. **Add an alert threshold:** 100, %, **Trigger:** Actual, your email. Click **Next**.
3. On **Attach actions**, click **Add action** for the 100% alert.
4. **Select IAM role:** lab-budgets-action-role. **Action type:**  **Automate Instances to stop for EC2 or RDS**.
5. **Service:** EC2 Instances. **Region:** Asia Pacific (Mumbai). Tick web-public and app-private.
6. **Do you want to automatically run this action:** choose **Yes** to stop them without asking, or **No** to get an email and approve it yourself.
7. Click **Next**, then **Save**.

A budget action cannot delete a NAT gateway or a load balancer. Those still need the clean-up in Part D.

### Step 5: Create a CloudWatch billing alarm in us-east-1

AWS publishes the account's estimated charges as a CloudWatch metric called EstimatedCharges, and only in US East (N. Virginia) us-east-1. It covers every region, including Mumbai. This alarm is a second warning that works independently of Budgets.

**Create an SNS topic in us-east-1** (an alarm can only notify a topic in its own region, so the lab-alerts topic in Mumbai from the CloudWatch guide can't be used here):

1. Switch the region at the top right to **US East (N. Virginia)**.
2. **Simple Notification Service**, **Topics**, **Create topic**.
3. **Type:** Standard. **Name:** billing-alerts. Click **Create topic**.
4. **Create subscription**. **Protocol:** Email. **Endpoint:** your email. Click **Create subscription**.
5. Open the email from AWS Notifications and click **Confirm subscription**. Until you do, the subscription stays **Pending confirmation** and no alarm email arrives.

**Create the alarm:**

1. Still in **US East (N. Virginia)**, open **CloudWatch**, **Alarms**, **All alarms**, **Create alarm**.
2. Click **Select metric**, **Billing**, **Total Estimated Charge**, tick the row with **Currency USD**, click **Select metric**.
3. **Statistic:** Maximum. **Period:** 6 hours.
4. **Threshold type:** Static. **Whenever EstimatedCharges is:** Greater. **than:** 5. Click **Next**.
5. **Alarm state trigger:** In alarm. **Send a notification to:** billing-alerts. Click **Next**.
6. **Alarm name:** billing-over-5usd. Click **Next**, then **Create alarm**.
7. Switch the region back to **Asia Pacific (Mumbai)**.

EstimatedCharges is the total so far this month and goes back to zero at the start of each month. You can add more alarms at other amounts, for example 10 and 20.

**The same alarm with the AWS CLI:**

```bash
aws sns create-topic --name billing-alerts --region us-east-1

aws sns subscribe --region us-east-1 --topic-arn arn:aws:sns:us-east-1:123456789012:billing-alerts --protocol email --notification-endpoint you@example.com

aws cloudwatch put-metric-alarm --region us-east-1 --alarm-name billing-over-5usd --namespace AWS/Billing --metric-name EstimatedCharges --dimensions Name=Currency,Value=USD --statistic Maximum --period 21600 --evaluation-periods 1 --threshold 5 --comparison-operator GreaterThanThreshold --alarm-actions arn:aws:sns:us-east-1:123456789012:billing-alerts
```

### Step 6: Free Tier and credit alerts

Which alerts you get depends on when the account was opened.

- **Accounts opened on or after 15 July 2025** start on the free plan: a 100 USD credit at sign-up, plus up to 100 USD more for completing activities, for 6 months or until the credits run out. No charges are made during the free plan, and AWS emails you as your credits run low and before the plan ends ([Free and paid plans](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html)). Check the Credits page for which activities earn credits. See **Billing and Cost Management**, **Credits**.
- **Older accounts** stay on the legacy Free Tier with 12-month and always-free offers. The **Receive AWS Free Tier alerts** setting from Step 1 emails you when a service gets close to its free limit.

To see usage against the limits: **Billing and Cost Management**, **Free Tier**. The table shows each offer, how much you used this month, and a forecast. Anything forecast above 100% will start costing money.

Credits are used up by the NAT gateway, public IPv4 addresses and the load balancer just like real money, so the clean-up in Part D matters even when you see no charge yet.

## Part B: See where the money goes

### Step 7: Read your costs in Cost Explorer and on the Bills page

1. **Billing and Cost Management**, **Cost Explorer**. The first time, AWS turns it on for you; data can take up to 24 hours to appear.
2. **Date range:** Month to date. **Granularity:** Daily. **Group by:** Service.
3. In **Filters**, set **Region** to ap-south-1 to see only the lab.
4. Change **Group by** to **Usage type**. The usage type starts with a Region code, so the Mumbai items carry the code for ap-south-1 (look at which prefix your Mumbai resources use). Look for NatGateway-Hours, NatGateway-Bytes and the PublicIPv4 usage types (in use and idle addresses).
5. Click **Save to report library**, name it lab-daily-by-service.

For the month's bill by service and region: **Billing and Cost Management**, **Bills**. Expand a service to see each region and usage line.

**From the CLI** (each Cost Explorer API call is charged, while the console is not, so use this sparingly):

```bash
aws ce get-cost-and-usage --time-period Start=2026-12-01,End=2026-12-15 --granularity DAILY --metrics UnblendedCost --group-by Type=DIMENSION,Key=SERVICE
```

### Step 8: Tag the lab and turn on cost allocation tags

A tag such as Project=devops-lab lets Cost Explorer show the lab's cost on its own, and lets you find every lab resource later.

**Tag what already exists, in bulk:**

1. Search **Resource Groups & Tag Editor**, then **Tag Editor** in the left menu.
2. **Regions:** ap-south-1. **Resource types:** All supported resource types. Click **Search resources**.
3. Tick the lab's resources (VPC, subnets, NAT gateway, Elastic IPs, instances, volumes, load balancer and so on).
4. Click **Manage tags of selected resources**, **Add tag**. **Key:** Project. **Value:** devops-lab. Click **Review and apply tag changes**, then **Apply changes to all selected**.

For new resources, add the same tag in the **Tags** section when you create them.

**Turn the tag on for billing:**

1. **Billing and Cost Management**, **Cost allocation tags**.
2. **User-defined cost allocation tags** tab. Tick Project, click **Activate**, confirm.
3. Wait up to 24 hours. Then in Cost Explorer, **Group by**, **Tag**, Project.

A tag key appears in this list only after at least one resource carries it, and by default costs count from the day you activate it. To include earlier months, use **Backfill tags** on the Cost allocation tags page (up to 12 months back). A backfill does not add tags to old usage; it only works for usage that already had the tag ([Backfill cost allocation tags](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/cost-allocation-backfill.html)).

### Step 9: Turn on Cost Anomaly Detection

Cost Anomaly Detection learns your normal daily spend and emails you when a service suddenly costs much more, for example a NAT gateway moving a lot of data.

1. **Billing and Cost Management**, **Cost Anomaly Detection**.
2. Open the **Cost monitors** tab. Your account may already have a default monitor for AWS services. If one is there, skip to step 5.
3. Click **Create monitor**. **Monitor type:** AWS services. **Monitor name:** lab-services-monitor. Click **Next**.
4. Under **Alert subscription**, choose **Create a new subscription**. **Name:** lab-anomaly-alerts. **Alerting frequency:** Daily summaries. **Threshold:** total impact above 5 USD. **Recipients:** your email. Click **Create monitor**.
5. If a default monitor already existed, open **Alert subscriptions** and check that it sends to an email you read.

It needs about 10 days of history for a service before it can tell what is unusual, so it stays quiet at first ([AWS docs](https://docs.aws.amazon.com/cost-management/latest/userguide/manage-ad.html)). Budgets and the billing alarm cover you in the meantime.

## Part C: Cost traps in a learning lab

Most of the lab is free: the VPC, subnets, route tables, internet gateway, security groups, IAM users, groups and roles, and Session Manager itself. These are the things that keep charging while they exist, even when nobody uses them.

| Item | Why it keeps costing | What to do |
| --- | --- | --- |
| NAT gateway lab-nat | Billed for every hour it exists plus per GB it processes, even when idle. Usually the largest cost in this lab. | Delete it after each session and create it again next time (build steps, step 7). |
| Public IPv4 addresses | Every public IPv4 address is billed by the hour, attached or idle, Elastic or auto-assigned. That includes nat-eip, the public IP on web-public and the load balancer's addresses. | Release Elastic IPs you aren't using. Leave auto-assign public IP off where a server doesn't need it. |
| Idle Elastic IPs | Deleting the NAT gateway or terminating a server does not release its Elastic IP. | **VPC**, **Elastic IPs**: anything with no association, **Actions**, **Release Elastic IP addresses**. |
| Unattached EBS volumes | A volume left in the **Available** state after its server is gone is still billed per GB-month. | **EC2**, **Volumes**, filter State = available, delete the ones you don't need. |
| EBS snapshots and AMIs | Snapshots are billed for the data they hold. An AMI keeps its snapshots alive. Lifecycle or backup policies keep making new ones. | Deregister old AMIs first, then delete their snapshots. Check lifecycle and backup plans (AWS Backup guide). |
| Stopped EC2 servers | No compute charge while stopped, but the EBS disk is still billed, and an Elastic IP on a stopped server counts as idle. | Terminate servers you can rebuild. Stop only the ones you want to keep. |
| Load balancer lab-alb | Billed for every hour it exists, even with no traffic, plus for the capacity (LCUs) that traffic uses. | Delete the load balancer after practice; target groups cost nothing on their own. |
| EKS cluster | The control plane is billed per hour, and the worker nodes are normal EC2 servers with disks. Clusters often add NAT gateways and load balancers of their own. | Delete node groups, then the cluster, the same day. Check for leftover load balancers and volumes. |
| RDS database lab-db | Billed per hour while running, plus storage and backups. A stopped database starts again by itself after 7 days. | Take a snapshot if you want the data, then delete the database. Delete old manual snapshots too. |
| VPC interface endpoints for Session Manager | If you used endpoints instead of the NAT gateway, each one is billed per hour in each Availability Zone, plus per GB. | **VPC**, **Endpoints**: delete them after practice. |
| CloudWatch extras | Agent custom metrics, extra alarms, and log groups kept forever add up slowly. | Set log retention (for example 7 days), delete alarms and dashboards you no longer use. |
| Resources in another region | Something created by mistake in N. Virginia or another region keeps running where you don't look. | Check **EC2 Global View** and the Bills page by region (Step 10). |
| Other monthly items | Route 53 hosted zones, Secrets Manager secrets, customer managed KMS keys and ECR images are billed every month they exist. | Delete the ones made only for practice. |

### Step 10: Find what is still running, in every region

1. **EC2**, then **EC2 Global View** (from the EC2 dashboard, or search "Global View"). The **Region explorer** counts instances, VPCs, subnets, security groups and volumes in every region. Click a number to see the resources.
2. **Resource Groups & Tag Editor**, **Tag Editor**. **Regions:** All regions. **Tags:** Project = devops-lab. Click **Search resources** to list everything the lab tag is on.
3. **Billing and Cost Management**, **Bills**. Any region other than Mumbai with a charge is worth a look.

### Step 11: Find leftovers in Mumbai with the AWS CLI

Each command lists one kind of resource that costs money. An empty list means nothing of that kind is left.

```bash
aws configure set region ap-south-1

aws ec2 describe-instances --filters Name=instance-state-name,Values=running,stopped --query "Reservations[].Instances[].[InstanceId,State.Name,Tags[?Key=='Name']|[0].Value]" --output table

aws ec2 describe-nat-gateways --filter Name=state,Values=available,pending --query "NatGateways[].[NatGatewayId,State,SubnetId]" --output table

aws ec2 describe-addresses --query "Addresses[].[PublicIp,AllocationId,AssociationId]" --output table

aws ec2 describe-volumes --filters Name=status,Values=available --query "Volumes[].[VolumeId,Size,CreateTime]" --output table

aws ec2 describe-snapshots --owner-ids self --query "Snapshots[].[SnapshotId,VolumeSize,StartTime]" --output table

aws ec2 describe-images --owners self --query "Images[].[ImageId,Name]" --output table

aws elbv2 describe-load-balancers --query "LoadBalancers[].[LoadBalancerName,State.Code]" --output table

aws ec2 describe-vpc-endpoints --query "VpcEndpoints[].[VpcEndpointId,ServiceName,State]" --output table

aws rds describe-db-instances --query "DBInstances[].[DBInstanceIdentifier,DBInstanceStatus]" --output table

aws eks list-clusters
```

In the Elastic IP table, a row with an empty AssociationId column is an idle address that is still billed.

## Part D: Clean-up habits

### Step 12: End every practice session with this clean-up

Delete in this order, because AWS won't delete something another resource still uses:

1. Terminate the servers you can rebuild (web-public, app-private), or stop the ones you want to keep.
2. Delete lab-alb (**EC2**, **Load Balancers**, **Actions**, **Delete load balancer**).
3. Delete lab-nat (**VPC**, **NAT gateways**, **Actions**, **Delete NAT gateway**), and wait until its state is **Deleted**.
4. Release nat-eip and any other Elastic IP with no association.
5. Delete VPC interface endpoints and any EC2 Instance Connect Endpoint.
6. Delete the RDS database and the EKS cluster if you built them in this session.
7. Delete unattached volumes, and snapshots and AMIs you no longer need.
8. Run the CLI checks in Step 11, or look at EC2 Global View, to confirm nothing billable is left.

You can keep the free parts (lab-vpc, subnets, route tables, security groups, lab-igw, IAM users and roles) for the next session. If you built the lab with Terraform, terraform destroy removes everything in one step (Terraform guide).

### Step 13: A short check each morning and each week

- **Each morning after a practice session:** open **Bills** or the lab-daily-by-service report and check that yesterday's cost stopped when you cleaned up.
- **Each week:** look at **Free Tier** or **Credits**, read any budget or anomaly emails, and run the Step 11 checks once.
- **When an alert arrives:** open Cost Explorer grouped by **Usage type** for the last few days. The usage type with the jump tells you which resource to delete.

## Troubleshooting

| Symptom | Likely cause (check this) | Fix |
| --- | --- | --- |
| Billing pages say access denied for bayazid-admin | IAM access to billing was never activated, or the user has no billing policy | Do Step 0 as the root user, then attach Billing or AWSBillingReadOnlyAccess |
| No **Billing** metrics in CloudWatch | Wrong region, or CloudWatch billing alerts are not turned on | Switch to US East (N. Virginia), and tick **Receive CloudWatch billing alerts** (Step 1). Data can take some hours to appear |
| Billing alarm shows **Insufficient data** | Billing data is only updated a few times a day | Keep the period at 6 hours and wait. Use statistic Maximum |
| Alarm went off but no email came | The SNS email subscription was never confirmed, or the topic is in another region | Confirm the subscription email. Use the billing-alerts topic in us-east-1 |
| Budget email never arrives | Spend hasn't passed a threshold yet, or the email went to spam | Check the budget's **Alerts** tab, add the sender to your contacts, and check the address on each threshold |
| Forecast alert fires early in the month | The forecast is based on very few days of data | Look at actual spend in Cost Explorer. Lower the cause or raise the budget if the forecast is right |
| Cost Explorer is empty | It was just turned on | Wait up to 24 hours |
| Project tag not listed in **Cost allocation tags** | No resource carries the tag yet, or the list hasn't refreshed | Tag at least one resource (Step 8) and check again the next day |
| Grouping by tag shows "No tag key" for most cost | The tag was activated recently, or the resources aren't tagged | Tag them with Tag Editor. Costs are tagged only from activation onward |
| Charges continue after terminating the servers | NAT gateway, Elastic IPs, volumes, snapshots, load balancer or endpoints are still there, or something in another region | Run the Step 11 checks and EC2 Global View, then follow Step 12 |
| A public IPv4 charge appears though no Elastic IP is listed | Auto-assigned public IPs on running servers and the load balancer's addresses are billed too | Turn off auto-assign public IP on subnets that don't need it, and delete the load balancer after practice |
| The RDS database is running again after being stopped | A stopped database starts by itself after 7 days | Snapshot it and delete it |
| Can't delete the VPC: "has dependencies" | NAT gateway, load balancer, endpoints, servers or network interfaces are still inside | Delete them in the Step 12 order first |

## Quick reference

| What | Where | Name used here |
| --- | --- | --- |
| Zero-spend budget | Billing and Cost Management, Budgets | lab-zero-spend |
| Monthly cost budget | Billing and Cost Management, Budgets | lab-monthly-10usd |
| Budget action role (optional) | IAM, Roles | lab-budgets-action-role |
| Billing SNS topic | SNS, us-east-1 | billing-alerts |
| Billing alarm | CloudWatch, us-east-1 | billing-over-5usd |
| Cost Explorer report | Billing and Cost Management, Cost Explorer | lab-daily-by-service |
| Cost allocation tag | Billing and Cost Management, Cost allocation tags | Project=devops-lab |
| Anomaly monitor | Billing and Cost Management, Cost Anomaly Detection | lab-services-monitor, lab-anomaly-alerts |

## Related guides

- AWS networking and EC2 study guide and the console build steps: how to build and rebuild the lab, including the NAT gateway.
- CloudWatch monitoring guide: alarms, the lab-alerts topic and log retention.
- Load balancer setup guide: creating and deleting lab-alb.
- AWS Backup and snapshots guide: snapshot policies that keep making new snapshots.
- Terraform guide: building the lab as code and removing it with one command.
- RDS and Kubernetes guides: the database and cluster that cost the most to leave running.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/billing-alerts/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/billing-alerts/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: AWS console build steps: IAM to EC2](../00-start-here/02-aws-console-build-steps.md) · [Phase index](README.md) · [Next: Linux commands for AWS EC2 servers →](02-linux-commands-for-ec2.md)

<!-- /github-only -->
