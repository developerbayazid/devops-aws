# AWS and DevOps Handbook

[![Website](https://img.shields.io/badge/website-devops--aws--handbooks-orange)](https://devops-aws-handbooks.vercel.app/)
[![Docs license: CC BY 4.0](https://img.shields.io/badge/docs-CC%20BY%204.0-lightgrey)](LICENSE)
[![Code license: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE-CODE)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen)](CONTRIBUTING.md)

A free, hands-on, step-by-step path to AWS and DevOps, from your first VPC to CI/CD, containers, security and AIOps. Written by **Bayazid Hasan**.

**📖 [Read the handbook as a documentation site](https://developerbayazid.github.io/devops-aws/)**: sidebar, search and dark mode.

**🎬 [See the visual lessons](https://devops-aws-handbooks.vercel.app/)**: the same topics with animated 3D diagrams.

This repository holds the **full, detailed guides**. Read them here or on the documentation site, and open the visual lessons when you want to see how the pieces connect.

[![A diagram from the visual lessons](docs/public/visual-lesson.png)](https://devops-aws-handbooks.vercel.app/lessons/vpc-and-ec2/)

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

Guides are published phase by phase.

<!-- roadmap:start -->

### [Step 0: Start here](docs/00-start-here/README.md)

Learn the core AWS ideas and build the Mumbai lab that every later guide uses.

| # | Guide | Status | Website |
| --- | --- | --- | --- |
| 1 | [AWS networking and EC2 study guide](docs/00-start-here/01-aws-networking-and-ec2-study-guide.md) | ✅ Ready | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/vpc-and-ec2/) |
| 2 | [AWS console build steps: IAM to EC2](docs/00-start-here/02-aws-console-build-steps.md) | ✅ Ready | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/account-setup/) |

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

| # | Guide | Status | Website |
| --- | --- | --- | --- |
| 1 | [Billing alerts and cost control on AWS](docs/01-foundations/01-billing-alerts-and-cost-control.md) | ✅ Ready | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/billing-alerts/) |
| 2 | [Linux commands for AWS EC2 servers](docs/01-foundations/02-linux-commands-for-ec2.md) | ✅ Ready | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/linux-commands/) |
| 3 | [Bash scripting and Git](docs/01-foundations/03-bash-scripting-and-git.md) | ✅ Ready | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/bash-and-git/) |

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

| # | Guide | Status | Website |
| --- | --- | --- | --- |
| 1 | Nginx on public and private servers | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/nginx-public-private/) |
| 2 | AWS Session Manager: zero-trust access to EC2 | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/session-manager/) |
| 3 | Route 53 setup guide | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/route-53-domain/) |
| 4 | SSL certificate setup | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/ssl-certificates/) |
| 5 | Application Load Balancer setup | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/load-balancer/) |
| 6 | Three-tier app on a single EC2 instance | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/three-tier-one-server/) |

### [Phase 3: Storage, databases and monitoring](docs/03-storage-databases-monitoring/README.md)

Move data to managed services, back it up, and watch everything you built.

| # | Guide | Status | Website |
| --- | --- | --- | --- |
| 1 | S3 and CloudFront | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/s3-cloudfront/) |
| 2 | RDS | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/rds/) |
| 3 | Secrets Manager | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/secrets-manager/) |
| 4 | DynamoDB | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/dynamodb/) |
| 5 | ElastiCache | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/elasticache/) |
| 6 | AWS Backup and snapshots | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/aws-backup/) |
| 7 | CloudWatch monitoring | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/cloudwatch/) |

### [Phase 4: IAM and infrastructure as code](docs/04-iam-and-iac/README.md)

Understand permissions properly, then build the lab from code.

| # | Guide | Status | Website |
| --- | --- | --- | --- |
| 1 | AWS IAM in depth | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/iam-in-depth/) |
| 2 | Terraform on AWS | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/terraform/) |
| 3 | Ansible on AWS | 📝 Planned | [Visual lesson](https://devops-aws-handbooks.vercel.app/lessons/ansible/) |

### [Phase 5: Containers](docs/05-containers/README.md)

Package your app once and run it the same way everywhere.

| # | Guide | Status | Website |
| --- | --- | --- | --- |
| 1 | Docker on AWS | 📝 Planned | Coming soon |
| 2 | Kubernetes basics | 📝 Planned | Coming soon |
| 3 | ECS and EKS | 📝 Planned | Coming soon |

### [Phase 6: CI/CD and GitOps](docs/06-cicd-gitops/README.md)

Ship every change automatically and the same way each time.

| # | Guide | Status | Website |
| --- | --- | --- | --- |
| 1 | CI/CD with GitHub Actions | 📝 Planned | Coming soon |
| 2 | Jenkins | 📝 Planned | Coming soon |
| 3 | Helm and Argo CD on EKS | 📝 Planned | Coming soon |

### [Phase 7: Serverless and event-driven](docs/07-serverless/README.md)

Build apps with no servers to patch, where events trigger the work.

| # | Guide | Status | Website |
| --- | --- | --- | --- |
| 1 | AWS Lambda | 📝 Planned | Coming soon |
| 2 | SQS and SNS | 📝 Planned | Coming soon |
| 3 | Serverless architecture | 📝 Planned | Coming soon |

### [Phase 8: Observability and reliability](docs/08-observability-reliability/README.md)

Measure how reliable your service is and learn from failures.

| # | Guide | Status | Website |
| --- | --- | --- | --- |
| 1 | Prometheus and Grafana | 📝 Planned | Coming soon |
| 2 | Site reliability engineering (SRE) | 📝 Planned | Coming soon |

### [Phase 9: Security, governance and advanced networking](docs/09-security-networking/README.md)

Protect what you built and grow from one account and VPC to many.

| # | Guide | Status | Website |
| --- | --- | --- | --- |
| 1 | AWS WAF and Shield | 📝 Planned | Coming soon |
| 2 | DevSecOps | 📝 Planned | Coming soon |
| 3 | AWS Organizations and multi-account setup | 📝 Planned | Coming soon |
| 4 | Advanced networking: peering, Transit Gateway, VPN and endpoints | 📝 Planned | Coming soon |

### [Phase 10: Architecture and cost](docs/10-architecture-cost/README.md)

Judge your whole setup, then manage its cost as a habit.

| # | Guide | Status | Website |
| --- | --- | --- | --- |
| 1 | AWS Well-Architected Framework | 📝 Planned | Coming soon |
| 2 | FinOps on AWS | 📝 Planned | Coming soon |

### [Phase 11: Specialised topics](docs/11-specialised/README.md)

Apply everything to machine learning and to AI help in operations.

| # | Guide | Status | Website |
| --- | --- | --- | --- |
| 1 | MLOps on AWS | 📝 Planned | Coming soon |
| 2 | AIOps and agentic DevOps | 📝 Planned | Coming soon |

<!-- roadmap:end -->

## Contributing

Corrections and improvements are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md). To report a security problem, see [SECURITY.md](SECURITY.md).

## License

Copyright © 2026 Bayazid Hasan.

- Guides, diagrams and other text: [Creative Commons Attribution 4.0](LICENSE). Share and adapt them, and credit Bayazid Hasan.
- Code, commands, configuration and scripts: [MIT](LICENSE-CODE).

AWS and the names of other products are trademarks of their owners. This project is not affiliated with or endorsed by Amazon Web Services.
