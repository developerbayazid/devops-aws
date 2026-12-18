<!-- github-only -->

[Home](../../README.md) / [Phase 2: Run a website on EC2](README.md) / SSL certificate setup

[← Previous: Route 53 setup guide](03-route-53.md) · [Phase index](README.md) · [Next: Application Load Balancer setup →](05-load-balancer.md)

<!-- /github-only -->

# SSL certificate setup

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/ssl-certificates/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/ssl-certificates/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 4 of 6** in Phase 2: Run a website on EC2\
> **Know first:** Route 53, because the certificate needs your domain to point at the site.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Which method to pick](#which-method-to-pick)
- [Before you start](#before-you-start)
- [Method A: Let's Encrypt with Certbot on EC2 and Nginx](#method-a-lets-encrypt-with-certbot-on-ec2-and-nginx)
  - [Step 1: Open ports 80 and 443 in the security group](#step-1-open-ports-80-and-443-in-the-security-group)
  - [Step 2: Give Nginx a server block with your domain name](#step-2-give-nginx-a-server-block-with-your-domain-name)
  - [Step 3: Install Certbot](#step-3-install-certbot)
  - [Step 4: Get the certificate and let Certbot set up Nginx](#step-4-get-the-certificate-and-let-certbot-set-up-nginx)
  - [Step 5: Check that automatic renewal works](#step-5-check-that-automatic-renewal-works)
  - [Step 6: Test the result](#step-6-test-the-result)
  - [Wildcard certificates with Route 53 (optional)](#wildcard-certificates-with-route-53-optional)
  - [What about the private server?](#what-about-the-private-server)
- [Method B: ACM certificate on a load balancer or CloudFront](#method-b-acm-certificate-on-a-load-balancer-or-cloudfront)
  - [Step 1: Request the certificate in the right region](#step-1-request-the-certificate-in-the-right-region)
  - [Step 2: Prove you own the domain](#step-2-prove-you-own-the-domain)
  - [Step 3: Attach the certificate to the load balancer](#step-3-attach-the-certificate-to-the-load-balancer)
  - [Step 4: Point the domain at the load balancer](#step-4-point-the-domain-at-the-load-balancer)
  - [How renewal works with ACM](#how-renewal-works-with-acm)
  - [The CloudFront version, in short](#the-cloudfront-version-in-short)
- [Method C: ACM exportable certificate on EC2](#method-c-acm-exportable-certificate-on-ec2)
- [Common errors and fixes](#common-errors-and-fixes)
- [Quick reference](#quick-reference)
- [Related guides](#related-guides)

<!-- /github-only -->

This guide puts HTTPS on a website you run on AWS. It covers the three ways to get a certificate onto the site, which one to pick, the exact steps for each, how renewal works, and how to test and fix the usual errors. It builds on your AWS networking and EC2 lab: the public server **web-public** (Ubuntu 24.04) in **public-subnet-1a**, its security group **public-web-sg**, and the instance role **EC2-SSM-Role**.

Facts about prices, certificate lifetimes and dates were checked on the AWS and Let's Encrypt websites on 15 December 2026.

## Which method to pick

| Method | Where the certificate lives | Cost | Renewal | Use it when |
| --- | --- | --- | --- | --- |
| A. Let's Encrypt with Certbot | On the EC2 server, read by Nginx | Free | Automatic, by a timer on the server | One server with a public IP, such as your lab's web-public |
| B. AWS Certificate Manager (ACM) on a load balancer or CloudFront | Inside AWS; the load balancer or CloudFront handles HTTPS | Free for public certificates | Fully automatic by AWS | Production, more than one server, or servers in a private subnet |
| C. ACM exportable certificate | Exported from ACM and copied onto the server | No additional charge for the certificate | AWS renews it, but you copy each new one onto the server | You want an AWS-issued certificate on EC2 without a load balancer |

**Recommendation:** use Method A to learn on your single public server. Use Method B for anything real that sits behind a load balancer. Method C is useful to know, but A is simpler on one server because Certbot renews and reloads Nginx by itself.

**Why a normal ACM certificate can't be installed on EC2:** for a standard ACM certificate, AWS keeps the private key and never gives it to you. Only AWS services such as Elastic Load Balancing, CloudFront and API Gateway can use it. That is why Method B puts the certificate on the load balancer, which then talks to your servers. Method C is the exception: it is a separate kind of ACM certificate whose key you are allowed to export.

## Before you start

1. **A domain name you control**, for example example.com. A certificate can't be issued for a bare IP address or for the ec2-...amazonaws.com name.
2. **An Elastic IP on web-public**, so its public IP doesn't change when you stop and start it. See section 7 of your study guide.
3. **DNS records pointing at the server**: an A record for example.com and one for www.example.com pointing to the Elastic IP. The Route 53 guide covers this.
4. **Nginx installed and answering on port 80**, with a server block for your domain. The Nginx guide covers this.
5. **A shell on the server**, by SSH or Session Manager.

Check that DNS already points at the server before you request a certificate. Run this from your laptop and compare the answer with the Elastic IP:

```bash
dig +short example.com
dig +short www.example.com
```

## Method A: Let's Encrypt with Certbot on EC2 and Nginx

Certbot asks Let's Encrypt for a certificate, proves you control the domain by answering a request on port 80, saves the certificate on the server, edits your Nginx config to use it, and installs a timer that renews it.

### Step 1: Open ports 80 and 443 in the security group

1. Open the **EC2** console, then **Security Groups**, and select **public-web-sg**.
2. Choose **Inbound rules**, then **Edit inbound rules**.
3. Make sure there is a rule for **HTTP**, port 80, source 0.0.0.0/0. Let's Encrypt checks your domain over port 80, so it must stay open even after HTTPS works.
4. Add a rule for **HTTPS**, port 443, source 0.0.0.0/0, if it isn't there.
5. Choose **Save rules**.

If the server runs the ufw firewall, open the ports there too:

```bash
sudo ufw allow 'Nginx Full'
sudo ufw status
```

### Step 2: Give Nginx a server block with your domain name

Certbot finds the right server block by its server_name. Create /etc/nginx/sites-available/example.com:

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name example.com www.example.com;

    root /var/www/html;
    index index.html;

    location / {
        try_files $uri $uri/ =404;
    }
}
```

Turn it on, test the config and reload Nginx:

```bash
sudo ln -s /etc/nginx/sites-available/example.com /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
curl -I http://example.com
```

The last command should return HTTP/1.1 200 OK. If it doesn't, fix that first; Certbot will fail for the same reason. The Nginx guide has more on server blocks and reverse proxy setups.

### Step 3: Install Certbot

**Ubuntu (recommended way, by snap):**

```bash
sudo apt remove -y certbot          # only if an old apt version is installed
sudo snap install --classic certbot
sudo ln -s /snap/bin/certbot /usr/local/bin/certbot
certbot --version
```

On Ubuntu you can also use sudo apt install -y certbot python3-certbot-nginx. It works, but the version is older than the snap.

**Amazon Linux 2023 (no snap, so use pip in its own environment):**

```bash
sudo dnf install -y python3 augeas-libs
sudo python3 -m venv /opt/certbot/
sudo /opt/certbot/bin/pip install --upgrade pip
sudo /opt/certbot/bin/pip install certbot certbot-nginx
sudo ln -s /opt/certbot/bin/certbot /usr/bin/certbot
```

### Step 4: Get the certificate and let Certbot set up Nginx

```bash
sudo certbot --nginx -d example.com -d www.example.com
```

On the first run Certbot asks for an email address and asks you to accept the Let's Encrypt terms. If it asks whether to redirect HTTP to HTTPS, choose redirect. You can also add --redirect to the command.

When it finishes, it prints where it saved the files:

- /etc/letsencrypt/live/example.com/fullchain.pem: your certificate plus the chain. Nginx's ssl_certificate points here.
- /etc/letsencrypt/live/example.com/privkey.pem: the private key. Nginx's ssl_certificate_key points here. Never copy it anywhere public.

Look at your server block again and you will see lines marked # managed by Certbot: a listen 443 ssl block using those two files, and a port 80 block that redirects to HTTPS.

**While you are practising**, add --staging to get a test certificate. Browsers won't trust it, but it doesn't count against Let's Encrypt's limits (for example, 5 identical certificates per week).

**If you'd rather edit Nginx yourself**, get only the certificate with sudo certbot certonly --nginx -d example.com -d www.example.com, then add the listen 443 ssl, ssl_certificate and ssl_certificate_key lines by hand.

### Step 5: Check that automatic renewal works

Let's Encrypt certificates are short-lived, and they are getting shorter: 90 days today, 64 days from 10 February 2027, and 45 days from 16 February 2028. Check that the renewal timer works, because an expired certificate shows a browser warning.

**Ubuntu (snap):** the snap installs a timer for you. Check it and do a test run:

```bash
systemctl list-timers | grep certbot
sudo certbot renew --dry-run
sudo certbot certificates          # lists each certificate and its expiry date
```

**Amazon Linux 2023 (pip):** pip installs no timer, so add a cron job that tries twice a day. Amazon Linux 2023 doesn't include cron, so install it first:

```bash
sudo dnf install -y cronie
sudo systemctl enable --now crond
echo "0 0,12 * * * root /opt/certbot/bin/python -c 'import random; import time; time.sleep(random.random() * 3600)' && certbot renew -q" | sudo tee -a /etc/crontab > /dev/null
sudo certbot renew --dry-run
```

Certbot only renews a certificate when it is close to expiry, so running it twice a day is safe. With --nginx, Certbot reloads Nginx after a renewal. If you used certonly, add a hook so Nginx picks up the new files:

```bash
sudo certbot renew --deploy-hook "systemctl reload nginx" --dry-run
```

### Step 6: Test the result

```bash
curl -I http://example.com        # expect 301 to https://
curl -I https://example.com       # expect 200

# who issued the certificate and when it expires
openssl s_client -connect example.com:443 -servername example.com </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates
```

Then open https://example.com in a browser and check the padlock. For a full report, run your domain through the SSL Labs server test (ssllabs.com/ssltest).

### Wildcard certificates with Route 53 (optional)

A wildcard such as \*.example.com can't be checked over port 80. Let's Encrypt checks it with a DNS record instead (the DNS-01 challenge), and Certbot can create that record in Route 53 for you.

1. Give the instance role **EC2-SSM-Role** permission to change your hosted zone: route53:ListHostedZones and route53:GetChange on all resources, and route53:ChangeResourceRecordSets on your hosted zone only.
2. Install the Route 53 plugin and request the certificate:

```bash
sudo snap set certbot trust-plugin-with-root=ok
sudo snap install certbot-dns-route53
sudo certbot certonly --dns-route53 -d example.com -d '*.example.com'
```

This also works for a server that isn't reachable from the internet, because Let's Encrypt never connects to the server.

### What about the private server?

**app-private** has no public IP, so Let's Encrypt can't reach it over port 80. Usual choices:

- Handle HTTPS on **web-public** and let its Nginx forward plain HTTP to **app-private** on port 8080 inside the VPC (a reverse proxy).
- Put an internet-facing load balancer with an ACM certificate in front of it (Method B).
- Use the DNS-01 challenge above if the private server itself must serve HTTPS.

## Method B: ACM certificate on a load balancer or CloudFront

Here the Application Load Balancer (ALB) or CloudFront handles HTTPS. Your EC2 servers can stay on plain HTTP port 80 inside the VPC, and AWS renews the certificate for you.

### Step 1: Request the certificate in the right region

- **For an ALB:** request it in the same region as the ALB, for example Asia Pacific (Mumbai) ap-south-1 if your lab is there.
- **For CloudFront:** request it in US East (N. Virginia) us-east-1, whatever region your servers are in. CloudFront only sees certificates there.
1. Open **AWS Certificate Manager** and check the region in the top right.
2. Choose **Request a certificate**, then **Request a public certificate**, then **Next**.
3. Under **Fully qualified domain name**, enter example.com. Choose **Add another name to this certificate** and enter www.example.com (or \*.example.com to cover every subdomain).
4. Leave the export option turned off. That is only for Method C.
5. **Validation method:** DNS validation.
6. **Key algorithm:** RSA 2048 works with every client. ECDSA P-256 is faster and works with all modern browsers.
7. Choose **Request**. The status shows **Pending validation**.

The same request from the AWS CLI:

```bash
aws acm request-certificate \
  --domain-name example.com \
  --subject-alternative-names www.example.com \
  --validation-method DNS \
  --key-algorithm RSA_2048 \
  --region ap-south-1
```

### Step 2: Prove you own the domain

1. Open the certificate. Under **Domains**, ACM shows one CNAME record for each name.
2. If the domain is in Route 53, choose **Create records in Route 53**, select the domains and choose **Create records**.
3. If your DNS is elsewhere (for example at your domain registrar), add each CNAME there by hand, copying the name and value exactly.
4. Wait until the status is **Issued**. This usually takes a few minutes, sometimes up to 30.

Leave the validation CNAME records in place for good. ACM uses them to renew the certificate automatically.

### Step 3: Attach the certificate to the load balancer

The load balancer guide covers creating the ALB and its target group. For HTTPS you need these parts:

1. **ALB security group:** inbound HTTP 80 and HTTPS 443 from 0.0.0.0/0.
2. **Server security group:** inbound HTTP 80 from the ALB's security group only. The servers no longer need to be open to the internet.
3. In **EC2**, **Load Balancers**, select your ALB, open **Listeners and rules**, and choose **Add listener**.
4. **Protocol:** HTTPS, **Port:** 443, **Default action:** forward to your target group.
5. **Default SSL/TLS server certificate:** From ACM, then pick your certificate.
6. **Security policy:** keep the recommended default.
7. Choose **Add**.
8. Edit the existing **HTTP:80** listener and change its default action to **Redirect to URL**, protocol HTTPS, port 443, status code **301**. Everyone who types http:// is sent to https://.

### Step 4: Point the domain at the load balancer

In Route 53, create an **A record** for example.com (and www) with **Alias** turned on, pointing to your ALB. The Route 53 guide covers alias records. Then test with curl -I https://example.com and the browser, as in Method A step 6.

### How renewal works with ACM

- ACM public certificates are free and valid for 198 days.
- ACM renews them automatically well before they expire and puts the new one on the ALB or CloudFront for you.
- Renewal only works while the validation CNAME is still in DNS and the certificate is attached to something.

### The CloudFront version, in short

1. Request the certificate in us-east-1 and validate it as above.
2. In your CloudFront distribution, under **Settings**, add example.com and www.example.com as **Alternate domain names**, and pick your certificate under **Custom SSL certificate**.
3. Under the default behaviour, set **Viewer protocol policy** to **Redirect HTTP to HTTPS**.
4. Point your Route 53 alias records at the distribution.

## Method C: ACM exportable certificate on EC2

Since June 2025, ACM can issue public certificates whose private key you may export and install on any server, including EC2. AWS's pricing page lists these at no additional charge. Only certificates requested with export turned on can be exported; older ACM certificates can't.

**Step 1:** Request a public certificate as in Method B, but turn on the export option, and validate it by DNS. In the CLI, check `aws acm request-certificate help` for the export option on your CLI version.

**Step 2:** Export it. In the console, select the certificate, then **More actions**, then **Export**, and set a passphrase. From the CLI, keep the passphrase in a file so it doesn't land in your shell history:

```bash
aws acm export-certificate \
  --certificate-arn arn:aws:acm:ap-south-1:111122223333:certificate/your-cert-id \
  --passphrase fileb://passphrase.txt \
  --region ap-south-1 > export.json

jq -r '.Certificate, .CertificateChain' export.json > fullchain.pem
jq -r '.PrivateKey' export.json > encrypted.key
```

**Step 3:** Remove the passphrase from the key (Nginx would otherwise ask for it at every start), and lock the files down:

```bash
sudo mkdir -p /etc/nginx/ssl
openssl pkey -in encrypted.key -out server.key      # asks for the passphrase
sudo mv fullchain.pem server.key /etc/nginx/ssl/
sudo chmod 600 /etc/nginx/ssl/server.key
rm encrypted.key export.json
```

**Step 4:** Point Nginx at the files in a 443 server block, then run sudo nginx -t and sudo systemctl reload nginx:

```nginx
server {
    listen 443 ssl;
    server_name example.com www.example.com;
    ssl_certificate     /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/server.key;
    root /var/www/html;
}
```

**The catch is renewal.** ACM renews the certificate before it expires and sends an Amazon EventBridge event, but it can't put the new one on your server. You have to export it again and repeat steps 2 to 4, ideally with a script that runs on that event. This is why Method A is usually simpler on a single server.

ACM also supports ACME, which lets Certbot request certificates from Amazon instead of Let's Encrypt. It needs an administrator to set up the endpoint first, so it is more for teams than for a single lab server. ACME certificates are valid for 45 days and are not covered by ACM managed renewal, and AWS says ACM ACME rejects ECDSA P-256 certificate requests from 6 January 2027 ([ACM ACME](https://docs.aws.amazon.com/acm/latest/userguide/acm-acme.html)).

## Common errors and fixes

| What you see | Likely cause | Fix |
| --- | --- | --- |
| Certbot: "Timeout during connect (likely firewall problem)" | Port 80 isn't reachable from the internet | Open port 80 in public-web-sg, check the subnet's network ACL and ufw, and check Nginx is running |
| Certbot: "DNS problem: NXDOMAIN" | The A record doesn't exist yet or hasn't spread | Create the record, wait, and check with dig +short example.com |
| Certbot: "unauthorized" or "Invalid response ... 404" | DNS points to another IP, or Nginx served the request from another server block | Use an Elastic IP, update the A record, and check server_name matches the domain exactly |
| Certbot: "too many certificates already issued" | You hit a Let's Encrypt rate limit while testing | Wait for the limit to reset (shown in the message), and use --staging or --dry-run while practising |
| Certbot: "CAA record ... prevents issuance" | The domain has a CAA record that doesn't allow this certificate authority | Add a CAA record allowing letsencrypt.org (Method A) or amazon.com (ACM) |
| Browser times out on https:// but http:// works | Port 443 isn't open | Add the HTTPS 443 rule to the security group |
| Browser: NET::ERR_CERT_COMMON_NAME_INVALID | The certificate doesn't include the name you typed, often www | Request it again with every name, for example -d example.com -d www.example.com |
| nginx -t: "cannot load certificate" or "no such file" | Wrong path, or the files can't be read | Check the paths with sudo ls -l, and use fullchain.pem, not cert.pem |
| Site worked, then the certificate expired | The renewal timer or cron job isn't running | Check systemctl list-timers, run sudo certbot renew --dry-run and read the error |
| ACM stays on "Pending validation" | The validation CNAME is missing or was copied wrong | Compare it with ACM's value; at some registrars, leave out your domain from the end of the name because they add it |
| The certificate isn't in the ALB or CloudFront list | Wrong region, or it isn't Issued yet | ALB: same region as the ALB. CloudFront: us-east-1 |
| ALB returns 502 or 503 after you add HTTPS | The targets are unhealthy or the server security group blocks the ALB | Check the target group health and allow port 80 from the ALB's security group |
| Endless redirect behind the ALB | The app redirects to HTTPS, but the ALB talks to it over HTTP | Let the ALB do the redirect, and have the app read the X-Forwarded-Proto header |
| Padlock shows a warning about insecure content | The page loads images or scripts over http:// | Change those links to https:// |

## Quick reference

```bash
sudo certbot --nginx -d example.com -d www.example.com   # get and install
sudo certbot certificates                                 # list certs and expiry dates
sudo certbot renew --dry-run                              # test renewal
systemctl list-timers | grep certbot                      # is the renewal timer there?
sudo nginx -t && sudo systemctl reload nginx              # check and apply Nginx config
aws acm list-certificates --region ap-south-1             # ACM certificates in a region
aws acm describe-certificate --certificate-arn ARN        # status and validation records
```

## Related guides

- **Nginx setup on public and private servers:** server blocks and reverse proxy.
- **Route 53 setup:** hosted zones, A records and alias records.
- **Load balancer setup:** ALB, target groups and health checks.
- **Session Manager setup:** a shell on servers without opening SSH.
- **Linux commands for AWS servers:** everyday commands used above.
- **AWS networking and EC2 study guide:** VPC, subnets, security groups and the lab servers.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/ssl-certificates/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/ssl-certificates/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Route 53 setup guide](03-route-53.md) · [Phase index](README.md) · [Next: Application Load Balancer setup →](05-load-balancer.md)

<!-- /github-only -->
