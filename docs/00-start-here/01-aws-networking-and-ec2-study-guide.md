<!-- github-only -->

[Home](../../README.md) / [Step 0: Start here](README.md) / AWS networking and EC2 study guide

[Phase index](README.md) · [Next: AWS console build steps: IAM to EC2 →](02-aws-console-build-steps.md)

<!-- /github-only -->

# AWS networking and EC2 study guide

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/vpc-and-ec2/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/vpc-and-ec2/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 1 of 2** in Step 0: Start here\
> **Know first:** An AWS account. Nothing else.\
> **Cost warning:** this lab has resources that bill by the hour. Do the clean-up the same day.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Start here: how this notebook works](#start-here-how-this-notebook-works)
- [1. IAM: users, groups, roles and permissions](#1-iam-users-groups-roles-and-permissions)
- [2. IP addresses and CIDR, from scratch](#2-ip-addresses-and-cidr-from-scratch)
- [3. VPC and the VPC CIDR](#3-vpc-and-the-vpc-cidr)
- [4. Subnets: public and private](#4-subnets-public-and-private)
- [5. Internet gateway (IGW)](#5-internet-gateway-igw)
- [6. Route tables and subnet associations](#6-route-tables-and-subnet-associations)
- [7. Elastic IP and NAT gateway](#7-elastic-ip-and-nat-gateway)
- [8. Security groups and network ACLs](#8-security-groups-and-network-acls)
- [9. Key pairs](#9-key-pairs)
- [10. EC2: launch the public server and the private server](#10-ec2-launch-the-public-server-and-the-private-server)
- [11. AWS CLI and SSH to the public server](#11-aws-cli-and-ssh-to-the-public-server)
- [12. Reaching the private server](#12-reaching-the-private-server)
- [13. Install Nginx](#13-install-nginx)
- [14. Make the public server reachable from the internet](#14-make-the-public-server-reachable-from-the-internet)
- [15. Costs and cleanup](#15-costs-and-cleanup)
- [16. Troubleshooting](#16-troubleshooting)
- [17. Glossary](#17-glossary)
- [18. Common confusions](#18-common-confusions)
- [19. Cheat sheet](#19-cheat-sheet)
- [Sources](#sources)

<!-- /github-only -->

## Start here: how this notebook works

**In one line:** you build a private network (VPC) in AWS, split it into a public part and a private part, put a web server in the public part and an internal server in the private part, and connect to both safely.

**Just need the clicks?** The separate [AWS console build steps: IAM to EC2](02-aws-console-build-steps.md) doc has short click-only steps for the whole build, from IAM users to Nginx.

Every section follows the same pattern, so you can jump straight to the topic you forgot:

- **In one line**: the idea in a sentence.
- **What it is and how it works**: the explanation in plain words.
- **How it connects**: where it sits next to the other pieces.
- **Steps**: numbered console clicks and commands to build it.
- **Recap**: a short checklist to jog your memory.

### Contents

1. IAM: users, groups, roles and permissions
2. IP addresses and CIDR, from scratch (IPv4, IPv6, public vs private IP, subnet math)
3. VPC and the VPC CIDR
4. Subnets: public and private
5. Internet gateway (IGW)
6. Route tables and subnet associations
7. Elastic IP and NAT gateway (with an internet gateway vs NAT gateway comparison)
8. Security groups and network ACLs
9. Key pairs
10. EC2: launch the public server and the private server
11. AWS CLI and SSH to the public server
12. Reaching the private server (bastion, ProxyJump, agent forwarding, Session Manager, EC2 Instance Connect Endpoint)
13. Install Nginx
14. Make the public server reachable from the internet
15. Costs and cleanup
16. Troubleshooting
17. Glossary
18. Common confusions
19. Cheat sheet

### How do I...?

Find the job you want to do, then jump to its steps. The list follows the build order. "Quick steps" opens the short click-only version in the separate build steps doc.

- **Create an IAM user:** section 1, Create an IAM user and give it permissions; [quick steps](02-aws-console-build-steps.md)
- **Create a group and attach policies to it:** section 1, Create an IAM user and give it permissions; [quick steps](02-aws-console-build-steps.md)
- **Add an existing user to a group:** section 1, Change permissions later; [quick steps](02-aws-console-build-steps.md)
- **Attach a policy directly to a user:** section 1, Change permissions later; [quick steps](02-aws-console-build-steps.md)
- **Create a role for EC2 and attach it to a server:** section 1, Create a role for EC2; [quick steps](02-aws-console-build-steps.md)
- **Work out subnet sizes and CIDR ranges:** section 2, Subnet math in AWS
- **Create a VPC and set its CIDR:** section 3, Create a VPC; [quick steps](02-aws-console-build-steps.md)
- **Add another CIDR to an existing VPC:** section 3, Add another CIDR to an existing VPC; [quick steps](02-aws-console-build-steps.md)
- **Add a subnet to a VPC:** section 4, Create the two subnets; [quick steps](02-aws-console-build-steps.md)
- **Make a subnet public or keep it private:** section 4, Public vs private; [quick steps](02-aws-console-build-steps.md)
- **Create an internet gateway and attach it to the VPC:** section 5, Create and attach; [quick steps](02-aws-console-build-steps.md)
- **Create a route table and associate subnets:** section 6, Create the public route table; [quick steps](02-aws-console-build-steps.md)
- **Allocate an Elastic IP and attach it:** section 7, Elastic IP; [quick steps](02-aws-console-build-steps.md)
- **Create a NAT gateway for the private subnet:** section 7, Create the NAT gateway; [quick steps](02-aws-console-build-steps.md)
- **Create a security group:** section 8, Create a security group; [quick steps](02-aws-console-build-steps.md)
- **Create a key pair:** section 9, Create a key pair; [quick steps](02-aws-console-build-steps.md)
- **Launch the public server:** section 10, Launch the public server; [quick steps](02-aws-console-build-steps.md)
- **Launch the private server:** section 10, Launch the private server; [quick steps](02-aws-console-build-steps.md)
- **Set up an AWS CLI profile:** section 11, Set up an AWS CLI profile
- **SSH into the public server:** section 11, SSH into the public server
- **SSH to the private server through the public one:** section 12, Way 1: ProxyJump
- **Connect with Session Manager, no SSH:** section 12, Way 4: Session Manager
- **Install Nginx:** section 13, Install Nginx; [quick steps](02-aws-console-build-steps.md)
- **Open the website to the internet:** section 14, Make the public server reachable; [quick steps](02-aws-console-build-steps.md)
- **Delete everything so you stop paying:** section 15, Cleanup order after practice
- **Fix something that isn't working:** section 16, Troubleshooting

### The whole lab in one picture

*Diagram in words:* in region ap-south-1, lab-vpc (10.0.0.0/16) sits in AZ ap-south-1a with public-subnet-1a (10.0.1.0/24, route 0.0.0.0/0 to lab-igw) holding web-public, and private-subnet-1a (10.0.2.0/24, route 0.0.0.0/0 to lab-nat, which has an Elastic IP and lives in the public subnet) holding app-private. Traffic flows: (1) web visitors come in through the IGW to web-public on port 80; (2) app-private goes out through the NAT and the IGW, outbound only; (3) you SSH to web-public and jump on to app-private with ProxyJump; (4) Session Manager reaches app-private with no open ports.

The VPC is the fence; route tables decide which subnet can use which gateway; security groups decide which ports open on each server.

### How traffic flows

**A visitor opens your website** (`http://<public-ip>`):

1. The request travels the internet to your server's public IP.
2. The **internet gateway** receives it and translates the public IP to the server's private IP (`10.0.1.x`).
3. The VPC's local routing delivers it into `public-subnet-1a`.
4. The **security group**  `public-web-sg` checks the port: 80 is allowed from anyone, so it passes.
5. **Nginx** on `web-public` answers. Because the security group is stateful, the reply goes back out automatically, through the IGW, to the visitor.

**The private server downloads updates** (`sudo apt update`):

1. `app-private` (`10.0.2.15`) sends a request to an Ubuntu mirror.
2. The **private route table** sends `0.0.0.0/0` to the **NAT gateway** in the public subnet.
3. The NAT gateway swaps the source address for its own **Elastic IP** and sends it through the **IGW**.
4. The mirror replies to the NAT's Elastic IP; the NAT hands the reply back to `10.0.2.15`.
5. Nobody on the internet can start a connection to `10.0.2.15`; there is no route in.

**You log in to the private server:**

- With **Session Manager**: the SSM Agent on `app-private` already holds an outbound HTTPS connection to AWS (via the NAT gateway or VPC endpoints). You run `aws ssm start-session`, IAM checks you, and you get a shell. No port 22 is open anywhere.
- With a **bastion**: you SSH to `web-public`, then on to `10.0.2.15` (ProxyJump). `private-app-sg` allows port 22 only from `public-web-sg`.

### Build order (do it in this order every time)

1. IAM user for yourself, and the `EC2-SSM-Role` role (section 1).
2. VPC `10.0.0.0/16`, DNS hostnames on (section 3).
3. Subnets `10.0.1.0/24` public and `10.0.2.0/24` private (section 4).
4. Internet gateway, attached to the VPC (section 5).
5. Public route table with `0.0.0.0/0 → IGW`, associated with the public subnet; private route table associated with the private subnet (section 6).
6. NAT gateway with an Elastic IP in the public subnet; add `0.0.0.0/0 → NAT` to the private route table (section 7).
7. Security groups `public-web-sg` and `private-app-sg` (section 8).
8. Key pair (section 9).
9. EC2 `web-public` and `app-private` (section 10).
10. Install Nginx, open ports 80/443, test from your laptop (sections 13 and 14).
11. Connect to the private server with Session Manager or ProxyJump (section 12).
12. Delete the NAT gateway and release Elastic IPs when you finish (section 15).

## 1. IAM: users, groups, roles and permissions

**In one line:** IAM controls who can do what in AWS; you need a user for yourself and a role for your servers before you build anything.

IAM (Identity and Access Management) decides **who** can do **what** in your AWS account. Every click in the console and every CLI command is checked against IAM first. IAM is global: it is not tied to a region, and it is free.

### The pieces

| Piece | What it is | Plain example |
| --- | --- | --- |
| Root user | The email you signed up with. It can do everything, including closing the account. | Lock it away with MFA. Use it almost never. |
| IAM user | A long-lived identity for one person or one app, with a password and/or access keys. | `bayazid-admin` for you, `ci-deployer` for a pipeline. |
| IAM group | A folder of users. Permissions attached to the group apply to every user inside. | Group `Developers` with EC2 and VPC access. |
| Policy | A JSON document that lists allowed or denied actions on resources. | "Allow `ec2:StartInstances` on all instances." |
| Role | An identity with permissions but **no password or keys**. Someone or something "assumes" it and gets short-lived credentials. | An EC2 server assumes a role to read S3 or to talk to Systems Manager. |
| Instance profile | The wrapper that lets an EC2 instance use a role. The console creates it for you when you make a role for EC2. | You pick it under "IAM instance profile" when launching EC2. |

**User vs role, the one-line rule:** a user is a person (or app) with permanent credentials; a role is a hat that people, services or servers put on for a short time. Prefer roles whenever a machine needs AWS access, because there are no keys to leak.

### Policies in more detail

A policy has statements. Each statement says `Effect` (Allow or Deny), `Action` (which API calls), and `Resource` (which things). By default everything is denied; an explicit `Deny` always beats an `Allow`.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["ec2:Describe*", "ec2:StartInstances", "ec2:StopInstances"],
      "Resource": "*"
    }
  ]
}
```

Three kinds of policy:

- **AWS managed:** written by AWS, such as `AdministratorAccess`, `AmazonEC2FullAccess`, `AmazonVPCFullAccess`, `ReadOnlyAccess`, `AmazonSSMManagedInstanceCore`.
- **Customer managed:** you write it once and attach it to many users, groups or roles.
- **Inline:** written directly inside one user, group or role. Hard to reuse, so use it rarely.

**Least privilege:** give only what the job needs. For a learning account, `AdministratorAccess` on your own daily user is fine; for anything shared, be narrower.

### Create an IAM user and give it permissions (console)

First create a group, so permissions live in one place:

1. Open the **IAM** console, then **User groups** and **Create group**.
2. Name it, for example `Admins` or `DevOps-Lab`.
3. Under **Attach permissions policies**, tick the policies (for a lab: `AdministratorAccess`). `AmazonEC2FullAccess` and `AmazonVPCFullAccess` are not enough on their own: they do not allow `iam:PassRole`, so the user could not attach the `EC2-SSM-Role` to an instance.
4. Click **Create user group**.

Then create the user:

1. In **IAM**, open **Users** and click **Create user**.
2. Enter a user name, for example `bayazid-admin`.
3. Tick **Provide user access to the AWS Management Console**, choose **I want to create an IAM user**, and set a custom password. Untick "must create a new password" if it's just you.
4. Click **Next**. Under **Permissions options**, pick **Add user to group** and tick your group. (Other options: **Copy permissions** from another user, or **Attach policies directly**.)
5. Click **Next**, review, then **Create user**. Save the sign-in URL shown on the last page; it looks like `https://<account-id>.signin.aws.amazon.com/console`.
6. Open the new user, go to **Security credentials**, and **Assign MFA device**.

If a tool needs CLI access, open the user, **Security credentials**, **Create access key**. Keys are permanent secrets: never commit them to Git, and delete ones you no longer use.

AWS now suggests **IAM Identity Center** for human sign-in in bigger setups (short-lived credentials, one login for many accounts). For a single learning account, an IAM user is fine.

### Change permissions later (existing users and groups)

Use these steps when the user or group already exists. Changes apply within seconds, and the user doesn't need to sign out.

**Add an existing user to a group:**

1. **IAM**, **User groups**, click the group (for example `DevOps-Lab`).
2. Open the **Users** tab and click **Add users**.
3. Tick the user and click **Add users**.

From the user's side it works too: **Users**, click the user, open the **Groups** tab, **Add user to groups**.

**Attach a policy to an existing group:**

1. **IAM**, **User groups**, click the group.
2. Open the **Permissions** tab, then **Add permissions**, **Attach policies**.
3. Tick the policy (for example `AmazonEC2FullAccess`) and click **Attach policies**.

**Attach a policy directly to one user:**

1. **IAM**, **Users**, click the user.
2. Open the **Permissions** tab, then **Add permissions**, **Add permissions**.
3. Choose **Attach policies directly**, tick the policy, click **Next**, then **Add permissions**.

Prefer groups: a policy on a group covers everyone in it and is easier to review later. Attach a policy directly only for a one-off.

**Remove access:** on the group's **Users** tab, tick the user and click **Remove**. On a user's or group's **Permissions** tab, tick the policy and click **Remove**.

The same from the CLI:

```bash
aws iam add-user-to-group --user-name bayazid-admin --group-name DevOps-Lab
aws iam attach-group-policy --group-name DevOps-Lab --policy-arn arn:aws:iam::aws:policy/AmazonEC2FullAccess
aws iam attach-user-policy --user-name bayazid-admin --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws iam list-groups-for-user --user-name bayazid-admin
aws iam list-attached-user-policies --user-name bayazid-admin
```

### Create a role for EC2 (used later for Session Manager)

1. **IAM**, **Roles**, **Create role**.
2. **Trusted entity type:** AWS service. **Use case:** EC2. Click **Next**.
3. Search and tick `AmazonSSMManagedInstanceCore`. Click **Next**.
4. Name it `EC2-SSM-Role` and click **Create role**.
5. When you launch EC2, choose this role under **Advanced details**, **IAM instance profile**. For an existing instance: select it, **Actions**, **Security**, **Modify IAM role**.

The role's **trust policy** says who may wear the hat (here, the EC2 service). Its **permissions policy** says what the hat allows.

**Recap:** root user locked with MFA · daily work as an IAM user in a group · permissions come from policies · servers get permissions through a role (instance profile), never through access keys.

## 2. IP addresses and CIDR, from scratch

**In one line:** every server has a private IP inside the VPC and may also have a public IP; CIDR like `10.0.0.0/16` is how you write the size of a network.

Every server needs an address so packets can find it, the way a house needs a postal address. Before VPCs make sense, you need four ideas: IPv4, IPv6, public vs private, and CIDR.

### IPv4

An IPv4 address is 32 bits, written as four numbers from 0 to 255 separated by dots: `10.0.1.25`. Each number is 8 bits (an "octet"). There are only about 4.3 billion IPv4 addresses in the world, which is why they are scarce and why AWS now charges for public ones.

### IPv6

An IPv6 address is 128 bits, written as eight groups of hex: `2600:1f18:abcd:1200::25`. There are so many that every device can have its own public address. In AWS, IPv6 is optional: a VPC can get an AWS-provided `/56` block and each subnet a `/64`. IPv6 addresses in AWS are all globally unique (public by nature), and there is no NAT for them; to let private servers reach out over IPv6 without being reachable, you use an **egress-only internet gateway**. For this lab, you can stay IPv4-only.

|  | IPv4 | IPv6 |
| --- | --- | --- |
| Size | 32 bits | 128 bits |
| Looks like | `54.210.10.7` | `2600:1f18::7` |
| Supply | Scarce, public ones cost money in AWS | Practically unlimited, no hourly charge |
| Private ranges | Yes (10.x, 172.16-31.x, 192.168.x) | Not used this way in AWS VPCs |
| Needs NAT for private servers | Yes (NAT gateway) | No (egress-only IGW instead) |

### Public IP vs private IP

- A **private IP** only works inside your network (your VPC). Nobody on the internet can send packets to it directly. Every EC2 instance always gets one.
- A **public IP** is reachable from the internet. In AWS, an instance only gets one if its subnet auto-assigns it or you tick "Auto-assign public IP" at launch, or you attach an Elastic IP.
- The instance itself never "sees" its public IPv4. Run `ip addr` on the server and you only see the private one. The internet gateway translates public to private for you.

These ranges are reserved for private networks (RFC 1918) and are what you use for VPCs:

| Range | CIDR | Typical use |
| --- | --- | --- |
| 10.0.0.0 to 10.255.255.255 | `10.0.0.0/8` | Most AWS VPCs, for example `10.0.0.0/16` |
| 172.16.0.0 to 172.31.255.255 | `172.16.0.0/12` | AWS default VPC uses `172.31.0.0/16` |
| 192.168.0.0 to 192.168.255.255 | `192.168.0.0/16` | Home routers |

A **public IPv4** in AWS can change: a normal auto-assigned public IP is released when you stop the instance, and you get a new one when it starts. An **Elastic IP** (section 7) stays the same.

### CIDR notation

CIDR (Classless Inter-Domain Routing) is a short way to write a block of addresses: `10.0.0.0/16`. The number after the slash is how many bits are **fixed** (the network part). The rest of the bits are free to number hosts.

Addresses in a block = 2^(32 − prefix).

| CIDR | Fixed bits | Free bits | Total addresses | Usable in an AWS subnet (−5) |
| --- | --- | --- | --- | --- |
| `/16` | 16 | 16 | 65,536 | 65,531 |
| `/20` | 20 | 12 | 4,096 | 4,091 |
| `/24` | 24 | 8 | 256 | 251 |
| `/26` | 26 | 6 | 64 | 59 |
| `/28` | 28 | 4 | 16 | 11 |

Trick to remember: a smaller number after the slash means a **bigger** block. `/16` is huge, `/28` is tiny.

Reading `10.0.1.0/24`: the first 24 bits (`10.0.1`) are fixed, the last octet is free, so the block is `10.0.1.0` to `10.0.1.255`.

### Subnet math in AWS

- A VPC's IPv4 block can be from `/16` (biggest) to `/28` (smallest).
- Each subnet is a slice of the VPC block, also between `/16` and `/28`, and subnets in one VPC must not overlap.
- AWS keeps **5 addresses in every subnet**. In `10.0.1.0/24` they are: `10.0.1.0` (network address), `10.0.1.1` (VPC router), `10.0.1.2` (DNS server), `10.0.1.3` (reserved for future use) and `10.0.1.255` (last address, not usable).

Worked example: VPC `10.0.0.0/16` cut into `/24` subnets gives 256 subnets of 251 usable IPs each:

| Subnet | CIDR | Range |
| --- | --- | --- |
| Public A | `10.0.1.0/24` | 10.0.1.0 to 10.0.1.255 |
| Private A | `10.0.2.0/24` | 10.0.2.0 to 10.0.2.255 |
| Public B (optional, second AZ) | `10.0.3.0/24` | 10.0.3.0 to 10.0.3.255 |
| Private B (optional, second AZ) | `10.0.4.0/24` | 10.0.4.0 to 10.0.4.255 |

Plan CIDRs so they don't overlap with other networks you may connect later (another VPC, your office VPN). Overlapping ranges can't be peered.

**Recap:** addresses = 2^(32 − prefix) · smaller prefix = bigger block · `/16` VPC, `/24` subnets · AWS keeps 5 IPs per subnet · private ranges are 10.x, 172.16-31.x, 192.168.x · public IPv4 costs $0.005/hour.

## 3. VPC and the VPC CIDR

**In one line:** a VPC is your own fenced-off network in one AWS region; everything else in this notebook lives inside it.

A **VPC** (Virtual Private Cloud) is your own private network inside AWS, cut off from everyone else's. Think of it as a gated housing estate: you decide the address range, the streets (subnets), the gates (gateways) and the guards (security groups). Nothing gets in or out unless you build a path for it.

### Key facts

- A VPC lives in **one region** (for example Mumbai, `ap-south-1`) but spans all of that region's **Availability Zones** (AZs), which are separate data centers.
- The **VPC CIDR** is the address range for the whole VPC, such as `10.0.0.0/16` (65,536 addresses). Every subnet must take its range from inside it.
- You can add more CIDR blocks later, but you can't shrink or change the first one, so pick a roomy one. `10.0.0.0/16` is the usual choice.
- Every region already has a **default VPC** (`172.31.0.0/16`) with public subnets, so a beginner can launch EC2 without building anything. Don't delete it; in this guide you build your own **custom VPC** to learn how the parts fit.
- A new custom VPC comes with a **main route table**, a **default network ACL** (allows everything) and a **default security group**. It does **not** come with an internet gateway, so nothing in it can reach the internet yet.
- A VPC itself costs nothing. You pay for things inside it, such as NAT gateways, public IPv4 addresses and EC2.

### Create a VPC (console, the "VPC only" way)

1. Pick your region at the top right (for example **Asia Pacific (Mumbai)**). Everything you build next must be in the same region.
2. Open the **VPC** console, then **Your VPCs**, then **Create VPC**.
3. **Resources to create:** choose **VPC only**.
4. **Name tag:**  `lab-vpc`.
5. **IPv4 CIDR block:** IPv4 CIDR manual input, `10.0.0.0/16`.
6. **IPv6 CIDR block:** No IPv6 CIDR block (keep it simple).
7. **Tenancy:** Default ("Dedicated" costs much more).
8. Click **Create VPC**.
9. Select the new VPC, **Actions**, **Edit VPC settings**, tick **Enable DNS hostnames** (and keep **Enable DNS resolution** on), then **Save**. This gives instances DNS names like `ec2-13-x-x-x.ap-south-1.compute.amazonaws.com`.

### Add another CIDR to an existing VPC

You can't change or remove a VPC's first (primary) CIDR, but you can add more ranges when it runs out of room.

1. **VPC** console, **Your VPCs**, select `lab-vpc`.
2. **Actions**, **Edit CIDRs**.
3. Click **Add new IPv4 CIDR**, choose **IPv4 CIDR manual input**, enter a range that doesn't overlap, for example `10.1.0.0/16`, and click **Save**, then **Close**.
4. Create subnets in the new range the usual way (section 4).

Rules: each block is between `/16` and `/28`, and it can't overlap the VPC's other blocks. A VPC holds up to 5 IPv4 blocks by default. If the first block is in `10.0.0.0/8`, extra blocks can't come from `172.16.0.0/12` or `192.168.0.0/16`. To remove an extra block, delete its subnets first. To start over with a different primary range, make a new VPC.

### The shortcut: "VPC and more"

The same Create VPC page has a **VPC and more** option that builds the VPC, subnets, route tables, internet gateway and (optionally) NAT gateways in one go, with a live preview diagram. It is great for real work, but build by hand at least once so you know what each piece does. If you use it, watch the **NAT gateways** setting: choose **None** or **In 1 AZ** unless you need more, because each NAT gateway is billed by the hour.

**Recap:** one region, many AZs · pick a roomy CIDR (`10.0.0.0/16`) · turn on DNS hostnames · a new VPC has no internet access until you add an IGW and routes · the VPC itself is free.

## 4. Subnets: public and private

**In one line:** a subnet is a slice of the VPC in one AZ; it is public if its route table points to the internet gateway and private if it doesn't.

A **subnet** is a smaller slice of your VPC's address range that lives in **one Availability Zone**. Subnets are how you separate servers the internet may touch from servers it must never touch.

### Public vs private: the only real difference is the route table

AWS has no "public" checkbox on a subnet. What makes a subnet public or private is **where its route table sends internet traffic (****`0.0.0.0/0`****)**:

|  | Public subnet | Private subnet |
| --- | --- | --- |
| Route for `0.0.0.0/0` | Internet gateway (`igw-...`) | NAT gateway (`nat-...`), or no route at all |
| Instances get a public IP | Yes (auto-assign on, or Elastic IP) | No |
| Reachable from the internet | Yes, if the security group allows it | No, never directly |
| Can reach the internet | Yes, directly | Only outbound, through the NAT gateway |
| Put here | Web servers, load balancers, bastion host, NAT gateway | Databases, app servers, anything internal |

### Create the two subnets (console)

Public subnet:

1. **VPC** console, **Subnets**, **Create subnet**.
2. **VPC ID:** choose `lab-vpc`.
3. **Subnet name:**  `public-subnet-1a`.
4. **Availability Zone:** pick one, for example `ap-south-1a`.
5. **IPv4 subnet CIDR block:**  `10.0.1.0/24`.
6. Click **Create subnet**.
7. Select `public-subnet-1a`, **Actions**, **Edit subnet settings**, tick **Enable auto-assign public IPv4 address**, **Save**. Now every instance launched here gets a public IP automatically.

Private subnet:

1. **Subnets**, **Create subnet**, VPC `lab-vpc`.
2. **Subnet name:**  `private-subnet-1a`.
3. **Availability Zone:** the same `ap-south-1a` (keeps NAT traffic in one AZ, which avoids cross-AZ data charges).
4. **IPv4 subnet CIDR block:**  `10.0.2.0/24`.
5. Click **Create subnet**. Leave auto-assign public IP **off**.

At this point both subnets are actually private: they both use the VPC's main route table, which only knows the local route. Sections 5 to 7 turn one of them public.

For real production, build a public and a private subnet in **two or more AZs** so one data-center failure doesn't take you down. For learning, one AZ is enough and cheaper.

**Recap:** public = route to IGW + auto-assign public IP · private = no route to IGW (NAT for outbound) · keep the NAT and the private subnet in the same AZ.

## 5. Internet gateway (IGW)

**In one line:** the internet gateway is the VPC's front door to the internet; public subnets reach the world through it, and so does the NAT gateway.

An **internet gateway** is the door between your VPC and the public internet. It does two jobs: it lets traffic leave the VPC to the internet and come back, and it translates an instance's private IPv4 to its public IPv4 (one-to-one NAT) on the way out and back.

- One VPC can have **one** IGW attached at a time, and one IGW belongs to one VPC.
- It is managed by AWS: highly available, scales automatically, no size to pick.
- The IGW itself is **free**. You pay for data going out to the internet and for public IPv4 addresses.
- Attaching an IGW is not enough on its own. A subnet only uses it once its route table has `0.0.0.0/0 → igw-...` (section 6), and an instance also needs a public IP and a security group that allows the traffic.

### Create and attach (console)

1. **VPC** console, **Internet gateways**, **Create internet gateway**.
2. **Name tag:**  `lab-igw`. Click **Create internet gateway**.
3. The new IGW shows state **Detached**. Click **Actions**, **Attach to VPC**.
4. Choose `lab-vpc` and click **Attach internet gateway**. State becomes **Attached**.

CLI equivalent, for reference:

```bash
IGW_ID=$(aws ec2 create-internet-gateway --query 'InternetGateway.InternetGatewayId' --output text)
aws ec2 attach-internet-gateway --internet-gateway-id "$IGW_ID" --vpc-id vpc-0123456789abcdef0
```

**Recap:** create → attach to VPC · one IGW per VPC · free · useless until a route table points `0.0.0.0/0` at it.

## 6. Route tables and subnet associations

**In one line:** a route table tells a subnet where to send traffic; pointing `0.0.0.0/0` at the IGW makes it public, at the NAT gateway makes it private with outbound internet.

A **route table** is a list of signposts: "to reach this destination, go through that target". Every subnet is linked to exactly one route table, and that link (the **association**) is what makes a subnet public or private.

### How a route table reads

| Destination | Target | Meaning |
| --- | --- | --- |
| `10.0.0.0/16` | `local` | Traffic to anything inside the VPC stays inside. Added automatically, can't be removed. |
| `0.0.0.0/0` | `igw-...` | Everything else (the whole internet) goes out the internet gateway. This makes a subnet **public**. |
| `0.0.0.0/0` | `nat-...` | Everything else goes to the NAT gateway. This makes a subnet **private with outbound internet**. |

- AWS picks the **most specific** match (longest prefix). A packet for `10.0.2.15` matches `10.0.0.0/16` (local) before `0.0.0.0/0`.
- Every VPC has a **main route table**. Any subnet you don't explicitly associate uses it. Good habit: leave the main table private (local route only) and make separate custom tables, so a new subnet is never public by accident.
- One route table can serve many subnets; a subnet can only use one route table.

### Create the public route table (console)

1. **VPC** console, **Route tables**, **Create route table**.
2. **Name:**  `public-rt`. **VPC:**  `lab-vpc`. Click **Create route table**.
3. Open the **Routes** tab, **Edit routes**, **Add route**.
4. **Destination:**  `0.0.0.0/0`. **Target:** Internet Gateway, then pick `lab-igw`. Click **Save changes**.
5. Open the **Subnet associations** tab, **Edit subnet associations**, tick `public-subnet-1a`, **Save associations**.

`public-subnet-1a` is now a real public subnet.

### Create the private route table (console)

1. **Route tables**, **Create route table**. **Name:**  `private-rt`. **VPC:**  `lab-vpc`. **Create**.
2. **Subnet associations**, **Edit subnet associations**, tick `private-subnet-1a`, **Save associations**.
3. Leave its routes as `local` only for now. You add `0.0.0.0/0 → NAT gateway` at the end of section 7, once the NAT gateway exists.

To check which table a subnet uses: **Subnets**, select the subnet, **Route table** tab.

**Recap:**  `local` route is automatic · most specific route wins · one table per subnet, many subnets per table · keep the main table private · `public-rt`: `0.0.0.0/0 → igw` · `private-rt`: `0.0.0.0/0 → nat`.

## 7. Elastic IP and NAT gateway

**In one line:** an Elastic IP is a public IP that never changes; a NAT gateway (which needs one) lets private servers go out to the internet while nobody can come in.

### Elastic IP (EIP)

An **Elastic IP** is a public IPv4 address you reserve in your account. Unlike a normal auto-assigned public IP, it **stays the same** when you stop and start an instance, and you can move it from one instance to another in seconds. Use it when the address must not change: a DNS record pointing at your server, a firewall allow-list, or a NAT gateway.

**Cost:** since February 2024 AWS charges **$0.005 per hour for every public IPv4 address**, attached or idle, Elastic or auto-assigned. That is about **$3.65 a month per address**. An EIP you allocated and forgot still costs the same, so release ones you don't use ([VPC pricing](https://aws.amazon.com/vpc/pricing/), [AWS announcement](https://aws.amazon.com/blogs/aws/new-aws-public-ipv4-address-charge-public-ip-insights/)).

Allocate and attach an EIP to an instance:

1. **EC2** console (or VPC console), **Elastic IPs**, **Allocate Elastic IP address**.
2. **Public IPv4 address pool:** Amazon's pool. Click **Allocate**. Optionally add a Name tag such as `web-eip`.
3. Select it, **Actions**, **Associate Elastic IP address**.
4. **Resource type:** Instance. Choose your public instance and its private IP. Click **Associate**.

The instance's public IP is now the EIP. Its old auto-assigned public IP is released.

To stop paying: **Actions**, **Disassociate Elastic IP address**, then **Actions**, **Release Elastic IP addresses**.

### NAT gateway

A **NAT gateway** (Network Address Translation) lets servers in a **private subnet** start connections **out** to the internet (to run `apt update`, `dnf install`, pull Docker images, call APIs) while nobody on the internet can start a connection **in** to them. It is a one-way valve.

How it works, step by step:

1. The private server `10.0.2.15` sends a packet to, say, the Ubuntu package mirror.
2. The private route table sends `0.0.0.0/0` to the NAT gateway, which sits in the **public** subnet.
3. The NAT gateway rewrites the source address to its own Elastic IP and forwards the packet through the internet gateway.
4. The reply comes back to the NAT gateway's EIP, which remembers the connection and passes it back to `10.0.2.15`.
5. A stranger who tries to connect to the NAT's EIP first gets nowhere, because there is no connection to match.

Key rules:

- A public NAT gateway must be created **in a public subnet** and needs an **Elastic IP**.
- A standard NAT gateway lives in **one AZ**. For high availability, use one per AZ, each with its own private route table. AWS has also added a **regional** NAT gateway mode that spans AZs; check the VPC docs if you need it later.
- It is managed by AWS: no server to patch, scales automatically.

**Cost (the expensive part of this lab):** a NAT gateway is billed **every hour it exists** plus **per GB** it processes, whether you use it or not. AWS's own example rate is **$0.045 per hour and $0.045 per GB** (US East, Ohio); Asia Pacific regions such as Mumbai or Singapore are a bit higher, so check the [pricing calculator](https://calculator.aws/). At $0.045 an hour, one NAT gateway left running costs about **$33 a month**, plus its Elastic IP at about $3.65. **Delete the NAT gateway and release its EIP when you finish practising.**

Cheaper options while learning: skip internet access for private servers and reach them with Session Manager through VPC endpoints (section 12), or temporarily add the NAT gateway only while you install packages.

### Create the NAT gateway (console)

1. **VPC** console, **NAT gateways**, **Create NAT gateway**.
2. **Name:**  `lab-nat`.
3. If the console asks for an **Availability mode**, choose **Zonal**. This lab uses one NAT gateway in one Availability Zone. (The **Regional** mode needs no subnet and AWS manages the IP addresses; it is billed per Availability Zone it covers, see [Regional NAT gateways](https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateways-regional.html).)
4. **Subnet:**  `public-subnet-1a` (the public one, not the private one).
5. **Connectivity type:** Public.
6. **Elastic IP allocation ID:** click **Allocate Elastic IP** (or pick one you already allocated).
7. Click **Create NAT gateway**. Wait until **State** is **Available** (a minute or two).

### Point the private subnet at it

1. **Route tables**, select `private-rt`, **Routes** tab, **Edit routes**, **Add route**.
2. **Destination:**  `0.0.0.0/0`. **Target:** NAT Gateway, then pick `lab-nat`.
3. **Save changes**.

Now `private-subnet-1a` has outbound internet through the NAT gateway and still has no inbound path.

### Cleaning up the NAT gateway

1. **NAT gateways**, select `lab-nat`, **Actions**, **Delete NAT gateway**, type `delete`.
2. Deleting the NAT gateway does **not** release its Elastic IP. Go to **Elastic IPs** and **Release** it.
3. Remove the `0.0.0.0/0` route from `private-rt` (it now shows as a blackhole).

### Internet gateway vs NAT gateway, side by side

Both lead to the internet, so they are easy to mix up. The IGW is the VPC's only real door; the NAT gateway is a one-way valve that private servers use, and it goes out **through** the IGW.

|  | Internet gateway (IGW) | NAT gateway |
| --- | --- | --- |
| Job | Connects the whole VPC to the internet | Lets private servers start connections out, hiding them behind one address |
| Traffic direction | Both ways: inbound and outbound | Outbound only (plus replies); nobody can start a connection in |
| Who uses it | Public subnets (and the NAT gateway itself) | Private subnets |
| Where it lives | Attached to the VPC, not inside any subnet | Inside a **public** subnet, in one AZ |
| Needs a public IP | The instances behind it need their own public IP or Elastic IP | Needs one Elastic IP for itself; the private servers need none |
| Route table entry | `0.0.0.0/0 → igw-...` in the public route table | `0.0.0.0/0 → nat-...` in the private route table |
| Depends on | Nothing | The IGW (it sends traffic out through it) |
| How many | One per VPC | One per AZ for high availability (or the regional mode) |
| Address translation | One-to-one: each instance's private IP ↔ its own public IP | Many-to-one: all private servers share the NAT's Elastic IP |
| Cost | Free (you pay for data out and public IPs) | About $0.045/hour (~$33/month) + per GB processed, plus its Elastic IP |
| IPv6 | Works for IPv6 too | IPv4 only; for IPv6 use an egress-only internet gateway |
| Use it when | A server must be reachable from the internet (web server, bastion) | A private server needs updates, packages or outside APIs but must stay unreachable |

Rule of thumb: if the internet must reach the server, use the IGW and a public subnet. If the server only needs to reach the internet, keep it private and use the NAT gateway.

**Recap:** EIP = static public IPv4, ~$3.65/month each, release when unused · NAT goes in the **public** subnet with an EIP · private route table points to it · ~$33/month + data, delete when you finish · deleting NAT doesn't release its EIP.

## 8. Security groups and network ACLs

**In one line:** security groups are stateful firewalls on each server, network ACLs are stateless firewalls on each subnet; you'll mostly use security groups.

Routes decide whether a path **exists**. Firewalls decide whether traffic on that path is **allowed**. AWS gives you two firewalls.

|  | Security group (SG) | Network ACL (NACL) |
| --- | --- | --- |
| Protects | One instance (its network interface) | A whole subnet |
| Rules | Allow only | Allow and Deny |
| Memory | **Stateful**: if a request is allowed in, the reply is allowed out automatically | **Stateless**: replies must be allowed separately (ephemeral ports 1024-65535) |
| Evaluation | All rules together | In order of rule number, lowest first; first match wins |
| Default | New SG: no inbound, all outbound | Default NACL: allow everything both ways |
| Day-to-day use | Your main tool | Leave at default unless you need a subnet-wide block |

### Security groups you need for this lab

**`public-web-sg`** (for the public server):

| Type | Port | Source | Why |
| --- | --- | --- | --- |
| SSH | 22 | My IP (for example `103.x.x.x/32`) | Only you can SSH in |
| HTTP | 80 | `0.0.0.0/0` | Anyone can load the website |
| HTTPS | 443 | `0.0.0.0/0` | Anyone can load the website over TLS |

Outbound: leave the default "All traffic to `0.0.0.0/0`".

**`private-app-sg`** (for the private server):

| Type | Port | Source | Why |
| --- | --- | --- | --- |
| SSH | 22 | `public-web-sg` (pick the SG itself, not an IP) | Only the bastion/public server can SSH in |
| Custom TCP | your app port, e.g. 8080 | `public-web-sg` | Optional: let the public server's Nginx proxy to an app here |

Outbound: default "All traffic". With Session Manager (section 12) you can delete the SSH rule entirely: the SSM agent only makes outbound HTTPS connections.

Using another **security group as the source** is a powerful trick: it means "any instance that has that SG", so it keeps working when IPs change.

### Create a security group (console)

1. **EC2** console (or VPC console), **Security Groups**, **Create security group**.
2. **Name:**  `public-web-sg`. **Description:**  `SSH from me, web from anyone`. **VPC:**  `lab-vpc` (easy to miss, it defaults to the default VPC).
3. **Inbound rules**, **Add rule** for each row in the table above. For SSH choose **Source: My IP** and the console fills your current public IP.
4. Click **Create security group**.
5. Repeat for `private-app-sg`. For its SSH rule, choose **Source: Custom** and start typing `sg-` to pick `public-web-sg`.

Your home or office IP in Bangladesh may change when the router reconnects. If SSH suddenly times out, update the "My IP" rule.

### Network ACL basics

You can see the default NACL under **VPC**, **Network ACLs**. Its rules are: rule `100` allow all, then `*` deny all. If you ever make a custom NACL, remember it is stateless: allowing inbound port 80 is not enough; you must also allow **outbound** to ports `1024-65535` for the replies, and the same in reverse for traffic your servers start. For this lab, leave NACLs at the default.

**Recap:** SG = allow-only, replies automatic · SSH only from My IP · 80/443 from anywhere on the web server · private server allows SSH only from `public-web-sg` (or nothing, with Session Manager) · leave NACLs at default.

## 9. Key pairs

**In one line:** a key pair is your SSH login: the public half sits on the server, the private `.pem` stays on your laptop.

A **key pair** is how you prove who you are when you SSH into a Linux server, instead of a password. It has two halves:

- The **public key** goes onto the server (AWS puts it in `~/.ssh/authorized_keys` of the default user at first boot).
- The **private key** (`.pem` file) stays on your computer. Anyone holding it can log in, so treat it like a password.

AWS shows you the private key **only once**, at creation. Lose it and you can't download it again; you would have to use Session Manager or EC2 Instance Connect to add a new key.

### Create a key pair (console)

1. **EC2** console, **Key Pairs** (under Network & Security), **Create key pair**.
2. **Name:**  `lab-key`.
3. **Key pair type:** ED25519 (modern and short) or RSA (works everywhere).
4. **Private key file format:**  `.pem` for OpenSSH on Linux, macOS or Windows 10/11; `.ppk` only for PuTTY.
5. Click **Create key pair**. The browser downloads `lab-key.pem`.

Move it somewhere safe and lock its permissions, or SSH refuses to use it ("UNPROTECTED PRIVATE KEY FILE"):

```bash
mkdir -p ~/.ssh
mv ~/Downloads/lab-key.pem ~/.ssh/
chmod 400 ~/.ssh/lab-key.pem
```

On Windows PowerShell, the equivalent is to remove inherited permissions:

```powershell
icacls $env:USERPROFILE\.ssh\lab-key.pem /inheritance:r /grant:r "$($env:USERNAME):(R)"
```

You can also import your own existing public key (`~/.ssh/id_ed25519.pub`) with **Actions**, **Import key pair**, so you never download a private key from AWS at all.

**Recap:** download once, can't re-download · `chmod 400` · never copy it to servers · lost it? use Session Manager or EICE to get in and add a new key.

## 10. EC2: launch the public server and the private server

**In one line:** an EC2 instance is a virtual server; its subnet and public IP setting decide whether it is a public server or a private server.

**EC2** (Elastic Compute Cloud) is a virtual server. You choose an operating system image (AMI), a size (instance type), where it lives (VPC and subnet), its firewall (security group) and its SSH key. The difference between a "public server" and a "private server" is only **which subnet** you put it in and **whether it gets a public IP**.

| Choice | Public server (`web-public`) | Private server (`app-private`) |
| --- | --- | --- |
| Subnet | `public-subnet-1a` | `private-subnet-1a` |
| Auto-assign public IP | Enable | Disable |
| Security group | `public-web-sg` | `private-app-sg` |
| IAM instance profile | `EC2-SSM-Role` (recommended) | `EC2-SSM-Role` (needed for Session Manager) |
| Reachable from internet | Yes, on the ports its SG allows | No |

Default login users by AMI: **Ubuntu** → `ubuntu`, **Amazon Linux 2023** → `ec2-user`, Debian → `admin`, RHEL → `ec2-user`.

### Launch the public server (console)

1. **EC2** console, **Instances**, **Launch instances**.
2. **Name:**  `web-public`.
3. **Application and OS Images:** Ubuntu Server 24.04 LTS (or Amazon Linux 2023).
4. **Instance type:**  `t3.micro` or whichever type the console labels "Free tier eligible" for your account.
5. **Key pair:**  `lab-key`.
6. **Network settings**, click **Edit**:
   - **VPC:**  `lab-vpc`.
   - **Subnet:**  `public-subnet-1a`.
   - **Auto-assign public IP:** Enable.
   - **Firewall:** Select existing security group, `public-web-sg`.
7. **Configure storage:** 8 GiB gp3 is enough for the lab.
8. **Advanced details**, **IAM instance profile:**  `EC2-SSM-Role`.
9. Optional, **User data** (runs once at first boot; this installs Nginx for you on Ubuntu):

```bash
#!/bin/bash
apt-get update -y
apt-get install -y nginx
systemctl enable --now nginx
echo "<h1>Hello from $(hostname -f)</h1>" > /var/www/html/index.html
```

10. Click **Launch instance**. In **Instances**, wait for **Instance state: Running** and **Status check:** all checks passed (the console may show 2/2 or 3/3, depending on the account).
11. Select it and note its **Public IPv4 address** and **Private IPv4 address**.

### Launch the private server (console)

1. **Launch instances** again. **Name:**  `app-private`.
2. Same AMI, instance type and key pair (`lab-key`).
3. **Network settings**, **Edit**:
   - **VPC:**  `lab-vpc`.
   - **Subnet:**  `private-subnet-1a`.
   - **Auto-assign public IP:** Disable.
   - **Firewall:** Select existing security group, `private-app-sg`.
4. **Advanced details**, **IAM instance profile:**  `EC2-SSM-Role`.
5. **Launch instance**. Note its **Private IPv4 address**, for example `10.0.2.15`. It has no public IP, and that's correct.

### Stop vs terminate

- **Stop:** the server shuts down; you stop paying for compute but still pay for its EBS disk. An auto-assigned public IP is released and changes on next start.
- **Terminate:** the server and (by default) its root disk are deleted for good.
- Both: **Instance state** menu on the Instances page.

**Recap:** public server = public subnet + public IP + `public-web-sg` · private server = private subnet + no public IP + `private-app-sg` · attach `EC2-SSM-Role` to both · user `ubuntu` or `ec2-user` · stop keeps the disk, terminate deletes.

## 11. AWS CLI and SSH to the public server

**In one line:** the AWS CLI manages AWS from your terminal; plain `ssh` with your key logs you into the public server.

The **AWS CLI** lets you do from a terminal everything you click in the console. You use it to find your servers' IPs, start and stop them, and (section 12) open Session Manager sessions.

### Install the AWS CLI v2

Linux (x86_64):

```bash
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip
unzip awscliv2.zip
sudo ./aws/install
aws --version
```

macOS:

```bash
curl "https://awscli.amazonaws.com/AWSCLIV2.pkg" -o AWSCLIV2.pkg
sudo installer -pkg AWSCLIV2.pkg -target /
aws --version
```

Windows (PowerShell or Command Prompt):

```powershell
msiexec.exe /i https://awscli.amazonaws.com/AWSCLIV2.msi
aws --version
```

### Set up an AWS CLI profile for your IAM user

A **profile** is a named set of credentials plus a default region and output format, saved on your computer. You can keep several side by side, for example `default` for your own account, `lab` for practice and `work` for your job, and pick one per command.

**Step 1. Create an access key for the IAM user** (in the console, after you created the user in section 1):

1. **IAM**, **Users**, click your user (for example `bayazid-admin`).
2. Open the **Security credentials** tab, scroll to **Access keys**, click **Create access key**.
3. **Use case:** Command Line Interface (CLI). AWS suggests alternatives (CloudShell, IAM Identity Center); tick the confirmation box and click **Next**.
4. Optional **Description tag**, for example `laptop-cli`. Click **Create access key**.
5. Copy the **Access key ID** (starts with `AKIA`) and the **Secret access key**, or click **Download .csv file**. The secret is shown **only once**; if you lose it, delete the key and create a new one.
6. Keep them like a password: never in Git, code, screenshots, chat or EC2 user data. A user can have at most two access keys at a time.

**Step 2. Save them as a profile:**

```bash
aws configure --profile lab
```

The four prompts:

| Prompt | What to type | Why |
| --- | --- | --- |
| `AWS Access Key ID` | The `AKIA...` value | Identifies which key you're using |
| `AWS Secret Access Key` | The secret value | Proves you own the key; stored on disk, never sent in plain text |
| `Default region name` | `ap-south-1` (Mumbai) or the region you build in | Commands go here unless you add `--region` |
| `Default output format` | `json`, `table`, `text` or `yaml` | How results print; `table` is easiest to read |

Run `aws configure` with no `--profile` to fill in the `default` profile instead, which is used whenever you don't name one.

**Step 3. Know where it's stored.** The CLI writes two plain-text files in your home folder (`~/.aws/` on Linux and macOS, `C:\Users\<you>\.aws\` on Windows). With a `default` and a `lab` profile they look like this:

`~/.aws/credentials` (the secrets):

```ini
[default]
aws_access_key_id = AKIAIOSFODNN7EXAMPLE
aws_secret_access_key = wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY

[lab]
aws_access_key_id = AKIAI44QH8DHBEXAMPLE
aws_secret_access_key = je7MtGbClwBF/2Zp9Utk/h3yCo8nvbEXAMPLEKEY
```

`~/.aws/config` (the settings):

```ini
[default]
region = ap-south-1
output = json

[profile lab]
region = ap-south-1
output = table
```

Note the difference: in `config` every profile except `default` is written `[profile lab]`; in `credentials` it is just `[lab]`. You can edit both files by hand.

**Step 4. Use the profile:**

```bash
# One command at a time
aws ec2 describe-instances --profile lab

# For the rest of this terminal session (Linux / macOS)
export AWS_PROFILE=lab
aws ec2 describe-instances          # now uses lab
unset AWS_PROFILE                   # back to default
# Windows PowerShell
$env:AWS_PROFILE = "lab"
Remove-Item Env:AWS_PROFILE
```

To make `lab` your everyday choice, either configure it as `default`, or add `export AWS_PROFILE=lab` to `~/.bashrc` or `~/.zshrc`. Order of priority: `--profile` on the command, then the environment variables `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` if set, then `AWS_PROFILE`, then `default`. If a command uses the wrong account, check for leftover environment variables with `env | grep AWS`.

**Step 5. Check who you are:**

```bash
aws sts get-caller-identity --profile lab
```

```json
{
    "UserId": "AIDAEXAMPLEUSERID",
    "Account": "123456789012",
    "Arn": "arn:aws:iam::123456789012:user/bayazid-admin"
}
```

The `Arn` shows the account and user the CLI is acting as. Run this first whenever something says `AccessDenied`.

Other handy commands:

```bash
aws configure list-profiles                         # names of all profiles
aws configure list --profile lab                    # which key, region and output lab uses, and where each came from
aws configure get region --profile lab              # read one setting
aws configure set region ap-southeast-1 --profile lab   # change one setting
```

**Step 6. Rotate or delete keys.** Change keys every few months, and at once if one may have leaked:

1. Create a second access key for the same user (Step 1).
2. Run `aws configure --profile lab` again with the new key, then `aws sts get-caller-identity --profile lab` to test it.
3. In **IAM**, user, **Security credentials**, **Access keys**, select the old key, **Actions**, **Deactivate**. Wait a day to be sure nothing still uses it.
4. **Actions**, **Delete** the old key.

The same from the CLI:

```bash
aws iam list-access-keys --user-name bayazid-admin
aws iam create-access-key --user-name bayazid-admin
aws iam update-access-key --user-name bayazid-admin --access-key-id AKIAOLDKEYEXAMPLE --status Inactive
aws iam delete-access-key --user-name bayazid-admin --access-key-id AKIAOLDKEYEXAMPLE
```

To remove a profile from your laptop, delete its blocks from both `~/.aws/credentials` and `~/.aws/config`.

### The safer option: an IAM Identity Center (SSO) profile

Access keys never expire on their own, so a leaked key works until you delete it. **IAM Identity Center** (formerly AWS SSO) gives the CLI short-lived credentials after a browser login instead, so nothing permanent sits on your laptop. It must first be enabled in the account (IAM Identity Center console, **Enable**), with a user and a permission set assigned to the account.

```bash
aws configure sso
# SSO session name: my-sso
# SSO start URL: https://d-xxxxxxxxxx.awsapps.com/start   (shown in the Identity Center console)
# SSO region: ap-south-1
# SSO registration scopes: sso:account:access   (press Enter)
# -> a browser opens; sign in and allow access
# pick the account and role, then default region, output format and a profile name, e.g. lab-sso

aws sso login --profile lab-sso          # each day, or when the session expires
aws sts get-caller-identity --profile lab-sso
aws sso logout
```

The resulting `~/.aws/config` holds no secrets:

```ini
[profile lab-sso]
sso_session = my-sso
sso_account_id = 123456789012
sso_role_name = AdministratorAccess
region = ap-south-1
output = json

[sso-session my-sso]
sso_start_url = https://d-xxxxxxxxxx.awsapps.com/start
sso_region = ap-south-1
sso_registration_scopes = sso:account:access
```

For a personal learning account, an IAM user with access keys is fine if you protect and rotate them. For work or shared accounts, prefer SSO.

### Useful EC2 commands

```bash
# All instances: ID, name, state, private IP, public IP
aws ec2 describe-instances \
  --query 'Reservations[].Instances[].[InstanceId, Tags[?Key==`Name`]|[0].Value, State.Name, PrivateIpAddress, PublicIpAddress]' \
  --output table

# Just the public IP of web-public
aws ec2 describe-instances \
  --filters "Name=tag:Name,Values=web-public" "Name=instance-state-name,Values=running" \
  --query 'Reservations[].Instances[].PublicIpAddress' --output text

# Start / stop
aws ec2 start-instances --instance-ids i-0123456789abcdef0
aws ec2 stop-instances  --instance-ids i-0123456789abcdef0

# Your VPCs and subnets
aws ec2 describe-vpcs --query 'Vpcs[].[VpcId, CidrBlock, Tags[?Key==`Name`]|[0].Value]' --output table
aws ec2 describe-subnets --filters "Name=vpc-id,Values=vpc-0123456789abcdef0" \
  --query 'Subnets[].[SubnetId, CidrBlock, AvailabilityZone, MapPublicIpOnLaunch]' --output table
```

### SSH into the public server

The CLI manages AWS; plain `ssh` logs into the server. You need: the public IP, the key, the right user, and port 22 open to your IP in `public-web-sg`.

```bash
PUBLIC_IP=$(aws ec2 describe-instances \
  --filters "Name=tag:Name,Values=web-public" "Name=instance-state-name,Values=running" \
  --query 'Reservations[].Instances[].PublicIpAddress' --output text)

ssh -i ~/.ssh/lab-key.pem ubuntu@"$PUBLIC_IP"      # Ubuntu
ssh -i ~/.ssh/lab-key.pem ec2-user@"$PUBLIC_IP"    # Amazon Linux
```

Type `yes` the first time to trust the server's fingerprint. Save typing with `~/.ssh/config`:

```text
Host bastion
    HostName 13.233.10.20        # the public IP or Elastic IP
    User ubuntu
    IdentityFile ~/.ssh/lab-key.pem
```

Then just `ssh bastion`. If you attach an Elastic IP, this entry never needs updating.

Other ways into the public server: **EC2 Instance Connect** in the console (EC2, select instance, **Connect**, **EC2 Instance Connect** tab) works in the browser if port 22 is open to AWS's Instance Connect range, and **Session Manager** works exactly as described for the private server below.

**Recap:** install CLI v2 · `aws configure` (keys) or `aws configure sso` · `aws sts get-caller-identity` · `aws ec2 describe-instances` for IPs · `ssh -i ~/.ssh/lab-key.pem ubuntu@<public-ip>` · put hosts in `~/.ssh/config`.

## 12. Reaching the private server

**In one line:** the private server has no public IP, so you reach it either through the public server (bastion) or through AWS's IAM-checked tunnels, Session Manager and EC2 Instance Connect Endpoint.

The private server has no public IP and no route in from the internet, so you can't SSH to it directly. There are five ways in. The first three use the public server as a **bastion** (also called a jump host): a hardened server whose only job is to be the stepping stone. The last two are AWS's "zero trust" options: access is checked by IAM, every session is logged, and you don't need a bastion at all.

### Way 1: ProxyJump through the bastion (best plain-SSH method)

Your key stays on your laptop. SSH opens a tunnel through the bastion and logs into the private server from your machine.

```bash
ssh -i ~/.ssh/lab-key.pem -o "ProxyCommand=ssh -i ~/.ssh/lab-key.pem -W %h:%p ubuntu@BASTION_PUBLIC_IP" ubuntu@10.0.2.15
```

Cleaner with `~/.ssh/config` (add under the `bastion` entry above):

```
Host app-private
    HostName 10.0.2.15           # the private server's private IP
    User ubuntu
    IdentityFile ~/.ssh/lab-key.pem
    ProxyJump bastion
```

Then `ssh app-private`. Needs: `private-app-sg` allows port 22 from `public-web-sg`.

### Way 2: SSH agent forwarding

You SSH to the bastion with `-A`, and the bastion borrows your laptop's key (via the agent) to reach the private server.

```bash
ssh-add ~/.ssh/lab-key.pem          # load the key into your local agent
ssh -A ubuntu@BASTION_PUBLIC_IP     # -A forwards the agent
# now on the bastion:
ssh ubuntu@10.0.2.15
```

The key file never lands on the bastion, but while you're connected, anyone with root on the bastion can use your agent. ProxyJump is safer.

### Way 3: copy the key onto the bastion (works, but avoid)

```bash
scp -i ~/.ssh/lab-key.pem ~/.ssh/lab-key.pem ubuntu@BASTION_PUBLIC_IP:~/.ssh/
ssh -i ~/.ssh/lab-key.pem ubuntu@BASTION_PUBLIC_IP
chmod 400 ~/.ssh/lab-key.pem
ssh -i ~/.ssh/lab-key.pem ubuntu@10.0.2.15
```

If the public server is ever hacked, the attacker now holds the key to every private server. Fine for a five-minute demo; never in real work.

### Way 4: AWS Systems Manager Session Manager (recommended)

**What it is:** Session Manager is part of AWS Systems Manager (SSM). A small program on the server, the **SSM Agent**, makes an **outbound** HTTPS (443) connection to the SSM service and waits. When you click "Start session" or run `aws ssm start-session`, AWS checks your IAM permissions and joins you to the server through that connection.

**Why it's better:** no inbound port 22, no public IP, no bastion, no SSH keys to manage. Access is controlled by IAM and every session start is recorded in CloudTrail; you can also log session output to S3 or CloudWatch. There's no extra charge for Session Manager on EC2.

**What it needs (all four, or the instance never shows up):**

1. **SSM Agent** on the server. It is preinstalled on Amazon Linux 2023 and on AWS's Ubuntu Server AMIs.
2. **IAM instance role** with `AmazonSSMManagedInstanceCore` (the `EC2-SSM-Role` from section 1) attached to the instance.
3. **A network path to SSM over HTTPS**, one of:
   - **through the NAT gateway** (private subnet route `0.0.0.0/0 → nat`), simplest if you already have one; or
   - **through VPC interface endpoints**, so the private subnet needs no internet at all. Create endpoints for `com.amazonaws.<region>.ssm`, `com.amazonaws.<region>.ssmmessages` and `com.amazonaws.<region>.ec2messages`. AWS still lists all three. From SSM Agent 3.3.40.0, Systems Manager uses `ssmmessages` instead of `ec2messages` whenever it can. Turn on **Enable private DNS** on each, keep the VPC's DNS hostnames and DNS resolution on, and give the endpoints a security group that allows **inbound TCP 443 from the VPC CIDR** (`10.0.0.0/16`).
4. **Your own IAM user** allowed to start sessions (`AdministratorAccess` covers it; a narrow policy allows `ssm:StartSession` on the instance).

**Cost of the endpoint path:** interface endpoints are billed per endpoint per AZ per hour plus per GB. AWS's pricing example uses **$0.01 per hour** per endpoint and **$0.01 per GB** ([PrivateLink pricing](https://aws.amazon.com/privatelink/pricing/)), so three endpoints in one AZ is about $22 a month. Cheaper than a NAT gateway (~$33), not free, so delete them when you finish too.

Create the endpoints (console):

1. Create a security group `ssm-endpoint-sg` in `lab-vpc` with inbound **HTTPS 443** from `10.0.0.0/16`.
2. **VPC** console, **Endpoints**, **Create endpoint**.
3. **Type:** AWS services. Search `ssm`, pick `com.amazonaws.ap-south-1.ssm`.
4. **VPC:**  `lab-vpc`. Under **Additional settings**, keep **Enable DNS name** ticked.
5. **Subnets:** tick `ap-south-1a`, choose `private-subnet-1a`.
6. **Security groups:**  `ssm-endpoint-sg`. Click **Create endpoint**.
7. Repeat for `ssmmessages` and `ec2messages`.

Connect from the console:

1. Wait a few minutes after launch, then check **Systems Manager**, **Fleet Manager** (managed nodes): your instance should be listed as online.
2. **EC2** console, select `app-private`, **Connect**, **Session Manager** tab, **Connect**. A shell opens in the browser.
3. You start as `ssm-user`. Switch with `sudo su - ubuntu` (or `sudo -i` for root).

Connect from the CLI. First install the **Session Manager plugin** for the AWS CLI:

```bash
# Ubuntu / Debian
curl "https://s3.amazonaws.com/session-manager-downloads/plugin/latest/ubuntu_64bit/session-manager-plugin.deb" -o session-manager-plugin.deb
sudo dpkg -i session-manager-plugin.deb

# macOS (Homebrew)
brew install --cask session-manager-plugin   # community cask; AWS documents the signed .pkg installer instead

session-manager-plugin   # prints a success message if installed
```

(Windows: download and run `SessionManagerPluginSetup.exe` from the AWS Session Manager plugin page.)

Then:

```bash
# A shell on the private server
aws ssm start-session --target i-0123456789abcdef0

# Forward the server's port 80 to your laptop's 8080, then open http://localhost:8080
aws ssm start-session --target i-0123456789abcdef0 \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["80"],"localPortNumber":["8080"]}'

# Reach something behind the server (for example a database) through it
aws ssm start-session --target i-0123456789abcdef0 \
  --document-name AWS-StartPortForwardingSessionToRemoteHost \
  --parameters '{"host":["10.0.2.50"],"portNumber":["5432"],"localPortNumber":["5432"]}'
```

**SSH over SSM** (lets you use `ssh`, `scp` and VS Code Remote-SSH with no port 22 open in any security group). Add to `~/.ssh/config`:

```text
Host i-* mi-*
    ProxyCommand sh -c "aws ssm start-session --target %h --document-name AWS-StartSSHSession --parameters 'portNumber=%p'"
```

Then:

```bash
ssh -i ~/.ssh/lab-key.pem ubuntu@i-0123456789abcdef0
scp -i ~/.ssh/lab-key.pem ./app.tar.gz ubuntu@i-0123456789abcdef0:/tmp/
```

You still need the key for SSH-over-SSM, but the SSH rule in `private-app-sg` can be deleted.

### Way 5: EC2 Instance Connect Endpoint (EICE)

**What it is:** an AWS-managed endpoint you place in your VPC. It opens a private tunnel from AWS to an instance's private IP on port 22, after checking IAM. No public IP, no bastion, no agent needed on the server. There is **no additional charge** for EICE itself; cross-AZ data transfer is billed if the endpoint and instance are in different AZs ([AWS docs](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-with-ec2-instance-connect-endpoint.html)). Limits: one endpoint per VPC and per subnet, up to five per account per Region, 20 concurrent connections per endpoint, and each connection lasts at most 1 hour ([quotas](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/eice-quotas.html)).

Set it up:

1. Create SG `eice-sg` in `lab-vpc` with **no inbound rules** and an **outbound** rule: SSH 22 to `private-app-sg`.
2. Edit `private-app-sg`: inbound SSH 22 from `eice-sg`.
3. **VPC** console, **Endpoints**, **Create endpoint**, **Type:** EC2 Instance Connect Endpoint. **VPC:**  `lab-vpc`, **Security group:**  `eice-sg`, **Subnet:**  `private-subnet-1a`. Create, then wait for **Available**.
4. Connect in the browser: **EC2**, select `app-private`, **Connect**, **EC2 Instance Connect** tab, **Connect using EC2 Instance Connect Endpoint**, pick the endpoint, **Connect**.

Or from your terminal (AWS CLI v2, your IAM user needs `ec2-instance-connect:OpenTunnel`):

```bash
# Simplest
aws ec2-instance-connect ssh --instance-id i-0123456789abcdef0 --os-user ubuntu --connection-type eice

# Using your own key with normal ssh
ssh -i ~/.ssh/lab-key.pem ubuntu@i-0123456789abcdef0 \
  -o ProxyCommand='aws ec2-instance-connect open-tunnel --instance-id i-0123456789abcdef0'
```

### Which one to use

| Way | Needs a bastion | Inbound port 22 | Key on bastion | Extra cost | Verdict |
| --- | --- | --- | --- | --- | --- |
| 1. ProxyJump | Yes | Yes (bastion + private) | No | Bastion's public IP and instance | Best plain-SSH method |
| 2. Agent forwarding | Yes | Yes | No, but agent is exposed while connected | Same as above | OK, ProxyJump is safer |
| 3. Copy key | Yes | Yes | **Yes** | Same as above | Avoid |
| 4. Session Manager | No | **No** | No keys needed | Free itself; NAT or ~$15-22/month of endpoints | Recommended default |
| 5. EICE | No | Only from the endpoint | No | Free | Great when you want real SSH without a bastion |

Sources: [Session Manager VPC endpoints](https://docs.aws.amazon.com/systems-manager/latest/userguide/setup-create-vpc), [EC2 Instance Connect Endpoint](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-using-eice.html).

**Recap:** ProxyJump = best SSH way, key stays on laptop · never copy keys to the bastion · Session Manager = role + agent + path to SSM (NAT or endpoints) + `aws ssm start-session` · EICE = free, real SSH, no bastion, 1-hour sessions.

## 13. Install Nginx

**In one line:** Nginx is the web server that answers on ports 80 and 443; install it with `apt` on Ubuntu or `dnf` on Amazon Linux.

**Nginx** is a web server: it listens on port 80 (HTTP) and 443 (HTTPS) and serves web pages, or passes requests on to an app behind it (a "reverse proxy"). Installing it needs internet access from the server: the public server has it through the IGW; the private server only through the NAT gateway.

### Ubuntu (24.04 / 22.04)

```bash
sudo apt update
sudo apt install -y nginx
sudo systemctl enable --now nginx     # start now and at every boot
systemctl status nginx --no-pager     # should say active (running)
curl -I http://localhost              # should return HTTP/1.1 200 OK
```

- Web root: `/var/www/html/`
- Site config: `/etc/nginx/sites-available/default` (enabled via the link in `/etc/nginx/sites-enabled/`)
- Logs: `/var/log/nginx/access.log` and `/var/log/nginx/error.log`
- Ubuntu's own firewall `ufw` is off on AWS AMIs by default (`sudo ufw status` shows inactive). If you turn it on, also run `sudo ufw allow 'Nginx Full'` and `sudo ufw allow OpenSSH` first.

### Amazon Linux 2023

```bash
sudo dnf install -y nginx
sudo systemctl enable --now nginx
systemctl status nginx --no-pager
curl -I http://localhost
```

- Web root: `/usr/share/nginx/html/`
- Config: `/etc/nginx/nginx.conf`, plus your own files in `/etc/nginx/conf.d/*.conf`
- Logs: `/var/log/nginx/`

### Change the page

```bash
echo '<h1>Hello from my AWS public server</h1>' | sudo tee /var/www/html/index.html        # Ubuntu
echo '<h1>Hello from my AWS public server</h1>' | sudo tee /usr/share/nginx/html/index.html # Amazon Linux
```

### Everyday commands

```bash
sudo nginx -t                  # check config syntax before reloading
sudo systemctl reload nginx    # apply config changes without downtime
sudo systemctl restart nginx   # full restart
sudo tail -f /var/log/nginx/access.log /var/log/nginx/error.log
```

### Optional: public Nginx in front of an app on the private server

A common real pattern: only the public server faces the internet, and it forwards requests to an app running on the private server (for example on port 8080). `private-app-sg` must allow port 8080 from `public-web-sg` (section 8). On the public Ubuntu server, replace the `location /` block in `/etc/nginx/sites-available/default`:

```nginx
location / {
    proxy_pass http://10.0.2.15:8080;   # the private server's private IP
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

Then `sudo nginx -t && sudo systemctl reload nginx`. In production this job is usually done by an Application Load Balancer instead.

**Recap:** install → `systemctl enable --now nginx` → `curl -I localhost` · `nginx -t` before every reload · web root `/var/www/html` (Ubuntu) or `/usr/share/nginx/html` (Amazon Linux).

## 14. Make the public server reachable from the internet

**In one line:** a server is reachable from the internet only when the IGW, the route, the public IP, the security group and Nginx are all in place.

For anyone in the world to open `http://<your-ip>`, **five things must all be true**. If one is missing, the page times out. Check them in this order:

1. **The VPC has an internet gateway attached** (section 5).
2. **The subnet's route table sends** **`0.0.0.0/0`** **to that IGW** (section 6). Check: **VPC**, **Subnets**, select `public-subnet-1a`, **Route table** tab.
3. **The instance has a public IPv4 or an Elastic IP** (sections 7 and 10). Check: **EC2**, select instance, **Public IPv4 address** is not empty.
4. **The security group allows the ports**: inbound HTTP 80 and HTTPS 443 from `0.0.0.0/0` (and `::/0` if you use IPv6) on `public-web-sg` (section 8). The network ACL must also allow them; the default one does.
5. **Nginx is running and listening** on the server (section 13): `sudo ss -tlnp | grep ':80'` shows nginx.

### Test it

From the server itself (proves Nginx works):

```bash
curl -I http://localhost
```

From your laptop (proves the whole path works):

```bash
curl -I http://13.233.10.20     # your public IP or Elastic IP
```

Or open `http://13.233.10.20` in a browser. Use `http://`, not `https://`: HTTPS only works after you install a TLS certificate.

### Give it a stable address and a name

- Attach an **Elastic IP** so the IP survives stop/start (section 7).
- Point a domain at it: create an **A record** (for example `app.example.com → 13.233.10.20`) in Route 53 or your domain registrar's DNS.
- Add HTTPS with a free Let's Encrypt certificate (needs the domain to point at the server first, and port 80 and 443 open):

```bash
# Ubuntu
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d app.example.com
```

### Common mistakes

| Symptom | Usual cause |
| --- | --- |
| Browser spins, then times out | Port 80 not open in the SG, route table missing `0.0.0.0/0 → igw`, or the instance is in the private subnet |
| "Connection refused" right away | Path is fine, but Nginx isn't running: `sudo systemctl start nginx` |
| Works by IP, not by domain | DNS A record wrong or not propagated yet |
| Worked yesterday, not today | Instance was stopped and started, so its auto-assigned public IP changed. Use an Elastic IP |
| `https://` fails, `http://` works | No certificate installed yet, or port 443 not open |
| Security group edited but nothing changed | You edited the SG of a different VPC, or the instance uses another SG. Check **Security** tab on the instance |

**Recap:** IGW attached → route `0.0.0.0/0 → igw` → public IP or EIP → SG 80/443 open → Nginx running → test with `curl -I http://<ip>` from your laptop.

## 15. Costs and cleanup

**In one line:** most of this lab is free; the NAT gateway, public IPv4 addresses and VPC endpoints are what cost money while they exist.

The NAT gateway is the one item in this lab that quietly runs up a bill. Everything else is free or cents.

| Item | Billed how | Rough monthly cost if left running |
| --- | --- | --- |
| VPC, subnets, route tables, IGW, security groups, NACLs | Free | $0 |
| IAM users, groups, roles | Free | $0 |
| NAT gateway | Per hour + per GB processed | About $33 at $0.045/hour, more in Asia Pacific regions, plus data |
| Public IPv4 (auto-assigned or Elastic IP, in use or idle) | $0.005 per hour each | About $3.65 per address |
| Interface VPC endpoints (for SSM) | Per endpoint per AZ per hour + per GB | About $7 each at $0.01/hour |
| EC2 Instance Connect Endpoint | No extra charge | $0 (cross-AZ data aside) |
| Session Manager | No extra charge on EC2 | $0 |
| EC2 `t3.micro` | Per second while running | Depends on region; check the console |
| EBS disk (8 GiB gp3) | Per GB-month, even when the instance is stopped | Under $1 |

New AWS accounts opened since mid-2025 get a free plan instead of the old 12-month free tier. You get $100 in credits at sign-up and can earn up to $100 more by completing activities. The plan ends after 6 months or when the credits run out, whichever comes first ([AWS announcement](https://aws.amazon.com/about-aws/whats-new/2025/07/aws-free-tier-credits-month-free-plan)). Credits are used up by things like the NAT gateway too. Check **Billing and Cost Management**, **Free Tier** and **Bills** each time you finish practising, and set a **budget alert** (Billing, **Budgets**, **Create budget**, for example $5).

### Cleanup order after practice

Delete in this order, because AWS won't delete something another resource still uses:

1. **Terminate** both EC2 instances.
2. **Delete the NAT gateway**, wait until it shows **Deleted**.
3. **Release all Elastic IPs** (the NAT's and the web server's).
4. Delete **VPC endpoints** (SSM interface endpoints, EC2 Instance Connect Endpoint).
5. **Detach** and **delete** the internet gateway.
6. Delete custom **route tables**, **subnets** and **security groups**.
7. Delete the **VPC** (deleting the VPC from the console also offers to remove what's left inside it).

Or keep the free parts (VPC, subnets, route tables, SGs, IGW) for next time and only delete the NAT gateway, EIPs and endpoints, and stop the instances.

## 16. Troubleshooting

**In one line:** when something doesn't connect, walk the path: route, public IP, security group, then the service on the server.

Find the row that matches what you see, check the likely cause in the middle column, then apply the fix.

| Symptom | Likely cause (check this) | Fix |
| --- | --- | --- |
| Can't find your VPC, server or key pair in the console | Wrong region picked at the top right; VPCs, servers and key pairs belong to one region | Switch to Asia Pacific (Mumbai) `ap-south-1` |
| IAM user gets "not authorized to perform" in the console | No policy on the user or on its group | Add the user to a group that has the policy, or attach it (section 1) |
| Subnet won't create: CIDR "conflicts with another subnet" | The range overlaps a subnet already in the VPC | List the VPC's subnets, then pick an unused range such as `10.0.3.0/24` |
| Subnet won't create: CIDR "invalid" or not in the VPC | The range is outside the VPC CIDR, or bigger than `/16` or smaller than `/28` | Use a range inside the VPC CIDR, between `/16` and `/28`; add a CIDR to the VPC if it's full (section 3) |
| Can't attach the internet gateway | The VPC already has one, or this IGW is attached to another VPC | One IGW per VPC: use the attached one, or detach it first |
| Server in the public subnet has no public IP | Auto-assign public IPv4 was off on the subnet and at launch | Turn it on in the subnet settings for new servers; attach an Elastic IP to this one |
| NAT gateway shows Failed, or the private server is still offline | NAT made in the private subnet or as Private, or the route is missing | Recreate it as Public, in the public subnet, with an Elastic IP; check the private route table |
| Can't release an Elastic IP | It's still associated | Disassociate it first, then release |
| Can't delete the VPC: "has dependencies" | NAT gateway, network interfaces, servers or endpoints still inside | Delete in the cleanup order (section 15) |
| `ssh` to public server times out | SG inbound 22 from your current IP? Instance has public IP? Route `0.0.0.0/0 → igw`? | Update the "My IP" rule (your ISP IP may have changed); add the route; assign an EIP |
| `Permission denied (publickey)` | Right user (`ubuntu` vs `ec2-user`)? Right key? | Use the AMI's default user and the key pair chosen at launch |
| `UNPROTECTED PRIVATE KEY FILE` | Key file permissions | `chmod 400 ~/.ssh/lab-key.pem` |
| Can't SSH from bastion to private server | `private-app-sg` inbound 22 from `public-web-sg`? Using the private IP? | Add the SG rule; use `10.0.x.x`, not a public IP |
| `apt update` hangs on the private server | Private route table has `0.0.0.0/0 → nat`? NAT in the **public** subnet and **Available**? | Fix the route; recreate NAT in the public subnet |
| Private server not in Session Manager / Fleet Manager | IAM role attached? Route to NAT or SSM endpoints? Endpoint SG allows 443 from VPC? DNS hostnames on? | Attach `EC2-SSM-Role`, then wait 5 to 10 minutes or reboot; fix network path |
| `SessionManagerPlugin is not found` | Plugin installed on your laptop? | Install the Session Manager plugin (section 12) |
| `AccessDenied` from the CLI | `aws sts get-caller-identity` shows the expected user? | Fix the profile or attach the needed policy to your user/group |
| Website times out, SSH works | SG port 80 open to `0.0.0.0/0`? | Add HTTP 80 (and 443) rules |
| Website "connection refused" | Nginx running? | `sudo systemctl enable --now nginx`, check `sudo nginx -t` |
| Public IP changed after stop/start | Auto-assigned IPs are released on stop | Attach an Elastic IP |
| Unexpected bill | NAT gateway, idle EIPs or endpoints left running | Delete them (section 15) and set a budget alert |

Useful checks on the server:

```bash
ip addr                       # shows only the private IP, that's normal
curl -s https://checkip.amazonaws.com   # shows the public IP the internet sees (EIP or NAT's EIP)
sudo ss -tlnp                 # which ports are listening
ping -c 3 8.8.8.8             # outbound internet works? (ICMP must be allowed outbound, it is by default)
```

The **VPC Reachability Analyzer** (VPC console, **Reachability Analyzer**) can trace a path between, say, the internet gateway and an instance on port 80 and tell you exactly which route or rule blocks it. Each analysis has a small charge.

## 17. Glossary

**In one line:** every term in this notebook, in a sentence each.

| Term | Meaning |
| --- | --- |
| AMI | Amazon Machine Image: the OS template an EC2 instance boots from (Ubuntu, Amazon Linux) |
| Availability Zone (AZ) | One or more separate data centers inside a region, e.g. `ap-south-1a` |
| Bastion / jump host | A public server used only as a stepping stone to reach private servers |
| CIDR | A way to write an IP range: `10.0.0.0/16` = 65,536 addresses |
| EC2 | Elastic Compute Cloud: AWS virtual servers |
| EC2 Instance Connect Endpoint (EICE) | AWS-managed endpoint that lets you SSH to private IPs without a bastion |
| Egress-only internet gateway | IPv6-only gateway that allows outbound but not inbound connections |
| Elastic IP (EIP) | A reserved, static public IPv4 address you can move between instances |
| Ephemeral ports | Temporary high ports (1024-65535) used for replies; matter for NACLs |
| IAM | Identity and Access Management: users, groups, roles, policies |
| IAM role | Identity with permissions but no password; assumed for short-lived access |
| Instance profile | Container that lets an EC2 instance use an IAM role |
| Internet gateway (IGW) | The VPC's door to the internet; also maps private to public IPv4 |
| IPv4 / IPv6 | 32-bit addresses (scarce) / 128-bit addresses (plentiful) |
| Key pair | Public key on the server + private `.pem` on your laptop, for SSH login |
| Least privilege | Give only the permissions a job needs |
| Main route table | The VPC's default route table, used by subnets with no explicit association |
| NAT gateway | Lets private-subnet servers reach the internet outbound only |
| Network ACL (NACL) | Stateless, subnet-level firewall with allow and deny rules |
| Policy | JSON document listing allowed or denied actions on resources |
| Private IP | Address only reachable inside the VPC |
| Private subnet | Subnet whose route table has no route to the IGW |
| Public IP | Address reachable from the internet |
| Public subnet | Subnet whose route table sends `0.0.0.0/0` to the IGW |
| Region | A geographic area with several AZs, e.g. Mumbai `ap-south-1`, Singapore `ap-southeast-1` |
| Route table | Rules that decide where traffic from a subnet goes |
| Security group (SG) | Stateful, instance-level firewall with allow rules |
| Session Manager | Part of AWS Systems Manager (SSM): shell access through an agent, no open ports |
| SSM Agent | Program on the instance that connects out to Systems Manager |
| Subnet | A slice of the VPC's IP range in one AZ |
| User data | Script that runs once at an instance's first boot |
| VPC | Virtual Private Cloud: your isolated private network in AWS |
| VPC endpoint | Private connection from your VPC to an AWS service, no internet needed |

## 18. Common confusions

**In one line:** pairs that sound alike but do different jobs, each settled in a sentence.

| You might mix up | The difference |
| --- | --- |
| Public subnet vs private subnet | Same kind of object; only the route table differs. Route to an IGW = public; no IGW route = private. |
| Internet gateway vs NAT gateway | IGW lets traffic in and out for public subnets; NAT lets private subnets go out only (table in section 7). |
| Security group vs network ACL | SG is a stateful allow-list on each server; NACL is a stateless allow/deny list on a whole subnet. |
| Public IP vs Elastic IP | Both are public IPv4 at $0.005/hour. A normal public IP changes when you stop and start; an Elastic IP stays yours until you release it. |
| Public IP vs private IP | Private works only inside the VPC and every instance has one; public is reachable from the internet and is optional. |
| VPC CIDR vs subnet CIDR | The VPC CIDR is the whole range (`10.0.0.0/16`); each subnet CIDR is a non-overlapping slice of it (`10.0.1.0/24`). |
| Route table vs security group | Route table says where traffic can **go**; the security group says whether a server **accepts** it. You need both. |
| IAM user vs IAM role | A user is a person or app with permanent credentials; a role has no credentials and is assumed for short-lived access, e.g. by EC2. |
| Key pair vs access key | Key pair logs you into a Linux server over SSH; an access key logs the AWS CLI into your AWS account. |
| Bastion SSH vs Session Manager | Bastion needs a public server and port 22; Session Manager needs the SSM role and agent, and no open port. |
| Session Manager vs EC2 Instance Connect Endpoint | Session Manager goes through the SSM agent (needs NAT or endpoints); EICE tunnels real SSH to port 22 from inside the VPC, free, no agent. |
| Stop vs terminate | Stop pauses the server and keeps the disk; terminate deletes it for good. |
| Delete NAT gateway vs release Elastic IP | Deleting the NAT does not release its Elastic IP; you must release it separately or keep paying. |

## 19. Cheat sheet

**In one line:** the whole lab on one screen.

| Piece | Lab value | Key setting |
| --- | --- | --- |
| VPC | `lab-vpc`  `10.0.0.0/16` | DNS hostnames on |
| Public subnet | `10.0.1.0/24`, `ap-south-1a` | Auto-assign public IP on; `public-rt` |
| Private subnet | `10.0.2.0/24`, `ap-south-1a` | Auto-assign off; `private-rt` |
| Internet gateway | `lab-igw` | Attached to `lab-vpc` |
| `public-rt` | `0.0.0.0/0 → lab-igw` | Associated with public subnet |
| NAT gateway | `lab-nat` in public subnet | Elastic IP; delete when you finish |
| `private-rt` | `0.0.0.0/0 → lab-nat` | Associated with private subnet |
| `public-web-sg` | 22 from My IP; 80, 443 from `0.0.0.0/0` | On `web-public` |
| `private-app-sg` | 22 from `public-web-sg` | On `app-private` |
| IAM role | `EC2-SSM-Role` | `AmazonSSMManagedInstanceCore` |

Commands you'll use most:

```bash
aws sts get-caller-identity                                   # who am I
aws ec2 describe-instances --query 'Reservations[].Instances[].[InstanceId,State.Name,PrivateIpAddress,PublicIpAddress]' --output table
ssh -i ~/.ssh/lab-key.pem ubuntu@<public-ip>                   # public server
ssh -J ubuntu@<public-ip> ubuntu@10.0.2.15                     # private server via bastion (key loaded with ssh-add)
aws ssm start-session --target <instance-id>                   # private server via Session Manager
aws ec2-instance-connect ssh --instance-id <instance-id> --os-user ubuntu --connection-type eice
sudo apt install -y nginx && sudo systemctl enable --now nginx  # Ubuntu web server
sudo dnf install -y nginx && sudo systemctl enable --now nginx  # Amazon Linux web server
curl -I http://<public-ip>                                    # test from your laptop
```

Before you log off: delete the NAT gateway, release Elastic IPs, delete VPC endpoints, stop or terminate the instances.

## Sources

Prices and limits were checked against AWS pages on 14 December 2026:

- [Amazon VPC pricing](https://aws.amazon.com/vpc/pricing/) (public IPv4, NAT gateway)
- [New AWS public IPv4 address charge](https://aws.amazon.com/blogs/aws/new-aws-public-ipv4-address-charge-public-ip-insights/)
- [AWS PrivateLink pricing](https://aws.amazon.com/privatelink/pricing/)
- [EC2 Instance Connect Endpoint overview](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-with-ec2-instance-connect-endpoint.html) and [connecting with it](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-using-eice.html)
- [VPC endpoints for Systems Manager](https://docs.aws.amazon.com/systems-manager/latest/userguide/setup-create-vpc)
- [VPC CIDR blocks](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-cidr-blocks.html) and [adding a CIDR to a VPC](https://docs.aws.amazon.com/vpc/latest/userguide/add-ipv4-cidr.html)
- [AWS Free Tier credits and free plan](https://aws.amazon.com/about-aws/whats-new/2025/07/aws-free-tier-credits-month-free-plan)

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/vpc-and-ec2/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/vpc-and-ec2/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[Phase index](README.md) · [Next: AWS console build steps: IAM to EC2 →](02-aws-console-build-steps.md)

<!-- /github-only -->
