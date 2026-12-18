<!-- github-only -->

[Home](../../README.md) / [Phase 2: Run a website on EC2](README.md) / Application Load Balancer setup

[← Previous: SSL certificate setup](04-ssl-certificates.md) · [Phase index](README.md) · [Next: Three-tier app on a single EC2 instance →](06-three-tier-app.md)

<!-- /github-only -->

# Application Load Balancer setup

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/load-balancer/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/load-balancer/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 5 of 6** in Phase 2: Run a website on EC2\
> **Know first:** Nginx, Route 53 and SSL.\
> **Cost warning:** this lab has resources that bill by the hour. Do the clean-up the same day.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [ALB, NLB and Gateway Load Balancer in brief](#alb-nlb-and-gateway-load-balancer-in-brief)
- [The target architecture](#the-target-architecture)
- [Step 1: Add a second Availability Zone to the VPC](#step-1-add-a-second-availability-zone-to-the-vpc)
- [Step 2: Create the security groups](#step-2-create-the-security-groups)
- [Step 3: Launch two web servers in the private subnets](#step-3-launch-two-web-servers-in-the-private-subnets)
- [Step 4: Create the target group and health check](#step-4-create-the-target-group-and-health-check)
- [Step 5: Create the Application Load Balancer](#step-5-create-the-application-load-balancer)
- [Step 6: Test over HTTP](#step-6-test-over-http)
- [Step 7: Add HTTPS with an ACM certificate and redirect HTTP to HTTPS](#step-7-add-https-with-an-acm-certificate-and-redirect-http-to-https)
- [Step 8: Point your domain at the ALB with a Route 53 alias](#step-8-point-your-domain-at-the-alb-with-a-route-53-alias)
- [Step 9: Listener rules: path and host routing](#step-9-listener-rules-path-and-host-routing)
- [Step 10: Add an Auto Scaling group (brief)](#step-10-add-an-auto-scaling-group-brief)
- [Troubleshooting unhealthy targets and 5xx errors](#troubleshooting-unhealthy-targets-and-5xx-errors)
- [Useful AWS CLI commands](#useful-aws-cli-commands)
- [Cost notes and clean-up](#cost-notes-and-clean-up)
- [Quick checklist](#quick-checklist)

<!-- /github-only -->

This guide adds an Application Load Balancer (ALB) in front of your lab servers, step by step in the AWS console. It builds on the same lab as your AWS networking and EC2 study guide: region **Asia Pacific (Mumbai) ap-south-1**, VPC `lab-vpc` (10.0.0.0/16), `public-subnet-1a`, `private-subnet-1a`, the NAT gateway `lab-nat`, and the security groups `public-web-sg` and `private-app-sg`.

**What you will have at the end:** visitors open `https://www.yourdomain.com`, the ALB in the public subnets takes the request, and it forwards it to two web servers in the private subnets, one in each Availability Zone. The servers have no public IP at all. If one server or one AZ fails, the ALB sends traffic only to the healthy one.

## ALB, NLB and Gateway Load Balancer in brief

A load balancer is one front door with many servers behind it. AWS calls the family Elastic Load Balancing (ELB) and offers three current types:

|  | Application Load Balancer (ALB) | Network Load Balancer (NLB) | Gateway Load Balancer (GWLB) |
| --- | --- | --- | --- |
| Layer | Layer 7 (HTTP, HTTPS, gRPC, WebSockets) | Layer 4 (TCP, UDP, TLS) | Layer 3 (IP packets) |
| Routes by | Path, host name, headers, query string, method | Port and protocol only | Sends all traffic through appliances |
| Static IP | No, use the DNS name | Yes, one per AZ, can be an Elastic IP | Not applicable |
| TLS certificates | Yes, terminates HTTPS | Yes, with a TLS listener | No |
| Typical use | Websites, APIs, microservices | Very high traffic, non-HTTP protocols, fixed IPs for allow-lists, games, IoT | Third-party firewalls and inspection appliances |

**Why ALB for web apps:** it understands HTTP, so it can redirect HTTP to HTTPS, hold your SSL certificate, send `/api/*` to one group of servers and everything else to another, check health with a real HTTP request, and work with AWS WAF. An NLB only sees TCP connections. Pick an NLB when you need a fixed IP address, a non-HTTP protocol, or extreme performance. The old Classic Load Balancer is legacy; don't use it for new work.

## The target architecture

**Diagram in words:**

- Internet to Route 53: `www.yourdomain.com` is an alias record for the ALB.
- The ALB `lab-alb` lives in `public-subnet-1a` (10.0.1.0/24, ap-south-1a) and `public-subnet-1b` (10.0.3.0/24, ap-south-1b). It listens on 80 (redirect) and 443 (HTTPS).
- The ALB forwards to the target group `web-tg` on port 80.
- Targets: `app-1a` in `private-subnet-1a` (10.0.2.0/24) and `app-1b` in `private-subnet-1b` (10.0.4.0/24). Both run Nginx and have no public IP.
- The private servers reach the internet for updates only outbound, through `lab-nat`.

**Two rules to remember:**

- The load balancer goes in **public** subnets. The servers go in **private** subnets.
- An ALB needs subnets in **at least two Availability Zones**. That is why Step 1 adds a second AZ to your one-AZ lab.

Traffic flow: the visitor's request reaches the ALB's public IP through the internet gateway, the ALB terminates HTTPS, opens a new HTTP connection to a healthy target's private IP inside the VPC (the local route handles this, no NAT involved), and sends the answer back to the visitor.

## Step 1: Add a second Availability Zone to the VPC

Your lab has one public and one private subnet in ap-south-1a. Add a matching pair in ap-south-1b.

**Public subnet in 1b:**

1. **VPC** console, **Subnets**, **Create subnet**.
2. **VPC ID:**  `lab-vpc`.
3. **Subnet name:**  `public-subnet-1b`. **Availability Zone:**  `ap-south-1b`. **IPv4 subnet CIDR block:**  `10.0.3.0/24`.
4. Click **Create subnet**.
5. **Route tables**, select your public route table (the one with `0.0.0.0/0` to `lab-igw`), **Subnet associations** tab, **Edit subnet associations**, tick `public-subnet-1b` as well, **Save associations**.

**Private subnet in 1b:**

1. **Subnets**, **Create subnet**, VPC `lab-vpc`.
2. **Subnet name:**  `private-subnet-1b`. **Availability Zone:**  `ap-south-1b`. **IPv4 subnet CIDR block:**  `10.0.4.0/24`.
3. Click **Create subnet**. Leave auto-assign public IP off.
4. **Route tables**, select your private route table (the one with `0.0.0.0/0` to `lab-nat`), **Subnet associations**, **Edit subnet associations**, tick `private-subnet-1b` too, **Save associations**.

**Note:** both private subnets now share one NAT gateway in 1a. That is fine and cheaper for a lab. In production, put one NAT gateway in each AZ so an AZ failure doesn't cut the other AZ's outbound internet.

**Subnet size rule:** each subnet the ALB uses needs at least a /27 and at least 8 free IP addresses, because the ALB places its own network interfaces there and adds more as it scales. Your /24 subnets are plenty.

## Step 2: Create the security groups

The security group chain is the most important part of the design. The internet may reach the ALB, and only the ALB may reach the servers.

**alb-sg** (on the load balancer):

| Type | Port | Source | Why |
| --- | --- | --- | --- |
| HTTP | 80 | 0.0.0.0/0 | Visitors on HTTP, which the ALB redirects to HTTPS |
| HTTPS | 443 | 0.0.0.0/0 | Visitors on HTTPS |

**web-target-sg** (on the private web servers):

| Type | Port | Source | Why |
| --- | --- | --- | --- |
| HTTP | 80 | `alb-sg` (the security group itself, not an IP) | Only the ALB can reach Nginx |

No SSH rule is needed: reach these servers with Session Manager. If you still use the bastion, add SSH 22 from `public-web-sg`.

**Create them in the console:**

1. **EC2** console, **Security Groups**, **Create security group**.
2. **Name:**  `alb-sg`. **Description:**  `Web from anyone to the ALB`. **VPC:**  `lab-vpc` (it defaults to the default VPC, so check it).
3. **Inbound rules:** add HTTP 80 from Anywhere-IPv4 and HTTPS 443 from Anywhere-IPv4. Leave outbound as default. **Create security group**.
4. **Create security group** again. **Name:**  `web-target-sg`. **Description:**  `HTTP from the ALB only`. **VPC:**  `lab-vpc`.
5. **Inbound rules:**  **Add rule**, Type HTTP, **Source:** Custom, start typing `sg-` and pick `alb-sg`. **Create security group**.

**Why a security group as the source:** the ALB's private IPs change as it scales. A rule that names `alb-sg` means "any network interface that has alb-sg", so it keeps working whatever the IPs are.

## Step 3: Launch two web servers in the private subnets

Each server installs Nginx at first boot and writes a page that shows its own name, so you can see the load balancing happen. The servers download packages through the NAT gateway. For the full Nginx setup (server blocks, reverse proxy to an app), see your Nginx setup guide.

1. **EC2**, **Instances**, **Launch instances**. **Name:**  `app-1a`.
2. **AMI:** Ubuntu Server 24.04 LTS. **Instance type:**  `t3.micro` (or whichever type the console marks free tier eligible). **Key pair:**  `lab-key`.
3. **Network settings**, **Edit**: **VPC**  `lab-vpc`, **Subnet**  `private-subnet-1a`, **Auto-assign public IP** Disable, **Firewall** Select existing security group, `web-target-sg`.
4. **Advanced details**, **IAM instance profile:**  `EC2-SSM-Role` (for Session Manager).
5. **User data**, paste:

```bash
#!/bin/bash
apt-get update -y
apt-get install -y nginx
TOKEN=$(curl -s -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 300")
AZ=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/placement/availability-zone)
echo "<h1>Hello from $(hostname) in $AZ</h1>" > /var/www/html/index.html
echo "ok" > /var/www/html/health
systemctl enable --now nginx
```

Then:

1. Click **Launch instance**.
2. Repeat for `app-1b` with **Subnet**  `private-subnet-1b`. Everything else is the same.
3. Wait until both show **Running** and all status checks passed.

The `/health` file gives the load balancer a small, fast page to check. A real app usually has its own health endpoint that also checks its database.

## Step 4: Create the target group and health check

A **target group** is the list of servers the ALB can send traffic to, plus the rules for checking whether each one is healthy.

1. **EC2** console, left menu **Load Balancing**, **Target Groups**, **Create target group**.
2. **Choose a target type:**  **Instances**. (IP addresses is for containers or servers outside the VPC; Lambda is for functions.)
3. **Target group name:**  `web-tg`. **Protocol : Port:** HTTP : 80. **IP address type:** IPv4. **VPC:**  `lab-vpc`. **Protocol version:** HTTP1.
4. **Health checks:**  **Health check protocol** HTTP, **Health check path**  `/health`.
5. Open **Advanced health check settings**:
   1. **Port:** Traffic port.
   2. **Healthy threshold:** 3 (default 5). Checks in a row that must pass before a target gets traffic.
   3. **Unhealthy threshold:** 2. Failed checks in a row before traffic stops.
   4. **Timeout:** 5 seconds. **Interval:** 15 seconds (default 30), so the lab reacts faster.
   5. **Success codes:** 200.
6. Click **Next**. Under **Available instances**, tick `app-1a` and `app-1b`, keep port 80, click **Include as pending below**, then **Create target group**.

**Two settings worth changing later** (target group, **Attributes** tab, **Edit**):

- **Deregistration delay:** 300 seconds by default. This is how long the ALB lets open requests finish on a server you remove. For a lab, 30 seconds makes changes quicker.
- **Stickiness:** off by default. Turn it on only if your app keeps login sessions in server memory. A better fix is to keep sessions in a shared store such as Redis or a database, so any server can answer.

The targets show **unused** until the target group is attached to a load balancer. That is normal.

## Step 5: Create the Application Load Balancer

1. **EC2**, **Load Balancers**, **Create load balancer**. Under **Application Load Balancer**, click **Create**.
2. **Load balancer name:**  `lab-alb`.
3. **Scheme:**  **Internet-facing**. (Internal is for a load balancer only other servers in the VPC can reach, for example between a web tier and an API tier.)
4. **Load balancer IP address type:** IPv4.
5. **Network mapping:**  **VPC**  `lab-vpc`. Under **Availability Zones and subnets**, tick `ap-south-1a` and choose `public-subnet-1a`; tick `ap-south-1b` and choose `public-subnet-1b`. Choose the **public** subnets here, not the private ones.
6. **Security groups:** remove `default` and choose `alb-sg`.
7. **Listeners and routing:** Protocol HTTP, Port 80, **Default action** Forward to `web-tg`. (Step 7 changes this to a redirect once HTTPS works.)
8. Leave the add-on services (WAF, Global Accelerator) off for the lab. Check the **Summary** and click **Create load balancer**.
9. Wait until **State** changes from **Provisioning** to **Active**, usually a few minutes. Copy the **DNS name**, which looks like `lab-alb-1234567890.ap-south-1.elb.amazonaws.com`.

**Note:** the ALB has no fixed IP. Its IPs change over time, so always use the DNS name, or a Route 53 alias to it. Never put the ALB's current IP in a DNS A record by hand.

## Step 6: Test over HTTP

1. **Target Groups**, `web-tg`, **Targets** tab. Wait until both targets show **healthy**.
2. Open `http://<ALB DNS name>` in a browser. You see "Hello from ... in ap-south-1a" or "... in ap-south-1b".
3. From your laptop, run a few requests and watch the answers alternate between the two servers:

```
ALB=lab-alb-1234567890.ap-south-1.elb.amazonaws.com
for i in $(seq 1 10); do curl -s http://$ALB/; echo; done
curl -I http://$ALB/health
```

**Prove the failover:** stop `app-1a` (or run `sudo systemctl stop nginx` on it through Session Manager). After two failed checks it shows **unhealthy**, and every request goes to `app-1b`. Start it again and it comes back after three passing checks.

**Prove the servers are private:** the servers have no public IP, and `web-target-sg` allows port 80 only from `alb-sg`. The only way in from the internet is through the ALB.

## Step 7: Add HTTPS with an ACM certificate and redirect HTTP to HTTPS

The ALB terminates HTTPS: it holds the certificate, decrypts the request, and talks plain HTTP to your servers inside the VPC. You don't need Certbot or certificates on the servers. For other ways to install SSL (Certbot on a single server, for example) see your SSL certificate guide.

**Request the certificate** (in brief; the SSL and Route 53 guides cover it in detail):

1. Open **Certificate Manager (ACM)** in the **same region as the ALB**, ap-south-1. (A certificate for CloudFront has to be in us-east-1, but an ALB uses one from its own region.)
2. **Request**, **Request a public certificate**.
3. **Fully qualified domain name:**  `yourdomain.com`, then **Add another name**: `*.yourdomain.com` (covers www, api and other subdomains).
4. **Validation method:** DNS validation. **Request**.
5. Open the certificate and click **Create records in Route 53** if your domain's hosted zone is in Route 53. Otherwise add the shown CNAME record at your DNS provider.
6. Wait for **Status: Issued**. Public ACM certificates used on an ALB are free and renew automatically while the CNAME stays in place.

**Add the HTTPS listener:**

1. **Load Balancers**, `lab-alb`, **Listeners and rules** tab, **Add listener**.
2. **Protocol** HTTPS, **Port** 443. **Default action:** Forward to `web-tg`.
3. **Security policy:** keep the recommended default (a TLS 1.3 and 1.2 policy).
4. **Default SSL/TLS server certificate:** From ACM, choose your certificate. **Add**.

**Change port 80 to a redirect:**

1. On the **Listeners and rules** tab, select the **HTTP:80** listener, **Manage listener**, **Edit listener**.
2. **Default action:**  **Redirect to URL**. Choose **URI parts**, **Protocol** HTTPS, **Port** 443, **Status code** 301 (permanently moved). Keep the host, path and query as they are.
3. **Save changes**.

Now `http://` sends visitors to `https://`, and the ALB adds the header `X-Forwarded-Proto: https` so your app knows the original request was secure.

**Real visitor IP in your logs:** your servers see every request coming from the ALB's private IP. The visitor's real IP is in the `X-Forwarded-For` header. In Nginx, log it with `$http_x_forwarded_for`, or use the `real_ip` module with `set_real_ip_from 10.0.0.0/16;` and `real_ip_header X-Forwarded-For;`. Laravel and most frameworks have a "trusted proxies" setting for the same purpose.

## Step 8: Point your domain at the ALB with a Route 53 alias

In brief; your Route 53 guide covers hosted zones and name servers in detail.

1. **Route 53**, **Hosted zones**, your domain, **Create record**.
2. **Record name:**  `www` (or leave it empty for the root domain). **Record type:** A.
3. Turn on **Alias**. **Route traffic to:** Alias to Application and Classic Load Balancer, region **Asia Pacific (Mumbai)**, then choose `lab-alb`.
4. **Evaluate target health:** Yes. **Create records**.
5. Optional: add a second record with type AAAA the same way if you later make the ALB dualstack (IPv6).

**Why an alias and not a CNAME:** an alias record works on the root domain (`yourdomain.com`), where a CNAME is not allowed, it follows the ALB's changing IPs automatically, and Route 53 doesn't charge for alias queries to AWS resources.

Test: `dig +short www.yourdomain.com` should return the ALB's IPs, and `https://www.yourdomain.com` should show your page with a valid padlock.

## Step 9: Listener rules: path and host routing

Each listener has a **default action** plus optional **rules**. Rules are checked in priority order, lowest number first, and the first match wins. If nothing matches, the default action runs.

**Example: send the API to its own servers.** Create a second target group `api-tg` (for example port 8080, health check `/api/health`) with your API servers, and allow port 8080 from `alb-sg` on their security group. Then:

1. `lab-alb`, **Listeners and rules**, select **HTTPS:443**, **Manage rules**, **Add rule**.
2. **Name:**  `api-path`. **Add condition:**  **Path** is `/api/*`. **Next**.
3. **Action:** Forward to target group `api-tg`. **Next**.
4. **Priority:** 10. **Next**, **Create**.

Common conditions:

| Condition | Example | Use |
| --- | --- | --- |
| Path | `/api/*`, `/images/*` | One domain, different services by path |
| Host header | `api.yourdomain.com`, `admin.yourdomain.com` | Many subdomains on one ALB and one wildcard certificate |
| HTTP header | `X-Env: beta` | Test traffic to a new version |
| Query string | `version=2` | Feature testing |
| Source IP | `103.x.x.x/32` | Admin pages only from your office IP |

Other actions you can pick in a rule: **Return fixed response** (for example a 503 maintenance page or a 404 for blocked paths), **Redirect** (old URLs to new ones), and **Forward** with weights across two target groups (for example 90% to v1 and 10% to v2 for a careful release).

One ALB can hold up to 100 rules by default, which is usually enough for many small sites. Each extra ALB costs money, so sharing one ALB across apps with host rules is the usual cost saver.

## Step 10: Add an Auto Scaling group (brief)

So far you launched two servers by hand. An **Auto Scaling group (ASG)** launches them for you from a template, replaces any that fail, and adds or removes servers with the load. It registers new servers in `web-tg` automatically.

1. **EC2**, **Launch Templates**, **Create launch template**. **Name:**  `web-lt`. Tick **Provide guidance to help me set up a template that I can use with EC2 Auto Scaling**. Choose the same AMI, instance type, key pair, security group `web-target-sg`, IAM instance profile `EC2-SSM-Role`, and the same user data as Step 3. Don't choose a subnet here. **Create launch template**.
2. **EC2**, **Auto Scaling Groups**, **Create Auto Scaling group**. **Name:**  `web-asg`, **Launch template:**  `web-lt`. **Next**.
3. **Network:** VPC `lab-vpc`, subnets `private-subnet-1a` and `private-subnet-1b`. **Next**.
4. **Load balancing:** Attach to an existing load balancer, Choose from your load balancer target groups, `web-tg`. Tick **Turn on Elastic Load Balancing health checks**, so a server that fails the ALB health check gets replaced. **Next**.
5. **Group size:** Desired 2, Min 2, Max 4. **Automatic scaling:** Target tracking scaling policy, **Metric type** Average CPU utilization, **Target value** 50. **Next** through to **Create Auto Scaling group**.

Once the ASG's servers are healthy in `web-tg`, deregister and terminate the hand-made `app-1a` and `app-1b`. To test, terminate one ASG server and watch the group launch a replacement.

For web apps, the metric **Application Load Balancer request count per target** often tracks real load better than CPU. Servers in an ASG come and go, so keep nothing important on their disks: store uploads in S3, sessions in Redis or the database, and logs in CloudWatch.

## Troubleshooting unhealthy targets and 5xx errors

Start at **Target Groups**, `web-tg`, **Targets** tab. Hover over the status of an unhealthy target to see its reason code.

| What you see | Likely cause | Fix |
| --- | --- | --- |
| **unhealthy**, Target.Timeout or "Request timed out" | The server's security group doesn't allow the port from the ALB, or Nginx isn't running or listening on that port | Check `web-target-sg` has HTTP 80 from `alb-sg`. On the server: `sudo systemctl status nginx` and `sudo ss -tlnp \| grep :80` |
| **unhealthy**, Target.ResponseCodeMismatch, "Health checks failed with these codes: \[404\]" | The health check path doesn't exist | Create the page (`curl -I http://localhost/health` on the server must return 200) or change the path |
| Same, with code \[301\] or \[302\] | The app redirects the health check, for example to HTTPS or a login page | Point the health check at a path that returns 200 without a redirect, or add 301,302 to success codes for a lab |
| Same, with code \[500\] or \[502\] | The app behind Nginx is failing | Read `/var/log/nginx/error.log` and the app's logs |
| **unused**, Target.NotInUse | The target's AZ isn't enabled on the ALB, or the target group isn't attached to any listener | Add that AZ's public subnet to the ALB, or attach the target group in a listener action |
| **initial**, Elb.InitialHealthChecking | Normal for the first checks | Wait for the healthy threshold |
| Browser shows **503 Service Temporarily Unavailable** | No healthy targets in the target group | Fix the targets using the rows above |
| Browser shows **502 Bad Gateway** | The server closed the connection or sent a bad response | Check Nginx and app logs; make sure the app's keep-alive timeout is longer than the ALB's idle timeout (60 seconds) |
| Browser shows **504 Gateway Timeout** | The server took longer than the ALB idle timeout to answer | Speed up the request, or raise **Connection idle timeout** on the ALB's **Attributes** tab |
| The ALB DNS name doesn't load at all | `alb-sg` missing 80 or 443, the ALB placed in private subnets, or the public subnets' route table has no route to the internet gateway | Check the security group and that the ALB's subnets are the public ones |
| Certificate warning in the browser | The domain you opened isn't on the certificate, or you opened the ALB's DNS name over HTTPS | Use the domain on the certificate; the `*.elb.amazonaws.com` name will always warn |
| Private servers can't install packages | The private subnet isn't associated with the route table that points to the NAT gateway | Associate it (Step 1) and check `lab-nat` is Available |

**Test from inside the VPC** to separate a security group problem from an app problem: open a Session Manager shell on one server and run `curl -I http://<other server's private IP>/health`. If that works but the ALB says unhealthy, the problem is the security group rule from `alb-sg`.

For deeper digging, turn on **access logs** on the ALB's **Attributes** tab (they go to an S3 bucket) and watch the CloudWatch metrics `HTTPCode_ELB_5XX_Count`, `HTTPCode_Target_5XX_Count`, `UnHealthyHostCount` and `TargetResponseTime`.

## Useful AWS CLI commands

These use the CLI profile from your study guide. Add `--profile your-profile` if it isn't the default.

```bash
# List load balancers with their DNS names and state
aws elbv2 describe-load-balancers --region ap-south-1 \
  --query "LoadBalancers[].{Name:LoadBalancerName,DNS:DNSName,State:State.Code}" --output table

# Health of every target in web-tg
TG_ARN=$(aws elbv2 describe-target-groups --names web-tg --region ap-south-1 \
  --query "TargetGroups[0].TargetGroupArn" --output text)
aws elbv2 describe-target-health --target-group-arn "$TG_ARN" --region ap-south-1 \
  --query "TargetHealthDescriptions[].{Id:Target.Id,State:TargetHealth.State,Reason:TargetHealth.Reason}" --output table

# Listeners on lab-alb
ALB_ARN=$(aws elbv2 describe-load-balancers --names lab-alb --region ap-south-1 \
  --query "LoadBalancers[0].LoadBalancerArn" --output text)
aws elbv2 describe-listeners --load-balancer-arn "$ALB_ARN" --region ap-south-1 \
  --query "Listeners[].{Port:Port,Protocol:Protocol,Action:DefaultActions[0].Type}" --output table

# Register or remove a server by instance ID
aws elbv2 register-targets --target-group-arn "$TG_ARN" --targets Id=i-0123456789abcdef0 --region ap-south-1
aws elbv2 deregister-targets --target-group-arn "$TG_ARN" --targets Id=i-0123456789abcdef0 --region ap-south-1
```

For general Linux commands on the servers, see your Linux commands for AWS servers guide.

## Cost notes and clean-up

- **The ALB bills every hour it exists**, even with no traffic, plus a charge for Load Balancer Capacity Units (LCUs) that grows with new connections, active connections, bytes processed and rule evaluations. AWS's US East example is $0.0225 per hour, about $16.4 a month, before LCU and public IPv4 charges; check the Mumbai price on the [pricing page](https://aws.amazon.com/elasticloadbalancing/pricing/). Check the Elastic Load Balancing pricing page for ap-south-1 before you leave one running.
- **Public IPv4 addresses** are charged per hour, and an internet-facing ALB uses one per AZ.
- **The NAT gateway** also bills hourly plus per GB processed, and is often the biggest cost in this lab.
- **Data between AZs:** for the ALB sending traffic to a target in another AZ, see the data transfer section of the pricing page; traffic from a private subnet in 1b to the NAT gateway in 1a is charged as cross-AZ data.
- **Free tier:** AWS accounts on the older free tier included 750 ALB hours a month for the first 12 months; newer accounts get credits instead. Check **Billing and Cost Management**, **Free Tier** for your account.
- **ACM public certificates** and Route 53 alias queries to the ALB are free. The hosted zone itself costs a small monthly fee.
- Set a budget alert in **Billing and Cost Management**, **Budgets** so a forgotten ALB doesn't surprise you.

**Clean-up order** when you finish practising:

1. Delete the Auto Scaling group `web-asg` (it terminates its servers), or terminate `app-1a` and `app-1b`.
2. Delete the load balancer `lab-alb`. **Load Balancers**, select it, **Actions**, **Delete load balancer**. If deletion protection is on, turn it off on the **Attributes** tab first.
3. Delete the target groups `web-tg` and `api-tg` (they cost nothing, but keep things tidy).
4. Delete the Route 53 alias record that points at the ALB.
5. Delete the NAT gateway and release its Elastic IP, as in the study guide's clean-up section.
6. Delete `alb-sg` and `web-target-sg` once nothing uses them. Keep the ACM certificate if you will use the domain again; it's free.

## Quick checklist

1. Two public subnets in two AZs, both routed to the internet gateway.
2. Two private subnets in the same two AZs, both routed to the NAT gateway.
3. `alb-sg`: 80 and 443 from anywhere. `web-target-sg`: 80 from `alb-sg` only.
4. Web servers in the private subnets, no public IP, Nginx answering `/health` with 200.
5. Target group `web-tg`, HTTP 80, health check `/health`, both targets healthy.
6. Internet-facing ALB in the public subnets with `alb-sg`.
7. HTTPS 443 listener with the ACM certificate from ap-south-1; HTTP 80 redirects to HTTPS with a 301.
8. Route 53 A alias record from your domain to the ALB.
9. Optional: path or host rules, and an Auto Scaling group attached to `web-tg`.
10. Delete the ALB and NAT gateway when you stop practising.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/load-balancer/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/load-balancer/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: SSL certificate setup](04-ssl-certificates.md) · [Phase index](README.md) · [Next: Three-tier app on a single EC2 instance →](06-three-tier-app.md)

<!-- /github-only -->
