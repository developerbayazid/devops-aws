# AWS and DevOps Handbook

[![Website](https://img.shields.io/badge/website-devops--aws--handbooks-orange)](https://devops-aws-handbooks.vercel.app/)
[![Docs license: CC BY 4.0](https://img.shields.io/badge/docs-CC%20BY%204.0-lightgrey)](LICENSE)
[![Code license: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE-CODE)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen)](CONTRIBUTING.md)

A free, hands-on, step-by-step path to AWS and DevOps, from your first VPC to CI/CD, containers, security and AIOps. Written by **[Bayazid Hasan](https://bayazid.xyz/)**.

**📖 [Read the handbook as a documentation site](https://developerbayazid.github.io/devops-aws/)**: sidebar, search and dark mode.

**🎬 [See the visual lessons](https://devops-aws-handbooks.vercel.app/)**: the same topics with animated 3D diagrams.

**⚡ [Quick setup with the AWS practice guides](https://devops-aws-handbooks.vercel.app/practice/)**: the short, step-by-step version of each lab.

This repository holds the **full, detailed guides**. Pick the way that fits you:

| You want | Go to |
| --- | --- |
| Every detail, A to Z: why, each step, troubleshooting and clean-up | These guides, here or on the [documentation site](https://developerbayazid.github.io/devops-aws/) |
| A quick setup with only the steps | The [AWS practice guides](https://devops-aws-handbooks.vercel.app/practice/) on the handbook website (**AWS practice** in its navigation bar) |
| To see how the pieces connect | The animated [visual lessons](https://devops-aws-handbooks.vercel.app/) |

## Start here

1. Read [Step 0: the AWS networking and EC2 study guide](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md). You build the lab that every later guide uses.
2. Before building anything else, set up [billing alerts](docs/01-foundations/01-billing-alerts-and-cost-control.md).
3. Then follow the roadmap below in order. Each page links to the previous and next guide.

## Who it is for

- Developers who want to deploy and run their own applications on AWS.
- Students and people moving into DevOps or cloud work.
- Anyone who prefers building a real lab to watching slides.

You need an AWS account, a terminal and basic computer skills.

> [!WARNING]
> Some AWS resources cost money for as long as they exist. Read each guide's clean-up steps before you start, and set up billing alerts first.

## The lab

All guides build on one lab in Asia Pacific (Mumbai), `ap-south-1`, and use the same names: `lab-vpc`, `lab-alb`, `app-private`, the IAM user `bayazid-admin` and so on. These are the author's names. Replace them with your own where you like, and always replace bucket names, domains and account IDs, which must be yours.

## Roadmap

Click a guide title to read it here on GitHub, **Read** to open it on the documentation site, **Watch** to open its animated lesson, or **Practice** for the quick-setup version. Quick-setup guides cover Step 0 to Phase 4 (**–** means there is none for that topic); where a topic has no animated lesson, **Website** opens the handbook website.

<!-- roadmap:start -->

### [Step 0: Start here](docs/00-start-here/README.md)

Learn the core AWS ideas and build the Mumbai lab that every later guide uses.

| # | Guide | Documentation | Visual lesson | Quick setup |
| --- | --- | --- | --- | --- |
| 1 | [AWS networking and EC2 study guide](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md) | [Read](https://developerbayazid.github.io/devops-aws/00-start-here/01-aws-networking-and-ec2-study-guide.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/vpc-and-ec2/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/vpc-and-ec2/) |
| 2 | [AWS console build steps: IAM to EC2](docs/00-start-here/02-aws-console-build-steps.md) | [Read](https://developerbayazid.github.io/devops-aws/00-start-here/02-aws-console-build-steps.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/account-setup/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/account-setup/) |

<details>
<summary>1. AWS networking and EC2 study guide: all sections</summary>

- [Start here: how this notebook works](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#start-here-how-this-notebook-works)
- [1. IAM: users, groups, roles and permissions](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#1-iam-users-groups-roles-and-permissions)
- [2. IP addresses and CIDR, from scratch](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#2-ip-addresses-and-cidr-from-scratch)
- [3. VPC and the VPC CIDR](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#3-vpc-and-the-vpc-cidr)
- [4. Subnets: public and private](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#4-subnets-public-and-private)
- [5. Internet gateway (IGW)](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#5-internet-gateway-igw)
- [6. Route tables and subnet associations](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#6-route-tables-and-subnet-associations)
- [7. Elastic IP and NAT gateway](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#7-elastic-ip-and-nat-gateway)
- [8. Security groups and network ACLs](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#8-security-groups-and-network-acls)
- [9. Key pairs](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#9-key-pairs)
- [10. EC2: launch the public server and the private server](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#10-ec2-launch-the-public-server-and-the-private-server)
- [11. AWS CLI and SSH to the public server](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#11-aws-cli-and-ssh-to-the-public-server)
- [12. Reaching the private server](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#12-reaching-the-private-server)
- [13. Install Nginx](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#13-install-nginx)
- [14. Make the public server reachable from the internet](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#14-make-the-public-server-reachable-from-the-internet)
- [15. Costs and cleanup](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#15-costs-and-cleanup)
- [16. Troubleshooting](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#16-troubleshooting)
- [17. Glossary](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#17-glossary)
- [18. Common confusions](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#18-common-confusions)
- [19. Cheat sheet](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#19-cheat-sheet)
- [Sources](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md#sources)

</details>

<details>
<summary>2. AWS console build steps: IAM to EC2: all sections</summary>

- [Step 1: IAM users, groups, permissions and roles](docs/00-start-here/02-aws-console-build-steps.md#step-1-iam-users-groups-permissions-and-roles)
- [Step 2: Key pair (.pem file)](docs/00-start-here/02-aws-console-build-steps.md#step-2-key-pair-pem-file)
- [Step 3: VPC and its CIDR](docs/00-start-here/02-aws-console-build-steps.md#step-3-vpc-and-its-cidr)
- [Step 4: Public and private subnets](docs/00-start-here/02-aws-console-build-steps.md#step-4-public-and-private-subnets)
- [Step 5: Internet gateway](docs/00-start-here/02-aws-console-build-steps.md#step-5-internet-gateway)
- [Step 6: Route tables and subnet associations](docs/00-start-here/02-aws-console-build-steps.md#step-6-route-tables-and-subnet-associations)
- [Step 7: Elastic IP and NAT gateway](docs/00-start-here/02-aws-console-build-steps.md#step-7-elastic-ip-and-nat-gateway)
- [Step 8: Security groups](docs/00-start-here/02-aws-console-build-steps.md#step-8-security-groups)
- [Step 9: Launch EC2 servers in your VPC and subnets](docs/00-start-here/02-aws-console-build-steps.md#step-9-launch-ec2-servers-in-your-vpc-and-subnets)
- [Step 10: Install Nginx and open the website](docs/00-start-here/02-aws-console-build-steps.md#step-10-install-nginx-and-open-the-website)

</details>

### [Phase 1: Foundations](docs/01-foundations/README.md)

Set up cost safety, then learn to work on a server.

| # | Guide | Documentation | Visual lesson | Quick setup |
| --- | --- | --- | --- | --- |
| 1 | [Billing alerts and cost control on AWS](docs/01-foundations/01-billing-alerts-and-cost-control.md) | [Read](https://developerbayazid.github.io/devops-aws/01-foundations/01-billing-alerts-and-cost-control.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/billing-alerts/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/billing-alerts/) |
| 2 | [Linux commands for AWS EC2 servers](docs/01-foundations/02-linux-commands-for-ec2.md) | [Read](https://developerbayazid.github.io/devops-aws/01-foundations/02-linux-commands-for-ec2.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/linux-commands/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/linux-commands/) |
| 3 | [Bash scripting and Git](docs/01-foundations/03-bash-scripting-and-git.md) | [Read](https://developerbayazid.github.io/devops-aws/01-foundations/03-bash-scripting-and-git.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/bash-and-git/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/bash-and-git/) |

<details>
<summary>1. Billing alerts and cost control on AWS: all sections</summary>

- [Before you start](docs/01-foundations/01-billing-alerts-and-cost-control.md#before-you-start)
- [Part A: Alerts before money is spent](docs/01-foundations/01-billing-alerts-and-cost-control.md#part-a-alerts-before-money-is-spent)
- [Part B: See where the money goes](docs/01-foundations/01-billing-alerts-and-cost-control.md#part-b-see-where-the-money-goes)
- [Part C: Cost traps in a learning lab](docs/01-foundations/01-billing-alerts-and-cost-control.md#part-c-cost-traps-in-a-learning-lab)
- [Part D: Clean-up habits](docs/01-foundations/01-billing-alerts-and-cost-control.md#part-d-clean-up-habits)
- [Troubleshooting](docs/01-foundations/01-billing-alerts-and-cost-control.md#troubleshooting)
- [Quick reference](docs/01-foundations/01-billing-alerts-and-cost-control.md#quick-reference)
- [Related guides](docs/01-foundations/01-billing-alerts-and-cost-control.md#related-guides)

</details>

<details>
<summary>2. Linux commands for AWS EC2 servers: all sections</summary>

- [1. Connecting to the server](docs/01-foundations/02-linux-commands-for-ec2.md#1-connecting-to-the-server)
- [2. System information](docs/01-foundations/02-linux-commands-for-ec2.md#2-system-information)
- [3. Files and directories](docs/01-foundations/02-linux-commands-for-ec2.md#3-files-and-directories)
- [4. Reading, searching and editing files](docs/01-foundations/02-linux-commands-for-ec2.md#4-reading-searching-and-editing-files)
- [5. Permissions and ownership](docs/01-foundations/02-linux-commands-for-ec2.md#5-permissions-and-ownership)
- [6. Users and sudo](docs/01-foundations/02-linux-commands-for-ec2.md#6-users-and-sudo)
- [7. Installing software](docs/01-foundations/02-linux-commands-for-ec2.md#7-installing-software)
- [8. Services and logs](docs/01-foundations/02-linux-commands-for-ec2.md#8-services-and-logs)
- [9. Processes, CPU, memory and disk space](docs/01-foundations/02-linux-commands-for-ec2.md#9-processes-cpu-memory-and-disk-space)
- [10. Networking](docs/01-foundations/02-linux-commands-for-ec2.md#10-networking)
- [11. Disks and EBS volumes](docs/01-foundations/02-linux-commands-for-ec2.md#11-disks-and-ebs-volumes)
- [12. Nginx web server](docs/01-foundations/02-linux-commands-for-ec2.md#12-nginx-web-server)
- [13. Host firewall and security groups](docs/01-foundations/02-linux-commands-for-ec2.md#13-host-firewall-and-security-groups)
- [14. Instance metadata (IMDSv2)](docs/01-foundations/02-linux-commands-for-ec2.md#14-instance-metadata-imdsv2)
- [15. AWS CLI on the instance](docs/01-foundations/02-linux-commands-for-ec2.md#15-aws-cli-on-the-instance)
- [16. Shell, environment and history](docs/01-foundations/02-linux-commands-for-ec2.md#16-shell-environment-and-history)
- [17. Scheduled jobs (cron)](docs/01-foundations/02-linux-commands-for-ec2.md#17-scheduled-jobs-cron)
- [18. Long-running work (tmux and screen)](docs/01-foundations/02-linux-commands-for-ec2.md#18-long-running-work-tmux-and-screen)
- [19. Swap and system limits](docs/01-foundations/02-linux-commands-for-ec2.md#19-swap-and-system-limits)
- [20. Git on the server](docs/01-foundations/02-linux-commands-for-ec2.md#20-git-on-the-server)
- [21. Log rotation](docs/01-foundations/02-linux-commands-for-ec2.md#21-log-rotation)
- [22. Common problems and the first command to run](docs/01-foundations/02-linux-commands-for-ec2.md#22-common-problems-and-the-first-command-to-run)

</details>

<details>
<summary>3. Bash scripting and Git: all sections</summary>

- [Before you start](docs/01-foundations/03-bash-scripting-and-git.md#before-you-start)
- [Part A: Bash scripting basics](docs/01-foundations/03-bash-scripting-and-git.md#part-a-bash-scripting-basics)
- [Part B: Practical scripts for your lab](docs/01-foundations/03-bash-scripting-and-git.md#part-b-practical-scripts-for-your-lab)
- [Part C: Git basics](docs/01-foundations/03-bash-scripting-and-git.md#part-c-git-basics)
- [Troubleshooting](docs/01-foundations/03-bash-scripting-and-git.md#troubleshooting)
- [Quick reference](docs/01-foundations/03-bash-scripting-and-git.md#quick-reference)
- [Related guides](docs/01-foundations/03-bash-scripting-and-git.md#related-guides)

</details>

### [Phase 2: Run a website on EC2](docs/02-website-on-ec2/README.md)

Put a real site on your lab servers, reach them safely, add a name and HTTPS, and spread traffic.

| # | Guide | Documentation | Visual lesson | Quick setup |
| --- | --- | --- | --- | --- |
| 1 | [Nginx on public and private servers](docs/02-website-on-ec2/01-nginx-public-and-private.md) | [Read](https://developerbayazid.github.io/devops-aws/02-website-on-ec2/01-nginx-public-and-private.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/nginx-public-private/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/nginx-public-private/) |
| 2 | [AWS Session Manager: zero-trust access to EC2](docs/02-website-on-ec2/02-session-manager.md) | [Read](https://developerbayazid.github.io/devops-aws/02-website-on-ec2/02-session-manager.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/session-manager/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/session-manager/) |
| 3 | [Route 53 setup guide](docs/02-website-on-ec2/03-route-53.md) | [Read](https://developerbayazid.github.io/devops-aws/02-website-on-ec2/03-route-53.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/route-53-domain/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/route-53-domain/) |
| 4 | [SSL certificate setup](docs/02-website-on-ec2/04-ssl-certificates.md) | [Read](https://developerbayazid.github.io/devops-aws/02-website-on-ec2/04-ssl-certificates.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/ssl-certificates/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/ssl-certificates/) |
| 5 | [Application Load Balancer setup](docs/02-website-on-ec2/05-load-balancer.md) | [Read](https://developerbayazid.github.io/devops-aws/02-website-on-ec2/05-load-balancer.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/load-balancer/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/load-balancer/) |
| 6 | [Three-tier app on a single EC2 instance](docs/02-website-on-ec2/06-three-tier-app.md) | [Read](https://developerbayazid.github.io/devops-aws/02-website-on-ec2/06-three-tier-app.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/three-tier-one-server/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/three-tier-one-server/) |

<details>
<summary>1. Nginx on public and private servers: all sections</summary>

- [Part A: Nginx on a public server](docs/02-website-on-ec2/01-nginx-public-and-private.md#part-a-nginx-on-a-public-server)
- [Part B: Nginx on a private server](docs/02-website-on-ec2/01-nginx-public-and-private.md#part-b-nginx-on-a-private-server)
- [Part C: Hardening, testing and troubleshooting](docs/02-website-on-ec2/01-nginx-public-and-private.md#part-c-hardening-testing-and-troubleshooting)

</details>

<details>
<summary>2. AWS Session Manager: zero-trust access to EC2: all sections</summary>

- [How Session Manager works](docs/02-website-on-ec2/02-session-manager.md#how-session-manager-works)
- [What you need](docs/02-website-on-ec2/02-session-manager.md#what-you-need)
- [Setup steps in order](docs/02-website-on-ec2/02-session-manager.md#setup-steps-in-order)
- [Troubleshooting a server that doesn't show as managed](docs/02-website-on-ec2/02-session-manager.md#troubleshooting-a-server-that-doesnt-show-as-managed)
- [Clean-up after a lab](docs/02-website-on-ec2/02-session-manager.md#clean-up-after-a-lab)
- [Related guides](docs/02-website-on-ec2/02-session-manager.md#related-guides)

</details>

<details>
<summary>3. Route 53 setup guide: all sections</summary>

- [Contents](docs/02-website-on-ec2/03-route-53.md#contents)
- [1. How DNS and Route 53 fit together](docs/02-website-on-ec2/03-route-53.md#1-how-dns-and-route-53-fit-together)
- [2. Hosted zones: public and private](docs/02-website-on-ec2/03-route-53.md#2-hosted-zones-public-and-private)
- [3. Get a domain into Route 53](docs/02-website-on-ec2/03-route-53.md#3-get-a-domain-into-route-53)
- [4. Record types you will use](docs/02-website-on-ec2/03-route-53.md#4-record-types-you-will-use)
- [5. Point your domain at an EC2 server with an Elastic IP](docs/02-website-on-ec2/03-route-53.md#5-point-your-domain-at-an-ec2-server-with-an-elastic-ip)
- [6. Point your domain at a load balancer with an alias record](docs/02-website-on-ec2/03-route-53.md#6-point-your-domain-at-a-load-balancer-with-an-alias-record)
- [7. Private hosted zone for internal names inside the VPC](docs/02-website-on-ec2/03-route-53.md#7-private-hosted-zone-for-internal-names-inside-the-vpc)
- [8. Routing policies, in brief](docs/02-website-on-ec2/03-route-53.md#8-routing-policies-in-brief)
- [9. Health checks and failover, in brief](docs/02-website-on-ec2/03-route-53.md#9-health-checks-and-failover-in-brief)
- [10. DNS validation for an SSL certificate (ACM)](docs/02-website-on-ec2/03-route-53.md#10-dns-validation-for-an-ssl-certificate-acm)
- [11. Test with dig](docs/02-website-on-ec2/03-route-53.md#11-test-with-dig)
- [12. Cost notes](docs/02-website-on-ec2/03-route-53.md#12-cost-notes)
- [13. Clean up](docs/02-website-on-ec2/03-route-53.md#13-clean-up)
- [14. Common problems](docs/02-website-on-ec2/03-route-53.md#14-common-problems)
- [Related docs](docs/02-website-on-ec2/03-route-53.md#related-docs)

</details>

<details>
<summary>4. SSL certificate setup: all sections</summary>

- [Which method to pick](docs/02-website-on-ec2/04-ssl-certificates.md#which-method-to-pick)
- [Before you start](docs/02-website-on-ec2/04-ssl-certificates.md#before-you-start)
- [Method A: Let's Encrypt with Certbot on EC2 and Nginx](docs/02-website-on-ec2/04-ssl-certificates.md#method-a-lets-encrypt-with-certbot-on-ec2-and-nginx)
- [Method B: ACM certificate on a load balancer or CloudFront](docs/02-website-on-ec2/04-ssl-certificates.md#method-b-acm-certificate-on-a-load-balancer-or-cloudfront)
- [Method C: ACM exportable certificate on EC2](docs/02-website-on-ec2/04-ssl-certificates.md#method-c-acm-exportable-certificate-on-ec2)
- [Common errors and fixes](docs/02-website-on-ec2/04-ssl-certificates.md#common-errors-and-fixes)
- [Quick reference](docs/02-website-on-ec2/04-ssl-certificates.md#quick-reference)
- [Related guides](docs/02-website-on-ec2/04-ssl-certificates.md#related-guides)

</details>

<details>
<summary>5. Application Load Balancer setup: all sections</summary>

- [ALB, NLB and Gateway Load Balancer in brief](docs/02-website-on-ec2/05-load-balancer.md#alb-nlb-and-gateway-load-balancer-in-brief)
- [The target architecture](docs/02-website-on-ec2/05-load-balancer.md#the-target-architecture)
- [Step 1: Add a second Availability Zone to the VPC](docs/02-website-on-ec2/05-load-balancer.md#step-1-add-a-second-availability-zone-to-the-vpc)
- [Step 2: Create the security groups](docs/02-website-on-ec2/05-load-balancer.md#step-2-create-the-security-groups)
- [Step 3: Launch two web servers in the private subnets](docs/02-website-on-ec2/05-load-balancer.md#step-3-launch-two-web-servers-in-the-private-subnets)
- [Step 4: Create the target group and health check](docs/02-website-on-ec2/05-load-balancer.md#step-4-create-the-target-group-and-health-check)
- [Step 5: Create the Application Load Balancer](docs/02-website-on-ec2/05-load-balancer.md#step-5-create-the-application-load-balancer)
- [Step 6: Test over HTTP](docs/02-website-on-ec2/05-load-balancer.md#step-6-test-over-http)
- [Step 7: Add HTTPS with an ACM certificate and redirect HTTP to HTTPS](docs/02-website-on-ec2/05-load-balancer.md#step-7-add-https-with-an-acm-certificate-and-redirect-http-to-https)
- [Step 8: Point your domain at the ALB with a Route 53 alias](docs/02-website-on-ec2/05-load-balancer.md#step-8-point-your-domain-at-the-alb-with-a-route-53-alias)
- [Step 9: Listener rules: path and host routing](docs/02-website-on-ec2/05-load-balancer.md#step-9-listener-rules-path-and-host-routing)
- [Step 10: Add an Auto Scaling group (brief)](docs/02-website-on-ec2/05-load-balancer.md#step-10-add-an-auto-scaling-group-brief)
- [Troubleshooting unhealthy targets and 5xx errors](docs/02-website-on-ec2/05-load-balancer.md#troubleshooting-unhealthy-targets-and-5xx-errors)
- [Useful AWS CLI commands](docs/02-website-on-ec2/05-load-balancer.md#useful-aws-cli-commands)
- [Cost notes and clean-up](docs/02-website-on-ec2/05-load-balancer.md#cost-notes-and-clean-up)
- [Quick checklist](docs/02-website-on-ec2/05-load-balancer.md#quick-checklist)

</details>

<details>
<summary>6. Three-tier app on a single EC2 instance: all sections</summary>

- [Part A: Build the three tiers](docs/02-website-on-ec2/06-three-tier-app.md#part-a-build-the-three-tiers)
- [Part B: The same stack with Docker Compose](docs/02-website-on-ec2/06-three-tier-app.md#part-b-the-same-stack-with-docker-compose)
- [Part C: Limits, next steps and troubleshooting](docs/02-website-on-ec2/06-three-tier-app.md#part-c-limits-next-steps-and-troubleshooting)

</details>

### [Phase 3: Storage, databases and monitoring](docs/03-storage-databases-monitoring/README.md)

Move data to managed services, back it up, and watch everything you built.

| # | Guide | Documentation | Visual lesson | Quick setup |
| --- | --- | --- | --- | --- |
| 1 | [S3 and CloudFront](docs/03-storage-databases-monitoring/01-s3-and-cloudfront.md) | [Read](https://developerbayazid.github.io/devops-aws/03-storage-databases-monitoring/01-s3-and-cloudfront.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/s3-cloudfront/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/s3-cloudfront/) |
| 2 | [RDS](docs/03-storage-databases-monitoring/02-rds.md) | [Read](https://developerbayazid.github.io/devops-aws/03-storage-databases-monitoring/02-rds.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/rds/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/rds/) |
| 3 | [Secrets Manager](docs/03-storage-databases-monitoring/03-secrets-manager.md) | [Read](https://developerbayazid.github.io/devops-aws/03-storage-databases-monitoring/03-secrets-manager.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/secrets-manager/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/secrets-manager/) |
| 4 | [DynamoDB](docs/03-storage-databases-monitoring/04-dynamodb.md) | [Read](https://developerbayazid.github.io/devops-aws/03-storage-databases-monitoring/04-dynamodb.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/dynamodb/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/dynamodb/) |
| 5 | [ElastiCache](docs/03-storage-databases-monitoring/05-elasticache.md) | [Read](https://developerbayazid.github.io/devops-aws/03-storage-databases-monitoring/05-elasticache.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/elasticache/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/elasticache/) |
| 6 | [AWS Backup and snapshots](docs/03-storage-databases-monitoring/06-aws-backup-and-snapshots.md) | [Read](https://developerbayazid.github.io/devops-aws/03-storage-databases-monitoring/06-aws-backup-and-snapshots.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/aws-backup/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/aws-backup/) |
| 7 | [CloudWatch monitoring](docs/03-storage-databases-monitoring/07-cloudwatch.md) | [Read](https://developerbayazid.github.io/devops-aws/03-storage-databases-monitoring/07-cloudwatch.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/cloudwatch/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/cloudwatch/) |

<details>
<summary>1. S3 and CloudFront: all sections</summary>

- [Part A: S3 basics](docs/03-storage-databases-monitoring/01-s3-and-cloudfront.md#part-a-s3-basics)
- [Part B: A static website from S3 alone (quick test)](docs/03-storage-databases-monitoring/01-s3-and-cloudfront.md#part-b-a-static-website-from-s3-alone-quick-test)
- [Part C: CloudFront in front of a private bucket](docs/03-storage-databases-monitoring/01-s3-and-cloudfront.md#part-c-cloudfront-in-front-of-a-private-bucket)
- [Part D: HTTPS and your own domain](docs/03-storage-databases-monitoring/01-s3-and-cloudfront.md#part-d-https-and-your-own-domain)
- [Part E: Running it](docs/03-storage-databases-monitoring/01-s3-and-cloudfront.md#part-e-running-it)

</details>

<details>
<summary>2. RDS: all sections</summary>

- [1. RDS or a database on EC2](docs/03-storage-databases-monitoring/02-rds.md#1-rds-or-a-database-on-ec2)
- [2. Choose the engine](docs/03-storage-databases-monitoring/02-rds.md#2-choose-the-engine)
- [3. The plan](docs/03-storage-databases-monitoring/02-rds.md#3-the-plan)
- [4. Before you start](docs/03-storage-databases-monitoring/02-rds.md#4-before-you-start)
- [Step 1. Create the database security group](docs/03-storage-databases-monitoring/02-rds.md#step-1-create-the-database-security-group)
- [Step 2. Create the DB subnet group](docs/03-storage-databases-monitoring/02-rds.md#step-2-create-the-db-subnet-group)
- [Step 3. Create a parameter group](docs/03-storage-databases-monitoring/02-rds.md#step-3-create-a-parameter-group)
- [Step 4. Create the database](docs/03-storage-databases-monitoring/02-rds.md#step-4-create-the-database)
- [Step 5. Connect from the private server](docs/03-storage-databases-monitoring/02-rds.md#step-5-connect-from-the-private-server)
- [Step 6. Keep the password in Secrets Manager](docs/03-storage-databases-monitoring/02-rds.md#step-6-keep-the-password-in-secrets-manager)
- [Step 7. Connect from your laptop without opening the database](docs/03-storage-databases-monitoring/02-rds.md#step-7-connect-from-your-laptop-without-opening-the-database)
- [5. Multi-AZ and read replicas](docs/03-storage-databases-monitoring/02-rds.md#5-multi-az-and-read-replicas)
- [6. Backups and snapshots](docs/03-storage-databases-monitoring/02-rds.md#6-backups-and-snapshots)
- [7. Monitoring](docs/03-storage-databases-monitoring/02-rds.md#7-monitoring)
- [8. Costs, free tier and clean-up](docs/03-storage-databases-monitoring/02-rds.md#8-costs-free-tier-and-clean-up)
- [9. Common errors](docs/03-storage-databases-monitoring/02-rds.md#9-common-errors)
- [10. Quick reference](docs/03-storage-databases-monitoring/02-rds.md#10-quick-reference)
- [11. Related guides](docs/03-storage-databases-monitoring/02-rds.md#11-related-guides)

</details>

<details>
<summary>3. Secrets Manager: all sections</summary>

- [1. Why secrets don't belong in code or .env files](docs/03-storage-databases-monitoring/03-secrets-manager.md#1-why-secrets-dont-belong-in-code-or-env-files)
- [2. Secrets Manager or SSM Parameter Store](docs/03-storage-databases-monitoring/03-secrets-manager.md#2-secrets-manager-or-ssm-parameter-store)
- [3. The plan](docs/03-storage-databases-monitoring/03-secrets-manager.md#3-the-plan)
- [Step 1. Create a KMS key for your secrets (optional)](docs/03-storage-databases-monitoring/03-secrets-manager.md#step-1-create-a-kms-key-for-your-secrets-optional)
- [Step 2. Create a secret in the console](docs/03-storage-databases-monitoring/03-secrets-manager.md#step-2-create-a-secret-in-the-console)
- [Step 3. Create and update secrets with the CLI](docs/03-storage-databases-monitoring/03-secrets-manager.md#step-3-create-and-update-secrets-with-the-cli)
- [Step 4. Let only the app server's role read its secrets](docs/03-storage-databases-monitoring/03-secrets-manager.md#step-4-let-only-the-app-servers-role-read-its-secrets)
- [Step 5. Reach Secrets Manager from private subnets without the internet (optional)](docs/03-storage-databases-monitoring/03-secrets-manager.md#step-5-reach-secrets-manager-from-private-subnets-without-the-internet-optional)
- [Step 6. Read secrets from your app](docs/03-storage-databases-monitoring/03-secrets-manager.md#step-6-read-secrets-from-your-app)
- [Step 7. Rotate the appuser password automatically](docs/03-storage-databases-monitoring/03-secrets-manager.md#step-7-rotate-the-appuser-password-automatically)
- [Step 8. Secrets in ECS task definitions (brief)](docs/03-storage-databases-monitoring/03-secrets-manager.md#step-8-secrets-in-ecs-task-definitions-brief)
- [Step 9. Secrets in GitHub Actions (brief)](docs/03-storage-databases-monitoring/03-secrets-manager.md#step-9-secrets-in-github-actions-brief)
- [4. Resource policies and cross-account access](docs/03-storage-databases-monitoring/03-secrets-manager.md#4-resource-policies-and-cross-account-access)
- [5. Auditing with CloudTrail](docs/03-storage-databases-monitoring/03-secrets-manager.md#5-auditing-with-cloudtrail)
- [6. Deleting and restoring a secret](docs/03-storage-databases-monitoring/03-secrets-manager.md#6-deleting-and-restoring-a-secret)
- [7. Costs and clean-up](docs/03-storage-databases-monitoring/03-secrets-manager.md#7-costs-and-clean-up)
- [8. Common errors](docs/03-storage-databases-monitoring/03-secrets-manager.md#8-common-errors)
- [9. Quick reference](docs/03-storage-databases-monitoring/03-secrets-manager.md#9-quick-reference)
- [10. Related guides](docs/03-storage-databases-monitoring/03-secrets-manager.md#10-related-guides)

</details>

<details>
<summary>4. DynamoDB: all sections</summary>

- [Part A: Understand DynamoDB first](docs/03-storage-databases-monitoring/04-dynamodb.md#part-a-understand-dynamodb-first)
- [Part B: Create the table](docs/03-storage-databases-monitoring/04-dynamodb.md#part-b-create-the-table)
- [Part C: Let app-private reach DynamoDB privately](docs/03-storage-databases-monitoring/04-dynamodb.md#part-c-let-app-private-reach-dynamodb-privately)
- [Part D: Read and write data from the CLI](docs/03-storage-databases-monitoring/04-dynamodb.md#part-d-read-and-write-data-from-the-cli)
- [Part E: Use DynamoDB from your app on app-private](docs/03-storage-databases-monitoring/04-dynamodb.md#part-e-use-dynamodb-from-your-app-on-app-private)
- [Part F: Secondary indexes](docs/03-storage-databases-monitoring/04-dynamodb.md#part-f-secondary-indexes)
- [Part G: TTL and Streams](docs/03-storage-databases-monitoring/04-dynamodb.md#part-g-ttl-and-streams)
- [Part H: Backups and recovery](docs/03-storage-databases-monitoring/04-dynamodb.md#part-h-backups-and-recovery)
- [Part I: Monitoring and throttling](docs/03-storage-databases-monitoring/04-dynamodb.md#part-i-monitoring-and-throttling)
- [Costs and clean-up](docs/03-storage-databases-monitoring/04-dynamodb.md#costs-and-clean-up)
- [Troubleshooting](docs/03-storage-databases-monitoring/04-dynamodb.md#troubleshooting)
- [Quick reference](docs/03-storage-databases-monitoring/04-dynamodb.md#quick-reference)
- [What else DynamoDB can do](docs/03-storage-databases-monitoring/04-dynamodb.md#what-else-dynamodb-can-do)
- [Related guides](docs/03-storage-databases-monitoring/04-dynamodb.md#related-guides)

</details>

<details>
<summary>5. ElastiCache: all sections</summary>

- [Part A: The basics](docs/03-storage-databases-monitoring/05-elasticache.md#part-a-the-basics)
- [Part B: Network and access](docs/03-storage-databases-monitoring/05-elasticache.md#part-b-network-and-access)
- [Part C: Create the cache](docs/03-storage-databases-monitoring/05-elasticache.md#part-c-create-the-cache)
- [Part D: Connect from app-private](docs/03-storage-databases-monitoring/05-elasticache.md#part-d-connect-from-app-private)
- [Part E: Use it from your app](docs/03-storage-databases-monitoring/05-elasticache.md#part-e-use-it-from-your-app)
- [Part F: Run it](docs/03-storage-databases-monitoring/05-elasticache.md#part-f-run-it)
- [Part G: Costs, clean-up and fixes](docs/03-storage-databases-monitoring/05-elasticache.md#part-g-costs-clean-up-and-fixes)

</details>

<details>
<summary>6. AWS Backup and snapshots: all sections</summary>

- [Part A: EBS snapshots and AMIs](docs/03-storage-databases-monitoring/06-aws-backup-and-snapshots.md#part-a-ebs-snapshots-and-amis)
- [Part B: Scheduled snapshots with Data Lifecycle Manager](docs/03-storage-databases-monitoring/06-aws-backup-and-snapshots.md#part-b-scheduled-snapshots-with-data-lifecycle-manager)
- [Part C: RDS backups](docs/03-storage-databases-monitoring/06-aws-backup-and-snapshots.md#part-c-rds-backups)
- [Part D: AWS Backup, one plan for everything](docs/03-storage-databases-monitoring/06-aws-backup-and-snapshots.md#part-d-aws-backup-one-plan-for-everything)
- [Part E: S3 versioning and replication (brief)](docs/03-storage-databases-monitoring/06-aws-backup-and-snapshots.md#part-e-s3-versioning-and-replication-brief)
- [Part F: Restore, test, monitor and clean up](docs/03-storage-databases-monitoring/06-aws-backup-and-snapshots.md#part-f-restore-test-monitor-and-clean-up)

</details>

<details>
<summary>7. CloudWatch monitoring: all sections</summary>

- [Part A: Metrics](docs/03-storage-databases-monitoring/07-cloudwatch.md#part-a-metrics)
- [Part B: Logs](docs/03-storage-databases-monitoring/07-cloudwatch.md#part-b-logs)
- [Part C: Alarms and email notifications](docs/03-storage-databases-monitoring/07-cloudwatch.md#part-c-alarms-and-email-notifications)
- [Part D: Dashboards and EventBridge](docs/03-storage-databases-monitoring/07-cloudwatch.md#part-d-dashboards-and-eventbridge)
- [Part E: Costs, clean-up and troubleshooting](docs/03-storage-databases-monitoring/07-cloudwatch.md#part-e-costs-clean-up-and-troubleshooting)

</details>

### [Phase 4: IAM and infrastructure as code](docs/04-iam-and-iac/README.md)

Understand permissions properly, then build the lab from code.

| # | Guide | Documentation | Visual lesson | Quick setup |
| --- | --- | --- | --- | --- |
| 1 | [AWS IAM in depth](docs/04-iam-and-iac/01-iam-in-depth.md) | [Read](https://developerbayazid.github.io/devops-aws/04-iam-and-iac/01-iam-in-depth.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/iam-in-depth/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/iam-in-depth/) |
| 2 | [Terraform on AWS](docs/04-iam-and-iac/02-terraform.md) | [Read](https://developerbayazid.github.io/devops-aws/04-iam-and-iac/02-terraform.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/terraform/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/terraform/) |
| 3 | [Ansible on AWS](docs/04-iam-and-iac/03-ansible.md) | [Read](https://developerbayazid.github.io/devops-aws/04-iam-and-iac/03-ansible.html) | [Watch](https://devops-aws-handbooks.vercel.app/lessons/ansible/) | [Practice](https://devops-aws-handbooks.vercel.app/practice/ansible/) |

<details>
<summary>1. AWS IAM in depth: all sections</summary>

- [Part A: How IAM decides](docs/04-iam-and-iac/01-iam-in-depth.md#part-a-how-iam-decides)
- [Part B: Hands-on in your lab](docs/04-iam-and-iac/01-iam-in-depth.md#part-b-hands-on-in-your-lab)
- [Part C: Credentials, identity and housekeeping](docs/04-iam-and-iac/01-iam-in-depth.md#part-c-credentials-identity-and-housekeeping)

</details>

<details>
<summary>2. Terraform on AWS: all sections</summary>

- [Part A: Basics and setup](docs/04-iam-and-iac/02-terraform.md#part-a-basics-and-setup)
- [Part B: The building blocks](docs/04-iam-and-iac/02-terraform.md#part-b-the-building-blocks)
- [Part C: Build your lab as code](docs/04-iam-and-iac/02-terraform.md#part-c-build-your-lab-as-code)
- [Part D: State, modules and environments](docs/04-iam-and-iac/02-terraform.md#part-d-state-modules-and-environments)
- [Part E: Quality, CI and troubleshooting](docs/04-iam-and-iac/02-terraform.md#part-e-quality-ci-and-troubleshooting)

</details>

<details>
<summary>3. Ansible on AWS: all sections</summary>

- [Part A: Set up the control machine](docs/04-iam-and-iac/03-ansible.md#part-a-set-up-the-control-machine)
- [Part B: Inventory, the list of servers](docs/04-iam-and-iac/03-ansible.md#part-b-inventory-the-list-of-servers)
- [Part C: Reach app-private with no SSH keys and no port 22](docs/04-iam-and-iac/03-ansible.md#part-c-reach-app-private-with-no-ssh-keys-and-no-port-22)
- [Part D: Ad-hoc commands and your first playbook](docs/04-iam-and-iac/03-ansible.md#part-d-ad-hoc-commands-and-your-first-playbook)
- [Part E: Secrets, safe runs and automation](docs/04-iam-and-iac/03-ansible.md#part-e-secrets-safe-runs-and-automation)
- [Part F: Troubleshooting and reference](docs/04-iam-and-iac/03-ansible.md#part-f-troubleshooting-and-reference)

</details>

### [Phase 5: Containers](docs/05-containers/README.md)

Package your app once and run it the same way everywhere.

| # | Guide | Documentation | Visual lesson | Quick setup |
| --- | --- | --- | --- | --- |
| 1 | [Docker on AWS](docs/05-containers/01-docker.md) | [Read](https://developerbayazid.github.io/devops-aws/05-containers/01-docker.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |
| 2 | [Kubernetes basics](docs/05-containers/02-kubernetes-basics.md) | [Read](https://developerbayazid.github.io/devops-aws/05-containers/02-kubernetes-basics.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |
| 3 | [ECS and EKS](docs/05-containers/03-ecs-and-eks.md) | [Read](https://developerbayazid.github.io/devops-aws/05-containers/03-ecs-and-eks.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |

<details>
<summary>1. Docker on AWS: all sections</summary>

- [Part A: Install Docker and learn the basics](docs/05-containers/01-docker.md#part-a-install-docker-and-learn-the-basics)
- [Part B: Build your own images](docs/05-containers/01-docker.md#part-b-build-your-own-images)
- [Part C: Data, networks and Docker Compose](docs/05-containers/01-docker.md#part-c-data-networks-and-docker-compose)
- [Part D: Store images in ECR and run them on the private server](docs/05-containers/01-docker.md#part-d-store-images-in-ecr-and-run-them-on-the-private-server)
- [Part E: Security, clean-up and troubleshooting](docs/05-containers/01-docker.md#part-e-security-clean-up-and-troubleshooting)

</details>

<details>
<summary>2. Kubernetes basics: all sections</summary>

- [Part A: Set up a practice cluster](docs/05-containers/02-kubernetes-basics.md#part-a-set-up-a-practice-cluster)
- [Part B: The core objects, one at a time](docs/05-containers/02-kubernetes-basics.md#part-b-the-core-objects-one-at-a-time)
- [Part C: Sample app, end to end](docs/05-containers/02-kubernetes-basics.md#part-c-sample-app-end-to-end)
- [Part D: Reference](docs/05-containers/02-kubernetes-basics.md#part-d-reference)

</details>

<details>
<summary>3. ECS and EKS: all sections</summary>

- [Part A: Amazon ECS with Fargate](docs/05-containers/03-ecs-and-eks.md#part-a-amazon-ecs-with-fargate)
- [Part B: Amazon EKS](docs/05-containers/03-ecs-and-eks.md#part-b-amazon-eks)
- [Part C: Clean-up, troubleshooting and reference](docs/05-containers/03-ecs-and-eks.md#part-c-clean-up-troubleshooting-and-reference)

</details>

### [Phase 6: CI/CD and GitOps](docs/06-cicd-gitops/README.md)

Ship every change automatically and the same way each time.

| # | Guide | Documentation | Visual lesson | Quick setup |
| --- | --- | --- | --- | --- |
| 1 | [CI/CD with GitHub Actions](docs/06-cicd-gitops/01-github-actions.md) | [Read](https://developerbayazid.github.io/devops-aws/06-cicd-gitops/01-github-actions.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |
| 2 | [Jenkins](docs/06-cicd-gitops/02-jenkins.md) | [Read](https://developerbayazid.github.io/devops-aws/06-cicd-gitops/02-jenkins.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |
| 3 | [Helm and Argo CD on EKS](docs/06-cicd-gitops/03-helm-and-argo-cd.md) | [Read](https://developerbayazid.github.io/devops-aws/06-cicd-gitops/03-helm-and-argo-cd.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |

<details>
<summary>1. CI/CD with GitHub Actions: all sections</summary>

- [Part A: Put the app on GitHub and run CI](docs/06-cicd-gitops/01-github-actions.md#part-a-put-the-app-on-github-and-run-ci)
- [Part B: Connect GitHub to AWS without keys (OIDC)](docs/06-cicd-gitops/01-github-actions.md#part-b-connect-github-to-aws-without-keys-oidc)
- [Part C: Build, push and deploy](docs/06-cicd-gitops/01-github-actions.md#part-c-build-push-and-deploy)
- [Part D: Rollback, caching and other options](docs/06-cicd-gitops/01-github-actions.md#part-d-rollback-caching-and-other-options)
- [Part E: Security, costs and troubleshooting](docs/06-cicd-gitops/01-github-actions.md#part-e-security-costs-and-troubleshooting)

</details>

<details>
<summary>2. Jenkins: all sections</summary>

- [Part A: What Jenkins is](docs/06-cicd-gitops/02-jenkins.md#part-a-what-jenkins-is)
- [Part B: Install Jenkins on EC2](docs/06-cicd-gitops/02-jenkins.md#part-b-install-jenkins-on-ec2)
- [Part C: Credentials and jobs](docs/06-cicd-gitops/02-jenkins.md#part-c-credentials-and-jobs)
- [Part D: Rollback, agents and shared libraries](docs/06-cicd-gitops/02-jenkins.md#part-d-rollback-agents-and-shared-libraries)
- [Part E: Backups, security and upkeep](docs/06-cicd-gitops/02-jenkins.md#part-e-backups-security-and-upkeep)
- [Part F: Troubleshooting and reference](docs/06-cicd-gitops/02-jenkins.md#part-f-troubleshooting-and-reference)

</details>

<details>
<summary>3. Helm and Argo CD on EKS: all sections</summary>

- [Part A: Helm](docs/06-cicd-gitops/03-helm-and-argo-cd.md#part-a-helm)
- [Part B: Argo CD and GitOps](docs/06-cicd-gitops/03-helm-and-argo-cd.md#part-b-argo-cd-and-gitops)
- [Part C: From CI to the cluster](docs/06-cicd-gitops/03-helm-and-argo-cd.md#part-c-from-ci-to-the-cluster)
- [Part D: Secrets and access control](docs/06-cicd-gitops/03-helm-and-argo-cd.md#part-d-secrets-and-access-control)
- [Part E: Clean-up, troubleshooting and reference](docs/06-cicd-gitops/03-helm-and-argo-cd.md#part-e-clean-up-troubleshooting-and-reference)

</details>

### [Phase 7: Serverless and event-driven](docs/07-serverless/README.md)

Build apps with no servers to patch, where events trigger the work.

| # | Guide | Documentation | Visual lesson | Quick setup |
| --- | --- | --- | --- | --- |
| 1 | [AWS Lambda](docs/07-serverless/01-lambda.md) | [Read](https://developerbayazid.github.io/devops-aws/07-serverless/01-lambda.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |
| 2 | [SQS and SNS](docs/07-serverless/02-sqs-and-sns.md) | [Read](https://developerbayazid.github.io/devops-aws/07-serverless/02-sqs-and-sns.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |
| 3 | [Serverless architecture](docs/07-serverless/03-serverless-architecture.md) | [Read](https://developerbayazid.github.io/devops-aws/07-serverless/03-serverless-architecture.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |

<details>
<summary>1. AWS Lambda: all sections</summary>

- [Part A: What Lambda is](docs/07-serverless/01-lambda.md#part-a-what-lambda-is)
- [Part B: Your first function](docs/07-serverless/01-lambda.md#part-b-your-first-function)
- [Part C: Triggers](docs/07-serverless/01-lambda.md#part-c-triggers)
- [Part D: Lambda inside your VPC](docs/07-serverless/01-lambda.md#part-d-lambda-inside-your-vpc)
- [Part E: Packaging and releases](docs/07-serverless/01-lambda.md#part-e-packaging-and-releases)
- [Part F: Running it well](docs/07-serverless/01-lambda.md#part-f-running-it-well)

</details>

<details>
<summary>2. SQS and SNS: all sections</summary>

- [Names used in this guide](docs/07-serverless/02-sqs-and-sns.md#names-used-in-this-guide)
- [Part A: Queues and pub/sub](docs/07-serverless/02-sqs-and-sns.md#part-a-queues-and-pubsub)
- [Part B: SQS step by step](docs/07-serverless/02-sqs-and-sns.md#part-b-sqs-step-by-step)
- [Part C: SNS step by step](docs/07-serverless/02-sqs-and-sns.md#part-c-sns-step-by-step)
- [Part D: Trigger Lambda from SQS](docs/07-serverless/02-sqs-and-sns.md#part-d-trigger-lambda-from-sqs)
- [Part E: Monitoring, access and clean-up](docs/07-serverless/02-sqs-and-sns.md#part-e-monitoring-access-and-clean-up)
- [Troubleshooting](docs/07-serverless/02-sqs-and-sns.md#troubleshooting)
- [Quick reference](docs/07-serverless/02-sqs-and-sns.md#quick-reference)
- [Related guides](docs/07-serverless/02-sqs-and-sns.md#related-guides)

</details>

<details>
<summary>3. Serverless architecture: all sections</summary>

- [Part A: What serverless means](docs/07-serverless/03-serverless-architecture.md#part-a-what-serverless-means)
- [Part B: Set up your laptop](docs/07-serverless/03-serverless-architecture.md#part-b-set-up-your-laptop)
- [Part C: Write the app](docs/07-serverless/03-serverless-architecture.md#part-c-write-the-app)
- [Part D: Test locally, then deploy](docs/07-serverless/03-serverless-architecture.md#part-d-test-locally-then-deploy)
- [Part E: Deploy with GitHub Actions](docs/07-serverless/03-serverless-architecture.md#part-e-deploy-with-github-actions)
- [Part F: Run it well](docs/07-serverless/03-serverless-architecture.md#part-f-run-it-well)

</details>

### [Phase 8: Observability and reliability](docs/08-observability-reliability/README.md)

Measure how reliable your service is and learn from failures.

| # | Guide | Documentation | Visual lesson | Quick setup |
| --- | --- | --- | --- | --- |
| 1 | [Prometheus and Grafana](docs/08-observability-reliability/01-prometheus-and-grafana.md) | [Read](https://developerbayazid.github.io/devops-aws/08-observability-reliability/01-prometheus-and-grafana.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |
| 2 | [Site reliability engineering (SRE)](docs/08-observability-reliability/02-sre.md) | [Read](https://developerbayazid.github.io/devops-aws/08-observability-reliability/02-sre.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |

<details>
<summary>1. Prometheus and Grafana: all sections</summary>

- [Part A: Prometheus on EC2](docs/08-observability-reliability/01-prometheus-and-grafana.md#part-a-prometheus-on-ec2)
- [Part B: Grafana](docs/08-observability-reliability/01-prometheus-and-grafana.md#part-b-grafana)
- [Part C: Kubernetes and AWS managed options](docs/08-observability-reliability/01-prometheus-and-grafana.md#part-c-kubernetes-and-aws-managed-options)
- [Part D: Security, troubleshooting and clean-up](docs/08-observability-reliability/01-prometheus-and-grafana.md#part-d-security-troubleshooting-and-clean-up)

</details>

<details>
<summary>2. Site reliability engineering (SRE): all sections</summary>

- [Part A: The ideas](docs/08-observability-reliability/02-sre.md#part-a-the-ideas)
- [Part B: Hands-on on your lab](docs/08-observability-reliability/02-sre.md#part-b-hands-on-on-your-lab)
- [Part C: Troubleshooting, clean-up and reference](docs/08-observability-reliability/02-sre.md#part-c-troubleshooting-clean-up-and-reference)

</details>

### [Phase 9: Security, governance and advanced networking](docs/09-security-networking/README.md)

Protect what you built and grow from one account and VPC to many.

| # | Guide | Documentation | Visual lesson | Quick setup |
| --- | --- | --- | --- | --- |
| 1 | [AWS WAF and Shield](docs/09-security-networking/01-waf-and-shield.md) | [Read](https://developerbayazid.github.io/devops-aws/09-security-networking/01-waf-and-shield.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |
| 2 | [DevSecOps](docs/09-security-networking/02-devsecops.md) | [Read](https://developerbayazid.github.io/devops-aws/09-security-networking/02-devsecops.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |
| 3 | [AWS Organizations and multi-account setup](docs/09-security-networking/03-aws-organizations.md) | [Read](https://developerbayazid.github.io/devops-aws/09-security-networking/03-aws-organizations.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |
| 4 | [Advanced networking: peering, Transit Gateway, VPN and endpoints](docs/09-security-networking/04-advanced-networking.md) | [Read](https://developerbayazid.github.io/devops-aws/09-security-networking/04-advanced-networking.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |

<details>
<summary>1. AWS WAF and Shield: all sections</summary>

- [Part A: What WAF and Shield do](docs/09-security-networking/01-waf-and-shield.md#part-a-what-waf-and-shield-do)
- [Part B: Create the web ACL and attach it to lab-alb](docs/09-security-networking/01-waf-and-shield.md#part-b-create-the-web-acl-and-attach-it-to-lab-alb)
- [Part C: Your own rules](docs/09-security-networking/01-waf-and-shield.md#part-c-your-own-rules)
- [Part D: Useful AWS CLI commands](docs/09-security-networking/01-waf-and-shield.md#part-d-useful-aws-cli-commands)
- [Part E: WAF on CloudFront, and Firewall Manager](docs/09-security-networking/01-waf-and-shield.md#part-e-waf-on-cloudfront-and-firewall-manager)
- [Part F: Costs, clean-up and troubleshooting](docs/09-security-networking/01-waf-and-shield.md#part-f-costs-clean-up-and-troubleshooting)
- [Quick checklist](docs/09-security-networking/01-waf-and-shield.md#quick-checklist)

</details>

<details>
<summary>2. DevSecOps: all sections</summary>

- [Part A: Security checks in the pipeline](docs/09-security-networking/02-devsecops.md#part-a-security-checks-in-the-pipeline)
- [Part B: AWS security services](docs/09-security-networking/02-devsecops.md#part-b-aws-security-services)
- [Part C: Hardening app-private](docs/09-security-networking/02-devsecops.md#part-c-hardening-app-private)
- [Part D: Costs, troubleshooting and next steps](docs/09-security-networking/02-devsecops.md#part-d-costs-troubleshooting-and-next-steps)

</details>

<details>
<summary>3. AWS Organizations and multi-account setup: all sections</summary>

- [Part A: The ideas](docs/09-security-networking/03-aws-organizations.md#part-a-the-ideas)
- [Part B: Create the organization](docs/09-security-networking/03-aws-organizations.md#part-b-create-the-organization)
- [Part C: Sign in with IAM Identity Center](docs/09-security-networking/03-aws-organizations.md#part-c-sign-in-with-iam-identity-center)
- [Part D: Guardrails with service control policies](docs/09-security-networking/03-aws-organizations.md#part-d-guardrails-with-service-control-policies)
- [Part E: One bill and central services](docs/09-security-networking/03-aws-organizations.md#part-e-one-bill-and-central-services)
- [Part F: Keep it safe](docs/09-security-networking/03-aws-organizations.md#part-f-keep-it-safe)
- [Part G: Clean up](docs/09-security-networking/03-aws-organizations.md#part-g-clean-up)
- [Troubleshooting](docs/09-security-networking/03-aws-organizations.md#troubleshooting)
- [Quick reference](docs/09-security-networking/03-aws-organizations.md#quick-reference)
- [Related guides](docs/09-security-networking/03-aws-organizations.md#related-guides)

</details>

<details>
<summary>4. Advanced networking: peering, Transit Gateway, VPN and endpoints: all sections</summary>

- [Part A: The ideas](docs/09-security-networking/04-advanced-networking.md#part-a-the-ideas)
- [Part B: Hands-on in the Mumbai lab](docs/09-security-networking/04-advanced-networking.md#part-b-hands-on-in-the-mumbai-lab)
- [Part C: Clean-up, troubleshooting and reference](docs/09-security-networking/04-advanced-networking.md#part-c-clean-up-troubleshooting-and-reference)

</details>

### [Phase 10: Architecture and cost](docs/10-architecture-cost/README.md)

Judge your whole setup, then manage its cost as a habit.

| # | Guide | Documentation | Visual lesson | Quick setup |
| --- | --- | --- | --- | --- |
| 1 | [AWS Well-Architected Framework](docs/10-architecture-cost/01-well-architected.md) | [Read](https://developerbayazid.github.io/devops-aws/10-architecture-cost/01-well-architected.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |
| 2 | [FinOps on AWS](docs/10-architecture-cost/02-finops.md) | [Read](https://developerbayazid.github.io/devops-aws/10-architecture-cost/02-finops.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |

<details>
<summary>1. AWS Well-Architected Framework: all sections</summary>

- [Part A: The six pillars](docs/10-architecture-cost/01-well-architected.md#part-a-the-six-pillars)
- [Part B: Your Mumbai lab against each pillar](docs/10-architecture-cost/01-well-architected.md#part-b-your-mumbai-lab-against-each-pillar)
- [Part C: Running a review in the Well-Architected Tool](docs/10-architecture-cost/01-well-architected.md#part-c-running-a-review-in-the-well-architected-tool)
- [Part D: Lenses](docs/10-architecture-cost/01-well-architected.md#part-d-lenses)
- [Part E: Turning findings into a backlog](docs/10-architecture-cost/01-well-architected.md#part-e-turning-findings-into-a-backlog)
- [Part F: Checklist and quick reference](docs/10-architecture-cost/01-well-architected.md#part-f-checklist-and-quick-reference)

</details>

<details>
<summary>2. FinOps on AWS: all sections</summary>

- [Part A: What FinOps is](docs/10-architecture-cost/02-finops.md#part-a-what-finops-is)
- [Part B: Roles and who owns cost](docs/10-architecture-cost/02-finops.md#part-b-roles-and-who-owns-cost)
- [Part C: Inform, see where the money goes](docs/10-architecture-cost/02-finops.md#part-c-inform-see-where-the-money-goes)
- [Part D: Optimize, pay for less and pay less per unit](docs/10-architecture-cost/02-finops.md#part-d-optimize-pay-for-less-and-pay-less-per-unit)
- [Part E: Operate, make it a monthly habit](docs/10-architecture-cost/02-finops.md#part-e-operate-make-it-a-monthly-habit)
- [Troubleshooting](docs/10-architecture-cost/02-finops.md#troubleshooting)
- [Quick reference](docs/10-architecture-cost/02-finops.md#quick-reference)
- [FinOps checklist](docs/10-architecture-cost/02-finops.md#finops-checklist)
- [Related guides](docs/10-architecture-cost/02-finops.md#related-guides)

</details>

### [Phase 11: Specialised topics](docs/11-specialised/README.md)

Apply everything to machine learning and to AI help in operations.

| # | Guide | Documentation | Visual lesson | Quick setup |
| --- | --- | --- | --- | --- |
| 1 | [MLOps on AWS](docs/11-specialised/01-mlops.md) | [Read](https://developerbayazid.github.io/devops-aws/11-specialised/01-mlops.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |
| 2 | [AIOps and agentic DevOps](docs/11-specialised/02-aiops-and-agentic-devops.md) | [Read](https://developerbayazid.github.io/devops-aws/11-specialised/02-aiops-and-agentic-devops.html) | [Website](https://devops-aws-handbooks.vercel.app/) | – |

<details>
<summary>1. MLOps on AWS: all sections</summary>

- [Part A: What MLOps is](docs/11-specialised/01-mlops.md#part-a-what-mlops-is)
- [Part B: Train and track the model on your laptop](docs/11-specialised/01-mlops.md#part-b-train-and-track-the-model-on-your-laptop)
- [Part C: Data and models in S3](docs/11-specialised/01-mlops.md#part-c-data-and-models-in-s3)
- [Part D: Serve the model as a container](docs/11-specialised/01-mlops.md#part-d-serve-the-model-as-a-container)
- [Part E: Run the model behind lab-alb](docs/11-specialised/01-mlops.md#part-e-run-the-model-behind-lab-alb)
- [Part F: CI/CD with GitHub Actions](docs/11-specialised/01-mlops.md#part-f-cicd-with-github-actions)
- [Part G: Monitoring and retraining](docs/11-specialised/01-mlops.md#part-g-monitoring-and-retraining)
- [Part H: The managed path with SageMaker AI](docs/11-specialised/01-mlops.md#part-h-the-managed-path-with-sagemaker-ai)
- [Part I: Foundation models with Amazon Bedrock](docs/11-specialised/01-mlops.md#part-i-foundation-models-with-amazon-bedrock)
- [Costs and clean-up](docs/11-specialised/01-mlops.md#costs-and-clean-up)
- [Troubleshooting](docs/11-specialised/01-mlops.md#troubleshooting)
- [Quick reference](docs/11-specialised/01-mlops.md#quick-reference)
- [Related guides](docs/11-specialised/01-mlops.md#related-guides)

</details>

<details>
<summary>2. AIOps and agentic DevOps: all sections</summary>

- [Part A: AIOps on your lab](docs/11-specialised/02-aiops-and-agentic-devops.md#part-a-aiops-on-your-lab)
- [Part B: Agentic DevOps with guardrails](docs/11-specialised/02-aiops-and-agentic-devops.md#part-b-agentic-devops-with-guardrails)
- [Part C: Costs, clean-up and troubleshooting](docs/11-specialised/02-aiops-and-agentic-devops.md#part-c-costs-clean-up-and-troubleshooting)

</details>

<!-- roadmap:end -->

## Contributing

Corrections and improvements are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md). To report a security problem, see [SECURITY.md](SECURITY.md).

## License

Copyright © 2026 [Bayazid Hasan](https://bayazid.xyz/).

- Guides and other written text: [Creative Commons Attribution 4.0](LICENSE). Share and adapt them, and credit Bayazid Hasan.
- Commands, code blocks, configuration, scripts and the build tools: [MIT](LICENSE-CODE).
- A guide page mixes both: its text is CC BY 4.0 and its code blocks are MIT. [Licensing](LICENSING.md) lists which license applies to which file and how to give credit.

## Contributing

Anyone can help, from fixing a typo to adding a missing step. Use **Suggest a change on GitHub** at the bottom of any documentation page, or read [CONTRIBUTING.md](CONTRIBUTING.md). Please also read the [Code of Conduct](CODE_OF_CONDUCT.md) and report security problems as described in [SECURITY.md](SECURITY.md).

AWS and the names of other products are trademarks of their owners. This project is not affiliated with or endorsed by Amazon Web Services.
