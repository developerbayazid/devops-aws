<!-- github-only -->

[Home](../../README.md) / [Phase 3: Storage, databases and monitoring](README.md) / ElastiCache

[← Previous: DynamoDB](04-dynamodb.md) · [Phase index](README.md) · [Next: AWS Backup and snapshots →](06-aws-backup-and-snapshots.md)

<!-- /github-only -->

# ElastiCache

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/elasticache/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/elasticache/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 5 of 7** in Phase 3: Storage, databases and monitoring\
> **Know first:** RDS.\
> **Cost warning:** this lab has resources that bill by the hour. Do the clean-up the same day.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [Names used in this guide](#names-used-in-this-guide)
- [Part A: The basics](#part-a-the-basics)
  - [What a cache is and when to use one](#what-a-cache-is-and-when-to-use-one)
  - [Engines: Valkey, Redis OSS and Memcached](#engines-valkey-redis-oss-and-memcached)
  - [Serverless or node-based](#serverless-or-node-based)
  - [How it fits your lab](#how-it-fits-your-lab)
- [Part B: Network and access](#part-b-network-and-access)
  - [Step 1: Create the cache security group](#step-1-create-the-cache-security-group)
  - [Step 2: Create the cache subnet group](#step-2-create-the-cache-subnet-group)
  - [Step 3: Create users and a user group (access control)](#step-3-create-users-and-a-user-group-access-control)
- [Part C: Create the cache](#part-c-create-the-cache)
  - [Step 4: Option 1, a serverless cache](#step-4-option-1-a-serverless-cache)
  - [Step 5: Option 2, a node-based cache with a replica](#step-5-option-2-a-node-based-cache-with-a-replica)
- [Part D: Connect from app-private](#part-d-connect-from-app-private)
  - [Step 6: Install the client and test the connection](#step-6-install-the-client-and-test-the-connection)
  - [Step 7: Reach the cache from your laptop (optional)](#step-7-reach-the-cache-from-your-laptop-optional)
- [Part E: Use it from your app](#part-e-use-it-from-your-app)
  - [Step 8: Laravel sessions and query caching](#step-8-laravel-sessions-and-query-caching)
  - [Step 9: Node.js with node-redis](#step-9-nodejs-with-node-redis)
  - [Cache tips that prevent most problems](#cache-tips-that-prevent-most-problems)
- [Part F: Run it](#part-f-run-it)
  - [Step 10: Backups and snapshots](#step-10-backups-and-snapshots)
  - [Step 11: Failover with replicas (node-based)](#step-11-failover-with-replicas-node-based)
  - [Step 12: Monitoring in CloudWatch](#step-12-monitoring-in-cloudwatch)
  - [Step 13: Change and scale it later](#step-13-change-and-scale-it-later)
- [Part G: Costs, clean-up and fixes](#part-g-costs-clean-up-and-fixes)
  - [What costs money](#what-costs-money)
  - [Clean-up](#clean-up)
  - [Troubleshooting](#troubleshooting)
  - [Quick reference](#quick-reference)
  - [Related guides](#related-guides)

<!-- /github-only -->

This guide adds a managed Valkey cache to your Mumbai lab (ap-south-1). The cache sits in your private subnets, only **app-private** can reach it, and your app uses it for sessions and for caching database queries. You connect to the server with Session Manager, as in your other guides.

Engine versions below were checked on AWS's own ElastiCache docs on December 15, 2026. No prices are quoted; check the ElastiCache pricing page for Mumbai before you build.

### Names used in this guide

| Thing | Name | Notes |
| --- | --- | --- |
| Region | ap-south-1 (Mumbai) | Same as the rest of the lab |
| VPC | lab-vpc | 10.0.0.0/16 |
| Private subnets | private-subnet-1a, private-subnet-1b | 10.0.2.0/24 and 10.0.4.0/24 |
| App server | app-private | Security group private-app-sg, role EC2-SSM-Role |
| Cache security group | cache-sg | New in this guide |
| Cache subnet group | lab-cache-subnet-group | New in this guide |
| Cache users | default (turned off), appuser | New in this guide |
| User group | lab-cache-users | New in this guide |
| Serverless cache | lab-cache | Option 1 in Step 4 |
| Node-based cache | lab-cache-nodes | Option 2 in Step 5 |

## Part A: The basics

### What a cache is and when to use one

A cache is a fast in-memory key-value store that sits between your app and a slower source, usually the database. Reading a key from memory takes well under a millisecond, while a database query can take many milliseconds and uses database CPU. Data in a cache can disappear (when it expires, when memory is full, or after a failure), so the database stays the source of truth.

Good uses:

- **Caching query results:** the product list, a dashboard's totals, a user's profile. The app checks the cache first and only asks the database on a miss. This pattern is called cache-aside.
- **Sessions:** with two or more app servers behind lab-alb, every server sees the same session, so users stay logged in whichever server answers.
- **Counters and rate limits:** login attempts per IP, API calls per minute, page views.
- **Short-lived data:** one-time codes, locks, queue jobs, leaderboards.

Skip a cache when the data changes on every request, when the database is already fast enough, or when the app cannot tolerate slightly old data and you have no clear way to clear it when it changes.

### Engines: Valkey, Redis OSS and Memcached

ElastiCache offers three engines. Valkey is the open-source fork of Redis, run by the Linux Foundation. It speaks the same commands and works with the same client libraries (phpredis, Predis, node-redis, ioredis), so anything written for Redis works with it.

| Engine | Newest version on ElastiCache | Good for | Notes |
| --- | --- | --- | --- |
| Valkey | 9.2 (the newest the console offers; check it when you create the cache) | New caches, sessions, query caching, counters, pub/sub, replicas and failover | Where AWS puts new features. Priced lower than Redis OSS on AWS's pricing page. |
| Redis OSS | 7.1 | Existing apps already on ElastiCache for Redis | Standard support for Redis OSS 4 and 5 ended on January 31, 2026, and for 6 it ends on January 31, 2027. Older caches can be upgraded to Valkey. |
| Memcached | 1.6.22 | Plain key-value caching with many threads | No replicas, no backups, no persistence, no data types beyond strings. |

Use **Valkey** for this lab. Every step below assumes Valkey.

### Serverless or node-based

| Topic | Serverless | Node-based cluster |
| --- | --- | --- |
| Setup | Pick a name and network. No node sizes. | You choose node type, replica count and AZs. |
| Scaling | Automatic | Manual (change node type, add replicas or shards), optional Auto Scaling |
| High availability | Always spread across three AZs | Single-AZ, or Multi-AZ with replicas and automatic failover |
| Encryption in transit (TLS) | Always on | Your choice (turn it on) |
| Billing | Data stored (GB-hours) and requests (ECPUs). Valkey has a 100 MB minimum stored data charge; Redis OSS and Memcached have 1 GB. | Each node, per hour, used or not |
| Best for | New apps, spiky traffic, learning without sizing | Steady traffic, fine control, learning replicas and failover |

For the lab, Option 1 (serverless) is the quickest. Option 2 (node-based with one replica) teaches you replicas and failover. Build one, or build both and delete one afterwards.

### How it fits your lab

1. A user opens the site through lab-alb.
2. Nginx and the app on app-private handle the request.
3. The app asks the cache first on port 6379 over TLS.
4. On a miss, the app queries RDS (lab-db) and stores the result in the cache with an expiry time.

The cache has no public address. Only resources in cache-sg's allowed list can reach it.

## Part B: Network and access

### Step 1: Create the cache security group

1. **EC2**, **Security Groups**, **Create security group**.
2. **Security group name:** cache-sg. **Description:** Valkey from app servers only. **VPC:** lab-vpc.
3. **Inbound rules**, **Add rule**: Type **Custom TCP**, Port range 6379-6380, Source **Custom**, pick private-app-sg.
4. Leave the outbound rules as they are and click **Create security group**.

Port 6379 is the main cache port. Serverless caches also use 6380 for reads from replicas, so the range covers both. Never add 0.0.0.0/0 to this group.

### Step 2: Create the cache subnet group

A subnet group tells ElastiCache which subnets it may place the cache in. Use private subnets in two AZs.

1. If you don't have private-subnet-1b yet (it comes from your load balancer guide): **VPC**, **Subnets**, **Create subnet**, VPC lab-vpc, name private-subnet-1b, AZ ap-south-1b, CIDR 10.0.4.0/24. Then in **Route tables**, private-rt, **Subnet associations**, tick private-subnet-1b, **Save associations**.
2. **ElastiCache**, **Subnet groups** (under **Configurations**), **Create subnet group**.
3. **Name:** lab-cache-subnet-group. **Description:** Private subnets for the lab cache. **VPC ID:** lab-vpc.
4. Under **Selected subnets**, click **Manage**, tick private-subnet-1a and private-subnet-1b, and untick any public subnet.
5. Click **Create**.

### Step 3: Create users and a user group (access control)

Valkey uses access control lists (ACLs): each user has a name, a password and an access string that says which commands and keys it may use. ElastiCache attaches users to a cache through a user group. Every user group must contain a user whose user name is default, so you create one and turn it off. Anyone who connects without a valid user and password is then refused.

1. **ElastiCache**, **User management**, **Create user**.
2. **User ID:** lab-default-off. **User name:** default. **Engine:** Valkey. **Authentication mode:** Password, and set a long random password you won't use. **Access string:** off -@all. Click **Create**.
3. **Create user** again. **User ID:** appuser. **User name:** appuser. **Engine:** Valkey. **Authentication mode:** Password, at least 16 characters. **Access string:** on ~\* +@all. Click **Create**.
4. **User group management**, **Create user group**. **User group ID:** lab-cache-users. **Engine:** Valkey.
5. Add lab-default-off and appuser, then click **Create**.

Store appuser's password in Secrets Manager rather than in a file. Your [Secrets Manager guide](03-secrets-manager.md) shows how. For a tighter user later, change the access string, for example on ~app:\* +@read +@write +@connection limits appuser to keys that start with app: and to read, write and connection commands.

## Part C: Create the cache

### Step 4: Option 1, a serverless cache

1. **ElastiCache**, **Valkey caches**, **Create Valkey cache**.
2. **Deployment option:** Serverless. **Creation method:** New cache.
3. **Name:** lab-cache. **Description:** Lab cache for app-private.
4. **Default settings:** choose **Customize default settings**.
5. **Engine version:** the newest Valkey version offered.
6. **Connectivity:** VPC lab-vpc. **Subnets:** private-subnet-1a and private-subnet-1b. **Security groups:** remove the default group and add cache-sg.
7. **Encryption key:** leave the AWS owned key, or pick a KMS key if you made one.
8. **Access control:** User group access control list, lab-cache-users.
9. **Usage limits:** set a maximum data storage (for example 1 GB) and a maximum ECPU per second (for example 1000). These cap how far the cache scales, which caps the bill.
10. **Backup:** turn on **Enable automatic backups**, pick a backup window at night Dhaka time, and keep 1 day for the lab.
11. Add a tag Project = lab, then click **Create**.
12. Wait until **Status** is **Available**. Open lab-cache and copy the **Endpoint** (it ends in .serverless.aps1.cache.amazonaws.com) and the port, 6379.

### Step 5: Option 2, a node-based cache with a replica

1. **ElastiCache**, **Valkey caches**, **Create Valkey cache**.
2. **Deployment option:** Node-based cluster. **Creation method:** Cluster cache. **Cluster mode:** Disabled (one shard, simplest for apps).
3. **Name:** lab-cache-nodes. **Location:** AWS Cloud. Turn on **Multi-AZ** (automatic failover turns on with it).
4. **Engine version:** the newest Valkey version offered. **Port:** 6379. **Parameter group:** the default one for that version.
5. **Node type:** a small one such as cache.t4g.micro for the lab. **Number of replicas:** 1.
6. **Subnet group:** lab-cache-subnet-group. **Availability Zone placements:** primary in ap-south-1a, replica in ap-south-1b.
7. **Security:** turn on **Encryption at rest** and **Encryption in transit** (transit encryption mode Required). **Access control:** User group access control list, lab-cache-users. **Security groups:** cache-sg only.
8. **Backup:** enable automatic backups, retention 1 day, a night-time window. **Maintenance:** pick a window that doesn't overlap the backup window, and turn on **Auto upgrade minor versions**.
9. Click **Create** and wait until **Status** is **Available**.
10. Open lab-cache-nodes and copy the **Primary endpoint** (for writes and reads) and the **Reader endpoint** (reads only, spread across replicas).

## Part D: Connect from app-private

### Step 6: Install the client and test the connection

1. Connect to app-private: **EC2**, select app-private, **Connect**, **Session Manager**, **Connect**. Then switch to your user:

```bash
sudo -i -u ubuntu
```

2. Install a client with TLS support. On Ubuntu 24.04 the redis-tools package gives you redis-cli, which works with Valkey. The private server reaches the package mirrors through the NAT gateway.

```bash
sudo apt update
sudo apt install -y redis-tools netcat-openbsd
redis-cli --version
```

On Amazon Linux 2023, install Valkey's own client instead and use valkey-cli wherever this guide says redis-cli:

```bash
sudo dnf install -y valkey
valkey-cli --version
```

3. Check that the network path is open. Replace YOUR-CACHE-ENDPOINT with the endpoint you copied.

```
nc -zv YOUR-CACHE-ENDPOINT 6379
```

You should see succeeded. If it hangs, check cache-sg (Step 1) and that app-private uses private-app-sg.

4. Connect over TLS as appuser. The --askpass option asks for the password so it stays out of your shell history.

```bash
redis-cli -h YOUR-CACHE-ENDPOINT -p 6379 --tls --user appuser --askpass
```

5. Try a few commands at the prompt:

```
PING
SET hello "world" EX 60
GET hello
TTL hello
INCR page:views
DEL hello
QUIT
```

PING answers PONG, GET answers "world", and TTL counts down from 60. Then check that the turned-off default user is refused: connect without --user, and any command returns an authentication error.

6. Reading from replicas. On a serverless cache, connect to port 6380 and send READONLY before reads. On a node-based cache, use the Reader endpoint on port 6379.

```bash
redis-cli -h YOUR-CACHE-ENDPOINT -p 6380 --tls --user appuser --askpass
READONLY
GET page:views
```

### Step 7: Reach the cache from your laptop (optional)

For a quick look with a desktop tool, forward a local port through app-private with Session Manager, the same way the [RDS guide](02-rds.md) does for the database. Use the cache endpoint as the remote host and 6379 as both ports, then connect to localhost:

```bash
redis-cli -h localhost -p 6379 --tls --sni YOUR-CACHE-ENDPOINT --user appuser --askpass
```

If the client complains about the certificate name because you connect to localhost, add --insecure for this test only. Never use --insecure from the app.

## Part E: Use it from your app

### Step 8: Laravel sessions and query caching

1. On app-private, install the PHP Redis extension (it works with Valkey) and restart PHP-FPM. Ubuntu 24.04 ships PHP 8.3; change the version if yours differs.

```bash
sudo apt install -y php8.3-redis
sudo systemctl restart php8.3-fpm
php -m | grep redis
```

2. Edit the app's .env. The tls:// in front of the host makes phpredis use TLS.

```
REDIS_CLIENT=phpredis
REDIS_HOST=tls://YOUR-CACHE-ENDPOINT
REDIS_PORT=6379
REDIS_USERNAME=appuser
REDIS_PASSWORD=your-appuser-password
REDIS_DB=0
REDIS_CACHE_DB=0
REDIS_PREFIX=lab_
CACHE_STORE=redis
SESSION_DRIVER=redis
```

Keep REDIS_DB and REDIS_CACHE_DB at 0. Serverless caches (and any cluster-mode cache) only have database 0, and Laravel uses database 1 for the cache by default, which fails with a SELECT error. Use the primary endpoint for node-based caches. On Laravel 10 and older, the cache setting is CACHE_DRIVER instead of CACHE_STORE.

3. Reload the config and test:

```
php artisan config:clear
php artisan tinker
Cache::put('ping', 'pong', 60);
Cache::get('ping');
```

Tinker prints "pong". Log in to the site, then run KEYS lab\_\* in redis-cli on a test cache (never on a busy one) and you see session keys.

4. Cache a database query with an expiry time (here 10 minutes), and clear it when the data changes:

```
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\DB;

// Read: from the cache, or from the database on a miss
Cache::remember('products:all', 600, fn () => DB::table('products')->orderBy('name')->get());

// After a product is created, updated or deleted
Cache::forget('products:all');
```

### Step 9: Node.js with node-redis

1. In your Node.js app folder, install the client:

```bash
npm install redis
```

2. Set environment variables (for example in a systemd unit or a .env file loaded by your app). The rediss:// scheme, with two s letters, means TLS:

```
CACHE_URL=rediss://YOUR-CACHE-ENDPOINT:6379
CACHE_USER=appuser
CACHE_PASSWORD=your-appuser-password
```

3. Connect once when the app starts, and use the cache-aside pattern for queries:

```
import { createClient } from 'redis';

const cache = createClient({
  url: process.env.CACHE_URL,
  username: process.env.CACHE_USER,
  password: process.env.CACHE_PASSWORD,
});
cache.on('error', (err) => console.error('cache error', err));
await cache.connect();

export async function getProducts(db) {
  const hit = await cache.get('products:all');
  if (hit) return JSON.parse(hit);
  const rows = await db.query('SELECT id, name, price FROM products ORDER BY name');
  await cache.set('products:all', JSON.stringify(rows), { EX: 600 });
  return rows;
}

export async function clearProducts() {
  await cache.del('products:all');
}
```

For Express sessions, the connect-redis package stores sessions in the same client.

### Cache tips that prevent most problems

- **Name keys by what they hold:** products:all, user:42:profile, rate:login:10.0.1.5. It makes them easy to find and clear.
- **Always set an expiry time** on cached query results, even when you also clear them on change. A forgotten key then fixes itself.
- **Clear on write:** after the app changes data, delete the keys that hold it.
- **Don't use KEYS or FLUSHALL in production.** KEYS blocks the cache while it scans; use SCAN instead.
- **Treat the cache as optional:** if it is down, the app should fall back to the database rather than fail.

## Part F: Run it

### Step 10: Backups and snapshots

**Serverless (lab-cache):**

1. Automatic backups run in the window you set in Step 4.
2. For a manual backup: **ElastiCache**, **Valkey caches**, select lab-cache, **Actions**, **Back up**, name it lab-cache-manual-1, **Create backup**.
3. To restore: **Backups**, select the backup, **Restore**. This creates a new cache with a new endpoint, so point the app at it afterwards.

**Node-based (lab-cache-nodes):**

1. Automatic backups run daily and are kept for the retention days you set. ElastiCache takes them from a replica when there is one.
2. Manual backup: select lab-cache-nodes, **Actions**, **Back up**.
3. To restore, select the backup and choose **Restore**. You can also copy a backup, or export it to an S3 bucket in the same Region.
4. Manual backups stay until you delete them. Automatic ones are deleted with the cache unless you take a final backup.

Your [AWS Backup guide](06-aws-backup-and-snapshots.md) covers backups for the rest of the lab.

### Step 11: Failover with replicas (node-based)

With Multi-AZ on, if the primary node fails, ElastiCache promotes the replica in ap-south-1b to primary and points the Primary endpoint at it. Apps that use the Primary endpoint (not a node's own address) reconnect on their own after a short pause.

1. Before the test, keep a loop running on app-private that writes and reads a counter once a second:

```bash
export REDISCLI_AUTH='your-appuser-password'
while true; do date +%T; redis-cli -h YOUR-PRIMARY-ENDPOINT -p 6379 --tls --user appuser INCR failover:test; sleep 1; done
```

2. In the console: select lab-cache-nodes, open the shard (0001), select the primary node and choose **Failover primary**. Or from AWS CloudShell:

```bash
aws elasticache test-failover --region ap-south-1 --replication-group-id lab-cache-nodes --node-group-id 0001
```

3. Watch the loop: a few errors, then it carries on and the counter keeps its value.
4. Check **Events** in the ElastiCache console for the failover messages, and the cache's node list to see which node is now primary.
5. Press Ctrl+C to stop the loop, then run unset REDISCLI_AUTH.

Serverless caches handle this themselves across three AZs. There is nothing to configure or test.

### Step 12: Monitoring in CloudWatch

ElastiCache sends metrics to CloudWatch on its own. Find them in **CloudWatch**, **Metrics**, **All metrics**, **ElastiCache**, or on the cache's **Monitoring** tab. Your [CloudWatch guide](07-cloudwatch.md) shows how to build alarms and send them to the lab-alerts SNS topic.

| Metric | Cache type | What it tells you | Alarm idea |
| --- | --- | --- | --- |
| CacheHitRate | Both | Share of reads answered from the cache | Watch the trend; a drop means keys expire too soon or are cleared too often |
| ElastiCacheProcessingUnits | Serverless | ECPUs used, which is what you pay for | Near your ECPU limit for 15 minutes |
| BytesUsedForCache | Both | Data stored | Near your storage limit |
| ThrottledCmds | Serverless | Requests slowed because a limit was reached | Above 0 for 5 minutes |
| EngineCPUUtilization | Node-based | CPU used by the Valkey engine thread | Above 80% for 10 minutes |
| DatabaseMemoryUsagePercentage | Node-based | Memory in use | Above 85% |
| Evictions | Node-based | Keys removed because memory was full | Rising steadily |
| CurrConnections | Both | Open client connections | Sudden jump (connection leak in the app) |
| ReplicationLag | Node-based | Seconds the replica is behind the primary | Above 1 second |

For node-based caches, also get event emails: select lab-cache-nodes, **Modify**, **SNS notification topic**, pick lab-alerts, **Preview changes**, **Modify**. Failovers, node replacements and backup failures then arrive by email.

### Step 13: Change and scale it later

- **Serverless:** select lab-cache, **Modify**, raise or lower the usage limits. Nothing else to size.
- **Bigger nodes:** select lab-cache-nodes, **Modify**, change **Node type**, then apply now or in the maintenance window.
- **More replicas:** open the shard and choose **Add replica** (up to five per shard).
- **Engine upgrades:**  **Modify**, **Engine version**. Test the new version on a copy restored from a backup first.
- **Service updates:** AWS lists security patches under **Service updates**. Apply them in a quiet hour.

## Part G: Costs, clean-up and fixes

### What costs money

- Serverless: data stored per GB-hour (with the minimum charge per cache) and ECPUs per request.
- Node-based: each node per hour, primary and replica, whether used or not.
- Backups beyond the free backup storage for each cache, and backups you keep after deleting the cache.
- Data sent between AZs, for example from app-private in ap-south-1a to a node in ap-south-1b.

Prices were not checked for this guide. Look up Mumbai prices on the ElastiCache pricing page, and delete the cache after practice.

### Clean-up

1. In the app, set CACHE_STORE and SESSION_DRIVER back to file or database, and run php artisan config:clear.
2. **ElastiCache**, **Valkey caches**, select lab-cache, **Actions**, **Delete**. Choose whether to take a final backup, type the name, **Delete**.
3. Do the same for lab-cache-nodes.
4. **Backups**: delete the manual backups you no longer need.
5. **User group management**: delete lab-cache-users. Then **User management**: delete appuser and lab-default-off.
6. **Subnet groups**: delete lab-cache-subnet-group.
7. **EC2**, **Security Groups**: delete cache-sg.
8. Delete the appuser password from Secrets Manager if you stored it there.

### Troubleshooting

| What you see | Likely cause | Fix |
| --- | --- | --- |
| nc or redis-cli hangs, then times out | cache-sg doesn't allow private-app-sg, or app-private has another group | Fix the inbound rule in Step 1; check the server's security groups |
| Connection closed or reset right after connecting | Connecting without TLS to a cache that requires it | Add --tls, tls:// (Laravel) or rediss:// (Node.js) |
| NOAUTH or WRONGPASS errors | Wrong user or password, or no user given so the turned-off default user is used | Use --user appuser and the right password; check REDIS_USERNAME in .env |
| NOPERM errors | The command or key isn't allowed by appuser's access string | Widen the access string in User management, or use another key prefix |
| ERR SELECT is not allowed in cluster mode | App uses a database other than 0 on serverless or cluster mode | Set REDIS_DB=0 and REDIS_CACHE_DB=0, then php artisan config:clear |
| CROSSSLOT errors | One command touches several keys stored in different slots (serverless) | Split the command, or give the keys a shared tag such as {cart:42}:items |
| MOVED errors in redis-cli | Cluster-mode cache and the client doesn't follow redirects | Add -c to redis-cli; use a cluster-aware client in the app |
| Class Redis not found in Laravel | phpredis extension missing or PHP-FPM not restarted | Install php8.3-redis and restart php8.3-fpm |
| apt install hangs on app-private | No outbound internet | Check lab-nat is Available and private-rt has 0.0.0.0/0 to it |
| Users logged out at random | Sessions evicted (memory full) or expired | Raise the storage limit or node size; check Evictions |
| Cache hit rate stays low | Expiry too short, or keys cleared on every request | Raise the TTL; clear keys only when data changes |
| ThrottledCmds above 0 | Serverless ECPU limit reached | Raise the ECPU limit in Modify, or cut chatty commands |
| Short burst of errors, then fine | A failover or maintenance event | Check Events; make the app retry and fall back to the database |
| Can't delete the subnet group or security group | A cache still uses it | Delete the cache first, then try again |

### Quick reference

AWS CLI (from CloudShell or a server with permission), all in ap-south-1:

```bash
aws elasticache describe-serverless-caches --region ap-south-1
aws elasticache describe-replication-groups --region ap-south-1
aws elasticache describe-users --region ap-south-1
aws elasticache create-serverless-snapshot --region ap-south-1 --serverless-cache-name lab-cache --serverless-cache-snapshot-name lab-cache-manual-2
aws elasticache test-failover --region ap-south-1 --replication-group-id lab-cache-nodes --node-group-id 0001
aws elasticache delete-serverless-cache --region ap-south-1 --serverless-cache-name lab-cache
aws elasticache delete-replication-group --region ap-south-1 --replication-group-id lab-cache-nodes --final-snapshot-identifier lab-cache-nodes-final
```

redis-cli commands you will use most:

```
PING
SET key value EX 300
GET key
TTL key
DEL key
SCAN 0 MATCH products:* COUNT 100
INFO memory
DBSIZE
```

### Related guides

- [RDS on AWS, step by step](02-rds.md): the database behind the cache, and Session Manager port forwarding.
- [CloudWatch monitoring on AWS, step by step](07-cloudwatch.md): alarms, dashboards and the lab-alerts topic.
- [Secrets Manager guide](03-secrets-manager.md): storing the appuser password.
- [Nginx on AWS: setup guide for public and private servers](../02-website-on-ec2/01-nginx-public-and-private.md): the web server on app-private.
- [AWS load balancer setup guide](../02-website-on-ec2/05-load-balancer.md): private-subnet-1b and lab-alb.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/elasticache/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/elasticache/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: DynamoDB](04-dynamodb.md) · [Phase index](README.md) · [Next: AWS Backup and snapshots →](06-aws-backup-and-snapshots.md)

<!-- /github-only -->
