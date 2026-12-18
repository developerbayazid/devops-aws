<!-- github-only -->

[Home](../../README.md) / [Phase 2: Run a website on EC2](README.md) / Three-tier app on a single EC2 instance

[← Previous: Application Load Balancer setup](05-load-balancer.md) · [Phase index](README.md) · [Next: S3 and CloudFront →](../03-storage-databases-monitoring/01-s3-and-cloudfront.md)

<!-- /github-only -->

# Three-tier app on a single EC2 instance

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/three-tier-one-server/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/three-tier-one-server/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 6 of 6** in Phase 2: Run a website on EC2\
> **Know first:** Nginx and Session Manager.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. What the three tiers are](#1-what-the-three-tiers-are)
  - [2. Before you start](#2-before-you-start)
- [Part A: Build the three tiers](#part-a-build-the-three-tiers)
  - [Step 1. Create the security group](#step-1-create-the-security-group)
  - [Step 2. Launch the instance](#step-2-launch-the-instance)
  - [Step 3. Connect and prepare the server](#step-3-connect-and-prepare-the-server)
  - [Step 4. Data tier: install MySQL on localhost](#step-4-data-tier-install-mysql-on-localhost)
  - [Step 5. App tier: a Linux user, Node.js and the app](#step-5-app-tier-a-linux-user-nodejs-and-the-app)
  - [Step 6. Environment variables and secrets](#step-6-environment-variables-and-secrets)
  - [Step 7. Run the app as a service with systemd](#step-7-run-the-app-as-a-service-with-systemd)
  - [Step 8. Web tier: Nginx as the reverse proxy](#step-8-web-tier-nginx-as-the-reverse-proxy)
  - [Step 9. HTTPS](#step-9-https)
  - [Step 10. Linux users and file permissions per tier](#step-10-linux-users-and-file-permissions-per-tier)
  - [Step 11. Lock down the network](#step-11-lock-down-the-network)
  - [Step 12. Logs for each tier](#step-12-logs-for-each-tier)
  - [Step 13. Back up the database](#step-13-back-up-the-database)
  - [Step 14. Health check](#step-14-health-check)
- [Part B: The same stack with Docker Compose](#part-b-the-same-stack-with-docker-compose)
  - [Step 15. Files](#step-15-files)
  - [Step 16. Run and check it](#step-16-run-and-check-it)
- [Part C: Limits, next steps and troubleshooting](#part-c-limits-next-steps-and-troubleshooting)
  - [17. The limits of one instance](#17-the-limits-of-one-instance)
  - [18. How it maps to the split version](#18-how-it-maps-to-the-split-version)
  - [19. Troubleshooting](#19-troubleshooting)
  - [20. Quick reference](#20-quick-reference)
  - [21. Clean up](#21-clean-up)
  - [22. Related guides](#22-related-guides)

<!-- /github-only -->

This guide builds a complete three-tier web app on one EC2 instance: Nginx as the web tier, a Node.js app as the app tier and MySQL as the data tier. Everything runs on one server, which makes it cheap and easy to learn on. At the end it shows the same stack with Docker Compose, the limits of one instance, and how each piece maps to the split version with a load balancer, app servers and RDS.

It uses the names from your AWS lab in Mumbai:

- **Region:** ap-south-1 (Mumbai)
- **VPC and subnet:** lab-vpc, public-subnet-1a (10.0.1.0/24)
- **Instance role:** EC2-SSM-Role (for Session Manager)
- **New in this guide:** instance tier-lab, security group tier-lab-sg, Linux user app, database appdb with user appuser

Commands are for Ubuntu 24.04. Replace any value that differs in your account. Versions were checked on the official sites on 15 December 2026.

### 1. What the three tiers are

A three-tier app splits the work into three layers. Each layer talks only to the one next to it.

| Tier | Its job | In this guide | Listens on |
| --- | --- | --- | --- |
| Web (presentation) | Takes requests from browsers, handles HTTPS, serves static files, passes the rest to the app | Nginx | 0.0.0.0:80 and 0.0.0.0:443, open to the internet |
| App (logic) | Runs your code: routes, business rules, talks to the database | Node.js app run by systemd (Laravel with PHP-FPM works the same way) | 127.0.0.1:3000, this server only |
| Data | Stores and returns data | MySQL 8.0 (PostgreSQL 16 as an option) | 127.0.0.1:3306, this server only |

The request path is: browser, then the security group (80 and 443 only), then Nginx, then the app on 127.0.0.1:3000, then MySQL on 127.0.0.1:3306. Only Nginx can be reached from outside. The app and the database bind to localhost, so even a wrong security group rule cannot expose them.

### 2. Before you start

1. lab-vpc with public-subnet-1a, its route table sending 0.0.0.0/0 to the internet gateway.
2. The IAM role EC2-SSM-Role with the AmazonSSMManagedInstanceCore policy. You will log in with Session Manager, so the server needs no port 22 and no key pair.
3. The Session Manager plugin on your laptop if you want to use aws ssm start-session (the browser console works without it).
4. Optional: a domain in Route 53 for HTTPS in Step 9.

Pick at least t3.small (2 GB memory). A t3.micro (1 GB) can run all three tiers, but MySQL and npm install can run out of memory, so add the swap file in Step 3 if you use it.

## Part A: Build the three tiers

### Step 1. Create the security group

1. EC2 console, Security Groups, Create security group.
2. Name: tier-lab-sg. Description: Web only, no SSH. VPC: lab-vpc.
3. Inbound rules: add the two rules in the table below. Do not add SSH (22), 3000 or 3306.
4. Leave the outbound rule as All traffic. Click Create security group.

| Type | Port | Source | Why |
| --- | --- | --- | --- |
| HTTP | 80 | 0.0.0.0/0 | Visitors, and the Let's Encrypt check in Step 9 |
| HTTPS | 443 | 0.0.0.0/0 | Visitors once the certificate is in |

Session Manager works over an outbound connection from the agent on the server, so no inbound rule is needed for it.

### Step 2. Launch the instance

1. EC2 console, Instances, Launch instances. Name: tier-lab.
2. Application and OS Images: Ubuntu Server 24.04 LTS.
3. Instance type: t3.small (or t3.micro with swap).
4. Key pair: Proceed without a key pair. You will use Session Manager.
5. Network settings, Edit: VPC lab-vpc, subnet public-subnet-1a, Auto-assign public IP Enable, Select existing security group tier-lab-sg.
6. Configure storage: 20 GiB gp3, so logs and backups have room.
7. Advanced details, IAM instance profile: EC2-SSM-Role.
8. Launch instance and wait for Running and all status checks passed.
9. Optional: allocate an Elastic IP and associate it with tier-lab, so the address stays the same after a stop and start. You need this for a domain.

### Step 3. Connect and prepare the server

EC2 console, select tier-lab, Connect, Session Manager, Connect. Or from your laptop:

```bash
aws ssm start-session --target <INSTANCE_ID> --region ap-south-1
```

Session Manager opens a shell as ssm-user. Switch to the ubuntu user if you prefer, then update the system:

```bash
sudo -i -u ubuntu
sudo apt update && sudo apt upgrade -y
sudo timedatectl set-timezone Asia/Dhaka    # optional: log times in your own time zone
```

Only on a t3.micro, add a 2 GB swap file:

```bash
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
free -h    # Swap should show 2.0Gi
```

### Step 4. Data tier: install MySQL on localhost

Ubuntu 24.04 ships MySQL 8.0 in its own repository, and Ubuntu keeps patching it for the life of the release.

**4.1 Install and start it:**

```bash
sudo apt install -y mysql-server
sudo systemctl enable --now mysql
systemctl status mysql --no-pager
```

**4.2 Check that it listens on localhost only.** Ubuntu's default config already sets bind-address = 127.0.0.1 in /etc/mysql/mysql.conf.d/mysqld.cnf. Confirm it:

```bash
sudo ss -tlnp | grep mysqld
# expected: 127.0.0.1:3306 and 127.0.0.1:33060, never 0.0.0.0
sudo grep -E 'bind-address' /etc/mysql/mysql.conf.d/mysqld.cnf
```

If you ever see 0.0.0.0:3306, set both lines below in that file and run sudo systemctl restart mysql:

```
bind-address        = 127.0.0.1
mysqlx-bind-address = 127.0.0.1
```

**4.3 Run the security script.** Answer yes to removing anonymous users, disallowing remote root login and removing the test database:

```bash
sudo mysql_secure_installation
```

On Ubuntu the MySQL root account logs in through the Linux root user (auth_socket), so sudo mysql works without a password. Keep it that way: the app never uses root.

**4.4 Create the app's database, user and a test table:**

```bash
sudo mysql
CREATE DATABASE appdb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'appuser'@'localhost' IDENTIFIED BY 'Change-Me-Strong-Pass-1';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, DROP, REFERENCES
  ON appdb.* TO 'appuser'@'localhost';
USE appdb;
CREATE TABLE visits (
  id INT AUTO_INCREMENT PRIMARY KEY,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
EXIT;
```

The user is 'appuser'@'localhost', so it can only log in from this server. Test it:

```bash
mysql -u appuser -p -h 127.0.0.1 appdb -e 'SELECT COUNT(*) FROM visits;'
```

**PostgreSQL instead of MySQL:** sudo apt install -y postgresql installs PostgreSQL 16, which listens on localhost by default (listen_addresses = 'localhost'). Create the user and database with sudo -u postgres createuser --pwprompt appuser and sudo -u postgres createdb -O appuser appdb. The rest of the guide is the same, with port 5432 and the pg package in place of mysql2.

### Step 5. App tier: a Linux user, Node.js and the app

**5.1 Make a system user that owns and runs the app.** It has no password and no login shell, so nobody can log in as it.

```bash
sudo useradd --system --home-dir /srv/app --shell /usr/sbin/nologin app
sudo mkdir -p /srv/app/current
sudo chown -R app:app /srv/app
sudo chmod 750 /srv/app
```

**5.2 Install Node.js 26 (the current LTS line) from NodeSource:**

```bash
curl -fsSL https://deb.nodesource.com/setup_26.x -o /tmp/nodesource_setup.sh
sudo bash /tmp/nodesource_setup.sh
sudo apt install -y nodejs
node -v    # v26.x
npm -v
```

**5.3 Write the app.** Create /srv/app/current/server.js with sudo -u app nano /srv/app/current/server.js and paste:

```
const express = require('express');
const mysql = require('mysql2/promise');

const app = express();

const pool = mysql.createPool({
  host: process.env.DB_HOST || '127.0.0.1',
  port: Number(process.env.DB_PORT || 3306),
  user: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  database: process.env.DB_NAME,
  connectionLimit: 5
});

// Home page: writes one row and reads the count back (proves all three tiers work)
app.get('/', async (req, res) => {
  await pool.query('INSERT INTO visits () VALUES ()');
  const [rows] = await pool.query('SELECT COUNT(*) AS total FROM visits');
  res.json({ message: 'Hello from the app tier', visits: rows[0].total });
});

// Health check: the app is up and can reach the database
app.get('/health', async (req, res) => {
  try {
    await pool.query('SELECT 1');
    res.json({ status: 'ok', db: 'ok' });
  } catch (err) {
    res.status(503).json({ status: 'error', db: 'down' });
  }
});

const host = process.env.HOST || '127.0.0.1';
const port = Number(process.env.PORT || 3000);
app.listen(port, host, () => {
  console.log('app listening on ' + host + ':' + port);
});
```

**5.4 Install its packages** as the app user:

```bash
cd /srv/app/current
sudo -u app npm init -y
sudo -u app npm install express mysql2
```

The app binds to 127.0.0.1, so only Nginx on the same server can reach it. In a real project you would git clone your code into /srv/app/current instead of writing it by hand.

**Laravel instead of Node.js:** put the code in /srv/app/current, install PHP-FPM (Ubuntu 24.04 ships PHP 8.3) and point Nginx at the public folder through the PHP-FPM socket. Your [Nginx guide](01-nginx-public-and-private.md), Part A Step 8, has the full server block. Set DB_HOST=127.0.0.1 and the other DB\_ values in Laravel's .env file, and make storage and bootstrap/cache writable by the PHP-FPM user.

### Step 6. Environment variables and secrets

Keep settings and the database password out of the code, in a file that only root and the app user can read:

```bash
sudo mkdir -p /etc/app
sudo nano /etc/app/app.env
```

Put these lines in the file:

```ini
NODE_ENV=production
HOST=127.0.0.1
PORT=3000
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=appdb
DB_USER=appuser
DB_PASSWORD=Change-Me-Strong-Pass-1
```

Then lock the file down:

```bash
sudo chown root:app /etc/app/app.env
sudo chmod 640 /etc/app/app.env
ls -l /etc/app/app.env    # -rw-r----- root app
```

Rules for this file: never commit it to Git, never print it in logs, and use a different password from the example.

**Next step: move the password to Secrets Manager.** Store it as a secret (for example lab/three-tier/db), give EC2-SSM-Role permission to read only that secret, and have the service fetch it at start. Your [Secrets Manager guide](../03-storage-databases-monitoring/03-secrets-manager.md) covers the secret, the IAM policy and the fetch code. On one lab server the protected env file is acceptable; with more than one server, Secrets Manager saves you from copying files around.

### Step 7. Run the app as a service with systemd

systemd starts the app at boot, restarts it if it crashes and sends its output to the journal. Create /etc/systemd/system/app.service with sudo nano:

```ini
[Unit]
Description=Three-tier lab app (Node.js)
After=network.target mysql.service
Wants=mysql.service

[Service]
Type=simple
User=app
Group=app
WorkingDirectory=/srv/app/current
EnvironmentFile=/etc/app/app.env
ExecStart=/usr/bin/node server.js
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full

[Install]
WantedBy=multi-user.target
```

Then reload systemd, start the app and test it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now app
systemctl status app --no-pager
curl -s http://127.0.0.1:3000/health    # {"status":"ok","db":"ok"}
curl -s http://127.0.0.1:3000/          # {"message":"Hello from the app tier","visits":1}
```

After you change the code, run sudo systemctl restart app.

**PM2 instead of systemd:** PM2 is a Node.js process manager with zero-downtime reloads and cluster mode. Install it with sudo npm install -g pm2, start the app as the app user, then run pm2 startup systemd -u app --hp /srv/app (it prints one sudo command to run) and pm2 save. PM2 does not read /etc/app/app.env by itself, so put the variables in an ecosystem.config.js file with the same 640 permissions. For one app on a lab server, plain systemd is simpler and has one less thing to update.

### Step 8. Web tier: Nginx as the reverse proxy

```bash
sudo apt install -y nginx
sudo systemctl enable --now nginx
```

Create /etc/nginx/sites-available/app:

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name _;               # later: app.example.com

    server_tokens off;
    client_max_body_size 10m;

    access_log /var/log/nginx/app.access.log;
    error_log  /var/log/nginx/app.error.log;

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Host              $host;
        proxy_set_header X-Real-IP         $remote_addr;
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 5s;
        proxy_read_timeout    60s;
    }

    location = /health {
        access_log off;
        proxy_pass http://127.0.0.1:3000/health;
    }
}
```

Turn it on and remove the default site:

```bash
sudo ln -s /etc/nginx/sites-available/app /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
curl -s http://localhost/health
```

From your laptop, open http://\<PUBLIC_IP\>/ in a browser. Each reload adds one to the visits count, which proves the browser reached Nginx, Nginx reached the app and the app reached MySQL. Your [Nginx guide](01-nginx-public-and-private.md) explains server blocks, static sites and the hardening settings in more depth.

### Step 9. HTTPS

1. Point a domain at the Elastic IP with an A record in Route 53, for example app.example.com.
2. Put the domain in server_name in /etc/nginx/sites-available/app, then sudo nginx -t and sudo systemctl reload nginx.
3. Install Certbot and get a Let's Encrypt certificate. Certbot edits the server block for you and adds the redirect from HTTP to HTTPS:

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d app.example.com
sudo certbot renew --dry-run    # checks that automatic renewal works
```

Keep port 80 open: Let's Encrypt uses it to check the domain, and Nginx uses it to redirect visitors to HTTPS. Your [SSL guide](04-ssl-certificates.md) has the full setup, the current certificate lifetimes and the ACM route for a load balancer.

### Step 10. Linux users and file permissions per tier

Each tier runs as its own user, so a bug in one tier cannot easily read or change another tier's files.

| Tier | Runs as | Its files | Permissions |
| --- | --- | --- | --- |
| Web | Nginx master as root (to open port 80), workers as www-data | /etc/nginx, /var/log/nginx | Config owned by root, 644. www-data cannot read /srv/app or /etc/app. |
| App | app (system user, no login shell) | /srv/app, /etc/app/app.env | /srv/app app:app 750. app.env root:app 640: the app can read it but not change it. |
| Data | mysql | /var/lib/mysql, /var/log/mysql | Set by the package (data folder mysql:mysql 700). Leave it alone. |
| You | ssm-user or ubuntu, with sudo | Everything, through sudo | Log in only with Session Manager. |

Check who runs what and the folder modes:

```
ps -eo user,comm | grep -E 'nginx|node|mysqld'
ls -ld /srv/app /srv/app/current /etc/app /etc/app/app.env
sudo -u www-data cat /etc/app/app.env    # should fail: Permission denied
```

If you add static files for Nginx to serve directly (images, CSS), put them in a separate folder such as /var/www/app-static, readable by everyone, rather than opening up /srv/app.

### Step 11. Lock down the network

Check from inside the server that only Nginx listens on a public address:

```bash
sudo ss -tlnp
```

| Process | Should listen on | If not |
| --- | --- | --- |
| nginx | 0.0.0.0:80, \[::\]:80 (and :443 after Step 9) | Check the listen lines and sudo nginx -t |
| node | 127.0.0.1:3000 | Set HOST=127.0.0.1 in /etc/app/app.env and restart the app |
| mysqld | 127.0.0.1:3306 and 127.0.0.1:33060 | Set bind-address and mysqlx-bind-address (Step 4.2) |

Then test from your laptop. The first must work and the other three must fail or time out:

```bash
curl -I http://<PUBLIC_IP>/                    # works
curl -m 5 http://<PUBLIC_IP>:3000/              # times out
nc -vz -w 5 <PUBLIC_IP> 3306                    # times out
nc -vz -w 5 <PUBLIC_IP> 22                      # times out
```

Two layers protect the app and the database: they bind to localhost, and tier-lab-sg has no rule for their ports. Keep both. A host firewall (ufw) is an optional third layer. If you turn it on, allow the web ports first: sudo ufw allow 'Nginx Full', then sudo ufw enable. Session Manager keeps working because it needs no inbound port.

### Step 12. Logs for each tier

| Tier | Where | Command |
| --- | --- | --- |
| Web | /var/log/nginx/app.access.log and app.error.log | sudo tail -f /var/log/nginx/app.error.log |
| App | systemd journal (everything the app prints) | sudo journalctl -u app -f, or -n 100 --no-pager for the last 100 lines |
| Data | /var/log/mysql/error.log | sudo tail -n 50 /var/log/mysql/error.log |
| System | journal and /var/log/syslog | sudo journalctl -p err -b (errors since the last boot) |

Nginx and MySQL logs are rotated by logrotate already. Cap the journal so it cannot fill the disk: in /etc/systemd/journald.conf set SystemMaxUse=500M, then sudo systemctl restart systemd-journald.

To find slow database queries, turn on the slow query log in /etc/mysql/mysql.conf.d/mysqld.cnf and restart MySQL:

```
slow_query_log      = 1
slow_query_log_file = /var/log/mysql/mysql-slow.log
long_query_time     = 1
```

To keep logs after the server is gone and set alarms on them, send them to CloudWatch Logs with the CloudWatch agent, as the [CloudWatch guide](../03-storage-databases-monitoring/07-cloudwatch.md) shows.

### Step 13. Back up the database

**13.1 A daily dump script.** Create /usr/local/bin/backup-appdb.sh with sudo nano:

```bash
#!/bin/bash
set -euo pipefail

BACKUP_DIR=/var/backups/mysql
STAMP=$(date +%F-%H%M)
FILE=$BACKUP_DIR/appdb-$STAMP.sql.gz

mkdir -p $BACKUP_DIR
chmod 700 $BACKUP_DIR

# root logs in to MySQL through auth_socket, so no password is needed here
mysqldump --single-transaction --routines --triggers appdb | gzip > $FILE

# keep 7 days on the server
find $BACKUP_DIR -name 'appdb-*.sql.gz' -mtime +7 -delete

# copy off the server (needs s3:PutObject on this bucket in EC2-SSM-Role)
# aws s3 cp $FILE s3://YOUR-BACKUP-BUCKET/mysql/
```

Make it executable, run it once and check the file:

```bash
sudo chmod 700 /usr/local/bin/backup-appdb.sh
sudo /usr/local/bin/backup-appdb.sh
sudo ls -lh /var/backups/mysql/
```

**13.2 Run it every night** with root's crontab (sudo crontab -e) and add this line. Cron uses the server's time zone, UTC unless you changed it in Step 3:

```
30 2 * * * /usr/local/bin/backup-appdb.sh >> /var/log/backup-appdb.log 2>&1
```

**13.3 Test a restore.** A backup you have never restored is not proven. Restore into a scratch database:

```bash
sudo mysql -e 'CREATE DATABASE appdb_restore_test;'
gunzip < /var/backups/mysql/appdb-<STAMP>.sql.gz | sudo mysql appdb_restore_test
sudo mysql -e 'SELECT COUNT(*) FROM appdb_restore_test.visits;'
sudo mysql -e 'DROP DATABASE appdb_restore_test;'
```

**13.4 Get the backup off the disk.** A dump on the same disk is lost with the server. Turn on the S3 copy at the end of the script, or take daily EBS snapshots of tier-lab with AWS Backup, as the [AWS Backup guide](../03-storage-databases-monitoring/06-aws-backup-and-snapshots.md) shows. Doing both is better.

### Step 14. Health check

The /health route checks two things: the app answers, and it can reach the database. It returns 200 with {"status":"ok","db":"ok"}, or 503 when MySQL is down.

```bash
curl -i http://localhost/health          # on the server, through Nginx
curl -i http://<PUBLIC_IP>/health        # from your laptop
sudo systemctl stop mysql && curl -i http://localhost/health    # 503: the check works
sudo systemctl start mysql
```

Watch it from outside the server:

- **CloudWatch alarms** on the instance's StatusCheckFailed metric, sent to an SNS topic, as in the [CloudWatch guide](../03-storage-databases-monitoring/07-cloudwatch.md).
- **A Route 53 health check** on http://app.example.com/health, which calls the URL from several places and can alarm when it fails.
- **Later, the load balancer:** an ALB target group calls /health on each app server and stops sending traffic to a server that fails (Part C).

## Part B: The same stack with Docker Compose

Compose runs each tier in its own container on the same instance. The layout is the same: only the web container publishes a port, and the database sits on a private network that the web container cannot reach. Install Docker and the Compose plugin as the [Docker guide](../05-containers/01-docker.md) shows.

Use a fresh instance, or stop the native services first (sudo systemctl disable --now nginx app mysql), because both setups want port 80.

### Step 15. Files

Make this folder layout in /srv/stack:

```
/srv/stack/
  compose.yaml
  app.env
  db.env
  nginx.conf
  init.sql
  app/
    Dockerfile
    package.json
    package-lock.json
    server.js
```

Copy server.js, package.json and package-lock.json from /srv/app/current into app/.

**app/Dockerfile:**

```dockerfile
FROM node:26-alpine
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev
COPY server.js ./
USER node
EXPOSE 3000
CMD ["node", "server.js"]
```

**compose.yaml:**

```yaml
services:
  web:
    image: nginx:stable-alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf:ro
    depends_on:
      - app
    networks: [frontend]
    restart: unless-stopped

  app:
    build: ./app
    env_file: app.env
    depends_on:
      db:
        condition: service_healthy
    networks: [frontend, backend]
    restart: unless-stopped

  db:
    image: mysql:8.4
    env_file: db.env
    volumes:
      - dbdata:/var/lib/mysql
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql:ro
    healthcheck:
      test: ["CMD-SHELL", "mysqladmin ping -h 127.0.0.1 --silent"]
      interval: 10s
      retries: 10
    networks: [backend]
    restart: unless-stopped

networks:
  frontend:
  backend:
    internal: true

volumes:
  dbdata:
```

**app.env** (the app must listen on all addresses inside its container, and reaches MySQL by the service name db):

```ini
NODE_ENV=production
HOST=0.0.0.0
PORT=3000
DB_HOST=db
DB_PORT=3306
DB_NAME=appdb
DB_USER=appuser
DB_PASSWORD=Change-Me-Strong-Pass-1
```

**db.env:**

```ini
MYSQL_ROOT_PASSWORD=Change-Me-Root-Pass-2
MYSQL_DATABASE=appdb
MYSQL_USER=appuser
MYSQL_PASSWORD=Change-Me-Strong-Pass-1
```

**init.sql** (runs once, when the data volume is empty):

```sql
CREATE TABLE IF NOT EXISTS visits (
  id INT AUTO_INCREMENT PRIMARY KEY,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**nginx.conf:**

```nginx
server {
    listen 80;
    server_name _;
    server_tokens off;

    location / {
        proxy_pass http://app:3000;
        proxy_http_version 1.1;
        proxy_set_header Host              $host;
        proxy_set_header X-Real-IP         $remote_addr;
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Then make the env files private:

```bash
chmod 600 /srv/stack/app.env /srv/stack/db.env
```

### Step 16. Run and check it

```bash
cd /srv/stack
sudo docker compose up -d --build
sudo docker compose ps                 # db should show (healthy)
curl -s http://localhost/health
sudo docker compose logs -f app        # app tier logs
sudo docker compose logs db            # data tier logs
```

Back up the database from its container and restore the same way:

```bash
sudo docker compose exec db sh -c 'exec mysqldump --single-transaction -uroot -p"$MYSQL_ROOT_PASSWORD" appdb' | gzip > appdb-compose.sql.gz
```

Never run docker compose down -v unless you mean it: -v deletes the dbdata volume and every row in it.

|  | Native (Part A) | Docker Compose (Part B) |
| --- | --- | --- |
| **Setup** | Packages and config files on the server | One compose.yaml you can copy to any server |
| **Isolation** | Linux users and localhost binding | Containers and private Docker networks |
| **Upgrades** | apt upgrade | Change the image tag, then docker compose up -d |
| **Good for learning** | How each service really works on Linux | How the same app moves to ECS or Kubernetes later |

## Part C: Limits, next steps and troubleshooting

### 17. The limits of one instance

- **Single point of failure:** if the instance, its disk or its Availability Zone fails, all three tiers are down at once.
- **No horizontal scaling:** you can only move to a bigger instance type, which needs a stop and start.
- **Shared resources:** MySQL, Node.js and Nginx compete for the same memory and CPU, so a heavy query slows the website.
- **Downtime for maintenance:** a kernel update or resize takes everything offline.
- **Backups on the same machine** are lost with it unless you copy them off (Step 13.4).
- **Blast radius:** anyone who breaks into the web tier is already on the database server.

It is still a sound choice for learning, demos, small internal tools and side projects with low traffic.

### 18. How it maps to the split version

| On one instance | Split version on AWS |
| --- | --- |
| Nginx on port 80/443, certbot certificate | Application Load Balancer in two public subnets, ACM certificate on the HTTPS listener |
| Node.js app on 127.0.0.1:3000, systemd | Two or more app instances in private subnets in two AZs (Auto Scaling group), or ECS tasks, registered in a target group |
| MySQL on 127.0.0.1:3306 | RDS for MySQL in private subnets, Multi-AZ for failover |
| Localhost binding plus tier-lab-sg | Security group chain: alb-sg, then web-target-sg (app port from alb-sg only), then db-sg (3306 from the app group only) |
| /etc/app/app.env | Secrets Manager or Parameter Store, read through the instance role |
| mysqldump cron plus EBS snapshots | RDS automated backups and point-in-time restore |
| /health through Nginx | Target group health check on /health |
| Logs on the disk | CloudWatch Logs from every instance |

A safe order to move from one instance to the split version:

1. Create the RDS database ([RDS guide](../03-storage-databases-monitoring/02-rds.md)), import a fresh mysqldump into it, and test from the instance.
2. Change DB_HOST in /etc/app/app.env to the RDS endpoint, move the password to Secrets Manager, restart the app, then stop the local MySQL.
3. Build an app server image (an AMI of tier-lab without MySQL) and launch it in the private subnets in two AZs.
4. Put an Application Load Balancer in front with a /health target group ([load balancer guide](05-load-balancer.md)), move the domain to the ALB, and retire tier-lab.

### 19. Troubleshooting

Commands to run first:

```bash
sudo ss -tlnp                              # who listens where
systemctl status nginx app mysql --no-pager
sudo journalctl -u app -n 50 --no-pager    # why the app failed
sudo tail -n 50 /var/log/nginx/app.error.log
curl -i http://127.0.0.1:3000/health       # app directly, skipping Nginx
curl -i http://localhost/health            # through Nginx
```

| What you see | Usual cause and fix |
| --- | --- |
| Browser times out | Port 80 missing in tier-lab-sg, the instance has no public IP, or the subnet's route table has no 0.0.0.0/0 to the internet gateway. |
| Connection refused right away | Nginx is not running. Run sudo nginx -t, then sudo systemctl start nginx. |
| Still see the "Welcome to nginx" page | The default site is still enabled. Remove /etc/nginx/sites-enabled/default and reload. |
| 502 Bad Gateway | Nginx cannot reach the app: app.service is down, or it listens on another port. Check systemctl status app and sudo ss -tlnp \| grep 3000. |
| 504 Gateway Timeout | The app is reachable but slow, often a long database query. Check the slow query log before raising proxy_read_timeout. |
| /health returns 503 | The app runs but cannot reach MySQL: MySQL is stopped, or DB_HOST, DB_USER or DB_PASSWORD in app.env is wrong. |
| App log: ER_ACCESS_DENIED_ERROR | Wrong password, or the user was created for another host. It must be 'appuser'@'localhost' and the app must connect to 127.0.0.1 or localhost. |
| App log: ECONNREFUSED 127.0.0.1:3306 | MySQL is not running. Check sudo systemctl status mysql and /var/log/mysql/error.log. |
| app.service fails with status 203/EXEC | Wrong path in ExecStart. Run which node and use that path. |
| App log: Cannot find module 'express' | npm install was not run in /srv/app/current, or WorkingDirectory points elsewhere. |
| App log: EACCES or Permission denied | Files not owned by app. Run sudo chown -R app:app /srv/app. The env file must be root:app 640. |
| MySQL killed, or npm install dies | Out of memory on a small instance. Check sudo dmesg \| grep -i oom, add swap (Step 3) or move to a larger type. |
| Port 3000 or 3306 reachable from the internet | A service binds to 0.0.0.0 and the security group has a rule for that port. Fix the binding (Step 11) and delete the rule. |
| Session Manager shows the instance as not connected | EC2-SSM-Role not attached, or no outbound internet route. See the [Session Manager guide](02-session-manager.md). |
| Compose: app restarts and cannot reach db | DB_HOST must be db, not 127.0.0.1, inside Compose. Check docker compose ps shows db as healthy. |
| Worked yesterday, not today | The instance was stopped and started, so its public IP changed. Attach an Elastic IP. |

### 20. Quick reference

```bash
sudo systemctl restart app                 # after a code change
sudo systemctl reload nginx                # after sudo nginx -t
sudo systemctl restart mysql
sudo journalctl -u app -f                  # app logs
sudo tail -f /var/log/nginx/app.error.log  # web logs
sudo tail -f /var/log/mysql/error.log      # data logs
sudo /usr/local/bin/backup-appdb.sh        # backup now
curl -i http://localhost/health            # health check
```

### 21. Clean up

When you finish practising, terminate tier-lab, release its Elastic IP (an unattached Elastic IP is still charged), and delete tier-lab-sg. Check the AWS pricing pages or your Billing console for current costs before you leave anything running.

### 22. Related guides

- [Nginx on AWS](01-nginx-public-and-private.md): server blocks, reverse proxy, Laravel with PHP-FPM.
- [SSL](04-ssl-certificates.md): Let's Encrypt on Nginx and ACM.
- [Docker](../05-containers/01-docker.md): installing Docker and Compose, images and volumes.
- [RDS](../03-storage-databases-monitoring/02-rds.md): the managed database for the split version.
- [Secrets Manager](../03-storage-databases-monitoring/03-secrets-manager.md): moving the database password out of the env file.
- [Load balancer](05-load-balancer.md): the ALB and target group for several app servers.
- [CloudWatch](../03-storage-databases-monitoring/07-cloudwatch.md): logs, metrics and alarms.
- [AWS Backup](../03-storage-databases-monitoring/06-aws-backup-and-snapshots.md): EBS snapshots of the instance.
- [Session Manager](02-session-manager.md): logging in without SSH.

Order to remember: security group, instance, data tier on localhost, app tier as its own user behind systemd, web tier in front, then HTTPS, permissions, logs, backups and a health check.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/three-tier-one-server/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/three-tier-one-server/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Application Load Balancer setup](05-load-balancer.md) · [Phase index](README.md) · [Next: S3 and CloudFront →](../03-storage-databases-monitoring/01-s3-and-cloudfront.md)

<!-- /github-only -->
