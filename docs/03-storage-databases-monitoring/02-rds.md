<!-- github-only -->

[Home](../../README.md) / [Phase 3: Storage, databases and monitoring](README.md) / RDS

[← Previous: S3 and CloudFront](01-s3-and-cloudfront.md) · [Phase index](README.md) · [Next: Secrets Manager →](03-secrets-manager.md)

<!-- /github-only -->

# RDS

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/rds/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/rds/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 2 of 7** in Phase 3: Storage, databases and monitoring\
> **Know first:** The three-tier app.\
> **Cost warning:** this lab has resources that bill by the hour. Do the clean-up the same day.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [1. RDS or a database on EC2](#1-rds-or-a-database-on-ec2)
- [2. Choose the engine](#2-choose-the-engine)
- [3. The plan](#3-the-plan)
- [4. Before you start](#4-before-you-start)
- [Step 1. Create the database security group](#step-1-create-the-database-security-group)
- [Step 2. Create the DB subnet group](#step-2-create-the-db-subnet-group)
- [Step 3. Create a parameter group](#step-3-create-a-parameter-group)
- [Step 4. Create the database](#step-4-create-the-database)
- [Step 5. Connect from the private server](#step-5-connect-from-the-private-server)
- [Step 6. Keep the password in Secrets Manager](#step-6-keep-the-password-in-secrets-manager)
- [Step 7. Connect from your laptop without opening the database](#step-7-connect-from-your-laptop-without-opening-the-database)
- [5. Multi-AZ and read replicas](#5-multi-az-and-read-replicas)
- [6. Backups and snapshots](#6-backups-and-snapshots)
- [7. Monitoring](#7-monitoring)
- [8. Costs, free tier and clean-up](#8-costs-free-tier-and-clean-up)
- [9. Common errors](#9-common-errors)
- [10. Quick reference](#10-quick-reference)
- [11. Related guides](#11-related-guides)

<!-- /github-only -->

This guide puts a managed MySQL or PostgreSQL database in your lab's private subnets with Amazon RDS, connects to it from your private server, and covers backups, high availability, passwords, monitoring, costs and clean-up. It uses the same names as your AWS lab, so you can follow it on what you already built.

- **Region:** ap-south-1 (Mumbai)
- **VPC:** lab-vpc, 10.0.0.0/16
- **Private subnets:** private-subnet-1a (10.0.2.0/24, ap-south-1a) and private-subnet-1b (10.0.4.0/24, ap-south-1b)
- **App server:** app-private in private-subnet-1a, security group private-app-sg, instance profile EC2-SSM-Role
- **New in this guide:** security group db-sg, DB subnet group lab-db-subnet-group, parameter group lab-mysql-params, database lab-db

The examples use MySQL. Where PostgreSQL differs, the difference is given next to it. Replace names and IDs with your own wherever they differ.

## 1. RDS or a database on EC2

You can install MySQL yourself on an EC2 server, or let RDS run it for you. RDS is a managed service: AWS runs the server, the operating system and the database engine, and you connect to an endpoint.

|  | RDS | Database on EC2 |
| --- | --- | --- |
| **Who installs and patches** | AWS, in a maintenance window you choose | You, with apt or dnf |
| **Backups** | Automatic daily backups plus logs, restore to any second in the retention period | You write and schedule them (mysqldump, cron, S3) |
| **High availability** | Multi-AZ is a setting: a standby in another zone and automatic failover | You build replication and failover yourself |
| **Server access** | No SSH, no root on the host | Full root access |
| **Engine settings** | Through parameter groups; some settings are locked | Any setting in my.cnf or postgresql.conf |
| **Cost** | Higher per hour for the same size | Lower per hour, but your time goes into running it |
| **Good for** | Most apps, including Laravel and Next.js backends | Learning the engine itself, or versions and extensions RDS doesn't offer |

For real apps, start with RDS. Installing MySQL on EC2 once is still a good exercise for understanding what RDS does for you.

## 2. Choose the engine

- **MySQL:** the usual choice for Laravel and WordPress. Port 3306. Master user is often admin.
- **PostgreSQL:** strong for complex queries, JSON columns and extensions such as PostGIS. Port 5432. Master user is often postgres.
- **MariaDB:** a MySQL fork, mostly compatible. Pick MySQL unless you need MariaDB for a reason.
- **Aurora MySQL or Aurora PostgreSQL:** AWS's own engines with shared storage across three zones. More expensive and not needed for this lab.

Pick the newest major version the console offers unless your app needs an older one. Write the version down, because parameter groups are tied to it.

## 3. The plan

1. A security group db-sg that lets only the app servers in on the database port.
2. A DB subnet group with private subnets in two Availability Zones.
3. A custom parameter group, so you can change engine settings later.
4. The database itself, with no public access and its password kept in Secrets Manager.
5. A test connection from app-private, then from your laptop through Session Manager.

Nothing in this plan opens the database to the internet. The only way in is from a server inside lab-vpc that has the right security group.

## 4. Before you start

Check these parts of the lab:

1. lab-vpc has **Enable DNS hostnames** and **Enable DNS resolution** both on (VPC, select lab-vpc, Actions, Edit VPC settings). The RDS endpoint is a DNS name, so this matters.
2. private-subnet-1a exists and uses private-rt.
3. app-private is running with EC2-SSM-Role attached.
4. A second private subnet exists in another zone. RDS needs subnets in at least two Availability Zones, even for a single database.

If the load balancer guide already gave you private-subnet-1b, skip the rest of this section. Otherwise create it:

1. **VPC**, **Subnets**, **Create subnet**, **VPC ID:** lab-vpc.
2. **Subnet name:** private-subnet-1b. **Availability Zone:** ap-south-1b. **IPv4 subnet CIDR block:** 10.0.4.0/24.
3. Click **Create subnet**. Leave auto-assign public IP off.
4. **Route tables**, select private-rt, **Subnet associations**, **Edit subnet associations**, tick private-subnet-1b, **Save associations**.

## Step 1. Create the database security group

1. **EC2**, **Security Groups**, **Create security group**.
2. **Security group name:** db-sg. **Description:** Database access from app servers only. **VPC:** lab-vpc.
3. **Inbound rules**, **Add rule**: **Type** MYSQL/Aurora, **Port** 3306, **Source** Custom, type sg- and pick private-app-sg. For PostgreSQL choose **Type** PostgreSQL, port 5432.
4. If your app servers sit behind the load balancer in another security group (web-target-sg in the load balancer guide), add the same rule with that group as the source.
5. Leave the outbound rule as it is and click **Create security group**.

Never use 0.0.0.0/0 or My IP as the source here. To reach the database from your laptop, use Session Manager port forwarding (Step 7), which needs no change to db-sg.

## Step 2. Create the DB subnet group

A DB subnet group tells RDS which subnets it may place the database in.

1. **RDS**, **Subnet groups** (left menu), **Create DB subnet group**.
2. **Name:** lab-db-subnet-group. **Description:** Private subnets for lab databases. **VPC:** lab-vpc.
3. **Availability Zones:** tick ap-south-1a and ap-south-1b.
4. **Subnets:** tick 10.0.2.0/24 and 10.0.4.0/24. Make sure no public subnet is ticked.
5. Click **Create**.

If you later want subnets used only by databases, create two more private subnets (for example 10.0.5.0/24 in 1a and 10.0.6.0/24 in 1b) on a route table with no NAT route, and make a subnet group from those. The database never needs to reach the internet.

## Step 3. Create a parameter group

Every database uses a parameter group. The default one can't be edited, so create your own now and attach it when you create the database. Switching groups later needs a reboot.

1. **RDS**, **Parameter groups**, **Create parameter group**.
2. **Parameter group name:** lab-mysql-params. **Description:** Lab MySQL settings.
3. **Engine type:** MySQL Community. **Parameter group family:** the one that matches the version you'll pick, for example mysql8.4. **Type:** DB Parameter Group.
4. Click **Create**.
5. Open lab-mysql-params, **Edit**, search each name below, set the value, then **Save changes**.

| Parameter | Value | Why |
| --- | --- | --- |
| time_zone | Asia/Dhaka | Database times in your local zone (many teams keep UTC; choose one and stay with it) |
| slow_query_log | 1 | Log slow queries |
| long_query_time | 2 | A query slower than 2 seconds counts as slow |
| character_set_server | utf8mb4 | Full Unicode, including Bangla and emoji |
| collation_server | utf8mb4_unicode_ci | Matches Laravel's default |

For PostgreSQL, create a group in the postgres family instead, for example lab-postgres-params, and set timezone to Asia/Dhaka and log_min_duration_statement to 2000 (milliseconds). PostgreSQL already uses UTF-8 by default on RDS.

## Step 4. Create the database

1. **RDS**, **Databases**, **Create database**.
2. **Choose a database creation method:** Standard create (newer consoles call it Full configuration). Easy create hides the network settings you need here.
3. **Engine options:** MySQL. **Engine version:** the newest offered, matching your parameter group family.
4. **Templates:** Free tier if your account offers it, otherwise Dev/Test.
5. **Availability and durability:** Single-AZ DB instance deployment for the lab. Section 5 explains the Multi-AZ choices.
6. **DB instance identifier:** lab-db.
7. **Master username:** admin (postgres for PostgreSQL).
8. **Credentials management:** Managed in AWS Secrets Manager. RDS creates a strong password, stores it as a secret and can rotate it. Keep the default encryption key.
9. **DB instance class:** Burstable classes, db.t4g.micro or db.t3.micro.
10. **Storage type:** General Purpose SSD (gp3). **Allocated storage:** 20 GiB. Under **Storage autoscaling**, tick **Enable storage autoscaling** and set a maximum, for example 100 GiB.
11. **Connectivity, Compute resource:** Don't connect to an EC2 compute resource. The other option creates security groups for you; doing it by hand teaches you what they are.
12. **Network type:** IPv4. **Virtual private cloud (VPC):** lab-vpc. **DB subnet group:** lab-db-subnet-group.
13. **Public access:** No.
14. **VPC security group (firewall):** Choose existing. Remove default and pick db-sg.
15. **Availability Zone:** No preference. **Database port:** 3306 (5432 for PostgreSQL).
16. **Database authentication:** Password authentication.
17. **Monitoring:** keep the standard database monitoring the console offers. Turn Enhanced Monitoring off for the lab.
18. Open **Additional configuration**. **Initial database name:** labdb. Without a name here, RDS creates no database for your app.
19. **DB parameter group:** lab-mysql-params.
20. **Backup:** tick **Enable automated backups**, **Backup retention period** 7 days (the Free tier template may allow fewer). **Backup window:** choose a time, for example 20:00 to 20:30 UTC, which is 2:00 to 2:30 at night in Dhaka.
21. **Encryption:** leave **Enable encryption** ticked. It can't be turned on later without restoring a copy.
22. **Log exports:** tick Error log and Slow query log (PostgreSQL log for PostgreSQL) to send them to CloudWatch Logs.
23. **Maintenance:** leave **Enable auto minor version upgrade** on and choose a maintenance window outside your working hours.
24. **Deletion protection:** tick it for anything real. For the lab you can leave it off to make clean-up easier.
25. Click **Create database**. Creation takes several minutes. Wait until **Status** is **Available**.

When it is ready, open lab-db, **Connectivity and security** tab, and copy the **Endpoint**. It looks like lab-db.xxxxxxxxxxxx.ap-south-1.rds.amazonaws.com. This name stays the same after a failover, so your app always uses the endpoint and never an IP address.

## Step 5. Connect from the private server

Connect to app-private with Session Manager (EC2 console, select app-private, **Connect**, **Session Manager**, **Connect**), then install a client.

**Ubuntu 24.04:**

```bash
sudo apt update
sudo apt install -y mysql-client        # MySQL
sudo apt install -y postgresql-client   # PostgreSQL
```

**Amazon Linux 2023:**

```bash
sudo dnf install -y mariadb105          # MySQL-compatible client
sudo dnf install -y postgresql16        # PostgreSQL client
```

**Check the network path first.** This shows whether the security group lets you in, before any password is involved:

```
nc -zv lab-db.xxxxxxxxxxxx.ap-south-1.rds.amazonaws.com 3306
```

"succeeded" or "open" means the path works. A hang means a security group or subnet problem (section 9).

**Connect with TLS.** Download the RDS certificate bundle once, then connect:

```bash
curl -o ~/global-bundle.pem https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem
```

```bash
mysql -h lab-db.xxxxxxxxxxxx.ap-south-1.rds.amazonaws.com -P 3306 -u admin -p \
  --ssl-ca=/home/ubuntu/global-bundle.pem --ssl-mode=VERIFY_IDENTITY
```

PostgreSQL:

```bash
psql "host=lab-db.xxxxxxxxxxxx.ap-south-1.rds.amazonaws.com port=5432 dbname=labdb user=postgres sslmode=verify-full sslrootcert=/home/ubuntu/global-bundle.pem"
```

Type the master password when asked. Step 6 shows how to read it from Secrets Manager.

**Create a user for the app.** Don't let the app use the master user. In the mysql prompt:

```
CREATE USER 'appuser'@'10.0.%' IDENTIFIED BY 'a-long-random-password';
GRANT ALL PRIVILEGES ON labdb.* TO 'appuser'@'10.0.%';
SHOW GRANTS FOR 'appuser'@'10.0.%';
```

'10.0.%' means the user can log in only from addresses inside lab-vpc. In PostgreSQL:

```
CREATE USER appuser WITH PASSWORD 'a-long-random-password';
GRANT ALL PRIVILEGES ON DATABASE labdb TO appuser;
\c labdb
GRANT ALL ON SCHEMA public TO appuser;
```

**Point Laravel at it** in .env on app-private:

```
DB_CONNECTION=mysql
DB_HOST=lab-db.xxxxxxxxxxxx.ap-south-1.rds.amazonaws.com
DB_PORT=3306
DB_DATABASE=labdb
DB_USERNAME=appuser
DB_PASSWORD=a-long-random-password
MYSQL_ATTR_SSL_CA=/home/ubuntu/global-bundle.pem
```

Then run php artisan config:clear and php artisan migrate. For PostgreSQL use DB_CONNECTION=pgsql and DB_PORT=5432.

## Step 6. Keep the password in Secrets Manager

If you chose **Managed in AWS Secrets Manager** in Step 4, the master password is already a secret. Find it: select lab-db, **Configuration** tab, **Master credentials ARN**, or open **Secrets Manager** and look for a secret whose name starts with rds!db-.

**Read it in the console:** open the secret, **Retrieve secret value**.

**Read it from app-private.** First let the server's role read that one secret:

1. **IAM**, **Roles**, EC2-SSM-Role, **Add permissions**, **Create inline policy**, **JSON**.
2. Paste this, with the secret's real ARN from the console in place of the Resource value:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "arn:aws:secretsmanager:ap-south-1:<ACCOUNT_ID>:secret:rds!db-*"
    }
  ]
}
```

Then click **Next**, name the policy read-lab-db-secret and click **Create policy**.

Then on app-private:

```bash
sudo snap install aws-cli --classic
sudo apt install -y jq
aws secretsmanager get-secret-value --region ap-south-1 \
  --secret-id 'rds!db-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx' \
  --query SecretString --output text | jq -r .password
```

Keep the secret ID in single quotes: in bash, ! inside double quotes triggers history expansion and fails with "event not found". Amazon Linux 2023 already has the AWS CLI; install jq with sudo dnf install -y jq.

**Rotation:** RDS rotates a managed master password on a schedule, every 7 days by default (Secrets Manager, the secret, **Rotation** tab). After a rotation, anything that stored the old password stops working. So the app should log in as appuser, whose password you control, or read the secret at start-up instead of copying it into .env. You can also store appuser's password as its own secret ("Credentials for Amazon RDS database" type) and turn on rotation for it.

## Step 7. Connect from your laptop without opening the database

Session Manager can forward a local port through app-private to the database, so tools like MySQL Workbench, DBeaver or TablePlus work from your laptop. No security group change and no public access are needed, because the traffic reaches RDS from app-private, which db-sg already allows.

You need the AWS CLI and the Session Manager plugin on your laptop (the Session Manager guide covers installing them). Then:

```bash
aws ssm start-session --region ap-south-1 \
  --target <INSTANCE_ID_OF_APP_PRIVATE> \
  --document-name AWS-StartPortForwardingSessionToRemoteHost \
  --parameters '{"host":["lab-db.xxxxxxxxxxxx.ap-south-1.rds.amazonaws.com"],"portNumber":["3306"],"localPortNumber":["13306"]}'
```

Leave that window open. In another terminal, or in your database tool, connect to host 127.0.0.1, port 13306, user admin or appuser:

```bash
mysql -h 127.0.0.1 -P 13306 -u appuser -p labdb
```

For PostgreSQL use portNumber 5432 and a local port such as 15432.

The other way is an SSH tunnel through the public server (ssh -L 13306:\<ENDPOINT\>:3306 with ProxyJump), but it needs port 22 open. Session Manager doesn't.

## 5. Multi-AZ and read replicas

These solve two different problems. Multi-AZ keeps the database running when a zone or server fails. Read replicas spread read traffic across more servers.

|  | Multi-AZ DB instance | Multi-AZ DB cluster | Read replica |
| --- | --- | --- | --- |
| **What it creates** | One standby in another zone | Two readable standbys in two other zones | One or more extra copies, in this or another region |
| **Copying** | Synchronous | Semi-synchronous | Asynchronous; a few seconds behind is normal |
| **Can you read from it** | No, the standby is idle | Yes, through a reader endpoint | Yes, through its own endpoint |
| **Failover** | Automatic, same endpoint, usually a minute or two (the time varies) | Automatic, usually faster | Manual: you promote it to a standalone database |
| **Use it for** | Production uptime | Production uptime plus read scaling | Reports, heavy reads, a copy in another region |

**Turn on Multi-AZ for an existing database:**

1. **RDS**, **Databases**, select lab-db, **Modify**.
2. **Availability and durability:** Multi-AZ DB instance.
3. **Continue**, then **Apply immediately** or **Apply during the next scheduled maintenance window**, **Modify DB instance**.

**Test a failover:** select lab-db, **Actions**, **Reboot**, tick **Reboot with failover**. Watch the connection from app-private drop and come back on the same endpoint.

**Create a read replica:**

1. Automated backups must be on for the source (Step 4).
2. Select lab-db, **Actions**, **Create read replica**.
3. **DB instance identifier:** lab-db-replica. Same instance class, lab-db-subnet-group, **Public access** No, security group db-sg.
4. Click **Create read replica**. It gets its own endpoint. Point only read queries at it: Laravel supports this with separate read and write hosts in config/database.php.

To turn a replica into a normal database, select it, **Actions**, **Promote**. It stops copying from the source for good.

## 6. Backups and snapshots

**Automated backups** run every day in your backup window and keep transaction logs, so you can restore to any second in the retention period (1 to 35 days, see [Working with backups](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.html)). Setting retention to 0 turns them off and deletes them, so don't.

**Restore to a point in time:**

1. Select lab-db, **Actions**, **Restore to point in time**.
2. Choose **Latest restorable time** or a custom date and time.
3. **DB instance identifier:** lab-db-restored. Pick lab-db-subnet-group, db-sg and lab-mysql-params again; a restore does not copy them for you.
4. Click **Restore to point in time**.

A restore always makes a new database with a new endpoint. To switch your app over, change its DB_HOST, or rename the old instance and give the new one the old identifier, which gives it the old endpoint.

**Manual snapshots** stay until you delete them, even after the database is deleted. Take one before every risky change:

1. Select lab-db, **Actions**, **Take snapshot**.
2. **Snapshot name:** lab-db-before-upgrade. Click **Take snapshot**.

To restore one: **Snapshots**, select it, **Actions**, **Restore snapshot**, and fill in the same network settings as above. **Actions**, **Copy snapshot** puts a copy in another region for disaster recovery.

## 7. Monitoring

Open lab-db, **Monitoring** tab. The metrics to watch first:

| Metric | What it tells you | Worry when |
| --- | --- | --- |
| CPUUtilization | How busy the database is | It stays above 80% |
| CPUCreditBalance | Burst credits left on a t3 or t4g class | It falls toward zero; the database then slows down |
| FreeableMemory | Memory left | It keeps dropping or stays very low |
| FreeStorageSpace | Disk left | It is below about 10% of the allocated storage |
| DatabaseConnections | Open connections | It gets close to max_connections |
| ReadLatency, WriteLatency | Time per disk operation | It rises with no change in traffic |
| ReplicaLag | How many seconds a read replica is behind | It grows and doesn't recover |

**Set an alarm:**

1. **CloudWatch**, **Alarms**, **Create alarm**, **Select metric**.
2. **RDS**, **Per-Database Metrics**, tick lab-db FreeStorageSpace, **Select metric**.
3. **Conditions:** Lower than 2000000000 (bytes, about 2 GB). **Next**.
4. **Create new topic**, enter your email, **Create topic**, then **Next**, name the alarm lab-db-low-storage, **Create alarm**.
5. Confirm the subscription email AWS sends you.

Other places to look:

- **Logs and events** tab on lab-db: the error and slow query logs, and events such as failovers, backups and reboots.
- **CloudWatch Logs:** log groups /aws/rds/instance/lab-db/error and /aws/rds/instance/lab-db/slowquery, if you exported them in Step 4.
- **Database Insights** (the newer home of Performance Insights): which queries use the most database time.
- **RDS**, **Event subscriptions:** email on failover, low storage or a failed backup.

## 8. Costs, free tier and clean-up

Prices were not checked for this guide. Look up current prices for ap-south-1 on the RDS pricing page or in the AWS Pricing Calculator, and check which free tier offer your account has, because AWS changed the free tier for accounts opened from July 2025.

What RDS charges for:

- **Instance hours:** every hour the database runs. Multi-AZ doubles the instance (the standby is billed), and each read replica is billed as another database.
- **Storage:** per GB-month, charged even while the database is stopped.
- **Backup storage:** beyond the size of your database, plus all manual snapshots until you delete them.
- **Secrets Manager:** a charge per secret per month.
- **Data transfer:** traffic between zones, for example from app-private in 1a to a replica in 1b.
- **Public IPv4 address:** only if you turn on public access.

**Stopping:**  **Actions**, **Stop temporarily** pauses instance charges for up to 7 days. After 7 days AWS starts it again by itself, so a forgotten lab database comes back and keeps charging.

**Clean-up after practice, in this order:**

1. If deletion protection is on: select lab-db, **Modify**, untick **Enable deletion protection**, **Continue**, **Apply immediately**.
2. Delete any read replica first: select lab-db-replica, **Actions**, **Delete**.
3. Select lab-db, **Actions**, **Delete**. Untick **Create final snapshot** for a lab (tick it for anything you might need). Untick **Retain automated backups**. Tick the acknowledgement, type delete me, click **Delete**.
4. **Snapshots:** delete manual snapshots you don't need.
5. **Subnet groups:** delete lab-db-subnet-group. **Parameter groups:** delete lab-mysql-params.
6. **EC2**, **Security Groups:** delete db-sg once nothing uses it.
7. **Secrets Manager:** check that no rds!db- secret is left. A secret RDS manages is removed with the database; one you made yourself is not.
8. **CloudWatch:** delete alarms and log groups you no longer need.

## 9. Common errors

Commands to run first, on app-private:

```
nc -zv <ENDPOINT> 3306                 # can the server reach the database port
dig +short <ENDPOINT>                  # does the endpoint resolve to a 10.0.x.x address
mysql -h <ENDPOINT> -u appuser -p      # does the login work
```

| What you see | Usual cause and fix |
| --- | --- |
| Connection hangs, then times out | db-sg has no rule from the app server's security group, the port is wrong, or you are connecting from outside lab-vpc. Test with nc -zv from app-private. |
| Unknown MySQL server host, or could not translate host name | A typo in the endpoint, or DNS hostnames or DNS resolution is off on lab-vpc. |
| Access denied for user | Wrong password, or the user's host part doesn't match where you connect from. Check with SELECT user, host FROM mysql.user; as admin. |
| DB subnet group doesn't meet Availability Zone coverage requirement | The subnet group has subnets in only one zone. Add private-subnet-1b. |
| Unknown database labdb | Initial database name was left empty. Run CREATE DATABASE labdb; as admin. |
| Parameter change has no effect, status says pending-reboot | It is a static parameter, or the group was just attached. **Actions**, **Reboot**. |
| Too many connections | The app opens connections and never closes them, or the class is too small. Raise max_connections in the parameter group, use a bigger class, or put RDS Proxy in front. |
| Status Storage-full, writes fail | Out of disk. **Modify**, raise allocated storage, and turn on storage autoscaling. |
| SSL or certificate errors | Old or wrong CA bundle. Download global-bundle.pem again and point --ssl-ca or sslrootcert at it. |
| AccessDeniedException from Secrets Manager | EC2-SSM-Role has no permission for that secret, or the ARN in the policy is wrong. |
| bash: !db: event not found | The secret ID is in double quotes. Use single quotes. |
| App worked, then stopped a few days later | The managed master password was rotated and the old one is still in .env. Use appuser, or read the secret at start-up. |
| The database came back on by itself | A stopped database starts again after 7 days. Delete it if you are done. |

## 10. Quick reference

```bash
aws rds describe-db-instances --region ap-south-1 \
  --query "DBInstances[].[DBInstanceIdentifier,DBInstanceStatus,Endpoint.Address]" --output table
```

```bash
aws rds create-db-snapshot --region ap-south-1 \
  --db-instance-identifier lab-db --db-snapshot-identifier lab-db-manual-1
```

```bash
aws rds stop-db-instance  --region ap-south-1 --db-instance-identifier lab-db
aws rds start-db-instance --region ap-south-1 --db-instance-identifier lab-db
```

```bash
mysql -h <ENDPOINT> -u appuser -p labdb                  # MySQL
psql "host=<ENDPOINT> dbname=labdb user=appuser"         # PostgreSQL
```

Order to remember: security group, subnet group, parameter group, database with no public access, test the network path, then log in. Give the app its own user, keep passwords in Secrets Manager, and delete the lab database when you finish practising.

## 11. Related guides

These topics have their own guides, so this one only touches them:

- **Session Manager:** the role, the agent and the port forwarding used in Step 7.
- **Nginx:** the app server in front of this database.
- **Load balancer:** private-subnet-1b and web-target-sg, which this guide reuses.
- **Linux commands for AWS servers:** installing packages and editing .env on the server.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/rds/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/rds/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: S3 and CloudFront](01-s3-and-cloudfront.md) · [Phase index](README.md) · [Next: Secrets Manager →](03-secrets-manager.md)

<!-- /github-only -->
