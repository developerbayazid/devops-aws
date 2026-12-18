<!-- github-only -->

[Home](../../README.md) / [Phase 2: Run a website on EC2](README.md) / Route 53 setup guide

[← Previous: AWS Session Manager: zero-trust access to EC2](02-session-manager.md) · [Phase index](README.md) · [Next: SSL certificate setup →](04-ssl-certificates.md)

<!-- /github-only -->

# Route 53 setup guide

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/route-53-domain/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/route-53-domain/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 3 of 6** in Phase 2: Run a website on EC2\
> **Know first:** A running Nginx site, and a domain name.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Contents](#contents)
- [1. How DNS and Route 53 fit together](#1-how-dns-and-route-53-fit-together)
- [2. Hosted zones: public and private](#2-hosted-zones-public-and-private)
  - [Create a public hosted zone (console)](#create-a-public-hosted-zone-console)
- [3. Get a domain into Route 53](#3-get-a-domain-into-route-53)
  - [Option A: register a new domain in Route 53](#option-a-register-a-new-domain-in-route-53)
  - [Option B: keep a domain bought elsewhere and use Route 53 for DNS](#option-b-keep-a-domain-bought-elsewhere-and-use-route-53-for-dns)
- [4. Record types you will use](#4-record-types-you-will-use)
  - [Create a record (console)](#create-a-record-console)
- [5. Point your domain at an EC2 server with an Elastic IP](#5-point-your-domain-at-an-ec2-server-with-an-elastic-ip)
- [6. Point your domain at a load balancer with an alias record](#6-point-your-domain-at-a-load-balancer-with-an-alias-record)
- [7. Private hosted zone for internal names inside the VPC](#7-private-hosted-zone-for-internal-names-inside-the-vpc)
- [8. Routing policies, in brief](#8-routing-policies-in-brief)
- [9. Health checks and failover, in brief](#9-health-checks-and-failover-in-brief)
- [10. DNS validation for an SSL certificate (ACM)](#10-dns-validation-for-an-ssl-certificate-acm)
- [11. Test with dig](#11-test-with-dig)
- [12. Cost notes](#12-cost-notes)
- [13. Clean up](#13-clean-up)
- [14. Common problems](#14-common-problems)
- [Related docs](#related-docs)

<!-- /github-only -->

This guide connects a domain name to the servers in your AWS lab. It follows the same lab as your AWS networking and EC2 study guide: region ap-south-1 (Mumbai), lab-vpc, web-public in the public subnet and app-private in the private subnet. Replace **example.com** everywhere with your own domain.

Route 53 is a global service, so the console shows "Global" in the region picker. You don't pick a region for hosted zones or records. You only pick one when a record points at a regional resource such as a load balancer.

## Contents

1. How DNS and Route 53 fit together
2. Hosted zones: public and private
3. Get a domain into Route 53 (register it there, or bring one from another registrar)
4. Record types you will use
5. Point your domain at an EC2 server with an Elastic IP
6. Point your domain at a load balancer with an alias record
7. Private hosted zone for internal names inside the VPC
8. Routing policies, in brief
9. Health checks and failover, in brief
10. DNS validation for an SSL certificate (ACM)
11. Test with dig
12. Cost notes
13. Clean up
14. Common problems

## 1. How DNS and Route 53 fit together

When someone types www.example.com, their computer asks a resolver, and the resolver follows a chain: the root servers send it to the .com servers, and the .com servers send it to the **name servers** listed for example.com. Those name servers hold the answer, for example "www.example.com is 13.234.10.20".

Route 53 does three separate jobs, and it helps to keep them apart:

- **Domain registrar:** you can buy a domain from Route 53. This is optional; a domain bought anywhere else works the same.
- **DNS hosting (hosted zones):** Route 53 runs the name servers that answer questions about your domain. This is the part you set up in this guide.
- **Health checks:** Route 53 can test your servers and stop sending visitors to one that is down.

The key link: the registrar of your domain must list the four Route 53 name servers of your hosted zone. Until it does, nothing you add in Route 53 is seen by the internet.

## 2. Hosted zones: public and private

A **hosted zone** is the container for all DNS records of one domain, such as example.com.

|  | Public hosted zone | Private hosted zone |
| --- | --- | --- |
| Who can look up its records | Anyone on the internet | Only resources inside the VPCs you attach to it |
| Typical use | example.com, www.example.com, api.example.com | app.lab.internal, db.lab.internal pointing at private IPs |
| Needs a registered domain | Yes, and the registrar must point at its name servers | No, any name works |
| Name servers | Four Route 53 name servers you give to the registrar | None to set; the VPC's built-in DNS resolver answers |

Every new hosted zone starts with two records that you should leave alone:

- **NS:** the four name servers for this zone, for example ns-1234.awsdns-26.org.
- **SOA:** technical details about the zone.

### Create a public hosted zone (console)

1. Open the **Route 53** console, choose **Hosted zones**, then **Create hosted zone**.
2. **Domain name:** example.com (the bare domain, without www).
3. **Type:** Public hosted zone.
4. Choose **Create hosted zone**.
5. Open the zone and copy the four values of the **NS** record. You need them in section 3.

If you register the domain inside Route 53, AWS creates this zone for you, so skip these steps.

## 3. Get a domain into Route 53

### Option A: register a new domain in Route 53

1. In the Route 53 console choose **Registered domains**, then **Register domains**.
2. Search for the name you want and pick an available one. The price per year is shown next to each ending (.com, .net, .dev and so on).
3. Choose the registration length and whether it renews automatically.
4. Fill in the contact details. Privacy protection is on by default for most endings, which hides your details from public WHOIS lookups.
5. Review and submit. This charges your AWS account for the first year.
6. Check the registrant email inbox. For a new registration AWS sends a verification email, and AWS can suspend the domain if you don't confirm it, as ICANN requires. Confirm the email soon.
7. Registration usually finishes within minutes to a few hours. Route 53 creates the hosted zone and sets its name servers for you.

### Option B: keep a domain bought elsewhere and use Route 53 for DNS

Use this when the domain is at Namecheap, GoDaddy, a local .bd registrar or any other registrar. The domain stays there; only the DNS moves to Route 53.

1. Write down the records the domain already has at the old DNS provider, especially **MX** and **TXT** records for email. If you skip this, email for the domain can stop working when you switch.
2. Create a public hosted zone for the exact domain name (section 2).
3. Recreate the old records in the new zone (section 4 shows how).
4. Optional but useful: lower the TTL of the old NS records at the old DNS provider a day ahead, if it lets you, so the change spreads faster.
5. Sign in at the registrar and find the name server setting. It is usually called **Nameservers**, **Custom DNS** or **Change name servers**.
6. Replace the existing name servers with the four Route 53 values from the NS record. Most registrars want them without the trailing dot.
7. Save. The change can take from a few minutes up to 48 hours to reach everyone, because resolvers cache the old name servers.
8. Check it with `dig NS example.com +short` (section 11). When the four awsdns names come back, Route 53 is answering for your domain.

Moving the registration itself to Route 53 (a domain transfer) is a separate step and isn't needed to use Route 53 for DNS.

## 4. Record types you will use

| Type | What it does | Example value |
| --- | --- | --- |
| A | Name to an IPv4 address | 13.234.10.20 |
| AAAA | Name to an IPv6 address | 2406:da1a:abcd::10 |
| CNAME | Name to another name. Not allowed on the bare domain (example.com), only on subdomains such as www | www.example.com to example.com |
| Alias (A or AAAA) | Route 53 only. Points a name at an AWS resource (load balancer, CloudFront, S3 website, another record in the zone). Allowed on the bare domain, and lookups to AWS targets are free | dualstack.my-alb-123.ap-south-1.elb.amazonaws.com |
| MX | Where email for the domain goes. The number is the priority; lower is tried first | 10 mail.example.com |
| TXT | Free text, used for SPF email rules and for proving you own the domain | "v=spf1 include:\_spf.example-mail.com ~all" |
| NS and SOA | Created with the zone. Leave them alone |  |

### Create a record (console)

1. Open the hosted zone and choose **Create record**.
2. **Record name:** leave it empty for the bare domain, or type a subdomain such as www or api.
3. **Record type:** pick from the table above.
4. **Alias:** leave off for a normal record; turn it on only for an AWS target (section 6).
5. **Value:** the IP address or name. For several values (for example two MX servers) put one per line.
6. **TTL:** 300 seconds is a good default while you are testing. Raise it (for example 3600) once things are stable.
7. **Routing policy:** Simple routing, unless you need one from section 8.
8. Choose **Create records**. The record is usually live on the Route 53 name servers within 60 seconds.

TXT values go in double quotes. A TXT value longer than 255 characters (some DKIM keys) must be split into several quoted strings on one line.

## 5. Point your domain at an EC2 server with an Elastic IP

A normal public IP changes when you stop and start the instance, which would break your DNS record. Use an **Elastic IP**, which stays the same (study guide, section 7).

1. In EC2, allocate an Elastic IP and associate it with web-public. Note the address, for example 13.234.10.20.
2. In the hosted zone, create an **A** record: name empty (for example.com), value 13.234.10.20, TTL 300, simple routing.
3. Create a second record for www. Either another A record with the same IP, or a CNAME from www to example.com.
4. Make sure the security group of web-public allows inbound **80** (and **443** once you add SSL) from 0.0.0.0/0.
5. Test with `dig +short example.com`, then open http://example.com in a browser.
6. On the server, tell the web server which names it answers to. In Nginx this is the server_name line: see the Nginx setup doc.

You can't use an alias record for a single EC2 instance. Alias works for load balancers and other AWS services, not for instances.

## 6. Point your domain at a load balancer with an alias record

A load balancer has no fixed IP; AWS gives it a DNS name that can resolve to different addresses over time. So you never put its IP in an A record. You use an **alias** record, which follows the load balancer's addresses for you. Building the load balancer itself is covered in the load balancer doc.

1. Create the Application Load Balancer and check it is **Active**.
2. In the hosted zone choose **Create record**.
3. **Record name:** empty for example.com, or www.
4. **Record type:** A.
5. Turn **Alias** on.
6. **Route traffic to:** Alias to Application and Classic Load Balancer, region **Asia Pacific (Mumbai) ap-south-1**, then pick your load balancer from the list.
7. **Evaluate target health:** Yes. Route 53 then stops answering with this load balancer if none of its targets are healthy, which matters when you have a failover record.
8. Choose **Create records**. Repeat for www, and add an **AAAA** alias the same way if your load balancer is dual-stack (IPv4 and IPv6).

Once the domain points at the load balancer, visitors reach the servers through it. The servers' own Elastic IPs are then no longer needed for web traffic.

## 7. Private hosted zone for internal names inside the VPC

A private zone gives friendly names to private IPs, so app-private can be reached as app.lab.internal instead of 10.0.2.15. Only resources inside the attached VPCs can look these names up.

1. First check the VPC settings: in the VPC console select lab-vpc, choose **Actions**, **Edit VPC settings**, and make sure both **Enable DNS resolution** and **Enable DNS hostnames** are ticked. A private zone doesn't work without them.
2. In Route 53 choose **Create hosted zone**.
3. **Domain name:** lab.internal (any name you like; avoid a real public domain you don't own).
4. **Type:** Private hosted zone.
5. **VPCs to associate:** region ap-south-1, VPC lab-vpc. You can add more VPCs later.
6. Create the zone, then add an **A** record: name **app**, value **10.0.2.15** (the private IP of app-private).
7. From web-public, test it: `dig +short app.lab.internal` should print 10.0.2.15. From your laptop the same command returns nothing, which is expected.

Inside a VPC the DNS resolver sits at the VPC network address plus two (10.0.0.2 for 10.0.0.0/16), and also at 169.254.169.253. That resolver is what answers for private zones.

## 8. Routing policies, in brief

The routing policy decides which answer Route 53 gives when a name has more than one possible target.

| Policy | What it does | When to use it |
| --- | --- | --- |
| Simple | One record, one answer (it can list several IPs) | One server or one load balancer. The default |
| Weighted | Splits traffic by weight, for example 90 and 10 | Trying a new version on a small share of users |
| Latency | Answers with the region that is fastest for the visitor | The same app running in two or more regions |
| Failover | A primary and a secondary; the secondary is used only when the primary's health check fails | A backup server or a static "we'll be back" page |
| Geolocation | Answers by the visitor's country or continent | Country-specific content or legal limits |
| Geoproximity | Answers by distance, with a bias you can adjust | Shifting more traffic toward one region |
| Multivalue answer | Returns up to eight healthy IPs at random | Simple spreading across servers without a load balancer |
| IP-based | Answers by the visitor's IP range | Routing known networks, such as an office, differently |

For your lab, Simple routing is enough. A load balancer already spreads traffic across servers inside one region.

## 9. Health checks and failover, in brief

1. In Route 53 choose **Health checks**, then **Create health check**.
2. **What to monitor:** Endpoint. Give the Elastic IP or domain, protocol HTTP or HTTPS, port 80 or 443, and a path such as /health.
3. Keep the defaults to start: request every 30 seconds, unhealthy after 3 failures.
4. Optionally create a CloudWatch alarm and an SNS email so you hear when it fails.
5. For failover: create two records with the same name and **Failover** routing. Mark one **Primary** with this health check, and the other **Secondary** (for example a static page in S3).

Route 53 health checkers connect from the internet. The security group must let them reach that port, and a health check can't test a private IP directly. For a load balancer target, "Evaluate target health" on the alias record (section 6) does this job without a separate health check.

## 10. DNS validation for an SSL certificate (ACM)

AWS Certificate Manager (ACM) gives free public certificates for load balancers and CloudFront. Before issuing one, it asks you to prove you own the domain, and DNS validation through Route 53 is the easiest way. The full SSL setup, including Let's Encrypt on a plain EC2 server, is in the SSL doc.

1. Open **Certificate Manager** in **ap-south-1**, the same region as your load balancer. A certificate for CloudFront must be requested in **us-east-1** instead.
2. Choose **Request**, then **Request a public certificate**.
3. Add the names: example.com and \*.example.com (the wildcard covers www, api and other subdomains).
4. **Validation method:** DNS validation.
5. Request it, open the certificate, and choose **Create records in Route 53**. ACM adds one CNAME record per name to your hosted zone.
6. Wait for the status to change from **Pending validation** to **Issued**, usually a few minutes once the domain's name servers point at Route 53.
7. Leave the validation CNAME records in place. ACM uses them to renew the certificate automatically.

## 11. Test with dig

Install dig if your server doesn't have it:

```bash
sudo dnf install -y bind-utils # Amazon Linux 2023
sudo apt install -y dnsutils # Ubuntu
```

Useful commands:

| Command | What it tells you |
| --- | --- |
| `dig +short example.com` | The IPv4 answer for the bare domain |
| `dig +short www.example.com` | Shows the CNAME target, then the IP |
| `dig NS example.com +short` | Which name servers the internet uses. You want the four awsdns names |
| `dig @ns-1234.awsdns-26.org example.com` | Asks a Route 53 name server directly, so you can check a record before the name server change has spread |
| `dig MX example.com +short` | Mail servers and their priorities |
| `dig TXT example.com +short` | SPF and verification records |
| `dig +trace example.com` | Follows the whole chain from the root servers, useful when the answer looks wrong |
| `dig @8.8.8.8 example.com` | Asks Google's public resolver, to see what most visitors get |

In the full dig output, the number before IN in the ANSWER section is the time left in the cache, in seconds. On Windows, `nslookup example.com` does a similar check. The Route 53 console also has a **Test record** button inside each hosted zone.

## 12. Cost notes

Prices below are AWS list prices at the time of writing and can change; check the Route 53 pricing page before you rely on them.

- **Hosted zone:** $0.50 per zone per month for the first 25 zones. A zone deleted within 12 hours of creating it is not charged, which helps when you are practising.
- **Queries:** $0.40 per million standard queries. Latency and geolocation queries cost a little more. Queries to alias records that point at AWS resources such as a load balancer are free.
- **Health checks:** $0.50 per month for a basic check on an AWS endpoint (the first 50 are free), $0.75 for a non-AWS endpoint, more for HTTPS, string matching or fast intervals.
- **Domain registration:** a yearly fee that depends on the ending; check the price for your ending on the [Route 53 pricing page](https://aws.amazon.com/route53/pricing/). It isn't refunded if you delete the domain.
- **Elastic IP:** every public IPv4 address costs about $0.005 an hour, about $3.65 a month, whether it is attached or not.
- **ACM public certificates:** free when used with a load balancer or CloudFront.

For a small lab with one domain, the Route 53 part is usually under $1 a month plus the domain's yearly fee.

## 13. Clean up

1. Delete the records you created (A, CNAME, MX, TXT, alias, ACM validation). A hosted zone can't be deleted while it still holds records other than NS and SOA.
2. Delete the hosted zone if you won't use it again. If the domain still points at its name servers, the domain stops working.
3. Delete health checks you no longer need; they are billed monthly.
4. Release Elastic IPs you no longer use (study guide, section 15).
5. For a domain registered in Route 53, turn off automatic renewal if you don't want to keep it.

## 14. Common problems

| What you see | Likely cause | Fix |
| --- | --- | --- |
| dig returns nothing or the old IP | The registrar still lists the old name servers, or old answers are still cached | Check dig NS example.com; wait up to the old TTL; query Route 53 directly with dig @ |
| dig works but the site doesn't load | DNS is fine; the server or security group isn't | Check ports 80 and 443 in the security group and that Nginx is running |
| "CNAME not allowed" on example.com | CNAME can't sit on the bare domain | Use an A record, or an alias record for AWS targets |
| Site breaks after stopping and starting the instance | The record points at an auto-assigned public IP that changed | Use an Elastic IP |
| Private name doesn't resolve from inside the VPC | DNS resolution or DNS hostnames is off, or the zone isn't attached to this VPC | Edit VPC settings (section 7) and check the zone's VPC list |
| ACM certificate stays at Pending validation | Validation CNAME missing, or the domain doesn't use the Route 53 name servers yet | Create the records from ACM again and check dig NS |
| Email stopped after moving DNS | MX and TXT records weren't copied to Route 53 | Recreate them from the old DNS provider's list |

## Related docs

- **Nginx setup:** setting server_name for your domain on a public or private server.
- **SSL certificate setup:** ACM on a load balancer, or Let's Encrypt on EC2.
- **Load balancer setup:** building the Application Load Balancer and target groups.
- **Session Manager setup:** reaching the private server with no open ports.
- **Linux commands for AWS servers:** everyday commands, including the network checks used here.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/route-53-domain/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/route-53-domain/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: AWS Session Manager: zero-trust access to EC2](02-session-manager.md) · [Phase index](README.md) · [Next: SSL certificate setup →](04-ssl-certificates.md)

<!-- /github-only -->
