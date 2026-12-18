<!-- github-only -->

[Home](../../README.md) / [Phase 9: Security, governance and advanced networking](README.md) / DevSecOps

[← Previous: AWS WAF and Shield](01-waf-and-shield.md) · [Phase index](README.md) · [Next: AWS Organizations and multi-account setup →](03-aws-organizations.md)

<!-- /github-only -->

# DevSecOps

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 2 of 4** in Phase 9: Security, governance and advanced networking\
> **Know first:** CI/CD, Docker and IAM in depth.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. What DevSecOps and shift-left mean](#1-what-devsecops-and-shift-left-mean)
  - [2. Threat modelling in a page](#2-threat-modelling-in-a-page)
  - [3. Before you start](#3-before-you-start)
  - [4. The plan](#4-the-plan)
- [Part A: Security checks in the pipeline](#part-a-security-checks-in-the-pipeline)
  - [Step 1. Protect main and require reviews](#step-1-protect-main-and-require-reviews)
  - [Step 2. Secret scanning with gitleaks](#step-2-secret-scanning-with-gitleaks)
  - [Step 3. Dependency scanning](#step-3-dependency-scanning)
  - [Step 4. Static code analysis (SAST) with Semgrep](#step-4-static-code-analysis-sast-with-semgrep)
  - [Step 5. Container image scanning with Trivy](#step-5-container-image-scanning-with-trivy)
  - [Step 6. Scanning your Terraform code](#step-6-scanning-your-terraform-code)
  - [Step 7. The security workflow](#step-7-the-security-workflow)
  - [Step 8. DAST basics with OWASP ZAP](#step-8-dast-basics-with-owasp-zap)
  - [Step 9. SBOM and image signing](#step-9-sbom-and-image-signing)
  - [Step 10. Failing the build on high findings](#step-10-failing-the-build-on-high-findings)
  - [Step 11. OIDC instead of long-lived keys](#step-11-oidc-instead-of-long-lived-keys)
- [Part B: AWS security services](#part-b-aws-security-services)
  - [Step 12. CloudTrail: a record of every API call](#step-12-cloudtrail-a-record-of-every-api-call)
  - [Step 13. AWS Config and its rules](#step-13-aws-config-and-its-rules)
  - [Step 14. GuardDuty: threat detection](#step-14-guardduty-threat-detection)
  - [Step 15. Amazon Inspector: vulnerability scanning in AWS](#step-15-amazon-inspector-vulnerability-scanning-in-aws)
  - [Step 16. IAM Access Analyzer and least privilege](#step-16-iam-access-analyzer-and-least-privilege)
  - [Step 17. Security Hub CSPM: one place for findings](#step-17-security-hub-cspm-one-place-for-findings)
  - [Step 18. Alerts that reach you](#step-18-alerts-that-reach-you)
- [Part C: Hardening app-private](#part-c-hardening-app-private)
  - [Step 19. Patching with Patch Manager](#step-19-patching-with-patch-manager)
  - [Step 20. CIS-style hardening basics](#step-20-cis-style-hardening-basics)
- [Part D: Costs, troubleshooting and next steps](#part-d-costs-troubleshooting-and-next-steps)
  - [21. Costs and clean-up](#21-costs-and-clean-up)
  - [22. Troubleshooting](#22-troubleshooting)
  - [23. Related guides](#23-related-guides)
  - [24. Quick reference](#24-quick-reference)

<!-- /github-only -->

This guide adds security checks to every stage of your lab: the code in GitHub, the pipeline that builds myapp, the image in Amazon ECR, the Terraform code, the running servers and the AWS account itself. It builds on your CI/CD guide (the myapp repository, ci.yml, deploy.yml and the github-actions-deploy role) and uses the same names as your AWS lab in Mumbai (ap-south-1). Replace 123456789012 with your AWS account ID and YOUR-GITHUB-USER with your GitHub user name wherever they appear.

Tool and action versions below were checked on their official pages on December 15, 2026. Versions move on, so open each action's page before you copy a workflow and use its newest release.

### 1. What DevSecOps and shift-left mean

- **DevSecOps:** security is part of the normal build and deploy work, done by the same pipeline and the same people, instead of a separate review at the end. Every pull request is checked for leaked secrets, vulnerable packages, risky code and unsafe infrastructure before it can merge.
- **Shift-left:** move each check as early as possible. A leaked key caught on your laptop costs a minute. The same key found in production means rotating credentials, reading CloudTrail and hoping nobody used it.
- **Defense in depth:** no single check catches everything. Pipeline scans catch known problems in code and images; AWS services (GuardDuty, Inspector, Config, Security Hub CSPM) watch what is actually running; hardening limits the damage when something gets through.
- **Fail on what matters:** a pipeline that fails on every low finding gets ignored or switched off. Block merges on high and critical findings, report the rest, and review the report every week.

### 2. Threat modelling in a page

A threat model is a short list of what could go wrong in your system and what stops it. Do it once now and again whenever the design changes (a new service, a new public endpoint, a new person with access). Four questions are enough:

1. **What are we building?** Draw the lab: GitHub, GitHub Actions, the OIDC role, ECR, lab-alb, app-private, lab-db, Secrets Manager, your laptop and your AWS login.
2. **What can go wrong?** Walk through each box and arrow. The STRIDE words help you think: Spoofing (pretending to be someone), Tampering (changing code or data), Repudiation (no record of who did it), Information disclosure (leaks), Denial of service, Elevation of privilege (getting more rights).
3. **What are we doing about it?** Write the control next to each threat, and which guide sets it up.
4. **Did we do a good job?** Check each control is really in place, and repeat the review later.

Your lab's threat model, ready to keep and extend:

| What can go wrong | Where in the lab | What stops it |
| --- | --- | --- |
| An AWS key leaks from a commit | GitHub repository | gitleaks in CI (Step 2), OIDC instead of keys (Step 11), GuardDuty alerts on odd API use (Step 14) |
| A package with a known vulnerability ships | package.json, base image | npm audit and Dependabot (Step 3), Trivy image scan (Step 5), Inspector on ECR (Step 15) |
| Someone pushes straight to main or merges broken code | GitHub | Ruleset on main with required checks (Step 1) |
| A pull request from a stranger steals pipeline credentials | GitHub Actions | Trust policy limited to main and production (CI/CD guide, Step 6), no id-token for pull requests (Step 11) |
| Terraform opens port 22 or a public bucket | infra code | Checkov in CI (Step 6), AWS Config rules (Step 13) |
| SQL injection or bots hit the site | lab-alb, myapp | Semgrep (Step 4), ZAP baseline (Step 8), AWS WAF (WAF and Shield guide) |
| A database password is copied around | app config | Secrets Manager (Secrets Manager guide), never in GitHub or the image |
| app-private runs old, unpatched packages | EC2 | Patch Manager (Step 19), Inspector EC2 scanning (Step 15) |
| A stolen session or role does damage unnoticed | AWS account | CloudTrail (Step 12), GuardDuty (Step 14), alerts to lab-alerts (Step 18) |
| Nobody can tell who changed a security group | AWS account | CloudTrail and AWS Config history (Steps 12 and 13) |

Keep this table in your repository as SECURITY.md or in your notes, and add a line each time you add a service.

### 3. Before you start

- The lab from your study guide and the CI/CD guide done: repository myapp on GitHub with ci.yml and deploy.yml, the OIDC provider, the role github-actions-deploy, the production environment, and app-private online in Systems Manager.
- The Docker guide done: the Dockerfile runs as a non-root user and the ECR repository myapp exists (tag immutability on).
- Your Terraform code from the Terraform guide in a folder named infra inside the repository. If it lives somewhere else, change directory: in Step 6 to match.
- The SNS topic lab-alerts from your CloudWatch guide, with your email subscribed and confirmed.
- The AWS CLI on your laptop signed in as bayazid-admin, with region ap-south-1.

### 4. The plan

These are the checks this guide adds, where each runs, and what makes the pipeline fail:

| Stage | Tool | Runs on | Fails the build when |
| --- | --- | --- | --- |
| Before commit | gitleaks (local hook) | Your laptop | A secret is in the staged files |
| Pull request | gitleaks | Every push and pull request | Any secret is found |
| Pull request | npm audit, Dependabot | Every pull request, weekly | A high or critical advisory in production packages |
| Pull request | Semgrep | Every pull request | A rule with severity ERROR matches |
| Pull request | Checkov | Every pull request | A failed Terraform check that is not skipped |
| Pull request and deploy | Trivy | Every pull request and before each push to ECR | A fixable HIGH or CRITICAL vulnerability in the image |
| After deploy | OWASP ZAP baseline | Weekly and by hand | Report only (fail later, once the findings are cleaned up) |
| In AWS | Inspector, GuardDuty, Config, Security Hub CSPM, Access Analyzer | All the time | Never blocks; sends findings and alerts |

The pipeline checks go into one new workflow file, security.yml (Step 7), plus a Trivy step in deploy.yml (Step 5.4).

## Part A: Security checks in the pipeline

### Step 1. Protect main and require reviews

Your CI/CD guide created the ruleset protect-main. Tighten it now, and turn on the free GitHub security features.

**1.1** Repository Settings, Rules, Rulesets, protect-main, and make sure these are ticked:

1. Restrict deletions and Block force pushes.
2. Require a pull request before merging. Required approvals: 1 once a second person works in the repository. Tick Dismiss stale pull request approvals when new commits are pushed and Require review from Code Owners.
3. Require status checks to pass, with Require branches to be up to date before merging. Add the checks from ci.yml (test, docker-build) now, and the security checks after Step 7 has run once.
4. Optional: Require signed commits, if you sign your commits with an SSH or GPG key.

GitHub does not let you approve your own pull request. While you are the only person in the repository, set Required approvals to 0 and keep the required status checks; otherwise you can never merge.

**1.2** Add a CODEOWNERS file, so changes to the pipeline and the infrastructure always need your review. Create .github/CODEOWNERS:

```
# Everything needs a review from the owner
*            @YOUR-GITHUB-USER

# Pipeline and infrastructure changes are the riskiest
/.github/    @YOUR-GITHUB-USER
/infra/      @YOUR-GITHUB-USER
```

**1.3** Settings, Advanced Security (called Code security on some plans), and turn on what your plan offers:

1. Dependency graph and Dependabot alerts: free on every repository.
2. Dependabot security updates: free; opens pull requests that bump vulnerable packages.
3. Secret scanning and Push protection: free on public repositories. On private repositories they need GitHub Secret Protection, a paid add-on. Steps 2 and 7 give you gitleaks as a free alternative.
4. Code scanning (CodeQL): free on public repositories; private repositories need GitHub Code Security. Step 4 uses Semgrep, which works on both.

**1.4** Settings, Actions, General: under Workflow permissions choose Read repository contents and packages permissions, and untick Allow GitHub Actions to create and approve pull requests. Every workflow then starts read-only and asks for more in its own permissions: block.

### Step 2. Secret scanning with gitleaks

gitleaks looks for API keys, tokens, private keys and passwords in your files and in the whole git history.

**2.1** Run it on your laptop first. Install it (brew install gitleaks on a Mac, or download the binary for your system from the gitleaks releases page on GitHub), then in the repository folder:

```bash
cd ~/myapp
gitleaks git -v        # scan every commit in the history
gitleaks dir -v .      # scan the files as they are now
```

**2.2** Stop secrets before they reach a commit with a pre-commit hook. Create .git/hooks/pre-commit:

```bash
#!/bin/sh
gitleaks git --pre-commit --redact --staged --verbose
```

Then make it executable:

```bash
chmod +x .git/hooks/pre-commit
```

**2.3** In GitHub Actions, gitleaks runs from gitleaks/gitleaks-action@v3 (the secrets job in Step 7). Version 2 stopped working on GitHub-hosted runners after September 16, 2026, so use v3. Repositories under your personal account need no licence. Repositories owned by a GitHub organization need a free GITLEAKS_LICENSE key from gitleaks.io, stored as a repository secret.

**2.4** False alarms: add the comment gitleaks:allow at the end of a line that holds a harmless example value, or put the finding's fingerprint (printed in the report) on its own line in a .gitleaksignore file at the top of the repository.

**2.5** If a real secret was committed:

1. Rotate it first. Deactivate the AWS access key in IAM, or change the password or token at its source. Removing the commit does not help: anyone who cloned or forked the repository already has it.
2. Check CloudTrail for anything that key did (Step 12).
3. Move the value to Secrets Manager or GitHub secrets (Secrets Manager guide).
4. Only then clean the history if you want to (git filter-repo), and force-push once with the ruleset briefly relaxed.

### Step 3. Dependency scanning

Most of the code you ship is other people's packages. These checks warn you when one of them has a known vulnerability.

**3.1** npm audit checks package-lock.json against the GitHub advisory database. Try it locally:

```bash
npm audit                           # everything
npm audit --omit=dev --audit-level=high   # what the pipeline enforces
npm audit fix                       # upgrade within allowed versions
```

The dependencies job in Step 7 fails when a production package has a high or critical advisory. Development-only packages (test tools) do not ship in the image, so they are reported but do not block.

**3.2** Dependabot keeps packages, actions, base images and Terraform providers up to date with weekly pull requests. Create .github/dependabot.yml:

```
version: 2
updates:
  - package-ecosystem: npm
    directory: "/"
    schedule:
      interval: weekly
    open-pull-requests-limit: 5
  - package-ecosystem: github-actions
    directory: "/"
    schedule:
      interval: weekly
  - package-ecosystem: docker
    directory: "/"
    schedule:
      interval: weekly
  - package-ecosystem: terraform
    directory: "/infra"
    schedule:
      interval: weekly
```

Every Dependabot pull request runs the same CI and security checks, so you merge it when they are green.

**3.3** Two more options when your repository qualifies:

- **Dependency review** (actions/dependency-review-action@v4, with fail-on-severity: high) blocks a pull request that adds a vulnerable package. It works on public repositories, and on private ones with GitHub Code Security.
- **OSV-Scanner** from Google scans lock files for many languages (npm, Composer, pip, Go) against the OSV database. Its ready-made workflows are google/osv-scanner-action/.github/workflows/osv-scanner-reusable-pr.yml@v2.7.1 for pull requests and osv-scanner-reusable.yml@v2.7.1 for a schedule. They upload results to the code scanning tab, so they need it turned on (Step 1.3).

### Step 4. Static code analysis (SAST) with Semgrep

SAST reads your source code without running it and looks for risky patterns: SQL built from strings, eval on user input, missing checks, weak crypto.

**4.1** Semgrep Community Edition is free and needs no account. Try it locally with Docker:

```bash
cd ~/myapp
docker run --rm -v "$(pwd):/src" semgrep/semgrep \
  semgrep scan --config p/default --config p/nodejs
```

**4.2** In the pipeline (the sast job in Step 7) Semgrep runs in its own container and fails with --error when a rule of severity ERROR matches. Rule packs: p/default covers common bugs in many languages, p/nodejs and p/javascript fit myapp, p/php and p/laravel fit Laravel projects, p/terraform adds infrastructure checks.

**4.3** False positives: put the comment nosemgrep (or nosemgrep: rule-id) on the line Semgrep reports, with a short reason in the same comment. Review these comments in code review like any other change.

**4.4** CodeQL is GitHub's own SAST engine. If your repository is public (or has GitHub Code Security), turn on Settings, Advanced Security, Code scanning, CodeQL analysis, Default setup. For a hand-written workflow use github/codeql-action@v4; version 3 is deprecated in December 2026.

### Step 5. Container image scanning with Trivy

Trivy scans the built image for vulnerable operating system packages (Debian, Alpine and so on) and app packages (node_modules). It also finds secrets and misconfigurations.

**5.1** A warning about this tool first. In March 2026 attackers took over Trivy's release process ([advisory GHSA-69fq-xp46-6x23, CVE-2026-33634](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)): a malicious Trivy v0.69.4 was released, 76 of the 77 aquasecurity/trivy-action tags were force-pushed to code that stole credentials from pipelines, and malicious v0.69.5 and v0.69.6 images appeared on Docker Hub. The exposure window for trivy-action was from about 17:43 UTC on March 19 to 05:40 UTC on March 20. The advisory names trivy-action v0.35.0 as safe. Read the advisory for the current safe versions before you copy the examples. The lesson applies to every action in this guide: pin third-party actions to a full commit ID, not only a tag.

**5.2** To pin by commit ID: open github.com/aquasecurity/trivy-action, Releases, click the newest release, and copy the full 40-character commit ID shown next to the tag. Then write the step like this, keeping the version in a comment so Dependabot can update it:

```
- uses: aquasecurity/trivy-action@<40-character-commit-id>  # v0.35.0
```

The examples in this guide show tags so they are easy to read. Replace them with commit IDs before you rely on them.

**5.3** Try Trivy locally on the image from your Docker guide:

```bash
docker build -t myapp:scan .
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:latest \
  image --severity HIGH,CRITICAL --ignore-unfixed myapp:scan
```

--ignore-unfixed hides vulnerabilities that have no fixed version yet, because you can't act on them. Fix the rest by moving to a newer base image (for example the newest node:26-slim tag), running npm update, or rebuilding so the base image's patched packages come in.

**5.4** Scan before the image reaches ECR. In deploy.yml (CI/CD guide, Step 11), replace the Build and push step in the build job with these three steps. The image is built and loaded on the runner, scanned, and pushed only if the scan passes:

```
      - name: Build (not pushed yet)
        if: steps.exists.outputs.found == 'false'
        uses: docker/build-push-action@v7
        with:
          context: .
          platforms: linux/amd64
          load: true
          push: false
          provenance: false
          tags: ${{ steps.ecr.outputs.registry }}/${{ env.ECR_REPOSITORY }}:${{ steps.tag.outputs.image_tag }}
          cache-from: type=gha
          cache-to: type=gha,mode=max

      - name: Scan the image (fail on fixable HIGH and CRITICAL)
        if: steps.exists.outputs.found == 'false'
        uses: aquasecurity/trivy-action@v0.35.0  # pin the commit ID, see 5.2
        with:
          image-ref: ${{ steps.ecr.outputs.registry }}/${{ env.ECR_REPOSITORY }}:${{ steps.tag.outputs.image_tag }}
          severity: HIGH,CRITICAL
          ignore-unfixed: true
          exit-code: "1"
          format: table

      - name: Push to ECR
        if: steps.exists.outputs.found == 'false'
        env:
          IMAGE: ${{ steps.ecr.outputs.registry }}/${{ env.ECR_REPOSITORY }}:${{ steps.tag.outputs.image_tag }}
        run: docker push "$IMAGE"
```

**5.5** Accepting a finding you can't fix yet: add its ID to a .trivyignore file at the top of the repository, with a comment saying why and until when, and review the file every month:

```
# No fix upstream yet; not reachable in myapp. Review by 2027-01-31.
CVE-2026-12345
```

**5.6** Amazon Inspector also scans the image after it reaches ECR, and keeps re-scanning it when new vulnerabilities are published (Step 15). Trivy stops a bad image at the door; Inspector tells you when a good image goes bad later.

### Step 6. Scanning your Terraform code

IaC scanning checks your Terraform before it is applied: security groups open to the world, unencrypted volumes and databases, public buckets, IMDSv1 allowed, missing logs.

**6.1** Checkov is free and runs locally with Python:

```bash
python3 -m pip install --user checkov
cd ~/myapp
checkov -d infra --framework terraform --compact
```

**6.2** Trivy can do the same with the tool you already have:

```bash
docker run --rm -v "$(pwd):/src" aquasec/trivy:latest \
  config --severity HIGH,CRITICAL /src/infra
```

**6.3** Fix a finding in the code, or skip it on purpose with a reason. A Checkov skip goes inside the resource it applies to:

```hcl
resource "aws_security_group" "alb_sg" {
  # checkov:skip=CKV_AWS_260:Public web load balancer must accept port 80 from the internet
  name   = "alb-sg"
  vpc_id = aws_vpc.lab.id
  ...
}
```

**6.4** Findings you will see in the lab, and the usual fix:

| Check | What it means | Fix |
| --- | --- | --- |
| CKV_AWS_79 | Instance allows IMDSv1 | metadata_options { http_tokens = "required" } in aws_instance |
| CKV_AWS_8 | EBS root volume not encrypted | root_block_device { encrypted = true }, or turn on EBS encryption by default (Step 20) |
| CKV_AWS_24 / CKV_AWS_25 | Port 22 or 3389 open to 0.0.0.0/0 | Remove the rule; use Session Manager |
| CKV_AWS_16 / CKV_AWS_17 | RDS storage not encrypted, or publicly accessible | storage_encrypted = true, publicly_accessible = false |
| CKV_AWS_126 | Detailed monitoring off | monitoring = true, or skip with a reason in a lab |
| CKV2_AWS_11 | VPC flow logs off | Add aws_flow_log, or skip with a reason in a lab |

Check IDs can change between Checkov versions; the report always prints the current ID and a link to its page.

### Step 7. The security workflow

This one file runs gitleaks, npm audit, Semgrep, Checkov and Trivy on every pull request, on every push to main, and once a week (so new advisories against old code are found). It needs no AWS access, so it has no id-token permission. Create .github/workflows/security.yml:

```
name: Security checks

on:
  pull_request:
  push:
    branches: [main]
  schedule:
    - cron: "30 2 * * 1"   # Mondays 02:30 UTC (08:30 in Dhaka)
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: security-${{ github.ref }}
  cancel-in-progress: true

jobs:
  secrets:
    name: secrets (gitleaks)
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions:
      contents: read
      pull-requests: write   # lets gitleaks comment on the pull request
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0     # whole history, so old commits are scanned too
      - uses: gitleaks/gitleaks-action@v3
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          # Only for repositories owned by a GitHub organization:
          # GITLEAKS_LICENSE: ${{ secrets.GITLEAKS_LICENSE }}

  dependencies:
    name: dependencies (npm audit)
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with:
          node-version: 26
      - run: npm ci --ignore-scripts
      - run: npm audit --omit=dev --audit-level=high

  sast:
    name: code (Semgrep)
    runs-on: ubuntu-latest
    timeout-minutes: 15
    container:
      image: semgrep/semgrep
    steps:
      - uses: actions/checkout@v7
      - run: semgrep scan --config p/default --config p/nodejs --severity ERROR --error

  iac:
    name: terraform (Checkov)
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v7
      - uses: bridgecrewio/checkov-action@v12
        with:
          directory: infra
          framework: terraform
          quiet: true        # print only failed checks
          soft_fail: false   # fail the job on any failed check

  image:
    name: image (Trivy)
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v7
      - name: Build the image
        run: docker build -t myapp:scan .
      - name: Scan the image
        uses: aquasecurity/trivy-action@v0.35.0  # pin the commit ID, see 5.2
        with:
          image-ref: myapp:scan
          severity: HIGH,CRITICAL
          ignore-unfixed: true
          exit-code: "1"
          format: table
      - name: Make an SBOM (list of everything in the image)
        if: always()
        uses: aquasecurity/trivy-action@v0.35.0
        with:
          image-ref: myapp:scan
          format: cyclonedx
          output: sbom.cdx.json
      - uses: actions/upload-artifact@v7
        if: always()
        with:
          name: sbom
          path: sbom.cdx.json
          retention-days: 30
```

**7.1** Push it on a branch and open a pull request. The five jobs show at the bottom of the pull request: secrets (gitleaks), dependencies (npm audit), code (Semgrep), terraform (Checkov), image (Trivy).

**7.2** Read each job's log. On the first run some will be red. Fix or skip each finding (Steps 2 to 6) until all five are green, then merge.

**7.3** Make them required: Settings, Rules, Rulesets, protect-main, Require status checks to pass, Add checks, and add all five job names. From now on nothing merges into main unless every check passes.

**7.4** If your repository has no infra folder yet, delete the iac job or point directory: at the folder that holds your Terraform.

### Step 8. DAST basics with OWASP ZAP

DAST attacks the running site from the outside, the way a scanner on the internet would. The ZAP baseline scan is the gentle version: it crawls the site for a minute, looks at every response, and reports problems such as missing security headers, cookies without Secure or HttpOnly, and server version leaks. It sends no attack payloads.

Scan only sites you own. Your lab's URL (the APP_URL variable from the CI/CD guide: lab-alb's DNS name or your domain) is fine.

**8.1** Create .github/workflows/dast.yml:

```
name: DAST (ZAP baseline)

on:
  workflow_dispatch:
  schedule:
    - cron: "0 3 * * 3"    # Wednesdays 03:00 UTC

permissions:
  contents: read
  issues: write            # ZAP opens or updates an issue with the report

jobs:
  zap:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v7
      - name: ZAP baseline scan
        uses: zaproxy/action-baseline@v0.15.0
        with:
          target: ${{ vars.APP_URL }}
          rules_file_name: .zap/rules.tsv
          cmd_options: "-a"        # include the alpha passive rules
          fail_action: false       # report only, for now
          allow_issue_writing: true
```

**8.2** Create .zap/rules.tsv to tune the rules. Each line is a rule ID, a tab, then IGNORE, WARN or FAIL, a tab, and the rule name for your own reference:

```
10038	WARN	Content Security Policy (CSP) Header Not Set
10020	FAIL	Missing Anti-clickjacking Header
10021	FAIL	X-Content-Type-Options Header Missing
10035	WARN	Strict-Transport-Security Header Not Set
```

**8.3** Run it: Actions, DAST (ZAP baseline), Run workflow. Download the zap_scan artifact from the run (an HTML report), or read the issue ZAP opens.

**8.4** Most first findings are missing headers. Add them in Nginx (Nginx guide) or in the app, for example with the helmet package in a Node.js app. Typical Nginx lines:

```
add_header X-Content-Type-Options "nosniff" always;
add_header X-Frame-Options "DENY" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Strict-Transport-Security "max-age=31536000" always;   # only once HTTPS works
server_tokens off;
```

**8.5** When the report is clean, set fail_action: true, so a new problem turns the run red. You can also start this workflow after each deploy by adding a workflow_run trigger on the Deploy to app-private workflow.

If you use AWS WAF on lab-alb (WAF and Shield guide), its rate-based rule may block the scan. Watch the WAF logs during the first run, and add the runner's traffic to an allow rule only if you must.

### Step 9. SBOM and image signing

**9.1 SBOM.** A software bill of materials lists every package and version inside an image. When a new vulnerability is announced, you search your SBOMs instead of rebuilding everything to find out if you are affected. The image job in Step 7 already makes one (sbom.cdx.json, CycloneDX format) and keeps it as a run artifact for 30 days. Inspector can also export SBOMs for everything it scans (Inspector console, Export SBOMs).

**9.2 Signing.** A signature proves that an image in ECR was built by your pipeline and not pushed by someone else. The simplest way on AWS is ECR managed signing, which signs each image automatically when it is pushed, using AWS Signer:

1. ECR console, Private registry, Features and settings, Managed signing, Create rule.
2. Create new AWS Signer profile. Profile name: lab_signing. Next.
3. Repository name filter: myapp. Next, Save.
4. Give github-actions-deploy permission to sign: add signer:SignPayload on arn:aws:signer:ap-south-1:123456789012:/signing-profiles/lab_signing to its deploy-myapp inline policy.

Check a pushed image:

```bash
aws ecr describe-image-signing-status --region ap-south-1 \
  --repository-name myapp --image-id imageTag=<tag>
```

Verifying signatures before a deploy needs the Notation CLI with the AWS Signer plugin; on EKS a policy engine (Kyverno or Ratify) can refuse unsigned images. Another common option is Sigstore cosign, which signs in the pipeline with a short-lived certificate tied to the GitHub OIDC token (sigstore/cosign-installer@v4 installs it).

### Step 10. Failing the build on high findings

Agree the rules once and write them down (in SECURITY.md), so every finding gets the same treatment:

| Severity | Pipeline | What you do |
| --- | --- | --- |
| Critical | Fails | Fix before merge. If it is already in production, fix within 2 days. |
| High | Fails | Fix before merge, or record an exception with a reason and an end date. |
| Medium | Reported | Fix within 30 days, or in the next Dependabot round. |
| Low and informational | Reported | Review monthly. |

**10.1** Exceptions live in the repository, next to the code: .trivyignore, .gitleaksignore, checkov:skip and nosemgrep comments. Each has a reason and, where the tool allows a comment, a review date. Because they are files, every exception goes through a pull request and a review.

**10.2** A scan that can't run is not a pass. If a scanner job errors out (network, rate limit), re-run it; do not mark the check optional to get a merge through.

**10.3** Every week, look at Dependabot pull requests, the Monday scheduled security run, and Security Hub CSPM (Step 17). Fifteen minutes a week keeps the list short.

### Step 11. OIDC instead of long-lived keys

Your CI/CD guide already connects GitHub to AWS with OIDC (Part B there), so the pipeline holds no AWS keys. Check that nothing older is left behind:

**11.1** In GitHub: Settings, Secrets and variables, Actions. Delete any AWS_ACCESS_KEY_ID or AWS_SECRET_ACCESS_KEY secrets.

**11.2** In AWS, list every access key in the account and when it was last used:

```bash
aws iam generate-credential-report
aws iam get-credential-report --query Content --output text | base64 --decode | \
  cut -d, -f1,4,9,10,11 | column -t -s,
```

Deactivate and delete keys that are not needed. Keys you still need for the AWS CLI on your laptop are better replaced with aws login or IAM Identity Center sign-in, which give short-lived credentials too.

**11.3** Keep the trust policy of github-actions-deploy tied to repo:YOUR-GITHUB-USER/myapp on main and the production environment only (CI/CD guide, Step 6). Never a wildcard.

**11.4** Least privilege in workflows: keep permissions: contents: read at the top of every workflow, and give id-token: write only to jobs that talk to AWS. security.yml and dast.yml have no id-token permission, so even a malicious pull request can't reach AWS through them.

**11.5** Never use the pull_request_target trigger to check out and run code from a pull request. It runs with your secrets and write permissions.

## Part B: AWS security services

Turn these on in this order: CloudTrail, then Config, GuardDuty, Inspector, Access Analyzer, Security Hub CSPM, and finally the alerts. Security Hub CSPM uses Config to run its checks, so Config comes first. Do everything in ap-south-1 unless a step says otherwise.

### Step 12. CloudTrail: a record of every API call

Event history (CloudTrail console) already keeps 90 days of management events for free. A trail keeps them for as long as you like, in S3, and covers every region.

**12.1** CloudTrail console, Trails, Create trail.

1. Trail name: lab-trail.
2. Storage location: Create new S3 bucket. Name: lab-cloudtrail-123456789012.
3. Log file SSE-KMS encryption: you may untick it for the lab (S3 encrypts the files anyway). Keep Log file validation ticked.
4. CloudWatch Logs: Enabled, new log group aws-cloudtrail-logs-lab, new IAM role CloudTrailRoleForCloudWatchLogs_lab. This lets you search and alarm on events (CloudWatch guide).
5. Next. Event type: Management events only, API activity Read and Write. Next, Create trail.

A trail made in the console covers all regions by default. That matters: an attacker with your keys will start servers in a region you never look at.

**12.2** Find out who did something:

```bash
# Who changed security groups lately
aws cloudtrail lookup-events --region ap-south-1 --max-results 10 \
  --lookup-attributes AttributeKey=EventName,AttributeValue=AuthorizeSecurityGroupIngress \
  --query "Events[].[EventTime,Username,EventName]" --output table

# Recent console sign-ins (sign-in events are recorded in us-east-1)
aws cloudtrail lookup-events --region us-east-1 --max-results 10 \
  --lookup-attributes AttributeKey=EventName,AttributeValue=ConsoleLogin \
  --query "Events[].[EventTime,Username]" --output table
```

**12.3** Protect the bucket: keep Block Public Access on, and add an S3 lifecycle rule to move logs to a cheaper storage class after 90 days and delete them after a year (S3 and CloudFront guide shows lifecycle rules).

### Step 13. AWS Config and its rules

Config records the settings of each resource over time (who changed what, and what it looked like before) and checks resources against rules.

**13.1** AWS Config console, Get started (or Settings, Edit).

1. Recording strategy: All resource types with customizable overrides. For a cheaper lab, choose Specific resource types and pick EC2 instances, security groups, IAM roles and users, S3 buckets, RDS instances and load balancers.
2. Recording frequency: Daily recording is cheaper than Continuous and enough for a lab.
3. Data governance: Create AWS Config service-linked role.
4. Delivery: Create a bucket (config-bucket-123456789012). Next.
5. Rules: skip here (13.2 adds them). Next, Confirm.

**13.2** Rules, Add rule, AWS managed rule. Add these one at a time (search by name, keep the defaults, Save):

| Rule | Checks that |
| --- | --- |
| restricted-ssh | No security group allows port 22 from 0.0.0.0/0 |
| ec2-imdsv2-check | Instances require IMDSv2 |
| ec2-ebs-encryption-by-default | New EBS volumes are encrypted by default |
| s3-bucket-public-read-prohibited | No bucket allows public read |
| iam-root-access-key-check | The root user has no access keys |
| root-account-mfa-enabled | The root user has MFA |
| iam-user-mfa-enabled | Every IAM user with a password has MFA |
| multi-region-cloudtrail-enabled | At least one trail covers all regions |
| rds-storage-encrypted | RDS databases are encrypted |

**13.3** Rules, pick a rule, Noncompliant resources. Fix each one, then Actions, Re-evaluate. Resources, pick one, Resource timeline shows every change and the CloudTrail event that made it.

Security Hub CSPM (Step 17) adds its own Config rules for its checks, with names starting securityhub-. You will see both sets; that is expected.

### Step 14. GuardDuty: threat detection

GuardDuty reads CloudTrail, VPC flow logs and DNS logs on its own (no setup on your side) and flags things like an EC2 instance talking to a known crypto-mining server, API calls from a Tor exit node, or your credentials used from an unusual place.

**14.1** GuardDuty console, Get started, Enable GuardDuty. Or:

```bash
aws guardduty create-detector --enable --region ap-south-1
```

**14.2** Protection plans: in the left menu, open each plan and decide. For the lab, turn on S3 Protection and Malware Protection for EC2. RDS Protection is useful once lab-db exists. EKS and Lambda protection only when you use them.

**14.3** Runtime Monitoring (optional) watches processes, files and network calls inside app-private. Runtime Monitoring, Configuration, Enable, and turn on Automated agent configuration for Amazon EC2. GuardDuty then installs its agent through Systems Manager, so app-private must show as online in Fleet Manager. Tag any instance you want to leave out with GuardDutyManaged = false, and turn on Allow tags in instance metadata on it.

**14.4** See what findings look like, without a real attack:

```bash
DID=$(aws guardduty list-detectors --region ap-south-1 --query "DetectorIds[0]" --output text)
aws guardduty create-sample-findings --region ap-south-1 --detector-id "$DID"
```

Findings, and filter by Sample = true. Each finding says what happened, which resource, and suggests what to do. Archive the samples when you are done (select, Actions, Archive).

GuardDuty works per region. Enable it in each region you use, and also in us-east-1, where global services such as IAM sign-ins show up.

### Step 15. Amazon Inspector: vulnerability scanning in AWS

Inspector finds vulnerable software on EC2 instances, in ECR images and in Lambda functions, and keeps re-checking as new vulnerabilities are published.

**15.1** Inspector console, Get started, Activate Inspector (or Activate scanning). Or:

```bash
aws inspector2 enable --region ap-south-1 --resource-types EC2 ECR LAMBDA
```

**15.2** EC2 scanning uses the SSM agent on app-private (already there for Session Manager). Instances that are not managed by SSM can still be scanned without an agent, from EBS snapshots, if you pick hybrid scanning under General settings, EC2 scanning settings.

**15.3** ECR scanning: activating Inspector for ECR switches your registry to enhanced scanning. Check it in ECR, Private registry, Features and settings, Scanning: Enhanced, with continuous scanning for myapp. Only recently pushed images are picked up at the start, and how recent depends on when Inspector was activated in your account: 7 days if activated on or after 15 October 2026, 14 days if activated between 16 May 2024 and 14 October 2026, 90 days before that ([Inspector ECR scanning](https://docs.aws.amazon.com/inspector/latest/user/enable-disable-scanning-ecr.html)). Push an image again to get an older one scanned. In Inspector, General settings, ECR re-scan duration sets how long images keep being re-scanned after a push.

**15.4** Look at the results: Findings, By instance, By container image or All findings, and filter Severity = Critical. Each finding names the package, the fixed version and the image or instance.

```bash
aws inspector2 list-findings --region ap-south-1 \
  --filter-criteria '{"severity":[{"comparison":"EQUALS","value":"CRITICAL"}],"findingStatus":[{"comparison":"EQUALS","value":"ACTIVE"}]}' \
  --query "findings[].[title,resources[0].id]" --output table
```

**15.5** Fix: for EC2, patch (Step 19). For ECR, rebuild the image on a newer base and redeploy through the pipeline; the old image's findings close once it is deleted by your ECR lifecycle rule.

### Step 16. IAM Access Analyzer and least privilege

**16.1** IAM console, Access analyzer, Create analyzer. Findings type: External access analysis. Name: lab-external-access. Zone of trust: Current account. Create.

```bash
aws accessanalyzer create-analyzer --region ap-south-1 \
  --analyzer-name lab-external-access --type ACCOUNT
```

It lists every resource shared outside your account: S3 buckets, IAM roles others can assume, KMS keys, Lambda functions, secrets and more. Each finding is either intended (Archive it) or a mistake (fix the policy). Your github-actions-deploy role shows up because GitHub's OIDC provider can assume it; that one is intended.

**16.2** Check any policy before you save it:

```bash
aws accessanalyzer validate-policy --region ap-south-1 \
  --policy-type IDENTITY_POLICY --policy-document file://deploy-myapp.json \
  --query "findings[].[findingType,issueCode,findingDetails]" --output table
```

The IAM policy editor runs the same check as you type (the panel under the JSON).

**16.3** Least privilege checklist for the lab:

- Root user: MFA on, no access keys, used only for the few tasks that need it.
- bayazid-admin: MFA on. Day-to-day work with a role that has less than AdministratorAccess once you know what you use.
- github-actions-deploy: only the deploy-myapp inline policy (CI/CD guide, Step 7), trust tied to one repository.
- EC2-SSM-Role: AmazonSSMManagedInstanceCore, AmazonEC2ContainerRegistryReadOnly and the one secret it reads (Secrets Manager guide). Nothing else.
- Unused access: the IAM role and user pages show Last activity. Remove roles, users, keys and permissions not used in 90 days. A role's Generate policy button (based on CloudTrail activity) writes a smaller policy from what the role really used.
- Access Analyzer can also run an unused access analyzer that finds these for you; unlike external access analysis it is a paid feature.

### Step 17. Security Hub CSPM: one place for findings

AWS renamed the original Security Hub to Security Hub CSPM in 2025, and launched a new, separate service called Security Hub that adds risk analysis on top. Security Hub CSPM is the one that runs the security standards (AWS Foundational Security Best Practices, CIS AWS Foundations) and collects findings from GuardDuty, Inspector, Config and Access Analyzer. Start with it.

**17.1** Security Hub CSPM console (search for Security Hub CSPM), Go to Security Hub CSPM. Under Security standards tick AWS Foundational Security Best Practices v1.0.0 and CIS AWS Foundations Benchmark (the newest version offered). Enable Security Hub CSPM. Or:

```bash
aws securityhub enable-security-hub --region ap-south-1 --enable-default-standards
```

**17.2** Wait a few hours for the first checks. Then Summary shows a score per standard, and Controls lists each failed check with a Remediation link.

**17.3** Work the list from Critical down. In a lab, some controls do not apply (for example multi-AZ for a test database). Disable those under Controls, pick the control, Disable, with a reason, so the score reflects what matters.

**17.4** Findings from other services: Integrations shows GuardDuty, Inspector, Config and IAM Access Analyzer as Accepting findings. Findings, filter by Product name, to see them side by side.

**17.5** The new Security Hub: once you are comfortable here, open the Security Hub console and look at its exposure findings, which link related problems (for example, an instance with a critical vulnerability that is also reachable from the internet). It reads from the same services, so nothing above is wasted.

### Step 18. Alerts that reach you

Findings are useless if nobody sees them. Send high-severity GuardDuty findings to the SNS topic lab-alerts (CloudWatch guide), which emails you.

**18.1** Amazon EventBridge console, Rules, Create rule. Name: guardduty-high. Event bus: default. Rule type: Rule with an event pattern. Next.

**18.2** Event source: AWS events. Creation method: Custom pattern (JSON editor). Paste:

```json
{
  "source": ["aws.guardduty"],
  "detail-type": ["GuardDuty Finding"],
  "detail": {
    "severity": [{ "numeric": [">=", 7] }]
  }
}
```

**18.3** Next. Target: AWS service, SNS topic, lab-alerts. Next, Next, Create rule. The console adds the permission EventBridge needs to publish to the topic.

**18.4** Test it: create sample findings again (Step 14.4). Within a few minutes you get an email with the finding as JSON.

**18.5** Make similar rules for Inspector (source aws.inspector2, detail-type Inspector2 Finding, detail.severity CRITICAL) and Security Hub CSPM (detail-type Security Hub Findings - Imported, detail.findings.Severity.Label CRITICAL or HIGH). Start with GuardDuty only; too many emails get ignored.

## Part C: Hardening app-private

### Step 19. Patching with Patch Manager

**19.1** Systems Manager console, Quick Setup, Patch Manager, Create.

1. Configuration name: lab-patch-policy.
2. Scanning and installation: Scan and install. Scanning schedule: daily. Installation schedule: custom cron, for example cron(0 21 ? \* THU \*), which is 21:00 UTC on Thursday, 03:00 on Friday in Dhaka.
3. Patch baseline: Use recommended defaults (AWS-UbuntuDefaultPatchBaseline for Ubuntu).
4. Patching log storage: optional S3 bucket.
5. Targets: Current Region; Specify instance tags: Name = app-private (add web-public too if it is running).
6. Rate control: Concurrency 1 target, error threshold 1.
7. Instance profile options: tick Add required IAM policies to existing instance profiles attached to your instances.
8. Create.

**19.2** Reboot setting: Reboot if needed. With one app server behind lab-alb, a reboot means a minute of downtime, so the schedule above is at night your time.

**19.3** Check it: Patch Manager, Compliance reporting. Or scan now from your laptop:

```bash
aws ssm send-command --region ap-south-1 --document-name AWS-RunPatchBaseline \
  --targets Key=tag:Name,Values=app-private --parameters Operation=Scan \
  --query Command.CommandId --output text

ID=$(aws ec2 describe-instances --region ap-south-1 \
  --filters "Name=tag:Name,Values=app-private" "Name=instance-state-name,Values=running" \
  --query "Reservations[0].Instances[0].InstanceId" --output text)
aws ssm describe-instance-patch-states --region ap-south-1 --instance-ids "$ID" \
  --query "InstancePatchStates[].[InstalledCount,MissingCount,FailedCount,OperationEndTime]" --output table
```

**19.4** Ubuntu also installs security updates by itself with unattended-upgrades. Check it is on, in a Session Manager shell:

```bash
systemctl status unattended-upgrades --no-pager
cat /etc/apt/apt.conf.d/20auto-upgrades
```

Both lines in that file should end in "1". Patch Manager gives you the report and the schedule; unattended-upgrades closes the gap between runs.

### Step 20. CIS-style hardening basics

The CIS Benchmarks are detailed hardening checklists for Ubuntu, Docker and AWS. These are the items that matter most for app-private. Do them in a Session Manager shell unless the step says laptop.

**20.1** Require IMDSv2 and keep containers away from the instance role (laptop):

```bash
aws ec2 modify-instance-metadata-options --region ap-south-1 --instance-id "$ID" \
  --http-tokens required --http-endpoint enabled --http-put-response-hop-limit 1
```

With a hop limit of 1, code inside a Docker container can't reach the metadata service, so it can't take the server's role credentials. The deploy still works, because the SSM commands run on the host. If an app inside a container needs AWS access, give it its own credentials rather than raising the limit.

**20.2** Turn on EBS encryption by default for new volumes (laptop). Existing volumes stay as they are; encrypt them by snapshot, copy with encryption, and restore if you need to.

```bash
aws ec2 enable-ebs-encryption-by-default --region ap-south-1
```

**20.3** No SSH at all: remove any port 22 rule from private-app-sg. If you only use Session Manager, switch SSH off on the server too:

```bash
sudo systemctl disable --now ssh.socket ssh.service
```

To keep SSH, at least check that password login and root login are off:

```bash
sudo sshd -T | grep -E "^(passwordauthentication|permitrootlogin)"
# want: passwordauthentication no, permitrootlogin no (or prohibit-password)
```

**20.4** Remove what you don't use, and record what happens:

```bash
sudo apt list --installed 2>/dev/null | wc -l
sudo apt purge -y telnet ftp 2>/dev/null; sudo apt autoremove -y
sudo apt install -y auditd
sudo systemctl enable --now auditd
```

auditd records security events (logins, sudo, changes to important files) in /var/log/audit/audit.log. The CloudWatch agent (CloudWatch guide) can send that file to CloudWatch Logs.

**20.5** Run a hardening scan to see what is left. Lynis is free and gives a score and a list of suggestions:

```bash
sudo apt install -y lynis
sudo lynis audit system --quick
```

Amazon Inspector can also run CIS Benchmark scans on EC2 (Inspector console, CIS scans), which check the server against the official CIS checklist on a schedule.

**20.6** Harden the container. In deploy.yml, add these flags to the docker run line (the Dockerfile from the Docker guide already runs as a non-root user):

```
--read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges:true
```

--read-only makes the container's files unchangeable, so an attacker can't drop tools into it; /tmp stays writable. --cap-drop ALL removes the extra Linux powers root has. Test the full line by hand on app-private first; if the app writes files somewhere else, add a --tmpfs or a volume for that folder.

**20.7** Secrets stay out of the image and out of GitHub: the app reads them from Secrets Manager at start (Secrets Manager guide), and the image scan in Step 5 also reports any secret baked into a layer.

## Part D: Costs, troubleshooting and next steps

### 21. Costs and clean-up

- **Pipeline tools** (gitleaks, Semgrep CE, Checkov, Trivy, ZAP, npm audit, Dependabot): free. They use GitHub Actions minutes, which are free on public repositories and limited by your plan on private ones.
- **GitHub Secret Protection and Code Security** on private repositories: paid GitHub add-ons. Not needed for this guide.
- **CloudTrail:** Event history is free, and the first trail's copy of management events is not charged; you pay for S3 storage and for the CloudWatch Logs copy.
- **GuardDuty, Inspector, Security Hub CSPM:** each has a free trial when you first turn it on in a region, and each console has a Usage page that estimates your monthly cost. Check it at the end of the trial.
- **AWS Config:** charged per configuration item recorded and per rule evaluation. Daily recording and fewer resource types keep it small.
- **IAM Access Analyzer:** external access analysis is free; unused access analysis is paid.
- **ECR managed signing and Patch Manager:** check the AWS Signer and Systems Manager pricing pages before using them at scale.

I did not check current prices for this guide, so check each pricing page before you plan a budget.

To turn things off when the lab is finished: GuardDuty, Settings, Disable GuardDuty; Inspector, Account management, Deactivate; Security Hub CSPM, Settings, General, Disable; AWS Config, Settings, Edit, untick recording (and delete its rules); CloudTrail, Trails, lab-trail, Delete; Access Analyzer, delete lab-external-access; EventBridge, delete guardduty-high; Quick Setup, delete lab-patch-policy. Empty and delete the CloudTrail and Config S3 buckets last.

### 22. Troubleshooting

| What you see | Likely cause | Fix |
| --- | --- | --- |
| gitleaks: missing gitleaks license | The repository belongs to a GitHub organization | Get a free key at gitleaks.io and add it as the GITLEAKS_LICENSE secret, then uncomment that line in security.yml. |
| gitleaks fails on an old commit you already fixed | It scans the whole history | Rotate the secret (Step 2.5), then add the finding's fingerprint to .gitleaksignore. |
| gitleaks job fails with Resource not accessible by integration | The job can't comment on the pull request | Keep pull-requests: write on the secrets job, or set GITLEAKS_ENABLE_COMMENTS: false. |
| npm audit fails on a package you don't use directly | A dependency of a dependency is vulnerable | Run npm audit fix, or npm update that package; if no fix exists, add an overrides entry in package.json for a safe version. |
| Semgrep reports many findings on the first run | The rule pack is broad | Fix real ones, mark false positives with nosemgrep and a reason, and keep --severity ERROR in CI. |
| Checkov: Directory infra does not exist | Terraform is in another folder, or not in this repository | Change directory: in the iac job, or remove the job. |
| Trivy: TOOMANYREQUESTS or database download failed | The vulnerability database download hit a rate limit | Re-run the job. If it keeps happening, cache the Trivy database with actions/cache, or use the mirror options in the trivy-action README. |
| Trivy fails on a CVE in the base image you can't fix yet | No fixed version exists, or the base image is old | Move to the newest base tag first. If there is still no fix, add the CVE to .trivyignore with a reason and a date. |
| Deploy: image not found after the Trivy step | The build used push: true or no load: true | Use load: true and push: false in the build step, then the separate Push to ECR step (Step 5.4). |
| ZAP baseline times out or gets 403 | AWS WAF on lab-alb blocks or rate-limits the scan, or APP_URL is wrong | Check the APP_URL variable opens in a browser; read the WAF logs for blocked requests. |
| ZAP opens a new issue every run | allow_issue_writing is on | That is expected; it updates the same issue. Set it to false to only keep the artifact. |
| Inspector shows ECR images as SCAN_ELIGIBILITY_EXPIRED | The image was pushed before the eligibility window (7, 14 or 90 days, see Step 15.3), or the re-scan period ended | Push the image again (redeploy), or lengthen the ECR re-scan duration in Inspector settings. |
| Inspector shows app-private as Unmanaged EC2 instance | The SSM agent is not online | Fix Session Manager first (Session Manager guide), or turn on agentless (hybrid) scanning. |
| GuardDuty Runtime Monitoring coverage is Unhealthy | The agent could not install, or the instance can't reach the GuardDuty endpoint | Check Fleet Manager shows app-private online and that it can reach the internet through the NAT gateway (or add the GuardDuty data VPC endpoint). |
| No email from the guardduty-high rule | The SNS subscription is not confirmed, or the topic policy does not allow EventBridge | Confirm the subscription email; if you made the rule with the CLI, add events.amazonaws.com to the topic's access policy. |
| Security Hub CSPM controls show No data | AWS Config is not recording, or the first checks have not run yet | Turn on Config recording (Step 13.1) and wait a few hours. |
| Patch Manager: instance not reported | Quick Setup could not attach the policies, or the tag does not match | Check EC2-SSM-Role has AmazonSSMManagedInstanceCore and the Quick Setup patch policies; check the Name tag. |
| The app fails after adding --read-only | The app writes files outside /tmp | Find the folder in docker logs and add --tmpfs for it (or a volume if the data must stay). |
| aws commands in containers stop working after 20.1 | Hop limit 1 blocks the metadata service from containers | Intended. Give that container its own credentials, or set the hop limit to 2 only if you accept the risk. |

### 23. Related guides

- [CI/CD with GitHub Actions on AWS](../06-cicd-gitops/01-github-actions.md): the myapp repository, ci.yml, deploy.yml, OIDC and the github-actions-deploy role that this guide builds on.
- [Docker on AWS](../05-containers/01-docker.md): the Dockerfile (non-root user), ECR repository and container flags.
- [Terraform on AWS](../04-iam-and-iac/02-terraform.md): the infrastructure code that Checkov scans.
- [Secrets Manager](../03-storage-databases-monitoring/03-secrets-manager.md): where app secrets live, so they never reach GitHub or an image.
- [AWS WAF and Shield](01-waf-and-shield.md): blocking attacks in front of lab-alb, the runtime partner of the ZAP scan.
- [Session Manager](../02-website-on-ec2/02-session-manager.md): access without SSH, which Patch Manager, Inspector and GuardDuty's agent also rely on.
- [CloudWatch monitoring](../03-storage-databases-monitoring/07-cloudwatch.md): the lab-alerts SNS topic and log groups used for alerts here.

### 24. Quick reference

**New files in the repository:**

```
myapp/
  .github/CODEOWNERS
  .github/dependabot.yml
  .github/workflows/security.yml   # gitleaks, npm audit, Semgrep, Checkov, Trivy
  .github/workflows/dast.yml       # ZAP baseline, weekly and by hand
  .zap/rules.tsv
  .trivyignore                     # accepted CVEs, with reasons and dates
  .gitleaksignore                  # accepted secret findings (fingerprints)
  SECURITY.md                      # threat model and severity rules
```

**AWS pieces:** trail lab-trail (all regions, bucket lab-cloudtrail-123456789012), AWS Config with 9 managed rules, GuardDuty (plus optional EC2 Runtime Monitoring), Inspector for EC2, ECR and Lambda, analyzer lab-external-access, Security Hub CSPM with FSBP and CIS, EventBridge rule guardduty-high to lab-alerts, Quick Setup lab-patch-policy, ECR managed signing profile lab_signing.

**Weekly routine (15 minutes):** merge green Dependabot pull requests; read the Monday security run and the Wednesday ZAP report; Security Hub CSPM, Controls, failed Critical and High; Inspector, Critical findings; GuardDuty, new findings; review .trivyignore dates.

**Order to remember:** threat model, protect main, gitleaks, dependencies, Semgrep, Trivy before push, Checkov, security.yml required, ZAP, SBOM and signing, OIDC check, then CloudTrail, Config, GuardDuty, Inspector, Access Analyzer, Security Hub CSPM, alerts, then patching and hardening of app-private.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: AWS WAF and Shield](01-waf-and-shield.md) · [Phase index](README.md) · [Next: AWS Organizations and multi-account setup →](03-aws-organizations.md)

<!-- /github-only -->
