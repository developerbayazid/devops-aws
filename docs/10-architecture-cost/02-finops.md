<!-- github-only -->

[Home](../../README.md) / [Phase 10: Architecture and cost](README.md) / FinOps on AWS

[← Previous: AWS Well-Architected Framework](01-well-architected.md) · [Phase index](README.md) · [Next: MLOps on AWS →](../11-specialised/01-mlops.md)

<!-- /github-only -->

# FinOps on AWS

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 2 of 2** in Phase 10: Architecture and cost\
> **Know first:** The billing guide, AWS Organizations and Well-Architected.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Part A: What FinOps is](#part-a-what-finops-is)
  - [1. The idea in one paragraph](#1-the-idea-in-one-paragraph)
  - [2. The six FinOps principles](#2-the-six-finops-principles)
  - [3. The three phases: Inform, Optimize, Operate](#3-the-three-phases-inform-optimize-operate)
  - [4. The four domains of the FinOps Framework](#4-the-four-domains-of-the-finops-framework)
- [Part B: Roles and who owns cost](#part-b-roles-and-who-owns-cost)
  - [5. Decide who does what](#5-decide-who-does-what)
- [Part C: Inform, see where the money goes](#part-c-inform-see-where-the-money-goes)
  - [6. Write a tagging standard](#6-write-a-tagging-standard)
  - [7. Tag what already exists](#7-tag-what-already-exists)
  - [8. Activate the tags as cost allocation tags](#8-activate-the-tags-as-cost-allocation-tags)
  - [9. Enforce tags so the standard holds](#9-enforce-tags-so-the-standard-holds)
  - [10. Group costs with cost categories](#10-group-costs-with-cost-categories)
  - [11. Showback and chargeback](#11-showback-and-chargeback)
  - [12. Export the Cost and Usage Report (CUR 2.0) and query it with Athena](#12-export-the-cost-and-usage-report-cur-20-and-query-it-with-athena)
  - [13. Unit economics: cost per user or per request](#13-unit-economics-cost-per-user-or-per-request)
- [Part D: Optimize, pay for less and pay less per unit](#part-d-optimize-pay-for-less-and-pay-less-per-unit)
  - [14. Turn on Compute Optimizer and Cost Optimization Hub](#14-turn-on-compute-optimizer-and-cost-optimization-hub)
  - [15. Rightsize compute](#15-rightsize-compute)
  - [16. Delete idle resources](#16-delete-idle-resources)
  - [17. Storage: EBS gp3, snapshots and S3 lifecycle](#17-storage-ebs-gp3-snapshots-and-s3-lifecycle)
  - [18. Savings Plans, Reserved Instances and Spot, in plain words](#18-savings-plans-reserved-instances-and-spot-in-plain-words)
  - [19. How to decide on a commitment](#19-how-to-decide-on-a-commitment)
  - [20. Use Spot where interruptions are fine](#20-use-spot-where-interruptions-are-fine)
  - [21. Data transfer and NAT costs](#21-data-transfer-and-nat-costs)
  - [22. Switch dev and lab resources off at night](#22-switch-dev-and-lab-resources-off-at-night)
  - [23. Containers and Kubernetes cost visibility](#23-containers-and-kubernetes-cost-visibility)
  - [24. Trusted Advisor checks](#24-trusted-advisor-checks)
- [Part E: Operate, make it a monthly habit](#part-e-operate-make-it-a-monthly-habit)
  - [25. The monthly FinOps review](#25-the-monthly-finops-review)
  - [26. Automate the policies](#26-automate-the-policies)
  - [27. KPIs to track](#27-kpis-to-track)
  - [28. Link FinOps to the Well-Architected Cost Optimization pillar](#28-link-finops-to-the-well-architected-cost-optimization-pillar)
- [Troubleshooting](#troubleshooting)
- [Quick reference](#quick-reference)
- [FinOps checklist](#finops-checklist)
- [Related guides](#related-guides)

<!-- /github-only -->

This guide turns cost control into a habit you repeat every month. Your [Billing alerts and cost control guide](../01-foundations/01-billing-alerts-and-cost-control.md) already sets up budgets, billing alarms, anomaly detection and the lab cost traps, so this guide starts where that one stops: knowing who spends what, why, and what to change next.

Everything is fitted to your lab in Mumbai (ap-south-1): lab-vpc, web-public, app-private, lab-nat, lab-alb and lab-db. Run the Billing and Cost Management steps from the account that pays the bill (the management account if you followed the [AWS Organizations guide](../09-security-networking/03-aws-organizations.md)). This guide quotes no prices. Check the AWS pricing page for each service before you decide on a purchase.

## Part A: What FinOps is

### 1. The idea in one paragraph

FinOps is the practice of bringing engineering, finance and the business together so that cloud spending is visible, owned and tied to value. It is not a one-time clean-up. The FinOps Foundation describes it as a loop you go around again and again, getting a little more mature each time.

### 2. The six FinOps principles

These are the FinOps Foundation's principles, with what each means for your lab and later for a team:

| Principle | What it means in practice |
| --- | --- |
| Teams need to collaborate | Engineers, finance and product look at the same cost data and talk about it on a schedule. |
| Business value drives technology decisions | Judge cost against what it delivers, such as cost per user or per order, not only the total bill. |
| Everyone takes ownership for their technology usage | Every resource has an owner tag, and the owner sees and answers for its cost. |
| FinOps data should be accessible, timely, and accurate | Daily cost data, tagged and queryable, instead of waiting for the monthly invoice. |
| FinOps should be enabled centrally | One person or team runs commitments, tooling and policy so that others do not each reinvent them. |
| Take advantage of the variable cost model of the cloud | Turn things off, scale down and change sizes often. That is the point of paying by the hour. |

### 3. The three phases: Inform, Optimize, Operate

1. **Inform:** see the spend. Tagging, cost allocation, the Cost and Usage Report, showback and forecasts.
2. **Optimize:** reduce waste and pay less per unit. Rightsizing, deleting idle resources, storage tiers, Savings Plans, Reserved Instances and Spot.
3. **Operate:** make it routine. Policies, automation, a monthly review, KPIs and clear owners.

You do not finish one phase before starting the next. Each cycle you go round all three. The Foundation's maturity model calls the levels Crawl, Walk and Run: start with a simple version of each step and improve it later.

### 4. The four domains of the FinOps Framework

| Domain | Capabilities, and where this guide covers them |
| --- | --- |
| Understand Usage and Cost | Data Ingestion, Allocation, Reporting and Analytics, Anomaly Management (Steps 6 to 12; anomalies are in the Billing guide) |
| Quantify Business Value | Planning and Estimating, Forecasting, Budgeting, KPIs and Benchmarking, Unit Economics (Steps 13 and 27) |
| Optimize Usage and Cost | Architecting and Workload Placement, Usage Optimization, Rate Optimization, Licensing and SaaS, Sustainability (Part D) |
| Manage the FinOps Practice | Strategy, Practice Operations, Governance and Policy, Education, Invoicing and Chargeback, Assessment, Tools, Intersecting Disciplines (Parts B and E) |

## Part B: Roles and who owns cost

### 5. Decide who does what

The FinOps Foundation's core personas are FinOps Practitioner, Engineering, Finance, Leadership, Procurement and Product. In your lab you are all of them. In a company, write down the owner for each job below before you build anything else.

| Job | Usual owner | In your lab |
| --- | --- | --- |
| Tagging standard and tag policy | FinOps practitioner with platform team | You, in the Organizations management account |
| Fixing an untagged or oversized resource | The engineering team that owns it | You |
| Buying Savings Plans or Reserved Instances | FinOps practitioner, approved by finance | Not needed yet (see Step 19) |
| Budgets and forecasts | Finance with each product owner | Your Billing guide budgets |
| Cost per customer or per feature | Product with FinOps | Practice with the lab app (Step 13) |
| Monthly review meeting | FinOps practitioner runs it, all attend | Your monthly review (Step 25) |

A simple rule that works: whoever can create a resource owns its cost. That is why the Owner tag in Step 6 is required.

## Part C: Inform, see where the money goes

### 6. Write a tagging standard

Tags are how a bill line becomes "this belongs to that project and that person". Keep the standard short. Four required keys are enough for your lab and for most small companies:

| Tag key | Allowed values (lab) | Why |
| --- | --- | --- |
| Project | devops-lab, ecommerce, chatbot | Splits cost by product. Your Billing guide already uses Project=devops-lab. |
| Environment | lab, dev, staging, prod | Shows how much non-production costs and what can be scheduled off. |
| Owner | bayazid (or a team name) | The person who answers for the cost. |
| CostCenter | learning, client-work | Lets finance group spend for showback or chargeback. |

Rules that save trouble later:

- Pick one spelling and case for each key and keep it. Project and project are two different tags in AWS.
- Use lowercase values with hyphens, such as devops-lab.
- Tag at creation time, in Terraform or CloudFormation, not by hand afterwards. Terraform's provider default_tags block puts the same tags on every resource.
- Remember the resources people forget: EBS volumes, snapshots, Elastic IPs, NAT gateways, load balancers and S3 buckets.

Example Terraform provider block for the lab:

```hcl
provider "aws" {
  region = "ap-south-1"
  default_tags {
    tags = {
      Project     = "devops-lab"
      Environment = "lab"
      Owner       = "bayazid"
      CostCenter  = "learning"
    }
  }
}
```

### 7. Tag what already exists

1. Open the **Resource Groups and Tag Editor** console and choose **Tag Editor**.
2. **Regions:** ap-south-1 and us-east-1 (billing alarms and CloudFront live there). **Resource types:** All supported resource types.
3. Choose **Search resources**. Add the columns for your tag keys and sort by them to find blanks.
4. Select the untagged rows, choose **Manage tags of selected resources**, add the four keys and choose **Review and apply tag changes**, then **Apply changes to all selected**.

The same from the CLI, for one resource:

```bash
aws resourcegroupstaggingapi tag-resources \
  --region ap-south-1 \
  --resource-arn-list arn:aws:ec2:ap-south-1:123456789012:natgateway/nat-0123456789abcdef0 \
  --tags Project=devops-lab,Environment=lab,Owner=bayazid,CostCenter=learning
```

List everything in the region that has no Project tag (the query prints resource ARNs):

```bash
aws resourcegroupstaggingapi get-resources --region ap-south-1 \
  --query "ResourceTagMappingList[?!(Tags[?Key=='Project'])].ResourceARN" \
  --output text
```

This list only covers resources that have at least one tag or that the Tagging API tracks. Tag Editor is the more complete view.

### 8. Activate the tags as cost allocation tags

A tag does nothing on the bill until you activate it.

1. Open the **Billing and Cost Management** console and choose **Cost allocation tags**.
2. Under **User-defined cost allocation tags**, select Project, Environment, Owner and CostCenter.
3. Choose **Activate**.

AWS says a new tag key can take up to 24 hours to appear on this page, and up to another 24 hours to become active. Costs are tagged from activation onwards. If you need earlier months, the same page has a backfill option for cost allocation tags.

### 9. Enforce tags so the standard holds

There are three layers. Use them in this order: catch at deploy time, block bad values, then report what slipped through.

1. **Organizations tag policy (standardize and block bad values).** In the management account open **AWS Organizations**, **Policies**, **Tag policies**, and enable them. Create a policy like the one below and attach it to one test account first.
2. **Required tag keys at deploy time.** Tag policies can now report required tag keys to infrastructure as code: the CloudFormation hook AWS::TagPolicies::TaggingComplianceValidator (Warn or Fail mode), the Terraform AWS provider 6.22.0 or later with tag policy validation turned on, and Pulumi. This is the layer that stops an untagged resource being created at all.
3. **AWS Config rule required-tags (report).** In **AWS Config**, **Rules**, **Add rule**, choose the managed rule **required-tags**. Set tag1Key to Project, tag2Key to Environment, tag3Key to Owner and tag4Key to CostCenter (it checks up to six keys). It only reports non-compliant resources; it does not stop them being created.

Example tag policy. It fixes the spelling of the Project key, allows only known values, and blocks non-compliant Project tags on EC2 instances and volumes:

```json
{
  "tags": {
    "Project": {
      "tag_key": { "@@assign": "Project" },
      "tag_value": { "@@assign": ["devops-lab", "ecommerce", "chatbot"] },
      "enforced_for": { "@@assign": ["ec2:instance", "ec2:volume"] }
    }
  }
}
```

Two things to know. In the console the enforce setting is the option **Prevent noncompliant operations for this tag**. And a tag policy only checks tags that are present: a resource with no Project tag at all is not evaluated, which is why you also need layers 2 and 3. Check compliance in **Resource Groups**, **Tag policies**, in each account, or for the whole organization from the management account.

### 10. Group costs with cost categories

Cost categories are rules that put costs into named groups, for example by account, tag or service, without changing any resource. They show up in Cost Explorer, Budgets and the Cost and Usage Report.

1. In Billing and Cost Management choose **Cost categories**, then **Create cost category**.
2. **Name:** Team. Add rules, for example: Project is devops-lab goes to Learning; Project is ecommerce goes to Ecommerce.
3. Set a default value such as Unallocated, so that anything without a rule is easy to spot.
4. Optionally add **split charges** to share a common cost, such as the NAT gateway or support plan, across teams by percentage or in proportion to their spend.

### 11. Showback and chargeback

|  | Showback | Chargeback |
| --- | --- | --- |
| What it is | Each team sees what it spent | Each team's budget is actually charged for what it spent |
| Needs | Good tags or accounts per team, a shared report | Everything for showback, plus agreed rules for shared costs and finance sign-off |
| When to use | Always, from day one | Once allocation is above about 90 to 95 percent and teams trust the numbers |

Start with showback. A monthly table of cost by Project and Owner, sent to the owners, changes behaviour by itself. Allocation by account (one account per team or environment) is the most reliable method because it needs no tags, which is another reason to use the Organizations setup.

### 12. Export the Cost and Usage Report (CUR 2.0) and query it with Athena

Cost Explorer is good for quick looks. For detailed questions, such as "what did each resource cost yesterday", you need the Cost and Usage Report. AWS now delivers it through **Data Exports**, and the current version is CUR 2.0. Data Exports can also export FOCUS 1.2 (the FinOps Foundation's open billing format, with AWS columns), Cost Optimization Hub recommendations and carbon emissions.

**12a. Create the export**

1. Billing and Cost Management, **Data Exports**, **Create export**.
2. **Export type:** Standard data export. **Export name:** lab-cur2.
3. **Data table configurations:** table CUR 2.0. Tick **Include resource IDs** (one line per resource). Tick **Split cost allocation data** only if you run ECS or EKS (Step 23). **Time granularity:** Daily is enough for a lab; Hourly makes much larger files.
4. **Column selection:** select all.
5. **Data export refresh cadence:** daily (the only choice). **Report data integration:** Amazon Athena. This sets Parquet files and overwrite mode for you.
6. **Data export storage settings:** This account, **Configure**, **Create a bucket**. Name it something like bayazid-lab-cur-2026, Region ap-south-1. Use a new bucket, because the Athena setup replaces the bucket's event notifications.
7. **S3 path prefix:** cur. Add the four lab tags, then choose **Create**.

The first files can take up to 24 hours to arrive.

**12b. Set up the Athena table**

1. When files have arrived, open the bucket in the S3 console and go into the cur prefix and the lab-cur2 folder. Find the .yml CloudFormation template that Data Exports put there and download it.
2. Open **CloudFormation** in ap-south-1 (it must be the bucket's Region), **Create stack**, **Upload a template file**, and choose the .yml file.
3. Name the stack lab-cur-athena, tick **I acknowledge that AWS CloudFormation might create IAM resources**, and create it. It makes a Glue database, a Glue crawler, two Lambda functions and IAM roles, and refreshes the table each time a new file lands.
4. Open **Athena**. If it asks for a query result location, set one, for example s3://bayazid-lab-cur-2026/athena-results/. Pick the new database in the left panel and note the table name.

**12c. Queries to start with**

Replace cur_db.lab_cur2 with your database and table names. First, see the real column names and which tag keys are present:

```
DESCRIBE cur_db.lab_cur2;

SELECT DISTINCT key
FROM cur_db.lab_cur2
CROSS JOIN UNNEST(map_keys(resource_tags)) AS t(key);
```

Activated tags appear as keys with a user\_ prefix, for example user_project. Use the exact keys the second query prints in the queries below. element_at returns empty instead of failing when a line has no such tag.

Cost by service for one month:

```
SELECT line_item_product_code AS service,
       ROUND(SUM(line_item_unblended_cost), 2) AS cost_usd
FROM cur_db.lab_cur2
WHERE billing_period = '2026-12'
GROUP BY 1
ORDER BY 2 DESC
LIMIT 15;
```

Cost by Project tag, with untagged spend shown on its own line:

```
SELECT COALESCE(element_at(resource_tags, 'user_project'), 'UNTAGGED') AS project,
       ROUND(SUM(line_item_unblended_cost), 2) AS cost_usd
FROM cur_db.lab_cur2
WHERE billing_period = '2026-12'
  AND line_item_line_item_type = 'Usage'
GROUP BY 1
ORDER BY 2 DESC;
```

The ten most expensive resources this month:

```
SELECT line_item_resource_id,
       line_item_product_code,
       ROUND(SUM(line_item_unblended_cost), 2) AS cost_usd
FROM cur_db.lab_cur2
WHERE billing_period = '2026-12'
  AND line_item_resource_id <> ''
GROUP BY 1, 2
ORDER BY 3 DESC
LIMIT 10;
```

NAT gateway and data transfer lines, which are often the surprise on a lab bill:

```
SELECT line_item_usage_type,
       ROUND(SUM(line_item_usage_amount), 2) AS usage,
       ROUND(SUM(line_item_unblended_cost), 2) AS cost_usd
FROM cur_db.lab_cur2
WHERE billing_period = '2026-12'
  AND (line_item_usage_type LIKE '%NatGateway%'
       OR line_item_usage_type LIKE '%DataTransfer%')
GROUP BY 1
ORDER BY 3 DESC;
```

Daily cost, for trends and for the unit cost in Step 13:

```
SELECT DATE(line_item_usage_start_date) AS day,
       ROUND(SUM(line_item_unblended_cost), 2) AS cost_usd
FROM cur_db.lab_cur2
WHERE billing_period = '2026-12'
GROUP BY 1
ORDER BY 1;
```

Unblended cost is the plain on-demand view and is right for a lab. Once you buy Savings Plans or Reserved Instances, also look at the net and amortized cost columns, which spread the commitment over the hours it covered. Athena charges for the data each query scans; Parquet and the billing_period partition keep that small.

### 13. Unit economics: cost per user or per request

A rising bill can be good news if usage rose faster. Unit cost tells you which it is.

1. Pick a unit that matches what the business sells: requests, orders, active users, chats answered or GB delivered.
2. Get the cost of the workload for the period from Step 12, filtered by Project (for example ecommerce) or by account.
3. Get the unit count for the same period. For the lab app behind lab-alb, use the ALB metric RequestCount in CloudWatch (Sum, period 1 day), or count orders from the app database.
4. Divide: unit cost = workload cost / units. Track it monthly in a sheet.

Worked example with made-up numbers (not AWS prices): the ecommerce project cost 120 USD in a month and served 2,400,000 requests, so it cost 0.05 USD per 1,000 requests. If next month the cost is 150 USD for 4,000,000 requests, the bill rose 25 percent but the unit cost fell to about 0.0375 USD per 1,000 requests. That is a good month.

CloudWatch CLI for the request count of one day:

```bash
aws cloudwatch get-metric-statistics --region ap-south-1 \
  --namespace AWS/ApplicationELB --metric-name RequestCount \
  --dimensions Name=LoadBalancer,Value=app/lab-alb/0123456789abcdef \
  --start-time 2026-12-14T00:00:00Z --end-time 2026-12-15T00:00:00Z \
  --period 86400 --statistics Sum
```

The LoadBalancer value is the part of the ALB's ARN after loadbalancer/.

## Part D: Optimize, pay for less and pay less per unit

Work in this order: first remove waste (idle and oversized), then change how you buy (commitments and Spot). Buying a commitment for an oversized server locks in the waste.

### 14. Turn on Compute Optimizer and Cost Optimization Hub

1. Open **AWS Compute Optimizer** and choose **Get started**. Opt in for this account, or for all member accounts from the management account. Rightsizing recommendations appear after the service has collected enough CloudWatch metrics, which takes about a day or more for a new resource.
2. In Billing and Cost Management choose **Cost Optimization Hub**. Choose **Enable Cost Optimization Hub for this account and all member accounts** (or this account only) and choose **Enable**.
3. Wait up to 24 hours. AWS stores the hub's recommendations in us-east-1, but they cover all Regions, including ap-south-1.

Cost Optimization Hub collects rightsizing, idle resource deletion, Savings Plans and Reserved Instance recommendations in one list, with estimated monthly savings that take your existing discounts into account and do not double-count overlapping actions. It covers EC2, Auto Scaling groups, EBS, Lambda, ECS on Fargate, RDS, Aurora storage, ElastiCache, DynamoDB, NAT gateways and more. Its rightsizing and idle findings come from Compute Optimizer, which is why you opt in to both.

AWS may offer AI help for investigating cost anomalies. It is worth a look once your tags and exports are in place, but do not build your process around a preview service.

### 15. Rightsize compute

1. In Cost Optimization Hub filter by **Action type: Rightsize**, or open Compute Optimizer, **EC2 instances**, and look at instances marked **Over-provisioned**.
2. For each one, read the recommended type and the risk rating. Check memory too: EC2 does not report memory to CloudWatch unless the CloudWatch agent sends it, so without it Compute Optimizer judges on CPU, network and disk only.
3. Prefer Graviton (arm64) types such as t4g or m7g when your software runs on arm64. They usually cost less for the same work.
4. Change the type in a maintenance window: stop the instance, **Actions**, **Instance settings**, **Change instance type**, start it, and test.

```bash
aws ec2 stop-instances --region ap-south-1 --instance-ids i-0123456789abcdef0
aws ec2 wait instance-stopped --region ap-south-1 --instance-ids i-0123456789abcdef0
aws ec2 modify-instance-attribute --region ap-south-1 \
  --instance-id i-0123456789abcdef0 --instance-type "{\"Value\": \"t3.small\"}"
aws ec2 start-instances --region ap-south-1 --instance-ids i-0123456789abcdef0
```

Switching between x86 (t3) and Graviton (t4g) needs an arm64 AMI, so for those you launch a new instance instead. Do the same review for RDS (lab-db): Compute Optimizer covers RDS instances and storage as well.

### 16. Delete idle resources

In Cost Optimization Hub filter by **Action type: Delete** or **Stop**. The usual idle items, and the check for each:

| Resource | How to spot it | Action |
| --- | --- | --- |
| Stopped EC2 instance | State stopped for weeks | Its EBS volumes still cost money. Snapshot and terminate if not needed. |
| Unattached EBS volume | Volume state available | Snapshot if unsure, then delete |
| Unused Elastic IP or public IPv4 | EIP with no association | Release it. AWS charges for public IPv4 addresses. |
| Idle load balancer | No healthy targets or near-zero RequestCount | Delete lab-alb when you are not practising |
| NAT gateway | Low BytesOutToDestination | Delete lab-nat after a session; see Step 21 |
| Old snapshots and AMIs | Older than your retention | Deregister AMI, then delete its snapshots |
| Idle RDS instance | Near-zero DatabaseConnections | Snapshot and delete, or stop (RDS restarts a stopped instance after 7 days) |

```bash
# Unattached EBS volumes in Mumbai
aws ec2 describe-volumes --region ap-south-1 \
  --filters Name=status,Values=available \
  --query "Volumes[].{ID:VolumeId,GiB:Size,Type:VolumeType,Created:CreateTime}" \
  --output table

# Elastic IPs with no association
aws ec2 describe-addresses --region ap-south-1 \
  --query "Addresses[?AssociationId==null].[PublicIp,AllocationId]" --output table
```

### 17. Storage: EBS gp3, snapshots and S3 lifecycle

1. **Move gp2 volumes to gp3.** gp3 is usually cheaper per GiB and lets you set IOPS and throughput separately. The change happens live, with no downtime: **EC2**, **Volumes**, select the volume, **Actions**, **Modify volume**, **Volume type: gp3**, **Modify**.
2. **Automate snapshot clean-up.** Use **Amazon Data Lifecycle Manager** or AWS Backup with a retention period, so old snapshots expire on their own. Your AWS Backup guide sets up the lab-daily-plan with retention; keep retention as short as your recovery needs allow.
3. **S3 lifecycle rules.** In each bucket, **Management**, **Create lifecycle rule**: move objects to Standard-IA or Glacier Instant Retrieval after 30 to 90 days if they are rarely read, expire old noncurrent versions, and always add **Delete expired object delete markers or incomplete multipart uploads** with 7 days for incomplete uploads.
4. **S3 Intelligent-Tiering** for data whose access pattern you do not know. It moves objects between tiers by itself.
5. **S3 Storage Lens** (S3 console) gives a free dashboard of bucket sizes and incomplete uploads across the account.

```bash
# Convert one volume to gp3
aws ec2 modify-volume --region ap-south-1 --volume-id vol-0123456789abcdef0 --volume-type gp3

# List gp2 volumes still left
aws ec2 describe-volumes --region ap-south-1 \
  --filters Name=volume-type,Values=gp2 --query "Volumes[].VolumeId" --output text
```

### 18. Savings Plans, Reserved Instances and Spot, in plain words

These change the rate you pay, not the amount you use. All discounts below are AWS's own "up to" figures compared with On-Demand, from the Savings Plans and EC2 pages.

| Option | What you promise | What you get | Best for |
| --- | --- | --- | --- |
| Compute Savings Plan | A fixed spend per hour for 1 or 3 years | Savings vary; AWS says up to 66 percent off EC2 (any family, size or Region), Fargate and Lambda | Most teams. Flexible if you change instance types or Regions. |
| EC2 Instance Savings Plan | A fixed spend per hour on one instance family in one Region | AWS says up to 72 percent off that family (any size) | Steady servers you are sure will stay on, say, m7g in Mumbai |
| Database Savings Plan | A fixed spend per hour on databases | AWS says up to 35 percent off supported database services; check the [Savings Plans page](https://aws.amazon.com/savingsplans/) for which services and discounts apply | Steady database spend across engines |
| Reserved Instances | A specific instance type (Standard) or a changeable one (Convertible) for 1 or 3 years | A discount on that exact usage | Services Savings Plans do not cover, and some RDS, OpenSearch and Redshift cases |
| Spot Instances | Nothing. AWS can take the instance back with a two-minute warning. | Up to 90 percent off EC2 | Stateless, interruption-tolerant work: CI runners, batch jobs, EKS worker nodes with several types |

Payment options for Savings Plans and RIs are All Upfront, Partial Upfront and No Upfront. More upfront and a longer term mean a bigger discount and less flexibility.

### 19. How to decide on a commitment

1. Finish Steps 15 to 17 first, and wait for a month of stable usage.
2. Open Billing and Cost Management, **Savings Plans**, **Recommendations**. Choose the plan type, term, payment option and a lookback period of 30 days.
3. Commit to the steady base only, not the peaks. If your lowest hourly compute spend over the month is the floor, commit to roughly that floor and let On-Demand cover the rest.
4. After purchase, watch **Utilization** (are you using what you bought; aim for close to 100 percent) and **Coverage** (how much eligible spend is covered; 70 to 80 percent is a common target) under **Savings Plans** in the console.
5. For your lab, do not buy any. Lab servers run a few hours a day, and a 1-year commitment would cost more than paying On-Demand for those hours. This step is for a production workload that runs all the time.

### 20. Use Spot where interruptions are fine

1. For a one-off practice instance: **Launch instance**, **Advanced details**, **Purchasing option: Spot instances**.
2. For an Auto Scaling group: in the launch settings choose **Combine purchase options and instance types**, set On-Demand base capacity (for example 1) and Spot for the rest, and list several instance types so AWS has more Spot capacity to choose from. Use the **price-capacity-optimized** allocation strategy.
3. For EKS, create a managed node group with **Capacity type: Spot** and several instance types (see your ECS and EKS guide).
4. Never put lab-db, a single web server or anything holding state you cannot lose on Spot.

### 21. Data transfer and NAT costs

Network charges are the line most people do not expect. What costs money, and what to do:

| Traffic | Charged? | How to reduce it |
| --- | --- | --- |
| Into AWS from the internet | Generally no | Nothing to do |
| Out from AWS to the internet | Yes, per GB | Serve static files and images through CloudFront and cache them |
| Through a NAT gateway | Yes: an hourly charge plus a charge per GB processed | Add free gateway endpoints for S3 and DynamoDB; delete lab-nat after a session; avoid pulling large images through NAT |
| Between Availability Zones | Yes, in each direction | Keep chatty services in one AZ for dev; in prod accept it for resilience but measure it |
| Interface VPC endpoints | Hourly per AZ plus per GB | Use them when they replace a lot of NAT traffic, not by default |
| Public IPv4 addresses | Yes, hourly per address | Release unused EIPs; reach private servers with Session Manager instead of public IPs |

Add a free S3 gateway endpoint to lab-vpc so that app-private reaches S3 without going through lab-nat:

1. **VPC**, **Endpoints**, **Create endpoint**. **Name:** lab-s3-gw. **Service category:** AWS services.
2. Search for com.amazonaws.ap-south-1.s3 and pick the one with **Type: Gateway**.
3. **VPC:** lab-vpc. **Route tables:** private-rt. **Policy:** Full access for the lab. **Create endpoint**.

```bash
aws ec2 create-vpc-endpoint --region ap-south-1 \
  --vpc-id vpc-0123456789abcdef0 \
  --service-name com.amazonaws.ap-south-1.s3 \
  --vpc-endpoint-type Gateway \
  --route-table-ids rtb-0123456789abcdef0 \
  --tag-specifications "ResourceType=vpc-endpoint,Tags=[{Key=Project,Value=devops-lab},{Key=Owner,Value=bayazid}]"
```

To see which flows go through the NAT gateway, turn on VPC Flow Logs for lab-vpc for a day and query them in CloudWatch Logs Insights, or use the NAT query in Step 12c.

### 22. Switch dev and lab resources off at night

A server that runs only during your study hours costs a fraction of one that runs all week. Two ways to do it:

**22a. EventBridge Scheduler (simple, no code)**

1. Create an IAM role lab-scheduler-role that trusts scheduler.amazonaws.com, with a policy allowing ec2:StopInstances and ec2:StartInstances (and rds:StopDBInstance, rds:StartDBInstance if you include lab-db).
2. Open **Amazon EventBridge**, **Scheduler**, **Schedules**, **Create schedule**. **Name:** lab-stop-night. **Recurring schedule**, **Cron-based**: cron(0 23 \* \* ? \*). **Time zone:** Asia/Dhaka. **Flexible time window:** Off.
3. **Target:** All APIs, Amazon EC2, StopInstances. Input: the instance IDs. **Execution role:** lab-scheduler-role.
4. Make a second schedule, lab-start-evening, that calls StartInstances at the time you usually begin studying, or skip it and start servers by hand.

```bash
aws scheduler create-schedule --region ap-south-1 \
  --name lab-stop-night \
  --schedule-expression "cron(0 23 * * ? *)" \
  --schedule-expression-timezone "Asia/Dhaka" \
  --flexible-time-window Mode=OFF \
  --target '{"Arn":"arn:aws:scheduler:::aws-sdk:ec2:stopInstances","RoleArn":"arn:aws:iam::123456789012:role/lab-scheduler-role","Input":"{\"InstanceIds\":[\"i-0123456789abcdef0\",\"i-0fedcba9876543210\"]}"}'
```

**22b. Instance Scheduler on AWS (for many servers and accounts)**

Instance Scheduler on AWS is an AWS solution you deploy from a CloudFormation template. It stops and starts EC2 and RDS instances across Regions and accounts by tag, using schedules you define (for example office-hours). You tag each instance with the schedule name and the solution does the rest. Use it when tagging instances is easier than keeping lists of IDs.

Remember that a stopped instance still pays for its EBS volumes and any Elastic IP, and that NAT gateways and load balancers cannot be stopped, only deleted and recreated. Terraform makes delete-and-recreate a one-line job for those.

### 23. Containers and Kubernetes cost visibility

On a shared EKS or ECS cluster the bill shows EC2 instances, not which app used them. Split cost allocation data fixes that.

1. From the management (or standalone) account: Billing and Cost Management, **Cost Management preferences**, **General**, **Split cost allocation data**.
2. Tick **Amazon ECS** and or **Amazon EKS**. For EKS choose the measurement: **Resource requests** (simplest), **Amazon Managed Service for Prometheus** (uses the higher of requests or actual use), or **Amazon CloudWatch Container Insights**.
3. Edit lab-cur2 (Step 12) and tick **Split cost allocation data** in the CUR 2.0 table settings. The data shows in the export, not in Cost Explorer, and starts from the current month.
4. In Kubernetes, set CPU and memory requests on every pod and label workloads with team and app. Unset requests make allocation meaningless.
5. For a live in-cluster view, OpenCost (a CNCF open-source project) shows cost by namespace, deployment and label.

Other container savings: rightsize requests to real use, run worker nodes on Graviton and Spot, scale nodes down when idle (Karpenter or Cluster Autoscaler), and delete the lab-eks cluster when you are not practising, since the control plane is charged by the hour.

### 24. Trusted Advisor checks

Open **Trusted Advisor** and choose **Cost optimization**. On the Basic and Developer support plans, Trusted Advisor only gives the service limit checks and a small set of security and fault tolerance checks, so the cost optimization checks will be locked. That is fine: Cost Optimization Hub and Compute Optimizer (Step 14) cover the same ground and more. With Business Support+ or higher, the full checks refresh weekly and are worth adding to the monthly review.

## Part E: Operate, make it a monthly habit

### 25. The monthly FinOps review

Put a 45-minute block in your calendar on the first Saturday of each month and keep a Notion page for the notes. Use the same agenda every time:

1. **Last month's total and trend.** Cost Explorer, monthly view, last 6 months, grouped by Service. Is it up or down, and why?
2. **Budgets and anomalies.** Check every budget from your Billing guide and every anomaly alert from the month. Was each explained?
3. **Allocation.** Run the Project tag query (Step 12c). What share is UNTAGGED? Fix the top untagged items.
4. **Top 10 resources.** Run the top resources query. Does each one still need to exist at that size?
5. **Recommendations.** Open Cost Optimization Hub, sort by estimated savings, and pick the top three actions to do this month.
6. **Commitments.** If you have any, check Savings Plans utilization and coverage, and anything expiring in the next 60 days.
7. **Unit cost.** Update the unit economics sheet (Step 13).
8. **Forecast.** Cost Explorer forecast for next month. Adjust budgets if the plan changed.
9. **Write down actions with an owner and a date.** Carry last month's unfinished actions forward and close the ones that are done.

Add a 10-minute weekly look on top: Cost Explorer daily view for the last 14 days, grouped by service, to catch a mistake before the month ends.

### 26. Automate the policies

- Tag policies and the CloudFormation or Terraform tag checks from Step 9, so untagged resources are blocked or flagged at deploy time.
- Service control policies from the Organizations guide that deny Regions you do not use, so nobody leaves resources running in a Region you never check.
- Budget actions from the Billing guide for lab accounts, which can apply a deny policy when a budget is crossed.
- The night-stop schedules from Step 22.
- Lifecycle rules (S3, Data Lifecycle Manager, AWS Backup) so storage expires on its own.
- A cost review in pull requests: tools such as Infracost estimate the cost change of a Terraform plan before it is applied.

### 27. KPIs to track

| KPI | How to measure | A sensible target |
| --- | --- | --- |
| Allocated spend | Tagged or account-allocated cost divided by total cost (Step 12c) | Above 90 percent, then 95 |
| Unit cost | Workload cost divided by units (Step 13) | Flat or falling while usage grows |
| Forecast accuracy | Actual month cost compared with the forecast at the start of the month | Within 10 percent |
| Commitment utilization | Savings Plans and RI utilization report | Close to 100 percent |
| Commitment coverage | Savings Plans coverage report | 70 to 80 percent of steady compute |
| Savings realized | Estimated savings of recommendations you completed this month | Rising quarter over quarter |
| Waste | Count of idle resources in Cost Optimization Hub (Step 16) | Falling to near zero |
| Anomaly response time | Time from alert to explanation | Under 1 working day |

### 28. Link FinOps to the Well-Architected Cost Optimization pillar

The Cost Optimization pillar in your [Well-Architected Framework guide](01-well-architected.md) asks the same questions as this guide: do you have a cost function and owners, do you know your spend, do you use the right resource types and pricing models, and do you manage demand. When you run a Well-Architected review on the lab, use your monthly review notes as the evidence for that pillar.

## Troubleshooting

| Problem | Likely cause and fix |
| --- | --- |
| Tag key not listed under Cost allocation tags | New keys take up to 24 hours to appear. The tag must be on at least one resource. Check the exact spelling and case. |
| Tag activated but costs show as untagged | Activation takes up to another 24 hours and is not retroactive unless you backfill. Some charges, such as data transfer and support, cannot carry resource tags; use cost categories or split charges for them. |
| Tag policy did not block an untagged resource | Tag policies only check tags that are present. Use the IaC required tag checks or an SCP that requires the tag at creation. |
| Data Exports bucket stays empty | The first delivery can take up to 24 hours. Check that the bucket policy was not changed after creation. |
| CloudFormation stack for Athena fails | The stack must run in the bucket's Region (ap-south-1). Delete the failed stack and create it again in the right Region. |
| Athena error Key not present in map | Use element_at(resource_tags, 'user_project') instead of resource_tags\['user_project'\]. |
| Athena query scans a lot of data | Always filter on billing_period and select only the columns you need. |
| Cost Optimization Hub is empty | Wait 24 hours after enabling. Check that Compute Optimizer is opted in. Look in us-east-1 if using the CLI. |
| Compute Optimizer shows Not enough data | The resource needs more days of metrics. New or rarely running lab servers may never qualify. |
| Rightsizing recommendation would break the app | Without the CloudWatch agent, memory is not measured. Install the agent and wait for new recommendations. |
| Savings Plan purchased but bill did not fall | Check utilization. The plan may not match the usage (wrong family or Region for an EC2 Instance plan) or usage moved. |
| Scheduler did not stop the instance | Check the role trusts scheduler.amazonaws.com and allows ec2:StopInstances, the instance IDs are correct and the time zone is Asia/Dhaka. |
| NAT gateway cost high even with few servers | Large downloads (OS updates, container images, S3 traffic) go through it. Add the S3 gateway endpoint and delete lab-nat between sessions. |
| Split cost allocation data missing | Opt in from the management or standalone account, tick the option in the CUR 2.0 export, and wait up to 24 hours. It does not appear in Cost Explorer. |

## Quick reference

| Task | Where |
| --- | --- |
| Activate cost allocation tags | Billing and Cost Management, Cost allocation tags |
| Find untagged resources | Resource Groups and Tag Editor, Tag Editor |
| Tag policies | AWS Organizations, Policies, Tag policies |
| Required tags report | AWS Config, Rules, required-tags |
| Cost groups and shared costs | Billing and Cost Management, Cost categories |
| CUR 2.0 or FOCUS export | Billing and Cost Management, Data Exports |
| All savings recommendations | Billing and Cost Management, Cost Optimization Hub |
| Rightsizing detail | AWS Compute Optimizer |
| Savings Plans recommendations, utilization, coverage | Billing and Cost Management, Savings Plans |
| Container cost split | Cost Management preferences, Split cost allocation data |
| Night stop and start | EventBridge Scheduler, or Instance Scheduler on AWS |

## FinOps checklist

| Item | Phase | Done |
| --- | --- | --- |
| Owners written down for each FinOps job (Step 5) | Operate |  |
| Tagging standard with Project, Environment, Owner, CostCenter (Step 6) | Inform |  |
| Existing resources tagged in ap-south-1 and us-east-1 (Step 7) | Inform |  |
| Cost allocation tags activated (Step 8) | Inform |  |
| Tag policy, IaC tag check and Config required-tags rule (Step 9) | Operate |  |
| Cost category Team with an Unallocated default (Step 10) | Inform |  |
| Monthly showback table sent to owners (Step 11) | Inform |  |
| CUR 2.0 export lab-cur2 with Athena integration (Step 12) | Inform |  |
| Unit cost tracked monthly (Step 13) | Inform |  |
| Compute Optimizer and Cost Optimization Hub enabled (Step 14) | Optimize |  |
| Rightsizing done for over-provisioned instances (Step 15) | Optimize |  |
| Idle resources deleted (Step 16) | Optimize |  |
| gp2 volumes moved to gp3, snapshot and S3 lifecycle rules set (Step 17) | Optimize |  |
| Commitment decision recorded, with utilization and coverage watched (Steps 18 and 19) | Optimize |  |
| Spot used for interruption-tolerant work (Step 20) | Optimize |  |
| S3 gateway endpoint on lab-vpc and NAT reviewed (Step 21) | Optimize |  |
| Night stop schedule for lab servers (Step 22) | Optimize |  |
| Container split cost allocation, if you run ECS or EKS (Step 23) | Inform |  |
| Monthly review in the calendar, with notes in Notion (Step 25) | Operate |  |
| KPIs recorded each month (Step 27) | Operate |  |

## Related guides

- [Billing alerts and cost control on AWS](../01-foundations/01-billing-alerts-and-cost-control.md): budgets, billing alarms, anomaly detection and the lab cost traps.
- [AWS Organizations and multi-account setup](../09-security-networking/03-aws-organizations.md): consolidated billing, SCPs and the policy types that tag policies belong to.
- [Well-Architected Framework](01-well-architected.md): the Cost Optimization pillar and how to run a review.
- [Nginx on AWS](../02-website-on-ec2/01-nginx-public-and-private.md): the lab servers this guide schedules and rightsizes.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: AWS Well-Architected Framework](01-well-architected.md) · [Phase index](README.md) · [Next: MLOps on AWS →](../11-specialised/01-mlops.md)

<!-- /github-only -->
