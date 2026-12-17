<!-- github-only -->

[Home](../../README.md) / [Phase 4: IAM and infrastructure as code](README.md) / Ansible on AWS

[← Previous: Terraform on AWS](02-terraform.md) · [Phase index](README.md) · [Next: Docker on AWS →](../05-containers/01-docker.md)

<!-- /github-only -->

# Ansible on AWS

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/ansible/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/ansible/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 3 of 3** in Phase 4: IAM and infrastructure as code\
> **Know first:** Linux commands, Bash and Terraform.\
> **Author:** Bayazid Hasan

<!-- github-only -->

## Contents

  - [1. What Ansible is, and how it differs from Terraform](#1-what-ansible-is-and-how-it-differs-from-terraform)
  - [2. Three ways Ansible can reach your servers](#2-three-ways-ansible-can-reach-your-servers)
- [Part A: Set up the control machine](#part-a-set-up-the-control-machine)
  - [Step 1. Pick the control machine](#step-1-pick-the-control-machine)
  - [Step 2. Install Ansible](#step-2-install-ansible)
  - [Step 3. Install the AWS CLI and the Session Manager plugin](#step-3-install-the-aws-cli-and-the-session-manager-plugin)
  - [Step 4. Install the AWS collections](#step-4-install-the-aws-collections)
  - [Step 5. Lay out the project and write ansible.cfg](#step-5-lay-out-the-project-and-write-ansiblecfg)
- [Part B: Inventory, the list of servers](#part-b-inventory-the-list-of-servers)
  - [Step 6. Tag the instances](#step-6-tag-the-instances)
  - [Step 7. A static inventory, to see the idea](#step-7-a-static-inventory-to-see-the-idea)
  - [Step 8. A dynamic inventory from EC2 tags](#step-8-a-dynamic-inventory-from-ec2-tags)
- [Part C: Reach app-private with no SSH keys and no port 22](#part-c-reach-app-private-with-no-ssh-keys-and-no-port-22)
  - [Step 9. Create the S3 bucket for file transfer](#step-9-create-the-s3-bucket-for-file-transfer)
  - [Step 10. Give the Ansible user the permissions it needs](#step-10-give-the-ansible-user-the-permissions-it-needs)
  - [Step 11. Tell Ansible to connect through Session Manager](#step-11-tell-ansible-to-connect-through-session-manager)
  - [Step 12. Test the connection](#step-12-test-the-connection)
  - [Step 13. The other way: SSH through web-public (ProxyJump)](#step-13-the-other-way-ssh-through-web-public-proxyjump)
- [Part D: Ad-hoc commands and your first playbook](#part-d-ad-hoc-commands-and-your-first-playbook)
  - [Step 14. Ad-hoc commands](#step-14-ad-hoc-commands)
  - [Step 15. A first playbook: install and configure Nginx](#step-15-a-first-playbook-install-and-configure-nginx)
  - [Step 16. Variables](#step-16-variables)
  - [Step 17. Templates with Jinja2](#step-17-templates-with-jinja2)
  - [Step 18. Handlers](#step-18-handlers)
  - [Step 19. Roles](#step-19-roles)
- [Part E: Secrets, safe runs and automation](#part-e-secrets-safe-runs-and-automation)
  - [Step 20. Ansible Vault for secrets](#step-20-ansible-vault-for-secrets)
  - [Step 21. Or read secrets from AWS Secrets Manager](#step-21-or-read-secrets-from-aws-secrets-manager)
  - [Step 22. Idempotency, --check and --diff](#step-22-idempotency---check-and---diff)
  - [Step 23. Run the playbook from GitHub Actions](#step-23-run-the-playbook-from-github-actions)
- [Part F: Troubleshooting and reference](#part-f-troubleshooting-and-reference)
  - [24. Troubleshooting](#24-troubleshooting)
  - [25. Costs and clean-up](#25-costs-and-clean-up)
  - [26. Related guides](#26-related-guides)
  - [27. Quick reference](#27-quick-reference)

<!-- /github-only -->

This guide sets up Ansible to configure the EC2 servers in your AWS lab. By the end, one command from your laptop installs and configures Nginx on the private server app-private, with no SSH key and no open port 22, and the same playbook can run from GitHub Actions. It uses the same names as your lab:

- **Region:** ap-south-1 (Mumbai)
- **VPC:** lab-vpc, 10.0.0.0/16, with the NAT gateway lab-nat for the private subnet
- **Private server:** app-private in private-subnet-1a, private IP 10.0.2.15 in the examples, security group private-app-sg, Ubuntu 24.04
- **Public server:** web-public in public-subnet-1a, security group public-web-sg
- **Instance role:** EC2-SSM-Role (AmazonSSMManagedInstanceCore attached)
- **Load balancer:** lab-alb with target group web-tg, health check path /health

New names this guide adds: the project folder ansible-lab, the S3 bucket bayazid-ansible-ssm-2026 (bucket names are global, so change it if it is taken), the tags Role=app and Role=web, and the IAM policy AnsibleControllerPolicy. Replace any of these with your own values.

Commands that start with sudo apt run on Ubuntu. The control machine can be Linux, macOS, or Windows with WSL (Ubuntu). Ansible does not run on Windows without WSL.

### 1. What Ansible is, and how it differs from Terraform

Ansible is a configuration management tool. You describe the state a server should be in (packages installed, files in place, services running) in YAML files called playbooks, and Ansible connects to each server and makes it match. It needs no agent on the server: it connects over SSH (or, in this guide, over Session Manager), copies small Python programs called modules, runs them and removes them.

|  | Terraform | Ansible |
| --- | --- | --- |
| **Main job** | Creates and changes cloud resources: VPCs, subnets, EC2 instances, load balancers | Configures what runs inside the servers: packages, config files, users, services, app deploys |
| **How it knows what exists** | A state file that records every resource it made | No state file. It checks each server live on every run |
| **Style** | Declarative: you describe the end result and Terraform plans the order | Mostly declarative tasks, run in the order you write them |
| **Language** | HCL (.tf files) | YAML playbooks with Jinja2 templates |
| **Dry run** | terraform plan | ansible-playbook --check --diff |
| **In your lab** | Builds lab-vpc, app-private, lab-alb (your Terraform guide) | Installs and configures Nginx and the app on app-private (this guide) |

The usual pairing: Terraform creates the servers and tags them, then Ansible finds them by tag and configures them. Terraform is covered in your [Terraform guide](02-terraform.md).

### 2. Three ways Ansible can reach your servers

| Way | What it needs | Use it for |
| --- | --- | --- |
| **SSH, direct** | A public IP, port 22 open to your IP, the key lab-key.pem | web-public only |
| **SSH through a bastion (ProxyJump)** | web-public as a jump host, port 22 on private-app-sg from public-web-sg, the key | app-private, the classic way (Step 13) |
| **Session Manager (aws_ssm connection)** | The SSM Agent and EC2-SSM-Role on the server, the Session Manager plugin on your machine, a small S3 bucket | app-private and web-public with no keys and no port 22 (Steps 9 to 12, the main path in this guide) |

## Part A: Set up the control machine

### Step 1. Pick the control machine

The control machine is where you install Ansible and run playbooks. For learning, use your laptop (Linux, macOS, or Ubuntu in WSL). Later, GitHub Actions can be a second control machine (Step 23). Nothing is installed on app-private except what your playbooks install.

### Step 2. Install Ansible

The Ansible docs recommend installing it with pipx, which keeps it in its own Python environment.

```bash
sudo apt update
sudo apt install -y pipx
pipx ensurepath
# close and reopen the terminal, then:
pipx install --include-deps ansible
pipx inject ansible boto3 botocore
ansible --version
ansible-community --version
```

ansible --version prints the ansible-core version and the Python it uses. ansible-community --version prints the version of the full ansible package, which bundles the AWS collections.

**Python version:** as of December 2026 the newest release is the ansible 15 package with ansible-core 2.22 (released November 2026), which needs Python 3.13 or newer on the control machine. Ubuntu 24.04 ships Python 3.12, so pipx installs the newest release that still runs on 3.12 (ansible-core 2.21). That is fine for this guide. To get the newest release, install Python 3.13 and run pipx install --python python3.13 --include-deps ansible. The servers themselves only need Python 3.9 or newer, and Ubuntu 24.04 has 3.12.

boto3 and botocore are the AWS SDK for Python. The AWS inventory plugin and the Session Manager connection need them on the control machine (version 1.38.23 or newer).

### Step 3. Install the AWS CLI and the Session Manager plugin

Ansible uses the same AWS credentials as the AWS CLI. If you followed your [Session Manager guide](../02-website-on-ec2/02-session-manager.md), both are already installed. Check:

```bash
aws --version
aws sts get-caller-identity       # shows which IAM user or role you are
session-manager-plugin            # should print a short "installed successfully" message
```

If the plugin is missing, on Ubuntu x86_64:

```bash
curl "https://s3.amazonaws.com/session-manager-downloads/plugin/latest/ubuntu_64bit/session-manager-plugin.deb" -o "session-manager-plugin.deb"
sudo dpkg -i session-manager-plugin.deb
```

Use a named profile so every command uses the right account and region:

```bash
aws configure --profile lab        # region ap-south-1, output json
export AWS_PROFILE=lab
```

### Step 4. Install the AWS collections

Modules and plugins come in collections. The ones this guide uses:

- **ansible.builtin:** ships with ansible-core (apt, copy, template, service, user, file).
- **amazon.aws:** the aws_ec2 inventory plugin, the aws_ssm connection plugin and the secretsmanager_secret lookup.
- **community.aws:** extra AWS modules. Older tutorials use community.aws.aws_ssm; that name now redirects to amazon.aws.aws_ssm, so use the amazon.aws name.

The ansible package already bundles both AWS collections. Pin them in a requirements file anyway, so your laptop and GitHub Actions use the same versions. Create the project folder:

```bash
mkdir -p ~/ansible-lab/collections
cd ~/ansible-lab
```

Create collections/requirements.yml:

```yaml
---
collections:
  - name: amazon.aws
    version: ">=12.0.0"
  - name: community.aws
    version: ">=12.0.0"
ansible-galaxy collection install -r collections/requirements.yml --upgrade
ansible-galaxy collection list amazon.aws
```

On December 15, 2026 the Ansible docs site documents amazon.aws 12.1.0 and community.aws 12.0.0. Run the list command to see what you have.

### Step 5. Lay out the project and write ansible.cfg

This is the layout you will have by the end of the guide:

```
ansible-lab/
  ansible.cfg
  site.yml
  collections/requirements.yml
  inventory/
    lab.aws_ec2.yml
    group_vars/
      aws_ec2.yml
      role_app/
        vars.yml
        vault.yml
  roles/
    nginx/
      defaults/main.yml
      tasks/main.yml
      handlers/main.yml
      templates/mysite.conf.j2
      templates/index.html.j2
```

Create ansible.cfg in ~/ansible-lab. Ansible reads it from the folder you run commands in:

```ini
[defaults]
inventory = inventory
roles_path = roles
host_key_checking = False
retry_files_enabled = False
interpreter_python = auto_silent
forks = 10

[inventory]
enable_plugins = amazon.aws.aws_ec2, ini, yaml
```

host_key_checking = False is for the lab only, where servers are rebuilt often. Leave it on (True) for real servers you reach over SSH. It has no effect on Session Manager connections.

## Part B: Inventory, the list of servers

### Step 6. Tag the instances

Tags let Ansible find servers without hard-coding IPs or instance IDs, so a rebuilt server is picked up automatically.

1. EC2 console, Instances, select app-private.
2. Tags tab, Manage tags, Add new tag.
3. Key: Role, Value: app. Add another: Key: Environment, Value: lab. Save.
4. Do the same for web-public with Role = web and Environment = lab.

Or with the CLI (replace the instance IDs):

```bash
aws ec2 create-tags --region ap-south-1 --resources <APP_PRIVATE_ID> --tags Key=Role,Value=app Key=Environment,Value=lab
aws ec2 create-tags --region ap-south-1 --resources <WEB_PUBLIC_ID> --tags Key=Role,Value=web Key=Environment,Value=lab
```

If Terraform builds the lab, add the same tags in its tags blocks instead, so they survive a rebuild.

### Step 7. A static inventory, to see the idea

An inventory lists hosts and puts them in groups. The simplest kind is an INI file. This one is for the SSH method in Step 13; you will not need it for Session Manager.

```
[web]
web-public ansible_host=<WEB_PUBLIC_IP>

[app]
app-private ansible_host=10.0.2.15

[lab:children]
web
app

[lab:vars]
ansible_user=ubuntu
ansible_ssh_private_key_file=~/.ssh/lab-key.pem
```

Groups (web, app) and a parent group (lab) let you target "all app servers" in one word. Variables can sit on a host line, under \[group:vars\], or in group_vars files (Step 16).

### Step 8. A dynamic inventory from EC2 tags

The aws_ec2 plugin asks EC2 for running instances every time you run Ansible. Create inventory/lab.aws_ec2.yml. The file name must end in aws_ec2.yml or aws_ec2.yaml, or the plugin ignores it.

```yaml
---
plugin: amazon.aws.aws_ec2
regions:
  - ap-south-1
filters:
  instance-state-name: running
  tag:Environment: lab
# name each host by its Name tag (app-private, web-public)
hostnames:
  - tag:Name
# connect by instance ID, which is what Session Manager needs
compose:
  ansible_host: instance_id
# make groups from tags: Role=app becomes group role_app
keyed_groups:
  - key: tags.Role
    prefix: role
  - key: placement.availability_zone
    prefix: az
```

Check what it finds:

```bash
ansible-inventory --graph
ansible-inventory --host app-private | head -40
```

You should see something like this:

```
@all:
  |--@ungrouped:
  |--@aws_ec2:
  |  |--app-private
  |  |--web-public
  |--@role_app:
  |  |--app-private
  |--@role_web:
  |  |--web-public
  |--@az_ap_south_1a:
  |  |--app-private
  |  |--web-public
```

Every host the plugin finds is also in the group aws_ec2, which Step 11 uses for the connection settings. To list the private IP instead (for the SSH method), change compose to ansible_host: private_ip_address.

The IAM identity running Ansible needs ec2:DescribeInstances for this (Step 10 includes it).

## Part C: Reach app-private with no SSH keys and no port 22

The aws_ssm connection plugin runs each Ansible step through a Session Manager session, the same kind you open with aws ssm start-session. app-private keeps no inbound rules at all for management. The full picture of the SSM Agent, EC2-SSM-Role and VPC endpoints is in your [Session Manager guide](../02-website-on-ec2/02-session-manager.md).

How a run works:

1. Ansible on your laptop starts a Session Manager session to the instance ID.
2. It uploads each module file to the S3 bucket and gives the server a short-lived signed link to it.
3. app-private downloads the file with curl over HTTPS, through lab-nat (or an S3 gateway endpoint), and runs it with Python.
4. Results come back through the session, and the files are deleted from the bucket at the end of the run.

### Step 9. Create the S3 bucket for file transfer

The plugin needs a bucket even for simple commands, because every module is sent as a file. Put it in the same region as the servers.

```bash
aws s3api create-bucket --bucket bayazid-ansible-ssm-2026 --region ap-south-1 --create-bucket-configuration LocationConstraint=ap-south-1

aws s3api put-public-access-block --bucket bayazid-ansible-ssm-2026 --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
```

Optional: a lifecycle rule that deletes anything left behind after a failed run.

1. S3 console, open the bucket, Management tab, Create lifecycle rule.
2. Name: delete-leftovers. Apply to all objects in the bucket (tick the acknowledgement).
3. Tick Expire current versions of objects, Days after object creation: 1. Create rule.

app-private needs no S3 permission on EC2-SSM-Role: the signed link carries the permission. It does need outbound HTTPS to S3 (your NAT path already allows it) and curl, which Ubuntu has.

### Step 10. Give the Ansible user the permissions it needs

Whoever runs Ansible (your IAM user now, the GitHub Actions role later) needs to read EC2, start sessions and use the bucket. If you already have the Session Manager policy from your Session Manager guide, you only need to add the S3 part.

1. IAM, Policies, Create policy, JSON tab.
2. Paste the policy below, replacing 123456789012 with your account ID.
3. Next. Policy name: AnsibleControllerPolicy. Create policy.
4. Attach it to your IAM group DevOps-Lab (or straight to your user): IAM, User groups, DevOps-Lab, Permissions, Add permissions, Attach policies.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "FindInstances",
      "Effect": "Allow",
      "Action": ["ec2:DescribeInstances", "ec2:DescribeTags", "ec2:DescribeRegions"],
      "Resource": "*"
    },
    {
      "Sid": "StartSessionsOnLabServers",
      "Effect": "Allow",
      "Action": "ssm:StartSession",
      "Resource": "arn:aws:ec2:ap-south-1:123456789012:instance/*",
      "Condition": {
        "StringEquals": { "aws:ResourceTag/Environment": "lab" }
      }
    },
    {
      "Sid": "UseTheDefaultSessionDocument",
      "Effect": "Allow",
      "Action": "ssm:StartSession",
      "Resource": "arn:aws:ssm:ap-south-1:123456789012:document/SSM-SessionManagerRunShell"
    },
    {
      "Sid": "ManageOwnSessions",
      "Effect": "Allow",
      "Action": ["ssm:TerminateSession", "ssm:ResumeSession", "ssm:DescribeSessions", "ssm:DescribeInstanceInformation"],
      "Resource": "*"
    },
    {
      "Sid": "TransferBucket",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:ListBucket", "s3:GetBucketLocation"],
      "Resource": [
        "arn:aws:s3:::bayazid-ansible-ssm-2026",
        "arn:aws:s3:::bayazid-ansible-ssm-2026/*"
      ]
    }
  ]
}
```

The tag condition limits sessions to instances tagged Environment = lab. The next statement allows the default session document, which carries no tag. If a run fails with AccessDenied on StartSession, the error names the resource it was refused on; compare it with this list.

### Step 11. Tell Ansible to connect through Session Manager

Create inventory/group_vars/aws_ec2.yml. These settings apply to every host the EC2 plugin finds:

```yaml
---
ansible_connection: amazon.aws.aws_ssm
ansible_aws_ssm_region: ap-south-1
ansible_aws_ssm_bucket_name: bayazid-ansible-ssm-2026
ansible_aws_ssm_s3_addressing_style: virtual
ansible_python_interpreter: /usr/bin/python3
```

Each session runs as ssm-user, which may use sudo on Ubuntu, so become: true in a play works as usual. Because compose in Step 8 set ansible_host to the instance ID, the plugin knows which instance to open a session to. You can also name it directly with ansible_aws_ssm_instance_id.

If you use a named profile, either export AWS_PROFILE=lab before running, or add ansible_aws_ssm_profile: lab to this file and profile: lab to lab.aws_ec2.yml.

### Step 12. Test the connection

```bash
ansible role_app -m ansible.builtin.ping
ansible role_app -m ansible.builtin.command -a "hostname -I"
```

Expected result:

```
app-private | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
```

The ping module is not a network ping: it proves Ansible can log in, find Python and run a module. Each step through Session Manager takes a few seconds longer than over SSH, which is normal.

If it fails, check in this order: aws ssm start-session --target \<APP_PRIVATE_ID\> works by itself (if not, fix that first with the Session Manager guide), the bucket name and region in group_vars, and the troubleshooting table in section 24.

### Step 13. The other way: SSH through web-public (ProxyJump)

Use this if Session Manager is not available. It needs port 22 on private-app-sg from public-web-sg, and port 22 on public-web-sg from your IP only.

Create inventory-ssh.ini in ~/ansible-lab (outside the inventory folder, so it does not mix with the Session Manager setup):

```
[app]
app-private ansible_host=10.0.2.15

[app:vars]
ansible_user=ubuntu
ansible_ssh_private_key_file=~/.ssh/lab-key.pem
ansible_ssh_common_args='-o ProxyJump=ubuntu@<WEB_PUBLIC_IP>'
```

ProxyJump uses your SSH agent for the jump host, so load the key once per terminal:

```
eval "$(ssh-agent -s)"      # only if no agent is running; most desktops and WSL already have one
ssh-add ~/.ssh/lab-key.pem
ansible -i inventory-ssh.ini app -m ansible.builtin.ping
```

## Part D: Ad-hoc commands and your first playbook

### Step 14. Ad-hoc commands

An ad-hoc command runs one module on a group of hosts, without writing a playbook. Good for quick checks.

```bash
ansible role_app -m ansible.builtin.command -a "uptime"
ansible role_app -m ansible.builtin.shell -a "df -h / | tail -1"
ansible role_app -m ansible.builtin.setup -a "filter=ansible_distribution*"
ansible role_app -b -m ansible.builtin.apt -a "name=htop state=present update_cache=true"
ansible role_app -b -m ansible.builtin.service -a "name=nginx state=restarted"
ansible all -m ansible.builtin.command -a "systemctl is-active nginx"
```

-m picks the module, -a passes its arguments, and -b (become) runs it with sudo. command runs a program directly; use shell only when you need pipes or redirects.

### Step 15. A first playbook: install and configure Nginx

A playbook is a list of plays; each play targets a group and runs tasks in order. Create nginx.yml in ~/ansible-lab:

```yaml
---
- name: Install and run Nginx on the app servers
  hosts: role_app
  become: true

  tasks:
    - name: Install Nginx
      ansible.builtin.apt:
        name: nginx
        state: present
        update_cache: true
        cache_valid_time: 3600

    - name: Make the site folder
      ansible.builtin.file:
        path: /var/www/mysite
        state: directory
        owner: www-data
        group: www-data
        mode: "0755"

    - name: Put a test page in place
      ansible.builtin.copy:
        dest: /var/www/mysite/index.html
        content: "<h1>Hello from app-private, set up by Ansible</h1>\n"
        owner: www-data
        group: www-data
        mode: "0644"

    - name: Make sure Nginx is running and starts at boot
      ansible.builtin.service:
        name: nginx
        state: started
        enabled: true
```

Run it as a dry run first, then for real:

```bash
ansible-playbook nginx.yml --check --diff
ansible-playbook nginx.yml
```

The recap at the end shows ok, changed and failed counts for each host. Run it a second time: everything should say ok and changed=0. That is idempotency (Step 22).

The test page is not served yet, because the default Nginx site still answers. Step 17 replaces it with your own server block, as in your [Nginx guide](../02-website-on-ec2/01-nginx-public-and-private.md), Part A, Step 6.

### Step 16. Variables

Variables keep values like the site name or port out of the tasks, so one playbook works for many servers. Create inventory/group_vars/role_app/vars.yml (a folder named after the group; every file in it applies to that group):

```yaml
---
site_name: mysite
site_root: /var/www/mysite
site_port: 80
server_name: "_"
health_path: /health
```

Use them in tasks with double curly brackets, for example path: "{{ site_root }}". Quote a value that starts with curly brackets, or YAML reads it wrongly.

Where variables can live, from weakest to strongest (a stronger place wins):

1. defaults/main.yml inside a role
2. inventory group_vars (all, then a specific group)
3. inventory host_vars for one host
4. vars: in the play, or vars/main.yml in a role
5. -e on the command line, for example ansible-playbook site.yml -e site_port=8080

Facts are variables Ansible collects from each server at the start of a play, such as ansible_facts\['hostname'\] and ansible_facts\['default_ipv4'\]\['address'\]. See them with the setup command in Step 14.

### Step 17. Templates with Jinja2

A template is a file with placeholders that Ansible fills in for each server. Make a templates folder next to nginx.yml for now (it moves into a role in Step 19).

templates/mysite.conf.j2:

```nginx
# Managed by Ansible. Changes made by hand are overwritten.
server {
    listen {{ site_port }} default_server;
    listen [::]:{{ site_port }} default_server;
    server_name {{ server_name }};

    root {{ site_root }};
    index index.html;

    location = {{ health_path }} {
        access_log off;
        return 200 "ok\n";
    }

    access_log /var/log/nginx/{{ site_name }}.access.log;
    error_log  /var/log/nginx/{{ site_name }}.error.log;
}
```

templates/index.html.j2:

```
<h1>Hello from {{ ansible_facts['hostname'] }}</h1>
<p>Private IP: {{ ansible_facts['default_ipv4']['address'] }}</p>
{% if site_port == 80 %}
<p>Served on the standard port.</p>
{% else %}
<p>Served on port {{ site_port }}.</p>
{% endif %}
```

Add these tasks to nginx.yml, after "Make the site folder" (and remove the "Put a test page in place" task):

```
    - name: Write the home page
      ansible.builtin.template:
        src: templates/index.html.j2
        dest: "{{ site_root }}/index.html"
        owner: www-data
        group: www-data
        mode: "0644"

    - name: Write the server block
      ansible.builtin.template:
        src: templates/mysite.conf.j2
        dest: "/etc/nginx/sites-available/{{ site_name }}"
        mode: "0644"
      notify: Reload nginx

    - name: Enable the site
      ansible.builtin.file:
        src: "/etc/nginx/sites-available/{{ site_name }}"
        dest: "/etc/nginx/sites-enabled/{{ site_name }}"
        state: link
      notify: Reload nginx

    - name: Disable the default site
      ansible.builtin.file:
        path: /etc/nginx/sites-enabled/default
        state: absent
      notify: Reload nginx
```

Jinja2 basics: double curly brackets print a value, curly bracket with percent signs runs logic (if, for), and a pipe applies a filter, for example {{ site_name | upper }} or {{ some_list | join(', ') }}.

### Step 18. Handlers

A handler is a task that runs only when another task reports a change, and only once at the end of the play, however many tasks notified it. That way Nginx reloads only when its config really changed. Add this at the end of the play in nginx.yml, at the same indent as tasks:

```
  handlers:
    - name: Check nginx config
      ansible.builtin.command: nginx -t
      changed_when: false
      listen: Reload nginx

    - name: Reload nginx service
      ansible.builtin.service:
        name: nginx
        state: reloaded
      listen: Reload nginx
```

Both handlers listen to the name "Reload nginx" and run in the order written: first nginx -t, then the reload. If the config is broken, nginx -t fails, the reload never happens, and the old config keeps serving. This is the same "test before reload" rule as in your Nginx guide.

Run it and test from inside the VPC or through the load balancer:

```bash
ansible-playbook nginx.yml --diff
ansible role_app -m ansible.builtin.uri -a "url=http://localhost/health return_content=true"
```

If app-private is registered in web-tg, the lab-alb DNS name now shows the new page, and the health check on /health stays healthy.

### Step 19. Roles

A role packs tasks, handlers, templates and default variables for one job into a standard folder, so playbooks stay short and the role can be reused. Create the nginx role:

```bash
cd ~/ansible-lab
ansible-galaxy role init roles/nginx
```

Then move the pieces in. roles/nginx/defaults/main.yml (the weakest variables, overridden by group_vars):

```yaml
---
site_name: mysite
site_root: /var/www/mysite
site_port: 80
server_name: "_"
health_path: /health
```

roles/nginx/tasks/main.yml: the tasks from nginx.yml, without the play header and with template paths shortened, because a role finds its own templates folder:

```yaml
---
- name: Install Nginx
  ansible.builtin.apt:
    name: nginx
    state: present
    update_cache: true
    cache_valid_time: 3600

- name: Make the site folder
  ansible.builtin.file:
    path: "{{ site_root }}"
    state: directory
    owner: www-data
    group: www-data
    mode: "0755"

- name: Write the home page
  ansible.builtin.template:
    src: index.html.j2
    dest: "{{ site_root }}/index.html"
    owner: www-data
    group: www-data
    mode: "0644"

- name: Write the server block
  ansible.builtin.template:
    src: mysite.conf.j2
    dest: "/etc/nginx/sites-available/{{ site_name }}"
    mode: "0644"
  notify: Reload nginx

- name: Enable the site
  ansible.builtin.file:
    src: "/etc/nginx/sites-available/{{ site_name }}"
    dest: "/etc/nginx/sites-enabled/{{ site_name }}"
    state: link
  notify: Reload nginx

- name: Disable the default site
  ansible.builtin.file:
    path: /etc/nginx/sites-enabled/default
    state: absent
  notify: Reload nginx

- name: Make sure Nginx is running and starts at boot
  ansible.builtin.service:
    name: nginx
    state: started
    enabled: true
```

roles/nginx/handlers/main.yml: the two handlers from Step 18 (without the word handlers: and with the indent removed). Move mysite.conf.j2 and index.html.j2 into roles/nginx/templates/.

Now the main playbook, site.yml, is short:

```yaml
---
- name: Configure the app servers
  hosts: role_app
  become: true
  roles:
    - nginx
ansible-playbook site.yml --check --diff
ansible-playbook site.yml
```

Add more roles (common for users and packages, app for your Laravel or Node.js code) to the roles list as you go. Ready-made roles are on Ansible Galaxy; read a role's tasks before you run it on a server.

## Part E: Secrets, safe runs and automation

### Step 20. Ansible Vault for secrets

Vault encrypts a file of variables with a password, so you can keep it in Git. Ansible decrypts it in memory during a run.

```
ansible-vault create inventory/group_vars/role_app/vault.yml
```

It asks for a new vault password, then opens an editor. Add your secrets, each starting with vault\_ so you can tell them apart:

```yaml
---
vault_app_db_password: "change-me-long-random"
vault_app_key: "base64:replace-with-your-laravel-app-key"
```

In vars.yml (not encrypted), point normal names at them, so it is clear where each value comes from:

```
app_db_password: "{{ vault_app_db_password }}"
app_key: "{{ vault_app_key }}"
```

Use them in a template, for example a Laravel .env written with mode 0600 and the task marked no_log: true so the values never print:

```
- name: Write the app .env file
  ansible.builtin.template:
    src: env.j2
    dest: /var/www/myapp/.env
    owner: www-data
    group: www-data
    mode: "0600"
  no_log: true
```

Everyday Vault commands:

```
ansible-vault view inventory/group_vars/role_app/vault.yml
ansible-vault edit inventory/group_vars/role_app/vault.yml
ansible-vault rekey inventory/group_vars/role_app/vault.yml      # change the password
ansible-vault encrypt_string 'secret-value' --name 'vault_api_token'
ansible-playbook site.yml --ask-vault-pass
```

To avoid typing the password, keep it in a file outside the project, readable only by you, and never commit it:

```bash
echo 'your-vault-password' > ~/.ansible-lab-vault-pass
chmod 600 ~/.ansible-lab-vault-pass
ansible-playbook site.yml --vault-password-file ~/.ansible-lab-vault-pass
```

### Step 21. Or read secrets from AWS Secrets Manager

If the secret already lives in Secrets Manager (your [Secrets Manager guide](../03-storage-databases-monitoring/03-secrets-manager.md)), Ansible can read it at run time and nothing secret sits in Git, not even encrypted. Use the name of your own secret in place of lab/app/db:

```
- name: Read the database secret
  ansible.builtin.set_fact:
    db_secret: "{{ lookup('amazon.aws.secretsmanager_secret', 'lab/app/db', region='ap-south-1') | from_json }}"
  no_log: true

- name: Write the app .env file
  ansible.builtin.template:
    src: env.j2
    dest: /var/www/myapp/.env
    owner: www-data
    group: www-data
    mode: "0600"
  no_log: true
```

In env.j2, use the fields, for example DB_USERNAME={{ db_secret.username }} and DB_PASSWORD={{ db_secret.password }}.

A lookup runs on the control machine, not on the server. So the identity running Ansible (your user, or the GitHub Actions role) needs secretsmanager:GetSecretValue on that secret, and EC2-SSM-Role does not. Which to use: Vault is simple and works offline; Secrets Manager keeps one source of truth, supports rotation, and lets you remove access by changing IAM.

### Step 22. Idempotency, --check and --diff

Idempotent means running the same playbook again changes nothing if the server is already right. Modules like apt, template and service check first and act only if needed, which is why the second run in Step 15 showed changed=0. command and shell cannot know, so they report changed every time unless you tell them:

```
- name: Get the Nginx version
  ansible.builtin.command: nginx -v
  register: nginx_version
  changed_when: false

- name: Run the database migration once
  ansible.builtin.command: php artisan migrate --force
  args:
    chdir: /var/www/myapp
  register: migrate
  changed_when: "'Nothing to migrate' not in migrate.stdout"
```

Options for safe runs:

| Option | What it does |
| --- | --- |
| **--check** | Dry run: reports what would change and changes nothing. command and shell tasks are skipped. |
| **--diff** | Shows the line-by-line changes to files and templates. Use with --check before every real run. |
| **--limit app-private** | Runs on one host or group only. |
| **--tags nginx** | Runs only tasks tagged nginx (add tags: \[nginx\] to tasks). |
| **--start-at-task "Write the server block"** | Skips the tasks before the one named. |
| **--syntax-check** | Checks YAML and playbook structure without connecting. |
| **-v, -vv, -vvv** | More detail. -vvvv shows connection details, useful for Session Manager problems. |

Also worth installing: ansible-lint (pipx install ansible-lint), which flags common mistakes such as missing names, short module names and command tasks that should be modules.

### Step 23. Run the playbook from GitHub Actions

This builds on your [CI/CD with GitHub Actions guide](../06-cicd-gitops/01-github-actions.md), which sets up the OIDC role github-actions-deploy, so no AWS keys are stored in GitHub.

1. Push ~/ansible-lab to a GitHub repository as the folder ansible/. Do not commit the vault password file.
2. IAM, Roles, github-actions-deploy, Permissions, Add permissions, Attach policies: tick AnsibleControllerPolicy (Step 10). Add secretsmanager:GetSecretValue on your secret if you use Step 21.
3. In the repository: Settings, Secrets and variables, Actions, New repository secret. Name: ANSIBLE_VAULT_PASSWORD. Value: your vault password (letters and digits only, so the shell line below reads it safely).
4. Create .github/workflows/ansible.yml with the content below, replacing 123456789012 with your account ID.

```
name: ansible

on:
  workflow_dispatch:
  push:
    branches: [main]
    paths: ["ansible/**"]

permissions:
  id-token: write
  contents: read

concurrency:
  group: ansible-lab
  cancel-in-progress: false

jobs:
  configure:
    runs-on: ubuntu-24.04
    defaults:
      run:
        working-directory: ansible
    steps:
      - uses: actions/checkout@v7

      - uses: aws-actions/configure-aws-credentials@v6
        with:
          role-to-assume: arn:aws:iam::123456789012:role/github-actions-deploy
          aws-region: ap-south-1

      - name: Install Ansible, boto3 and the Session Manager plugin
        run: |
          pipx install --include-deps ansible
          pipx inject ansible boto3 botocore
          ansible-galaxy collection install -r collections/requirements.yml --upgrade
          curl "https://s3.amazonaws.com/session-manager-downloads/plugin/latest/ubuntu_64bit/session-manager-plugin.deb" -o session-manager-plugin.deb
          sudo dpkg -i session-manager-plugin.deb

      - name: Write the vault password
        run: |
          echo '${{ secrets.ANSIBLE_VAULT_PASSWORD }}' > .vault_pass
          chmod 600 .vault_pass

      - name: Check, then apply
        run: |
          ansible-inventory --graph
          ansible-playbook site.yml --vault-password-file .vault_pass --check --diff
          ansible-playbook site.yml --vault-password-file .vault_pass

      - name: Remove the vault password file
        if: always()
        run: rm -f .vault_pass
```

Run it from the Actions tab with Run workflow, or by pushing a change under ansible/. GitHub runners come with pipx and Python, and the runner reaches app-private through Session Manager like your laptop does, so the lab still needs no open ports.

For pull requests, a second workflow that runs only ansible-playbook site.yml --check --diff lets you review changes before they reach the server.

## Part F: Troubleshooting and reference

### 24. Troubleshooting

Commands to run first:

```bash
ansible-inventory --graph                    # does Ansible see the servers
aws ssm start-session --target <APP_PRIVATE_ID>   # does Session Manager work on its own
ansible role_app -m ansible.builtin.ping -vvvv     # full connection detail
ansible-playbook site.yml --syntax-check
```

| What you see | Usual cause and fix |
| --- | --- |
| ansible-inventory shows only ungrouped, no hosts | The inventory file name does not end in aws_ec2.yml, the plugin is not in enable_plugins, the region is wrong, or no running instance has Environment = lab. Check the tags in the EC2 console. |
| Failed to import the required Python library (botocore or boto3) | boto3 is not in Ansible's own environment. Run pipx inject ansible boto3 botocore. |
| Unable to locate credentials, or ExpiredToken | No AWS credentials in this terminal. Run aws sts get-caller-identity, export AWS_PROFILE=lab, or sign in again. |
| UNAUTHORIZED_OPERATION or AccessDenied on DescribeInstances | The policy from Step 10 is not attached to your user, group or role. |
| session-manager-plugin not found | Install the plugin (Step 3). Ansible looks in /usr/local/bin first, then the PATH. |
| AccessDenied on ssm:StartSession | The instance lacks the Environment = lab tag, the account ID in the policy is wrong, or the session document is not allowed. The error names the resource it refused. |
| TargetNotConnected | The SSM Agent on app-private is not online: EC2-SSM-Role is not attached, or the server cannot reach the Systems Manager endpoints through lab-nat. Check Fleet Manager in the Systems Manager console. |
| Ping hangs, then times out, while start-session works | The server cannot download from S3: no outbound HTTPS through the NAT, curl missing, or the bucket is in another region. Keep the bucket in ap-south-1 and test on the server with curl -I https://s3.ap-south-1.amazonaws.com. |
| AccessDenied or 403 on the S3 bucket | The S3 statement in Step 10 has the wrong bucket name, or ansible_aws_ssm_bucket_name has a typo. |
| Missing sudo password, or permission denied with become | The session user cannot sudo without a password. On Ubuntu, ssm-user has sudo by default; check that Session Manager preferences have not removed it. |
| /usr/bin/python3: not found | Minimal images may lack Python. Install it once with the raw module: ansible role_app -b -m ansible.builtin.raw -a "apt-get install -y python3". |
| Template error: undefined variable | The variable is not defined for that host. Check spelling, which group the host is in (ansible-inventory --host app-private), and that the group_vars folder name matches the group name. |
| Handler never ran | The notify text does not match the handler name or listen name exactly, the task reported ok (no change), or an earlier task failed. Use --force-handlers to run handlers after a failure. |
| Decryption failed (no vault secrets were found) | Wrong vault password, or you forgot --ask-vault-pass or --vault-password-file. |
| Every run shows changed on command tasks | Add changed_when (Step 22), or use a real module in place of the command. |
| Works on the laptop, fails in GitHub Actions | The OIDC role lacks AnsibleControllerPolicy, the workflow lacks id-token: write, or the plugin install step failed. Open the failed step's log. |

### 25. Costs and clean-up

Ansible itself is free and installs nothing that runs on its own in AWS. The only new resource in this guide is the S3 bucket, which holds files for seconds during each run. The traffic from app-private to S3 goes through lab-nat, which is charged for data it processes. To avoid that, add an S3 gateway endpoint to the private route table (VPC, Endpoints, Create endpoint, service com.amazonaws.ap-south-1.s3, type Gateway), which has no hourly charge. Check current prices on the S3 and VPC pricing pages before you rely on any figure.

To clean up:

```bash
aws s3 rm s3://bayazid-ansible-ssm-2026 --recursive
aws s3api delete-bucket --bucket bayazid-ansible-ssm-2026 --region ap-south-1
```

Then detach and delete AnsibleControllerPolicy in IAM if you no longer need it. The tags can stay.

### 26. Related guides

- [**Nginx guide**](../02-website-on-ec2/01-nginx-public-and-private.md)**:** what the server block and the reverse proxy do, which this guide automates.
- [**Session Manager guide**](../02-website-on-ec2/02-session-manager.md)**:** the SSM Agent, EC2-SSM-Role, VPC endpoints and access for other people.
- [**Terraform guide**](02-terraform.md)**:** building the servers that Ansible then configures, and adding the Role and Environment tags in code.
- [**Secrets Manager guide**](../03-storage-databases-monitoring/03-secrets-manager.md)**:** creating and rotating the secrets read in Step 21.
- [**CI/CD with GitHub Actions guide**](../06-cicd-gitops/01-github-actions.md)**:** the OIDC role used in Step 23.

### 27. Quick reference

```bash
ansible-inventory --graph                          # list hosts and groups
ansible role_app -m ansible.builtin.ping            # test the connection
ansible role_app -b -m ansible.builtin.apt -a "name=htop state=present"
ansible-playbook site.yml --syntax-check
ansible-playbook site.yml --check --diff            # dry run with changes shown
ansible-playbook site.yml                           # apply
ansible-playbook site.yml --limit app-private --tags nginx
ansible-vault create|edit|view|rekey FILE
ansible-galaxy role init roles/NAME
ansible-galaxy collection install -r collections/requirements.yml --upgrade
```

Order to remember: tag the servers, check the inventory, test with ping, dry run with --check --diff, then apply. For app-private, make sure aws ssm start-session works before you blame Ansible.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/ansible/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/ansible/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Terraform on AWS](02-terraform.md) · [Phase index](README.md) · [Next: Docker on AWS →](../05-containers/01-docker.md)

<!-- /github-only -->
