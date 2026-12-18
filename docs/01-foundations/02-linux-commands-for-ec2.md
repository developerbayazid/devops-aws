<!-- github-only -->

[Home](../../README.md) / [Phase 1: Foundations](README.md) / Linux commands for AWS EC2 servers

[← Previous: Billing alerts and cost control on AWS](01-billing-alerts-and-cost-control.md) · [Phase index](README.md) · [Next: Bash scripting and Git →](03-bash-scripting-and-git.md)

<!-- /github-only -->

# Linux commands for AWS EC2 servers

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/linux-commands/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/linux-commands/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 2 of 3** in Phase 1: Foundations\
> **Know first:** The EC2 part of the study guide, so you have a server to practise on.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [1. Connecting to the server](#1-connecting-to-the-server)
  - [SSH config file on your laptop (~/.ssh/config)](#ssh-config-file-on-your-laptop-sshconfig)
  - [Session Manager (no SSH, no open port 22)](#session-manager-no-ssh-no-open-port-22)
- [2. System information](#2-system-information)
- [3. Files and directories](#3-files-and-directories)
- [4. Reading, searching and editing files](#4-reading-searching-and-editing-files)
- [5. Permissions and ownership](#5-permissions-and-ownership)
- [6. Users and sudo](#6-users-and-sudo)
  - [Let a new user log in with their own SSH key](#let-a-new-user-log-in-with-their-own-ssh-key)
- [7. Installing software](#7-installing-software)
- [8. Services and logs](#8-services-and-logs)
  - [Run your own app as a service](#run-your-own-app-as-a-service)
- [9. Processes, CPU, memory and disk space](#9-processes-cpu-memory-and-disk-space)
- [10. Networking](#10-networking)
- [11. Disks and EBS volumes](#11-disks-and-ebs-volumes)
  - [Line to add to /etc/fstab](#line-to-add-to-etcfstab)
  - [Use extra space after enlarging a volume in the console](#use-extra-space-after-enlarging-a-volume-in-the-console)
- [12. Nginx web server](#12-nginx-web-server)
  - [Reverse proxy from web-public to the app on app-private](#reverse-proxy-from-web-public-to-the-app-on-app-private)
- [13. Host firewall and security groups](#13-host-firewall-and-security-groups)
- [14. Instance metadata (IMDSv2)](#14-instance-metadata-imdsv2)
- [15. AWS CLI on the instance](#15-aws-cli-on-the-instance)
- [16. Shell, environment and history](#16-shell-environment-and-history)
- [17. Scheduled jobs (cron)](#17-scheduled-jobs-cron)
  - [Cron line format, with examples](#cron-line-format-with-examples)
- [18. Long-running work (tmux and screen)](#18-long-running-work-tmux-and-screen)
- [19. Swap and system limits](#19-swap-and-system-limits)
- [20. Git on the server](#20-git-on-the-server)
- [21. Log rotation](#21-log-rotation)
- [22. Common problems and the first command to run](#22-common-problems-and-the-first-command-to-run)

<!-- /github-only -->

A day-to-day reference for working on EC2 instances, grouped by task. It follows the same lab as the AWS study guide: `web-public` in the public subnet, `app-private` (for example `10.0.2.15`) in the private subnet, the key `lab-key.pem` and region `ap-south-1`.

**How to read it:** words in capitals such as PUBLIC_IP, INSTANCE_ID or BUCKET are placeholders to replace. Ubuntu logs in as `ubuntu` and Amazon Linux 2023 as `ec2-user`. Where the two systems differ, both commands are shown. Commands that change system files need `sudo` in front.

## 1. Connecting to the server

Your laptop holds the private key; the server holds the public half. SSH refuses a key file that other users can read, so lock it first.

| Command | What it does |
| --- | --- |
| `chmod 400 ~/.ssh/lab-key.pem` | Makes the key readable only by you. Fixes "UNPROTECTED PRIVATE KEY FILE". |
| `ssh -i ~/.ssh/lab-key.pem ubuntu@PUBLIC_IP` | Logs into an Ubuntu server. Use ec2-user@ for Amazon Linux. |
| `ssh -v -i ~/.ssh/lab-key.pem ubuntu@PUBLIC_IP` | Same, with debug output. Use it when a login fails and you need to see why. |
| `exit` | Leaves the server and returns to your laptop. |
| `scp -i ~/.ssh/lab-key.pem app.zip ubuntu@PUBLIC_IP:~/` | Copies a file from your laptop to the server's home folder. |
| `scp -i ~/.ssh/lab-key.pem ubuntu@PUBLIC_IP:/var/log/nginx/error.log .` | Copies a file from the server to the current folder on your laptop. |
| `rsync -avz -e "ssh -i ~/.ssh/lab-key.pem" ./site/ ubuntu@PUBLIC_IP:~/site/` | Syncs a whole folder and only sends what changed. Faster than scp for repeat uploads. |
| `ssh -J bastion ubuntu@10.0.2.15` | Jumps through the public server (bastion) to the private server. Your key stays on your laptop. |
| `scp -J bastion file.txt ubuntu@10.0.2.15:~/` | Copies a file to the private server through the bastion. |
| `ssh -L 8080:10.0.2.15:80 bastion` | Tunnel: open http://localhost:8080 on your laptop to reach port 80 on the private server. |
| `ssh-keygen -R PUBLIC_IP` | Removes an old fingerprint. Needed when a new instance reuses an IP and SSH warns that the host key changed. |

### SSH config file on your laptop (~/.ssh/config)

Saves typing: after this, `ssh bastion` and `ssh app-private` are enough, and scp and rsync use the same names.

```
Host bastion
HostName PUBLIC_IP_OR_ELASTIC_IP
User ubuntu
IdentityFile ~/.ssh/lab-key.pem
 
Host app-private
HostName 10.0.2.15
User ubuntu
IdentityFile ~/.ssh/lab-key.pem
ProxyJump bastion
```

### Session Manager (no SSH, no open port 22)

Needs the instance role with AmazonSSMManagedInstanceCore, the SSM Agent running, and the Session Manager plugin on your laptop. You arrive as `ssm-user`.

| Command | What it does |
| --- | --- |
| `aws ssm start-session --target INSTANCE_ID` | Opens a shell on the instance from your laptop. |
| `aws ssm start-session --target INSTANCE_ID --document-name AWS-StartPortForwardingSession --parameters '{"portNumber":["80"],"localPortNumber":["8080"]}'` | Forwards the server's port 80 to localhost:8080 on your laptop. |
| `sudo su - ubuntu` | Inside a Session Manager shell, switches to the normal login user and their home folder. |
| `aws ssm describe-instance-information --query 'InstanceInformationList[].InstanceId'` | Lists the instances that SSM can reach. If yours is missing, check the role and the agent. |
| `sudo systemctl status snap.amazon-ssm-agent.amazon-ssm-agent` | Checks the SSM Agent on Ubuntu (installed as a snap). |
| `sudo systemctl status amazon-ssm-agent` | Checks the SSM Agent on Amazon Linux. |

## 2. System information

| Command | What it does |
| --- | --- |
| `cat /etc/os-release` | Shows the distribution and version, for example Ubuntu 24.04 or Amazon Linux 2023. |
| `uname -r` | Shows the kernel version. |
| `hostnamectl` | Hostname, OS, kernel and architecture in one view. |
| `uptime` | How long the server has run and its load average over 1, 5 and 15 minutes. |
| `nproc` | Number of vCPUs. A load average above this number means the CPU is overloaded. |
| `lscpu` | CPU details, including whether it is x86_64 or arm64 (Graviton). |
| `free -h` | Memory and swap in human-readable units. |
| `df -h` | Free space on each mounted disk. |
| `whoami` | The user you are logged in as. |
| `timedatectl` | Current time and time zone. EC2 servers run in UTC by default, which is best for logs. |
| `last -x reboot \| head` | Recent reboots and shutdowns. |
| `cloud-init status --long` | Whether first-boot setup, including your user data script, has finished. |
| `sudo cat /var/log/cloud-init-output.log` | The output of your user data script. First place to look when it did not do what you expected. |
| `sudo hostnamectl set-hostname web-public` | Renames the server. On EC2, also set preserve_hostname: true in /etc/cloud/cloud.cfg so the name survives a reboot. |
| `sudo reboot` | Restarts the instance. The public IP stays the same; it changes only on a stop and start. |
| `sudo shutdown -h now` | Stops the instance from inside. If its shutdown behavior is set to terminate, it is deleted instead. |

## 3. Files and directories

| Command | What it does |
| --- | --- |
| `pwd` | Prints the folder you are in. |
| `ls -lah` | Lists files with permissions, owner, size and hidden files. |
| `cd /var/www/html` | Moves into a folder. cd alone goes home, cd - goes back to the previous folder. |
| `mkdir -p /opt/app/releases` | Creates a folder and any missing parent folders. |
| `touch notes.txt` | Creates an empty file, or updates the time on an existing one. |
| `cp file.conf file.conf.bak` | Copies a file. Make a backup like this before editing any config. |
| `cp -r site/ site-backup/` | Copies a folder and everything in it. |
| `mv old.txt new.txt` | Renames or moves a file or folder. |
| `rm file.txt` | Deletes a file. There is no recycle bin. |
| `rm -r folder/` | Deletes a folder and its contents. Check the path twice before pressing Enter. |
| `ln -s /opt/app/releases/v2 /opt/app/current` | Creates a shortcut (symbolic link). Common for switching app releases. |
| `find /var/log -name "*.log" -mtime -1` | Finds .log files changed in the last day. |
| `tar -czf backup.tar.gz /var/www/html` | Packs and compresses a folder into one file. |
| `tar -xzf backup.tar.gz` | Unpacks a .tar.gz file into the current folder. |
| `curl -LO https://example.com/file.zip` | Downloads a file into the current folder. |
| `wget URL` | Downloads a file. curl -LO URL does the same. |
| `zip -r site.zip site/` | Packs a folder into a zip file. Install zip and unzip with apt or dnf if missing. |
| `unzip site.zip -d site/` | Extracts a zip file into a folder. |
| `gzip big.log` | Compresses a file to big.log.gz. gunzip big.log.gz restores it. |
| `diff -u old.conf new.conf` | Shows the lines that differ between two files. |

## 4. Reading, searching and editing files

| Command | What it does |
| --- | --- |
| `cat file.txt` | Prints the whole file. Fine for short files. |
| `less /var/log/syslog` | Opens a long file you can scroll. Press / to search, q to quit. |
| `head -n 20 file.txt` | First 20 lines. |
| `tail -n 50 /var/log/nginx/error.log` | Last 50 lines. |
| `tail -f /var/log/nginx/access.log` | Follows a log live as new lines arrive. Ctrl+C to stop. |
| `grep -rn "server_name" /etc/nginx/` | Searches for text in every file under a folder, with line numbers. |
| `grep -i error app.log \| wc -l` | Counts lines that contain "error", ignoring case. |
| `sudo nano /etc/nginx/nginx.conf` | Edits a file in nano. Ctrl+O saves, Ctrl+X exits. |
| `sudo vim /etc/fstab` | Edits a file in vim. Press i to type, Esc then :wq to save and quit, :q! to quit without saving. |
| `echo "text" \| sudo tee -a /etc/hosts` | Appends a line to a file you need root to write. sudo echo with \> does not work for this. |
| `sed -i 's/old/new/g' file.conf` | Replaces text in a file in place. sed -i.bak keeps a backup copy first. |
| `awk '{print $1}' /var/log/nginx/access.log` | Prints one column, here the client IP of every request. |
| `cut -d: -f1 /etc/passwd` | Cuts out one field by a delimiter, here every user name. |
| `awk '{print $1}' access.log \| sort \| uniq -c \| sort -rn \| head` | Counts and ranks repeated lines, here the 10 IPs with the most requests. |
| `find /tmp -name "*.tmp" -mtime +7 -print0 \| xargs -0 rm -f` | Runs a command on every file that find returns, here deleting week-old temp files. |
| `zgrep error /var/log/nginx/access.log.2.gz` | Searches inside a compressed log without unpacking it. |

## 5. Permissions and ownership

Each file has an owner, a group, and read (4), write (2) and execute (1) rights for the owner, the group and everyone else. In `-rw-r--r--` the owner can read and write, and the others can only read. That is 644.

| Command | What it does |
| --- | --- |
| `ls -l file` | Shows permissions, owner and group. |
| `chmod 644 index.html` | Owner reads and writes, everyone else reads. Normal for web files. |
| `chmod 755 script.sh` | Owner has full rights, others can read and run. Normal for folders and scripts. |
| `chmod 600 .env` | Only the owner can read and write. Use for secrets and config with passwords. |
| `chmod 400 key.pem` | Only the owner can read. Required for SSH private keys. |
| `chmod +x deploy.sh` | Makes a script runnable, then run it with ./deploy.sh. |
| `sudo chown ubuntu:ubuntu file` | Changes the owner and group of a file. |
| `sudo chown -R www-data:www-data /var/www/html` | Gives Nginx ownership of the web root on Ubuntu. On Amazon Linux the user is nginx. |
| `stat file` | Full details: permissions in numbers, owner, size and times. |

## 6. Users and sudo

| Command | What it does |
| --- | --- |
| `id` | Your user, your groups and their IDs. |
| `sudo -i` | Opens a root shell. Type exit to leave. Use sparingly. |
| `sudo adduser deploy` | Creates a user with a home folder on Ubuntu (asks a few questions). |
| `sudo useradd -m deploy` | Creates a user with a home folder on Amazon Linux. |
| `sudo usermod -aG sudo deploy` | Gives the user sudo rights on Ubuntu. On Amazon Linux the group is wheel. |
| `sudo su - deploy` | Switches to another user with their environment. |
| `sudo passwd deploy` | Sets a user's password. SSH on EC2 uses keys, so this is mostly for sudo prompts. |
| `sudo userdel -r deploy` | Deletes a user and their home folder. |
| `sudo visudo` | Edits sudo rules safely. It checks the syntax before saving, so you cannot lock yourself out. |
| `who` | Who is logged in right now. |

### Let a new user log in with their own SSH key

```bash
sudo mkdir -p /home/deploy/.ssh
echo "PASTE_THEIR_PUBLIC_KEY" | sudo tee /home/deploy/.ssh/authorized_keys
sudo chmod 700 /home/deploy/.ssh
sudo chmod 600 /home/deploy/.ssh/authorized_keys
sudo chown -R deploy:deploy /home/deploy/.ssh
```

## 7. Installing software

Ubuntu uses apt. Amazon Linux 2023 uses dnf (yum still works as another name for it). Run the update command first on a new server.

| Task | Ubuntu (apt) | Amazon Linux 2023 (dnf) |
| --- | --- | --- |
| Refresh the package list | `sudo apt update` | `sudo dnf check-update` |
| Install all updates | `sudo apt upgrade -y` | `sudo dnf upgrade -y` |
| Install a package | `sudo apt install -y nginx` | `sudo dnf install -y nginx` |
| Remove a package | `sudo apt remove nginx` | `sudo dnf remove nginx` |
| Search for a package | `apt search htop` | `dnf search htop` |
| Show package details | `apt show nginx` | `dnf info nginx` |
| List installed packages | `apt list --installed` | `dnf list installed` |
| Clean the download cache | `sudo apt clean` | `sudo dnf clean all` |
| Check if a reboot is needed | `cat /var/run/reboot-required` | `sudo dnf needs-restarting -r` |

If `apt update` or `dnf` hangs on the private server, it cannot reach the internet: check that the private route table sends 0.0.0.0/0 to the NAT gateway.

## 8. Services and logs

Background programs such as Nginx, SSH and the SSM Agent run as services under systemd. The SSH service is called `ssh` on Ubuntu and `sshd` on Amazon Linux.

| Command | What it does |
| --- | --- |
| `systemctl status nginx` | Whether it is running, since when, and its last log lines. |
| `sudo systemctl start nginx` | Starts the service. |
| `sudo systemctl stop nginx` | Stops the service. |
| `sudo systemctl restart nginx` | Stops and starts it. Briefly drops connections. |
| `sudo systemctl reload nginx` | Reloads the config without dropping connections. Prefer this after config changes. |
| `sudo systemctl enable --now nginx` | Starts it now and on every boot. |
| `sudo systemctl disable nginx` | Stops it from starting on boot. |
| `systemctl list-units --type=service --state=running` | Every running service. |
| `systemctl --failed` | Services that failed to start. |
| `sudo systemctl daemon-reload` | Re-reads service files after you create or edit one in /etc/systemd/system. |
| `journalctl -u nginx -n 50` | Last 50 log lines for one service. |
| `journalctl -u nginx -f` | Follows a service's log live. |
| `journalctl -u ssh --since "1 hour ago"` | Logs from the last hour. Shows SSH logins and failed attempts (sshd on Amazon Linux). |
| `journalctl -p err -b` | Only errors since the last boot. |
| `sudo journalctl --vacuum-size=200M` | Shrinks stored logs to 200 MB when the disk is full. |
| `ls /var/log` | Classic log files. Ubuntu also writes syslog and auth.log here; Amazon Linux 2023 keeps most logs in journalctl only. |

### Run your own app as a service

Save as `/etc/systemd/system/myapp.service`, then run `sudo systemctl daemon-reload` and `sudo systemctl enable --now myapp`. It restarts on crash and starts on boot.

```ini
[Unit]
Description=My app
After=network.target
 
[Service]
User=ubuntu
WorkingDirectory=/opt/app/current
ExecStart=/usr/bin/node server.js
Restart=always
Environment=PORT=8080
 
[Install]
WantedBy=multi-user.target
```

## 9. Processes, CPU, memory and disk space

| Command | What it does |
| --- | --- |
| `top` | Live view of CPU and memory per process. Press M to sort by memory, P by CPU, q to quit. |
| `htop` | A friendlier top. Install it first with apt or dnf. |
| `ps aux` | Every running process with its PID, user, CPU and memory. |
| `ps aux --sort=-%mem \| head` | The ten processes using the most memory. |
| `pgrep -a nginx` | PIDs and command lines of processes matching a name. |
| `kill PID` | Asks a process to stop cleanly. |
| `kill -9 PID` | Forces a process to stop. Use only when a normal kill does not work. |
| `sudo pkill -f "node server.js"` | Stops processes by matching the command line. |
| `free -h` | Memory in use and available. Look at the available column, not free. |
| `vmstat 1 5` | CPU, memory and disk activity every second, five times. |
| `df -h` | Disk space per filesystem. At 100% services start failing. |
| `df -i` | Free inodes. A disk can be "full" with space left if millions of tiny files exist. |
| `du -sh /var/log` | Total size of one folder. |
| `sudo du -h --max-depth=1 / \| sort -h` | Size of each top-level folder, smallest to largest. Repeat inside the biggest one to find what fills the disk. |
| `nohup ./job.sh > job.log 2>&1 &` | Runs a command in the background so it keeps going after you log out. |

## 10. Networking

| Command | What it does |
| --- | --- |
| `ip a` | Network interfaces and their IPs. On EC2 you only see the private IP here; the public IP lives on AWS's side. |
| `ip r` | Routes. The default route points to the VPC router (the subnet's .1 address). |
| `sudo ss -tulpn` | Ports the server is listening on and which program owns each. 0.0.0.0:80 means reachable from outside; 127.0.0.1:80 means local only. |
| `curl -I http://localhost` | Tests the web server from the server itself and shows the HTTP status line. |
| `curl -v http://10.0.2.15:8080` | Tests another server in the VPC, with connection details. |
| `curl -s https://checkip.amazonaws.com` | The public IP the server appears from. On the private server this is the NAT gateway's Elastic IP. |
| `ping -c 4 10.0.2.15` | Checks reachability. Security groups block ping unless you allow ICMP, so no reply is not always a problem. |
| `nc -zv 10.0.2.15 22` | Checks whether one TCP port is open. Better than ping for testing security group rules. |
| `dig example.com +short` | Looks up a domain's IP. Install dnsutils on Ubuntu or bind-utils on Amazon Linux. |
| `cat /etc/resolv.conf` | The DNS server in use. On Ubuntu this shows 127.0.0.53, a local cache; run `resolvectl status` to see the Amazon resolver it forwards to. On Amazon Linux it shows the VPC resolver. |
| `tracepath example.com` | Shows the hops to a host. Useful when traffic leaves but never arrives. |
| `hostname -I` | All IP addresses of this server on one line. |

## 11. Disks and EBS volumes

On current instance types, EBS volumes show up as NVMe devices: the root disk is usually `/dev/nvme0n1` and the first extra volume `/dev/nvme1n1`. A new volume is blank: format it once, mount it, and add it to /etc/fstab so it mounts after a reboot.

| Command | What it does |
| --- | --- |
| `lsblk` | Disks and partitions as a tree, with sizes and mount points. |
| `lsblk -f` | Same, plus filesystem type and UUID. |
| `sudo file -s /dev/nvme1n1` | "data" means the volume is empty. Anything else means it already has a filesystem: do not format it. |
| `sudo mkfs -t ext4 /dev/nvme1n1` | Formats the new volume. This erases it. Amazon Linux usually uses xfs (mkfs -t xfs). |
| `sudo mkdir /data` | Creates the folder where the volume will appear. |
| `sudo mount /dev/nvme1n1 /data` | Mounts the volume. It stays mounted only until the next reboot. |
| `sudo blkid /dev/nvme1n1` | Shows the volume's UUID for /etc/fstab. Device names can change between boots; UUIDs do not. |
| `sudo mount -a` | Mounts everything in /etc/fstab. Run it after editing fstab to catch mistakes before a reboot does. |
| `sudo umount /data` | Unmounts the volume. Do this before detaching it in the console. |
| `findmnt /data` | Confirms what is mounted where. |

### Line to add to /etc/fstab

The `nofail` option lets the server still boot if the volume is missing. Without it, a detached volume can leave the instance unreachable.

```
UUID=PASTE_UUID_HERE /data ext4 defaults,nofail 0 2
```

### Use extra space after enlarging a volume in the console

| Command | What it does |
| --- | --- |
| `sudo growpart /dev/nvme0n1 1` | Grows partition 1 to fill the bigger volume. |
| `sudo resize2fs /dev/nvme0n1p1` | Grows an ext4 filesystem (Ubuntu root disk). |
| `sudo xfs_growfs -d /` | Grows an xfs filesystem (Amazon Linux root disk). |
| `df -h` | Confirms the new size. |

## 12. Nginx web server

| Task | Ubuntu | Amazon Linux 2023 |
| --- | --- | --- |
| Install and start | `sudo apt install -y nginx && sudo systemctl enable --now nginx` | `sudo dnf install -y nginx && sudo systemctl enable --now nginx` |
| Web root (default page) | `/var/www/html` | `/usr/share/nginx/html` |
| Where site configs go | `/etc/nginx/sites-available/ (linked into sites-enabled/)` | `/etc/nginx/conf.d/NAME.conf` |
| Nginx runs as user | `www-data` | `nginx` |

| Command | What it does |
| --- | --- |
| `sudo nginx -t` | Checks the config for errors. Always run before a reload. |
| `sudo systemctl reload nginx` | Applies config changes without downtime. |
| `sudo ln -s /etc/nginx/sites-available/myapp /etc/nginx/sites-enabled/` | Turns on a site config on Ubuntu. |
| `sudo tail -f /var/log/nginx/error.log` | Live errors, for example 502 Bad Gateway when the app behind Nginx is down. |
| `sudo tail -f /var/log/nginx/access.log` | Live requests: who asked for what and the status code. |
| `curl -I http://localhost` | Quick check that Nginx answers on the server. |

### Reverse proxy from web-public to the app on app-private

Nginx on the public server forwards requests to the private server's port 8080. The private server's security group must allow 8080 from `public-web-sg`.

```nginx
server {
listen 80;
server_name _;
 
location / {
proxy_pass http://10.0.2.15:8080;
proxy_set_header Host $host;
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
proxy_set_header X-Forwarded-Proto $scheme;
}
}
```

For HTTPS with a domain that points at the server: `sudo apt install -y certbot python3-certbot-nginx`, then `sudo certbot --nginx -d example.com`. Port 443 must be open in the security group.

## 13. Host firewall and security groups

On EC2 the security group is the main firewall. It sits outside the server, is stateful (replies are allowed automatically) and only has allow rules. A host firewall (ufw on Ubuntu, firewalld on other systems) is a second layer inside the server. On a fresh EC2 instance ufw is inactive and Amazon Linux 2023 has no firewalld installed, so for the lab leave the host firewall off and control access with security groups.

| Command | What it does |
| --- | --- |
| `sudo ufw status verbose` | Shows whether ufw is on and its rules. |
| `sudo ufw allow OpenSSH` | Allows SSH. Run this before enabling ufw, or you lock yourself out. |
| `sudo ufw allow 'Nginx Full'` | Allows ports 80 and 443. |
| `sudo ufw enable` | Turns ufw on. |
| `sudo ufw disable` | Turns ufw off. |

**When a port does not answer, check in this order:** the service is running (systemctl status), it listens on 0.0.0.0 and not only 127.0.0.1 (ss -tulpn), the host firewall, the security group inbound rule, the network ACL, the subnet's route table, and finally that the instance has a public IP or Elastic IP.

## 14. Instance metadata (IMDSv2)

Every instance can ask AWS about itself at `169.254.169.254`, from inside the server only. IMDSv2 first asks for a short-lived token, then sends it with each request.

```bash
TOKEN=$(curl -sX PUT "http://169.254.169.254/latest/api/token" \
-H "X-aws-ec2-metadata-token-ttl-seconds: 21600")
 
curl -s -H "X-aws-ec2-metadata-token: $TOKEN" \
http://169.254.169.254/latest/meta-data/instance-id
```

| Path after /latest/meta-data/ | What it returns |
| --- | --- |
| `instance-id` | The instance ID, for example i-0abc123. |
| `instance-type` | The size, for example t3.micro. |
| `local-ipv4` | Private IP. |
| `public-ipv4` | Public IP. Empty on the private server. |
| `placement/availability-zone` | The AZ, for example ap-south-1a. |
| `placement/region` | The region, for example ap-south-1. |
| `iam/security-credentials/` | The name of the attached IAM role. Do not print the credentials under it into logs or tickets. |
| `tags/instance/Name` | The Name tag, if tags in metadata are turned on for the instance. |

User data is at `/latest/user-data`. On Amazon Linux, `ec2-metadata -i` and `ec2-metadata -z` are shortcuts for the ID and the AZ.

## 15. AWS CLI on the instance

Amazon Linux 2023 comes with AWS CLI v2. On Ubuntu install it with `sudo snap install aws-cli --classic`. On an instance, do not run `aws configure` with access keys: attach an IAM role to the instance and the CLI picks up its temporary credentials automatically. The role only allows what its policies allow, so `EC2-SSM-Role` alone cannot read S3 until you add an S3 policy.

| Command | What it does |
| --- | --- |
| `aws --version` | Confirms the CLI is installed and its version. |
| `aws sts get-caller-identity` | Shows which identity the CLI is using. On an instance it should show the role. |
| `aws configure set region ap-south-1` | Sets the default region so you can leave out --region. |
| `aws s3 ls` | Lists buckets the role can see. |
| `aws s3 cp backup.tar.gz s3://BUCKET/backups/` | Uploads a file to S3. |
| `aws s3 cp s3://BUCKET/app.zip .` | Downloads a file from S3. |
| `aws s3 sync /var/www/html s3://BUCKET/site/` | Uploads only what changed in a folder. |
| `aws ssm get-parameter --name /app/DB_URL --with-decryption --query Parameter.Value --output text` | Reads a setting or secret from Parameter Store instead of keeping it in a file on the server. |
| `aws ec2 describe-instances --instance-ids INSTANCE_ID --output table` | Details of an instance as a readable table. |
| `aws logs tail /aws/my-log-group --follow` | Follows a CloudWatch Logs group live. |

## 16. Shell, environment and history

Settings you add to ~/.bashrc load every time you log in. Avoid typing passwords or keys on the command line, because the shell saves every command in ~/.bash_history.

| Command | What it does |
| --- | --- |
| `echo $PATH` | Folders the shell searches when you type a command. |
| `which nginx` | Full path of the program that runs for a command. No output means it is not installed. |
| `export APP_ENV=production` | Sets a variable for this session and the programs it starts. It is gone when you log out. |
| `env \| grep APP` | Lists environment variables, filtered by name. |
| `echo 'export APP_ENV=production' >> ~/.bashrc` | Makes a variable permanent for your user. |
| `alias ll='ls -lah'` | Creates a short name for a command. Add the line to ~/.bashrc to keep it. |
| `source ~/.bashrc` | Reloads ~/.bashrc in the current session without logging out. |
| `history \| grep certbot` | Finds a command you ran before. history alone lists them all, numbered. |
| `Ctrl+R` | Searches your history as you type. Press Ctrl+R again for older matches. |
| `sudo !!` | Runs your last command again with sudo. |
| `clear` | Clears the screen. Ctrl+L does the same. |

## 17. Scheduled jobs (cron)

cron runs commands on a schedule. It is already running on Ubuntu; Amazon Linux 2023 does not include it, so install it first. Jobs run in the server's time zone (UTC by default) with a short PATH, so use full paths to scripts and programs.

| Command | What it does |
| --- | --- |
| `sudo dnf install -y cronie && sudo systemctl enable --now crond` | Installs and starts cron on Amazon Linux 2023. |
| `crontab -e` | Edits your user's scheduled jobs. |
| `crontab -l` | Lists your user's scheduled jobs. |
| `sudo crontab -e` | Edits root's jobs, for tasks that need root. |
| `ls /etc/cron.d /etc/cron.daily` | Jobs that the system and installed packages added. |
| `grep CRON /var/log/syslog` | When cron ran jobs on Ubuntu. On Amazon Linux use journalctl -u crond. |

### Cron line format, with examples

Five time fields, then the command. These run every 5 minutes, every day at 02:00, and every Sunday at 03:00. Sending output to a log file lets you see why a job failed.

```
# minute  hour  day-of-month  month  day-of-week  command
*/5 * * * *  /opt/app/health-check.sh >> /var/log/health.log 2>&1
0 2 * * *    /opt/app/backup.sh >> /var/log/backup.log 2>&1
0 3 * * 0    find /var/log/myapp -name "*.log" -mtime +14 -delete
```

## 18. Long-running work (tmux and screen)

A command started in a normal SSH session stops when the connection drops. Run long jobs, such as a big upgrade or a data import, inside tmux, then reattach later. Install tmux with apt or dnf if it is missing.

| Command | What it does |
| --- | --- |
| `tmux new -s deploy` | Starts a named session. |
| `Ctrl+B then D` | Detaches. The session keeps running after you disconnect. |
| `tmux ls` | Lists running sessions. |
| `tmux attach -t deploy` | Reattaches to a session. |
| `Ctrl+B then %` | Splits the window into two panes side by side. Ctrl+B then an arrow key moves between them. |
| `tmux kill-session -t deploy` | Ends a session. |
| `screen -S deploy` | The older alternative. Ctrl+A then D detaches, screen -r deploy reattaches. |
| `watch -n 2 'df -h'` | Reruns a command every 2 seconds so you can see it change. |

## 19. Swap and system limits

Small instances such as t3.micro have 1 GB of memory and no swap, so a package install or a build can be killed when memory runs out. A swap file on the EBS volume gives extra room. It is much slower than memory, so treat it as a safety margin, not as extra RAM.

```bash
sudo dd if=/dev/zero of=/swapfile bs=1M count=1024
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

| Command | What it does |
| --- | --- |
| `swapon --show` | Active swap and its size. free -h shows it on the Swap line. |
| `sudo dmesg -T \| grep -i 'killed process'` | Processes the kernel stopped because memory ran out. |
| `ulimit -n` | Maximum open files for your shell. Busy web servers and databases often need more than the default 1024. |
| `ulimit -a` | All limits for the current shell. |
| `cat /proc/PID/limits` | The limits a running process actually has. |

To raise the open-files limit for a service, add LimitNOFILE=65535 under \[Service\] in its unit file, then run sudo systemctl daemon-reload and restart the service.

## 20. Git on the server

Install git with apt or dnf. To pull a private repository, give the server its own SSH key and add it to the repository as a read-only deploy key, so your personal key never sits on the server.

| Command | What it does |
| --- | --- |
| `ssh-keygen -t ed25519 -C "web-public deploy key"` | Creates a key pair in ~/.ssh. Press Enter to accept the default path. |
| `cat ~/.ssh/id_ed25519.pub` | Prints the public key to paste into the repository's deploy keys. |
| `ssh -T git@github.com` | Tests that GitHub accepts the key. |
| `git clone git@github.com:USER/REPO.git /opt/app` | Downloads the repository. |
| `git status` | Changed files and the current branch. |
| `git pull` | Fetches and applies new commits on the current branch. |
| `git log --oneline -5` | The last five commits, one line each. |
| `git checkout v1.2.0` | Switches to a tag or branch, for example to roll back a release. |
| `git stash` | Sets aside local changes that block a pull. git stash pop brings them back. |

## 21. Log rotation

logrotate compresses and deletes old logs so they do not fill the disk. It runs once a day, and packages such as Nginx install their own rules in /etc/logrotate.d. Logs your own app writes need a rule too.

| Command | What it does |
| --- | --- |
| `ls /etc/logrotate.d` | One rule file per package. |
| `cat /etc/logrotate.d/nginx` | How Nginx logs are rotated. |
| `sudo logrotate -d /etc/logrotate.d/myapp` | Dry run: shows what would happen without changing anything. |
| `sudo logrotate -f /etc/logrotate.d/myapp` | Rotates now, without waiting for the daily run. |

Save this as /etc/logrotate.d/myapp to keep 14 days of compressed logs:

```
/var/log/myapp/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    copytruncate
}
```

## 22. Common problems and the first command to run

| You see | Likely cause and fix |
| --- | --- |
| `Permission denied (publickey)` | Wrong user (ubuntu vs ec2-user) or wrong key. Check both, then try ssh -v. |
| `UNPROTECTED PRIVATE KEY FILE` | Key is readable by others. Run chmod 400 on it. |
| `ssh: Connection timed out` | Port 22 not open to your current IP (home IPs change), no public IP, or the subnet has no route to the internet gateway. |
| `Connection refused` | The server is reachable but nothing listens on that port. Check systemctl status and ss -tulpn. |
| `502 Bad Gateway from Nginx` | The app behind Nginx is down or on another port. Check the app service and /var/log/nginx/error.log. |
| `No space left on device` | Disk full. Run df -h, then sudo du -h --max-depth=1 / \| sort -h, and journalctl --vacuum-size. |
| `apt or dnf hangs on the private server` | No route to the NAT gateway, or the NAT gateway was deleted. |
| `Session Manager cannot find the instance` | Role missing AmazonSSMManagedInstanceCore, the agent is stopped, or no outbound HTTPS path. |
| `User data did nothing` | Read /var/log/cloud-init-output.log. The script must start with #!/bin/bash. |

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/linux-commands/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/linux-commands/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Billing alerts and cost control on AWS](01-billing-alerts-and-cost-control.md) · [Phase index](README.md) · [Next: Bash scripting and Git →](03-bash-scripting-and-git.md)

<!-- /github-only -->
