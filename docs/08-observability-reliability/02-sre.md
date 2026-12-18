<!-- github-only -->

[Home](../../README.md) / [Phase 8: Observability and reliability](README.md) / Site reliability engineering (SRE)

[← Previous: Prometheus and Grafana](01-prometheus-and-grafana.md) · [Phase index](README.md) · [Next: AWS WAF and Shield →](../09-security-networking/01-waf-and-shield.md)

<!-- /github-only -->

# Site reliability engineering (SRE)

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 2 of 2** in Phase 8: Observability and reliability\
> **Know first:** CloudWatch and the load balancer guide.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Part A: The ideas](#part-a-the-ideas)
  - [1. What SRE is](#1-what-sre-is)
  - [2. SLI, SLO and SLA](#2-sli-slo-and-sla)
  - [3. Error budgets](#3-error-budgets)
  - [4. Toil](#4-toil)
  - [5. On-call and incident response](#5-on-call-and-incident-response)
  - [6. Blameless postmortems](#6-blameless-postmortems)
- [Part B: Hands-on on your lab](#part-b-hands-on-on-your-lab)
  - [Step 1. Check what you need](#step-1-check-what-you-need)
  - [Step 2. Write the SLO document](#step-2-write-the-slo-document)
  - [Step 3. Send steady test traffic](#step-3-send-steady-test-traffic)
  - [Step 4. Graph the availability SLI with metric math](#step-4-graph-the-availability-sli-with-metric-math)
  - [Step 5. Create the availability SLO in CloudWatch](#step-5-create-the-availability-slo-in-cloudwatch)
  - [Step 6. Alert on burn rate](#step-6-alert-on-burn-rate)
  - [Step 7. The same fast-burn alert as a plain metric math alarm](#step-7-the-same-fast-burn-alert-as-a-plain-metric-math-alarm)
  - [Step 8. Add a latency SLO](#step-8-add-a-latency-slo)
  - [Step 9. Build the SLO dashboard](#step-9-build-the-slo-dashboard)
  - [Step 10. Run an incident drill](#step-10-run-an-incident-drill)
  - [Step 11. Write the postmortem](#step-11-write-the-postmortem)
  - [Step 12. Agree an error budget policy and review it](#step-12-agree-an-error-budget-policy-and-review-it)
  - [Step 13. If you use Prometheus](#step-13-if-you-use-prometheus)
- [Part C: Troubleshooting, clean-up and reference](#part-c-troubleshooting-clean-up-and-reference)
  - [14. Troubleshooting](#14-troubleshooting)
  - [15. Costs and clean-up](#15-costs-and-clean-up)
  - [16. Related guides](#16-related-guides)
  - [17. Quick reference](#17-quick-reference)

<!-- /github-only -->

This guide teaches the core ideas of site reliability engineering and then practises each one on your AWS lab. You will write a service level objective (SLO) for your load balancer, measure it in CloudWatch, alert on how fast you are using your error budget, run a small outage drill, and write a blameless postmortem about it.

- **Region:** ap-south-1 (Mumbai)
- **VPC:** lab-vpc, 10.0.0.0/16
- **Load balancer:** lab-alb (internet-facing Application Load Balancer), target group web-tg with the health check path /health
- **App server:** app-private in private-subnet-1a, running Nginx, with the EC2-SSM-Role instance profile, reached only through Session Manager. If you built the two-zone setup from the load balancer guide, your targets are app-1a and app-1b instead.
- **Alert topic:** the SNS topic lab-alerts from the CloudWatch guide, with your email subscribed

Replace these names with your own wherever they differ. The account number 123456789012 in the examples is a placeholder.

## Part A: The ideas

### 1. What SRE is

SRE is a way of running services that treats operations as a software problem. Its main ideas fit in a few sentences:

1. Decide how reliable a service needs to be, in numbers, from the user's point of view. That number is the SLO.
2. Accept that 100% is the wrong target. The gap between the SLO and 100% is an error budget that you are allowed to spend on releases, experiments and failures.
3. Alert on things that hurt users (the SLO is being used up too fast), not on every CPU spike.
4. Limit manual, repetitive work (toil) and automate it away.
5. When something breaks, fix it, then learn from it without blaming people.

### 2. SLI, SLO and SLA

| Term | Meaning | Example for lab-alb |
| --- | --- | --- |
| SLI (service level indicator) | A measurement of how the service behaves, usually good events divided by total events | Share of requests that did not get a 5xx error |
| SLO (service level objective) | The target for an SLI over a time window | 99.5% of requests succeed over a rolling 30 days |
| SLA (service level agreement) | A promise to customers with a penalty if it is missed. It is a business contract, and it is set looser than the SLO. | The lab has none. A company might promise 99% with service credits. |

Good SLIs measure what users feel. The common kinds are:

- **Availability:** successful requests divided by all requests.
- **Latency:** requests faster than a threshold (for example 300 ms) divided by all requests, or the share of minutes in which the 99th percentile was under the threshold.
- **Quality or freshness:** for example, the share of pages served with full data, or how old the newest data is. These matter more for data pipelines than for a web server.

Measure as close to the user as you can. The load balancer is a good place: it sees every request, including the ones that fail because no server answered.

### 3. Error budgets

The error budget is 100% minus the SLO. Over a 30-day window (43,200 minutes) the budgets look like this:

| SLO | Error budget | Full outage time allowed in 30 days |
| --- | --- | --- |
| 99% | 1% | 432 minutes (7 h 12 min) |
| 99.5% | 0.5% | 216 minutes (3 h 36 min) |
| 99.9% | 0.1% | 43.2 minutes |
| 99.95% | 0.05% | 21.6 minutes |
| 99.99% | 0.01% | about 4 min 19 s |

For a request-based SLO the budget is counted in requests, not minutes: with 1,000,000 requests a month and a 99.5% SLO, 5,000 requests may fail. The minutes column assumes steady traffic and a full outage.

**Burn rate** is how fast you use the budget compared with the speed that would use it up exactly at the end of the window. A burn rate of 1 uses the whole budget in 30 days. A burn rate of 14.4 uses 2% of a 30-day budget in one hour. The formula is: burn rate = error rate in the window divided by (100% minus the SLO). With a 99.5% SLO, an error rate of 7.2% is a burn rate of 14.4.

An **error budget policy** says what the team does as the budget runs low. A simple one for the lab is in Step 12.

### 4. Toil

Toil is work that is manual, repetitive, can be automated, has no lasting value, and grows as the service grows. Restarting Nginx by hand every time it hangs, copying logs off a server to read them, and clicking through the console to add a server to a target group are toil. Writing a runbook, fixing the cause of a recurring alert, and building automation are not.

The usual SRE guideline is to keep toil under about half of an engineer's time, so the rest goes to work that makes the service better. To reduce it:

1. Keep a toil log for two weeks: what you did by hand, how long it took, how often.
2. Pick the item with the most total time.
3. Remove its cause if you can. If not, automate it (a script, Systems Manager Run Command, an Auto Scaling group, Terraform).
4. Check the log again a month later.

### 5. On-call and incident response

On-call means one named person is reachable to respond to alerts during a shift. It works when:

- Alerts are few and each one needs a human now. Everything else becomes a ticket or a dashboard.
- Every alert links to a runbook: what it means, how to check, how to fix.
- There is a second person to escalate to, and a handover note at the end of each shift.

An incident is any event that hurts users or puts the SLO at risk. Use severity levels so everyone knows how fast to act:

| Severity | Meaning | Response |
| --- | --- | --- |
| SEV1 | Site down or data at risk for many users | Page now, all hands, updates every 30 minutes |
| SEV2 | A main feature broken or very slow, budget burning fast | Page on-call, update every hour |
| SEV3 | Minor problem, small group of users, slow budget burn | Ticket, fix in working hours |

During a larger incident, people take roles so work does not overlap:

- **Incident commander:** runs the incident, decides, keeps everyone focused. Does not debug.
- **Operations lead:** investigates and makes changes to the system.
- **Communications lead:** sends updates to users and managers.
- **Scribe:** writes the timeline as it happens. It becomes the postmortem timeline.

In a small team one person may hold several roles. The order of work is always: detect, assess severity, **mitigate first** (roll back, fail over, remove a bad server), then find the root cause, then learn.

### 6. Blameless postmortems

A postmortem is a written review after an incident. Blameless means it looks at how the system and process allowed the failure, not at who made a mistake. People who fear blame hide details, and then the same failure happens again.

- Write one for every SEV1 and SEV2, and for any incident that used more than about 20% of the error budget.
- Describe actions with neutral wording: "the config was deployed without a test step", not "Sam broke production".
- Every action item has an owner and a due date, and is tracked like any other work.
- Share it widely. Other teams learn from your failures.

A full sample postmortem for the lab drill is in Step 11.

## Part B: Hands-on on your lab

### Step 1. Check what you need

1. lab-alb is Active and web-tg shows its target (app-private) as Healthy. Load balancer guide, if not.
2. You can open a shell on app-private with Session Manager. Session Manager guide, if not.
3. The SNS topic lab-alerts exists and your email subscription is Confirmed. CloudWatch guide, Part C, if not.
4. The AWS CLI on your laptop works for ap-south-1:

```bash
aws sts get-caller-identity
aws elbv2 describe-load-balancers --names lab-alb --region ap-south-1 \
  --query 'LoadBalancers[0].[DNSName,LoadBalancerArn]' --output text
```

Write down two values from the output. The DNS name (for example lab-alb-1234567890.ap-south-1.elb.amazonaws.com) is used to send traffic. The part of the ARN after loadbalancer/ (for example app/lab-alb/1234567890abcdef) is the LoadBalancer dimension that CloudWatch uses. The examples below write it as app/lab-alb/1234567890abcdef; replace it with yours.

### Step 2. Write the SLO document

Before building anything, write the SLO down. A short document is enough. For the lab:

| Field | Value |
| --- | --- |
| Service | Lab website behind lab-alb |
| Users | Anyone loading the site in a browser |
| Availability SLI | Requests that did not return a 5xx (from the load balancer or the target) divided by all requests, measured at lab-alb |
| Availability SLO | 99.5% over a rolling 30 days |
| Latency SLI | Share of 1-minute periods in which the 99th percentile TargetResponseTime is under 0.5 seconds |
| Latency SLO | 99% of 1-minute periods over a rolling 30 days |
| Not counted | 4xx responses (client errors such as a wrong URL), planned maintenance windows |
| Owner | You |
| Review | Every month, or after any incident |

The CloudWatch metrics behind these SLIs all live in the AWS/ApplicationELB namespace with the LoadBalancer dimension:

| Metric | What it counts | Statistic to use |
| --- | --- | --- |
| RequestCount | All requests the load balancer handled | Sum |
| HTTPCode_ELB_5XX_Count | 5xx errors made by the load balancer itself, for example 502 or 503 when no healthy target answers | Sum |
| HTTPCode_Target_5XX_Count | 5xx errors returned by your servers | Sum |
| TargetResponseTime | Seconds from sending the request to the target until the response starts | p99 (or p50, p90) |
| HealthyHostCount / UnHealthyHostCount | Targets passing or failing health checks (needs the TargetGroup dimension too) | Minimum / Maximum |

The 5xx metrics only appear in a period when at least one such error happened. That is why the formulas below fill missing values with 0.

### Step 3. Send steady test traffic

An SLI needs requests. The lab gets almost none, so send some from your laptop (or from any machine with curl). Leave this running in a terminal while you work through the next steps:

```bash
while true; do
  curl -s -o /dev/null -w "%{http_code}\n" http://<ALB_DNS_NAME>/
  sleep 1
done
```

It prints 200 for each request. Stop it with Ctrl+C. One request a second is about 86,400 a day, enough for clear graphs. After a few minutes the metrics show up in CloudWatch.

### Step 4. Graph the availability SLI with metric math

1. Open **CloudWatch**, **Metrics**, **All metrics**. Check the region is Asia Pacific (Mumbai).
2. Choose **ApplicationELB**, **Per AppELB Metrics**, search lab-alb.
3. Tick **RequestCount**, **HTTPCode_ELB_5XX_Count** and **HTTPCode_Target_5XX_Count**. (A 5xx metric only appears in the list after it has happened once. If one is missing, add it later.)
4. Open the **Graphed metrics** tab. Set each one's **Statistic** to Sum and **Period** to 1 minute.
5. Change the **Id** of each metric to req, elb5xx and tgt5xx (click the Id to edit it).
6. Choose **Add math**, **Start with empty expression**, and enter:

```
100 * (1 - (FILL(elb5xx, 0) + FILL(tgt5xx, 0)) / req)
```

7. Set its label to Availability % and untick the three raw metrics, so only the SLI line shows. It should sit at 100.
8. Choose **Actions**, **Add to dashboard**, create a dashboard named lab-slo, and save it. You will add more widgets in Step 9.

### Step 5. Create the availability SLO in CloudWatch

CloudWatch has a built-in SLO feature (part of Application Signals) that works on any CloudWatch metric, not only on services instrumented with Application Signals. It tracks attainment and the remaining error budget for you.

1. In the CloudWatch console, choose **Service Level Objectives (SLO)** in the navigation pane, then **Create SLO**. (If your console shows it under Application Signals, open it there.)
2. Under **Set Service Level Indicator (SLI)**, choose the type **CloudWatch Metric**.
3. For **Select a calculation method**, choose **Requests**. This makes it a request-based SLO: attainment is good requests divided by total requests.
4. Under **Define target requests**, choose **Bad requests** and select the 5xx metrics for lab-alb with the Sum statistic. If the console accepts a metric math expression, use FILL(elb5xx, 0) + FILL(tgt5xx, 0) from Step 4 so both kinds of 5xx count. If it accepts only one metric, choose HTTPCode_ELB_5XX_Count first: it catches the errors users see when no server answers.
5. Under **Define total requests**, select RequestCount for lab-alb, statistic Sum.
6. **Name:** lab-alb-availability.
7. **Interval and attainment goal:** rolling, 30 days, attainment goal 99.5.
8. **Warning threshold:** 30. The SLO shows Warning when less than 30% of the error budget is left.
9. Leave the burn rate sections for the next step, or fill them now from Step 6.
10. Choose **Create SLO**.

The first SLO you create also creates the service-linked role AWSServiceRoleForCloudWatchApplicationSignals. That is expected.

Open the SLO to see attainment, error budget remaining and the budget graph. With healthy traffic, attainment is 100% and the budget is untouched.

**Period-based instead of request-based:** choose **Periods** in step 3, select the availability expression from Step 4, and set the condition to Greater than or equal to 99.5. Each 1-minute period is then good or bad, and attainment is good periods divided by all periods. Request-based is closer to what users feel when traffic varies. Period-based is easier to read when traffic is low, as in the lab.

### Step 6. Alert on burn rate

Alerting when availability drops below 99.5% for one minute pages you for noise. Alerting when the 30-day attainment drops below 99.5% pages you too late. Burn rate alerts sit between the two: they fire when the budget is being used fast enough to matter. The usual starting set for a 30-day window:

| Budget used | Long window | Short window | Burn rate | Error rate at 99.5% | Action |
| --- | --- | --- | --- | --- | --- |
| 2% | 1 hour | 5 minutes | 14.4 | 7.2% | Page |
| 5% | 6 hours | 30 minutes | 6 | 3% | Page |
| 10% | 3 days | 6 hours | 1 | 0.5% | Ticket |

The short window makes the alert stop soon after the problem is fixed. An alert fires only when both windows are over the burn rate.

**In the SLO console** (open lab-alb-availability, **Edit**):

1. Under **Set SLO burn rates**, add look-back windows of 5, 60, 30 and 360 minutes (**Add more burn rates** for each).
2. Under **Set burn rate alarms**, tick the 5 and 60 minute windows with a burn rate threshold of 14.4, and the 30 and 360 minute windows with a threshold of 6.
3. Choose the SNS topic lab-alerts for the notifications and save.
4. Combine each pair into one alert: **Alarms**, **All alarms**, tick the 60-minute and 5-minute burn rate alarms, **Create composite alarm**. The condition is ALARM of both, joined with AND. Name it lab-slo-fast-burn, send it to lab-alerts, and remove the SNS action from the two single alarms so you get one email instead of three. Do the same for the 6-hour pair as lab-slo-slow-burn.

The look-back window must be a multiple of the SLO period and shorter than the interval, so these windows work with 1-minute periods and 30 days.

### Step 7. The same fast-burn alert as a plain metric math alarm

If you want an alert without the SLO feature, or want to learn how it works underneath, build it from the metrics directly. This alarm fires when the error rate is over 7.2% (burn rate 14.4 at 99.5%) for five 1-minute periods in a row.

Save this as fast-burn.json on your laptop, with your LoadBalancer value in the three places:

```json
[
  {
    "Id": "req",
    "MetricStat": {
      "Metric": {
        "Namespace": "AWS/ApplicationELB",
        "MetricName": "RequestCount",
        "Dimensions": [{"Name": "LoadBalancer", "Value": "app/lab-alb/1234567890abcdef"}]
      },
      "Period": 60,
      "Stat": "Sum"
    },
    "ReturnData": false
  },
  {
    "Id": "elb5xx",
    "MetricStat": {
      "Metric": {
        "Namespace": "AWS/ApplicationELB",
        "MetricName": "HTTPCode_ELB_5XX_Count",
        "Dimensions": [{"Name": "LoadBalancer", "Value": "app/lab-alb/1234567890abcdef"}]
      },
      "Period": 60,
      "Stat": "Sum"
    },
    "ReturnData": false
  },
  {
    "Id": "tgt5xx",
    "MetricStat": {
      "Metric": {
        "Namespace": "AWS/ApplicationELB",
        "MetricName": "HTTPCode_Target_5XX_Count",
        "Dimensions": [{"Name": "LoadBalancer", "Value": "app/lab-alb/1234567890abcdef"}]
      },
      "Period": 60,
      "Stat": "Sum"
    },
    "ReturnData": false
  },
  {
    "Id": "errpct",
    "Expression": "100 * (FILL(elb5xx, 0) + FILL(tgt5xx, 0)) / req",
    "Label": "Error rate %",
    "ReturnData": true
  }
]
```

Create the alarm:

```bash
aws cloudwatch put-metric-alarm \
  --region ap-south-1 \
  --alarm-name lab-alb-error-rate-fast \
  --alarm-description "Error budget burning at 14.4x or more. Runbook: SRE guide, Step 10." \
  --metrics file://fast-burn.json \
  --comparison-operator GreaterThanThreshold \
  --threshold 7.2 \
  --evaluation-periods 5 \
  --datapoints-to-alarm 5 \
  --treat-missing-data notBreaching \
  --alarm-actions arn:aws:sns:ap-south-1:123456789012:lab-alerts \
  --ok-actions arn:aws:sns:ap-south-1:123456789012:lab-alerts
```

For a slower alert, copy it with --alarm-name lab-alb-error-rate-slow, --threshold 3, --evaluation-periods 30 and --datapoints-to-alarm 30. That fires when every minute for half an hour is over 3%. It is stricter than a true 6-hour average, which is why the SLO console's burn rate alarms in Step 6 are the better choice when you have them.

Check both alarms:

```bash
aws cloudwatch describe-alarms --region ap-south-1 \
  --alarm-name-prefix lab-alb-error-rate \
  --query 'MetricAlarms[].[AlarmName,StateValue]' --output table
```

Each should be OK (or INSUFFICIENT_DATA until traffic arrives).

### Step 8. Add a latency SLO

1. **Service Level Objectives (SLO)**, **Create SLO**, type **CloudWatch Metric**.
2. Calculation method **Periods**.
3. Select **TargetResponseTime** for lab-alb with the statistic p99 and a period of 1 minute.
4. Condition: Less than 0.5 (seconds).
5. **Name:** lab-alb-latency. Interval rolling 30 days, attainment goal 99, warning threshold 30.
6. **Create SLO**.

A static Nginx page answers in a few milliseconds, so this SLO will sit at 100%. Pick a threshold from what users of a real app would accept, after looking at a week of p99 data, not from a guess.

### Step 9. Build the SLO dashboard

Open the lab-slo dashboard from Step 4 and add:

1. The Availability % line (already there).
2. A number widget with the same expression and the period set to 30 days, labelled 30-day availability.
3. A line widget for TargetResponseTime, p50 and p99, 1-minute period.
4. A line widget for HealthyHostCount and UnHealthyHostCount for web-tg (Per AppELB, per TG Metrics).
5. An alarm status widget with lab-slo-fast-burn, lab-slo-slow-burn and lab-alb-error-rate-fast.

Save the dashboard. This is the page you open first during an incident. The CloudWatch guide covers dashboards in more depth.

### Step 10. Run an incident drill

A drill (a small game day) checks that the alerts fire, the runbook works and you know your roles. Keep the traffic loop from Step 3 running. Note the time at each step: it becomes the postmortem timeline.

**10.1 Break it.** Open a Session Manager shell on app-private and stop Nginx:

```bash
sudo systemctl stop nginx
```

The traffic loop starts printing 502, then 503 once the health check marks the target unhealthy and web-tg has no healthy target. Users would now see errors.

**10.2 Detect.** Wait for the email from lab-alerts. The fast-burn alarm needs about 5 minutes of errors. Note how long it took from the break to the email: that is your time to detect.

**10.3 Respond as on-call.** Act as if you did not know the cause. Follow this runbook:

1. Declare the incident and its severity. Full outage of the site: SEV1. Note the time.
2. Open the lab-slo dashboard. Check whether errors come from the load balancer (HTTPCode_ELB_5XX_Count, no healthy target) or the servers (HTTPCode_Target_5XX_Count).
3. Check the targets:

```bash
aws elbv2 describe-target-health --region ap-south-1 \
  --target-group-arn <WEB_TG_ARN> \
  --query 'TargetHealthDescriptions[].[Target.Id,TargetHealth.State,TargetHealth.Reason]' \
  --output table
```

4. Connect to the unhealthy target with Session Manager and check the service and the health path:

```bash
systemctl status nginx --no-pager
curl -I http://localhost/health
sudo journalctl -u nginx -n 30 --no-pager
```

5. Mitigate: start the service.

```bash
sudo systemctl start nginx
curl -I http://localhost/health
```

6. Watch the traffic loop return to 200 and the target return to Healthy in web-tg. Wait for the OK email.
7. Declare the incident resolved and note the time.
8. Open lab-alb-availability and note how much error budget the drill used.

**10.4 Fix it without logging in (toil reduction).** Restarting Nginx through an interactive shell is toil. The same fix through Systems Manager Run Command can be run from your laptop on every server with a tag, and later from an automation:

```bash
aws ssm send-command --region ap-south-1 \
  --document-name AWS-RunShellScript \
  --targets Key=tag:Name,Values=app-private \
  --parameters '{"commands":["sudo systemctl restart nginx","curl -sI http://localhost/health"]}' \
  --comment "Restart nginx on lab targets"
```

See the result with aws ssm list-command-invocations --command-id \<COMMAND_ID\> --details --region ap-south-1. The next step after this is to stop needing it at all: set Restart=on-failure for Nginx in systemd, or run the targets in an Auto Scaling group that replaces unhealthy servers.

### Step 11. Write the postmortem

Write it within a day or two, while people remember. Here is a sample for the drill, with example times. Replace them with yours.

**Title:** Lab website returned errors for 18 minutes because Nginx was stopped on the only target

**Status:** Complete (example report with example times). **Severity:** SEV1 (drill). **Author:** Bayazid. **Date of incident:** day of the drill, 20:05 to 20:23 IST.

**Summary.** From 20:05 to 20:23 IST every request to the lab website through lab-alb returned 502 or 503. Nginx on app-private, the only target in web-tg, was stopped. The fast-burn alarm emailed the on-call at 20:11. Nginx was started at 20:22 and errors stopped at 20:23.

**Impact.** About 1,080 requests failed (one request a second for 18 minutes). Using the 30-day budget of 216 minutes of full outage at steady traffic, the incident used about 8% of the monthly error budget.

**Timeline (IST).**

| Time | Event |
| --- | --- |
| 20:05 | Nginx stopped on app-private. Requests start returning 502. |
| 20:06 | Health check marks the target unhealthy. lab-alb returns 503 (no healthy targets). |
| 20:11 | lab-alb-error-rate-fast goes to ALARM and emails lab-alerts. Incident declared as SEV1. |
| 20:14 | Dashboard shows only HTTPCode_ELB_5XX_Count rising and HealthyHostCount at 0. Cause narrowed to the target. |
| 20:19 | Session Manager shell on app-private shows Nginx inactive. |
| 20:22 | Nginx started. /health returns 200. |
| 20:23 | Target Healthy. Requests return 200. Incident resolved. |

**Root cause and trigger.** The trigger was the Nginx service stopping. The site had a single target in a single Availability Zone, so one stopped process caused a full outage. Nginx had no automatic restart, so the failure lasted until a person acted.

**Detection.** Time to detect was 6 minutes, set by the alarm needing 5 bad minutes. That is acceptable for a burn rate of 14.4.

**What went well.** The alarm fired as designed. The dashboard pointed to the target within 3 minutes. Session Manager gave access without opening any port.

**What went badly.** There was no runbook link in the email, so finding the right commands took time. The fix needed an interactive login.

**Where we got lucky.** The drill happened with no real users.

**Action items.**

| Action | Type | Owner | Due |
| --- | --- | --- | --- |
| Add Restart=on-failure to Nginx with a systemd override | Prevent | Bayazid | 1 week |
| Add a second target in another Availability Zone (app-1b) | Prevent | Bayazid | 2 weeks |
| Put the runbook link in every alarm description | Respond faster | Bayazid | 1 week |
| Save the Step 10.4 restart as a Systems Manager document | Reduce toil | Bayazid | 2 weeks |

The systemd override for the first action:

```bash
sudo systemctl edit nginx
```

Add these lines in the editor, then save:

```ini
[Service]
Restart=on-failure
RestartSec=5s
```

Then reload systemd and check the setting:

```bash
sudo systemctl daemon-reload
sudo systemctl show nginx -p Restart
```

Note that Restart=on-failure does not restart a service stopped on purpose with systemctl stop, so the drill still works after the change. To test it, kill the main process instead: sudo pkill -9 -f "nginx: master".

### Step 12. Agree an error budget policy and review it

Write a short policy and follow it. For the lab:

- **More than 50% of the budget left:** release normally and run experiments.
- **Between 50% and 30% left:** release only with a tested rollback, and look at the top cause of errors.
- **Less than 30% left (SLO in Warning):** no risky changes. Reliability work comes first until the budget recovers.
- **Budget used up:** only fixes and security patches until the 30-day attainment is back above the SLO.

Once a week, spend ten minutes on the review:

1. Open both SLOs. Note attainment and budget left.
2. List the alerts of the week. For each, ask whether it needed a human. Delete or change alerts that did not.
3. Check that postmortem action items are moving.
4. Update the toil log and pick one item to automate.

### Step 13. If you use Prometheus

The same ideas work in Prometheus with recording rules and alert rules. When your app exposes a request counter with a status code label (here http_requests_total with a code label), the availability SLI and the fast-burn alert look like this:

```yaml
groups:
  - name: slo
    rules:
      - record: sli:error_ratio:rate5m
        expr: sum(rate(http_requests_total{code=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))
      - record: sli:error_ratio:rate1h
        expr: sum(rate(http_requests_total{code=~"5.."}[1h])) / sum(rate(http_requests_total[1h]))
      - alert: SLOFastBurn
        expr: sli:error_ratio:rate1h > (14.4 * 0.005) and sli:error_ratio:rate5m > (14.4 * 0.005)
        labels:
          severity: page
        annotations:
          summary: "Error budget burning at 14.4x"
```

The metric name depends on your app or exporter: the Nginx exporter from the Prometheus guide reports connections, not status codes, so use the app's own metrics or the load balancer's CloudWatch metrics. The Prometheus and Grafana guide covers installing Prometheus, rules and Alertmanager.

## Part C: Troubleshooting, clean-up and reference

### 14. Troubleshooting

| What you see | Usual cause and fix |
| --- | --- |
| HTTPCode_ELB_5XX_Count or HTTPCode_Target_5XX_Count is not in the metrics list | CloudWatch only lists a metric after it has a data point. Wait until an error happens once (the drill makes one), or type the metric name into the JSON or expression directly. |
| The availability line has gaps | No requests in those minutes, so req is empty. Keep the traffic loop running, or use a period-based SLO, which handles quiet periods more simply. |
| Metric math error: unknown id | An Id in the expression does not match a metric's Id. Ids must start with a lowercase letter and match exactly. |
| Alarm stays INSUFFICIENT_DATA | No traffic, a wrong LoadBalancer dimension value, or the wrong region. Check the value is app/lab-alb/... and the region is ap-south-1. |
| Alarm went to ALARM but no email came | The email subscription to lab-alerts is not confirmed, or the alarm has no action. Check the subscription in SNS and the alarm's Actions tab. |
| Too many emails during one incident | Every single burn rate alarm and the composite alarm all have SNS actions. Keep the action only on the composite alarms. |
| Create SLO is not in the console | Check the region. If the SLO feature is not offered there, use the metric math alarms from Step 7 and the dashboard from Step 9. |
| SLO attainment looks wrong right after creating it | The SLO only counts data from its window. Give it a few hours of traffic before reading the numbers. |
| Traffic loop shows 504 | The target answers too slowly or a security group drops packets. Check web-target-sg allows the load balancer's security group, then the app. |
| Target stays unhealthy after Nginx starts | The /health path does not return 200, or the health check port is wrong. Run curl -I http://localhost/health on the server and compare with the web-tg health check settings. |
| send-command shows no instances | The tag value does not match, the instance has no EC2-SSM-Role, or the SSM agent is not connected. Check Fleet Manager for the instance. |

### 15. Costs and clean-up

CloudWatch charges for alarms (including the alarms an SLO creates), metrics and dashboards beyond the free tier, and the load balancer and NAT gateway charge by the hour. Prices are not quoted here because they were not checked for this guide: see the CloudWatch pricing page for the Mumbai region. After practice:

1. Stop the traffic loop with Ctrl+C.
2. Delete the alarms you made for this guide:

```bash
aws cloudwatch delete-alarms --region ap-south-1 \
  --alarm-names lab-alb-error-rate-fast lab-alb-error-rate-slow lab-slo-fast-burn lab-slo-slow-burn
```

3. Delete the SLOs lab-alb-availability and lab-alb-latency in **Service Level Objectives (SLO)**. Check **Alarms** afterwards for any burn rate alarms left behind and delete them.
4. Delete the lab-slo dashboard if you no longer need it.
5. Delete or stop the load balancer, NAT gateway and servers as described in the earlier guides when you finish the lab.

### 16. Related guides

- [CloudWatch monitoring on AWS](../03-storage-databases-monitoring/07-cloudwatch.md): the agent, logs, the lab-alerts topic, alarms and dashboards.
- [Prometheus and Grafana on AWS](01-prometheus-and-grafana.md): metrics, rules and Alertmanager if you prefer open-source monitoring.
- [AWS load balancer setup guide](../02-website-on-ec2/05-load-balancer.md): lab-alb, web-tg, health checks and the second Availability Zone.
- [Session Manager guide](../02-website-on-ec2/02-session-manager.md): shell access and Run Command on private servers.
- [Nginx on AWS](../02-website-on-ec2/01-nginx-public-and-private.md): the server and the /health location the drill uses.

### 17. Quick reference

```
Error budget        = 100% - SLO           (99.5% gives 0.5%, 216 min in 30 days)
Burn rate           = error rate / (100% - SLO)
Budget used         = burn rate x window / SLO interval
Page                = 14.4x over 1 h and 5 min,  or 6x over 6 h and 30 min
Ticket              = 1x over 3 days and 6 h
Availability (math) = 100 * (1 - (FILL(elb5xx, 0) + FILL(tgt5xx, 0)) / req)
Incident order      = detect, set severity, mitigate, find the cause, write the postmortem
```

Order to remember: write the SLO down, measure it at the load balancer, alert on burn rate, practise with a drill, learn from it without blame, and spend the saved time removing toil.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Prometheus and Grafana](01-prometheus-and-grafana.md) · [Phase index](README.md) · [Next: AWS WAF and Shield →](../09-security-networking/01-waf-and-shield.md)

<!-- /github-only -->
