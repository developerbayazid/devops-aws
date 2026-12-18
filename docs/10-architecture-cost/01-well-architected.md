<!-- github-only -->

[Home](../../README.md) / [Phase 10: Architecture and cost](README.md) / AWS Well-Architected Framework

[← Previous: Advanced networking: peering, Transit Gateway, VPN and endpoints](../09-security-networking/04-advanced-networking.md) · [Phase index](README.md) · [Next: FinOps on AWS →](02-finops.md)

<!-- /github-only -->

# AWS Well-Architected Framework

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 1 of 2** in Phase 10: Architecture and cost\
> **Know first:** Phases 2 to 9, because it reviews what you built there.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Part A: The six pillars](#part-a-the-six-pillars)
- [Part B: Your Mumbai lab against each pillar](#part-b-your-mumbai-lab-against-each-pillar)
- [Part C: Running a review in the Well-Architected Tool](#part-c-running-a-review-in-the-well-architected-tool)
- [Part D: Lenses](#part-d-lenses)
- [Part E: Turning findings into a backlog](#part-e-turning-findings-into-a-backlog)
- [Part F: Checklist and quick reference](#part-f-checklist-and-quick-reference)

<!-- /github-only -->

This guide explains the AWS Well-Architected Framework, measures your Mumbai lab against each of its six pillars, and walks through a full review in the AWS Well-Architected Tool. It ends with a way to turn what the review finds into a backlog you can work through. It uses the same names as the lab in your study guide and your other guides.

- **Region:** ap-south-1 (Mumbai), which has three Availability Zones: ap-south-1a, 1b and 1c.
- **Network:** lab-vpc (10.0.0.0/16) with public and private subnets, internet gateway lab-igw, one NAT gateway lab-nat in public-subnet-1a.
- **Load balancer:** lab-alb in the public subnets, target group web-tg with the /health check.
- **App server:** app-private in private-subnet-1a running Nginx, no public IP, reached with Session Manager through EC2-SSM-Role.
- **Public server:** web-public in public-subnet-1a, if you still run it.

Replace these with your own values wherever they differ. The review itself happens in the console and costs nothing extra: AWS says there is no additional charge for the Well-Architected Tool. The fixes it suggests can add cost, and each one says so.

### 1. What the framework is

The Well-Architected Framework is AWS's set of best practices for building workloads in the cloud, written as questions you answer about your own system. A review is a structured conversation about your design, not an audit. You answer honestly, the Tool marks where your answers leave a risk, and you fix the risks that matter most first.

| Term | Meaning |
| --- | --- |
| **Workload** | A set of components that together deliver business value. Your whole lab (VPC, ALB, servers, Nginx) is one workload. |
| **Pillar** | One of six areas the framework looks at: operational excellence, security, reliability, performance efficiency, cost optimization and sustainability. |
| **Best practice** | One approach that is known to lead to good results, such as "deploy the workload to multiple locations". |
| **High risk issue (HRI)** | A missing foundational, must-do practice that can cause serious harm, such as an unsecured AWS account. |
| **Medium risk issue (MRI)** | A missing practice that would substantially improve the workload, such as not rotating credentials. |
| **Lens** | A set of extra questions for one kind of workload, such as serverless or containers. The base framework is itself a lens. |
| **Improvement plan** | The Tool's list of what to fix, high risks first, with links to guidance. |
| **Milestone** | A saved snapshot of the review at one point in time, so you can compare later reviews against it. |
| **Level of effort** | Low (hours to days), Medium (days to weeks) or High (weeks to months). Useful when you plan the backlog. |

### 2. What changed in the November 2026 update

AWS updated the framework on November 16, 2026. If you read older blog posts or courses, these are the differences you will notice:

1. The six pillar whitepapers are now one document.
2. The framework is split into two parts. **Cloud Foundations** covers account and organization-level practices, such as the multi-account environment, identity and access management, central observability, security and compliance, cloud financial management, and networking. Check the framework page for the current list of capabilities. **Cloud Workloads** covers what you check for each workload.
3. Each pillar is now organized into capabilities, and each capability holds a question such as "REL10: How do you use fault isolation to protect your workload?" with its best practices under it (REL10-BP01, BP02 and so on).
4. Overlapping workload best practices were merged, and practices about business strategy and people were retired. Read AWS's release notes for the details.
5. The capability names and IDs in this guide (OPS01, REL10, COST10 and so on) may change when AWS updates the framework. Check them against the [current framework pages](https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html) before you rely on an ID.

The Tool shows the current question set, so if a question in the Tool reads differently from this guide, follow the Tool. AWS also offers automated reviews (the Well-Architected Agent and Well-Architected optimization). This guide uses the manual Tool, because answering the questions yourself is how you learn them.

### 3. Before you start

1. Sign in as an IAM user or role that can use the Tool. The AWS managed policy WellArchitectedConsoleFullAccess is enough for a lab.
2. Have a diagram of the lab open, for example aws-lab-diagram.png from your study guide folder.
3. List what is running now. Run this from your laptop with the AWS CLI:

```bash
aws ec2 describe-instances --region ap-south-1 --query "Reservations[].Instances[].[Tags[?Key=='Name']|[0].Value,Placement.AvailabilityZone,InstanceType,State.Name]" --output table
aws elbv2 describe-load-balancers --region ap-south-1 --query "LoadBalancers[].[LoadBalancerName,Scheme,AvailabilityZones[].ZoneName]"
aws ec2 describe-nat-gateways --region ap-south-1 --query "NatGateways[].[NatGatewayId,SubnetId,State]" --output table
```

4. Block out 60 to 90 minutes for the first review. Later reviews are much faster.

## Part A: The six pillars

For each pillar: what it means, its key design ideas in plain words, the questions it asks, and the risks people miss most often.

### 4. Operational excellence

**What it means:** you can run the workload, see what it is doing, respond when it breaks and keep improving it. The base of this pillar is "operations as code": infrastructure, configuration, procedures and responses written as versioned, tested code rather than clicks.

**Key design ideas:**

- Make changes small, frequent and easy to reverse.
- Automate changes and responses wherever it is safe to do so.
- Build in observability: logs, metrics and traces that answer real questions.
- Expect failure, practise your response, and learn from every incident.
- Prefer managed services so there is less to operate.

**Capabilities (the questions it asks):**

| ID | Capability | Group |
| --- | --- | --- |
| OPS01 | Observe from multiple perspectives | Operate |
| OPS02 | Derive essential insights | Operate |
| OPS03 | Adopt change flow processes with quality gates | Prepare |
| OPS04 | Mitigate deployment risks | Prepare |
| OPS05 | Establish workload supportability for production | Prepare |
| OPS06 | Create an effective event response | Operate |
| OPS07 | Learn and evolve from events | Evolve |

**Common risks:** resources built by hand in the console with no record, deployments with no way to roll back, no alarms, no runbook for "the site is down".

### 5. Security

**What it means:** protecting data, systems and accounts. After the November 2026 update, account-wide items such as the organization's identity setup sit in Cloud Foundations, and the Security pillar focuses on the workload.

**Key design ideas:**

- Use a strong identity foundation: least privilege, roles with temporary credentials, no shared or long-lived keys.
- Keep traceability: log who did what and alert on it.
- Apply security at every layer: edge, VPC, subnet, load balancer, instance, application, code.
- Protect data in transit and at rest, and keep people away from data by using tools instead of direct access.
- Prepare for security events with a plan you have practised.

**Areas it asks about:** identity and permissions for people and machines, detection of unexpected activity, protection of networks and compute, protection of data at rest and in transit, incident response, and application security (secure coding, dependency checks, secrets).

**Common risks:** no MFA on the root user, an IAM user with AdministratorAccess and old access keys, SSH open to the internet, no CloudTrail, plain HTTP on the load balancer.

### 6. Reliability

**What it means:** the workload does its job correctly and consistently, and recovers on its own from failures. The main focus is resilience.

**Key design ideas:**

- Recover from failure automatically, using health checks and replacement.
- Test how you recover, rather than hoping a backup works.
- Scale out across several small resources instead of one big one, so one failure affects only a part.
- Stop guessing capacity: let it follow demand.
- Make changes through automation.

**Capabilities, in four areas:**

| Area | Capabilities |
| --- | --- |
| Foundations | REL01 Manage service quotas and constraints. REL02 Plan your network topology. |
| Workload architecture | REL03 Design your workload service architecture. REL04 Design interactions to prevent failures. REL05 Design interactions to mitigate or withstand failures. |
| Change management | REL06 Monitor workload resources. REL07 Design your workload to adapt to changes in demand. REL08 Implement change. |
| Failure management | REL09 Back up data. REL10 Use fault isolation to protect your workload. REL11 Design your workload to withstand component failures. REL12 Test reliability. REL13 Plan for disaster recovery. |

**Common risks:** a production workload in a single Availability Zone, backups that were never restored, no Auto Scaling, a single NAT gateway that every private subnet depends on.

### 7. Performance efficiency

**What it means:** using the right resources for the job, and keeping that true as demand and AWS services change.

**Key design ideas:**

- Set performance targets from business needs and measure against them.
- Choose resource types from data, not habit, and review the choice regularly.
- Use managed and serverless services where they fit, so AWS handles the scaling.
- Experiment: load test, compare instance types, and keep what wins.

**Capabilities:** PERF01 Validate workload performance requirements. PERF02 Compute and hardware. PERF03 Data management. PERF04 Networking and content delivery. PERF05 Monitor, test, and improve workload performance.

**Common risks:** no defined target (such as "95 percent of requests under 300 ms"), burstable instances that run out of CPU credits under load, no caching, never load tested.

### 8. Cost optimization

**What it means:** delivering what the business needs at the lowest appropriate cost, and keeping it that way over time.

**Key design ideas:**

- Know what the workload should cost before it runs, and set budgets and alerts.
- Pay only for what you use: turn off what is idle and right-size what runs.
- Make spend visible and attributable with tags.
- Let AWS do undifferentiated work through managed services.
- Review cost on a schedule, because a design that was cheap last quarter drifts.

**Capabilities, in four areas:**

| Area | Capabilities |
| --- | --- |
| Effective cloud financial management | COST01 Practice cloud financial management. |
| Expenditure and usage awareness | COST02 Monitor cost and usage. COST03 Manage the lifecycle of resources. COST04 Plan for data transfer. |
| Cost-efficient resources | COST05 Evaluate cost when selecting services. COST06 Select the correct resource type, size, and number. COST07 Select the best pricing model. |
| Continuous optimization | COST08 Manage demand and supply resources. COST09 Optimize over time. COST10 Automate operations. |

**Common risks:** no budget alert, untagged resources, a NAT gateway or Elastic IP left running after practice, oversized instances, logs kept forever.

### 9. Sustainability

**What it means:** reducing the energy and resources the workload uses per unit of useful work. It overlaps a lot with cost: idle resources waste both.

**Key design ideas:**

- Measure resource use against business value, for example CPU hours per thousand orders.
- Keep utilization high: fewer, busier resources instead of many idle ones.
- Run non-production environments only when needed.
- Adopt more efficient hardware, such as Graviton instances, when it fits.
- Keep only data with business value, and move computation to the data.

**Capabilities:** measure and monitor sustainability, optimize resource provisioning, enhance workload efficiency, and optimize data and processing.

**Common risks:** lab servers left running all night, large volumes nobody uses, logs and snapshots with no expiry.

### 10. Trade-offs between pillars

The pillars sometimes pull against each other. A second NAT gateway improves reliability and costs more. A lab can accept lower reliability to save cost and energy, while a production shop should pay for it. Security and operational excellence are normally not traded away. Write each trade-off down in the review's notes, so a later review knows it was a decision and not an oversight.

## Part B: Your Mumbai lab against each pillar

This is an honest first pass at what a review of the lab is likely to find. Check each line against what you actually built, because your lab may already be ahead on some of them.

### 11. The findings at a glance

| Pillar | What the lab does now | Likely risk | Fix |
| --- | --- | --- | --- |
| Operational excellence | Built by hand in the console, few or no alarms | High | Rebuild with Terraform, add CloudWatch alarms to lab-alerts, write a short runbook |
| Security | bayazid-admin with broad rights, SSH on web-public, HTTP only, logging unknown | High | Root and user MFA, CloudTrail, Session Manager only, HTTPS on lab-alb, WAF, IMDSv2, encryption by default |
| Reliability | app-private in one Availability Zone, one NAT gateway, no Auto Scaling, backups not tested | High | Second server or Auto Scaling group in ap-south-1b behind lab-alb, AWS Backup plan, a tested restore |
| Performance efficiency | t3.micro, no target, no load test | Medium | Set a latency target, watch ALB response time and CPU credits, run a small load test |
| Cost optimization | NAT gateway and public IPs bill by the hour, tags may be missing | Medium to High | Budget lab-monthly-10usd, Project=devops-lab tag, delete NAT after practice, VPC endpoints |
| Sustainability | Servers run around the clock for a lab used in the evening | Medium | Stop instances when idle, gp3 volumes, consider Graviton (t4g), log retention |

### 12. Operational excellence fixes

1. **Put the lab in code.** Rebuild it with Terraform so every change is reviewed, versioned and repeatable. Your [Terraform guide](../04-iam-and-iac/02-terraform.md) builds the same lab.
2. **Add alarms that page you.** At minimum: ALB target 5xx errors, unhealthy host count in web-tg, and EC2 status check failed, all sending to the lab-alerts SNS topic. Your [CloudWatch guide](../03-storage-databases-monitoring/07-cloudwatch.md) has the steps.
3. **Check which alarms exist today:**

```bash
aws cloudwatch describe-alarms --region ap-south-1 --query "MetricAlarms[].[AlarmName,StateValue]" --output table
```

4. **Write a one-page runbook** for "the site does not load": check the ALB target health, then Nginx on app-private through Session Manager (sudo systemctl status nginx, sudo nginx -t), then the security groups. Keep it next to your Terraform code.
5. **Deploy through a pipeline** instead of editing files on the server, so every change can be rolled back.

### 13. Security fixes

1. **Root user MFA.** This command returns 1 when the root user has MFA:

```bash
aws iam get-account-summary --query "SummaryMap.AccountMFAEnabled"
```

2. **Least privilege for people.** Give bayazid-admin MFA, delete unused access keys, and use the CLI with temporary credentials (aws login or IAM Identity Center) rather than long-lived keys. Keep AdministratorAccess only for the lab account, never for an app.
3. **Least privilege for servers.** EC2-SSM-Role should hold only AmazonSSMManagedInstanceCore plus the exact extra actions the app needs.
4. **Close SSH.** Use Session Manager only and remove port 22 rules. Find any group that still allows port 22:

```bash
aws ec2 describe-security-groups --region ap-south-1 --filters Name=ip-permission.from-port,Values=22 --query "SecurityGroups[].[GroupName,GroupId]" --output table
```

5. **Require IMDSv2** on every instance, which blocks a common way of stealing role credentials:

```bash
aws ec2 describe-instances --region ap-south-1 --query "Reservations[].Instances[].[InstanceId,MetadataOptions.HttpTokens]" --output table
aws ec2 modify-instance-metadata-options --region ap-south-1 --instance-id <INSTANCE_ID> --http-tokens required --http-endpoint enabled
```

6. **Encrypt new EBS volumes by default** in the Region:

```bash
aws ec2 get-ebs-encryption-by-default --region ap-south-1
aws ec2 enable-ebs-encryption-by-default --region ap-south-1
```

7. **Turn on logging and detection.** Check for a CloudTrail trail, and consider GuardDuty. GuardDuty is charged by usage after any free trial, so read its pricing page before you leave it on.

```bash
aws cloudtrail describe-trails --region ap-south-1
aws guardduty list-detectors --region ap-south-1
```

8. **Encrypt traffic.** Add an HTTPS listener with an ACM certificate on lab-alb and redirect HTTP to HTTPS (your SSL guide).
9. **Protect the edge.** Attach a web ACL to lab-alb with managed rules and a rate limit. Your [WAF and Shield guide](../09-security-networking/01-waf-and-shield.md) builds lab-alb-waf.

### 14. Reliability fixes

1. **Run in at least two Availability Zones.** If app-private is your only app server, the loss of ap-south-1a takes the site down. Add a second server in private-subnet-1b, or better, an Auto Scaling group across 1a and 1b registered in web-tg. Your [load balancer guide](../02-website-on-ec2/05-load-balancer.md) covers the second subnet and target.
2. **Remove the single NAT gateway as a shared point of failure.** lab-nat lives in public-subnet-1a, so servers in 1b lose outbound access if 1a fails. For production, run one NAT gateway per Availability Zone, each with its own private route table. For a lab, accept the risk and write it in the review notes, or reduce what depends on NAT with VPC endpoints: an S3 gateway endpoint, and interface endpoints for ssm, ssmmessages and ec2messages so Session Manager works without NAT. Interface endpoints and extra NAT gateways are charged by the hour.
3. **Health checks that mean something.** Keep the /health path on Nginx, and make the app's health check confirm it can reach what it needs.
4. **Back up and restore.** Put app-private (and lab-db, if you run it) under a daily plan with the Backup=daily tag, then restore once into a test server and time it. Your [AWS Backup guide](../03-storage-databases-monitoring/06-aws-backup-and-snapshots.md) builds lab-vault and lab-daily-plan. Check what exists:

```bash
aws backup list-backup-plans --region ap-south-1
```

5. **Write down your targets.** A recovery time objective (how long the site may be down) and a recovery point objective (how much data you may lose). For the lab, "back within 1 hour, lose at most 24 hours of data" is a fair start.
6. **Test failure on purpose.** Stop app-private and watch the ALB send traffic to the second server. Without a second server, the site goes down, which is the finding.

### 15. Performance efficiency fixes

1. **Set a target**, for example 95 percent of requests answered in under 300 ms at the ALB.
2. **Measure it.** Watch the ALB TargetResponseTime metric and, on t3 instances, CPUCreditBalance. A balance that keeps falling to zero means the instance is too small or should not be burstable.
3. **Load test gently** from another instance in the VPC, for example with hey or ab, and watch the metrics while it runs.
4. **Right-size with data.** Opt in to AWS Compute Optimizer and read its EC2 recommendations after it has collected enough data.
5. **Cache** static files in Nginx, and consider CloudFront in front of lab-alb for a real site.

### 16. Cost optimization fixes

1. **Budget and alerts.** Create the lab-monthly-10usd budget with alerts. Your [Billing guide](../01-foundations/01-billing-alerts-and-cost-control.md) has the steps. Check what exists:

```bash
aws budgets describe-budgets --account-id <ACCOUNT_ID>
```

2. **Tag everything** with Project=devops-lab and activate it as a cost allocation tag, so Cost Explorer shows the lab's spend.
3. **Delete hourly resources after practice:** NAT gateway, unused Elastic IPs and public IPv4 addresses, the ALB if you are not using it, and interface endpoints. Terraform makes rebuilding them a single command.
4. **Right-size and pick the pricing model.** On-demand is right for a lab. Savings Plans only make sense for something that runs steadily for a year or more.
5. **Set log retention** on CloudWatch log groups instead of "Never expire".

### 17. Sustainability fixes

1. **Stop what is idle.** Stop app-private and web-public when you are not studying, or schedule it with an EventBridge Scheduler rule that stops them at night.
2. **Use gp3 volumes** and remove unattached volumes and old snapshots.
3. **Try Graviton.** A t4g instance runs Ubuntu and Nginx the same way and uses less energy for the same work. Test your app on Arm first.
4. **Keep only useful data.** Apply lifecycle rules to S3 and retention to logs.

## Part C: Running a review in the Well-Architected Tool

### Step 1. Open the Tool

1. Sign in to the console and choose the Region at the top right. Mumbai is the natural choice; if the Tool is not offered there, use a nearby Region. The workload record can still name ap-south-1.
2. Search for **AWS Well-Architected Tool** and open it.

### Step 2. Define the workload

1. In the left pane choose **Workloads**, then **Define workload**, then **Define workload** again from the drop-down. (**Define from review template** is for teams that review many similar workloads; skip it.)
2. Fill in the properties:

| Field | Value for your lab |
| --- | --- |
| Name | devops-lab-mumbai |
| Description | Learning lab: VPC with public and private subnets, NAT, lab-alb, app-private with Nginx, Session Manager access |
| Review owner | Your name |
| Environment | Pre-production for a lab. Choose Production if you review a live app later. |
| Regions | AWS Regions: Asia Pacific (Mumbai) |
| Account IDs | Optional. Your lab account ID. |
| Architectural diagram | Optional. A link to your diagram. |
| Trusted Advisor | Optional. Leave it off for the first review. |
| Jira | Optional. Leave it off unless you track work in Jira. |

3. Add a tag if you like (Project=devops-lab), then choose **Next**.

### Step 3. Apply a profile (optional)

A profile is a short set of questions about your business priorities, such as "reduce cost" or "improve resilience". When a workload has a profile, the improvement plan marks the risks that matter most to those priorities as Prioritized. For the first review you can skip it and choose **Next**. Try one on your second review.

### Step 4. Choose lenses

1. The **AWS Well-Architected Framework** lens is selected already. Keep it.
2. Leave the others off for now. Part D lists them; add one later when it fits.
3. Choose **Define workload**, then **Start reviewing**.

### Step 5. Answer the questions

1. Work pillar by pillar. For each question, tick only the best practices you really follow today. Ticking what you plan to do hides the risk you need to see.
2. Choose **Info** next to a best practice to read what it means, with links to AWS guidance.
3. If a question does not apply, choose **Question does not apply to this workload** and write why in **Notes**. If none of the practices are in place, choose **None of these**.
4. To exclude a single practice, choose **Mark best practice(s) that don't apply to this workload**, give a reason such as Out of Scope, and add a note.
5. Use **Notes** for decisions, for example "Single NAT gateway accepted for lab cost". Notes appear in the report.
6. Choose **Next** to move on, or **Save and exit** to stop. To continue later: **Workloads**, your workload, **Continue reviewing**.

### Step 6. Read the high and medium risks

1. Open the workload. The overview shows the count of high and medium risk issues per pillar.
2. Under **Lenses**, choose **AWS Well-Architected Framework**, then the **Improvement plan** tab.
3. Improvement items are listed high risk first. Expand **Recommended improvement items** to see which best practices to add and the guidance for each.
4. Start with high risks in security and reliability. For a lab, that usually means MFA, CloudTrail, closing SSH, a second Availability Zone and a tested backup.

### Step 7. Save a baseline milestone and a report

1. On the workload page choose **Save milestone**, name it v1-baseline, and choose **Save**.
2. Select the lens and choose **Generate report**. The PDF shows your answers, the risk counts and the suggested improvements. Keep it with your notes.

### Step 8. Set the improvement status

1. Open the workload, then the **Properties** tab.
2. Under **Workload status**, set **Improvement status** to Not Started, In Progress, Complete or Risk Acknowledged as the work moves. Risk Acknowledged means you have decided to live with the remaining risk.

### Step 9. Fix, update the answers, save the next milestone

1. Work through the backlog in Part E.
2. After each batch of fixes, open the related questions, tick the practices you now follow and add a note on what changed. Choose **Save and exit**.
3. Check the improvement plan: the risk counts should fall.
4. Save a new milestone, for example v2-multi-az, and compare it with v1-baseline on the **Milestones** tab.

### Step 10. The same steps from the CLI (optional)

Answering questions is easier in the console, but these commands help you script the rest:

```bash
aws wellarchitected create-workload --region ap-south-1 --workload-name devops-lab-mumbai --description "Mumbai learning lab" --environment PREPRODUCTION --review-owner "Your name" --aws-regions ap-south-1 --lenses wellarchitected
aws wellarchitected list-workloads --region ap-south-1
aws wellarchitected get-lens-review --region ap-south-1 --workload-id <WORKLOAD_ID> --lens-alias wellarchitected
aws wellarchitected list-lens-review-improvements --region ap-south-1 --workload-id <WORKLOAD_ID> --lens-alias wellarchitected --pillar-id reliability
aws wellarchitected create-milestone --region ap-south-1 --workload-id <WORKLOAD_ID> --milestone-name v1-baseline
```

The pillar IDs are operationalExcellence, security, reliability, performance, costOptimization and sustainability.

## Part D: Lenses

### The lens catalog

A lens adds questions for one kind of workload on top of the base framework. The Tool's lens catalog lists these:

| Lens | Use it when |
| --- | --- |
| AWS Well-Architected Framework | Always. It is the base set of questions. |
| Serverless Applications | Your workload is built on Lambda, API Gateway, Step Functions and similar services. |
| SaaS | You sell one software service to many customers (tenants). |
| Container Build | You build and ship container images, for ECS, EKS or elsewhere. |
| DevOps | You want to check your delivery practices: pipelines, testing, observability, teams. |
| Data Analytics | You run data lakes, pipelines or analytics. |
| Machine Learning | You train and serve ML models. |
| Generative AI | You build on foundation models, such as with Amazon Bedrock. |
| Migration | You are moving workloads from on-premises to AWS. |
| IoT | You connect and manage devices. |
| SAP | You run SAP on AWS. |
| Financial Services Industry | You work under banking or finance regulation. |
| Healthcare Industry | You handle health data. |
| Government | You build for the public sector. |
| Connected Mobility | You build vehicle and mobility services. |
| Mergers and Acquisitions | You are bringing two companies' cloud estates together. |

For your path, add the DevOps lens once the lab is in Terraform with a pipeline, Container Build when you move the app into containers, and Serverless Applications for anything built on Lambda. To add one: open the workload, **Edit**, tick the lens, **Save**. You can also write a custom lens for your own rules, such as a team checklist.

## Part E: Turning findings into a backlog

### Step 1. Export the risks

From the improvement plan or the PDF report, copy every high and medium risk into a list: one line per missing best practice, with its ID (for example REL10-BP01) and pillar.

### Step 2. Give each item an owner, an effort and a guide

Use the framework's own effort levels: Low (hours to days), Medium (days to weeks), High (weeks to months). Link each item to the guide that fixes it, so the item says how, not only what.

### Step 3. Order the work

1. High risks with low effort first. They remove the most risk per hour.
2. Then high risks with medium or high effort, split into smaller tasks.
3. Then medium risks.
4. For anything you choose not to fix, write the reason in the review notes and mark it Risk Acknowledged.

### Step 4. An example backlog for the lab

| Item | Pillar | Risk | Effort | Guide |
| --- | --- | --- | --- | --- |
| MFA on root and bayazid-admin | Security | High | Low | Study guide, IAM section |
| CloudTrail trail for all Regions | Security | High | Low | CloudWatch guide |
| Budget and alerts, Project tag | Cost | High | Low | Billing guide |
| Remove SSH, Session Manager only, IMDSv2 | Security | High | Low | Session Manager guide |
| Alarms to lab-alerts | Operational excellence | High | Low | CloudWatch guide |
| Daily backup plan and one tested restore | Reliability | High | Medium | AWS Backup guide |
| HTTPS on lab-alb, WAF web ACL | Security | High | Medium | SSL guide, WAF and Shield guide |
| Second Availability Zone with Auto Scaling | Reliability | High | Medium | Load balancer guide |
| Lab in Terraform with a pipeline | Operational excellence | High | High | Terraform guide, CI/CD guide |
| Latency target and load test | Performance | Medium | Low | CloudWatch guide |
| Stop servers when idle, gp3, log retention | Sustainability | Medium | Low | This guide, section 17 |
| VPC endpoints or one NAT per Availability Zone | Reliability, Cost | Medium | Medium | This guide, section 14 |

### Step 5. Put it where you plan your week

Copy the items into the task list you already use, one task per row, with the pillar and risk in the title so you can filter by them. Group them into small batches, and save a milestone in the Tool after each batch.

### Step 6. Review again on a schedule

Run a short review after each large change (a new Availability Zone, moving to containers, a new database) and at least every few months. Compare each milestone with the one before it.

## Part F: Checklist and quick reference

### Checklist

| Pillar | Check | Done |
| --- | --- | --- |
| Operational excellence | The lab can be rebuilt from code |  |
| Operational excellence | Alarms on 5xx, unhealthy targets and status checks send to lab-alerts |  |
| Operational excellence | A runbook exists for "site down" |  |
| Security | Root has MFA and no access keys |  |
| Security | People and servers have least privilege, no long-lived keys |  |
| Security | No port 22 open; Session Manager only |  |
| Security | IMDSv2 required, EBS encryption by default on |  |
| Security | CloudTrail on, HTTPS on lab-alb, WAF attached |  |
| Reliability | App servers in two or more Availability Zones behind lab-alb |  |
| Reliability | Daily backups and a restore tested this quarter |  |
| Reliability | Recovery time and recovery point targets written down |  |
| Performance efficiency | Latency target set and measured; CPU credits watched |  |
| Cost optimization | Budget with alerts; Project=devops-lab tag on everything |  |
| Cost optimization | NAT, Elastic IPs and endpoints deleted after practice |  |
| Sustainability | Idle servers stopped; gp3 volumes; log retention set |  |
| Review | Baseline milestone saved; backlog ordered; next review date set |  |

### Common mistakes

| Mistake | Better |
| --- | --- |
| Ticking practices you plan to follow | Tick only what is true today, so the plan shows real risks. |
| Trying to fix every risk at once | Fix high risks with low effort first, in small batches. |
| Marking a risk "does not apply" to make it go away | Use Risk Acknowledged with a written reason instead. |
| Doing one review and never again | Save milestones and review after big changes. |
| Copying production answers onto the lab | Set the environment correctly and note lab trade-offs. |

### Related guides

- [Billing alerts and cost control](../01-foundations/01-billing-alerts-and-cost-control.md): budgets, alerts, tags and clean-up.
- [AWS Backup and snapshots](../03-storage-databases-monitoring/06-aws-backup-and-snapshots.md): backup plans, vaults and restore tests.
- [CloudWatch monitoring](../03-storage-databases-monitoring/07-cloudwatch.md): metrics, alarms and logs.
- [Terraform on AWS](../04-iam-and-iac/02-terraform.md): the lab as code.
- [AWS WAF and Shield](../09-security-networking/01-waf-and-shield.md): protecting lab-alb.
- [Load balancer](../02-website-on-ec2/05-load-balancer.md): lab-alb, web-tg and a second Availability Zone.
- [Nginx on public and private servers](../02-website-on-ec2/01-nginx-public-and-private.md): the app server setup.

### Quick reference

```
Six pillars: operational excellence, security, reliability, performance efficiency, cost optimization, sustainability
Review flow: define workload, (profile), lens, answer, read risks, milestone, report, fix, update, new milestone
Fix order: high risk + low effort, then high risk + more effort, then medium risk
aws wellarchitected list-workloads --region ap-south-1
aws wellarchitected list-lens-review-improvements --region ap-south-1 --workload-id <WORKLOAD_ID> --lens-alias wellarchitected --pillar-id security
aws wellarchitected create-milestone --region ap-south-1 --workload-id <WORKLOAD_ID> --milestone-name v2-multi-az
```

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Advanced networking: peering, Transit Gateway, VPN and endpoints](../09-security-networking/04-advanced-networking.md) · [Phase index](README.md) · [Next: FinOps on AWS →](02-finops.md)

<!-- /github-only -->
