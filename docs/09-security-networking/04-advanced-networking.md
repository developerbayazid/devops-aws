<!-- github-only -->

[Home](../../README.md) / [Phase 9: Security, governance and advanced networking](README.md) / Advanced networking: peering, Transit Gateway, VPN and endpoints

[← Previous: AWS Organizations and multi-account setup](03-aws-organizations.md) · [Phase index](README.md) · [Next: AWS Well-Architected Framework →](../10-architecture-cost/01-well-architected.md)

<!-- /github-only -->

# Advanced networking: peering, Transit Gateway, VPN and endpoints

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 4 of 4** in Phase 9: Security, governance and advanced networking\
> **Know first:** The VPC part of the study guide and AWS Organizations.\
> **Cost warning:** this lab has resources that bill by the hour. Do the clean-up the same day.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. The options at a glance](#1-the-options-at-a-glance)
  - [2. Before you start](#2-before-you-start)
- [Part A: The ideas](#part-a-the-ideas)
  - [3. VPC peering](#3-vpc-peering)
  - [4. Transit Gateway](#4-transit-gateway)
  - [5. Site-to-Site VPN and Client VPN](#5-site-to-site-vpn-and-client-vpn)
  - [6. VPC endpoints and PrivateLink](#6-vpc-endpoints-and-privatelink)
  - [7. Direct Connect, in concept](#7-direct-connect-in-concept)
  - [8. How to choose](#8-how-to-choose)
- [Part B: Hands-on in the Mumbai lab](#part-b-hands-on-in-the-mumbai-lab)
  - [Step 1. Plan the IP ranges](#step-1-plan-the-ip-ranges)
  - [Step 2. Build the second VPC and its server](#step-2-build-the-second-vpc-and-its-server)
  - [Step 3. Reach app-2 through VPC endpoints only](#step-3-reach-app-2-through-vpc-endpoints-only)
  - [Step 4. Connect the two VPCs with peering](#step-4-connect-the-two-vpcs-with-peering)
  - [Step 5. Remove the peering before the transit gateway](#step-5-remove-the-peering-before-the-transit-gateway)
  - [Step 6. Create the transit gateway](#step-6-create-the-transit-gateway)
  - [Step 7. Attach both VPCs](#step-7-attach-both-vpcs)
  - [Step 8. Add VPC routes and test](#step-8-add-vpc-routes-and-test)
  - [Step 9 (optional). Segment VPCs with transit gateway route tables](#step-9-optional-segment-vpcs-with-transit-gateway-route-tables)
  - [Step 10 (optional). Publish app-private to lab-vpc-2 with PrivateLink](#step-10-optional-publish-app-private-to-lab-vpc-2-with-privatelink)
  - [Step 11 (optional). Client VPN from your laptop](#step-11-optional-client-vpn-from-your-laptop)
  - [Step 12 (walk-through). Site-to-Site VPN to an office](#step-12-walk-through-site-to-site-vpn-to-an-office)
- [Part C: Clean-up, troubleshooting and reference](#part-c-clean-up-troubleshooting-and-reference)
  - [13. Clean-up, in this order](#13-clean-up-in-this-order)
  - [14. Troubleshooting](#14-troubleshooting)
  - [15. Useful CLI commands](#15-useful-cli-commands)
  - [16. Related guides](#16-related-guides)
  - [17. Quick checklist](#17-quick-checklist)

<!-- /github-only -->

This guide connects VPCs to each other, to an office and to your laptop, and lets private servers reach AWS services without the internet. Part A explains each option and when to pick it. Part B builds them on the same Mumbai lab you used for the Nginx, load balancer and Session Manager guides, so every step uses names you already have.

- **Region:** ap-south-1 (Mumbai)
- **Existing VPC:** lab-vpc, 10.0.0.0/16, with public-subnet-1a (10.0.1.0/24), private-subnet-1a (10.0.2.0/24), public-subnet-1b (10.0.3.0/24) and private-subnet-1b (10.0.4.0/24)
- **Outbound path:** NAT gateway lab-nat; private route table private-rt
- **Load balancer:** lab-alb in front of the private web servers
- **Private server:** app-private in private-subnet-1a, running Nginx, private IP 10.0.2.15 in the examples, security group private-app-sg, instance profile EC2-SSM-Role, reached only through Session Manager

Replace the example IDs and IP addresses with your own wherever they differ.

### 1. The options at a glance

| Option | What it connects | How it bills | Pick it when |
| --- | --- | --- | --- |
| VPC peering | Exactly two VPCs, same or different region or account | No hourly charge; you pay for data that crosses AZs or regions | Two or three VPCs that need to talk, and you want the cheapest, simplest link |
| Transit Gateway | Many VPCs, VPNs and Direct Connect through one regional hub | Per attachment per hour, plus per GB processed | More than a few VPCs, routing you want to control centrally, or shared VPN and Direct Connect |
| Site-to-Site VPN | An office or data centre router to AWS over the internet, encrypted with IPsec | Per VPN connection per hour while it exists, plus data out | You need a private link to an office quickly, or a backup for Direct Connect |
| Client VPN | Individual laptops to a VPC, using an OpenVPN-based client | Per subnet association per hour, plus per connected user per hour | People need to reach private servers from home |
| Gateway endpoint | Private subnets to S3 or DynamoDB in the same region | No charge | Always, when private servers use S3 or DynamoDB |
| Interface endpoint (PrivateLink) | Private subnets to an AWS service or to another VPC's service, through private IPs | Per endpoint per AZ per hour, plus per GB | Private servers with no NAT, or exposing one service to other VPCs without full network access |
| Direct Connect | A dedicated physical link from your data centre to AWS | Port hours plus data out | Steady, high-volume or latency-sensitive traffic between on-premises and AWS |

Peering and Transit Gateway connect networks. Endpoints and PrivateLink connect to a single service. VPNs and Direct Connect bring networks outside AWS in.

### 2. Before you start

Check that these exist. If one is missing, build it first from the study guide or the guide named in brackets.

1. lab-vpc with its public and private subnets, internet gateway, lab-nat and route tables public-rt and private-rt.
2. app-private running Nginx (Nginx guide) with EC2-SSM-Role, and Session Manager working on it (Session Manager guide).
3. DNS hostnames turned on for lab-vpc (VPC, select lab-vpc, Actions, Edit VPC settings).
4. A budget alert in Billing and Cost Management, because several parts of this guide bill by the hour.

**What keeps billing while it exists**, even when nothing uses it:

| Resource in this guide | Bills while it exists? | Delete after practice |
| --- | --- | --- |
| Transit Gateway attachments | Yes, every attachment, every hour | Yes, then the transit gateway itself |
| Site-to-Site VPN connection | Yes, every hour, even with both tunnels down | Yes |
| Client VPN endpoint | Yes, for each associated subnet, plus each connected user | Yes |
| Interface endpoints (ssm, ssmmessages, ec2messages) | Yes, each endpoint in each AZ | Yes |
| Network Load Balancer (PrivateLink step) | Yes | Yes |
| NAT gateway, public IPv4 addresses, EC2 instances | Yes (already in your lab) | As in the study guide |
| VPC peering, gateway endpoints, route tables, security groups, VPCs, subnets | No hourly charge | Tidy up anyway |

This guide quotes no prices. Check the AWS pricing pages for ap-south-1 (Transit Gateway, VPN, PrivateLink) before a long practice session, and use Part C at the end to clean up the same day.

## Part A: The ideas

### 3. VPC peering

A peering connection is a private link between two VPCs. Traffic stays on the AWS network and uses private IPs. Each side adds a route to the other VPC's CIDR with the peering connection (pcx-...) as the target.

- **No overlapping CIDRs.** 10.0.0.0/16 cannot peer with another 10.0.0.0/16. If any CIDR of either VPC overlaps, the connection fails.
- **Not transitive.** If A peers with B and A peers with C, B still cannot reach C through A. B and C need their own peering. Ten VPCs that all talk to each other need 45 peerings.
- **No edge-to-edge routing.** VPC B cannot use VPC A's internet gateway, NAT gateway, VPN, Direct Connect or S3 gateway endpoint.
- **Security groups:** in the same region you can name the peer VPC's security group as a source. Across regions, use CIDRs.
- **One link per pair** of VPCs. It works across accounts (the other account accepts) and across regions.

### 4. Transit Gateway

A transit gateway is a regional router that you attach networks to. Every VPC attaches once, and the transit gateway route tables decide who can reach whom. It replaces a mesh of peerings with a hub and spokes.

**Attachment types:**

- **VPC:** you pick one subnet in each Availability Zone, and the transit gateway places a network interface there. A server in an AZ without an attachment subnet cannot reach the transit gateway.
- **VPN:** a Site-to-Site VPN connection that ends on the transit gateway.
- **Direct Connect gateway:** brings a Direct Connect link in.
- **Peering:** links two transit gateways, usually in different regions.
- **Connect:** GRE tunnels with BGP from an SD-WAN appliance running in a VPC.

**Route tables, association and propagation.** These two words cause most of the confusion, so learn them precisely:

- **Association** answers "which route table does traffic coming in from this attachment use?" Each attachment is associated with exactly one transit gateway route table.
- **Propagation** answers "which route tables learn this attachment's CIDRs automatically?" An attachment can propagate into many route tables.
- **Static routes** you add by hand, including blackhole routes that drop traffic for a CIDR.

With the default settings, every attachment associates with and propagates into one default route table, so everything can reach everything. **Segmentation** means using several route tables instead, for example a spoke table that only knows the shared-services VPC, so dev and prod VPCs both reach shared services but never each other.

**Other points worth knowing:**

- VPCs with identical or overlapping CIDRs can attach, but their routes are not propagated, so plan non-overlapping ranges.
- Give each attachment its own small subnet (AWS suggests a /28 in each AZ) and keep that subnet's network ACL open.
- **Appliance mode** keeps both directions of a flow in the same AZ. Turn it on for a VPC that holds firewalls or other inspection appliances.
- Security group referencing across attached VPCs exists but must be enabled on the transit gateway and the attachments, works on inbound rules only and not across transit gateway peering. CIDR-based rules are simpler for the lab.
- Share one transit gateway with other accounts through AWS Resource Access Manager (RAM). Your AWS Organizations guide covers multi-account setups.

### 5. Site-to-Site VPN and Client VPN

**Site-to-Site VPN** joins a whole network, such as an office, to AWS through two encrypted IPsec tunnels over the internet. AWS always gives you two tunnels, ending in different AWS locations, so one can fail without an outage. The pieces:

- **Customer gateway:** a record in AWS that describes your office router: its public IP and, for BGP, its ASN.
- **Target gateway:** a virtual private gateway (attached to one VPC) or a transit gateway (reaches every attached VPC). New designs usually end on the transit gateway.
- **Routing:** static (you type the office CIDRs) or dynamic with BGP (routes are learned, and a failed tunnel is detected and routed around automatically). Use BGP when the router supports it.
- **Accelerated VPN** (transit gateway only) enters the AWS network at the nearest edge location through Global Accelerator, which helps offices far from the region.

**Client VPN** is for people, not networks. Each user runs the AWS VPN Client (or another OpenVPN client) on a laptop and gets an address from a client CIDR you choose. Users sign in with certificates (mutual authentication), Active Directory, or a SAML identity provider. **Split tunnel** sends only VPC traffic through the VPN and leaves the user's normal internet traffic alone; it is off by default and you usually want it on.

### 6. VPC endpoints and PrivateLink

A private subnet normally reaches S3, Systems Manager or any AWS API through the NAT gateway and the internet. An endpoint gives it a private path instead.

- **Gateway endpoint:** S3 and DynamoDB only. It adds a route (a prefix list as the destination) to the route tables you choose. It costs nothing and works only in the same region. On-premises networks and peered VPCs cannot use it.
- **Interface endpoint:** a network interface with a private IP in your subnet, for almost every AWS service (ssm, ssmmessages, ec2messages, secretsmanager, logs, ecr and many more). With **private DNS** on, the normal service name resolves to the private IP, so code needs no changes. It needs a security group that allows HTTPS (443) from your servers.
- **PrivateLink endpoint service:** your own service, behind a Network Load Balancer, published so other VPCs or accounts can create an interface endpoint to it. The consumer reaches one port on one service, not your whole network, and the two VPCs may even have overlapping CIDRs.

Endpoint policies (on the endpoint) can limit which buckets or actions go through it, and bucket policies can require that requests arrive through a given endpoint.

### 7. Direct Connect, in concept

Direct Connect is a physical fibre connection between your data centre (or a colocation facility) and an AWS Direct Connect location. You will not build one in a lab, but you should know its parts:

- **Connection types:** dedicated connections at fixed port speeds ordered from AWS, or hosted connections in smaller sizes from an AWS Direct Connect partner.
- **Virtual interfaces (VIFs):** private VIF to reach a VPC through a virtual private gateway, transit VIF to reach a transit gateway, public VIF to reach AWS public services (S3, DynamoDB public endpoints) without the internet.
- **Direct Connect gateway:** a global object that lets one connection reach virtual private gateways or transit gateways in many regions.
- **Encryption:** Direct Connect is private but not encrypted by default. Use MACsec on supported dedicated ports, or run a Site-to-Site VPN over the link.
- **Resilience:** production setups use two connections at two Direct Connect locations, or at least a Site-to-Site VPN as backup.
- **Lead time:** ordering and cross-connects take days to weeks, so a VPN usually comes first.

### 8. How to choose

| Your situation | Use |
| --- | --- |
| Two or three VPCs in one account need to talk | VPC peering |
| Five or more VPCs, several accounts, or you need dev and prod isolation in one place | Transit Gateway with separate route tables |
| Several regions, many VPCs and offices, and you want policy-based global routing | AWS Cloud WAN (managed global network built on the same ideas) |
| One app needs to call one service in another VPC or account, without full network access | PrivateLink endpoint service |
| Service-to-service calls between many apps with auth and routing rules | Amazon VPC Lattice |
| Private servers need S3 or DynamoDB | Gateway endpoint, always |
| Private servers with no NAT need AWS APIs | Interface endpoints for each service |
| An office needs to reach the VPCs this week | Site-to-Site VPN, ideally to a transit gateway |
| Large steady traffic, predictable latency, or compliance needs a private circuit | Direct Connect, with a VPN as backup |
| Staff need private servers from their laptops | Client VPN, or Session Manager for admin shells only |

A common growth path is: peering for the first two VPCs, then a transit gateway once there are four or five, then Direct Connect when the office traffic grows.

## Part B: Hands-on in the Mumbai lab

You will add a second VPC, reach its server with Session Manager through endpoints only, connect the two VPCs first with peering and then with a transit gateway, split them with transit gateway route tables, and finally add PrivateLink and Client VPN as optional extras. Do it in one sitting and clean up at the end.

### Step 1. Plan the IP ranges

Nothing may overlap, or peering and the transit gateway will refuse or ignore the routes.

| Network | CIDR | Used for |
| --- | --- | --- |
| lab-vpc | 10.0.0.0/16 | Your existing lab |
| tgw-subnet-1a, tgw-subnet-1b (in lab-vpc) | 10.0.255.0/28, 10.0.255.16/28 | Transit gateway attachment interfaces |
| lab-vpc-2 | 10.1.0.0/16 | Second VPC, private only, no internet |
| private-2a (in lab-vpc-2) | 10.1.2.0/24 | app-2 and the interface endpoints |
| tgw-subnet-2a (in lab-vpc-2) | 10.1.255.0/28 | Transit gateway attachment interface |
| lab-vpc-3 (optional, Step 9) | 10.2.0.0/16 | Third VPC for the segmentation test |
| Client VPN clients (optional, Step 11) | 10.100.0.0/22 | Addresses given to laptops |

### Step 2. Build the second VPC and its server

**2.1 VPC and subnet**

1. **VPC**, **Your VPCs**, **Create VPC**, **VPC only**. **Name tag:** lab-vpc-2. **IPv4 CIDR:** 10.1.0.0/16. **Create VPC**.
2. Select lab-vpc-2, **Actions**, **Edit VPC settings**, tick **Enable DNS hostnames** (DNS resolution is already on), **Save**. Interface endpoints need both.
3. **Subnets**, **Create subnet**, VPC lab-vpc-2. **Subnet name:** private-2a, **Availability Zone:** ap-south-1a, **CIDR:** 10.1.2.0/24. Add a second subnet in the same form: tgw-subnet-2a, ap-south-1a, 10.1.255.0/28. **Create subnet**.
4. **Route tables**, **Create route table**, **Name:** rt-vpc2, VPC lab-vpc-2. On **Subnet associations**, associate private-2a. It has only the local route: this VPC has no internet gateway and no NAT on purpose.

**2.2 Security group app2-sg** (EC2, Security Groups, Create security group, VPC lab-vpc-2):

| Type | Port | Source | Why |
| --- | --- | --- | --- |
| HTTP | 80 | 10.0.0.0/16 | The test web page, from lab-vpc |
| All ICMP - IPv4 | All | 10.0.0.0/16 | ping from lab-vpc |

Also add the same two rules with source 10.1.0.0/16 to **private-app-sg** in lab-vpc, so app-2 can reach app-private in the other direction.

**2.3 Launch app-2.** It has no internet, so it cannot install Nginx. Python is already on the Ubuntu image, so a tiny web server starts from user data instead.

1. **EC2**, **Launch instances**. **Name:** app-2. **AMI:** Ubuntu Server 24.04 LTS. **Instance type:** t3.micro or whichever the console marks free tier eligible. **Key pair:** Proceed without a key pair (you will use Session Manager).
2. **Network settings**, **Edit**: VPC lab-vpc-2, subnet private-2a, **Auto-assign public IP** Disable, security group app2-sg.
3. **Advanced details**, **IAM instance profile:** EC2-SSM-Role. In **User data** paste:

```bash
#!/bin/bash
mkdir -p /srv/www
echo "Hello from app-2 in lab-vpc-2" > /srv/www/index.html
cat > /etc/systemd/system/web2.service <<'EOF'
[Unit]
Description=Test web page on port 80
After=network-online.target

[Service]
WorkingDirectory=/srv/www
ExecStart=/usr/bin/python3 -m http.server 80
Restart=always

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now web2
```

4.	**Launch instance**. Note its private IP, for example 10.1.2.10. The examples below use that value.

Right now nothing can reach app-2: no route from lab-vpc, no internet, and Session Manager cannot reach it either. The next steps fix each of those in turn.

### Step 3. Reach app-2 through VPC endpoints only

Session Manager needs the SSM Agent on app-2 to reach three Systems Manager endpoints over HTTPS. Without a NAT gateway, interface endpoints give it that path. Your Session Manager guide explains the agent and the role; here you only add the endpoints.

**3.1 Endpoint security group.** Create endpoint-sg in lab-vpc-2 with one inbound rule: HTTPS, 443, source 10.1.0.0/16.

**3.2 Three interface endpoints.** Repeat for ssm, ssmmessages and ec2messages:

1. **VPC**, **Endpoints**, **Create endpoint**.
2. **Name tag:** vpce-ssm (then vpce-ssmmessages, vpce-ec2messages). **Type:** AWS services.
3. **Services:** search and select com.amazonaws.ap-south-1.ssm (then .ssmmessages, then .ec2messages).
4. **VPC:** lab-vpc-2. Under **Additional settings**, keep **Enable DNS name** ticked.
5. **Subnets:** tick ap-south-1a and choose private-2a. **IP address type:** IPv4.
6. **Security groups:** endpoint-sg only. **Policy:** Full access. **Create endpoint**.

Wait until all three show **Available**. SSM Agent 3.3.40.0 and later prefer ssmmessages, but AWS still lists all three, so create all three. These three endpoints bill every hour from now until you delete them.

**3.3 Connect.** The agent retries on its own; if app-2 does not appear within a few minutes, reboot it (EC2, select app-2, Instance state, Reboot). Then EC2, select app-2, **Connect**, **Session Manager**, **Connect**. In the shell:

```bash
curl -s http://localhost          # Hello from app-2 in lab-vpc-2
curl -sI --max-time 5 https://s3.ap-south-1.amazonaws.com | head -1
# times out: no path to S3 yet
```

**3.4 S3 gateway endpoint.**  **Endpoints**, **Create endpoint**, **Name tag:** vpce-s3, **Type:** AWS services, service com.amazonaws.ap-south-1.s3 with **Type Gateway** (the list also has an Interface entry for S3; choose Gateway). **VPC:** lab-vpc-2, **Route tables:** tick rt-vpc2, **Policy:** Full access, **Create endpoint**. rt-vpc2 now shows a route with a pl-... prefix list as destination and the endpoint as target. Run the curl again:

```bash
curl -sI --max-time 5 https://s3.ap-south-1.amazonaws.com | head -1
# now prints an HTTP status line: the private path to S3 works
```

Any HTTP status line, even an error code, proves the network path works; permissions are a separate question. Add the same gateway endpoint to private-rt in lab-vpc too: it is free and keeps S3 traffic off the NAT gateway, which also cuts NAT data charges.

### Step 4. Connect the two VPCs with peering

1. **VPC**, **Peering connections**, **Create peering connection**. **Name:** pcx-lab-1-2. **VPC ID (Requester):** lab-vpc. **Account:** My account, **Region:** This Region. **VPC ID (Accepter):** lab-vpc-2. **Create peering connection**.
2. Select it, **Actions**, **Accept request**, **Accept request**. Status becomes **Active**.
3. **Route tables**, private-rt (lab-vpc), **Routes**, **Edit routes**, **Add route**: destination 10.1.0.0/16, target **Peering Connection**, pcx-lab-1-2. **Save changes**.
4. rt-vpc2 (lab-vpc-2): add destination 10.0.0.0/16, target the same peering connection. **Save changes**.

**Test** from a Session Manager shell on app-private:

```bash
ping -c 3 10.1.2.10
curl -s http://10.1.2.10          # Hello from app-2 in lab-vpc-2
```

And from app-2: curl -I http://10.0.2.15 returns Nginx on app-private. Both directions work because each route table points at the other VPC and each security group allows the other CIDR.

**See the limits for yourself:** on app-2, try curl -I --max-time 5 https://aws.amazon.com. It times out. lab-vpc's NAT gateway is not usable across the peering (no edge-to-edge routing), even though you could add a 0.0.0.0/0 route.

### Step 5. Remove the peering before the transit gateway

Routes to the same CIDR through two paths make test results confusing, so remove the peering first:

1. Delete the 10.1.0.0/16 route from private-rt and the 10.0.0.0/16 route from rt-vpc2.
2. **Peering connections**, select pcx-lab-1-2, **Actions**, **Delete peering connection**.

### Step 6. Create the transit gateway

1. **VPC**, **Transit gateways**, **Create transit gateway**.
2. **Name tag:** lab-tgw. **Description:** Lab hub for lab-vpc and lab-vpc-2.
3. **Amazon side Autonomous System Number (ASN):** leave the default (it matters only for BGP with VPN or Direct Connect).
4. Tick **DNS support**, **Default route table association** and **Default route table propagation**. Leave **VPN ECMP support** as is, **Multicast support** off, **Auto accept shared attachments** off, and no CIDR blocks.
5. **Create transit gateway**. Wait until **State** is **Available**.

A default transit gateway route table was created with it. You can see it under **Transit gateway route tables**.

### Step 7. Attach both VPCs

**7.1 Attachment subnets in lab-vpc.** Create tgw-subnet-1a (ap-south-1a, 10.0.255.0/28) and tgw-subnet-1b (ap-south-1b, 10.0.255.16/28). Leave them on the VPC's main route table. tgw-subnet-2a already exists in lab-vpc-2.

**7.2 Attach lab-vpc:**

1. **Transit gateway attachments**, **Create transit gateway attachment**.
2. **Name tag:** att-lab-vpc. **Transit gateway ID:** lab-tgw. **Attachment type:** VPC.
3. Keep **DNS support** ticked. Leave **Appliance mode support** off.
4. **VPC ID:** lab-vpc. **Subnet IDs:** ap-south-1a tgw-subnet-1a, ap-south-1b tgw-subnet-1b.
5. **Create transit gateway attachment**.

**7.3 Attach lab-vpc-2** the same way: **Name tag** att-lab-vpc-2, VPC lab-vpc-2, subnet ap-south-1a tgw-subnet-2a. Each attachment bills by the hour from here.

Wait until both show **Available**. Open the default transit gateway route table, **Routes** tab: it lists 10.0.0.0/16 and 10.1.0.0/16 as **propagated**, one per attachment. That is the transit gateway side done.

### Step 8. Add VPC routes and test

The transit gateway knows both VPCs, but the VPCs do not yet send traffic to it. Each VPC route table needs a route to the other side:

1. private-rt (lab-vpc): destination 10.1.0.0/16, target **Transit Gateway**, lab-tgw.
2. Also add it to public-rt if servers in the public subnets should reach lab-vpc-2.
3. rt-vpc2 (lab-vpc-2): destination 10.0.0.0/16, target lab-tgw.

**Test** exactly as in Step 4: from app-private, ping -c 3 10.1.2.10 and curl -s http://10.1.2.10; from app-2, curl -I http://10.0.2.15.

The path is now: app-private, private-rt, the lab-tgw interface in tgw-subnet-1a, the transit gateway route table, the lab-tgw interface in tgw-subnet-2a, and app-2. Adding a fifth VPC later means one attachment and two routes, not four new peerings.

If you use Terraform, the same resources are aws_ec2_transit_gateway, aws_ec2_transit_gateway_vpc_attachment and aws_route. Your [Terraform guide](../04-iam-and-iac/02-terraform.md) shows how to structure them.

### Step 9 (optional). Segment VPCs with transit gateway route tables

Goal: lab-vpc acts as shared services. lab-vpc-2 and lab-vpc-3 can both reach lab-vpc but not each other, like dev and prod that share tools. This adds a third attachment, so a third hourly charge.

**9.1 Build lab-vpc-3** as in Step 2: 10.2.0.0/16, subnet private-3a (10.2.2.0/24) and tgw-subnet-3a (10.2.255.0/28), route table rt-vpc3, server app-3 with the same user data (change the text to app-3), security group app3-sg allowing HTTP and ICMP from 10.0.0.0/16 and from 10.1.0.0/16 (the second source is there only to prove the transit gateway blocks it). Attach it to lab-tgw as att-lab-vpc-3. Add 10.0.0.0/16 to rt-vpc3 via lab-tgw. In rt-vpc2 also add 10.2.0.0/16 via lab-tgw, so any failure later is the transit gateway's doing.

**9.2 Two new route tables.**  **Transit gateway route tables**, **Create transit gateway route table**, name shared-rt, transit gateway lab-tgw. Create a second one, spoke-rt.

**9.3 Move the associations.** An attachment has only one association, so remove it from the default table first. In the default route table, **Associations** tab, select all three attachments, **Delete association**. Then:

1. shared-rt, **Associations**, **Create association**, att-lab-vpc.
2. spoke-rt, **Associations**, **Create association**, att-lab-vpc-2. Repeat for att-lab-vpc-3.

**9.4 Set the propagations:**

1. shared-rt, **Propagations**, **Create propagation**: att-lab-vpc-2, then att-lab-vpc-3. lab-vpc learns both spokes.
2. spoke-rt, **Propagations**, **Create propagation**: att-lab-vpc only. The spokes learn lab-vpc and nothing else.

| Transit gateway route table | Associated attachments | Routes it holds | Result |
| --- | --- | --- | --- |
| shared-rt | att-lab-vpc | 10.1.0.0/16, 10.2.0.0/16 | lab-vpc reaches both spokes |
| spoke-rt | att-lab-vpc-2, att-lab-vpc-3 | 10.0.0.0/16 only | Spokes reach lab-vpc, not each other |

**Test:** from app-private, curl both 10.1.2.10 and app-3's IP: both answer. From app-2, curl -I --max-time 5 http://\<app-3 IP\> times out, because spoke-rt has no route to 10.2.0.0/16. If you ever need to block one CIDR explicitly, add a static route with **Blackhole** ticked.

Also untick **Default route table association** and **propagation** on lab-tgw (Actions, Modify transit gateway) once you work this way, so a new attachment does not join the old all-to-all table by accident.

### Step 10 (optional). Publish app-private to lab-vpc-2 with PrivateLink

This shows the other way to share: lab-vpc-2 gets one port on one service, not a route into lab-vpc. It needs an internal Network Load Balancer, which bills by the hour.

1. **EC2**, **Target Groups**, **Create target group**: Instances, name nlb-app-tg, protocol TCP, port 80, VPC lab-vpc, register app-private.
2. **Load Balancers**, **Create load balancer**, **Network Load Balancer**: name lab-nlb, scheme **Internal**, VPC lab-vpc, subnets private-subnet-1a and private-subnet-1b, a security group nlb-sg allowing TCP 80 from 10.0.0.0/16, listener TCP 80 forwarding to nlb-app-tg. Allow TCP 80 from nlb-sg on private-app-sg.
3. **VPC**, **Endpoint services**, **Create endpoint service**: name app-private-svc, load balancer type Network, choose lab-nlb, tick **Require acceptance for endpoint**. Create it and copy its **Service name** (com.amazonaws.vpce.ap-south-1.vpce-svc-...).
4. Endpoint services, select it, **Allow principals** tab: add your own account ARN (arn:aws:iam::\<ACCOUNT_ID\>:root).
5. **Endpoints**, **Create endpoint**: name vpce-app-private, type **Endpoint services that use NLBs and GWLBs**, paste the service name, **Verify service**, VPC lab-vpc-2, subnet private-2a, security group endpoint-sg plus a rule for TCP 80 from 10.1.0.0/16. Create.
6. Endpoint services, app-private-svc, **Endpoint connections**, select the pending one, **Actions**, **Accept endpoint connection request**.

On app-2, copy the endpoint's DNS name from its **Details** tab and run curl -I http://\<endpoint DNS name\>. Nginx on app-private answers, through a private IP in lab-vpc-2, with no peering or transit gateway route involved.

### Step 11 (optional). Client VPN from your laptop

Goal: your laptop gets an address from 10.100.0.0/22 and reaches app-private (and app-2 through lab-tgw) by private IP. The endpoint bills per associated subnet per hour from the moment you associate it, plus per connected user.

**11.1 Make certificates** on your laptop (Linux or macOS) with easy-rsa, and import them into ACM in ap-south-1:

```bash
git clone https://github.com/OpenVPN/easy-rsa.git
cd easy-rsa/easyrsa3
./easyrsa init-pki
./easyrsa build-ca nopass
./easyrsa --san=DNS:server build-server-full server nopass
./easyrsa build-client-full client1.domain.tld nopass

mkdir ~/custom_folder/
cp pki/ca.crt ~/custom_folder/
cp pki/issued/server.crt ~/custom_folder/
cp pki/private/server.key ~/custom_folder/
cp pki/issued/client1.domain.tld.crt ~/custom_folder/
cp pki/private/client1.domain.tld.key ~/custom_folder/
cd ~/custom_folder/

aws acm import-certificate --region ap-south-1 \
  --certificate fileb://server.crt --private-key fileb://server.key \
  --certificate-chain fileb://ca.crt
```

Both certificates come from the same CA, so the server certificate is enough in ACM. Keep client1.domain.tld.key private: anyone with it can connect.

**11.2 Create the endpoint.** Create a security group cvpn-sg in lab-vpc with no inbound rules. Then **VPC**, **Client VPN endpoints**, **Create Client VPN endpoint**:

1. **Name tag:** lab-cvpn. **Client IPv4 CIDR:** 10.100.0.0/22 (it must be between /22 and /12, must not overlap any VPC, and cannot be changed later).
2. **Server certificate ARN:** the imported server certificate. **Authentication options:**  **Use mutual authentication**, **Client certificate ARN**: the same server certificate.
3. Optional **DNS Server 1 IP address:** 10.0.0.2 (the VPC resolver, base of the VPC CIDR plus two) if you want private DNS names to resolve on the laptop.
4. **Transport protocol:** UDP. **VPN port:** 443. Turn on **Enable split-tunnel**.
5. **VPC ID:** lab-vpc. **Security group IDs:** cvpn-sg. **Create Client VPN endpoint**.

**11.3 Associate, authorize, route:**

1. Select lab-cvpn, **Target network associations**, **Associate target network**: VPC lab-vpc, subnet private-subnet-1a. Billing starts now. The state moves to **Available** after a few minutes.
2. **Authorization rules**, **Add authorization rule**: destination 10.0.0.0/16, **Allow access to all users**. Add a second rule for 10.1.0.0/16.
3. **Route table**, **Create route**: destination 10.1.0.0/16, subnet private-subnet-1a. (The 10.0.0.0/16 route was added automatically.) Traffic to lab-vpc-2 leaves through private-subnet-1a and follows private-rt to lab-tgw.
4. On private-app-sg, allow HTTP 80 from cvpn-sg. Client traffic arrives from the endpoint's interfaces in private-subnet-1a, so app2-sg's 10.0.0.0/16 rule already covers lab-vpc-2.

**11.4 Connect.** Select lab-cvpn, **Download client configuration**. Open the .ovpn file in a text editor and add, at the end:

```
<cert>
(contents of client1.domain.tld.crt)
</cert>

<key>
(contents of client1.domain.tld.key)
</key>
```

Install the AWS VPN Client, choose **File**, **Manage Profiles**, **Add Profile**, pick the .ovpn file, then **Connect**. From the laptop, curl -I http://10.0.2.15 reaches app-private and curl http://10.1.2.10 reaches app-2. Your normal browsing still goes out your home connection because of split tunnel.

### Step 12 (walk-through). Site-to-Site VPN to an office

You need a real router with a public IP (or a second cloud network acting as the office) to bring tunnels up, and the connection bills every hour from creation even with both tunnels down. Read this step and build it only when you have a device to test with.

1. **VPC**, **Customer gateways**, **Create customer gateway**: **Name tag** office-cgw, **BGP ASN** your router's ASN (for example 65000), **IP address** the router's public IPv4. **Create customer gateway**.
2. **Site-to-Site VPN connections**, **Create VPN connection**: **Name tag** office-vpn, **Target gateway type** Transit gateway, lab-tgw, **Customer gateway** Existing, office-cgw.
3. **Routing options:** Dynamic (requires BGP) if the router supports it. Otherwise Static, and enter the office CIDR, for example 192.168.0.0/16.
4. **Pre-shared key storage type:** Secrets Manager keeps the keys out of the config file you download. Leave the tunnel options on their defaults for a first build. **Create VPN connection**.
5. Select it, **Download configuration**, choose your router's **Vendor**, **Platform**, **Software** and **IKE version** (Generic if it is not listed), and apply the file on the router. It configures both tunnels.
6. On the **Tunnel details** tab, wait until both tunnels show **Up**.

**Routing on the AWS side:** the VPN appears as a new attachment on lab-tgw. With BGP, the office CIDR propagates into the transit gateway route table. With static routing, add 192.168.0.0/16 to the transit gateway route table with the VPN attachment as target. Then add 192.168.0.0/16 via lab-tgw to private-rt and rt-vpc2, and allow the office CIDR in the security groups. The office now reaches both VPCs through one VPN.

To practise without an office, some engineers build a third VPC in another region with an EC2 instance running strongSwan as the "office router". It works, but it is a long build; do the rest of this guide first.

## Part C: Clean-up, troubleshooting and reference

### 13. Clean-up, in this order

1. **Client VPN:** lab-cvpn, Target network associations, Disassociate. Then Actions, Delete Client VPN endpoint. Delete the imported certificates in ACM if you will not reuse them.
2. **Site-to-Site VPN:** delete office-vpn, then office-cgw.
3. **PrivateLink:** delete the endpoint vpce-app-private, then the endpoint service app-private-svc, then lab-nlb and nlb-app-tg.
4. **Interface endpoints:** delete vpce-ssm, vpce-ssmmessages and vpce-ec2messages. Delete vpce-s3 too if you are done (it is free, so you may keep the one in lab-vpc).
5. **Transit gateway:** delete the attachments att-lab-vpc, att-lab-vpc-2 and att-lab-vpc-3 and wait until they are gone. Delete shared-rt and spoke-rt, then lab-tgw itself.
6. **Routes:** remove the routes that pointed at lab-tgw from private-rt and public-rt (they would show as blackhole).
7. **Servers and VPCs:** terminate app-2 and app-3, then delete lab-vpc-2 and lab-vpc-3 (Actions, Delete VPC removes their subnets, route tables and security groups). Delete tgw-subnet-1a and tgw-subnet-1b in lab-vpc, and the extra rules on private-app-sg.
8. Check **Billing and Cost Management**, **Bills**, the next day: the VPC and Transit Gateway lines should stop growing.

### 14. Troubleshooting

Tools to use first: **VPC Reachability Analyzer** (VPC console, Network Manager or Reachability Analyzer) traces a path between two resources and names the blocking route, security group or ACL; it bills per analysis. **VPC Flow Logs** on the subnet show ACCEPT and REJECT for each flow.

| What you see | Usual cause and fix |
| --- | --- |
| Peering stays in failed | The VPC CIDRs overlap. Use a non-overlapping range. |
| Peering is Active but ping times out | A route is missing on one side, or the other side's security group does not allow the source CIDR. Check both route tables and both security groups; replies need the return route too. |
| Spoke cannot use the other VPC's NAT or S3 gateway endpoint over peering | That is edge-to-edge routing, which peering never supports. Give each VPC its own, or use a transit gateway with a central egress VPC. |
| Transit gateway route table has no route for a VPC | The attachment is not propagating into that table, or its CIDR overlaps another attached VPC. Check the Propagations tab. |
| Transit gateway route exists but traffic fails | The VPC route table has no route to the transit gateway, the server is in an AZ with no attachment subnet, or a network ACL on the attachment subnet blocks it. Keep that ACL open. |
| Spokes can still reach each other after segmentation | An attachment is still associated with the default route table, or spoke-rt has a propagation from a spoke. Check the Associations and Propagations tabs of each table. |
| Session Manager does not show app-2 | An endpoint is missing or not Available, endpoint-sg does not allow 443 from the subnet, Enable DNS hostnames is off on the VPC, private DNS is off on the endpoint, or the instance has no EC2-SSM-Role. Reboot app-2 after fixing. |
| nslookup ssm.ap-south-1.amazonaws.com returns a public IP inside the VPC | Private DNS is off on the ssm endpoint, or the VPC's DNS settings are off. |
| S3 still goes through the NAT gateway | The gateway endpoint is not associated with that subnet's route table, or the bucket is in another region. |
| PrivateLink endpoint stuck in Pending acceptance | Accept it on the endpoint service, Endpoint connections tab. |
| PrivateLink endpoint Available but curl times out | The endpoint's security group does not allow the port, the NLB target is unhealthy, or the target's security group does not allow the NLB. |
| Client VPN connects but nothing answers | Missing authorization rule for that CIDR, missing route for it (other than the VPC itself), or the target's security group does not allow cvpn-sg. |
| Client VPN: all internet stops while connected | Split tunnel is off, so all traffic goes to the VPC, which needs a 0.0.0.0/0 route and authorization. Turn split tunnel on. |
| Site-to-Site VPN tunnels stay Down | Router config not applied, IKE settings do not match, or UDP 500 and 4500 are blocked in front of the router. Check the tunnel status message and the router logs. |
| Tunnels Up but no traffic | No route for the office CIDR in the transit gateway or VPC route tables, or BGP is up with no prefixes advertised. |

### 15. Useful CLI commands

Replace the IDs in angle brackets with yours. Add --profile if you use a named profile.

```bash
# Transit gateways, attachments and their state
aws ec2 describe-transit-gateways --region ap-south-1 \
  --query "TransitGateways[].{Id:TransitGatewayId,State:State}" --output table
aws ec2 describe-transit-gateway-attachments --region ap-south-1 \
  --query "TransitGatewayAttachments[].{Id:TransitGatewayAttachmentId,Type:ResourceType,Res:ResourceId,State:State}" --output table

# Routes in one transit gateway route table
aws ec2 search-transit-gateway-routes --region ap-south-1 \
  --transit-gateway-route-table-id <TGW_RTB_ID> \
  --filters Name=state,Values=active,blackhole --output table

# Peering connections
aws ec2 describe-vpc-peering-connections --region ap-south-1 \
  --query "VpcPeeringConnections[].{Id:VpcPeeringConnectionId,Status:Status.Code}" --output table

# Endpoints in a VPC
aws ec2 describe-vpc-endpoints --region ap-south-1 \
  --filters Name=vpc-id,Values=<VPC_ID> \
  --query "VpcEndpoints[].{Service:ServiceName,Type:VpcEndpointType,State:State}" --output table

# Who is connected to Client VPN
aws ec2 describe-client-vpn-connections --region ap-south-1 \
  --client-vpn-endpoint-id <CVPN_ENDPOINT_ID> --output table

# Site-to-Site VPN tunnel status
aws ec2 describe-vpn-connections --region ap-south-1 \
  --query "VpnConnections[].VgwTelemetry[].{Ip:OutsideIpAddress,Status:Status,Msg:StatusMessage}" --output table
```

### 16. Related guides

- [**Session Manager**](../02-website-on-ec2/02-session-manager.md)**:** the role, the agent, endpoints in more depth and port forwarding.
- [**Load balancer**](../02-website-on-ec2/05-load-balancer.md)**:** the ALB in front of the private servers, and target groups that Step 10 reuses for the NLB.
- [**Route 53**](../02-website-on-ec2/03-route-53.md)**:** private hosted zones. Associate a private zone with lab-vpc-2 too, so names like app.lab.internal resolve in both VPCs; Route 53 Resolver endpoints extend that to the office over VPN.
- [**AWS Organizations**](03-aws-organizations.md)**:** separate accounts for dev and prod, and sharing lab-tgw with them through RAM.
- [**Terraform**](../04-iam-and-iac/02-terraform.md)**:** building these same resources as code.
- [**Nginx**](../02-website-on-ec2/01-nginx-public-and-private.md)**:** the web server on app-private used in the tests.

### 17. Quick checklist

1. Plan non-overlapping CIDRs for every VPC, office and VPN client range before you build.
2. Two VPCs: peering, with a route on both sides and security groups that allow the other CIDR.
3. Many VPCs: a transit gateway, one /28 attachment subnet per AZ, a route to the transit gateway in each VPC route table.
4. Isolation: separate transit gateway route tables; association picks the table, propagation fills it.
5. Private servers: S3 gateway endpoint always; interface endpoints (ssm, ssmmessages, ec2messages) when there is no NAT.
6. One service to another VPC or account: PrivateLink endpoint service behind an NLB.
7. People: Client VPN with split tunnel. Offices: Site-to-Site VPN to the transit gateway, BGP when possible. Big steady traffic: Direct Connect with a VPN as backup.
8. Same day: delete attachments, VPN connections, Client VPN associations, interface endpoints and the NLB.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: AWS Organizations and multi-account setup](03-aws-organizations.md) · [Phase index](README.md) · [Next: AWS Well-Architected Framework →](../10-architecture-cost/01-well-architected.md)

<!-- /github-only -->
