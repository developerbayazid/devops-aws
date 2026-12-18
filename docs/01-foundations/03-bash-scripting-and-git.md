<!-- github-only -->

[Home](../../README.md) / [Phase 1: Foundations](README.md) / Bash scripting and Git

[← Previous: Linux commands for AWS EC2 servers](02-linux-commands-for-ec2.md) · [Phase index](README.md) · [Next: Nginx on public and private servers →](../02-website-on-ec2/01-nginx-public-and-private.md)

<!-- /github-only -->

# Bash scripting and Git

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/bash-and-git/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/bash-and-git/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 3 of 3** in Phase 1: Foundations\
> **Know first:** Linux commands.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Before you start](#before-you-start)
  - [Step 0: Open a Bash shell on app-private](#step-0-open-a-bash-shell-on-app-private)
- [Part A: Bash scripting basics](#part-a-bash-scripting-basics)
  - [Step 1: Your first script (shebang and running it)](#step-1-your-first-script-shebang-and-running-it)
  - [Step 2: Variables and quoting](#step-2-variables-and-quoting)
  - [Step 3: Script arguments](#step-3-script-arguments)
  - [Step 4: Conditionals (if, test, case)](#step-4-conditionals-if-test-case)
  - [Step 5: Loops (for, while, until)](#step-5-loops-for-while-until)
  - [Step 6: Functions](#step-6-functions)
  - [Step 7: Exit codes and set -euo pipefail](#step-7-exit-codes-and-set--euo-pipefail)
  - [Step 8: Reading files and input](#step-8-reading-files-and-input)
  - [Step 9: Text tools (grep, sed, awk, cut, sort)](#step-9-text-tools-grep-sed-awk-cut-sort)
  - [Step 10: Run scripts on a schedule with cron](#step-10-run-scripts-on-a-schedule-with-cron)
  - [Step 11: Check your scripts with ShellCheck](#step-11-check-your-scripts-with-shellcheck)
- [Part B: Practical scripts for your lab](#part-b-practical-scripts-for-your-lab)
  - [Step 12: Health check script](#step-12-health-check-script)
  - [Step 13: Log clean-up script](#step-13-log-clean-up-script)
  - [Step 14: Backup to S3 with the AWS CLI](#step-14-backup-to-s3-with-the-aws-cli)
  - [Step 15: Deploy script](#step-15-deploy-script)
- [Part C: Git basics](#part-c-git-basics)
  - [Step 16: Install and set up Git](#step-16-install-and-set-up-git)
  - [Step 17: Create or clone a repository](#step-17-create-or-clone-a-repository)
  - [Step 18: Add and commit](#step-18-add-and-commit)
  - [Step 19: Ignore files with .gitignore](#step-19-ignore-files-with-gitignore)
  - [Step 20: Branches](#step-20-branches)
  - [Step 21: Merge and rebase](#step-21-merge-and-rebase)
  - [Step 22: Remotes and GitHub](#step-22-remotes-and-github)
  - [Step 23: Pull requests](#step-23-pull-requests)
  - [Step 24: Resolve merge conflicts](#step-24-resolve-merge-conflicts)
  - [Step 25: Tags and stash](#step-25-tags-and-stash)
  - [Step 26: Undo mistakes](#step-26-undo-mistakes)
  - [Step 27: SSH keys for GitHub](#step-27-ssh-keys-for-github)
  - [Step 28: A simple branching workflow](#step-28-a-simple-branching-workflow)
- [Troubleshooting](#troubleshooting)
- [Quick reference](#quick-reference)
- [Related guides](#related-guides)

<!-- /github-only -->

This guide teaches Bash scripting and Git for your DevOps work, with every example fitted to your Mumbai lab (ap-south-1): the private server `app-private` running Nginx, reached through Session Manager. Work through it in order. Each step has numbered actions and code you can copy.

For single Linux commands (files, permissions, processes, disk, networking) use your [Linux commands for AWS EC2 servers](02-linux-commands-for-ec2.md) guide. For running these scripts automatically from GitHub, use your [CI/CD with GitHub Actions on AWS](../06-cicd-gitops/01-github-actions.md) guide. This guide does not repeat them.

## Before you start

### Step 0: Open a Bash shell on app-private

1. Open the AWS console in **Asia Pacific (Mumbai)**, go to **EC2**, **Instances**, select `app-private`.
2. Click **Connect**, **Session Manager** tab, **Connect**.
3. Session Manager starts you as `ssm-user` in a plain `sh` shell. Switch to the `ubuntu` user and Bash:

```bash
sudo su - ubuntu
echo "$SHELL"        # should print /bin/bash
bash --version | head -1
```

4. Make a folder for your practice scripts:

```bash
mkdir -p ~/scripts && cd ~/scripts
```

You can also practise on your laptop (macOS Terminal, Linux, or WSL on Windows). Everything in Part A works the same there, except the AWS and Nginx lines.

## Part A: Bash scripting basics

### Step 1: Your first script (shebang and running it)

1. Create the file:

```bash
nano hello.sh
```

2. Type this and save (Ctrl+O, Enter, Ctrl+X):

```bash
#!/usr/bin/env bash
# hello.sh - my first script
echo "Hello from $(hostname) at $(date)"
```

3. Make it executable and run it:

```bash
chmod +x hello.sh
./hello.sh
```

4. Other ways to run it:

```bash
bash hello.sh         # runs even without execute permission
sudo ./hello.sh       # runs as root
```

The first line, `#!/usr/bin/env bash`, is the shebang. It tells Linux which program runs the file. Without it, `./hello.sh` may run in `sh`, which lacks many Bash features.

To run your script from anywhere, copy it into a folder on your PATH:

```bash
sudo cp hello.sh /usr/local/bin/hello
hello
```

### Step 2: Variables and quoting

1. Set and read variables. No spaces around `=`:

```
NAME="app-private"
REGION="ap-south-1"
echo "Server $NAME is in $REGION"
echo "Log file: ${NAME}_backup.log"     # braces mark where the name ends
```

2. Save a command's output in a variable:

```
TODAY="$(date +%F)"
FREE_DISK="$(df -h / | awk 'NR==2 {print $4}')"
echo "On $TODAY the root disk has $FREE_DISK free"
```

3. Learn the three kinds of quotes:

| Quote | What happens | Example |
| --- | --- | --- |
| Double quotes "..." | Variables and commands are expanded, spaces are kept | echo "Hi $USER" prints Hi ubuntu |
| Single quotes '...' | Nothing is expanded, text stays as typed | echo 'Hi $USER' prints Hi $USER |
| No quotes | Words split on spaces and \* expands to file names | rm $FILE can delete the wrong files |

Rule: always put variables in double quotes, like `"$FILE"`. A file name with a space breaks unquoted scripts.

4. Environment variables are passed to programs you start. Use `export` for them:

```bash
export AWS_REGION="ap-south-1"
aws sts get-caller-identity      # the AWS CLI reads AWS_REGION
```

5. Default values save a lot of if statements:

```
ENVIRONMENT="${ENVIRONMENT:-dev}"      # use dev if ENVIRONMENT is empty
echo "Running in $ENVIRONMENT"
```

### Step 3: Script arguments

1. Create `args.sh`:

```bash
#!/usr/bin/env bash
echo "Script name: $0"
echo "First argument: $1"
echo "Second argument: $2"
echo "Number of arguments: $#"
echo "All arguments: $@"
```

2. Run it:

```bash
chmod +x args.sh
./args.sh nginx 14
```

3. Check that the right arguments were given and print how to use the script if not:

```bash
#!/usr/bin/env bash
if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <service-name>" >&2
  exit 1
fi
SERVICE="$1"
systemctl status "$SERVICE" --no-pager
```

`>&2` sends the message to standard error, so it shows on screen even when normal output goes to a file.

### Step 4: Conditionals (if, test, case)

1. Compare text and numbers:

```bash
#!/usr/bin/env bash
DISK_USED="$(df / --output=pcent | tail -1 | tr -dc '0-9')"

if [[ "$DISK_USED" -ge 90 ]]; then
  echo "CRITICAL: disk at ${DISK_USED}%"
elif [[ "$DISK_USED" -ge 75 ]]; then
  echo "WARNING: disk at ${DISK_USED}%"
else
  echo "OK: disk at ${DISK_USED}%"
fi
```

2. The tests you will use most:

| Test | True when |
| --- | --- |
| `[[ -f "$F" ]]` | F is a file that exists |
| `[[ -d "$D" ]]` | D is a folder that exists |
| `[[ -x "$F" ]]` | F can be executed |
| `[[ -z "$V" ]]` | V is empty |
| `[[ -n "$V" ]]` | V is not empty |
| `[[ "$A" == "$B" ]]` | two strings are the same |
| `[[ "$A" != "$B" ]]` | two strings differ |
| `[[ "$N" -eq 5 ]]` | number equals 5 (also -ne, -lt, -le, -gt, -ge) |
| `[[ "$S" == *.log ]]` | S ends in .log (pattern match) |

3. Use `case` when one value can have many choices:

```bash
#!/usr/bin/env bash
case "$1" in
  start|stop|restart|reload)
    sudo systemctl "$1" nginx
    ;;
  status)
    systemctl status nginx --no-pager
    ;;
  *)
    echo "Usage: $0 {start|stop|restart|reload|status}" >&2
    exit 1
    ;;
esac
```

### Step 5: Loops (for, while, until)

1. Loop over a list:

```bash
for SERVICE in nginx ssh amazon-ssm-agent; do
  echo "$SERVICE: $(systemctl is-active "$SERVICE")"
done
```

The SSM agent on Ubuntu is installed as a snap, so its service may be named `snap.amazon-ssm-agent.amazon-ssm-agent`. Check with `systemctl list-units | grep ssm`.

2. Loop over files (no `ls` needed):

```bash
for FILE in /var/log/nginx/*.log; do
  echo "$FILE has $(wc -l < "$FILE") lines"
done
```

3. Count with numbers:

```bash
for i in {1..5}; do
  echo "Attempt $i"
done
```

4. Read a file line by line with `while`:

```bash
while IFS= read -r LINE; do
  echo "Line: $LINE"
done < /etc/hosts
```

5. Wait until something is ready with `until`:

```
until curl -s -o /dev/null http://localhost/; do
  echo "Waiting for Nginx..."
  sleep 2
done
echo "Nginx is answering"
```

Use `break` to leave a loop early and `continue` to skip to the next round.

### Step 6: Functions

1. Put repeated work in a function. `local` keeps a variable inside it:

```bash
#!/usr/bin/env bash

log() {
  local LEVEL="$1"; shift
  echo "$(date '+%F %T') [$LEVEL] $*"
}

check_service() {
  local NAME="$1"
  if systemctl is-active --quiet "$NAME"; then
    log INFO "$NAME is running"
    return 0
  else
    log ERROR "$NAME is down"
    return 1
  fi
}

check_service nginx || log WARN "Try: sudo systemctl start nginx"
```

2. A function returns an exit code (0 to 255) with `return`. To return text, `echo` it and catch it with `$(...)`.

### Step 7: Exit codes and set -euo pipefail

1. Every command ends with an exit code: 0 means success, anything else means failure. See the last one with `$?`:

```bash
ls /etc/nginx; echo "exit code: $?"      # 0
ls /nope;      echo "exit code: $?"      # 2
```

2. Chain commands on success or failure:

```bash
sudo nginx -t && sudo systemctl reload nginx     # reload only if the config test passes
mkdir /data || echo "Could not create /data"     # runs only on failure
```

3. Start every real script with this "strict mode" line:

```bash
#!/usr/bin/env bash
set -euo pipefail
```

| Option | What it does |
| --- | --- |
| -e | Stop the script as soon as a command fails |
| -u | Stop if you use a variable that was never set (catches typos) |
| -o pipefail | A pipe fails if any command in it fails, not only the last one |

4. When a failure is expected and fine, say so with `|| true`:

```bash
grep -q "error" app.log || true
```

5. Clean up or report on exit with `trap`:

```
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT                         # always runs when the script ends
trap 'echo "Failed on line $LINENO" >&2' ERR     # runs when a command fails
```

6. To debug, run the script with tracing. It prints each command before running it:

```bash
bash -x ./myscript.sh
```

### Step 8: Reading files and input

1. Read one value from the user:

```
read -rp "Which environment (dev/prod)? " ENVIRONMENT
echo "You chose $ENVIRONMENT"
```

2. Read a config file of KEY=value lines. Create `lab.conf`:

```
BUCKET=bayazid-lab-backups-2026
REGION=ap-south-1
KEEP_DAYS=14
```

3. Load it into a script with `source`:

```bash
#!/usr/bin/env bash
set -euo pipefail
source ./lab.conf
echo "Backups go to $BUCKET in $REGION, kept $KEEP_DAYS days"
```

4. Read a CSV file and split it on commas:

```bash
while IFS=, read -r NAME IP ROLE; do
  echo "$NAME ($ROLE) is at $IP"
done < servers.csv
```

5. Write to files. One `>` replaces the file, two `>>` add to the end:

```bash
echo "first line" > out.txt
echo "next line" >> out.txt
cat <<EOF > /tmp/note.txt
Server: $(hostname)
Date:   $(date)
EOF
```

### Step 9: Text tools (grep, sed, awk, cut, sort)

Practise on the Nginx access log. Each line starts with the visitor's IP and holds the request and the status code.

1. `grep` finds lines:

```bash
grep " 404 " /var/log/nginx/access.log            # lines with a 404
grep -c " 500 " /var/log/nginx/access.log         # count 500 errors
grep -i "error" /var/log/nginx/error.log | tail   # ignore case, last 10
grep -rn "server_name" /etc/nginx/                # search all files, show line numbers
grep -v "health" /var/log/nginx/access.log        # lines WITHOUT "health"
```

2. `cut` takes columns:

```
cut -d' ' -f1 /var/log/nginx/access.log | head    # first field = client IP
cut -d: -f1 /etc/passwd                           # user names
```

3. `sort` and `uniq` count things. Top 10 visitor IPs:

```
cut -d' ' -f1 /var/log/nginx/access.log | sort | uniq -c | sort -rn | head -10
```

4. `awk` works on columns and can do sums:

```
awk '{print $1, $9}' /var/log/nginx/access.log | head          # IP and status code
awk '$9 >= 500 {print $7}' /var/log/nginx/access.log | sort | uniq -c   # URLs that gave 5xx
awk '{s[$9]++} END {for (c in s) print c, s[c]}' /var/log/nginx/access.log   # count per status
```

5. `sed` changes text. Without `-i` it only prints; with `-i` it edits the file:

```
sed 's/8080/9090/g' app.conf                       # preview the change
sudo sed -i.bak 's/listen 80;/listen 8080;/' /etc/nginx/sites-available/default   # edit, keep a .bak copy
sed -n '10,20p' /var/log/syslog                    # print lines 10 to 20
sed '/^#/d' lab.conf                               # hide comment lines
```

After any change to Nginx config, run `sudo nginx -t` before you reload.

### Step 10: Run scripts on a schedule with cron

1. Check the server's clock and time zone. EC2 servers use UTC by default:

```
timedatectl
```

2. Either write cron times in UTC (Dhaka is UTC+6), or set the server to Dhaka time:

```bash
sudo timedatectl set-timezone Asia/Dhaka
```

3. Open root's cron table (scripts that touch /var/log or Nginx need root):

```bash
sudo crontab -e
```

4. Each line is: minute, hour, day of month, month, day of week, command.

| Schedule | Cron line |
| --- | --- |
| Every 5 minutes | `*/5 * * * * /usr/local/bin/health-check.sh` |
| Every day at 02:30 | `30 2 * * * /usr/local/bin/backup-to-s3.sh` |
| Every Sunday at 03:00 | `0 3 * * 0 /usr/local/bin/log-cleanup.sh` |
| Weekdays at 09:00 (Sun to Thu) | `0 9 * * 0-4 /usr/local/bin/report.sh` |
| At every reboot | @reboot /usr/local/bin/startup-note.sh |

5. Always use full paths and send output to a log, because cron runs with almost no PATH and no screen:

```
30 2 * * * /usr/local/bin/backup-to-s3.sh >> /var/log/lab-backup.log 2>&1
```

6. Check that cron ran your job:

```bash
sudo crontab -l
grep CRON /var/log/syslog | tail
```

### Step 11: Check your scripts with ShellCheck

ShellCheck reads a script and warns about bugs such as missing quotes and unused variables.

1. Install it:

```bash
sudo apt update && sudo apt install -y shellcheck
```

2. Check a script:

```bash
shellcheck ~/scripts/*.sh
```

3. Each warning has a code like SC2086 ("double quote to prevent word splitting"). Fix the line, or search the code online for an explanation. Aim for no warnings before a script goes into cron or a deploy.

## Part B: Practical scripts for your lab

Save each script in `/usr/local/bin/` on `app-private`, make it executable with `sudo chmod +x`, and run `shellcheck` on it.

### Step 12: Health check script

This script asks Nginx for a page. If it does not answer with 200, it writes to a log and restarts Nginx.

1. Create the file:

```bash
sudo nano /usr/local/bin/health-check.sh
```

2. Paste:

```bash
#!/usr/bin/env bash
# health-check.sh - restart Nginx if the site stops answering
set -euo pipefail

URL="${1:-http://localhost/}"
LOG="/var/log/lab-health.log"

code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "$URL" || true)"

if [[ "$code" == "200" ]]; then
  echo "$(date -Is) OK $URL" >> "$LOG"
else
  echo "$(date -Is) FAIL $URL code=$code, restarting nginx" >> "$LOG"
  systemctl restart nginx
  exit 1
fi
```

3. Make it executable and test it:

```bash
sudo chmod +x /usr/local/bin/health-check.sh
sudo /usr/local/bin/health-check.sh && tail -1 /var/log/lab-health.log
```

4. Open root's crontab with `sudo crontab -e` and add this line to run it every 5 minutes:

```text
*/5 * * * * /usr/local/bin/health-check.sh >/dev/null 2>&1
```

The [CloudWatch guide](../03-storage-databases-monitoring/07-cloudwatch.md) covers alarms that watch the server from outside. This script is the simple self-repair on the server itself.

### Step 13: Log clean-up script

1. Create `/usr/local/bin/log-cleanup.sh`:

```bash
#!/usr/bin/env bash
# log-cleanup.sh - delete old compressed logs and trim the journal
set -euo pipefail

LOG_DIR="/var/log/nginx"
DAYS="${1:-14}"

echo "$(date -Is) Removing .gz logs older than $DAYS days from $LOG_DIR"
find "$LOG_DIR" -type f -name '*.gz' -mtime +"$DAYS" -print -delete

journalctl --vacuum-time=7d
df -h /
```

2. Test it first without deleting: replace `-print -delete` with `-print` and run it. When the list looks right, put `-delete` back.
3. Schedule it weekly:

```
0 3 * * 0 /usr/local/bin/log-cleanup.sh >> /var/log/lab-cleanup.log 2>&1
```

Ubuntu already rotates Nginx logs with logrotate (see /etc/logrotate.d/nginx). This script only clears what is older than you want to keep.

### Step 14: Backup to S3 with the AWS CLI

1. Create a bucket once, from your laptop or CloudShell (bucket names are global, so change the name if it is taken):

```bash
aws s3 mb s3://bayazid-lab-backups-2026 --region ap-south-1
```

2. Let `app-private` write to it. In **IAM**, **Roles**, `EC2-SSM-Role`, **Add permissions**, **Create inline policy**, **JSON**, paste this, and name it `lab-backup-s3`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::bayazid-lab-backups-2026",
        "arn:aws:s3:::bayazid-lab-backups-2026/*"
      ]
    }
  ]
}
```

3. On `app-private`, install the AWS CLI if `aws --version` fails:

```bash
sudo snap install aws-cli --classic
aws --version
```

4. Create `/usr/local/bin/backup-to-s3.sh`:

```bash
#!/usr/bin/env bash
# backup-to-s3.sh - archive the website and Nginx config to S3
set -euo pipefail

BUCKET="bayazid-lab-backups-2026"
REGION="ap-south-1"
STAMP="$(date +%F_%H%M)"
ARCHIVE="/tmp/app-private-${STAMP}.tar.gz"

trap 'rm -f "$ARCHIVE"' EXIT

tar -czf "$ARCHIVE" /var/www/html /etc/nginx
aws s3 cp "$ARCHIVE" "s3://${BUCKET}/app-private/" --region "$REGION"

echo "$(date -Is) Backup uploaded: s3://${BUCKET}/app-private/$(basename "$ARCHIVE")"
```

5. Test it, then check the bucket:

```bash
sudo chmod +x /usr/local/bin/backup-to-s3.sh
sudo /usr/local/bin/backup-to-s3.sh
aws s3 ls s3://bayazid-lab-backups-2026/app-private/
```

6. Schedule it daily and let an S3 lifecycle rule delete old copies (the [S3 and CloudFront guide](../03-storage-databases-monitoring/01-s3-and-cloudfront.md) shows lifecycle rules):

```
30 2 * * * /usr/local/bin/backup-to-s3.sh >> /var/log/lab-backup.log 2>&1
```

`app-private` reaches S3 through the NAT gateway. An S3 gateway endpoint in `lab-vpc` would send that traffic privately and without NAT data charges.

### Step 15: Deploy script

This script pulls a version of your site from GitHub and puts it live. It uses a Git repository, so finish Part C first, then come back.

1. Clone your repository once on `app-private` (Step 27 shows the deploy key that lets the server read a private repo):

```bash
sudo git clone git@github.com:YOUR-USER/lab-site.git /opt/lab-site
```

2. Create `/usr/local/bin/deploy.sh`:

```bash
#!/usr/bin/env bash
# deploy.sh - deploy a branch or tag of lab-site to Nginx
# usage: deploy.sh [branch-or-tag]   (default: main)
set -euo pipefail

REPO_DIR="/opt/lab-site"
WEB_DIR="/var/www/html"
BACKUP_DIR="/var/backups/site-$(date +%F_%H%M)"
REF="${1:-main}"

trap 'echo "Deploy FAILED on line $LINENO" >&2' ERR

cd "$REPO_DIR"
git fetch --tags --prune origin

if git rev-parse -q --verify "refs/tags/$REF" >/dev/null; then
  TARGET="$REF"
else
  TARGET="origin/$REF"
fi

git checkout --quiet --detach "$TARGET"

cp -a "$WEB_DIR" "$BACKUP_DIR"
rsync -a --delete --exclude '.git' "$REPO_DIR/site/" "$WEB_DIR/"

nginx -t
systemctl reload nginx

echo "Deployed $REF ($(git rev-parse --short HEAD)). Old site saved in $BACKUP_DIR"
```

3. Run it:

```bash
sudo chmod +x /usr/local/bin/deploy.sh
sudo /usr/local/bin/deploy.sh            # deploy main
sudo /usr/local/bin/deploy.sh v1.0.0     # deploy a tag
```

4. Roll back by deploying the previous tag, for example `sudo deploy.sh v0.9.0`.
5. Run it from your laptop without opening a session, through Session Manager's Run Command:

```bash
aws ssm send-command \
  --region ap-south-1 \
  --document-name "AWS-RunShellScript" \
  --targets "Key=tag:Name,Values=app-private" \
  --parameters 'commands=["/usr/local/bin/deploy.sh v1.0.0"]'
```

Your CI/CD guide runs this same kind of command from GitHub Actions on every push.

## Part C: Git basics

### Step 16: Install and set up Git

1. Git comes with Ubuntu. Check, and install if missing:

```bash
git --version || sudo apt install -y git
```

2. Tell Git who you are (once per computer). Use the email on your GitHub account:

```bash
git config --global user.name "Bayazid Hasan"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
git config --global pull.rebase false
git config --global core.editor nano
git config --list
```

### Step 17: Create or clone a repository

1. Start a new repository in a folder:

```bash
mkdir -p ~/lab-site/site && cd ~/lab-site
echo "<h1>Lab site v1</h1>" > site/index.html
git init
git status
```

2. Or copy an existing one from GitHub:

```bash
git clone https://github.com/YOUR-USER/lab-site.git
cd lab-site
```

### Step 18: Add and commit

1. See what changed:

```bash
git status
git diff                 # changes not yet staged
```

2. Stage the changes, then save them as a commit:

```bash
git add site/index.html  # one file
git add .                # everything in this folder
git commit -m "Add first page"
```

3. See the history:

```bash
git log --oneline --graph --all
git show HEAD            # the last commit in full
```

Write commit messages that say what the change does, like "Add health check page", not "update".

### Step 19: Ignore files with .gitignore

1. Create `.gitignore` in the repository's top folder:

```
# secrets and keys - never commit these
.env
*.pem
*.key

# logs and build output
*.log
node_modules/
vendor/
.terraform/
*.tfstate*

# editor and OS files
.vscode/
.DS_Store
```

2. Commit it:

```bash
git add .gitignore
git commit -m "Add .gitignore"
```

3. If a file was committed before you ignored it, stop tracking it (the file stays on disk):

```bash
git rm --cached .env
git commit -m "Stop tracking .env"
```

A secret that reached GitHub stays in the history. Change the secret (for example rotate the AWS key) as well as removing the file.

### Step 20: Branches

1. Make a branch for each change, so `main` always works:

```bash
git switch -c feature/contact-page     # create and move to a new branch
echo "<p>Contact us</p>" > site/contact.html
git add . && git commit -m "Add contact page"
```

2. Move between branches and list them:

```bash
git switch main
git branch               # local branches, * marks the current one
git branch -a            # include remote branches
```

3. Delete a branch after it is merged:

```bash
git branch -d feature/contact-page
```

### Step 21: Merge and rebase

1. Merge brings a branch's commits into the current branch:

```bash
git switch main
git merge feature/contact-page
```

2. Rebase replays your branch's commits on top of the newest `main`, which keeps history in one straight line:

```bash
git switch feature/contact-page
git rebase main
```

|  | Merge | Rebase |
| --- | --- | --- |
| History | Keeps every branch and adds a merge commit | One straight line, no merge commits |
| Changes old commits | No | Yes, it rewrites your branch's commits |
| Safe on shared branches | Yes | No: only rebase branches nobody else uses |
| Use it for | Bringing a finished feature into main | Updating your own feature branch before a pull request |

Rule: never rebase `main` or any branch someone else has pulled.

### Step 22: Remotes and GitHub

1. Create an empty repository on GitHub named `lab-site` (no README, so it has no commits yet).
2. Connect your local repository and push:

```bash
git remote add origin git@github.com:YOUR-USER/lab-site.git
git remote -v
git push -u origin main
```

3. Daily commands:

```bash
git pull                         # fetch and merge the newest commits
git fetch                        # only download, change nothing locally
git push                         # send your commits
git push -u origin feature/x     # push a new branch the first time
```

GitHub does not accept your account password for Git commands. Use SSH keys (Step 27) or a personal access token for HTTPS.

### Step 23: Pull requests

1. Push your feature branch:

```bash
git switch -c feature/about-page
echo "<p>About this lab</p>" > site/about.html
git add . && git commit -m "Add about page"
git push -u origin feature/about-page
```

2. On GitHub, open the repository. Click **Compare & pull request** (or **Pull requests**, **New pull request**).
3. Set **base** to `main` and **compare** to `feature/about-page`. Write what changed and how you tested it. Click **Create pull request**.
4. Your CI checks run (see the [CI/CD guide](../06-cicd-gitops/01-github-actions.md)). Read the **Files changed** tab and fix anything with new commits on the same branch.
5. Click **Merge pull request**, then **Delete branch**.
6. Update your local copy:

```bash
git switch main
git pull
git branch -d feature/about-page
```

To protect `main`, open **Settings**, **Branches** (or **Rules**, **Rulesets**) on GitHub and require a pull request and passing checks before merging.

### Step 24: Resolve merge conflicts

A conflict happens when two branches change the same lines.

1. Make one on purpose:

```bash
git switch -c feature/title-a
echo "<h1>Title A</h1>" > site/index.html && git commit -am "Title A"
git switch main
echo "<h1>Title B</h1>" > site/index.html && git commit -am "Title B"
git merge feature/title-a
```

2. Git stops and marks the file. `git status` lists it under "both modified". Open it:

```
<<<<<<< HEAD
<h1>Title B</h1>
=======
<h1>Title A</h1>
>>>>>>> feature/title-a
```

3. Edit the file so it holds the text you want, and delete the three marker lines.
4. Mark it fixed and finish the merge:

```bash
git add site/index.html
git commit                 # Git fills in the merge message
```

5. To give up and go back to before the merge: `git merge --abort`. During a rebase use `git rebase --continue` after fixing, or `git rebase --abort`.

### Step 25: Tags and stash

1. Tag a release, so you can deploy it by name with `deploy.sh`:

```bash
git tag -a v1.0.0 -m "First release"
git push origin v1.0.0
git tag                    # list tags
```

2. Stash puts unfinished work aside so you can switch branches:

```bash
git stash push -m "half-done footer"
git switch main            # do something else
git switch -              # back to the previous branch
git stash list
git stash pop              # bring the work back
```

### Step 26: Undo mistakes

| Situation | Command | Safe after push? |
| --- | --- | --- |
| Throw away changes in a file you have not staged | git restore site/index.html | Yes |
| Unstage a file (keep the changes) | git restore --staged site/index.html | Yes |
| Fix the last commit message or add a forgotten file | git add file, then git commit --amend | No, only before push |
| Undo the last commit, keep its changes | git reset --soft HEAD~1 | No, only before push |
| Undo the last commit and delete its changes | git reset --hard HEAD~1 | No, only before push |
| Undo a commit that is already on GitHub | git revert COMMIT_ID, then git push | Yes, adds a new commit |
| Find a commit you lost after a reset | git reflog, then git reset --hard COMMIT_ID | Local only |
| Get one file back from an old commit | git restore --source COMMIT_ID site/index.html | Yes |

`git reset --hard` deletes uncommitted work for good. Run `git status` first.

### Step 27: SSH keys for GitHub

**On your laptop (to push code):**

1. Make a key:

```bash
ssh-keygen -t ed25519 -C "you@example.com"
# press Enter for the default file, then set a passphrase
cat ~/.ssh/id_ed25519.pub
```

2. On GitHub: your photo, **Settings**, **SSH and GPG keys**, **New SSH key**. Paste the line that starts with `ssh-ed25519`, give it a title like "laptop", **Add SSH key**.
3. Test:

```bash
ssh -T git@github.com
# Hi YOUR-USER! You've successfully authenticated...
```

**On app-private (read-only deploy key for deploy.sh):**

1. Make a key for root, since `deploy.sh` runs as root, with no passphrase so it can run unattended:

```bash
sudo ssh-keygen -t ed25519 -f /root/.ssh/lab-site-deploy -N "" -C "app-private deploy"
sudo cat /root/.ssh/lab-site-deploy.pub
```

2. Tell SSH to use it for GitHub:

```bash
sudo tee -a /root/.ssh/config > /dev/null <<'EOF'
Host github.com
  IdentityFile /root/.ssh/lab-site-deploy
  IdentitiesOnly yes
EOF
sudo chmod 600 /root/.ssh/config
```

3. On GitHub, open the `lab-site` repository, **Settings**, **Deploy keys**, **Add deploy key**. Paste the key, leave **Allow write access** unticked, **Add key**.
4. Test from `app-private` (it reaches GitHub through the NAT gateway on port 22):

```bash
sudo ssh -T git@github.com
```

A deploy key opens only one repository and only for reading, so a stolen server cannot push code.

### Step 28: A simple branching workflow

Use this every time you change the lab site:

1. `git switch main && git pull` to start from the newest code.
2. `git switch -c feature/short-name` for the change.
3. Edit, then `git add` and `git commit` in small steps.
4. `git push -u origin feature/short-name` and open a pull request to `main`.
5. Let CI run and read your own diff. Fix with new commits.
6. Merge the pull request and delete the branch.
7. Tag a release on `main`: `git tag -a v1.1.0 -m "..."` and `git push origin v1.1.0`.
8. Deploy that tag: `sudo /usr/local/bin/deploy.sh v1.1.0`, or let your CI/CD pipeline do it.
9. If it breaks, deploy the previous tag, then fix on a new branch.

Name branches by type: `feature/...`, `fix/...`, `docs/...`. Keep `main` always ready to deploy.

## Troubleshooting

| Problem | Likely cause | Fix |
| --- | --- | --- |
| ./script.sh: Permission denied | No execute permission | chmod +x script.sh, or run bash script.sh |
| bad interpreter: /bin/bash^M | File saved with Windows line endings | sed -i 's/\\r$//' script.sh (or set your editor to LF) |
| command not found when run by cron | Cron has a short PATH | Use full paths like /usr/bin/aws, or set PATH= at the top of the crontab |
| Cron job never runs | Wrong time zone, or a typo in the line | Check timedatectl, crontab -l, grep CRON /var/log/syslog |
| unbound variable | set -u and a variable that was never set | Set it, or use a default: "${VAR:-}" |
| Script stops with no message | set -e stopped it on a failing command | Run bash -x script.sh to see the last command; add a trap on ERR |
| `[: too many arguments` | Unquoted variable with spaces | Quote it: `[[ "$VAR" == "x" ]]` |
| aws: Unable to locate credentials | Instance role missing | Attach EC2-SSM-Role to app-private and give it the S3 policy |
| AccessDenied on aws s3 cp | Policy lacks s3:PutObject on that bucket | Fix the bucket name in the lab-backup-s3 inline policy |
| Session Manager shell has no colours or history | You are in sh as ssm-user | Run sudo su - ubuntu |
| Permission denied (publickey) from GitHub | Key not added, or wrong key used | Add the .pub key on GitHub; test with ssh -vT git@github.com |
| Push rejected (non-fast-forward) | GitHub has commits you do not have | git pull (or git pull --rebase on your own branch), then push |
| CONFLICT during merge or rebase | Both sides changed the same lines | Edit the file, remove markers, git add, then commit or rebase --continue |
| detached HEAD warning | You checked out a tag or commit, not a branch | Normal on the server; on your laptop run git switch main |
| Committed a secret | File not in .gitignore | Rotate the secret, git rm --cached the file, add it to .gitignore |

## Quick reference

| Bash | Meaning |
| --- | --- |
| #!/usr/bin/env bash | Run this file with Bash |
| set -euo pipefail | Strict mode |
| "$VAR", "${VAR:-default}" | Use a variable safely, with a default |
| $1 $2 $# $@ | Arguments, their count, all of them |
| $(command) | Use a command's output |
| $? | Exit code of the last command |
| cmd1 && cmd2, cmd1 \|\| cmd2 | Run on success, run on failure |
| \> file, \>\> file, 2\>&1 | Replace, append, include errors |
| bash -x script.sh | Trace a script |

| Git | Meaning |
| --- | --- |
| git status, git diff | What changed |
| git add ., git commit -m "msg" | Save a snapshot |
| git switch -c name | New branch |
| git merge name, git rebase main | Combine work |
| git pull, git push | Sync with GitHub |
| git tag -a v1.0.0 -m "msg" | Mark a release |
| git stash, git stash pop | Put work aside and back |
| git restore, git revert, git reset | Undo |
| git log --oneline --graph --all | History |

## Related guides

- [Linux commands for AWS EC2 servers](02-linux-commands-for-ec2.md): the single commands these scripts are built from.
- [CI/CD with GitHub Actions on AWS](../06-cicd-gitops/01-github-actions.md): runs your tests and deploys on every push.
- [Nginx on AWS: setup guide for public and private servers](../02-website-on-ec2/01-nginx-public-and-private.md): the Nginx setup the health check and deploy script use.
- Your Session Manager, CloudWatch, and S3 and CloudFront guides: connecting, alarms and S3 lifecycle rules.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/bash-and-git/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/bash-and-git/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Linux commands for AWS EC2 servers](02-linux-commands-for-ec2.md) · [Phase index](README.md) · [Next: Nginx on public and private servers →](../02-website-on-ec2/01-nginx-public-and-private.md)

<!-- /github-only -->
