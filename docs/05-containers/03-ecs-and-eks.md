<!-- github-only -->

[Home](../../README.md) / [Phase 5: Containers](README.md) / ECS and EKS

[← Previous: Kubernetes basics](02-kubernetes-basics.md) · [Phase index](README.md) · [Next: CI/CD with GitHub Actions →](../06-cicd-gitops/01-github-actions.md)

<!-- /github-only -->

# ECS and EKS

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 3 of 3** in Phase 5: Containers\
> **Know first:** Docker, Kubernetes and the load balancer guide.\
> **Cost warning:** this lab has resources that bill by the hour. Do the clean-up the same day.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. ECS or EKS: which one](#1-ecs-or-eks-which-one)
  - [2. Words you will meet](#2-words-you-will-meet)
  - [3. Before you start](#3-before-you-start)
  - [4. Costs to know before you start](#4-costs-to-know-before-you-start)
- [Part A: Amazon ECS with Fargate](#part-a-amazon-ecs-with-fargate)
  - [Step 1. Create the two IAM roles](#step-1-create-the-two-iam-roles)
  - [Step 2. Security group for the tasks](#step-2-security-group-for-the-tasks)
  - [Step 3. Create the ECS cluster](#step-3-create-the-ecs-cluster)
  - [Step 4. Create the task definition](#step-4-create-the-task-definition)
  - [Step 5. Target group for the tasks](#step-5-target-group-for-the-tasks)
  - [Step 6. Create the service behind lab-alb](#step-6-create-the-service-behind-lab-alb)
  - [Step 7. Check that it works](#step-7-check-that-it-works)
  - [Step 8. Read the logs in CloudWatch](#step-8-read-the-logs-in-cloudwatch)
  - [Step 9. Open a shell inside a task with ECS Exec](#step-9-open-a-shell-inside-a-task-with-ecs-exec)
  - [Step 10. Auto scaling](#step-10-auto-scaling)
  - [Step 11. Roll out a new version](#step-11-roll-out-a-new-version)
  - [Step 12. EC2 launch type and other options](#step-12-ec2-launch-type-and-other-options)
- [Part B: Amazon EKS](#part-b-amazon-eks)
  - [Step 13. Choose how the nodes are run](#step-13-choose-how-the-nodes-are-run)
  - [Step 14. Install the tools on your laptop](#step-14-install-the-tools-on-your-laptop)
  - [Step 15. Tag the subnets](#step-15-tag-the-subnets)
  - [Step 16. Create the cluster with eksctl](#step-16-create-the-cluster-with-eksctl)
  - [Step 17. Connect with kubectl and give access to others](#step-17-connect-with-kubectl-and-give-access-to-others)
  - [Step 18. Deploy myapp from ECR](#step-18-deploy-myapp-from-ecr)
  - [Step 19. Install the AWS Load Balancer Controller](#step-19-install-the-aws-load-balancer-controller)
  - [Step 20. Expose myapp with an Ingress (ALB)](#step-20-expose-myapp-with-an-ingress-alb)
  - [Step 21. Give pods an IAM role with EKS Pod Identity](#step-21-give-pods-an-iam-role-with-eks-pod-identity)
  - [Step 22. Run pods on Fargate (optional)](#step-22-run-pods-on-fargate-optional)
  - [Step 23. Autoscaling: pods and nodes](#step-23-autoscaling-pods-and-nodes)
  - [Step 24. Observability](#step-24-observability)
  - [Step 25. Upgrades](#step-25-upgrades)
- [Part C: Clean-up, troubleshooting and reference](#part-c-clean-up-troubleshooting-and-reference)
  - [26. Clean-up](#26-clean-up)
  - [27. Troubleshooting](#27-troubleshooting)
  - [28. Related guides](#28-related-guides)
  - [29. Quick reference](#29-quick-reference)

<!-- /github-only -->

This guide takes the myapp image you pushed to Amazon ECR in the Docker guide and runs it on two managed container services: Amazon ECS (Part A) and Amazon EKS (Part B). It uses the same names as your AWS lab and your other guides, so you can follow it on the lab you already built. Docker basics and plain Kubernetes objects (pods, Deployments, Services, probes) are in your Docker and Kubernetes guides, so this one only covers what is new on AWS.

- **Region:** ap-south-1 (Mumbai)
- **VPC:** lab-vpc, 10.0.0.0/16
- **Public subnets:** public-subnet-1a (10.0.1.0/24) and public-subnet-1b (10.0.3.0/24)
- **Private subnets:** private-subnet-1a (10.0.2.0/24) and private-subnet-1b (10.0.4.0/24), both using private-rt and the NAT gateway lab-nat
- **Load balancer (from the load balancer guide):** lab-alb with security group alb-sg, target group web-tg
- **Image (from the Docker guide):** 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.0, listens on port 3000, answers /health
- **AWS account ID in the examples:** 123456789012. Replace it with yours everywhere.
- **New names in this guide:** ECS cluster lab-ecs, task definition myapp-task, service myapp-svc, security group ecs-task-sg, target group ecs-tg; EKS cluster lab-eks, node group ng-1.

Run the CLI commands on your laptop with AWS CLI v2, signed in as bayazid-admin, unless a step says otherwise.

### 1. ECS or EKS: which one

Both run containers from your ECR images across several servers, restart them when they fail, put them behind a load balancer and scale them. The difference is how much you have to manage.

|  | Amazon ECS | Amazon EKS |
| --- | --- | --- |
| What it is | AWS's own container scheduler | Managed Kubernetes (the open-source standard) |
| Learning curve | Small: a few AWS concepts | Large: Kubernetes plus AWS add-ons |
| Control plane cost | No charge for ECS itself | Charged per cluster per hour, more for old versions in extended support |
| Where containers run | Fargate (no servers) or your EC2 instances | Managed node groups (EC2), Fargate, or EKS Auto Mode |
| Config | Task definitions and services (JSON, console, CDK, Terraform) | Kubernetes YAML, Helm charts, kubectl |
| Portability | AWS only | Same YAML runs on any Kubernetes |
| Pick it when | One team, AWS only, you want the least to run | You need Kubernetes tools, Helm charts, or multi-cloud skills, or your employer uses it |

For a small Laravel or Next.js app on AWS, ECS with Fargate is usually the simpler choice. Learn EKS when you want Kubernetes skills for work or the CKA exam.

### 2. Words you will meet

| Word | What it means |
| --- | --- |
| ECS cluster | A named group that your ECS services and tasks run in. On Fargate it is only a label; there are no servers to manage. |
| Task definition | The recipe for a task: image, CPU, memory, ports, environment, roles, logging. Every change makes a new numbered revision. |
| Task | One running copy of a task definition (one or more containers that run together). |
| Service | Keeps a set number of tasks running, replaces failed ones, registers them with a target group, and rolls out new revisions. |
| Fargate | AWS runs the server for each task. You pay for the task's vCPU and memory per second. |
| EC2 launch type / capacity provider | Tasks run on EC2 instances in your account that you choose and patch. |
| Task execution role | Used by ECS itself to pull the image from ECR and write logs. |
| Task role | Used by your app inside the container to call AWS (S3, Secrets Manager). |
| EKS control plane | The Kubernetes API servers and etcd. AWS runs them across several Availability Zones. |
| Managed node group | EC2 worker nodes that EKS creates, updates and drains for you. |
| Fargate profile | Rule that sends pods from chosen namespaces to Fargate instead of nodes. |
| EKS Auto Mode | EKS also manages the nodes, load balancing, storage and networking add-ons for you (extra charge on top of EC2). |
| Add-on | A cluster component EKS can install and update: vpc-cni, coredns, kube-proxy, eks-pod-identity-agent and others. |
| Pod Identity / IRSA | Two ways to give a pod an IAM role, so no access keys live in the cluster. |

### 3. Before you start

1. The image 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.0 is in ECR (Docker guide, Step 10). Check with: aws ecr describe-images --repository-name myapp --region ap-south-1
2. lab-vpc has two private subnets in two Availability Zones, and both use private-rt with the route 0.0.0.0/0 to lab-nat. Check under VPC, Subnets, each subnet, Route table tab. Fargate tasks and EKS nodes in these subnets pull images through the NAT gateway.
3. lab-alb is in public-subnet-1a and public-subnet-1b with its HTTP:80 listener (load balancer guide).
4. AWS CLI v2 on your laptop, and aws sts get-caller-identity shows your account.
5. The Session Manager plugin is installed on your laptop (Session Manager guide). ECS Exec uses it.

### 4. Costs to know before you start

I didn't check current prices for this guide, so none are quoted. Open the pricing pages for ECS, Fargate, EKS, NAT gateway and Elastic Load Balancing, choose Asia Pacific (Mumbai), and check them yourself before you build.

- **ECS:** no charge for ECS itself. You pay for Fargate vCPU and memory per second while tasks run, or for the EC2 instances.
- **EKS control plane:** charged per cluster for every hour it exists, even with no workloads. A version past standard support costs several times more per hour (extended support).
- **EKS nodes:** normal EC2 and EBS charges for each node. EKS Auto Mode adds a management fee per node.
- **NAT gateway:** charged per hour plus per GB processed. Image pulls from private subnets go through it.
- **Load balancers:** each Kubernetes Ingress creates its own ALB unless you group them (Step 21), and each ALB is charged per hour.
- **CloudWatch:** logs, Container Insights and EKS control plane logs are charged per GB.
- **Public IPv4 addresses:** charged per hour each.

Set a billing alert first, build and practise in one sitting, and run the clean-up in Part C the same day. An EKS cluster left running for a month costs far more than the whole ECS part.

## Part A: Amazon ECS with Fargate

You will run two copies of myapp on Fargate in the private subnets, behind lab-alb, with logs in CloudWatch, a shell into the container, auto scaling and rolling deploys.

### Step 1. Create the two IAM roles

**1.1 Task execution role** (ECS uses it to pull from ECR and write logs). The console often creates ecsTaskExecutionRole for you the first time you make a task definition. To make it yourself:

1. IAM, Roles, Create role.
2. Trusted entity type: AWS service. Use case: Elastic Container Service, then Elastic Container Service Task. Click Next.
3. Tick AmazonECSTaskExecutionRolePolicy, click Next.
4. Role name: ecsTaskExecutionRole, Create role.

**1.2 Task role** (your app uses it inside the container). Repeat the steps with the same trusted entity, attach no policy for now, and name it myapp-task-role. Step 9 adds what ECS Exec needs; later you add what your app needs, such as reading one S3 bucket.

Keep the two apart: the execution role is for ECS, the task role is for your code. Never put access keys in the image or in environment variables.

### Step 2. Security group for the tasks

1. EC2, Security Groups, Create security group.
2. Name: ecs-task-sg. Description: myapp tasks. VPC: lab-vpc.
3. Inbound rule: Custom TCP, port 3000, Source: alb-sg (pick the security group, not an IP range).
4. Leave outbound as All traffic (tasks need it for ECR, CloudWatch and your database). Create security group.

Each Fargate task gets its own network card and private IP in your subnet (awsvpc mode), so security groups apply to each task, just like an EC2 instance.

### Step 3. Create the ECS cluster

1. Open Elastic Container Service in ap-south-1, Clusters, Create cluster.
2. Cluster name: lab-ecs.
3. Infrastructure: Fargate only (AWS Fargate (serverless)).
4. Monitoring: leave Container Insights off for the lab (it is charged), or turn it on to see per-task CPU and memory graphs.
5. Create.

Or with the CLI:

```bash
aws ecs create-cluster --cluster-name lab-ecs --region ap-south-1
```

### Step 4. Create the task definition

1. ECS, Task definitions, Create new task definition (not the JSON option).
2. Task definition family: myapp-task.
3. Launch type: AWS Fargate. Operating system/Architecture: Linux/X86_64 (use Linux/ARM64 only if you built the image for arm64).
4. Task size: CPU .25 vCPU, Memory .5 GB. That is enough for the sample app.
5. Task role: myapp-task-role. Task execution role: ecsTaskExecutionRole.
6. Container 1: Name myapp. Image URI: 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.0. Essential container: Yes.
7. Port mappings: Container port 3000, Protocol TCP, Port name myapp-3000, App protocol HTTP.
8. Environment variables: add PORT = 3000. For secrets, use ValueFrom with a Secrets Manager or Parameter Store ARN instead of a plain value (the execution role then also needs permission to read it).
9. Log collection: tick Use log collection, Amazon CloudWatch. The console fills in awslogs-group /ecs/myapp-task and creates it.
10. HealthCheck (optional): Command CMD-SHELL, wget -qO- http://localhost:3000/health || exit 1, Interval 30.
11. Create.

The same task definition as JSON, which you can paste with Create new task definition with JSON, or save as myapp-task.json and register with the CLI:

```json
{
  "family": "myapp-task",
  "requiresCompatibilities": ["FARGATE"],
  "networkMode": "awsvpc",
  "cpu": "256",
  "memory": "512",
  "runtimePlatform": { "cpuArchitecture": "X86_64", "operatingSystemFamily": "LINUX" },
  "executionRoleArn": "arn:aws:iam::123456789012:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::123456789012:role/myapp-task-role",
  "containerDefinitions": [
    {
      "name": "myapp",
      "image": "123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.0",
      "essential": true,
      "portMappings": [{ "containerPort": 3000, "protocol": "tcp", "name": "myapp-3000", "appProtocol": "http" }],
      "environment": [{ "name": "PORT", "value": "3000" }],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/myapp-task",
          "awslogs-region": "ap-south-1",
          "awslogs-stream-prefix": "ecs",
          "awslogs-create-group": "true"
        }
      }
    }
  ]
}
```

Then run:

```bash
aws ecs register-task-definition --cli-input-json file://myapp-task.json --region ap-south-1
```

With awslogs-create-group, the execution role also needs logs:CreateLogGroup. If the first task fails with a log group error, create /ecs/myapp-task in CloudWatch, Log groups first, or remove that option.

### Step 5. Target group for the tasks

Fargate tasks are registered by IP address, so they need their own target group with target type IP. web-tg (instances) stays as it is.

1. EC2, Target groups, Create target group.
2. Target type: IP addresses. Name: ecs-tg. Protocol HTTP, Port 3000. VPC: lab-vpc.
3. Health check path: /health. Under Advanced, set Healthy threshold 2 and Interval 15 seconds so tasks become healthy faster.
4. Next. Do not register any IPs (the ECS service does that). Create target group.
5. Open ecs-tg, Attributes, Edit: set Deregistration delay to 30 seconds so deploys finish faster in the lab.

### Step 6. Create the service behind lab-alb

1. ECS, Clusters, lab-ecs, Services tab, Create.
2. Compute options: Capacity provider strategy, FARGATE, weight 1. (FARGATE_SPOT is cheaper but tasks can be stopped with two minutes' notice; fine for tests, not for your only copy.)
3. Task definition family: myapp-task, Revision: latest. Service name: myapp-svc. Desired tasks: 2.
4. Deployment options: Rolling update, Min running tasks 100%, Max running tasks 200%. Tick Use the Amazon ECS deployment circuit breaker and Rollback on failures.
5. Networking: VPC lab-vpc. Subnets: only private-subnet-1a and private-subnet-1b. Security group: use existing, ecs-task-sg (remove the default one). Public IP: off.
6. Load balancing: Application Load Balancer, Use an existing load balancer, lab-alb. Container to load balance: myapp 3000:3000. Listener: use existing, HTTP:80. Target group: use existing, ecs-tg. Health check grace period: 30 seconds.
7. Create. ECS starts two tasks, one in each subnet.

Now send traffic to the tasks. EC2, Load Balancers, lab-alb, Listeners and rules, HTTP:80, then either:

- **Switch everything:** edit the Default rule to Forward to ecs-tg.
- **Compare old and new side by side:** edit the Default rule to forward to web-tg and ecs-tg with weights 50 and 50. Each refresh then goes to an EC2 server or a Fargate task.
- **Keep both on separate paths:** Add rule, Path is /ecs\*, Forward to ecs-tg. The sample app answers on any path.

### Step 7. Check that it works

1. ECS, lab-ecs, myapp-svc, Tasks tab: two tasks in Running, each with a private IP in 10.0.2.x or 10.0.4.x.
2. EC2, Target groups, ecs-tg, Targets: the same two IPs on port 3000, both healthy.
3. Open the DNS name of lab-alb (or your domain from the Route 53 guide). Refresh a few times: the container ID in "Hello from container" changes between the two tasks.

```bash
aws ecs describe-services --cluster lab-ecs --services myapp-svc --region ap-south-1 \
  --query "services[0].{desired:desiredCount,running:runningCount,events:events[0:3].message}"
aws ecs list-tasks --cluster lab-ecs --service-name myapp-svc --region ap-south-1
```

The service Events tab (or the events list above) is the first place to look when tasks keep stopping.

### Step 8. Read the logs in CloudWatch

Everything the container prints goes to the log group /ecs/myapp-task, one stream per task.

```bash
aws logs tail /ecs/myapp-task --follow --region ap-south-1
```

In the console: CloudWatch, Log groups, /ecs/myapp-task, or in ECS open a task and its Logs tab. Set a retention so logs do not pile up: select the log group, Actions, Edit retention setting, 1 week. Your CloudWatch guide covers metric filters and alarms on these logs.

### Step 9. Open a shell inside a task with ECS Exec

Fargate has no server to SSH into. ECS Exec opens a shell in the container through the same Session Manager channel you already use.

**9.1** Give myapp-task-role this inline policy (IAM, Roles, myapp-task-role, Add permissions, Create inline policy, JSON), named ecs-exec:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ssmmessages:CreateControlChannel",
        "ssmmessages:CreateDataChannel",
        "ssmmessages:OpenControlChannel",
        "ssmmessages:OpenDataChannel"
      ],
      "Resource": "*"
    }
  ]
}
```

**9.2** Turn it on for the service and start fresh tasks (old tasks do not get it):

```bash
aws ecs update-service --cluster lab-ecs --service myapp-svc \
  --enable-execute-command --force-new-deployment --region ap-south-1
```

**9.3** When the new tasks are running, take a task ID from list-tasks (the part after the last slash) and open a shell:

```bash
aws ecs execute-command --cluster lab-ecs --task TASK_ID \
  --container myapp --interactive --command "/bin/sh" --region ap-south-1
```

Inside, try wget -qO- localhost:3000/health and env, then exit. Anyone who can run execute-command gets a shell in production containers, so give that IAM permission only to admins.

### Step 10. Auto scaling

1. ECS, lab-ecs, myapp-svc, Update service (or the Service auto scaling tab, depending on your console).
2. Service auto scaling: tick Use service auto scaling. Minimum 2, Maximum 4.
3. Scaling policy type: Target tracking. Policy name: cpu60. Metric: ECSServiceAverageCPUUtilization. Target value: 60. Scale-out cooldown 60, scale-in cooldown 300.
4. Optional second policy: ALBRequestCountPerTarget with target 500, which scales on traffic instead of CPU.
5. Update.

The same with the CLI:

```bash
aws application-autoscaling register-scalable-target --region ap-south-1 \
  --service-namespace ecs --resource-id service/lab-ecs/myapp-svc \
  --scalable-dimension ecs:service:DesiredCount --min-capacity 2 --max-capacity 4
```

```bash
aws application-autoscaling put-scaling-policy --region ap-south-1 \
  --service-namespace ecs --resource-id service/lab-ecs/myapp-svc \
  --scalable-dimension ecs:service:DesiredCount --policy-name cpu60 \
  --policy-type TargetTrackingScaling \
  --target-tracking-scaling-policy-configuration '{"TargetValue":60,"PredefinedMetricSpecification":{"PredefinedMetricType":"ECSServiceAverageCPUUtilization"},"ScaleOutCooldown":60,"ScaleInCooldown":300}'
```

Target tracking creates its own CloudWatch alarms; do not edit or delete them by hand.

### Step 11. Roll out a new version

1. Build and push myapp:1.1 as in the Docker guide, Step 10 (the repository is immutable, so every version needs a new tag).
2. ECS, Task definitions, myapp-task, select the latest revision, Create new revision. Change the image to 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.1. Create. This makes revision 2.
3. lab-ecs, myapp-svc, Update service, Revision: 2, Update.
4. Watch the Deployments tab: ECS starts two new tasks (max 200%), waits until ecs-tg shows them healthy, then drains and stops the old ones (min 100%), so the site never goes down.

```bash
aws ecs update-service --cluster lab-ecs --service myapp-svc \
  --task-definition myapp-task:2 --region ap-south-1
aws ecs wait services-stable --cluster lab-ecs --services myapp-svc --region ap-south-1
```

**If the new version fails** (crashes, or never passes /health), the circuit breaker stops the deploy and rolls back to the last working revision on its own. To roll back by hand later, update the service to the previous revision, for example myapp-task:1.

**Blue/green:** ECS also has a built-in blue/green deployment strategy (Deployment options, Deployment strategy: Blue/green). It starts a full new set of tasks on a second target group, switches the listener over, keeps the old set for a bake time and switches back if alarms fire. It needs a second target group and listener rule; try it after rolling updates feel familiar.

### Step 12. EC2 launch type and other options

Fargate fits the lab. Use EC2 capacity when you need GPUs, very large tasks, or a lower price for steady load you have measured.

1. When creating a cluster, choose Fargate and Self-managed instances (or Amazon EC2 instances). ECS creates an Auto Scaling group with the ECS-optimized Amazon Linux 2023 AMI and a capacity provider. Pick the private subnets, instance type t3.small or larger, Desired 2.
2. The instances need the ecsInstanceRole role (AmazonEC2ContainerServiceforEC2Role) and AmazonSSMManagedInstanceCore if you want Session Manager.
3. Turn on Managed scaling on the capacity provider, so ECS adds instances when tasks do not fit.
4. In the task definition choose Amazon EC2 instances as the launch type. Keep awsvpc network mode (one IP per task, works with ecs-task-sg and target type IP), or use bridge mode with host port 0 for dynamic ports and a target group of type Instance.
5. You now patch the AMI yourself: replace instances when AWS publishes a new ECS-optimized AMI.

**ECS Express Mode** (in the console as Express mode) creates a service, load balancer, HTTPS, auto scaling and logs from just an image and a few settings. It is a fast way to ship a web app, but doing the steps by hand once, as above, is how you learn what it builds.

## Part B: Amazon EKS

You will create a Kubernetes cluster called lab-eks in the private subnets of lab-vpc, deploy myapp, put an ALB in front of it with the AWS Load Balancer Controller, give pods IAM roles, and add autoscaling, monitoring and upgrades.

### Step 13. Choose how the nodes are run

| Option | You manage | Good for |
| --- | --- | --- |
| Managed node groups (this guide) | Instance type, scaling numbers, upgrades started by you | Learning, steady workloads, full control |
| Fargate profiles | Nothing per node; one pod per tiny VM | Small or spiky apps; no DaemonSets, no EBS volumes, no Pod Identity |
| EKS Auto Mode | Almost nothing: AWS runs nodes (Karpenter built in), load balancing, storage and networking add-ons | Teams who want Kubernetes without running the platform; extra fee per node |
| Karpenter on your own (Step 23) | Karpenter install and its NodePools | Fast, cost-aware node scaling with spot and many instance types |

This guide uses a managed node group so you see each moving part, then shows Fargate and Karpenter. After that, creating a second cluster with Auto Mode (eksctl create cluster --name NAME --enable-auto-mode) shows how much it does for you.

### Step 14. Install the tools on your laptop

You need the AWS CLI (already set up), kubectl, eksctl and Helm. On Linux (x86_64):

```bash
# kubectl: keep it within one minor version of the cluster (1.36 here)
curl -LO "https://dl.k8s.io/release/v1.36.0/bin/linux/amd64/kubectl"
sudo install -m 0755 kubectl /usr/local/bin/kubectl && rm kubectl
```

```bash
# eksctl
curl -sLO "https://github.com/eksctl-io/eksctl/releases/latest/download/eksctl_Linux_amd64.tar.gz"
tar -xzf eksctl_Linux_amd64.tar.gz -C /tmp && sudo mv /tmp/eksctl /usr/local/bin && rm eksctl_Linux_amd64.tar.gz
```

```bash
# Helm (Ubuntu)
sudo snap install helm --classic
```

```bash
kubectl version --client && eksctl version && helm version
```

On a Mac with Homebrew: brew install kubectl eksctl helm. On Windows, use the installers on each project's site, or work from WSL with the Linux commands.

### Step 15. Tag the subnets

The AWS Load Balancer Controller finds subnets by tags. Add them in VPC, Subnets, select the subnet, Tags, Manage tags, Add new tag:

| Subnets | Key | Value |
| --- | --- | --- |
| public-subnet-1a, public-subnet-1b | kubernetes.io/role/elb | 1 |
| private-subnet-1a, private-subnet-1b | kubernetes.io/role/internal-elb | 1 |
| private-subnet-1a, private-subnet-1b (only if you use Karpenter, Step 23) | karpenter.sh/discovery | lab-eks |

Then note the IDs: VPC, Subnets, copy the Subnet ID of each of the four subnets, and the VPC ID of lab-vpc. Public subnets also need Enable auto-assign public IPv4 address only if you ever put nodes there; this guide keeps nodes private.

### Step 16. Create the cluster with eksctl

Check which Kubernetes versions EKS offers today and use one in standard support (on December 15, 2026 those were 1.35, 1.36 and 1.37):

```bash
aws eks describe-cluster-versions --region ap-south-1 --query "clusterVersions[].{v:clusterVersion,status:status}" --output table
```

Save this as lab-eks.yaml, with your own VPC and subnet IDs:

```yaml
apiVersion: eksctl.io/v1alpha5
kind: ClusterConfig
metadata:
  name: lab-eks
  region: ap-south-1
  version: "1.36"
vpc:
  id: vpc-0aaaaaaaaaaaaaaaa
  subnets:
    private:
      ap-south-1a: { id: subnet-0private1aaaaaaaa }
      ap-south-1b: { id: subnet-0private1bbbbbbbb }
    public:
      ap-south-1a: { id: subnet-0public1aaaaaaaaa }
      ap-south-1b: { id: subnet-0public1bbbbbbbbb }
iam:
  withOIDC: true
addons:
  - name: vpc-cni
  - name: coredns
  - name: kube-proxy
  - name: eks-pod-identity-agent
managedNodeGroups:
  - name: ng-1
    instanceType: t3.medium
    minSize: 2
    desiredCapacity: 2
    maxSize: 3
    volumeSize: 20
    privateNetworking: true
    labels: { role: general }
eksctl create cluster -f lab-eks.yaml
```

This takes about 15 to 20 minutes. eksctl creates CloudFormation stacks for the control plane and the node group, the IAM roles, the add-ons, and writes the cluster into ~/.kube/config. privateNetworking: true keeps the nodes in the private subnets with no public IPs; they reach the internet through lab-nat.

Why t3.medium: each node can hold only a limited number of pods, set by how many IP addresses its network cards get (a t3.medium holds a small number, roughly 17; see the [EKS max pods list](https://github.com/awslabs/amazon-eks-ami/blob/main/templates/shared/runtime/eni-max-pods.txt)). t3.micro nodes fill up with system pods alone.

### Step 17. Connect with kubectl and give access to others

```bash
aws eks update-kubeconfig --region ap-south-1 --name lab-eks # only if you use another machine
kubectl get nodes -o wide
kubectl get pods -A
```

You should see two nodes in Ready with 10.0.2.x and 10.0.4.x addresses, and coredns, aws-node, kube-proxy and eks-pod-identity-agent pods running.

**Who can use the cluster:** the IAM identity that created it (bayazid-admin) is cluster admin. Other IAM users or roles get access through access entries:

1. EKS, Clusters, lab-eks, Access tab, Create access entry.
2. IAM principal ARN: the user or role. Type: Standard. Next.
3. Access policy: AmazonEKSViewPolicy for read only, AmazonEKSEditPolicy for deploy rights in namespaces, or AmazonEKSClusterAdminPolicy for full admin. Access scope: Cluster, or Kubernetes namespace with a namespace name. Create.

```bash
aws eks create-access-entry --cluster-name lab-eks --region ap-south-1 \
  --principal-arn arn:aws:iam::123456789012:user/other-user
aws eks associate-access-policy --cluster-name lab-eks --region ap-south-1 \
  --principal-arn arn:aws:iam::123456789012:user/other-user \
  --policy-arn arn:aws:eks::aws:cluster-access-policy/AmazonEKSViewPolicy \
  --access-scope type=namespace,namespaces=myapp
```

If the console shows "Your current IAM principal doesn't have access to Kubernetes objects", the identity you are signed in to the console with has no access entry. Add one for it the same way.

### Step 18. Deploy myapp from ECR

eksctl gives the node role AmazonEC2ContainerRegistryReadOnly, so nodes can pull from your ECR with no extra setup. Save as myapp-eks.yaml:

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: myapp
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp
  namespace: myapp
spec:
  replicas: 2
  selector:
    matchLabels: { app: myapp }
  template:
    metadata:
      labels: { app: myapp }
    spec:
      topologySpreadConstraints:
        - maxSkew: 1
          topologyKey: topology.kubernetes.io/zone
          whenUnsatisfiable: ScheduleAnyway
          labelSelector:
            matchLabels: { app: myapp }
      containers:
        - name: myapp
          image: 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.0
          ports:
            - containerPort: 3000
          env:
            - name: PORT
              value: "3000"
          resources:
            requests: { cpu: 100m, memory: 128Mi }
            limits: { memory: 256Mi }
          readinessProbe:
            httpGet: { path: /health, port: 3000 }
            periodSeconds: 5
          livenessProbe:
            httpGet: { path: /health, port: 3000 }
            periodSeconds: 15
---
apiVersion: v1
kind: Service
metadata:
  name: myapp
  namespace: myapp
spec:
  selector: { app: myapp }
  ports:
    - port: 80
      targetPort: 3000
```

Then run:

```bash
kubectl apply -f myapp-eks.yaml
kubectl -n myapp get pods -o wide
kubectl -n myapp port-forward svc/myapp 8080:80
```

With port-forward running, open http://localhost:8080 on your laptop. Stop it with Ctrl+C. The topology spread rule places the two pods in different Availability Zones.

### Step 19. Install the AWS Load Balancer Controller

The controller watches Ingress, Gateway and LoadBalancer Service objects and creates ALBs and NLBs for them. It needs an IAM role, which you give it with EKS Pod Identity. The version below (v3.6.3) is the one the EKS user guide named when I checked on December 15, 2026; use the newest release from the controller's GitHub releases page if it has moved on.

```bash
curl -o iam_policy.json https://raw.githubusercontent.com/kubernetes-sigs/aws-load-balancer-controller/v3.6.3/docs/install/iam_policy.json
```

```bash
aws iam create-policy --policy-name AWSLoadBalancerControllerIAMPolicy \
  --policy-document file://iam_policy.json
```

```bash
eksctl create podidentityassociation --cluster lab-eks --region ap-south-1 \
  --namespace kube-system --service-account-name aws-load-balancer-controller \
  --role-name AmazonEKSLoadBalancerControllerRole \
  --permission-policy-arns arn:aws:iam::123456789012:policy/AWSLoadBalancerControllerIAMPolicy \
  --create-service-account
```

```bash
helm repo add eks https://aws.github.io/eks-charts
helm repo update eks
helm install aws-load-balancer-controller eks/aws-load-balancer-controller \
  -n kube-system --version 3.6.3 \
  --set clusterName=lab-eks \
  --set serviceAccount.create=false \
  --set serviceAccount.name=aws-load-balancer-controller \
  --set region=ap-south-1 \
  --set vpcId=vpc-0aaaaaaaaaaaaaaaa
```

```bash
kubectl -n kube-system get deployment aws-load-balancer-controller
```

READY 2/2 means it is running. If not, read its logs: kubectl -n kube-system logs deploy/aws-load-balancer-controller.

### Step 20. Expose myapp with an Ingress (ALB)

Save as myapp-ingress.yaml and apply it. The controller creates a new internet-facing ALB in the two public subnets and registers the pod IPs directly (target type ip).

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: myapp
  namespace: myapp
  annotations:
    alb.ingress.kubernetes.io/scheme: internet-facing
    alb.ingress.kubernetes.io/target-type: ip
    alb.ingress.kubernetes.io/healthcheck-path: /health
    alb.ingress.kubernetes.io/group.name: lab
spec:
  ingressClassName: alb
  rules:
    - http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: myapp
                port:
                  number: 80
```

Then run:

```bash
kubectl apply -f myapp-ingress.yaml
kubectl -n myapp get ingress myapp -w
```

After a minute or two the ADDRESS column shows a DNS name like k8s-lab-xxxx.ap-south-1.elb.amazonaws.com. Open it in the browser (DNS can take a few more minutes).

- **HTTPS:** add alb.ingress.kubernetes.io/certificate-arn with your ACM certificate ARN in ap-south-1 and alb.ingress.kubernetes.io/listen-ports: '\[{"HTTP": 80}, {"HTTPS": 443}\]' plus alb.ingress.kubernetes.io/ssl-redirect: '443' (SSL guide for the certificate).
- **Domain:** point a Route 53 alias record at the Ingress ALB, as in the Route 53 guide, or install ExternalDNS later to do it from Kubernetes.
- **One ALB for many apps:** every Ingress with the same group.name shares one ALB, which saves an hourly ALB charge per app.
- **Security:** the controller creates and manages the ALB's security groups and opens the node security group to it. Do not edit them by hand; change the Ingress instead.

**Gateway API instead of Ingress.** Kubernetes now recommends the Gateway API for new work, and the controller supports it (v2.13 and later). Install the standard Gateway API CRDs and turn on the controller's Gateway support as described in the controller's Gateway API guide for your version, then use a GatewayClass with controllerName gateway.k8s.aws/alb, a Gateway, and an HTTPRoute pointing at the myapp Service. The routing ideas are the same as the Ingress above; learn Ingress first, then move one app to Gateway API.

### Step 21. Give pods an IAM role with EKS Pod Identity

Example: myapp needs to read S3. Never put access keys in a Secret; give the pod's service account a role instead.

```bash
eksctl create podidentityassociation --cluster lab-eks --region ap-south-1 \
  --namespace myapp --service-account-name myapp-sa \
  --role-name myapp-pod-role \
  --permission-policy-arns arn:aws:iam::aws:policy/AmazonS3ReadOnlyAccess \
  --create-service-account
```

Then add serviceAccountName: myapp-sa under the pod spec in myapp-eks.yaml (same level as containers) and apply again. The AWS SDKs inside the pod pick up the role on their own. Test with a throwaway pod:

```bash
kubectl -n myapp run awscli --rm -it --restart=Never \
  --image=public.ecr.aws/aws-cli/aws-cli \
  --overrides='{"spec":{"serviceAccountName":"myapp-sa"}}' \
  -- sts get-caller-identity
```

The output shows the assumed role myapp-pod-role. For real apps, write your own policy that allows only the one bucket or secret the app needs.

|  | EKS Pod Identity | IRSA (IAM roles for service accounts) |
| --- | --- | --- |
| Setup | Pod Identity Agent add-on and an association | OIDC provider and a trust policy per cluster |
| Reuse a role in other clusters | Yes, no trust policy change | Edit the trust policy for each cluster |
| Works on Fargate | No | Yes |
| Use it for | Pods on nodes (default choice) | Fargate pods and older tools that only know IRSA |

### Step 22. Run pods on Fargate (optional)

```bash
eksctl create fargateprofile --cluster lab-eks --region ap-south-1 \
  --name fp-serverless --namespace serverless
```

Any pod you create in the serverless namespace now runs on Fargate, each on its own small VM, in the private subnets. Limits to know: no DaemonSets, no EBS volumes (EFS works), no Pod Identity (use IRSA, with eksctl create iamserviceaccount), and Ingress must use target-type ip. A Fargate pod's size is rounded up from its resource requests, so always set requests.

### Step 23. Autoscaling: pods and nodes

**23.1 Pods (Horizontal Pod Autoscaler).** HPA needs metrics-server. Install it as an EKS add-on (EKS console, lab-eks, Add-ons, Get more add-ons, metrics-server) or with Helm, then:

```bash
kubectl top nodes
kubectl -n myapp autoscale deployment myapp --cpu-percent=60 --min=2 --max=6
kubectl -n myapp get hpa -w
```

**23.2 Nodes (Karpenter).** When pods do not fit on ng-1, Karpenter launches a right-sized EC2 instance for them in seconds and removes nodes that are empty or underused. Install it by following Getting Started with Karpenter on karpenter.sh for an existing cluster (it creates the node IAM role, an SQS queue for spot interruptions, a Pod Identity association and the Helm release). Use the Karpenter and Kubernetes versions that guide shows. Then give it a NodePool and an EC2NodeClass that fit the lab:

```yaml
apiVersion: karpenter.sh/v1
kind: NodePool
metadata:
  name: default
spec:
  template:
    spec:
      requirements:
        - key: kubernetes.io/arch
          operator: In
          values: ["amd64"]
        - key: karpenter.sh/capacity-type
          operator: In
          values: ["spot", "on-demand"]
        - key: karpenter.k8s.aws/instance-category
          operator: In
          values: ["t", "c", "m"]
        - key: karpenter.k8s.aws/instance-size
          operator: In
          values: ["medium", "large"]
      nodeClassRef:
        group: karpenter.k8s.aws
        kind: EC2NodeClass
        name: default
      expireAfter: 720h
  limits:
    cpu: 8
  disruption:
    consolidationPolicy: WhenEmptyOrUnderutilized
    consolidateAfter: 1m
---
apiVersion: karpenter.k8s.aws/v1
kind: EC2NodeClass
metadata:
  name: default
spec:
  role: KarpenterNodeRole-lab-eks
  amiSelectorTerms:
    - alias: al2023@latest
  subnetSelectorTerms:
    - tags:
        karpenter.sh/discovery: lab-eks
  securityGroupSelectorTerms:
    - tags:
        karpenter.sh/discovery: lab-eks
```

The limits.cpu: 8 line caps how much Karpenter can launch, which protects your bill. The subnets need the karpenter.sh/discovery tag from Step 15, and the cluster security group needs the same tag (EC2, Security Groups, the group named eks-cluster-sg-lab-eks-..., Tags). Pin al2023@latest to a specific AMI version in production so nodes do not change without you. Test it: kubectl -n myapp scale deployment myapp --replicas=20, watch kubectl get nodes -w, then scale back to 2 and watch Karpenter remove the extra node.

Cluster Autoscaler is the older alternative that grows and shrinks node groups; EKS Auto Mode has Karpenter built in.

### Step 24. Observability

- **Day to day:** kubectl get events -A --sort-by=.lastTimestamp, kubectl -n myapp logs deploy/myapp -f, kubectl describe pod NAME, kubectl top pods -A.
- **Container Insights:** add the Amazon CloudWatch Observability add-on (EKS console, lab-eks, Add-ons, Get more add-ons). It installs the CloudWatch agent and Fluent Bit, sends pod logs to CloudWatch Logs and gives CPU, memory and restart dashboards. Give its service account CloudWatchAgentServerPolicy (the console offers a Pod Identity role while adding it). It is charged per GB of logs and metrics, so turn it off after practice.
- **Control plane logs:** turn on API and audit logs when you need to see who changed what:

```bash
eksctl utils update-cluster-logging --cluster lab-eks --region ap-south-1 \
  --enable-types api,audit,authenticator --approve
```

They go to the log group /aws/eks/lab-eks/cluster. Audit logs grow fast; set a short retention.

### Step 25. Upgrades

EKS supports a Kubernetes version for 14 months of standard support, then 12 months of extended support at a higher hourly price, then upgrades the control plane on its own. Plan an upgrade at least twice a year, one minor version at a time.

1. EKS, lab-eks, Upgrade insights tab: fix every item marked as an error (removed APIs, old add-on versions).
2. Upgrade the control plane: eksctl upgrade cluster --name lab-eks --region ap-south-1 --version 1.37 --approve (about 10 minutes, the API stays up). EKS now lets you roll an in-place upgrade back to the previous minor version within 7 days.
3. Upgrade the add-ons: eksctl update addon --cluster lab-eks --region ap-south-1 --name vpc-cni (repeat for coredns, kube-proxy, eks-pod-identity-agent, metrics-server).
4. Upgrade the nodes: eksctl upgrade nodegroup --cluster lab-eks --region ap-south-1 --name ng-1 --kubernetes-version 1.37. EKS starts new nodes, drains the old ones (respecting PodDisruptionBudgets) and removes them. Karpenter replaces its own nodes when the AMI alias picks up a new version.
5. Upgrade the Helm charts that depend on the version (load balancer controller, Karpenter) to releases that support it.
6. Update kubectl on your laptop to match.

Give each Deployment a PodDisruptionBudget (for example minAvailable: 1) so node upgrades never take all copies of an app down at once.

## Part C: Clean-up, troubleshooting and reference

### 26. Clean-up

**EKS first** (it costs the most). Order matters: delete what makes AWS resources before you delete the cluster, or load balancers and EBS volumes are left behind and keep billing.

```bash
kubectl delete ingress --all -A # the controller deletes the ALB
kubectl delete svc -A --field-selector spec.type=LoadBalancer
kubectl delete nodepool --all # only if you installed Karpenter; it removes its nodes
kubectl -n myapp delete pvc --all # if you created volumes
# wait until EC2, Load Balancers shows no k8s-... load balancer
```

```bash
helm uninstall aws-load-balancer-controller -n kube-system
eksctl delete cluster --name lab-eks --region ap-south-1 --wait
```

1. If you installed Karpenter: delete its CloudFormation stack (Karpenter-lab-eks) and check EC2, Instances for any node left with a karpenter.sh tag.
2. IAM, Policies: delete AWSLoadBalancerControllerIAMPolicy. IAM, Roles: delete AmazonEKSLoadBalancerControllerRole and myapp-pod-role if eksctl left them.
3. CloudWatch, Log groups: delete /aws/eks/lab-eks/cluster and any /aws/containerinsights/lab-eks/... groups.
4. EC2, Volumes: delete any Available volume with a kubernetes.io tag.
5. CloudFormation: check no eksctl-lab-eks-... stack is left in DELETE_FAILED. If one is, read its Events tab, delete what blocks it, and delete the stack again.

**Then ECS:**

1. lab-alb, Listeners, HTTP:80: set the Default rule back to Forward to web-tg and delete any /ecs\* rule.
2. ECS, lab-ecs, myapp-svc, Delete service (tick Force delete). This also removes its auto scaling.
3. Task definitions, myapp-task, select all revisions, Actions, Deregister, then Delete.
4. Delete the cluster lab-ecs.
5. Delete the target group ecs-tg, the security group ecs-task-sg, the log group /ecs/myapp-task, and the roles myapp-task-role (and ecsTaskExecutionRole if nothing else uses it).

```bash
aws ecs update-service --cluster lab-ecs --service myapp-svc --desired-count 0 --region ap-south-1
aws ecs delete-service --cluster lab-ecs --service myapp-svc --force --region ap-south-1
aws ecs delete-cluster --cluster lab-ecs --region ap-south-1
```

Last, the lab's own hourly items: delete the NAT gateway and release its Elastic IP, and delete lab-alb if you are done with it, as in your other guides.

### 27. Troubleshooting

| What you see | Usual cause and fix |
| --- | --- |
| ECS task stops with CannotPullContainerError | No route to ECR: the task is in a private subnet without a NAT route, or Public IP is off in a public subnet. Check private-rt. Also check the image URI and tag, and that ecsTaskExecutionRole has AmazonECSTaskExecutionRolePolicy. |
| ResourceInitializationError: unable to pull secrets or registry auth | Same network problem, or the execution role cannot read the secret named in the task definition. |
| Task stops with Essential container exited | The app crashed. Read /ecs/myapp-task in CloudWatch. Common: missing environment variable, wrong port, app listens on 127.0.0.1 instead of 0.0.0.0. |
| Tasks keep starting and stopping, target unhealthy | /health does not return 200 on port 3000, or ecs-task-sg does not allow 3000 from alb-sg. Raise the health check grace period if the app starts slowly. |
| exec format error in the logs | Image architecture does not match the task (ARM image on X86_64). Rebuild with --platform linux/amd64 or change the task's CPU architecture. |
| Deployment stuck, circuit breaker rolled back | The new revision never became healthy. Read the service Events tab and the new tasks' Stopped reason. |
| ECS Exec: TargetNotConnectedException or execute command failed | Task role lacks the ssmmessages permissions, the task was started before enable-execute-command, or the Session Manager plugin is missing on your laptop. |
| eksctl create cluster fails on subnets | Subnets are in fewer than two Availability Zones, IDs are mixed up between public and private, or a private subnet has no NAT route. |
| kubectl: You must be logged in to the server (Unauthorized) | Your current IAM identity has no access entry, or kubeconfig points at another profile. Run aws sts get-caller-identity and aws eks update-kubeconfig again, or add an access entry. |
| Nodes NotReady, or node group creation fails | Nodes cannot reach the EKS API or ECR (NAT missing, or security group changed by hand). Check the node group's Health issues tab. |
| Pods Pending | Not enough CPU or memory, or the node's pod limit is reached. kubectl describe pod shows why. Add nodes, use a bigger instance type, or let Karpenter add capacity. |
| ImagePullBackOff | Wrong image name or tag, or the node role lacks ECR read access. kubectl describe pod shows the exact error. |
| Ingress has no ADDRESS | Controller not running or missing permissions (read its logs), subnets missing the kubernetes.io/role/elb tag, or ingressClassName is not alb. |
| ALB returns 502 or 503 | Pods not ready or the health check path is wrong. Check the target group the controller created (named k8s-...) and the readinessProbe. |
| Pod gets AccessDenied from AWS | Pod is not using the service account with the Pod Identity association, the Pod Identity Agent add-on is missing, or the pod started before the association (restart it). |
| eksctl delete cluster fails or hangs | A load balancer, ENI or security group created by Kubernetes is still in the VPC. Delete Ingress and LoadBalancer Services first, then retry. |

### 28. Related guides

- **Docker:** building myapp, pushing to ECR and ECR permissions.
- **Kubernetes basics:** pods, Deployments, Services, probes, ConfigMaps, Secrets and Helm, which all work the same on EKS.
- **Load balancer:** lab-alb, alb-sg, listener rules and target groups used in Part A.
- **SSL and Route 53:** certificates and domains for both the ECS and the EKS load balancers.
- **CloudWatch:** alarms and dashboards on the ECS and EKS logs and metrics.
- **Session Manager:** the plugin that ECS Exec uses.
- **CI/CD and Terraform:** building, pushing and deploying to ECS or EKS from a pipeline, and creating all of this as code.

### 29. Quick reference

```bash
# ECS
aws ecs list-services --cluster lab-ecs --region ap-south-1
aws ecs describe-services --cluster lab-ecs --services myapp-svc --region ap-south-1
aws ecs update-service --cluster lab-ecs --service myapp-svc --task-definition myapp-task:2 --region ap-south-1
aws ecs update-service --cluster lab-ecs --service myapp-svc --desired-count 3 --region ap-south-1
aws ecs execute-command --cluster lab-ecs --task TASK_ID --container myapp --interactive --command "/bin/sh"
aws logs tail /ecs/myapp-task --follow --region ap-south-1
# EKS
eksctl create cluster -f lab-eks.yaml
aws eks update-kubeconfig --region ap-south-1 --name lab-eks
kubectl get nodes -o wide
kubectl -n myapp get deploy,pods,svc,ingress
kubectl -n myapp set image deployment/myapp myapp=123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.1
kubectl -n myapp rollout status deployment/myapp
kubectl -n myapp rollout undo deployment/myapp
eksctl get podidentityassociation --cluster lab-eks --region ap-south-1
eksctl delete cluster --name lab-eks --region ap-south-1 --wait
```

Order to remember for ECS: roles, security group, cluster, task definition, target group, service behind the ALB, then logs, exec, scaling and deploys. For EKS: tools, subnet tags, eksctl cluster, kubectl access, deploy, load balancer controller and Ingress, pod roles, autoscaling, monitoring, upgrades. Delete the EKS cluster the same day.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Kubernetes basics](02-kubernetes-basics.md) · [Phase index](README.md) · [Next: CI/CD with GitHub Actions →](../06-cicd-gitops/01-github-actions.md)

<!-- /github-only -->
