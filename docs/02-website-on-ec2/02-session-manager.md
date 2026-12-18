<!-- github-only -->

[Home](../../README.md) / [Phase 2: Run a website on EC2](README.md) / AWS Session Manager: zero-trust access to EC2

[← Previous: Nginx on public and private servers](01-nginx-public-and-private.md) · [Phase index](README.md) · [Next: Route 53 setup guide →](03-route-53.md)

<!-- /github-only -->

# AWS Session Manager: zero-trust access to EC2

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/session-manager/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/session-manager/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 2 of 6** in Phase 2: Run a website on EC2\
> **Know first:** The Nginx guide and the IAM basics from the study guide.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [How Session Manager works](#how-session-manager-works)
  - [Why this counts as zero-trust access](#why-this-counts-as-zero-trust-access)
- [What you need](#what-you-need)
- [Setup steps in order](#setup-steps-in-order)
  - [Check the SSM Agent on the server](#check-the-ssm-agent-on-the-server)
  - [Give the server an IAM role](#give-the-server-an-iam-role)
  - [Give private servers a network path to Systems Manager](#give-private-servers-a-network-path-to-systems-manager)
  - [Close port 22](#close-port-22)
  - [Confirm the server shows as managed](#confirm-the-server-shows-as-managed)
  - [Control who can start sessions](#control-who-can-start-sessions)
  - [Giving a person Session Manager access](#giving-a-person-session-manager-access)
  - [Set session preferences and logging](#set-session-preferences-and-logging)
  - [Connect from the console](#connect-from-the-console)
  - [Connect from your terminal](#connect-from-your-terminal)
  - [Port forwarding](#port-forwarding)
  - [SSH and SCP over Session Manager](#ssh-and-scp-over-session-manager)
- [Troubleshooting a server that doesn't show as managed](#troubleshooting-a-server-that-doesnt-show-as-managed)
- [Clean-up after a lab](#clean-up-after-a-lab)
- [Related guides](#related-guides)

<!-- /github-only -->

This guide sets up AWS Systems Manager Session Manager so you reach every EC2 server, public or private, without an open SSH port, a public IP on private servers, a bastion host or SSH keys handed around. IAM decides who gets in, and every session can be recorded.

Names match the lab in your AWS study guide: region **ap-south-1**, **lab-vpc** (10.0.0.0/16), **private-subnet-1a**, the private server **app-private**, its security group **private-app-sg**, and the instance role **EC2-SSM-Role**. Replace IDs such as i-0123456789abcdef0, vpc-xxxx, subnet-xxxx, sg-xxxx and ACCOUNT_ID with your own.

## How Session Manager works

A small program on the server, the **SSM Agent**, opens an **outbound** HTTPS connection (port 443) to the Systems Manager service and keeps it open. When you start a session from the console or the AWS CLI, AWS checks your IAM identity and permissions, then joins you to the server through that connection. Nothing ever connects *in* to the server, so its security group needs no inbound rule at all.

Traffic is encrypted with TLS, and you can add a second layer of encryption with your own KMS key. Session Manager has no extra charge for EC2. You pay only for the network path (NAT gateway or VPC endpoints) and for any log storage.

### Why this counts as zero-trust access

| Zero-trust principle | How Session Manager meets it |
| --- | --- |
| Never trust the network | No inbound ports. Being inside the VPC gives nobody a way in. |
| Verify every request | Each session start is checked against IAM, and can require MFA. |
| Least privilege | Policies can allow only servers with a certain tag, and only certain session types. |
| Record everything | CloudTrail records who started which session. Session output can go to S3 or CloudWatch Logs. |
| Short-lived credentials | Use IAM Identity Center sign-ins instead of long-lived access keys, and no SSH keys at all. |

## What you need

A server shows up in Session Manager only when all of these are in place:

1. **SSM Agent** installed and running on the server.
2. **An IAM role** on the server with the AmazonSSMManagedInstanceCore policy (or Default Host Management Configuration, explained below).
3. **A network path** from the server to Systems Manager on port 443: a NAT gateway or VPC interface endpoints.
4. **Instance metadata (IMDS) turned on**, because the agent reads the role's credentials from it.
5. **Permission for you** to start sessions, in your own IAM user or Identity Center permission set.
6. For terminal use: **AWS CLI v2** and the **Session Manager plugin** on your laptop.

## Setup steps in order

1. Check the SSM Agent on the server.
2. Give the server an IAM role.
3. Give private servers a network path to Systems Manager.
4. Close port 22.
5. Confirm the server shows as managed.
6. Control who can start sessions.
7. Set session preferences and logging.
8. Connect from the console or your terminal.

### Check the SSM Agent on the server

The agent comes preinstalled on Amazon Linux 2023, Amazon Linux 2, AWS's Ubuntu Server AMIs (as a snap) and Windows Server AMIs. Check that it is running:

```bash
# Amazon Linux
sudo systemctl status amazon-ssm-agent
sudo systemctl enable --now amazon-ssm-agent

# Ubuntu (snap)
sudo snap services amazon-ssm-agent
sudo snap start amazon-ssm-agent
```

If it is missing, install it:

```bash
# Ubuntu
sudo snap install amazon-ssm-agent --classic

# Amazon Linux
sudo dnf install -y amazon-ssm-agent
sudo systemctl enable --now amazon-ssm-agent

# RHEL and similar (package from your region)
sudo dnf install -y https://s3.ap-south-1.amazonaws.com/amazon-ssm-ap-south-1/latest/linux_amd64/amazon-ssm-agent.rpm
```

A private server with no network path can't download the agent, so use an AMI that already has it, or install it while the NAT gateway is still there.

### Give the server an IAM role

Create the role once (section 1 of your study guide already covers this):

1. IAM console, **Roles**, **Create role**.
2. Trusted entity: **AWS service**, use case **EC2**.
3. Tick the policy **AmazonSSMManagedInstanceCore**.
4. Name it **EC2-SSM-Role** and create it.

Attach it to a running server: EC2 console, select the server, **Actions**, **Security**, **Modify IAM role**, choose **EC2-SSM-Role**, **Update IAM role**. Or from the CLI:

```bash
aws ec2 associate-iam-instance-profile \
  --instance-id i-0123456789abcdef0 \
  --iam-instance-profile Name=EC2-SSM-Role
```

If the server was already running, restart the agent so it picks up the role right away:

```bash
sudo systemctl restart amazon-ssm-agent      # Amazon Linux
sudo snap restart amazon-ssm-agent           # Ubuntu
```

**Alternative for many servers:** Default Host Management Configuration (DHMC), turned on in the Systems Manager console under Fleet Manager's account settings, lets Systems Manager manage every EC2 server in the region without attaching a role to each one. It needs IMDSv2 on the servers and a recent agent.

**Hardening:** require IMDSv2 on each server (EC2 console, **Actions**, **Instance settings**, **Modify instance metadata options**, IMDSv2 **Required**), so stolen requests from inside the server can't read the role's credentials as easily.

### Give private servers a network path to Systems Manager

**Option A, NAT gateway.** If the private route table already sends 0.0.0.0/0 to lab-nat, the agent reaches Systems Manager that way and you need nothing more.

**Option B, VPC interface endpoints (best for zero trust).** The private subnet needs no internet access at all, and traffic to Systems Manager never leaves the AWS network.

| Endpoint service | Type | When you need it |
| --- | --- | --- |
| com.amazonaws.ap-south-1.ssm | Interface | Always |
| com.amazonaws.ap-south-1.ssmmessages | Interface | Always (carries the session itself) |
| com.amazonaws.ap-south-1.ec2messages | Interface | AWS still lists it. From SSM Agent 3.3.40.0, `ssmmessages` is used instead whenever possible, but create it to be safe |
| com.amazonaws.ap-south-1.logs | Interface | If you stream session logs to CloudWatch Logs |
| com.amazonaws.ap-south-1.kms | Interface | If you encrypt sessions with a KMS key |
| com.amazonaws.ap-south-1.s3 | Gateway (free) | If you write session logs to S3 or want agent updates |

Before you create them:

- Turn on **DNS hostnames** and **DNS resolution** for lab-vpc (VPC console, select the VPC, **Actions**, **Edit VPC settings**).
- Create a security group **ssm-endpoint-sg** in lab-vpc with one inbound rule: **HTTPS 443 from 10.0.0.0/16**.

Console steps for each endpoint: VPC console, **Endpoints**, **Create endpoint**, type **AWS services**, search the service name, VPC **lab-vpc**, keep **Enable DNS name** ticked, subnet **private-subnet-1a**, security group **ssm-endpoint-sg**, **Create endpoint**.

The same from the CLI:

```bash
aws ec2 create-security-group --group-name ssm-endpoint-sg \
  --description "HTTPS to SSM endpoints" --vpc-id vpc-xxxx

aws ec2 authorize-security-group-ingress --group-id sg-endpoint-xxxx \
  --protocol tcp --port 443 --cidr 10.0.0.0/16

for svc in ssm ssmmessages ec2messages; do
  aws ec2 create-vpc-endpoint --vpc-id vpc-xxxx \
    --vpc-endpoint-type Interface \
    --service-name com.amazonaws.ap-south-1.$svc \
    --subnet-ids subnet-xxxx \
    --security-group-ids sg-endpoint-xxxx \
    --private-dns-enabled
done
```

**Cost:** each interface endpoint is billed per hour in each AZ plus per GB, roughly $7 a month per endpoint at the $0.01 per hour rate in AWS's pricing example. Delete them after a lab session if you are only practising.

### Close port 22

Once Session Manager works, SSH no longer needs to be open anywhere.

- Delete the SSH inbound rule from **private-app-sg**, and from **public-web-sg** too unless you still want direct SSH to the public server.
- Keep outbound HTTPS 443 allowed (the default "All traffic" outbound rule already does this).
- Stop or terminate the bastion once you no longer need it.
- New servers can be launched with no key pair at all.

```bash
# Rule that allowed SSH from the public server's security group
aws ec2 revoke-security-group-ingress --group-id sg-private-xxxx \
  --protocol tcp --port 22 --source-group sg-public-xxxx

# Rule that allowed SSH from your own IP
aws ec2 revoke-security-group-ingress --group-id sg-public-xxxx \
  --protocol tcp --port 22 --cidr 203.0.113.10/32
```

### Confirm the server shows as managed

Wait a few minutes after the role and network path are in place. Then open the Systems Manager console, **Fleet Manager**: app-private should be listed with ping status **Online**. From the CLI:

```bash
aws ssm describe-instance-information \
  --query "InstanceInformationList[].{ID:InstanceId,Ping:PingStatus,Agent:AgentVersion,OS:PlatformName}" \
  --output table
```

If it is missing, go to the troubleshooting section at the end.

### Control who can start sessions

This is the part that makes access truly least-privilege. Sign in through **IAM Identity Center** with MFA where you can, so you work with short-lived credentials instead of access keys.

Tag the servers a person may reach:

```bash
aws ec2 create-tags --resources i-0123456789abcdef0 --tags Key=Environment,Value=lab
```

Then give people a policy like this one. It allows sessions only on servers tagged Environment=lab, only the shell, port forwarding and SSH session types, and lets each person end only their own sessions.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "StartSessionOnLabServers",
      "Effect": "Allow",
      "Action": "ssm:StartSession",
      "Resource": "arn:aws:ec2:ap-south-1:ACCOUNT_ID:instance/*",
      "Condition": {
        "StringEquals": { "ssm:resourceTag/Environment": "lab" },
        "BoolIfExists": { "ssm:SessionDocumentAccessCheck": "true" }
      }
    },
    {
      "Sid": "AllowedSessionTypes",
      "Effect": "Allow",
      "Action": "ssm:StartSession",
      "Resource": [
        "arn:aws:ssm:ap-south-1:ACCOUNT_ID:document/SSM-SessionManagerRunShell",
        "arn:aws:ssm:ap-south-1::document/AWS-StartPortForwardingSession",
        "arn:aws:ssm:ap-south-1::document/AWS-StartPortForwardingSessionToRemoteHost",
        "arn:aws:ssm:ap-south-1::document/AWS-StartSSHSession"
      ]
    },
    {
      "Sid": "EndOwnSessions",
      "Effect": "Allow",
      "Action": ["ssm:TerminateSession", "ssm:ResumeSession"],
      "Resource": "arn:aws:ssm:*:*:session/*",
      "Condition": {
        "StringLike": { "ssm:resourceTag/aws:ssmmessages:session-id": "${aws:userid}" }
      }
    },
    {
      "Sid": "SeeServersInConsole",
      "Effect": "Allow",
      "Action": [
        "ec2:DescribeInstances",
        "ssm:DescribeInstanceInformation",
        "ssm:DescribeInstanceProperties",
        "ssm:DescribeSessions",
        "ssm:GetConnectionStatus"
      ],
      "Resource": "*"
    }
  ]
}
```

- **EndOwnSessions** uses the session tag `aws:ssmmessages:session-id`, which Session Manager sets on each session. It works for IAM users, roles and Identity Center users, because `${aws:userid}` is matched against the session ID ([AWS example policies](https://docs.aws.amazon.com/systems-manager/latest/userguide/getting-started-restrict-access-examples.html)). Test it: one person should not be able to end another person's session.
- To require MFA for IAM users, add **"Bool": {"aws:MultiFactorAuthPresent": "true"}** to the first statement's condition.
- Remove a session type from the second statement to forbid it, for example drop AWS-StartSSHSession if nobody should use SSH at all.

### Giving a person Session Manager access

Use this when someone else, such as a teammate or a freelancer, needs to reach your servers. They get Session Manager on the servers you choose, only from one IP address, and nothing else in your account.

#### Which identity to give them

- **IAM Identity Center (recommended):** the person signs in through the AWS access portal with MFA and gets temporary credentials that expire on their own. There are no long-lived access keys to leak.
- **IAM user:** quicker to set up and fine for a lab. Turn on MFA, and create access keys only if they need the AWS CLI.
- **Which policy:** AmazonSSMManagedInstanceCore goes on the server's role (EC2-SSM-Role), not on the person. AmazonSSMFullAccess is far too broad for a person, because it can run commands on every server and change Systems Manager settings. Give them the small custom policy below instead.

#### The policy: chosen servers, one IP address

Replace ACCOUNT_ID with your account ID and 203.0.113.10 with the person's public IP address. It lets them open a shell only on servers tagged Environment=lab, only from that IP, and end only their own sessions. The Deny statement at the end blocks every Session Manager call from any other IP, even if another policy they hold allows it.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "StartSessionOnLabServers",
      "Effect": "Allow",
      "Action": "ssm:StartSession",
      "Resource": "arn:aws:ec2:ap-south-1:ACCOUNT_ID:instance/*",
      "Condition": {
        "StringEquals": { "ssm:resourceTag/Environment": "lab" },
        "BoolIfExists": { "ssm:SessionDocumentAccessCheck": "true" },
        "IpAddress": { "aws:SourceIp": "203.0.113.10/32" }
      }
    },
    {
      "Sid": "ShellSessionsOnly",
      "Effect": "Allow",
      "Action": "ssm:StartSession",
      "Resource": "arn:aws:ssm:ap-south-1:ACCOUNT_ID:document/SSM-SessionManagerRunShell",
      "Condition": {
        "IpAddress": { "aws:SourceIp": "203.0.113.10/32" }
      }
    },
    {
      "Sid": "EndOwnSessions",
      "Effect": "Allow",
      "Action": ["ssm:TerminateSession", "ssm:ResumeSession"],
      "Resource": "arn:aws:ssm:*:*:session/*",
      "Condition": {
        "StringLike": { "ssm:resourceTag/aws:ssmmessages:session-id": "${aws:userid}" }
      }
    },
    {
      "Sid": "SeeServersInConsole",
      "Effect": "Allow",
      "Action": [
        "ec2:DescribeInstances",
        "ssm:DescribeInstanceInformation",
        "ssm:DescribeInstanceProperties",
        "ssm:DescribeSessions",
        "ssm:GetConnectionStatus"
      ],
      "Resource": "*"
    },
    {
      "Sid": "DenySessionManagerFromOtherIPs",
      "Effect": "Deny",
      "Action": [
        "ssm:StartSession",
        "ssm:ResumeSession",
        "ssm:TerminateSession"
      ],
      "Resource": "*",
      "Condition": {
        "NotIpAddress": { "aws:SourceIp": "203.0.113.10/32" },
        "BoolIfExists": { "aws:ViaAWSService": "false" }
      }
    }
  ]
}
```

Ways to adjust it:

- **List exact servers instead of a tag:** replace the instance/\* resource with the server ARNs, for example arn:aws:ec2:ap-south-1:ACCOUNT_ID:instance/i-0123456789abcdef0, and remove the StringEquals line.
- **Allow two IPs (home and office):** use a list, "aws:SourceIp": \["203.0.113.10/32", "198.51.100.25/32"\], in every place the IP appears.
- **Allow port forwarding or SSH over Session Manager:** add the AWS-StartPortForwardingSession or AWS-StartSSHSession document ARNs (shown in the policy in the section above) to the ShellSessionsOnly statement.
- **Require MFA for an IAM user:** add "Bool": { "aws:MultiFactorAuthPresent": "true" } inside the Condition of the first two statements. On the CLI, the person then needs temporary MFA credentials from aws sts get-session-token. With Identity Center, turn on MFA in its settings instead.

#### Create the policy (console)

1. IAM console, Policies, Create policy.
2. Choose the JSON tab, delete what is there and paste the policy with your account ID and the person's IP.
3. Next, name it SessionManager-OneIP-Lab, then Create policy.
4. Tag each server they may reach: EC2 console, select the server, Tags tab, Manage tags, add Environment = lab.

#### Give it to an IAM user (console)

1. IAM console, Users, Create user, and enter a user name.
2. If they will use the web console, tick Provide user access to the AWS Management Console, set a password and keep Users must create a new password at next sign-in ticked.
3. Next, choose Attach policies directly, tick SessionManager-OneIP-Lab, then Next and Create user.
4. Open the user, Security credentials tab, Assign MFA device, and have the person register their authenticator app.
5. Only if they need the AWS CLI: on the same tab, Create access key, choose Command Line Interface (CLI), and pass the secret to them privately, never in plain chat or email.

#### Or give it through IAM Identity Center (console)

1. IAM Identity Center console, Users, Add user (or use an existing user).
2. Permission sets, Create permission set, Custom permission set, then under Inline policy paste the policy.
3. Name it SessionManager-OneIP-Lab, keep the session duration short (for example 1 hour), and create it.
4. AWS accounts, tick your account, Assign users or groups, choose the person, choose the permission set, then Submit.
5. The person signs in at your AWS access portal URL, picks the account and the permission set, and opens the console or copies CLI credentials.

#### How the person connects

- **Find their public IP:** they open https://checkip.amazonaws.com from the same network. That is the address to put in the policy.
- **Web console:** sign in, EC2 console, select a tagged server, Connect, Session Manager tab, Connect.
- **Terminal:** install AWS CLI v2 and the Session Manager plugin (see Connect from your terminal below), set up a profile, then start a session:

```bash
# IAM user with access keys
aws configure --profile lab-ssm

# or IAM Identity Center
aws configure sso --profile lab-ssm

aws ssm start-session --target i-0123456789abcdef0 --profile lab-ssm
```

#### Things to know about the IP limit

- **It must be the public IP AWS sees,** not a home network address like 192.168.x.x.
- **Many home and mobile connections change their public IP** from time to time. When that happens the person gets AccessDeniedException; update the policy, allow a small range, or have them connect through an office or VPN with a fixed IP.
- **The IP is checked when a session starts or resumes.** A session that is already open is not closed if their IP changes, so also set a maximum session duration in Preferences.
- **aws:SourceIp is not present when the request goes through a VPC endpoint,** for example when someone runs the CLI from a server inside lab-vpc. The Deny then blocks them. For that case, use aws:SourceVpce (the endpoint ID) or aws:VpcSourceIp (the private IP) in the conditions instead.
- **Every session start is recorded in CloudTrail** under the person's name, and session output is logged if you turn on logging below.

#### Removing someone's access

1. Detach the policy from the IAM user, or remove the account assignment in Identity Center.
2. Deactivate and delete any access keys they had.
3. End sessions that are still open: Systems Manager console, Session Manager, Sessions tab, select the session, Terminate. Or aws ssm terminate-session --session-id SESSION_ID.

### Set session preferences and logging

Systems Manager console, **Session Manager**, **Preferences** tab, **Edit**. Useful settings:

- **Idle session timeout:** ends a session nobody is typing in (default 20 minutes).
- **Maximum session duration:** ends every session after a fixed time, for example 60 minutes.
- **KMS encryption:** encrypts session data with your own key. The instance role then needs kms:Decrypt on that key, and users need kms:GenerateDataKey.
- **Linux Run As:** sessions start as a named OS user (for example ubuntu) instead of the default ssm-user. You can set a different user per person with an IAM tag named SSMSessionRunAs on their user or role.
- **CloudWatch logging:** pick a log group such as /ssm/sessions and turn on streaming to see commands live.
- **S3 logging:** pick a bucket (encrypted) to keep a full transcript of each session.

Logging needs extra permissions on **EC2-SSM-Role**. Add an inline policy like this, with your bucket and log group:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject"],
      "Resource": "arn:aws:s3:::my-ssm-session-logs/*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:GetEncryptionConfiguration"],
      "Resource": "arn:aws:s3:::my-ssm-session-logs"
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogStream",
        "logs:PutLogEvents",
        "logs:DescribeLogGroups",
        "logs:DescribeLogStreams"
      ],
      "Resource": "*"
    }
  ]
}
```

Notes on logging:

- CloudTrail records every StartSession call (who, which server, when) without any setup, in Event history for 90 days.
- Session logs capture shell sessions. Port forwarding and SSH-over-Session-Manager sessions are not transcribed, because their content is encrypted end to end.
- With VPC endpoints, add the logs interface endpoint and the S3 gateway endpoint, or logging (and the session, if logging is required) will fail.

### Connect from the console

1. EC2 console, select app-private, **Connect**, **Session Manager** tab, **Connect**. (Or Systems Manager, **Session Manager**, **Start session**.)
2. A shell opens in the browser, as ssm-user unless you set Run As.
3. Switch user if you need to: **sudo su - ubuntu**, or **sudo -i** for root.

### Connect from your terminal

Install the Session Manager plugin for the AWS CLI:

```bash
# Ubuntu / Debian
curl "https://s3.amazonaws.com/session-manager-downloads/plugin/latest/ubuntu_64bit/session-manager-plugin.deb" -o session-manager-plugin.deb
sudo dpkg -i session-manager-plugin.deb

# Amazon Linux / RHEL
sudo dnf install -y https://s3.amazonaws.com/session-manager-downloads/plugin/latest/linux_64bit/session-manager-plugin.rpm

# macOS
brew install --cask session-manager-plugin   # community cask; AWS documents the signed .pkg installer

# Check it
session-manager-plugin
```

On Windows, download and run SessionManagerPluginSetup.exe from AWS's Session Manager plugin page.

Start a shell:

```bash
# Find the instance ID by its Name tag
aws ec2 describe-instances \
  --filters "Name=tag:Name,Values=app-private" "Name=instance-state-name,Values=running" \
  --query "Reservations[].Instances[].InstanceId" --output text

# Open a shell
aws ssm start-session --target i-0123456789abcdef0

# Leave with: exit
# End a stuck session
aws ssm terminate-session --session-id SESSION_ID
```

### Port forwarding

Port forwarding lets you open a private web page or database on your laptop with no port open to the internet.

```bash
# The server's port 80 on your laptop's 8080, then open http://localhost:8080
aws ssm start-session --target i-0123456789abcdef0 \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["80"],"localPortNumber":["8080"]}'

# A database behind the server (for example RDS at 10.0.2.50)
aws ssm start-session --target i-0123456789abcdef0 \
  --document-name AWS-StartPortForwardingSessionToRemoteHost \
  --parameters '{"host":["10.0.2.50"],"portNumber":["5432"],"localPortNumber":["5432"]}'
```

### SSH and SCP over Session Manager

This lets you keep using ssh, scp and VS Code Remote-SSH while port 22 stays closed in every security group. Add this to **~/.ssh/config** on your laptop:

```
Host i-* mi-*
    ProxyCommand sh -c "aws ssm start-session --target %h --document-name AWS-StartSSHSession --parameters 'portNumber=%p'"
```

Then:

```bash
ssh -i ~/.ssh/lab-key.pem ubuntu@i-0123456789abcdef0
scp -i ~/.ssh/lab-key.pem ./app.tar.gz ubuntu@i-0123456789abcdef0:/tmp/
```

To avoid keeping a long-lived key on the server, push a temporary public key with EC2 Instance Connect just before you connect. It is valid for 60 seconds, needs the ec2-instance-connect package on the server (included in Amazon Linux 2023 and AWS's Ubuntu AMIs) and the IAM permission ec2-instance-connect:SendSSHPublicKey:

```bash
aws ec2-instance-connect send-ssh-public-key \
  --instance-id i-0123456789abcdef0 \
  --instance-os-user ubuntu \
  --ssh-public-key file://~/.ssh/id_ed25519.pub

ssh -i ~/.ssh/id_ed25519 ubuntu@i-0123456789abcdef0
```

## Troubleshooting a server that doesn't show as managed

Work through these on the server side first:

| Check | Fix |
| --- | --- |
| No role, or the role lacks AmazonSSMManagedInstanceCore | Attach EC2-SSM-Role, then restart the agent. |
| Agent stopped or not installed | Use the status, start and install commands from the agent step. |
| No network path | Add the NAT route or the ssm, ssmmessages and ec2messages endpoints. |
| Endpoints exist but the server is still offline | Turn on private DNS on each endpoint and DNS hostnames and resolution on the VPC. Allow inbound 443 from 10.0.0.0/16 on ssm-endpoint-sg. |
| Network ACL changed from the default | Allow outbound 443 and inbound return traffic on ports 1024 to 65535. |
| Instance metadata turned off | Turn IMDS back on in the instance metadata options. |
| Role attached after the server started | Restart the agent, or wait up to about 30 minutes. |

Commands to run on the server (use EC2 Instance Connect or the serial console if Session Manager can't reach it yet):

```bash
# Does the endpoint name resolve to a private 10.0.x.x address (endpoints) or a public one (NAT)?
nslookup ssm.ap-south-1.amazonaws.com

# Can the server reach it on 443?
curl -sI https://ssm.ap-south-1.amazonaws.com | head -1

# Built-in diagnostics (Amazon Linux)
sudo ssm-cli get-diagnostics --output table
# Built-in diagnostics (Ubuntu snap)
sudo /snap/amazon-ssm-agent/current/ssm-cli get-diagnostics --output table

# Agent logs
sudo tail -n 50 /var/log/amazon/ssm/amazon-ssm-agent.log
sudo tail -n 50 /var/log/amazon/ssm/errors.log
```

AWS also has an automation runbook, **AWSSupport-TroubleshootManagedInstance** (Systems Manager, **Automation**), that checks most of the above for you.

Errors on your laptop:

| Error | Meaning and fix |
| --- | --- |
| SessionManagerPlugin is not found | Install the Session Manager plugin. |
| TargetNotConnected | The server isn't online in Fleet Manager. Use the table above. |
| AccessDeniedException on StartSession | Your IAM policy doesn't allow that server (check its tag) or that session type. |
| Session ends by itself after a while | The idle timeout or maximum duration in Preferences was reached. |
| Session fails only after logging was turned on | The instance role lacks the S3 or CloudWatch Logs permissions, or the logs or S3 endpoint is missing. |

## Clean-up after a lab

- Delete the interface endpoints and the NAT gateway, and release its Elastic IP, since they are billed by the hour.
- Keep EC2-SSM-Role and your IAM policy; they cost nothing.
- Empty and delete any test log bucket you don't want to keep.

## Related guides

This guide covers admin access only. Separate guides cover installing Nginx, adding an SSL certificate, setting up Route 53, putting servers behind a load balancer, and a Linux command reference for your servers.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/session-manager/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/session-manager/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Nginx on public and private servers](01-nginx-public-and-private.md) · [Phase index](README.md) · [Next: Route 53 setup guide →](03-route-53.md)

<!-- /github-only -->
