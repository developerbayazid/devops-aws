<!-- github-only -->

[Home](../../README.md) / [Step 0: Start here](README.md) / AWS console build steps: IAM to EC2

[← Previous: AWS networking and EC2 study guide](01-aws-networking-and-ec2-study-guide.md) · [Phase index](README.md) · [Next: Billing alerts and cost control on AWS →](../01-foundations/01-billing-alerts-and-cost-control.md)

<!-- /github-only -->

# AWS console build steps: IAM to EC2

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/account-setup/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/account-setup/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 2 of 2** in Step 0: Start here\
> **Know first:** Read alongside the study guide.\
> **Cost warning:** this lab has resources that bill by the hour. Do the clean-up the same day.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Step 1: IAM users, groups, permissions and roles](#step-1-iam-users-groups-permissions-and-roles)
- [Step 2: Key pair (.pem file)](#step-2-key-pair-pem-file)
- [Step 3: VPC and its CIDR](#step-3-vpc-and-its-cidr)
- [Step 4: Public and private subnets](#step-4-public-and-private-subnets)
- [Step 5: Internet gateway](#step-5-internet-gateway)
- [Step 6: Route tables and subnet associations](#step-6-route-tables-and-subnet-associations)
- [Step 7: Elastic IP and NAT gateway](#step-7-elastic-ip-and-nat-gateway)
- [Step 8: Security groups](#step-8-security-groups)
- [Step 9: Launch EC2 servers in your VPC and subnets](#step-9-launch-ec2-servers-in-your-vpc-and-subnets)
- [Step 10: Install Nginx and open the website](#step-10-install-nginx-and-open-the-website)

<!-- /github-only -->

Short click steps for the whole lab, in build order. Pick your region at the top right first, for example **Asia Pacific (Mumbai)**  `ap-south-1`, and keep it for every step. Each step ends with where to find the longer explanation in the [AWS networking and EC2 study guide](01-aws-networking-and-ec2-study-guide.md).

## Step 1: IAM users, groups, permissions and roles

**Create a group with permissions:**

1. **IAM**, **User groups**, **Create group**.
2. **User group name:**  `DevOps-Lab`.
3. **Attach permissions policies:** tick `AdministratorAccess` for the lab. (`AmazonEC2FullAccess` and `AmazonVPCFullAccess` alone are not enough: they lack `iam:PassRole`, which you need in step 9 to attach `EC2-SSM-Role`.)
4. Click **Create user group**.

**Create a user and put it in the group:**

1. **IAM**, **Users**, **Create user**.
2. **User name:**  `bayazid-admin`.
3. Tick **Provide user access to the AWS Management Console**, choose **I want to create an IAM user**, and set a **Custom password**.
4. Click **Next**. Under **Permissions options**, choose **Add user to group** and tick `DevOps-Lab`.
5. Click **Next**, then **Create user**. Save the sign-in URL shown.
6. Open the user, **Security credentials**, **Assign MFA device**.

**Add an existing user to a group:**

1. **IAM**, **User groups**, click `DevOps-Lab`.
2. **Users** tab, **Add users**, tick the user, **Add users**.

**Attach a policy to a group:**

1. **IAM**, **User groups**, click the group, **Permissions** tab.
2. **Add permissions**, **Attach policies**, tick the policy, **Attach policies**.

**Attach a policy directly to a user:**

1. **IAM**, **Users**, click the user, **Permissions** tab.
2. **Add permissions**, **Add permissions**, choose **Attach policies directly**.
3. Tick the policy, **Next**, **Add permissions**.

**Create a role for EC2:**

1. **IAM**, **Roles**, **Create role**.
2. **Trusted entity type:** AWS service. **Use case:** EC2. Click **Next**.
3. Tick `AmazonSSMManagedInstanceCore`, click **Next**.
4. **Role name:**  `EC2-SSM-Role`, click **Create role**.

**To edit or change it:** remove a user from a group on the group's **Users** tab (tick, **Remove**). Remove a policy on the group's, user's or role's **Permissions** tab (tick, **Remove**). Reset a password on the user's **Security credentials** tab, **Manage console access**.

More detail in the study guide: section 1, "Create an IAM user and give it permissions" and "Change permissions later".

## Step 2: Key pair (.pem file)

1. **EC2**, **Key Pairs** (under **Network & Security**), **Create key pair**.
2. **Name:**  `lab-key`. **Key pair type:** ED25519 or RSA. **Private key file format:**  `.pem`.
3. Click **Create key pair**. The browser downloads `lab-key.pem`, and only this once.
4. On your laptop, move it and lock it:

```bash
mkdir -p ~/.ssh
mv ~/Downloads/lab-key.pem ~/.ssh/
chmod 400 ~/.ssh/lab-key.pem
```

**To edit or change it:** a key pair can't be edited or downloaded again. Create a new one, or use **Actions**, **Import key pair** for your own public key. To delete one, select it, **Actions**, **Delete**; servers already using it keep working.

More detail in the study guide: section 9, "Create a key pair".

## Step 3: VPC and its CIDR

1. **VPC**, **Your VPCs**, **Create VPC**.
2. **Resources to create:**  **VPC only**.
3. **Name tag:**  `lab-vpc`.
4. **IPv4 CIDR block:**  **IPv4 CIDR manual input**, `10.0.0.0/16`.
5. **IPv6 CIDR block:** No IPv6 CIDR block. **Tenancy:** Default.
6. Click **Create VPC**.
7. Select `lab-vpc`, **Actions**, **Edit VPC settings**, tick **Enable DNS hostnames**, **Save**.

**To edit or change it:** add another range with **Actions**, **Edit CIDRs**, **Add new IPv4 CIDR**. The first CIDR can't be changed, so make a new VPC for a different one. Rename it by editing the **Name** tag.

More detail in the study guide: section 3, "Create a VPC" and "Add another CIDR to an existing VPC".

## Step 4: Public and private subnets

**Public subnet:**

1. **VPC**, **Subnets**, **Create subnet**.
2. **VPC ID:**  `lab-vpc`.
3. **Subnet name:**  `public-subnet-1a`. **Availability Zone:**  `ap-south-1a`. **IPv4 subnet CIDR block:**  `10.0.1.0/24`.
4. Click **Create subnet**.
5. Select `public-subnet-1a`, **Actions**, **Edit subnet settings**, tick **Enable auto-assign public IPv4 address**, **Save**.

**Private subnet:**

1. **Subnets**, **Create subnet**, **VPC ID:**  `lab-vpc`.
2. **Subnet name:**  `private-subnet-1a`. **Availability Zone:**  `ap-south-1a`. **IPv4 subnet CIDR block:**  `10.0.2.0/24`.
3. Click **Create subnet**. Leave auto-assign public IP off.

**To edit or change it:** turn auto-assign public IP on or off with **Actions**, **Edit subnet settings**. A subnet's CIDR and Availability Zone can't be changed: delete the empty subnet and create a new one. Which route table it uses is set in step 6.

More detail in the study guide: section 4, "Create the two subnets".

## Step 5: Internet gateway

1. **VPC**, **Internet gateways**, **Create internet gateway**.
2. **Name tag:**  `lab-igw`, click **Create internet gateway**.
3. **Actions**, **Attach to VPC**, choose `lab-vpc`, **Attach internet gateway**.

**To edit or change it:**  **Actions**, **Detach from VPC** before you delete it or move it to another VPC. A VPC has only one IGW.

More detail in the study guide: section 5, "Create and attach".

## Step 6: Route tables and subnet associations

**Public route table:**

1. **VPC**, **Route tables**, **Create route table**.
2. **Name:**  `public-rt`. **VPC:**  `lab-vpc`. Click **Create route table**.
3. **Routes** tab, **Edit routes**, **Add route**. **Destination:**  `0.0.0.0/0`. **Target:** Internet Gateway, `lab-igw`. **Save changes**.
4. **Subnet associations** tab, **Edit subnet associations**, tick `public-subnet-1a`, **Save associations**.

**Private route table:**

1. **Route tables**, **Create route table**. **Name:**  `private-rt`. **VPC:**  `lab-vpc`. Click **Create route table**.
2. **Subnet associations** tab, **Edit subnet associations**, tick `private-subnet-1a`, **Save associations**.
3. Its internet route comes in step 7, after the NAT gateway exists.

**To edit or change it:** add, change or remove a route with **Routes**, **Edit routes**. Move a subnet to another table with **Subnet associations**, **Edit subnet associations**. To see which table a subnet uses: **Subnets**, select it, **Route table** tab.

More detail in the study guide: section 6, "Create the public route table" and "Create the private route table".

## Step 7: Elastic IP and NAT gateway

1. **VPC**, **Elastic IPs**, **Allocate Elastic IP address**, **Allocate**. Name it `nat-eip`.
2. **NAT gateways**, **Create NAT gateway**.
3. **Name:**  `lab-nat`. If the console asks for an **Availability mode**, choose **Zonal**. **Subnet:**  `public-subnet-1a`. **Connectivity type:** Public. **Elastic IP allocation ID:**  `nat-eip`.
4. Click **Create NAT gateway**. Wait until **State** is **Available**.
5. **Route tables**, select `private-rt`, **Routes**, **Edit routes**, **Add route**. **Destination:**  `0.0.0.0/0`. **Target:** NAT Gateway, `lab-nat`. **Save changes**.

To give a server a fixed public IP: allocate another Elastic IP, select it, **Actions**, **Associate Elastic IP address**, **Resource type:** Instance, pick the server, **Associate**.

The NAT gateway and every public IP are charged by the hour, so delete them after practice (section 15).

**To edit or change it:** a NAT gateway's subnet can't be changed: **Actions**, **Delete NAT gateway**, create a new one, then fix the `private-rt` route. Move an Elastic IP with **Actions**, **Disassociate Elastic IP address**, then **Associate** it elsewhere. Release one you don't need: disassociate it, then **Actions**, **Release Elastic IP addresses**.

More detail in the study guide: section 7, "Elastic IP" and "Create the NAT gateway".

## Step 8: Security groups

**Group for the public server:**

1. **EC2**, **Security Groups**, **Create security group**.
2. **Security group name:**  `public-web-sg`. **Description:**  `SSH from me, web from anyone`. **VPC:**  `lab-vpc`.
3. **Inbound rules**, **Add rule** three times: SSH, port 22, Source **My IP**; HTTP, port 80, Source `0.0.0.0/0`; HTTPS, port 443, Source `0.0.0.0/0`.
4. Click **Create security group**.

**Group for the private server:**

1. **Create security group**. **Security group name:**  `private-app-sg`. **Description:**  `SSH from the public server`. **VPC:**  `lab-vpc`.
2. **Inbound rules**, **Add rule**: SSH, port 22, Source **Custom**, type `sg-` and pick `public-web-sg`.
3. Click **Create security group**.

**To edit or change it:** select the group, **Inbound rules** tab, **Edit inbound rules**, add, change or delete rules, **Save rules**. Changes apply at once. Update the My IP rule when your home IP changes.

More detail in the study guide: section 8, "Create a security group".

## Step 9: Launch EC2 servers in your VPC and subnets

**Public server:**

1. **EC2**, **Instances**, **Launch instances**.
2. **Name:**  `web-public`.
3. **Application and OS Images:** Ubuntu Server 24.04 LTS.
4. **Instance type:** one marked **Free tier eligible**, for example `t3.micro`.
5. **Key pair (login):**  `lab-key`.
6. **Network settings**, click **Edit**.
7. **VPC:**  `lab-vpc`. It starts on the default VPC, so change it.
8. **Subnet:**  `public-subnet-1a`.
9. **Auto-assign public IP:** Enable.
10. **Firewall (security groups):**  **Select existing security group**, `public-web-sg`.
11. **Advanced details**, **IAM instance profile:**  `EC2-SSM-Role`.
12. Click **Launch instance**. Wait for **Running** and for the status checks to pass.

**Private server:**

1. **Launch instances**. **Name:**  `app-private`. Same image, instance type and key pair.
2. **Network settings**, click **Edit**.
3. **VPC:**  `lab-vpc`.
4. **Subnet:**  `private-subnet-1a`.
5. **Auto-assign public IP:** Disable.
6. **Firewall (security groups):**  **Select existing security group**, `private-app-sg`.
7. **Advanced details**, **IAM instance profile:**  `EC2-SSM-Role`.
8. Click **Launch instance**.

**To edit or change it:** select the server, **Actions**, **Security**, then **Change security groups** or **Modify IAM role**. To change its size: **Instance state**, **Stop**, then **Actions**, **Instance settings**, **Change instance type**, then **Start**. A server's VPC and subnet can't be changed after launch, so launch a new one in the right subnet.

More detail in the study guide: section 10, "Launch the public server" and "Launch the private server". Then connect with SSH (section 11) or Session Manager (section 12).

## Step 10: Install Nginx and open the website

1. Connect to `web-public` with SSH:

```bash
ssh -i ~/.ssh/lab-key.pem ubuntu@<public-ip>
```

2. Install, start and enable Nginx:

```bash
sudo apt update
sudo apt install -y nginx
sudo systemctl enable --now nginx
```

3. Check that `public-web-sg` has **HTTP**, port 80, Source `0.0.0.0/0` (step 8). If not: **Security Groups**, `public-web-sg`, **Inbound rules**, **Edit inbound rules**, **Add rule**, **Save rules**.
4. Open `http://<public-ip>` in your browser. You see the **Welcome to nginx!** page.

On Amazon Linux 2023, log in as `ec2-user` and use `sudo dnf install -y nginx`.

**To edit or change it:** put your page in `/var/www/html/index.html`. After changing the Nginx config, run `sudo nginx -t`, then `sudo systemctl reload nginx`.

More detail in the study guide: section 13, "Install Nginx", and section 14, "Make the public server reachable from the internet".

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/account-setup/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/account-setup/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: AWS networking and EC2 study guide](01-aws-networking-and-ec2-study-guide.md) · [Phase index](README.md) · [Next: Billing alerts and cost control on AWS →](../01-foundations/01-billing-alerts-and-cost-control.md)

<!-- /github-only -->
