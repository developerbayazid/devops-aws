<!-- github-only -->

[Home](../../README.md) / [Phase 4: IAM and infrastructure as code](README.md) / Terraform on AWS

[← Previous: AWS IAM in depth](01-iam-in-depth.md) · [Phase index](README.md) · [Next: Ansible on AWS →](03-ansible.md)

<!-- /github-only -->

# Terraform on AWS

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/terraform/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/terraform/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 2 of 3** in Phase 4: IAM and infrastructure as code\
> **Know first:** The lab from the study guide, IAM in depth and Git.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Part A: Basics and setup](#part-a-basics-and-setup)
  - [1. What infrastructure as code means](#1-what-infrastructure-as-code-means)
  - [2. Install Terraform](#2-install-terraform)
  - [3. Install and set up the AWS CLI](#3-install-and-set-up-the-aws-cli)
  - [4. Make the project folder](#4-make-the-project-folder)
- [Part B: The building blocks](#part-b-the-building-blocks)
  - [5. Providers and versions](#5-providers-and-versions)
  - [6. Resources](#6-resources)
  - [7. Variables](#7-variables)
  - [8. Locals](#8-locals)
  - [9. Data sources](#9-data-sources)
  - [10. Outputs](#10-outputs)
  - [11. The workflow: init, plan, apply, destroy](#11-the-workflow-init-plan-apply-destroy)
- [Part C: Build your lab as code](#part-c-build-your-lab-as-code)
  - [Step 12. Network: VPC, subnets, gateways and route tables](#step-12-network-vpc-subnets-gateways-and-route-tables)
  - [Step 13. Security groups](#step-13-security-groups)
  - [Step 14. IAM role for Session Manager](#step-14-iam-role-for-session-manager)
  - [Step 15. EC2 servers with Nginx](#step-15-ec2-servers-with-nginx)
  - [Step 16. Application Load Balancer](#step-16-application-load-balancer)
  - [Step 17. Build it](#step-17-build-it)
  - [Step 18. Test it](#step-18-test-it)
  - [Step 19. Make a change the Terraform way](#step-19-make-a-change-the-terraform-way)
  - [Step 20. Adopt something you built by hand (import)](#step-20-adopt-something-you-built-by-hand-import)
- [Part D: State, modules and environments](#part-d-state-modules-and-environments)
  - [Step 21. Remote state in S3 with locking](#step-21-remote-state-in-s3-with-locking)
  - [Step 22. Read and fix state](#step-22-read-and-fix-state)
  - [Step 23. Modules](#step-23-modules)
  - [Step 24. Workspaces and environments](#step-24-workspaces-and-environments)
- [Part E: Quality, CI and troubleshooting](#part-e-quality-ci-and-troubleshooting)
  - [Step 25. Format, validate and check](#step-25-format-validate-and-check)
  - [Step 26. Terraform in CI (short version)](#step-26-terraform-in-ci-short-version)
  - [Step 27. Troubleshooting](#step-27-troubleshooting)
  - [Step 28. Clean up](#step-28-clean-up)
  - [29. Related guides](#29-related-guides)
  - [30. Quick reference](#30-quick-reference)

<!-- /github-only -->

This guide builds your whole AWS lab again, but as code. Instead of clicking through the console, you write the VPC, subnets, gateways, route tables, security groups, IAM role, servers and load balancer in Terraform files, then one command creates all of it and another removes all of it. The names and CIDRs match the lab you built by hand, so you can compare the two side by side.

- **Region:** ap-south-1 (Mumbai)
- **VPC:** lab-vpc, 10.0.0.0/16
- **Public subnets:** public-subnet-1a (10.0.1.0/24) and public-subnet-1b (10.0.3.0/24)
- **Private subnets:** private-subnet-1a (10.0.2.0/24) and private-subnet-1b (10.0.4.0/24)
- **Gateways:** lab-igw, and lab-nat with the Elastic IP nat-eip in public-subnet-1a
- **Route tables:** public-rt and private-rt
- **Security groups:** public-web-sg, private-app-sg, alb-sg, web-target-sg
- **Servers:** web-public (public) and app-private (private, 10.0.2.15), Ubuntu 24.04, key pair lab-key, role EC2-SSM-Role
- **Load balancer:** lab-alb with target group web-tg and health check path /health

Versions checked on December 15, 2026: the Terraform documentation lists v1.17.x as the latest release, and the AWS provider is on the 6.x line. The code below asks for Terraform 1.10 or newer and AWS provider 6.x.

## Part A: Basics and setup

### 1. What infrastructure as code means

Infrastructure as code (IaC) means you describe servers and networks in text files instead of creating them by hand. Terraform reads those files, compares them with what already exists in AWS, and makes only the changes needed to match.

|  | Console (what you did) | Terraform |
| --- | --- | --- |
| **How you build** | Clicks, one screen at a time | Text files, one command |
| **Repeat it in another region or account** | Click everything again | Change one variable and apply |
| **See what changed and who changed it** | Hard to tell | Git history of the files |
| **Remove everything after practice** | Delete each part in the right order | terraform destroy |
| **Review before a change** | Not possible | terraform plan shows every change first |

Terraform keeps a **state file** (terraform.tfstate) that records which real AWS resource belongs to which block in your code. That file is how Terraform knows what it created. Part C covers keeping it safe.

### 2. Install Terraform

**Ubuntu 24.04 (on your laptop, WSL, or an EC2 server):**

```bash
sudo apt update && sudo apt install -y gnupg software-properties-common wget
wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(grep -oP '(?<=UBUNTU_CODENAME=).*' /etc/os-release || lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install -y terraform
terraform -version
```

The line reads your processor type and Ubuntu release by itself, so it works on Ubuntu 24.04 and 22.04, on Intel, AMD and Arm.

**macOS (Homebrew):**

```bash
brew tap hashicorp/tap
brew install hashicorp/tap/terraform
```

**Windows:**

```
winget install Hashicorp.Terraform
```

**Editor:** install the HashiCorp Terraform extension in VS Code. It colors the code, completes resource names and formats the file when you save.

### 3. Install and set up the AWS CLI

Terraform uses the same credentials as the AWS CLI. Install the CLI (Linux, x86):

```bash
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip
unzip awscliv2.zip
sudo ./aws/install
aws --version
```

Give it credentials for your IAM user bayazid-admin. In the console: IAM, Users, bayazid-admin, Security credentials, Create access key, choose Command Line Interface. Then:

```bash
aws configure
# AWS Access Key ID:     paste it
# AWS Secret Access Key: paste it
# Default region name:   ap-south-1
# Default output format: json

aws sts get-caller-identity    # should print your account and bayazid-admin
```

Never put access keys inside .tf files or commit them to Git. Terraform finds them in ~/.aws/credentials by itself. If you use several accounts, add a profile with aws configure --profile lab and set profile = "lab" in the provider block.

### 4. Make the project folder

```bash
mkdir -p ~/terraform/aws-lab && cd ~/terraform/aws-lab
git init
```

Add a .gitignore file so the state, the provider downloads and secret variable files never reach Git:

```
.terraform/
*.tfstate
*.tfstate.*
*.tfvars
!example.tfvars
crash.log
```

Commit .terraform.lock.hcl. It pins the exact provider version so every machine uses the same one.

The finished project has these files. Terraform reads every .tf file in the folder together, so the split is only for you:

| File | What goes in it |
| --- | --- |
| **versions.tf** | Required Terraform and provider versions |
| **providers.tf** | The AWS provider and its region |
| **variables.tf** | Inputs such as region, CIDRs and your IP |
| **terraform.tfvars** | Your values for those inputs |
| **locals.tf** | Values worked out once and reused, such as subnet maps and tags |
| **data.tf** | Lookups of things that already exist, such as the Ubuntu image |
| **network.tf** | VPC, subnets, gateways and route tables |
| **security.tf** | Security groups and their rules |
| **iam.tf** | The EC2 role for Session Manager |
| **compute.tf** | The two EC2 servers |
| **alb.tf** | Load balancer, target group and listener |
| **outputs.tf** | Values printed after apply, such as the public IP |
| **backend.tf** | Where the state file is kept (Part C) |

## Part B: The building blocks

### 5. Providers and versions

A provider is the plugin that talks to one platform's API. For AWS it is hashicorp/aws.

**versions.tf:**

```hcl
terraform {
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}
```

"~\> 6.0" means any 6.x version, but never 7.0, which could bring breaking changes.

**providers.tf:**

```hcl
provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project   = "aws-lab"
      ManagedBy = "terraform"
      Owner     = "bayazid"
    }
  }
}
```

default_tags puts these tags on every resource the provider creates, so in the console you can see at a glance what Terraform built.

### 6. Resources

A resource block is one thing in AWS. It has a type (aws_vpc), a local name you choose (lab), and arguments:

```hcl
resource "aws_vpc" "lab" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = {
    Name = "lab-vpc"
  }
}
```

Other blocks refer to it as aws_vpc.lab.id. Those references also tell Terraform the build order: anything that uses aws_vpc.lab.id waits until the VPC exists.

### 7. Variables

Variables are the inputs you can change without touching the code.

**variables.tf:**

```hcl
variable "region" {
  description = "AWS region for the lab"
  type        = string
  default     = "ap-south-1"
}

variable "project" {
  description = "Prefix for resource names"
  type        = string
  default     = "lab"
}

variable "vpc_cidr" {
  type    = string
  default = "10.0.0.0/16"
}

variable "my_ip_cidr" {
  description = "Your home IP with /32, allowed to SSH to web-public"
  type        = string

  validation {
    condition     = can(cidrhost(var.my_ip_cidr, 0))
    error_message = "Use CIDR form, for example 203.0.113.10/32."
  }
}

variable "instance_type" {
  type    = string
  default = "t3.micro"
}

variable "key_name" {
  description = "Existing EC2 key pair for SSH"
  type        = string
  default     = "lab-key"
}
```

**terraform.tfvars** (your own values; Terraform loads this file by itself):

```
my_ip_cidr = "203.0.113.10/32"
```

Find your IP with curl https://checkip.amazonaws.com and add /32. A variable with no default, like my_ip_cidr, must get a value from terraform.tfvars, from -var on the command line, or Terraform asks for it when you run plan.

### 8. Locals

Locals are values you work out once and reuse. Here they hold the four subnets as maps, so one resource block can create all of them.

**locals.tf:**

```hcl
locals {
  public_subnets = {
    "1a" = { cidr = "10.0.1.0/24", az = "ap-south-1a" }
    "1b" = { cidr = "10.0.3.0/24", az = "ap-south-1b" }
  }

  private_subnets = {
    "1a" = { cidr = "10.0.2.0/24", az = "ap-south-1a" }
    "1b" = { cidr = "10.0.4.0/24", az = "ap-south-1b" }
  }

  app_private_ip = "10.0.2.15"
}
```

If you change region, change the az values too (for example us-east-1a).

### 9. Data sources

A data source reads something that already exists instead of creating it. Here it finds the newest official Ubuntu 24.04 image in Mumbai, so you never copy an AMI ID by hand.

**data.tf:**

```hcl
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical, the publisher of Ubuntu

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

data "aws_caller_identity" "current" {}
```

Use it as data.aws_ami.ubuntu.id. The second one gives your account ID as data.aws_caller_identity.current.account_id.

### 10. Outputs

Outputs print values after apply and let other code read them.

**outputs.tf:**

```hcl
output "vpc_id" {
  value = aws_vpc.lab.id
}

output "web_public_ip" {
  value = aws_instance.web_public.public_ip
}

output "app_private_ip" {
  value = aws_instance.app_private.private_ip
}

output "app_private_instance_id" {
  value = aws_instance.app_private.id
}

output "alb_dns_name" {
  value = aws_lb.lab.dns_name
}
```

After apply, terraform output shows them all, and terraform output -raw web_public_ip prints one value alone, which is handy in scripts.

### 11. The workflow: init, plan, apply, destroy

| Command | What it does |
| --- | --- |
| **terraform init** | Downloads the provider and sets up the backend. Run it first, and again after adding a module or changing the backend. |
| **terraform fmt** | Fixes indentation and alignment in every file. |
| **terraform validate** | Checks the syntax and references without calling AWS. |
| **terraform plan** | Shows what it would create (+), change (~) or destroy (-). Changes nothing. |
| **terraform apply** | Shows the plan again, asks for yes, then makes the changes. |
| **terraform destroy** | Removes everything this state knows about, after asking for yes. |

A safer habit is to save the plan and apply exactly that plan:

```bash
terraform plan -out=tfplan
terraform apply tfplan
```

Read the plan every time. Look hard at any line that says "must be replaced" or "destroy", because replacing a server means a new server with a new IP.

## Part C: Build your lab as code

Before you apply: if your hand-built lab still exists in this account, delete it first, or apply stops with "already exists" errors on the IAM role EC2-SSM-Role. Two VPCs called lab-vpc can exist side by side, but that is confusing in the console. Step 20 shows how to adopt a hand-built resource instead of deleting it. Keep the key pair lab-key, because the code uses it.

### Step 12. Network: VPC, subnets, gateways and route tables

**network.tf:**

```hcl
resource "aws_vpc" "lab" {
  cidr_block           = var.vpc_cidr
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = { Name = format("%s-vpc", var.project) }
}

resource "aws_internet_gateway" "lab" {
  vpc_id = aws_vpc.lab.id
  tags   = { Name = format("%s-igw", var.project) }
}

resource "aws_subnet" "public" {
  for_each = local.public_subnets

  vpc_id                  = aws_vpc.lab.id
  cidr_block              = each.value.cidr
  availability_zone       = each.value.az
  map_public_ip_on_launch = true

  tags = { Name = format("public-subnet-%s", each.key) }
}

resource "aws_subnet" "private" {
  for_each = local.private_subnets

  vpc_id            = aws_vpc.lab.id
  cidr_block        = each.value.cidr
  availability_zone = each.value.az

  tags = { Name = format("private-subnet-%s", each.key) }
}

resource "aws_eip" "nat" {
  domain = "vpc"
  tags   = { Name = "nat-eip" }
}

resource "aws_nat_gateway" "lab" {
  allocation_id = aws_eip.nat.id
  subnet_id     = aws_subnet.public["1a"].id
  tags          = { Name = format("%s-nat", var.project) }

  depends_on = [aws_internet_gateway.lab]
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.lab.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.lab.id
  }

  tags = { Name = "public-rt" }
}

resource "aws_route_table" "private" {
  vpc_id = aws_vpc.lab.id

  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.lab.id
  }

  tags = { Name = "private-rt" }
}

resource "aws_route_table_association" "public" {
  for_each       = aws_subnet.public
  subnet_id      = each.value.id
  route_table_id = aws_route_table.public.id
}

resource "aws_route_table_association" "private" {
  for_each       = aws_subnet.private
  subnet_id      = each.value.id
  route_table_id = aws_route_table.private.id
}
```

How this maps to your console steps:

- for_each makes one subnet per entry in the map, so the two public subnets come from one block. Each one is reached by its key, as in aws_subnet.public\["1a"\].
- map_public_ip_on_launch is the console's "Enable auto-assign public IPv4 address".
- The NAT gateway waits for the internet gateway (depends_on), the same order you followed by hand.
- Both private subnets share private-rt and the one NAT gateway in 1a, like your lab. In production you would put one NAT gateway in each Availability Zone.

### Step 13. Security groups

Terraform removes the default "allow all outbound" rule from a security group it creates, so each group below adds it back. Each rule is its own resource, which is the style the AWS provider recommends.

**security.tf:**

```hcl
# public-web-sg: SSH from you, web from anyone
resource "aws_security_group" "public_web" {
  name        = "public-web-sg"
  description = "SSH from me, web from anyone"
  vpc_id      = aws_vpc.lab.id
  tags        = { Name = "public-web-sg" }
}

resource "aws_vpc_security_group_ingress_rule" "public_web_ssh" {
  security_group_id = aws_security_group.public_web.id
  ip_protocol       = "tcp"
  from_port         = 22
  to_port           = 22
  cidr_ipv4         = var.my_ip_cidr
}

resource "aws_vpc_security_group_ingress_rule" "public_web_http" {
  security_group_id = aws_security_group.public_web.id
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
  cidr_ipv4         = "0.0.0.0/0"
}

resource "aws_vpc_security_group_ingress_rule" "public_web_https" {
  security_group_id = aws_security_group.public_web.id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "0.0.0.0/0"
}

# private-app-sg: SSH only from the public server
resource "aws_security_group" "private_app" {
  name        = "private-app-sg"
  description = "SSH from the public server"
  vpc_id      = aws_vpc.lab.id
  tags        = { Name = "private-app-sg" }
}

resource "aws_vpc_security_group_ingress_rule" "private_app_ssh" {
  security_group_id            = aws_security_group.private_app.id
  ip_protocol                  = "tcp"
  from_port                    = 22
  to_port                      = 22
  referenced_security_group_id = aws_security_group.public_web.id
}

# alb-sg: the load balancer takes web traffic from anyone
resource "aws_security_group" "alb" {
  name        = "alb-sg"
  description = "Web traffic from the internet to the ALB"
  vpc_id      = aws_vpc.lab.id
  tags        = { Name = "alb-sg" }
}

resource "aws_vpc_security_group_ingress_rule" "alb_http" {
  security_group_id = aws_security_group.alb.id
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
  cidr_ipv4         = "0.0.0.0/0"
}

resource "aws_vpc_security_group_ingress_rule" "alb_https" {
  security_group_id = aws_security_group.alb.id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "0.0.0.0/0"
}

# web-target-sg: the app server takes port 80 only from the ALB
resource "aws_security_group" "web_target" {
  name        = "web-target-sg"
  description = "HTTP from the ALB only"
  vpc_id      = aws_vpc.lab.id
  tags        = { Name = "web-target-sg" }
}

resource "aws_vpc_security_group_ingress_rule" "web_target_http" {
  security_group_id            = aws_security_group.web_target.id
  ip_protocol                  = "tcp"
  from_port                    = 80
  to_port                      = 80
  referenced_security_group_id = aws_security_group.alb.id
}

# Allow all outbound traffic on every group
resource "aws_vpc_security_group_egress_rule" "all_out" {
  for_each = {
    public_web  = aws_security_group.public_web.id
    private_app = aws_security_group.private_app.id
    alb         = aws_security_group.alb.id
    web_target  = aws_security_group.web_target.id
  }

  security_group_id = each.value
  ip_protocol       = "-1"
  cidr_ipv4         = "0.0.0.0/0"
}
```

referenced_security_group_id is the console's "Source: Custom, sg-..." choice. It keeps working when server IPs change.

### Step 14. IAM role for Session Manager

In the console, creating a role for EC2 also made an instance profile with the same name behind the scenes. In Terraform you create both yourself.

**iam.tf:**

```hcl
resource "aws_iam_role" "ec2_ssm" {
  name = "EC2-SSM-Role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "ssm_core" {
  role       = aws_iam_role.ec2_ssm.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_instance_profile" "ec2_ssm" {
  name = "EC2-SSM-Role"
  role = aws_iam_role.ec2_ssm.name
}
```

jsonencode turns Terraform syntax into the JSON trust policy, so you never fight with quotes and commas.

### Step 15. EC2 servers with Nginx

user_data is a script the server runs once at first boot. Here it installs Nginx and adds a /health page for the load balancer, the same steps you typed over SSH.

**compute.tf:**

```hcl
resource "aws_instance" "web_public" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  key_name               = var.key_name
  subnet_id              = aws_subnet.public["1a"].id
  vpc_security_group_ids = [aws_security_group.public_web.id]
  iam_instance_profile   = aws_iam_instance_profile.ec2_ssm.name

  user_data = <<-EOF
    #!/bin/bash
    apt-get update -y
    apt-get install -y nginx
    echo "<h1>web-public, built by Terraform</h1>" > /var/www/html/index.html
    echo ok > /var/www/html/health
    systemctl enable --now nginx
  EOF

  metadata_options {
    http_tokens = "required" # IMDSv2 only
  }

  tags = { Name = "web-public" }
}

resource "aws_instance" "app_private" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  key_name               = var.key_name
  subnet_id              = aws_subnet.private["1a"].id
  private_ip             = local.app_private_ip
  vpc_security_group_ids = [
    aws_security_group.private_app.id,
    aws_security_group.web_target.id,
  ]
  iam_instance_profile = aws_iam_instance_profile.ec2_ssm.name

  user_data = <<-EOF
    #!/bin/bash
    apt-get update -y
    apt-get install -y nginx
    echo "<h1>app-private, behind lab-alb</h1>" > /var/www/html/index.html
    echo ok > /var/www/html/health
    systemctl enable --now nginx
  EOF

  metadata_options {
    http_tokens = "required"
  }

  # apt needs the NAT route, so wait for it
  depends_on = [aws_route_table_association.private]

  tags = { Name = "app-private" }
}
```

The private server has no public IP because its subnet does not turn on auto-assign. Changing user_data later does not rerun it on a running server: cloud-init runs user data only on the first boot. By default Terraform stops and starts the server to apply the change, and the new script still does not run. To get a fresh server instead, set `user_data_replace_on_change = true` on the instance.

### Step 16. Application Load Balancer

An ALB needs subnets in at least two Availability Zones, which is why the lab has public-subnet-1b.

**alb.tf:**

```hcl
resource "aws_lb" "lab" {
  name               = "lab-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = [for s in aws_subnet.public : s.id]
}

resource "aws_lb_target_group" "web" {
  name     = "web-tg"
  port     = 80
  protocol = "HTTP"
  vpc_id   = aws_vpc.lab.id

  health_check {
    path                = "/health"
    matcher             = "200"
    interval            = 15
    healthy_threshold   = 2
    unhealthy_threshold = 3
  }
}

resource "aws_lb_target_group_attachment" "app_private" {
  target_group_arn = aws_lb_target_group.web.arn
  target_id        = aws_instance.app_private.id
  port             = 80
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.lab.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.web.arn
  }
}
```

\[for s in aws_subnet.public : s.id\] builds a list of both public subnet IDs from the for_each map. To add HTTPS later, request a certificate in ACM, add a listener on port 443 with protocol HTTPS and certificate_arn, and change this port 80 listener to a redirect. The SSL and load balancer guides cover the certificate and redirect.

### Step 17. Build it

```bash
cd ~/terraform/aws-lab
terraform fmt
terraform init
terraform validate
terraform plan -out=tfplan
```

The plan should end with a line like "Plan: 38 to add, 0 to change, 0 to destroy". Then:

```bash
terraform apply tfplan
```

The NAT gateway and the ALB take a few minutes each. When it finishes, the outputs print.

### Step 18. Test it

1. Open the public server: curl http://ADDRESS, using the address from terraform output -raw web_public_ip. You should see "web-public, built by Terraform".
2. Open the load balancer: curl http://ADDRESS with the name from terraform output -raw alb_dns_name. You should see "app-private, behind lab-alb". Give the target a minute or two to pass its health check first.
3. Check the target's health: EC2 console, Target groups, web-tg, Targets tab. It should say healthy.
4. Log in to the private server with Session Manager, using the ID from terraform output -raw app_private_instance_id (command below).
5. Try to reach 10.0.2.15 straight from your laptop. It should fail, which proves the server is private.

```bash
aws ssm start-session --target INSTANCE_ID
```

Session Manager from your laptop needs the Session Manager plugin for the AWS CLI. The Session Manager guide covers installing it.

### Step 19. Make a change the Terraform way

Never change a Terraform-built resource in the console, because the next plan will undo it. Change the code instead. For example, to stop allowing HTTPS on public-web-sg, delete the public_web_https block, then:

```bash
terraform plan     # shows 1 to destroy
terraform apply
```

To see what changed in AWS behind Terraform's back (called drift), run terraform plan -refresh-only. It lists differences without changing anything.

### Step 20. Adopt something you built by hand (import)

If you want Terraform to manage a resource that already exists instead of deleting it, write its resource block, then add an import block with its ID and apply. For example, for the key pair:

```hcl
resource "aws_key_pair" "lab" {
  key_name   = "lab-key"
  public_key = "ssh-ed25519 AAAA... paste the public key"
}

import {
  to = aws_key_pair.lab
  id = "lab-key"
}
```

terraform plan shows "1 to import". To have Terraform write the block for you, run terraform plan -generate-config-out=generated.tf with only the import block in place, then tidy the generated file. Remove the import block after the apply.

## Part D: State, modules and environments

### Step 21. Remote state in S3 with locking

Right now the state is the file terraform.tfstate on your laptop. If you lose it, Terraform no longer knows what it built. If two people or a laptop and a CI job apply at the same time, they can corrupt it. The fix is to keep state in an S3 bucket and lock it while someone works.

Since Terraform 1.10, the S3 backend can lock with a small lock file in the same bucket (use_lockfile). HashiCorp's S3 backend page now marks the older DynamoDB table locking as deprecated, so you no longer need DynamoDB.

**21.1 Create the state bucket once, in its own small folder:**

```bash
mkdir -p ~/terraform/state-bootstrap && cd ~/terraform/state-bootstrap
```

main.tf in that folder (bucket names are global, so add something unique such as your account ID or a date):

```hcl
terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
}

provider "aws" {
  region = "ap-south-1"
}

resource "aws_s3_bucket" "state" {
  bucket = "bayazid-tfstate-lab-2026"

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_s3_bucket_versioning" "state" {
  bucket = aws_s3_bucket.state.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "state" {
  bucket = aws_s3_bucket.state.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "state" {
  bucket                  = aws_s3_bucket.state.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
```

Then run:

```bash
terraform init
terraform apply
```

Versioning keeps every old copy of the state, so you can recover from a bad apply. prevent_destroy stops a stray destroy from deleting the bucket.

**21.2 Point the lab at the bucket.** Back in ~/terraform/aws-lab, create backend.tf:

```hcl
terraform {
  backend "s3" {
    bucket       = "bayazid-tfstate-lab-2026"
    key          = "aws-lab/terraform.tfstate"
    region       = "ap-south-1"
    encrypt      = true
    use_lockfile = true
  }
}
```

**21.3 Move the existing state into S3:**

```bash
terraform init -migrate-state
```

Answer yes. Now terraform plan reads state from S3, and while a plan or apply runs, a file called aws-lab/terraform.tfstate.tflock sits next to it. A second run waits or fails with "Error acquiring the state lock" instead of corrupting anything. The backend block cannot use variables, which is why the values are written out.

### Step 22. Read and fix state

```bash
terraform state list                         # every resource Terraform tracks
terraform state show aws_instance.web_public # all details of one
terraform output                             # all outputs
terraform console                            # try expressions, e.g. aws_subnet.public["1b"].cidr_block
terraform apply -replace=aws_instance.web_public   # rebuild one server on purpose
terraform state rm aws_key_pair.lab          # stop tracking, without deleting it in AWS
```

In a plan, "-/+" means destroy and create again. The plan names the argument that forces it with "# forces replacement".

If a crash leaves a stale lock, terraform force-unlock LOCK_ID removes it, using the ID from the error. Only do that when you are sure nothing else is running.

### Step 23. Modules

A module is a folder of .tf files with its own variables and outputs that you can call many times. Your root folder is already a module. Moving the network into its own module lets you reuse it for a second VPC.

**Layout:**

```
aws-lab/
  main.tf, security.tf, iam.tf, compute.tf, alb.tf ...
  modules/
    network/
      main.tf        (the blocks from network.tf)
      variables.tf
      outputs.tf
```

**modules/network/variables.tf:**

```hcl
variable "name" {
  type = string
}

variable "vpc_cidr" {
  type = string
}

variable "public_subnets" {
  type = map(object({ cidr = string, az = string }))
}

variable "private_subnets" {
  type = map(object({ cidr = string, az = string }))
}
```

In modules/network/main.tf, copy the blocks from network.tf, rename aws_vpc.lab to aws_vpc.this (and the same for the other single resources), and use var.public_subnets and var.private_subnets in place of the locals.

**modules/network/outputs.tf:**

```hcl
output "vpc_id" {
  value = aws_vpc.this.id
}

output "public_subnet_ids" {
  value = { for k, s in aws_subnet.public : k => s.id }
}

output "private_subnet_ids" {
  value = { for k, s in aws_subnet.private : k => s.id }
}
```

**Call it from the root (main.tf):**

```hcl
module "network" {
  source = "./modules/network"

  name            = var.project
  vpc_cidr        = var.vpc_cidr
  public_subnets  = local.public_subnets
  private_subnets = local.private_subnets
}
```

Then change references in the other files, for example aws_vpc.lab.id becomes module.network.vpc_id and aws_subnet.public\["1a"\].id becomes module.network.public_subnet_ids\["1a"\].

**Tell Terraform the resources moved**, or it plans to destroy your VPC and build a new one. Add moved blocks to the root, one per resource:

```hcl
moved {
  from = aws_vpc.lab
  to   = module.network.aws_vpc.this
}

moved {
  from = aws_subnet.public
  to   = module.network.aws_subnet.public
}

moved {
  from = aws_subnet.private
  to   = module.network.aws_subnet.private
}
```

Add one for the internet gateway, Elastic IP, NAT gateway, route tables and associations as well. Run terraform init (needed for any new module), then terraform plan. The plan should say "has moved to" for each, and 0 to add, 0 to destroy. If it wants to destroy anything, a moved block is missing.

**Ready-made modules:** the public Terraform Registry has a widely used VPC module, terraform-aws-modules/vpc/aws, that builds all of this from about fifteen lines. Build it by hand first, as above, so you understand what the module does for you.

### Step 24. Workspaces and environments

**Workspaces** keep several state files for the same code in one backend:

```bash
terraform workspace new dev
terraform workspace new prod
terraform workspace select dev
terraform workspace list
```

Inside the code, terraform.workspace gives the current name, for example name = format("%s-%s-vpc", var.project, terraform.workspace).

Workspaces are fine for practice. For real dev and prod, most teams use one folder per environment instead, each with its own backend key and its own .tfvars file, both calling the same modules:

```
envs/
  dev/   main.tf (module calls), backend.tf (key = "dev/terraform.tfstate"), dev.tfvars
  prod/  main.tf, backend.tf (key = "prod/terraform.tfstate"), prod.tfvars
modules/
  network/ ...
cd envs/dev
terraform plan -var-file=dev.tfvars
```

That way a mistake in dev can never touch prod's state. For dev, change vpc_cidr (for example 10.1.0.0/16) so the two VPCs never overlap.

## Part E: Quality, CI and troubleshooting

### Step 25. Format, validate and check

```bash
terraform fmt -recursive     # format every folder
terraform fmt -check         # fails if anything is unformatted, for CI
terraform validate           # syntax and references
```

Two free extra checkers are worth knowing: tflint finds AWS mistakes such as an instance type that does not exist, and checkov or trivy flag security problems such as an S3 bucket without encryption. Install them only when you want them.

Habits that prevent most problems:

- Pin versions (required_version and the provider version), and commit .terraform.lock.hcl.
- Keep secrets out of .tf and .tfvars files in Git. Read them from AWS Secrets Manager with a data source, or pass them with environment variables named TF_VAR\_ followed by the variable name.
- Mark sensitive outputs with sensitive = true so they are hidden in the plan.
- Run plan before every apply and read it.

### Step 26. Terraform in CI (short version)

Your CI/CD guide covers GitHub Actions in full. The usual Terraform pattern is:

1. On a pull request: terraform fmt -check, terraform init, terraform validate, terraform plan. Post the plan for review.
2. On merge to main: terraform apply with the reviewed changes.
3. AWS access comes from an IAM role that GitHub assumes through OpenID Connect (OIDC), not from stored access keys. The role needs permission for the resources and for the state bucket.
4. The S3 lock file stops a CI run and your laptop from applying at the same time.

A minimal workflow file, .github/workflows/terraform.yml:

```
name: terraform
on:
  pull_request:
  push:
    branches: [main]

permissions:
  id-token: write
  contents: read

jobs:
  terraform:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: aws-actions/configure-aws-credentials@v6
        with:
          role-to-assume: arn:aws:iam::123456789012:role/github-terraform
          aws-region: ap-south-1
      - uses: hashicorp/setup-terraform@v4
      - run: terraform fmt -check
      - run: terraform init
      - run: terraform validate
      - run: terraform plan -input=false -out=tfplan
      - if: github.ref == 'refs/heads/main' && github.event_name == 'push'
        run: terraform apply -input=false tfplan
```

Replace 123456789012 with your account ID and create the role as the CI/CD guide shows. Put my_ip_cidr in a GitHub variable named TF_VAR_my_ip_cidr, or give it a default, so plan does not stop to ask for it.

### Step 27. Troubleshooting

| What you see | Usual cause and fix |
| --- | --- |
| **No valid credential sources found** | The AWS CLI is not set up. Run aws configure, then aws sts get-caller-identity. |
| **UnauthorizedOperation or AccessDenied** | Your IAM user lacks permission for that service. The DevOps-Lab group needs EC2, VPC, IAM (for the role), ELB and S3 access. |
| **EntityAlreadyExists: Role with name EC2-SSM-Role** | The hand-built role still exists. Delete it in IAM, or import it (Step 20). |
| **InvalidKeyPair.NotFound: lab-key** | The key pair is missing in ap-south-1. Create it, or change key_name. |
| **BucketAlreadyExists** | S3 bucket names are global. Pick a more unique name. |
| **Error acquiring the state lock** | Another plan or apply is running. Wait. If a crashed run left it, use terraform force-unlock with the lock ID. |
| **Backend configuration changed** | You edited backend.tf. Run terraform init -migrate-state or terraform init -reconfigure. |
| **Unsupported argument or Unsupported block type** | A typo, or an argument from an older provider version. Check the resource page on the Terraform Registry for provider 6.x. |
| **Cycle error** | Two resources refer to each other. Use separate rule resources (as in Step 13) instead of inline rules that point both ways. |
| **Plan wants to replace a server you did not touch** | The Ubuntu data source found a newer image. Pin the AMI ID, or add lifecycle with ignore_changes = \[ami\] to the instance. |
| **Plan wants to destroy everything after moving code into a module** | moved blocks are missing (Step 23). |
| **ALB target unhealthy** | Nginx is not running yet, /health is missing, web-target-sg does not allow port 80 from alb-sg, or the private server has no NAT route to install Nginx. Check the server with Session Manager: curl -I http://localhost/health. |
| **apt hangs in user_data on app-private** | The NAT gateway or private-rt route is missing. Check sudo cat /var/log/cloud-init-output.log on the server. |
| **DependencyViolation on destroy** | Something created outside Terraform (for example a server you launched by hand) still uses the VPC or a security group. Delete it, then run destroy again. |

### Step 28. Clean up

The NAT gateway, the load balancer and every public IPv4 address are charged by the hour even when idle. I did not check current Mumbai prices for this guide, so look at the AWS pricing pages if you want the numbers. Destroy the lab after each practice session:

```bash
cd ~/terraform/aws-lab
terraform plan -destroy    # see what will go
terraform destroy          # type yes
```

Because the whole lab is code, terraform apply builds it again in a few minutes next time.

Keep the state bucket, since it costs very little and holds your history. To remove it as well, first remove prevent_destroy from its block, empty the bucket including all old versions (in the S3 console, Empty), then run terraform destroy in the state-bootstrap folder.

### 29. Related guides

- **CI/CD with GitHub Actions:** the full pipeline and the OIDC role.
- **Load balancer:** HTTPS listener, redirect and Route 53 alias for lab-alb.
- **SSL certificates:** requesting and validating the ACM certificate.
- **Session Manager:** the plugin, the role and port forwarding.
- **Nginx:** server blocks and reverse proxy on these two servers.
- **Linux commands for AWS servers:** reading cloud-init logs and service status.

### 30. Quick reference

```bash
terraform init                    # first run, new module or new backend
terraform fmt -recursive          # tidy files
terraform validate                # check syntax
terraform plan -out=tfplan        # preview and save
terraform apply tfplan            # apply exactly that plan
terraform output -raw web_public_ip
terraform state list              # what is tracked
terraform plan -refresh-only      # spot changes made outside Terraform
terraform apply -replace=ADDRESS  # rebuild one resource
terraform destroy                 # remove everything
```

Order to remember: versions and provider, network, security groups, IAM, servers, load balancer, outputs. Then move the state to S3, then split into modules. Plan before every apply, and destroy after every practice session.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/terraform/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/terraform/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: AWS IAM in depth](01-iam-in-depth.md) · [Phase index](README.md) · [Next: Ansible on AWS →](03-ansible.md)

<!-- /github-only -->
