<!-- github-only -->

[Home](../../README.md) / [Phase 2: Run a website on EC2](README.md) / Nginx on public and private servers

[← Previous: Bash scripting and Git](../01-foundations/03-bash-scripting-and-git.md) · [Phase index](README.md) · [Next: AWS Session Manager: zero-trust access to EC2 →](02-session-manager.md)

<!-- /github-only -->

# Nginx on public and private servers

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/nginx-public-private/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/nginx-public-private/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 1 of 6** in Phase 2: Run a website on EC2\
> **Know first:** Linux commands and the lab from the study guide.\
> **Cost warning:** this lab has resources that bill by the hour. Do the clean-up the same day.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. The two setups at a glance](#1-the-two-setups-at-a-glance)
  - [2. Before you start](#2-before-you-start)
- [Part A: Nginx on a public server](#part-a-nginx-on-a-public-server)
  - [Step 1. Open the right ports in the security group](#step-1-open-the-right-ports-in-the-security-group)
  - [Step 2. Connect to the server](#step-2-connect-to-the-server)
  - [Step 3. Install Nginx](#step-3-install-nginx)
  - [Step 4. Check that it runs](#step-4-check-that-it-runs)
  - [Step 5. Test from your laptop](#step-5-test-from-your-laptop)
  - [Step 6. Serve your own static site with a server block](#step-6-serve-your-own-static-site-with-a-server-block)
  - [Step 7. Use Nginx as a reverse proxy for an app on the same server](#step-7-use-nginx-as-a-reverse-proxy-for-an-app-on-the-same-server)
  - [Step 8. Example: a Laravel app with PHP-FPM](#step-8-example-a-laravel-app-with-php-fpm)
- [Part B: Nginx on a private server](#part-b-nginx-on-a-private-server)
  - [Step 1. Connect to the private server](#step-1-connect-to-the-private-server)
  - [Step 2. Check the outbound path through the NAT gateway](#step-2-check-the-outbound-path-through-the-nat-gateway)
  - [Step 3. Install Nginx](#step-3-install-nginx-1)
  - [Step 4. Allow traffic from the public side only](#step-4-allow-traffic-from-the-public-side-only)
  - [Step 5, option 1. Reverse proxy from the public Nginx](#step-5-option-1-reverse-proxy-from-the-public-nginx)
  - [Step 5, option 2. Application Load Balancer in front](#step-5-option-2-application-load-balancer-in-front)
  - [Step 6. Test the whole path](#step-6-test-the-whole-path)
- [Part C: Hardening, testing and troubleshooting](#part-c-hardening-testing-and-troubleshooting)
  - [7. Small settings worth adding](#7-small-settings-worth-adding)
  - [8. Troubleshooting](#8-troubleshooting)
  - [9. Related guides](#9-related-guides)
  - [10. Quick reference](#10-quick-reference)

<!-- /github-only -->

This guide sets up Nginx step by step on two kinds of EC2 server: one in a public subnet that the internet can reach, and one in a private subnet that the internet cannot reach. It uses the same names as the AWS lab in your study guide, so you can follow it on the lab you already built.

- **Region:** ap-south-1 (Mumbai)
- **VPC:** lab-vpc, 10.0.0.0/16
- **Public server:** web-public in public-subnet-1a (10.0.1.0/24), security group public-web-sg
- **Private server:** app-private in private-subnet-1a (10.0.2.0/24), private IP 10.0.2.15 in the examples, security group private-app-sg
- **Outbound path for the private subnet:** NAT gateway lab-nat in the public subnet

Replace these with your own values wherever they differ. Commands are given for Ubuntu 24.04 and Amazon Linux 2023.

### 1. The two setups at a glance

|  | Public server (web-public) | Private server (app-private) |
| --- | --- | --- |
| **Public IP** | Yes (auto-assigned or Elastic IP) | No |
| **How it installs packages** | Through the internet gateway | Through the NAT gateway (outbound only) |
| **Who can open the website** | Anyone, on ports 80 and 443 | Only something inside the VPC: a public Nginx or a load balancer |
| **How you log in** | SSH with your key, or Session Manager | Session Manager, or SSH through the public server (bastion) |
| **Typical job** | Web server or reverse proxy facing the internet | App server (Laravel, Node.js, Next.js) behind a proxy or load balancer |

The usual real-world layout combines both: the internet reaches only the public side (Nginx or a load balancer), and that forwards requests to the app on the private server.

### 2. Before you start

Check that these parts of the lab exist. If one is missing, build it first from the study guide.

1. lab-vpc with an internet gateway attached.
2. Public route table: 0.0.0.0/0 to the internet gateway, associated with public-subnet-1a.
3. Private route table: 0.0.0.0/0 to the NAT gateway, associated with private-subnet-1a.
4. Both EC2 instances running, with the EC2-SSM-Role instance profile attached (needed for Session Manager).
5. Your key pair (lab-key) if you plan to use SSH.

## Part A: Nginx on a public server

### Step 1. Open the right ports in the security group

In the EC2 console, open Security Groups, select public-web-sg, choose Edit inbound rules, and make sure these rules exist:

| Type | Port | Source | Why |
| --- | --- | --- | --- |
| HTTP | 80 | 0.0.0.0/0 | Anyone can load the site |
| HTTPS | 443 | 0.0.0.0/0 | Needed once you add a certificate |
| SSH | 22 | My IP only | Only you can SSH in (skip it if you use Session Manager) |

Leave the outbound rule as the default "All traffic". Security groups are stateful, so replies to allowed requests go out automatically.

### Step 2. Connect to the server

With SSH from your laptop (Ubuntu login user is ubuntu, Amazon Linux is ec2-user):

```bash
ssh -i ~/.ssh/lab-key.pem ubuntu@<PUBLIC_IP>
```

Or open a browser shell: EC2 console, select web-public, Connect, Session Manager tab, Connect. The separate Session Manager guide covers this in detail.

### Step 3. Install Nginx

**Ubuntu 24.04 / 22.04:**

```bash
sudo apt update
sudo apt install -y nginx
sudo systemctl enable --now nginx
```

**Amazon Linux 2023:**

```bash
sudo dnf install -y nginx
sudo systemctl enable --now nginx
```

enable --now starts Nginx immediately and again at every boot.

### Step 4. Check that it runs

```bash
systemctl status nginx --no-pager   # should say active (running)
sudo ss -tlnp | grep nginx          # should show it listening on :80
curl -I http://localhost            # should return HTTP/1.1 200 OK
nginx -v                            # prints the installed version
```

Where things live:

|  | Ubuntu | Amazon Linux 2023 |
| --- | --- | --- |
| **Main config** | /etc/nginx/nginx.conf | /etc/nginx/nginx.conf |
| **Your site configs** | /etc/nginx/sites-available/, enabled by a link in /etc/nginx/sites-enabled/ | /etc/nginx/conf.d/\*.conf |
| **Default web root** | /var/www/html/ | /usr/share/nginx/html/ |
| **Logs** | /var/log/nginx/access.log and error.log | /var/log/nginx/access.log and error.log |
| **Nginx runs as user** | www-data | nginx |

### Step 5. Test from your laptop

```bash
curl -I http://<PUBLIC_IP>
```

Or open http://\<PUBLIC_IP\> in a browser. You should see the "Welcome to nginx" page. Use http, not https, until you install a certificate. If it times out, go to section 8.

Attach an Elastic IP to the server if you want the address to stay the same after a stop and start.

### Step 6. Serve your own static site with a server block

A server block is Nginx's name for one website's settings. Keep each site in its own file and folder.

**6.1 Make the site folder and a test page:**

```bash
sudo mkdir -p /var/www/mysite
echo '<h1>Hello from web-public</h1>' | sudo tee /var/www/mysite/index.html
sudo chown -R www-data:www-data /var/www/mysite    # on Amazon Linux use nginx:nginx
```

**6.2 Write the server block.** On Ubuntu create /etc/nginx/sites-available/mysite. On Amazon Linux create /etc/nginx/conf.d/mysite.conf. The content is the same:

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name _;              # any name; later use your domain, e.g. app.example.com

    root /var/www/mysite;
    index index.html;

    location / {
        try_files $uri $uri/ =404;
    }

    access_log /var/log/nginx/mysite.access.log;
    error_log  /var/log/nginx/mysite.error.log;
}
```

Edit the file with nano, for example: sudo nano /etc/nginx/sites-available/mysite

**6.3 Turn it on.**

Ubuntu: link the site into sites-enabled and remove the default site, so yours answers requests by IP:

```bash
sudo ln -s /etc/nginx/sites-available/mysite /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

Amazon Linux: files in conf.d are loaded automatically, before the built-in server block in nginx.conf, so yours answers first:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

Always run sudo nginx -t before a reload. It checks the syntax, and a reload with a broken file is refused while the old config keeps running.

**6.4 Test again** from your laptop with curl http://\<PUBLIC_IP\>. You should see "Hello from web-public".

### Step 7. Use Nginx as a reverse proxy for an app on the same server

A reverse proxy receives the visitor's request on port 80 and passes it to an app listening on another port, such as a Node.js or Next.js app on port 3000. The app's own port stays closed in the security group.

Replace the location block in your server block with:

```nginx
location / {
    proxy_pass http://127.0.0.1:3000;
    proxy_http_version 1.1;
    proxy_set_header Host              $host;
    proxy_set_header X-Real-IP         $remote_addr;
    proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;

    # needed for WebSockets (Next.js dev, Socket.IO, Laravel Reverb)
    proxy_set_header Upgrade    $http_upgrade;
    proxy_set_header Connection "upgrade";
}
```

Remove the root and index lines from that block if the app serves everything. Then run sudo nginx -t and sudo systemctl reload nginx. Keep the app running with a process manager such as pm2 or a systemd service, so it survives a reboot.

### Step 8. Example: a Laravel app with PHP-FPM

Laravel is served by PHP-FPM, not by a port. Install PHP-FPM (Ubuntu 24.04 ships PHP 8.3):

```bash
sudo apt install -y php8.3-fpm php8.3-mbstring php8.3-xml php8.3-curl php8.3-mysql php8.3-zip
sudo systemctl enable --now php8.3-fpm
```

Server block for an app in /var/www/myapp (the root points at Laravel's public folder):

```nginx
server {
    listen 80;
    server_name _;
    root /var/www/myapp/public;
    index index.php;
    charset utf-8;

    location / {
        try_files $uri $uri/ /index.php?$query_string;
    }

    location = /favicon.ico { access_log off; log_not_found off; }
    location = /robots.txt  { access_log off; log_not_found off; }

    error_page 404 /index.php;

    location ~ ^/index\.php(/|$) {
        fastcgi_pass unix:/run/php/php8.3-fpm.sock;
        fastcgi_param SCRIPT_FILENAME $realpath_root$fastcgi_script_name;
        include fastcgi_params;
        fastcgi_hide_header X-Powered-By;
    }

    location ~ /\.(?!well-known).* {
        deny all;
    }
}
```

Give the web server write access to storage and the cache folder:

```bash
sudo chown -R www-data:www-data /var/www/myapp/storage /var/www/myapp/bootstrap/cache
```

On Amazon Linux the socket is /run/php-fpm/www.sock and the user is nginx (or apache, depending on the php-fpm pool settings in /etc/php-fpm.d/www.conf).

## Part B: Nginx on a private server

A server in private-subnet-1a has no public IP and no route in from the internet. That is the point: only things you choose inside the VPC can reach it. Three questions decide the setup:

- **How does it download Nginx?** Outbound through the NAT gateway.
- **How do visitors reach it?** Through a reverse proxy on the public server, or through a load balancer.
- **How do you log in to it?** With Session Manager, or with SSH through the public server.

### Step 1. Connect to the private server

**Session Manager (recommended):** no port 22 and no keys. EC2 console, select app-private, Connect, Session Manager, Connect. Or from your laptop:

```bash
aws ssm start-session --target <INSTANCE_ID>
```

**SSH through the public server (ProxyJump):** needs SSH port 22 open on private-app-sg from public-web-sg.

```bash
ssh -i ~/.ssh/lab-key.pem -J ubuntu@<PUBLIC_IP> ubuntu@10.0.2.15
```

The separate Session Manager guide covers setup and troubleshooting for the first option.

### Step 2. Check the outbound path through the NAT gateway

On app-private, check that it can reach the internet before you install anything:

```bash
curl -I https://archive.ubuntu.com     # Ubuntu
curl -I https://aws.amazon.com          # works on either
```

Any HTTP response means the NAT path works. If it hangs, check that the private route table has 0.0.0.0/0 to the NAT gateway, that the NAT gateway is in the public subnet and is Available, and that the security group's outbound rule allows all traffic.

### Step 3. Install Nginx

The commands are the same as on the public server (Part A, Step 3). The download goes out through the NAT gateway.

```bash
sudo apt update && sudo apt install -y nginx    # Ubuntu
sudo dnf install -y nginx                         # Amazon Linux 2023
sudo systemctl enable --now nginx
curl -I http://localhost
```

Set up your site or app here exactly as in Part A, Steps 6 to 8. If your app listens on its own port (for example 8080), Nginx on this server is optional: the public proxy can talk to the app directly.

### Step 4. Allow traffic from the public side only

Edit the inbound rules of private-app-sg. Use a security group as the source, never 0.0.0.0/0:

| Type | Port | Source | When |
| --- | --- | --- | --- |
| HTTP | 80 | public-web-sg | The public Nginx proxies to Nginx on this server |
| Custom TCP | 8080 (your app port) | public-web-sg | The public Nginx proxies straight to the app |
| HTTP | 80 | The load balancer's security group | You use a load balancer instead (option 2 below) |
| SSH | 22 | public-web-sg | Only if you use ProxyJump; not needed with Session Manager |

A security group as the source means "any instance that has that security group", so the rule keeps working when IP addresses change.

### Step 5, option 1. Reverse proxy from the public Nginx

On web-public, create a server block that forwards visitors to app-private. On Ubuntu use /etc/nginx/sites-available/app-proxy (and link it into sites-enabled), on Amazon Linux use /etc/nginx/conf.d/app-proxy.conf:

```nginx
upstream app_private {
    server 10.0.2.15:80;        # or 10.0.2.15:8080 to reach the app directly
    keepalive 16;
}

server {
    listen 80;
    listen [::]:80;
    server_name _;

    location / {
        proxy_pass http://app_private;
        proxy_http_version 1.1;
        proxy_set_header Connection        "";
        proxy_set_header Host              $host;
        proxy_set_header X-Real-IP         $remote_addr;
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        proxy_connect_timeout 5s;
        proxy_read_timeout    60s;
    }
}
```

Test the file and reload Nginx:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

To spread traffic over two private servers, add a second server line inside the upstream block, for example server 10.0.2.16:80; Nginx then sends requests to each in turn.

If the private server's Nginx should log the visitor's real IP instead of web-public's IP, add these lines to its server block:

```
set_real_ip_from 10.0.0.0/16;
real_ip_header   X-Forwarded-For;
```

### Step 5, option 2. Application Load Balancer in front

In production the internet-facing job is usually done by an Application Load Balancer (ALB) placed in public subnets, with the app servers in private subnets. The ALB handles HTTPS certificates, health checks and spreading traffic, and no server needs a public IP. The outline:

1. Create a target group (HTTP, port 80) and register app-private in it.
2. Create an internet-facing ALB in two public subnets in different Availability Zones (an ALB needs at least two), with its own security group allowing 80 and 443 from 0.0.0.0/0.
3. Allow port 80 on private-app-sg from the ALB's security group (Step 4).
4. Give Nginx on app-private a simple health check path, for example:

```nginx
location = /health {
    access_log off;
    return 200 "ok\n";
}
```

The separate load balancer guide covers the full ALB setup step by step.

### Step 6. Test the whole path

1. On app-private: curl -I http://localhost (Nginx or the app answers).
2. On web-public: curl -I http://10.0.2.15 (the security group lets the public server in).
3. From your laptop: curl -I http://\<PUBLIC_IP\> or the ALB's DNS name (the full path works).
4. From your laptop, directly: curl -I http://10.0.2.15 should fail. That proves the server is private.

To view the private server's site from your laptop without opening any port, forward it with Session Manager, then open http://localhost:8080:

```bash
aws ssm start-session --target <INSTANCE_ID> \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["80"],"localPortNumber":["8080"]}'
```

## Part C: Hardening, testing and troubleshooting

### 7. Small settings worth adding

Put these in the http block of /etc/nginx/nginx.conf, or inside a server block:

```
server_tokens off;              # hide the Nginx version in errors and headers
client_max_body_size 20m;       # allow uploads up to 20 MB (default is 1 MB)

gzip on;
gzip_types text/plain text/css application/json application/javascript text/xml application/xml image/svg+xml;

add_header X-Frame-Options SAMEORIGIN;
add_header X-Content-Type-Options nosniff;
```

Also keep the server patched with sudo apt upgrade or sudo dnf upgrade, and keep port 22 closed to the world.

### 8. Troubleshooting

Commands to run first:

```bash
sudo nginx -t                              # config syntax
systemctl status nginx --no-pager          # is it running
sudo journalctl -u nginx -n 50 --no-pager  # why it failed to start
sudo ss -tlnp | grep -E ':80|:443'         # what is listening
sudo tail -f /var/log/nginx/error.log      # live errors
curl -v http://localhost                   # full request and reply
```

| What you see | Usual cause and fix |
| --- | --- |
| Browser spins, then times out | Port 80 not open in the security group, route table missing 0.0.0.0/0 to the internet gateway, or the server is in the private subnet. Check in that order. |
| Connection refused right away | The network path is fine but Nginx is not running or not listening on 80. Run sudo systemctl start nginx and check sudo ss -tlnp. |
| Still see "Welcome to nginx" instead of your site | Ubuntu: the default site is still enabled, or your site is not linked into sites-enabled. Amazon Linux: your file does not end in .conf. |
| 403 Forbidden | No index file in the root folder, or Nginx's user cannot read the files. Check the root path and run ls -l on the folder. |
| 404 Not Found | The root path in the server block is wrong, or (Laravel) it does not point at the public folder. |
| 502 Bad Gateway | Nginx cannot reach the app: the app is down, the port or IP in proxy_pass is wrong, the private security group blocks it, or the PHP-FPM socket path is wrong. The error log names the exact address it tried. |
| 504 Gateway Timeout | The app is reachable but too slow, or a security group drops the packets silently. Raise proxy_read_timeout only after checking the app. |
| nginx -t: duplicate default server | Two server blocks both say default_server on port 80. Remove it from one of them. |
| nginx -t: address already in use | Another program (often Apache) holds port 80. Find it with sudo ss -tlnp and stop it. |
| apt or dnf hangs on the private server | No working NAT path: check the private route table and the NAT gateway state. |
| Proxy works on Ubuntu but not on Amazon Linux | SELinux. It is permissive by default on Amazon Linux 2023; if you set it to enforcing, run sudo setsebool -P httpd_can_network_connect 1. |
| Worked yesterday, not today | The server was stopped and started, so its auto-assigned public IP changed. Attach an Elastic IP. |

### 9. Related guides

These topics have their own guides, so this one only touches them:

- **HTTPS / SSL certificate:** Let's Encrypt with certbot on Nginx, or AWS Certificate Manager on a load balancer. Needs port 443 open and a domain pointing at the server.
- **Route 53:** pointing a domain at the Elastic IP (A record) or at the load balancer (alias record), then putting that domain in server_name.
- **Session Manager:** the role, the agent, VPC endpoints and port forwarding.
- **Load balancer:** the full ALB, target group and health check setup.
- **Linux commands for AWS servers:** files, permissions, services and logs.

### 10. Quick reference

```bash
sudo apt install -y nginx        # install (Ubuntu)
sudo dnf install -y nginx        # install (Amazon Linux 2023)
sudo systemctl enable --now nginx
sudo nginx -t                    # test config, always before reload
sudo systemctl reload nginx      # apply config, no downtime
sudo systemctl restart nginx     # full restart
sudo nginx -T | less             # print the full loaded config
sudo tail -f /var/log/nginx/access.log /var/log/nginx/error.log
```

Order to remember: security group, install, check locally, test from the laptop, then add your server block or proxy. For a private server, add the NAT check first and let traffic in only from the public side.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/nginx-public-private/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/nginx-public-private/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Bash scripting and Git](../01-foundations/03-bash-scripting-and-git.md) · [Phase index](README.md) · [Next: AWS Session Manager: zero-trust access to EC2 →](02-session-manager.md)

<!-- /github-only -->
