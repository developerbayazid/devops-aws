<!-- github-only -->

[Home](../../README.md) / [Phase 8: Observability and reliability](README.md) / Prometheus and Grafana

[← Previous: Serverless architecture](../07-serverless/03-serverless-architecture.md) · [Phase index](README.md) · [Next: Site reliability engineering (SRE) →](02-sre.md)

<!-- /github-only -->

# Prometheus and Grafana

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 1 of 2** in Phase 8: Observability and reliability\
> **Know first:** CloudWatch and Docker. Kubernetes helps.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. Metrics, logs and traces](#1-metrics-logs-and-traces)
  - [2. How Prometheus works](#2-how-prometheus-works)
- [Part A: Prometheus on EC2](#part-a-prometheus-on-ec2)
  - [Step 1. Create the IAM role for the monitoring server](#step-1-create-the-iam-role-for-the-monitoring-server)
  - [Step 2. Security groups](#step-2-security-groups)
  - [Step 3. Launch the monitoring server](#step-3-launch-the-monitoring-server)
  - [Step 4. Install node_exporter on each server](#step-4-install-node_exporter-on-each-server)
  - [Step 5. Expose Nginx metrics on app-private](#step-5-expose-nginx-metrics-on-app-private)
  - [Step 6. Install Prometheus on the monitoring server](#step-6-install-prometheus-on-the-monitoring-server)
  - [Step 7. Write prometheus.yml with fixed targets](#step-7-write-prometheusyml-with-fixed-targets)
  - [Step 8. Find servers automatically with EC2 service discovery](#step-8-find-servers-automatically-with-ec2-service-discovery)
  - [Step 9. Open the Prometheus web page through Session Manager](#step-9-open-the-prometheus-web-page-through-session-manager)
  - [Step 10. Basic PromQL](#step-10-basic-promql)
  - [Step 11. Recording rules and alert rules](#step-11-recording-rules-and-alert-rules)
  - [Step 12. Install Alertmanager and send alerts](#step-12-install-alertmanager-and-send-alerts)
- [Part B: Grafana](#part-b-grafana)
  - [Step 13. Install Grafana on the monitoring server](#step-13-install-grafana-on-the-monitoring-server)
  - [Step 14. Open Grafana and secure the admin account](#step-14-open-grafana-and-secure-the-admin-account)
  - [Step 15. Add Prometheus and CloudWatch as data sources](#step-15-add-prometheus-and-cloudwatch-as-data-sources)
  - [Step 16. Build your first dashboard](#step-16-build-your-first-dashboard)
  - [Step 17. Import community dashboards](#step-17-import-community-dashboards)
- [Part C: Kubernetes and AWS managed options](#part-c-kubernetes-and-aws-managed-options)
  - [Step 18. kube-prometheus-stack on Kubernetes](#step-18-kube-prometheus-stack-on-kubernetes)
  - [Step 19. Amazon Managed Service for Prometheus](#step-19-amazon-managed-service-for-prometheus)
  - [Step 20. Amazon Managed Grafana](#step-20-amazon-managed-grafana)
- [Part D: Security, troubleshooting and clean-up](#part-d-security-troubleshooting-and-clean-up)
  - [21. Security checklist](#21-security-checklist)
  - [22. Troubleshooting](#22-troubleshooting)
  - [23. Clean-up](#23-clean-up)
  - [24. Related guides](#24-related-guides)
  - [25. Quick reference](#25-quick-reference)

<!-- /github-only -->

This guide sets up metrics and dashboards for your AWS lab: Prometheus collects numbers from your servers and from Nginx, Alertmanager sends you an alert when something breaks, and Grafana draws the dashboards. Everything stays in the private subnet, and you reach the web pages through Session Manager, so no new port is opened to the internet. It uses the same names as your lab.

- **Region:** ap-south-1 (Mumbai)
- **VPC:** lab-vpc, 10.0.0.0/16, with public and private subnets and the NAT gateway lab-nat
- **App server:** app-private in private-subnet-1a, private IP 10.0.2.15 in the examples, security group private-app-sg, running Nginx
- **Load balancer:** lab-alb in front of app-private
- **New in this guide:** a monitoring server called monitoring in private-subnet-1a (10.0.2.20 in the examples), with the security group monitoring-sg and the role EC2-Monitoring-Role

Commands are for Ubuntu 24.04. Replace IPs and instance IDs with your own. Versions were checked on the official download pages on December 15, 2026: Prometheus 3.17.0 (long-term support line 3.13.7), Alertmanager 0.35.1, node_exporter 1.13.1, NGINX Prometheus Exporter 1.5.4, and Grafana 13 from the Grafana apt repository. When a newer version is out, change the version number in the download commands.

CloudWatch is covered in its own guide, [CloudWatch on AWS](../03-storage-databases-monitoring/07-cloudwatch.md), and Kubernetes in [Kubernetes](../05-containers/02-kubernetes-basics.md). This guide links to them instead of repeating them.

### 1. Metrics, logs and traces

| Kind | What it is | Example | Typical tool |
| --- | --- | --- | --- |
| Metrics | Numbers measured over time, cheap to store and fast to graph | CPU 72%, 340 requests per second | Prometheus, CloudWatch metrics |
| Logs | Text lines for single events, with full detail | A 502 line in the Nginx error log | CloudWatch Logs, Loki |
| Traces | The path of one request through several services, with timing for each step | A checkout request that spent 2 seconds in the database | AWS X-Ray, OpenTelemetry, Tempo |

Metrics tell you that something is wrong, logs tell you what happened, and traces tell you where the time went. Prometheus and Grafana handle metrics; Grafana can also show logs and traces from other sources.

### 2. How Prometheus works

- **Scraping:** Prometheus pulls metrics. Every 15 seconds (the scrape interval) it calls http://target:port/metrics on each target and stores what it gets. The target does not push anything.
- **Exporters:** small programs that turn a system's numbers into the /metrics format. node_exporter does this for Linux (CPU, memory, disk, network). The NGINX exporter does it for Nginx. Many apps expose /metrics themselves.
- **TSDB:** the time series database on the Prometheus server's own disk. Each series is a metric name plus labels, for example node_cpu_seconds_total{instance="app-private", mode="idle"}. Data is kept for 15 days by default.
- **PromQL:** the query language you use in the Prometheus web page, in Grafana panels and in alert rules.
- **Rules:** recording rules save the result of a slow query as a new series; alerting rules fire when a query is true for a set time.
- **Alertmanager:** a separate program that receives fired alerts, groups them, removes duplicates and sends email, SNS, Slack and so on.
- **Grafana:** reads from Prometheus (and CloudWatch and others) and draws dashboards.

Ports used in this guide:

| Program | Port | Runs on |
| --- | --- | --- |
| Prometheus | 9090 | monitoring |
| Alertmanager | 9093 | monitoring |
| Grafana | 3000 | monitoring |
| node_exporter | 9100 | every server you watch |
| NGINX exporter | 9113 | app-private |
| Nginx stub_status page | 8080, on 127.0.0.1 only | app-private |

## Part A: Prometheus on EC2

### Step 1. Create the IAM role for the monitoring server

The monitoring server needs Session Manager, read access to EC2 (to find servers automatically in Step 8) and read access to CloudWatch (for Grafana in Step 15).

1. IAM console, Roles, Create role. Trusted entity: AWS service, use case EC2.
2. Attach the managed policies AmazonSSMManagedInstanceCore and CloudWatchReadOnlyAccess.
3. Role name: EC2-Monitoring-Role. Create role.
4. Open the role, Add permissions, Create inline policy, JSON tab, paste the policy below, name it monitoring-discovery, and save.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DiscoverServersAndTags",
      "Effect": "Allow",
      "Action": [
        "ec2:DescribeInstances",
        "ec2:DescribeAvailabilityZones",
        "ec2:DescribeRegions",
        "ec2:DescribeTags",
        "tag:GetResources"
      ],
      "Resource": "*"
    }
  ]
}
```

If you plan to send alerts through SNS (Step 12, option B), add a second statement that allows sns:Publish on that one topic's ARN.

### Step 2. Security groups

**2.1 Create monitoring-sg.** EC2 console, Security Groups, Create security group. Name monitoring-sg, VPC lab-vpc. Add no inbound rules: you will reach Prometheus and Grafana through Session Manager, which needs no inbound port. Keep the default outbound rule.

**2.2 Let the monitoring server scrape app-private.** Edit the inbound rules of private-app-sg and add:

| Type | Port | Source | Why |
| --- | --- | --- | --- |
| Custom TCP | 9100 | monitoring-sg | node_exporter |
| Custom TCP | 9113 | monitoring-sg | NGINX exporter |

Never use 0.0.0.0/0 for these ports. /metrics pages show details about your server to anyone who can open them.

### Step 3. Launch the monitoring server

1. EC2 console, Launch instances. Name: monitoring.
2. Image: Ubuntu Server 24.04 LTS. Instance type: t3.small or larger (Prometheus and Grafana together want at least 2 GB of memory).
3. Key pair: lab-key, or none if you only use Session Manager.
4. Network settings, Edit: VPC lab-vpc, subnet private-subnet-1a, auto-assign public IP Disable, security group monitoring-sg.
5. Storage: 20 GB gp3. Prometheus data grows with the number of series and the retention time.
6. Advanced details, IAM instance profile: EC2-Monitoring-Role.
7. Tags: add Monitoring = enabled (used in Step 8). Add the same tag to app-private.
8. Launch, then connect with Session Manager (EC2 console, select monitoring, Connect, Session Manager, Connect).

Check that the NAT path works before you download anything:

```bash
curl -I https://github.com
```

### Step 4. Install node_exporter on each server

Do this on app-private and on monitoring. The commands are for x86 servers (amd64); on Graviton servers (t4g, m7g) use the linux-arm64 file instead.

```bash
cd /tmp
wget https://github.com/prometheus/node_exporter/releases/download/v1.13.1/node_exporter-1.13.1.linux-amd64.tar.gz
tar xzf node_exporter-1.13.1.linux-amd64.tar.gz
sudo mv node_exporter-1.13.1.linux-amd64/node_exporter /usr/local/bin/
sudo useradd --system --no-create-home --shell /usr/sbin/nologin node_exporter
node_exporter --version
```

Create the service file /etc/systemd/system/node_exporter.service (for example with sudo nano):

```ini
[Unit]
Description=Prometheus node_exporter
Wants=network-online.target
After=network-online.target

[Service]
User=node_exporter
Group=node_exporter
Type=simple
ExecStart=/usr/local/bin/node_exporter --web.listen-address=:9100
Restart=on-failure

[Install]
WantedBy=multi-user.target
sudo systemctl daemon-reload
sudo systemctl enable --now node_exporter
curl -s http://localhost:9100/metrics | grep node_load1
```

You should see lines such as node_load1 0.05. From the monitoring server, test the path through the security group:

```bash
curl -s http://10.0.2.15:9100/metrics | head
```

### Step 5. Expose Nginx metrics on app-private

**5.1 Turn on the stub_status page.** Nginx's built-in status page is what the exporter reads. Create /etc/nginx/conf.d/stub_status.conf on app-private:

```nginx
server {
    listen 127.0.0.1:8080;
    server_name localhost;

    location = /stub_status {
        stub_status;
        access_log off;
        allow 127.0.0.1;
        deny all;
    }
}
```

Then run:

```bash
sudo nginx -t
sudo systemctl reload nginx
curl http://127.0.0.1:8080/stub_status
```

The reply starts with "Active connections:". Because it listens on 127.0.0.1 only, nothing outside the server can open it.

**5.2 Install the NGINX Prometheus Exporter.**

```bash
cd /tmp
wget https://github.com/nginx/nginx-prometheus-exporter/releases/download/v1.5.4/nginx-prometheus-exporter_1.5.4_linux_amd64.tar.gz
tar xzf nginx-prometheus-exporter_1.5.4_linux_amd64.tar.gz
sudo mv nginx-prometheus-exporter /usr/local/bin/
sudo useradd --system --no-create-home --shell /usr/sbin/nologin nginx_exporter
nginx-prometheus-exporter --version
```

If the download gives 404, open the project's Releases page on GitHub and copy the exact file name for your version and CPU type.

Create /etc/systemd/system/nginx_exporter.service:

```ini
[Unit]
Description=NGINX Prometheus Exporter
Wants=network-online.target
After=network-online.target nginx.service

[Service]
User=nginx_exporter
Group=nginx_exporter
Type=simple
ExecStart=/usr/local/bin/nginx-prometheus-exporter --nginx.scrape-uri=http://127.0.0.1:8080/stub_status --web.listen-address=:9113
Restart=on-failure

[Install]
WantedBy=multi-user.target
sudo systemctl daemon-reload
sudo systemctl enable --now nginx_exporter
curl -s http://localhost:9113/metrics | grep -E "nginx_up|nginx_connections_active"
```

nginx_up 1 means the exporter can read Nginx. Its main metrics are nginx_up, nginx_connections_active, nginx_connections_accepted, nginx_connections_handled, nginx_connections_reading, nginx_connections_writing, nginx_connections_waiting and nginx_http_requests_total. stub_status has no status codes or response times; for those, use the Nginx logs in CloudWatch Logs or the ALB metrics in CloudWatch.

### Step 6. Install Prometheus on the monitoring server

```bash
sudo useradd --system --no-create-home --shell /usr/sbin/nologin prometheus
sudo mkdir -p /etc/prometheus/rules /var/lib/prometheus
cd /tmp
wget https://github.com/prometheus/prometheus/releases/download/v3.17.0/prometheus-3.17.0.linux-amd64.tar.gz
tar xzf prometheus-3.17.0.linux-amd64.tar.gz
cd prometheus-3.17.0.linux-amd64
sudo mv prometheus promtool /usr/local/bin/
sudo chown -R prometheus:prometheus /etc/prometheus /var/lib/prometheus
prometheus --version
```

Prefer the long-term support line (3.13.7 at the time of writing) if you want fewer upgrades; the steps are the same with that version number.

Create /etc/systemd/system/prometheus.service:

```ini
[Unit]
Description=Prometheus
Wants=network-online.target
After=network-online.target

[Service]
User=prometheus
Group=prometheus
Type=simple
ExecStart=/usr/local/bin/prometheus \
  --config.file=/etc/prometheus/prometheus.yml \
  --storage.tsdb.path=/var/lib/prometheus \
  --storage.tsdb.retention.time=15d \
  --web.listen-address=:9090 \
  --web.enable-lifecycle
ExecReload=/bin/kill -HUP $MAINPID
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

--web.enable-lifecycle lets you reload the config with an HTTP call. It is safe here only because port 9090 is not open to anyone (Step 2).

### Step 7. Write prometheus.yml with fixed targets

Start with fixed IP addresses so you can see each part work. Create /etc/prometheus/prometheus.yml:

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    env: lab
    region: ap-south-1

rule_files:
  - /etc/prometheus/rules/*.yml

alerting:
  alertmanagers:
    - static_configs:
        - targets: ["localhost:9093"]

scrape_configs:
  - job_name: prometheus
    static_configs:
      - targets: ["localhost:9090"]

  - job_name: node
    static_configs:
      - targets: ["localhost:9100"]
        labels:
          instance: monitoring
      - targets: ["10.0.2.15:9100"]
        labels:
          instance: app-private

  - job_name: nginx
    static_configs:
      - targets: ["10.0.2.15:9113"]
        labels:
          instance: app-private
```

Then run:

```bash
sudo chown -R prometheus:prometheus /etc/prometheus
promtool check config /etc/prometheus/prometheus.yml
sudo systemctl daemon-reload
sudo systemctl enable --now prometheus
curl -s http://localhost:9090/-/ready
```

promtool must say SUCCESS before you start or reload. The last command should print that the server is ready. YAML uses spaces, never tabs, and the indentation must match exactly.

After every later change to the config or the rules, check and reload without a restart:

```bash
promtool check config /etc/prometheus/prometheus.yml
sudo systemctl reload prometheus
```

### Step 8. Find servers automatically with EC2 service discovery

Fixed IPs break when you add servers or replace one. With EC2 service discovery, Prometheus asks the EC2 API (using the role from Step 1) for running servers with the tag Monitoring = enabled and scrapes each one's private IP. Replace the node job in prometheus.yml with:

```
  - job_name: node
    ec2_sd_configs:
      - region: ap-south-1
        port: 9100
        refresh_interval: 60s
        filters:
          - name: tag:Monitoring
            values: ["enabled"]
          - name: instance-state-name
            values: ["running"]
    relabel_configs:
      # use the Name tag as the instance label, instead of IP:port
      - source_labels: [__meta_ec2_tag_Name]
        target_label: instance
      # keep the Availability Zone and instance ID as labels
      - source_labels: [__meta_ec2_availability_zone]
        target_label: az
      - source_labels: [__meta_ec2_instance_id]
        target_label: instance_id
```

Check and reload as in Step 7. Any new server that has the tag, node_exporter running and monitoring-sg allowed on port 9100 now appears by itself within a minute. Servers in an Auto Scaling group get the tag if you add it to the launch template.

### Step 9. Open the Prometheus web page through Session Manager

On your laptop, with the AWS CLI and the Session Manager plugin installed (see your Session Manager guide), forward port 9090 of the monitoring server to your laptop:

```bash
aws ssm start-session --region ap-south-1 \
  --target <MONITORING_INSTANCE_ID> \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["9090"],"localPortNumber":["9090"]}'
```

Leave that window open and browse to http://localhost:9090. Open Status, then Target health: every target should be UP. If one is DOWN, the error column says why; see section 22.

### Step 10. Basic PromQL

Type these in the Query page and switch between Table and Graph. Two ideas cover most queries: a counter only goes up (it ends in \_total or \_seconds_total), so you wrap it in rate(...\[5m\]) to get a per-second speed; a gauge goes up and down (memory, connections), so you use it as it is.

| Question | Query |
| --- | --- |
| Which targets are up (1) or down (0)? | up |
| CPU used, percent, per server | 100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}\[5m\])) \* 100) |
| Memory used, percent | (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) \* 100 |
| Root disk used, percent | 100 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"} \* 100 |
| Load average, 1 minute | node_load1 |
| Network received, bytes per second | rate(node_network_receive_bytes_total{device!="lo"}\[5m\]) |
| Nginx requests per second | rate(nginx_http_requests_total\[5m\]) |
| Nginx open connections | nginx_connections_active |
| Top 3 servers by CPU | topk(3, 100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}\[5m\])) \* 100)) |
| Disk full within 24 hours at the current rate? | predict_linear(node_filesystem_avail_bytes{mountpoint="/"}\[6h\], 24 \* 3600) \< 0 |

Labels in curly braces filter series: = equals, != not equal, =~ matches a regex, !~ does not match. avg by (instance) adds up across CPU cores and keeps one line per server.

### Step 11. Recording rules and alert rules

Create /etc/prometheus/rules/lab-rules.yml:

```yaml
groups:
  - name: lab-recording
    rules:
      - record: instance:cpu_used:percent
        expr: 100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)
      - record: instance:memory_used:percent
        expr: (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100

  - name: lab-alerts
    rules:
      - alert: InstanceDown
        expr: up == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "{{ $labels.instance }} ({{ $labels.job }}) is not answering"
          description: "Prometheus could not scrape this target for 2 minutes."

      - alert: HighCpu
        expr: instance:cpu_used:percent > 85
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "High CPU on {{ $labels.instance }}"
          description: "CPU has been above 85% for 10 minutes. Now: {{ $value }}%"

      - alert: HighMemory
        expr: instance:memory_used:percent > 90
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "High memory on {{ $labels.instance }}"

      - alert: DiskAlmostFull
        expr: node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"} * 100 < 15
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Root disk below 15% free on {{ $labels.instance }}"

      - alert: NginxDown
        expr: nginx_up == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Nginx is not answering on {{ $labels.instance }}"
```

Then run:

```bash
sudo chown prometheus:prometheus /etc/prometheus/rules/lab-rules.yml
promtool check rules /etc/prometheus/rules/lab-rules.yml
sudo systemctl reload prometheus
```

The web page's Alerts tab shows each rule as Inactive, Pending (true, but not yet for the "for" time) or Firing. A recording rule's name is a new metric you can query, which keeps dashboards fast. In alert text, {{ $labels.instance }} inserts the server's name and {{ $value }} the current number ([Prometheus alert templating](https://prometheus.io/docs/prometheus/latest/configuration/template_examples/)).

### Step 12. Install Alertmanager and send alerts

```bash
sudo useradd --system --no-create-home --shell /usr/sbin/nologin alertmanager
sudo mkdir -p /etc/alertmanager /var/lib/alertmanager
cd /tmp
wget https://github.com/prometheus/alertmanager/releases/download/v0.35.1/alertmanager-0.35.1.linux-amd64.tar.gz
tar xzf alertmanager-0.35.1.linux-amd64.tar.gz
sudo mv alertmanager-0.35.1.linux-amd64/alertmanager alertmanager-0.35.1.linux-amd64/amtool /usr/local/bin/
alertmanager --version
```

**Option A: email.** Amazon SES works well from AWS: verify your sender address in SES (ap-south-1), create SMTP credentials in the SES console, and use them below. A Gmail app password also works. Create /etc/alertmanager/alertmanager.yml:

```yaml
global:
  resolve_timeout: 5m

route:
  receiver: email-me
  group_by: ["alertname", "instance"]
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  routes:
    - matchers: ['severity="critical"']
      receiver: email-me
      repeat_interval: 1h

receivers:
  - name: email-me
    email_configs:
      - to: you@example.com
        from: alerts@example.com
        smarthost: email-smtp.ap-south-1.amazonaws.com:587
        auth_username: YOUR_SES_SMTP_USERNAME
        auth_password: YOUR_SES_SMTP_PASSWORD
        require_tls: true
        send_resolved: true

inhibit_rules:
  - source_matchers: ['severity="critical"']
    target_matchers: ['severity="warning"']
    equal: ["instance"]
```

**Option B: Amazon SNS.** Create an SNS topic (for example lab-alerts) with an email or SMS subscription, allow sns:Publish on it in EC2-Monitoring-Role, and use this receiver instead. Alertmanager signs the request with the server's role, so no keys are stored:

```
receivers:
  - name: sns-alerts
    sns_configs:
      - topic_arn: arn:aws:sns:ap-south-1:<ACCOUNT_ID>:lab-alerts
        sigv4:
          region: ap-south-1
        subject: "Lab alert"
        send_resolved: true
```

Then point route.receiver at sns-alerts. Lock the file down, because it may hold a password:

```bash
sudo chown -R alertmanager:alertmanager /etc/alertmanager /var/lib/alertmanager
sudo chmod 640 /etc/alertmanager/alertmanager.yml
amtool check-config /etc/alertmanager/alertmanager.yml
```

Create /etc/systemd/system/alertmanager.service:

```ini
[Unit]
Description=Prometheus Alertmanager
Wants=network-online.target
After=network-online.target

[Service]
User=alertmanager
Group=alertmanager
Type=simple
ExecStart=/usr/local/bin/alertmanager \
  --config.file=/etc/alertmanager/alertmanager.yml \
  --storage.path=/var/lib/alertmanager \
  --web.listen-address=:9093 \
  --cluster.listen-address=
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

The empty --cluster.listen-address turns off clustering, which you don't need with one Alertmanager.

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now alertmanager
amtool alert add TestAlert severity=warning instance=test --alertmanager.url=http://localhost:9093
```

The test alert should reach your inbox or SNS topic within about a minute. For a real test, stop node_exporter on app-private (sudo systemctl stop node_exporter); InstanceDown fires after 2 minutes. Start it again and you get a resolved message.

## Part B: Grafana

### Step 13. Install Grafana on the monitoring server

These are the commands from Grafana's own install page for Debian and Ubuntu:

```bash
sudo apt-get install -y apt-transport-https wget gnupg
sudo mkdir -p /etc/apt/keyrings
sudo wget -O /etc/apt/keyrings/grafana.asc https://apt.grafana.com/gpg-full.key
sudo chmod 644 /etc/apt/keyrings/grafana.asc
echo "deb [signed-by=/etc/apt/keyrings/grafana.asc] https://apt.grafana.com stable main" | sudo tee -a /etc/apt/sources.list.d/grafana.list
sudo apt-get update
sudo apt-get install -y grafana
sudo systemctl daemon-reload
sudo systemctl enable --now grafana-server
curl -I http://localhost:3000/login
```

Grafana listens on port 3000. Its settings are in /etc/grafana/grafana.ini and its logs in /var/log/grafana/grafana.log. Future upgrades come with sudo apt-get upgrade.

### Step 14. Open Grafana and secure the admin account

Forward port 3000 the same way as in Step 9 (you can run both forwards at once in two windows):

```bash
aws ssm start-session --region ap-south-1 \
  --target <MONITORING_INSTANCE_ID> \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["3000"],"localPortNumber":["3000"]}'
```

1. Browse to http://localhost:3000. Sign in with admin and admin.
2. Grafana asks for a new password at once. Set a strong one and keep it in your password manager.
3. Administration, Users and access, Users: create a personal account with the Admin role for daily use.

Self sign-up and anonymous access are off by default. Keep them off.

### Step 15. Add Prometheus and CloudWatch as data sources

**Prometheus:**

1. Connections, Data sources, Add data source, Prometheus.
2. Prometheus server URL: http://localhost:9090 (Grafana runs on the same server).
3. Scrape interval (under Interval behaviour): 15s, the same as prometheus.yml.
4. Save and test. It should say the API was queried successfully.

**CloudWatch:**

1. Connections, Data sources, Add data source, CloudWatch.
2. Authentication provider: AWS SDK Default. Grafana then uses EC2-Monitoring-Role, so no access keys are stored.
3. Default region: ap-south-1.
4. Save and test.

Now one dashboard can show your server metrics from Prometheus next to AWS metrics from CloudWatch, such as lab-alb request counts, RDS CPU or NAT gateway traffic. What each CloudWatch metric means is in the [CloudWatch guide](../03-storage-databases-monitoring/07-cloudwatch.md).

### Step 16. Build your first dashboard

1. Dashboards, New, New dashboard, Add visualization, choose the Prometheus data source.
2. Switch the query editor from Builder to Code and paste: instance:cpu_used:percent (the recording rule from Step 11).
3. Visualization: Time series. Panel title: CPU used. Under Standard options set Unit to Percent (0-100), Min 0, Max 100.
4. Thresholds: green base, orange at 70, red at 85. Set Show thresholds to As lines.
5. Legend: Mode List, Values Last and Max. Click Back to dashboard.
6. Add, Visualization for each of these panels:
   - **Memory used:** instance:memory_used:percent, Time series, unit Percent (0-100).
   - **Root disk used:** 100 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"} \* 100, Gauge, unit Percent (0-100).
   - **Targets up:** sum(up), Stat. Compare it with count(up) to see if any are down.
   - **Nginx requests per second:** rate(nginx_http_requests_total\[5m\]), Time series, unit requests/sec (rps).
   - **Nginx active connections:** nginx_connections_active, Time series.
   - **lab-alb requests (CloudWatch):** choose the CloudWatch data source, Metrics, namespace AWS/ApplicationELB, metric RequestCount, statistic Sum, dimension LoadBalancer = your lab-alb (app/lab-alb/...). Time series.
7. Drag panels to arrange them. Save dashboard, name it Lab overview, folder Lab.
8. Set the time picker to Last 6 hours and auto-refresh to 30s, then save again so they stick.

Group related panels with Add, Row (for example a Servers row and an Nginx row). To filter by server, add a dashboard variable: Dashboard settings, Variables, New variable, type Query, name instance, query label_values(up, instance). Grafana's help page for template variables shows how to use it in each panel's query.

### Step 17. Import community dashboards

You don't need to build everything yourself. Thousands of ready dashboards are on grafana.com/grafana/dashboards.

1. Dashboards, New, Import.
2. Enter dashboard ID 1860 (Node Exporter Full) and click Load.
3. Pick your Prometheus data source and click Import.

For Nginx, search the dashboards site for "NGINX Prometheus Exporter" and pick one whose description says it uses the nginx\_ metrics from the official exporter (the exporter's GitHub repository also ships one as a JSON file you can upload on the same Import page). A dashboard built for a different exporter shows "No data". Treat imported dashboards as a starting point: delete panels you don't use, and save your own copy before you change it.

## Part C: Kubernetes and AWS managed options

### Step 18. kube-prometheus-stack on Kubernetes

On a Kubernetes cluster you don't install each part by hand. The kube-prometheus-stack Helm chart installs the Prometheus Operator, Prometheus, Alertmanager, Grafana, node_exporter on every node (as a DaemonSet), kube-state-metrics (objects such as pods and deployments) and a set of ready dashboards and alerts. Cluster setup, kubectl and Helm are in the [Kubernetes guide](../05-containers/02-kubernetes-basics.md).

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace
kubectl get pods -n monitoring
```

Get the Grafana admin password and open Grafana and Prometheus on your laptop:

```bash
kubectl get secret -n monitoring monitoring-grafana -o jsonpath="{.data.admin-password}" | base64 -d; echo
kubectl port-forward -n monitoring svc/monitoring-grafana 3000:80
kubectl port-forward -n monitoring svc/monitoring-kube-prometheus-prometheus 9090:9090
```

The names start with monitoring because that is the release name in helm install. To scrape your own app, give its Service a port named metrics and create a ServiceMonitor. The label release: monitoring is how this chart's Prometheus finds it:

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: myapp
  namespace: default
  labels:
    release: monitoring
spec:
  selector:
    matchLabels:
      app: myapp
  endpoints:
    - port: metrics
      path: /metrics
      interval: 30s
```

Settings go in a values file (helm upgrade monitoring prometheus-community/kube-prometheus-stack -n monitoring -f values.yaml). On EKS, give Prometheus and Grafana persistent volumes (this needs the EBS CSI driver), or their data is lost when a pod moves. Change the Grafana admin password in the values file or in Grafana itself.

### Step 19. Amazon Managed Service for Prometheus

Amazon Managed Service for Prometheus (AMP) stores your metrics for you, so you don't manage disks, retention or upgrades for the database. It is available in ap-south-1. It takes data by remote write from your own Prometheus (or from an AWS managed collector on EKS) and answers the same PromQL queries. You pay by use; check its pricing page before you leave it running.

1. Amazon Prometheus console (ap-south-1), Create workspace, alias lab-metrics. Copy the workspace ID.
2. Attach the managed policy AmazonPrometheusRemoteWriteAccess to EC2-Monitoring-Role.
3. Add this block to prometheus.yml at the top level, then check and reload as in Step 7:

```yaml
remote_write:
  - url: https://aps-workspaces.ap-south-1.amazonaws.com/workspaces/<WORKSPACE_ID>/api/v1/remote_write
    queue_config:
      max_samples_per_send: 1000
      max_shards: 200
      capacity: 2500
    sigv4:
      region: ap-south-1
```

Your local Prometheus keeps working and also sends a copy of every sample to AMP. To read from AMP in Grafana, add a Prometheus data source whose URL is the workspace's query endpoint (https://aps-workspaces.ap-south-1.amazonaws.com/workspaces/\<WORKSPACE_ID\>) with SigV4 authentication turned on, region ap-south-1; the role then also needs AmazonPrometheusQueryAccess.

### Step 20. Amazon Managed Grafana

Amazon Managed Grafana (AMG) runs Grafana for you, with sign-in through AWS IAM Identity Center or SAML. Points to know for your lab:

- AWS's endpoint list checked on December 15, 2026 does not include ap-south-1. The closest Region that offers it is Singapore (ap-southeast-1). A workspace there can still read your Mumbai data, because each data source names its own Region.
- Creating a workspace: Grafana version, authentication (IAM Identity Center is easiest for one person), permission type Service managed, then tick the data sources you want (Amazon Managed Service for Prometheus, CloudWatch). After it is ACTIVE, assign your Identity Center user and make it Admin.
- AMG reaches AWS data sources through their public APIs. To reach your own Prometheus on the monitoring server, you would have to connect the workspace to lab-vpc; AMP is the simpler pairing.
- It is billed per active user; check the pricing page first.

For learning, the self-hosted setup in Parts A and B teaches you more and costs only the monitoring server. AMP and AMG are worth it when you have many servers or clusters and don't want to run the monitoring stack yourself.

## Part D: Security, troubleshooting and clean-up

### 21. Security checklist

- **No public access:** the monitoring server has no public IP, and monitoring-sg has no inbound rules. You reach ports 9090, 9093 and 3000 only through Session Manager port forwarding.
- **Exporters:** ports 9100 and 9113 on other servers allow only monitoring-sg as the source. stub_status listens on 127.0.0.1 only.
- **Prometheus and Alertmanager have no login by default:** anyone who reaches port 9090 can read every metric and, with --web.enable-lifecycle, reload or stop the server. That is why the ports stay closed.
- **Grafana:** change the admin password, use personal accounts, keep sign-up and anonymous access off.
- **If you must open Grafana to a browser without Session Manager:** put it behind lab-alb with an HTTPS listener (see your SSL and load balancer guides), allow port 3000 on monitoring-sg only from the ALB's security group, and set root_url in grafana.ini to the HTTPS address. Never open 3000 or 9090 to 0.0.0.0/0.
- **Keys:** use the instance role for EC2 discovery, CloudWatch, SNS and AMP. Don't put access keys in config files.
- **Patching:** run sudo apt-get upgrade for Grafana, and replace the Prometheus, Alertmanager and exporter binaries when a security release comes out.

### 22. Troubleshooting

Commands to run first on the monitoring server:

```bash
systemctl status prometheus alertmanager grafana-server --no-pager
sudo journalctl -u prometheus -n 50 --no-pager
promtool check config /etc/prometheus/prometheus.yml
curl -s http://localhost:9090/api/v1/targets | grep -o '"health":"[a-z]*"' | sort | uniq -c
curl -s http://10.0.2.15:9100/metrics | head -3
sudo ss -tlnp | grep -E ':9090|:9093|:3000'
```

| What you see | Usual cause and fix |
| --- | --- |
| Target DOWN with "context deadline exceeded" | The security group or route blocks the port. Check private-app-sg allows 9100 or 9113 from monitoring-sg, and that both servers are in lab-vpc. |
| Target DOWN with "connection refused" | The network is fine but the exporter is not running or listens on another port. Run systemctl status node_exporter and ss -tlnp on that server. |
| Prometheus will not start after a config change | YAML error. Run promtool check config; look for tabs or wrong indentation. journalctl -u prometheus shows the line. |
| "permission denied" on /var/lib/prometheus | Wrong owner. Run sudo chown -R prometheus:prometheus /var/lib/prometheus /etc/prometheus. |
| EC2 discovery finds no targets | The server is missing the tag Monitoring = enabled, is not running, or the role lacks ec2:DescribeInstances. Status, Service discovery in the web page shows what was found. |
| EC2 discovery error "no EC2 IMDS role found" | EC2-Monitoring-Role is not attached to the monitoring server. Attach it with Actions, Security, Modify IAM role. |
| Downloads hang on the monitoring server | No NAT path. Check private-subnet-1a's route table has 0.0.0.0/0 to lab-nat and that lab-nat is Available. |
| nginx_up is 0 | The exporter cannot read stub_status. Run curl http://127.0.0.1:8080/stub_status on app-private and check the stub_status.conf file and nginx -t. |
| Rules not loaded or alerts tab empty | The rule file path doesn't match rule_files, or promtool check rules fails. Fix it and reload. |
| Alert fires in Prometheus but no email arrives | Check Status in the Alertmanager page (port 9093) and journalctl -u alertmanager. Usual causes: wrong SMTP credentials, SES sender not verified, or SES still in sandbox (recipients must be verified too). |
| Grafana "Bad Gateway" or failed test for Prometheus | The URL is wrong or Prometheus is down. On the same server use http://localhost:9090, not the public or ALB address. |
| Grafana CloudWatch test fails with access denied | The role lacks CloudWatchReadOnlyAccess, or the authentication provider is not AWS SDK Default. |
| Panels show "No data" | Time range too short, wrong data source, or the metric name is different (common with imported dashboards). Run the query in Prometheus first. |
| Port forward opens but the browser can't connect | The service is not listening on that port, or the local port is already used on your laptop. Pick another localPortNumber. |
| Disk fills up on the monitoring server | Too many series or too long retention. Lower --storage.tsdb.retention.time, add --storage.tsdb.retention.size=10GB, or grow the EBS volume. |
| Remote write to AMP gives 403 | The role lacks AmazonPrometheusRemoteWriteAccess, or the region in sigv4 does not match the URL. |

### 23. Clean-up

When you finish practising, stop or terminate the monitoring server so it stops costing money, delete any AMP or AMG workspace you created, and remove the 9100 and 9113 rules from private-app-sg if no monitoring server is left. On Kubernetes, run helm uninstall monitoring -n monitoring; the chart's custom resource definitions stay behind and can be deleted with kubectl if you want a clean cluster.

### 24. Related guides

- [**CloudWatch**](../03-storage-databases-monitoring/07-cloudwatch.md)**:** AWS metrics, logs, alarms and the CloudWatch agent.
- [**Kubernetes**](../05-containers/02-kubernetes-basics.md)**:** clusters, kubectl and Helm, used in Step 18.
- [**Nginx on AWS**](../02-website-on-ec2/01-nginx-public-and-private.md)**:** the Nginx setup on app-private that this guide monitors.
- **Session Manager:** the plugin, the role and port forwarding, used in Steps 9 and 14.
- **Load balancer and SSL:** putting Grafana behind lab-alb with HTTPS.
- [**Linux commands for AWS EC2 servers**](../01-foundations/02-linux-commands-for-ec2.md)**:** systemctl, journalctl, ss and file permissions.

### 25. Quick reference

```bash
promtool check config /etc/prometheus/prometheus.yml   # check before every reload
promtool check rules /etc/prometheus/rules/*.yml
sudo systemctl reload prometheus                       # apply config and rules
amtool check-config /etc/alertmanager/alertmanager.yml
sudo systemctl restart alertmanager
sudo systemctl restart grafana-server
curl -s http://localhost:9090/-/ready                  # Prometheus ready?
curl -s http://localhost:9100/metrics | head           # node_exporter working?
curl -s http://localhost:9113/metrics | grep nginx_up  # NGINX exporter working?
aws ssm start-session --target <ID> --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["3000"],"localPortNumber":["3000"]}'   # open Grafana
```

Order to remember: role and security groups, exporters on each server, Prometheus with fixed targets, then EC2 discovery, rules and Alertmanager, then Grafana with Prometheus and CloudWatch data sources. Keep every monitoring port private and reach it through Session Manager.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Serverless architecture](../07-serverless/03-serverless-architecture.md) · [Phase index](README.md) · [Next: Site reliability engineering (SRE) →](02-sre.md)

<!-- /github-only -->
