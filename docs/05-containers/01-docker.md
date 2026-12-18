<!-- github-only -->

[Home](../../README.md) / [Phase 5: Containers](README.md) / Docker on AWS

[← Previous: Ansible on AWS](../04-iam-and-iac/03-ansible.md) · [Phase index](README.md) · [Next: Kubernetes basics →](02-kubernetes-basics.md)

<!-- /github-only -->

# Docker on AWS

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 1 of 3** in Phase 5: Containers\
> **Know first:** Linux commands and the three-tier app.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. What containers are](#1-what-containers-are)
  - [2. Before you start](#2-before-you-start)
- [Part A: Install Docker and learn the basics](#part-a-install-docker-and-learn-the-basics)
  - [Step 1. Install Docker on the EC2 server](#step-1-install-docker-on-the-ec2-server)
  - [Step 2. Run your first container and learn the core commands](#step-2-run-your-first-container-and-learn-the-core-commands)
- [Part B: Build your own images](#part-b-build-your-own-images)
  - [Step 3. Make a project folder and a .dockerignore](#step-3-make-a-project-folder-and-a-dockerignore)
  - [Step 4. Dockerfile for a static website on Nginx](#step-4-dockerfile-for-a-static-website-on-nginx)
  - [Step 5. Dockerfile for a Node.js web app](#step-5-dockerfile-for-a-nodejs-web-app)
  - [Step 6. Multi-stage builds for smaller images](#step-6-multi-stage-builds-for-smaller-images)
- [Part C: Data, networks and Docker Compose](#part-c-data-networks-and-docker-compose)
  - [Step 7. Keep data with volumes](#step-7-keep-data-with-volumes)
  - [Step 8. Let containers talk over a network](#step-8-let-containers-talk-over-a-network)
  - [Step 9. Run an app and a database together with Docker Compose](#step-9-run-an-app-and-a-database-together-with-docker-compose)
- [Part D: Store images in ECR and run them on the private server](#part-d-store-images-in-ecr-and-run-them-on-the-private-server)
  - [Step 10. Create an ECR repository and push your image](#step-10-create-an-ecr-repository-and-push-your-image)
  - [Step 11. Let the private server pull from ECR](#step-11-let-the-private-server-pull-from-ecr)
  - [Step 12. Run the container on app-private behind the load balancer](#step-12-run-the-container-on-app-private-behind-the-load-balancer)
  - [Step 13. Stop logs from filling the disk](#step-13-stop-logs-from-filling-the-disk)
- [Part E: Security, clean-up and troubleshooting](#part-e-security-clean-up-and-troubleshooting)
  - [14. Security tips](#14-security-tips)
  - [15. Clean-up](#15-clean-up)
  - [16. Troubleshooting](#16-troubleshooting)
  - [17. Related guides](#17-related-guides)
  - [18. Quick reference](#18-quick-reference)

<!-- /github-only -->

This guide takes you from installing Docker on an EC2 server to running your own app as a container on the private server, behind your Application Load Balancer, with the image stored in Amazon ECR. It uses the same names as the AWS lab in your study guide and your other guides, so you can follow it on the lab you already built.

- **Region:** ap-south-1 (Mumbai)
- **VPC:** lab-vpc, 10.0.0.0/16
- **Public server:** web-public in public-subnet-1a, security group public-web-sg
- **Private server:** app-private in private-subnet-1a, private IP 10.0.2.15 in the examples
- **Instance role on both servers:** EC2-SSM-Role
- **Load balancer (from the load balancer guide):** lab-alb with security group alb-sg, target group web-tg with health check path /health, targets in web-target-sg
- **AWS account ID in the examples:** 123456789012. Replace it with yours everywhere.

Commands are given for Ubuntu 24.04 and Amazon Linux 2023. Kubernetes, ECS and EKS have their own guides: [Kubernetes basics](02-kubernetes-basics.md) and [ECS and EKS](03-ecs-and-eks.md).

### 1. What containers are

A container is your app packed together with everything it needs to run (runtime, libraries, config) and run as an isolated process on a Linux server. The same image runs the same way on your laptop, on web-public and on app-private, so "it works on my machine" stops being a problem.

| Word | What it means |
| --- | --- |
| **Image** | A read-only package of your app and its files, built from a Dockerfile. Example: nginx:alpine or myapp:1.0. |
| **Container** | A running copy of an image. You can run many containers from one image. |
| **Dockerfile** | A text file with the steps to build an image. |
| **Tag** | The version label after the colon, such as 1.0 or latest. |
| **Registry** | A place that stores images: Docker Hub, or Amazon ECR in your AWS account. |
| **Volume** | Storage that lives outside the container, so data survives when the container is removed. |
| **Network** | A private network between containers, so they can reach each other by name. |
| **Docker Compose** | A tool that starts several containers together from one compose.yaml file. |

Containers vs virtual machines: an EC2 instance is a virtual machine with its own operating system. Containers share the server's Linux kernel, so they start in seconds and use far less memory. On AWS you usually run containers on EC2 (this guide), or on a managed service such as ECS or EKS.

### 2. Before you start

1. web-public and app-private are running, with EC2-SSM-Role attached.
2. app-private can reach the internet through the NAT gateway (needed to download Docker and images). Test with curl -I https://aws.amazon.com on the server.
3. You can connect to both servers with Session Manager or SSH (see the Session Manager guide).
4. For Part D: lab-alb and web-tg exist from the load balancer guide.
5. Pick an instance type with at least 1 GB of memory (t3.micro works for these examples; building large apps is easier on t3.small).

## Part A: Install Docker and learn the basics

### Step 1. Install Docker on the EC2 server

Do this on each server that will run containers. Start with web-public to practise, then repeat on app-private.

**Ubuntu 24.04:** Ubuntu's own packages are the simplest choice for the lab.

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2 docker-buildx
sudo systemctl enable --now docker
sudo usermod -aG docker ubuntu
```

For the newest Docker release, use Docker's own apt repository instead, as described on docs.docker.com under Install Docker Engine on Ubuntu.

**Amazon Linux 2023:**

```bash
sudo dnf install -y docker
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user
```

Amazon Linux 2023 does not ship the Compose plugin, so add it by hand (use docker-compose-linux-aarch64 on Graviton t4g servers):

```bash
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
```

**Use Docker without sudo.** Adding your user to the docker group takes effect at your next login. Log out and back in, or run newgrp docker. In a Session Manager shell you are ssm-user, so either run Docker with sudo there or add that user too: sudo usermod -aG docker ssm-user.

Membership of the docker group is the same as root access to the server, so add only users you trust.

**Check the install:**

```bash
docker version
docker compose version
docker run --rm hello-world
```

The last command downloads a tiny test image and prints "Hello from Docker!". If it does, Docker works.

### Step 2. Run your first container and learn the core commands

This walk-through runs Nginx in a container. If Nginx is already installed on the server itself (from the Nginx guide), stop it first with sudo systemctl stop nginx, or use -p 8080:80 and open port 8080 instead.

**1.** Start a container in the background (-d), name it web, and publish container port 80 on server port 80 (-p server:container):

```bash
docker run -d --name web -p 80:80 nginx:alpine
```

**2.** See running containers, then all containers including stopped ones:

```bash
docker ps
docker ps -a
```

**3.** Test it on the server, then from your laptop at http://\<PUBLIC_IP\> (port 80 must be open in public-web-sg):

```bash
curl -I http://localhost
```

**4.** Read its logs (add -f to follow them live, Ctrl+C to stop following):

```bash
docker logs web
docker logs -f --tail 50 web
```

**5.** Open a shell inside the running container, look around, and leave with exit:

```bash
docker exec -it web sh
cat /etc/nginx/conf.d/default.conf
exit
```

**6.** Stop, start and remove it:

```bash
docker stop web
docker start web
docker rm -f web
```

**7.** List and remove images:

```bash
docker images
docker rmi nginx:alpine
```

Core commands at a glance:

| Command | What it does |
| --- | --- |
| docker run -d --name NAME -p 80:3000 IMAGE | Create and start a container in the background |
| docker ps / docker ps -a | List running / all containers |
| docker logs -f NAME | Show and follow a container's output |
| docker exec -it NAME sh | Open a shell inside a running container (use bash if the image has it) |
| docker stop NAME / docker start NAME | Stop / start a container |
| docker restart NAME | Restart a container |
| docker rm NAME / docker rm -f NAME | Remove a stopped container / stop and remove one |
| docker images | List images on this server |
| docker pull IMAGE / docker rmi IMAGE | Download / delete an image |
| docker inspect NAME | Full details: IP, ports, mounts, environment |
| docker stats | Live CPU and memory use per container |

Useful options for docker run:

| Option | Meaning |
| --- | --- |
| -d | Run in the background |
| --name myapp | Give the container a fixed name |
| -p 80:3000 | Server port 80 goes to container port 3000 |
| -p 127.0.0.1:3000:3000 | Publish only on the server itself, not on the network |
| -e KEY=value / --env-file .env | Set environment variables |
| -v name:/path | Mount a volume (Step 7) |
| --restart unless-stopped | Start again after a crash or a server reboot |
| --rm | Delete the container when it exits (good for one-off commands) |
| --memory 512m --cpus 1 | Limit memory and CPU |

## Part B: Build your own images

### Step 3. Make a project folder and a .dockerignore

Every image is built from a folder (the build context). Docker sends the whole folder to the builder, so a .dockerignore file keeps out what the image does not need. This makes builds faster and keeps secrets out of the image.

```bash
mkdir -p ~/myapp && cd ~/myapp
nano .dockerignore
```

Content of .dockerignore:

```
node_modules
npm-debug.log
.next
dist
.git
.gitignore
.env
.env.*
*.pem
Dockerfile*
compose*.yaml
README.md
```

Never put .env files, .pem keys or AWS credentials into an image. Anyone who can pull the image can read them.

### Step 4. Dockerfile for a static website on Nginx

The smallest useful image: your HTML files on top of the official Nginx image.

```bash
mkdir -p ~/static-site && cd ~/static-site
echo '<h1>Hello from a Docker image</h1>' > index.html
nano Dockerfile
```

Content of Dockerfile:

```dockerfile
FROM nginx:alpine
COPY index.html /usr/share/nginx/html/index.html
EXPOSE 80
```

Build the image, run it and test it:

```bash
docker build -t static-site:1.0 .
docker run -d --name static -p 80:80 static-site:1.0
curl http://localhost
docker rm -f static
```

The dot at the end of docker build means "use this folder as the build context". -t names and tags the image.

### Step 5. Dockerfile for a Node.js web app

This sample app has no dependencies, answers on port 3000, and has a /health path for the load balancer's health check. Create it in ~/myapp (the folder from Step 3).

**5.1 package.json:**

```json
{
  "name": "myapp",
  "version": "1.0.0",
  "main": "server.js",
  "scripts": { "start": "node server.js" }
}
```

**5.2 server.js:**

```
const http = require("http");
const os = require("os");
const port = process.env.PORT || 3000;

http.createServer((req, res) => {
  if (req.url === "/health") {
    res.writeHead(200, { "Content-Type": "text/plain" });
    return res.end("ok\n");
  }
  res.writeHead(200, { "Content-Type": "text/html" });
  res.end("<h1>Hello from container " + os.hostname() + "</h1>\n");
}).listen(port, () => console.log("Listening on port " + port));
```

**5.3 Dockerfile:**

```dockerfile
FROM node:26-alpine
WORKDIR /app
ENV NODE_ENV=production

# Copy the package files first, so the dependency layer is cached
COPY package*.json ./
# RUN npm ci --omit=dev    <- use this when your app has dependencies and a package-lock.json

COPY --chown=node:node . .

# Run as the non-root user that the Node image already has
USER node
EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=3s --retries=3 CMD wget -qO- http://localhost:3000/health || exit 1
CMD ["node", "server.js"]
```

**5.4 Build and run:**

```bash
docker build -t myapp:1.0 .
docker run -d --name myapp -p 80:3000 --restart unless-stopped myapp:1.0
curl http://localhost/health
curl http://localhost
docker ps
```

After about 30 seconds docker ps shows the container as (healthy).

How the layers work: each line of a Dockerfile makes a layer, and Docker reuses unchanged layers on the next build. Copy the package files and install dependencies before copying the rest of the code, so a code change does not reinstall every dependency.

| Instruction | What it does |
| --- | --- |
| FROM | The base image to start from |
| WORKDIR | The folder inside the image where the next steps run |
| COPY | Copy files from the build context into the image |
| RUN | Run a command while building (install packages, build the app) |
| ENV | Set an environment variable for build and run time |
| USER | Which user the app runs as |
| EXPOSE | Documents the port the app listens on (it does not open it) |
| HEALTHCHECK | A command Docker runs to see if the app is healthy |
| CMD | The command that starts the app |

### Step 6. Multi-stage builds for smaller images

A multi-stage Dockerfile builds the app in one stage that has all the build tools, then copies only the finished output into a small final image. The build tools never reach production.

**6.1 Next.js app.** First set standalone output in next.config.js (or next.config.ts):

```
module.exports = {
  output: "standalone",
};
```

Then the Dockerfile:

```dockerfile
# Stage 1: install dependencies
FROM node:26-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

# Stage 2: build the app
FROM node:26-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

# Stage 3: small image that only runs the app
FROM node:26-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production PORT=3000 HOSTNAME=0.0.0.0
COPY --from=builder --chown=node:node /app/public ./public
COPY --from=builder --chown=node:node /app/.next/standalone ./
COPY --from=builder --chown=node:node /app/.next/static ./.next/static
USER node
EXPOSE 3000
CMD ["node", "server.js"]
```

If your project has no public folder, delete that COPY line, or the build fails.

**6.2 React or Vite app served by Nginx:**

```dockerfile
FROM node:26-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
```

For client-side routing (React Router), also copy in your own Nginx server block with a try_files rule that falls back to /index.html, as in the Nginx guide, Part A, Step 6.

Build both the same way (docker build -t name:tag .) and compare sizes with docker images. The final image holds only the built app, often a few times smaller than a single-stage build.

## Part C: Data, networks and Docker Compose

### Step 7. Keep data with volumes

A container's own files disappear when the container is removed. Put data that must survive (databases, uploads) in a volume.

| Type | Example | Use it for |
| --- | --- | --- |
| Named volume | -v db-data:/var/lib/mysql | Database files. Docker manages where they live. |
| Bind mount | -v /srv/uploads:/app/uploads | A folder on the server you want to see and back up yourself |
| Read-only bind mount | -v /srv/nginx.conf:/etc/nginx/nginx.conf:ro | Config files you edit on the server |

```bash
docker volume create db-data
docker volume ls
docker volume inspect db-data
docker volume rm db-data          # only when no container uses it; the data is gone
```

On EC2, named volumes live on the server's EBS disk under /var/lib/docker/volumes. Back them up with EBS snapshots, or use a managed database such as RDS for anything important.

### Step 8. Let containers talk over a network

Containers on the same user-defined network reach each other by container name. The default bridge network does not offer this, so always create your own.

```bash
docker network create appnet
docker run -d --name db --network appnet -e MYSQL_ROOT_PASSWORD=change-me mysql:8.4
docker run --rm -it --network appnet alpine ping -c 3 db
docker network ls
docker network inspect appnet
```

The database has no -p option, so it is reachable only from containers on appnet, not from the network outside. Remove the test with docker rm -f db and docker network rm appnet.

### Step 9. Run an app and a database together with Docker Compose

Compose describes several containers, their network and their volumes in one file, and starts them with one command. Inside ~/myapp create two files.

**9.1 .env** (values for both containers; keep it out of Git and out of the image):

```
MYSQL_ROOT_PASSWORD=change-me-root
MYSQL_DATABASE=myapp
MYSQL_USER=myapp
MYSQL_PASSWORD=change-me-app
DB_HOST=db
DB_PORT=3306
```

**9.2 compose.yaml:**

```yaml
services:
  app:
    build: .
    image: myapp:1.0
    ports:
      - "80:3000"
    env_file: .env
    depends_on:
      db:
        condition: service_healthy
    restart: unless-stopped

  db:
    image: mysql:8.4
    env_file: .env
    volumes:
      - db-data:/var/lib/mysql
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 10s
      timeout: 5s
      retries: 10
    restart: unless-stopped

volumes:
  db-data:
```

Compose creates a private network for the project, so the app reaches MySQL at the host name db on port 3306. The db service has no ports section, so MySQL is not exposed outside. For a Laravel app, the same values go into Laravel's own settings: DB_HOST=db, DB_PORT=3306, DB_DATABASE, DB_USERNAME and DB_PASSWORD.

**9.3 Run it:**

```bash
docker compose up -d --build      # build the app image and start both
docker compose ps                 # state and health of each service
docker compose logs -f app        # follow the app's logs
docker compose exec db mysql -u myapp -p myapp     # open MySQL (asks for MYSQL_PASSWORD)
docker compose restart app
docker compose down               # stop and remove the containers, keep the data
docker compose down -v            # also delete the volume: the database is gone
```

## Part D: Store images in ECR and run them on the private server

### Step 10. Create an ECR repository and push your image

Amazon ECR is AWS's private image registry. Your servers pull from it with their IAM role, so no passwords are stored on them.

**10.1 Create the repository in the console:**

1. Open **Elastic Container Registry** in ap-south-1, **Private registry**, **Repositories**, **Create repository**.
2. **Repository name:** myapp. **Image tag mutability:** Immutable (a tag such as 1.0 can never be overwritten).
3. Turn on **Scan on push** if your console shows it, or set up basic scanning under **Private registry**, **Features & Settings**, **Scanning**.
4. Click **Create**. Copy the URI, for example 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp.

Or with the AWS CLI:

```bash
aws ecr create-repository --repository-name myapp --region ap-south-1 \
  --image-tag-mutability IMMUTABLE \
  --image-scanning-configuration scanOnPush=true
```

**10.2 Where to push from.** Push from wherever you build the image: your laptop, or web-public. That machine needs the AWS CLI and permission to push. On your laptop, your IAM user (bayazid-admin) already has it if its group has AdministratorAccess. On a server, give its role the AmazonEC2ContainerRegistryPowerUser policy (IAM, Roles, EC2-SSM-Role, Add permissions, Attach policies), or build on your laptop instead.

The AWS CLI is already on Amazon Linux 2023. On Ubuntu install it with:

```bash
sudo snap install aws-cli --classic
```

Find your account ID:

```bash
aws sts get-caller-identity --query Account --output text
```

**10.3 Log in, tag and push** (replace 123456789012 with your account ID):

```bash
aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin 123456789012.dkr.ecr.ap-south-1.amazonaws.com

docker tag myapp:1.0 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.0
docker push 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.0
```

The login lasts 12 hours. Run the first command again after that, or whenever a push says "no basic auth credentials".

**Laptop with Apple Silicon (M1 to M4)?** Your images are built for ARM, and t3 servers are x86. Build for the server's platform:

```bash
docker build --platform linux/amd64 -t myapp:1.0 .
```

**10.4 Check it arrived:**

```bash
aws ecr describe-images --repository-name myapp --region ap-south-1
```

Or open the repository in the console, where the image tag and the scan results are shown.

**10.5 Delete old images automatically.** In the repository, **Lifecycle Policy**, **Create rule**: for example keep only the last 10 images. ECR charges a small monthly fee per GB stored, so this keeps the bill down.

### Step 11. Let the private server pull from ECR

1. **IAM**, **Roles**, **EC2-SSM-Role**, **Add permissions**, **Attach policies**, tick **AmazonEC2ContainerRegistryReadOnly**, **Add permissions**. The servers can now pull but not push.
2. Connect to app-private with Session Manager and install Docker as in Step 1. The downloads go out through the NAT gateway.
3. Install the AWS CLI if the server is Ubuntu (sudo snap install aws-cli --classic).
4. Log in to ECR. No keys are needed: the CLI uses the server's role.

```bash
aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin 123456789012.dkr.ecr.ap-south-1.amazonaws.com
docker pull 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.0
```

The private server reaches ECR through the NAT gateway. In production you can skip the NAT for this traffic with VPC endpoints for ecr.api, ecr.dkr and an S3 gateway endpoint (image layers are stored in S3). That is optional for the lab.

### Step 12. Run the container on app-private behind the load balancer

**12.1 Start the container** on app-private, publishing it on port 80 so web-tg can reach it as before:

```bash
docker run -d --name myapp -p 80:3000 --restart unless-stopped \
  --memory 512m \
  123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.0
curl http://localhost/health
```

If Nginx is still installed on app-private from the Nginx guide, stop it first (sudo systemctl disable --now nginx), or it holds port 80.

**12.2 Check the security groups.** app-private must accept port 80 from alb-sg (through web-target-sg, as set up in the load balancer guide). The container's port 3000 is not published on the network, so nothing else can reach it.

**12.3 Check the target group.** In EC2, **Target groups**, **web-tg**, **Targets** tab: app-private should be registered on port 80 and show **healthy** after a minute. The health check path /health is answered by the app inside the container.

**12.4 Test the path**, inside out:

1. On app-private: curl http://localhost/health returns ok.
2. On web-public: curl http://10.0.2.15/health returns ok (only if web-public is allowed in; otherwise skip).
3. From your laptop: open the ALB's DNS name, or your domain from the Route 53 guide. You see "Hello from container" and the container's ID.

**12.5 Ship a new version:** build and push myapp:1.1 (Step 10), then on app-private:

```bash
docker pull 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.1
docker stop myapp && docker rm myapp
docker run -d --name myapp -p 80:3000 --restart unless-stopped 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.1
```

This leaves a few seconds where the server is down. With two app servers in web-tg, update one at a time and the load balancer keeps sending traffic to the healthy one. To roll back, run the same command with the previous tag.

**Other way: Nginx on the server in front of the container.** If you keep Nginx on the host (for example for SSL with certbot), publish the container only on the server itself with -p 127.0.0.1:3000:3000 and point Nginx at it with proxy_pass http://127.0.0.1:3000; as in the Nginx guide, Part A, Step 7.

### Step 13. Stop logs from filling the disk

By default Docker keeps every line a container prints, in files that grow forever. Limit them on each server:

```bash
sudo nano /etc/docker/daemon.json
```

Put this in the file:

```json
{
  "log-driver": "json-file",
  "log-opts": { "max-size": "10m", "max-file": "3" }
}
```

Then restart Docker:

```bash
sudo systemctl restart docker
```

The limit applies to containers created after the restart, so recreate existing ones. To send logs to CloudWatch instead, use the awslogs log driver (the role then needs permission to write to CloudWatch Logs).

## Part E: Security, clean-up and troubleshooting

### 14. Security tips

- **Run as a non-root user.** Add a USER line to every Dockerfile (USER node in Node images; for other images create a user with adduser).
- **Use small, official base images.** Alpine or slim variants (node:26-alpine, nginx:alpine, python:3.13-slim) have fewer packages and fewer security holes.
- **Pin versions.** Use node:26-alpine, not node:latest, so a rebuild does not change your runtime by surprise.
- **Keep secrets out of images.** No .env, keys or passwords in COPY or ENV lines. Pass them at run time with --env-file, or read them from AWS Systems Manager Parameter Store or Secrets Manager.
- **Publish only what must be public.** Never publish database ports. Use -p 127.0.0.1:PORT:PORT for anything only the server itself needs. Docker's published ports skip the server's own firewall (ufw), so your security groups are what protects them.
- **Scan images.** Keep scan on push turned on in ECR and fix critical findings by updating the base image and rebuilding.
- **Rebuild regularly.** Base images get security fixes. Rebuild and redeploy at least monthly.
- **Limit resources.** --memory and --cpus stop one container from taking down the whole server.
- **Keep the docker group small.** It gives root access to the server.
- **Pull through ECR.** Docker Hub limits anonymous pulls, and servers behind one NAT share that limit. Official images are also on ECR Public, for example public.ecr.aws/docker/library/node:26-alpine.

### 15. Clean-up

**On each server:**

```bash
docker system df                  # how much space images, containers and volumes use
docker container prune            # remove stopped containers
docker image prune                # remove untagged (dangling) images
docker image prune -a             # remove every image no container uses
docker volume prune               # remove unused volumes: deletes their data
docker system prune               # stopped containers, unused networks, dangling images
```

**In AWS when you finish practising:**

```bash
aws ecr delete-repository --repository-name myapp --region ap-south-1 --force
```

--force also deletes the images inside. Remove the two ECR policies from EC2-SSM-Role if you no longer need them, and delete the NAT gateway and load balancer as described in your other guides, since they are charged by the hour.

### 16. Troubleshooting

Commands to run first:

```bash
docker ps -a                       # is it running, or did it exit?
docker logs --tail 100 myapp       # the app's own error message
docker inspect myapp               # ports, mounts, env, restart count
sudo ss -tlnp | grep -E ':80|:3000'   # what is listening on the server
systemctl status docker --no-pager # is Docker itself running
df -h                              # is the disk full
```

| What you see | Usual cause and fix |
| --- | --- |
| permission denied while trying to connect to the Docker daemon socket | Your user is not in the docker group yet. Run sudo usermod -aG docker USERNAME, then log out and in (or newgrp docker). In Session Manager you are ssm-user. |
| Cannot connect to the Docker daemon | Docker is not running: sudo systemctl enable --now docker. |
| bind: address already in use | Something already holds that server port, often Nginx on the host or an old container. Find it with sudo ss -tlnp, stop it, or use another port. |
| Container exits right away (Exited (1)) | The app crashed on start. Read docker logs NAME. Common causes: missing env variable, wrong CMD, or the app listens on 127.0.0.1 inside the container instead of 0.0.0.0. |
| curl works on the server but not from the laptop | The port is not open in the security group, or the server is in the private subnet. For app-private, test through the load balancer. |
| Empty reply or connection reset on the published port | The app inside listens only on localhost. Make it listen on 0.0.0.0 (for Next.js set HOSTNAME=0.0.0.0). |
| exec format error | The image was built for another CPU (ARM laptop, x86 server, or the reverse). Rebuild with --platform linux/amd64 (or linux/arm64 for t4g servers). |
| no basic auth credentials / denied on push or pull | The ECR login expired (12 hours) or was for another region or account. Run the aws ecr get-login-password command again. |
| AccessDeniedException from ECR on the server | EC2-SSM-Role is missing AmazonEC2ContainerRegistryReadOnly (pull) or PowerUser (push). |
| Pull hangs on app-private | No working NAT path: check the private route table and the NAT gateway state, as in the Nginx guide. |
| toomanyrequests: You have reached your pull rate limit | Docker Hub's anonymous limit. Pull the same image from public.ecr.aws/docker/library/, or push your own copy to ECR. |
| Target in web-tg is unhealthy | The container is not on port 80 of the server, /health does not return 200, or web-target-sg does not allow port 80 from alb-sg. Test curl http://localhost/health on app-private. |
| App cannot reach the database in Compose | Use the service name (db) as the host, not localhost. The database may still be starting: use depends_on with condition: service_healthy. |
| Database data gone after docker compose down -v | -v deletes volumes. Use plain docker compose down to keep data. |
| no space left on device | Old images, containers and logs. Run docker system df, then the prune commands in section 15, and set log limits (Step 13). |
| Build is slow and sends hundreds of MB | No .dockerignore, so node_modules and .git go into the build context (Step 3). |
| Warning that the legacy builder is deprecated (Amazon Linux) | BuildKit's buildx plugin is not installed. The build still works; you can ignore it for the lab. |
| COPY failed: file not found | The file is outside the build context folder or listed in .dockerignore. |

### 17. Related guides

These topics have their own guides, so this one only touches them:

- **Nginx:** Nginx on the host as a reverse proxy in front of a container, and server blocks for SPA routing.
- **Load balancer:** lab-alb, alb-sg, web-tg and the /health check used in Step 12.
- **Session Manager:** connecting to app-private without SSH.
- **SSL and Route 53:** HTTPS and a domain in front of the load balancer.
- **Linux commands for AWS servers:** files, services, disk space and logs on the host.
- **Kubernetes, ECS and EKS:** running containers on a managed service instead of on your own EC2 servers. See [Kubernetes basics](02-kubernetes-basics.md) and [ECS and EKS](03-ecs-and-eks.md).

### 18. Quick reference

```bash
docker run -d --name myapp -p 80:3000 --restart unless-stopped myapp:1.0
docker ps -a                        # list containers
docker logs -f myapp                # follow logs
docker exec -it myapp sh            # shell inside
docker stop myapp && docker rm myapp
docker build -t myapp:1.0 .         # build from the Dockerfile in this folder
docker images                       # list images
docker compose up -d --build        # start the stack in compose.yaml
docker compose down                 # stop it, keep volumes
docker system prune                 # clean up

aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin 123456789012.dkr.ecr.ap-south-1.amazonaws.com
docker tag myapp:1.0 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.0
docker push 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp:1.0
```

Order to remember: install Docker, write a .dockerignore and Dockerfile, build and test locally, push to ECR, give the server's role pull access, then pull and run on app-private with a restart policy and let the load balancer check /health.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Ansible on AWS](../04-iam-and-iac/03-ansible.md) · [Phase index](README.md) · [Next: Kubernetes basics →](02-kubernetes-basics.md)

<!-- /github-only -->
