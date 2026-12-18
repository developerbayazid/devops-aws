<!-- github-only -->

[Home](../../README.md) / [Phase 5: Containers](README.md) / Kubernetes basics

[← Previous: Docker on AWS](01-docker.md) · [Phase index](README.md) · [Next: ECS and EKS →](03-ecs-and-eks.md)

<!-- /github-only -->

# Kubernetes basics

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 2 of 3** in Phase 5: Containers\
> **Know first:** Docker.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. Kubernetes in one paragraph](#1-kubernetes-in-one-paragraph)
  - [2. Architecture: control plane and nodes](#2-architecture-control-plane-and-nodes)
- [Part A: Set up a practice cluster](#part-a-set-up-a-practice-cluster)
  - [Step 1. Choose where to run it](#step-1-choose-where-to-run-it)
  - [Step 2. Install Docker](#step-2-install-docker)
  - [Step 3. Install kubectl](#step-3-install-kubectl)
  - [Step 4. Install Minikube and start a cluster](#step-4-install-minikube-and-start-a-cluster)
  - [Step 5. (Alternative) Run a cluster with kind](#step-5-alternative-run-a-cluster-with-kind)
  - [Step 6. Check the cluster](#step-6-check-the-cluster)
- [Part B: The core objects, one at a time](#part-b-the-core-objects-one-at-a-time)
  - [Step 7. Pods](#step-7-pods)
  - [Step 8. ReplicaSets](#step-8-replicasets)
  - [Step 9. Deployments](#step-9-deployments)
  - [Step 10. Services](#step-10-services)
  - [Step 11. Ingress with an Nginx ingress controller](#step-11-ingress-with-an-nginx-ingress-controller)
  - [Step 12. Namespaces](#step-12-namespaces)
  - [Step 13. ConfigMaps and Secrets](#step-13-configmaps-and-secrets)
  - [Step 14. Resource requests and limits](#step-14-resource-requests-and-limits)
  - [Step 15. Liveness and readiness probes](#step-15-liveness-and-readiness-probes)
  - [Step 16. Persistent volumes](#step-16-persistent-volumes)
  - [Step 17. Helm basics](#step-17-helm-basics)
- [Part C: Sample app, end to end](#part-c-sample-app-end-to-end)
  - [Step 18. Write the manifest](#step-18-write-the-manifest)
  - [Step 19. Deploy it and check each layer](#step-19-deploy-it-and-check-each-layer)
  - [Step 20. Change it the Kubernetes way](#step-20-change-it-the-kubernetes-way)
  - [Step 21. Clean up](#step-21-clean-up)
- [Part D: Reference](#part-d-reference)
  - [Useful kubectl commands](#useful-kubectl-commands)
  - [Troubleshooting](#troubleshooting)
  - [Next: EKS](#next-eks)
  - [Related guides](#related-guides)

<!-- /github-only -->

This guide teaches plain Kubernetes on a small practice cluster, one idea at a time: what the parts are, how to run a cluster with Minikube, and how pods, Deployments, Services, Ingress, ConfigMaps, Secrets, probes, storage and Helm fit together. It ends with a sample app deployed end to end from one YAML file. Learn this first; EKS (Amazon's managed Kubernetes) uses exactly the same objects and commands, so everything here carries over.

What you need:

- A laptop with Docker (Linux, Mac or Windows), **or** an Ubuntu 24.04 EC2 instance in your lab (lab-vpc, ap-south-1 Mumbai). A t3.medium (2 vCPU, 4 GB RAM) with a 30 GB disk is the smallest size that runs Minikube comfortably.
- About 2 to 3 hours if you type every step.
- Basic Linux and Docker knowledge. Your Linux commands guide covers the shell part.

Commands are for Ubuntu 24.04 on x86 (amd64). On a Graviton instance (t4g) replace **amd64** with **arm64** in the download links.

### 1. Kubernetes in one paragraph

Docker runs a container on one machine. Kubernetes runs many containers across many machines and keeps them in the state you asked for. You write the **desired state** in YAML ("3 copies of this app, reachable on port 80"), send it to the cluster with kubectl, and Kubernetes keeps checking and fixing things until reality matches: it restarts crashed containers, replaces lost machines' work, and rolls out new versions without downtime.

| Term | What it means |
| --- | --- |
| Cluster | The control plane plus the worker nodes, managed as one system. |
| Node | One machine (VM or physical) that runs your containers. |
| Pod | The smallest unit Kubernetes runs: one or more containers that share an IP address and storage. |
| Deployment | Keeps a set number of identical pods running and handles updates and rollbacks. |
| Service | A stable name and IP address in front of a changing group of pods. |
| Ingress | HTTP routing rules (host names and paths) from outside the cluster to Services. |
| Namespace | A folder inside the cluster that keeps teams' or apps' objects apart. |
| kubectl | The command-line tool you use to talk to the cluster. |
| Manifest | A YAML file that describes one or more Kubernetes objects. |

### 2. Architecture: control plane and nodes

Every cluster has two halves. The **control plane** is the brain: it stores the desired state and decides what runs where. The **worker nodes** do the work: they run your pods.

| Part | Where it runs | Job |
| --- | --- | --- |
| kube-apiserver | Control plane | The front door. kubectl, the nodes and every other part talk only to the API server. |
| etcd | Control plane | A key-value database that stores the whole cluster state. Back it up in a real cluster. |
| kube-scheduler | Control plane | Picks a node for each new pod, based on free CPU and memory and any rules you set. |
| kube-controller-manager | Control plane | Runs the control loops, for example the one that keeps a Deployment at 3 pods. |
| cloud-controller-manager | Control plane | Talks to the cloud (AWS) for load balancers and node details. Not used on Minikube. |
| kubelet | Every node | The node's agent. Starts the pods the API server assigns to this node and reports their health. |
| kube-proxy | Every node | Sets up the network rules that make Services reach the right pods. |
| Container runtime | Every node | Actually runs containers (containerd in most clusters). |

The flow when you run **kubectl apply -f app.yaml**:

1. kubectl sends the YAML to the API server, which saves it in etcd.
2. The Deployment controller sees it and creates the pods it needs (still unscheduled).
3. The scheduler picks a node for each pod.
4. The kubelet on that node tells the container runtime to pull the image and start the containers.
5. The kubelet reports status back; the controllers keep watching and fix any drift.

On Minikube the control plane and the worker are the same single node. On EKS, AWS runs the control plane for you and you only manage the nodes.

## Part A: Set up a practice cluster

### Step 1. Choose where to run it

| Option | Good for | Notes |
| --- | --- | --- |
| Laptop + Minikube | Learning offline, no AWS cost | Needs Docker Desktop on Mac or Windows. At least 2 CPUs, 4 GB RAM free. |
| EC2 + Minikube | Practising on the same Linux servers you use at work | t3.medium, Ubuntu 24.04, 30 GB gp3 disk. Stop the instance when you finish to save money. |
| kind | Fast throwaway clusters, multi-node tests, CI | Runs Kubernetes nodes as Docker containers. Covered briefly in step 5. |

If you use EC2: launch it in public-subnet-1a with your usual SSH or Session Manager access. You do **not** need to open extra ports in the security group, because you test the cluster from inside the instance. Connect with SSH or Session Manager as in your other guides.

### Step 2. Install Docker

Minikube's Docker driver runs the cluster inside a Docker container. On Ubuntu 24.04:

```bash
sudo apt update
sudo apt install -y docker.io curl conntrack
sudo systemctl enable --now docker
```

Let your user run Docker without sudo, then log out and back in (or run newgrp):

```bash
sudo usermod -aG docker $USER
newgrp docker
docker run --rm hello-world
```

On a Mac or Windows laptop, install Docker Desktop instead and start it.

### Step 3. Install kubectl

```bash
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
rm kubectl
kubectl version --client
```

This downloads the current stable release. On a Mac: **brew install kubectl**. On Windows: **winget install Kubernetes.kubectl**.

Turn on tab completion and a short alias (worth it, you will type kubectl hundreds of times):

```bash
echo 'source <(kubectl completion bash)' >> ~/.bashrc
echo 'alias k=kubectl' >> ~/.bashrc
echo 'complete -o default -F __start_kubectl k' >> ~/.bashrc
source ~/.bashrc
```

### Step 4. Install Minikube and start a cluster

```bash
curl -LO https://github.com/kubernetes/minikube/releases/latest/download/minikube-linux-amd64
sudo install minikube-linux-amd64 /usr/local/bin/minikube
rm minikube-linux-amd64
```

Start a one-node cluster with the Docker driver:

```
minikube start --driver=docker --cpus=2 --memory=3072
```

The first start downloads images and takes a few minutes. Minikube also writes the connection details to **~/.kube/config**, so kubectl now points at this cluster.

Useful Minikube commands:

| Command | What it does |
| --- | --- |
| `minikube status` | Shows whether the cluster is running. |
| `minikube stop` | Stops the cluster but keeps everything you created. |
| `minikube start` | Starts it again. |
| `minikube delete` | Deletes the cluster completely. |
| `minikube dashboard --url` | Starts the web dashboard and prints its address. |
| `minikube addons list` | Lists extras such as ingress and metrics-server. |
| `minikube ip` | Prints the node's IP address. |

### Step 5. (Alternative) Run a cluster with kind

kind (Kubernetes in Docker) is lighter than Minikube and can make multi-node clusters. Skip this step if Minikube works for you.

```bash
curl -Lo ./kind https://github.com/kubernetes-sigs/kind/releases/latest/download/kind-linux-amd64
sudo install -m 0755 kind /usr/local/bin/kind
rm kind
kind create cluster --name lab
kubectl cluster-info --context kind-lab
```

Delete it with **kind delete cluster --name lab**. The rest of this guide uses Minikube; the YAML is the same on kind, only the add-ons (ingress, LoadBalancer) are set up differently.

### Step 6. Check the cluster

```bash
kubectl cluster-info
kubectl get nodes -o wide
kubectl get pods -A
```

You should see one node with status **Ready**, and system pods (coredns, etcd, kube-apiserver, kube-scheduler, kube-controller-manager, kube-proxy, storage-provisioner) in the **kube-system** namespace, all Running. Those pods are the control plane parts from section 2.

## Part B: The core objects, one at a time

Make a folder for your YAML files so you can re-apply them later:

```bash
mkdir -p ~/k8s-lab && cd ~/k8s-lab
```

### Step 7. Pods

#### 7.1 Run a pod the quick way

```bash
kubectl run web --image=nginx:1.27 --port=80
kubectl get pods
kubectl get pods -o wide
```

Wait for STATUS Running. The **-o wide** output shows the pod's own IP address and the node it runs on.

#### 7.2 Look inside the pod

```bash
kubectl describe pod web
kubectl logs web
kubectl exec -it web -- bash
```

**describe** shows the pod's settings and, at the bottom, its **Events**: the first place to look when something goes wrong. Inside the pod, run **curl localhost** (or **cat /usr/share/nginx/html/index.html**) and then **exit**.

#### 7.3 Reach the pod from your shell

```bash
kubectl port-forward pod/web 8080:80
```

In a second terminal run **curl localhost:8080**. Press Ctrl+C to stop the forward. Port-forward is for testing only; Services (step 10) are the real way in.

#### 7.4 The same pod written as YAML

Save this as **pod.yaml**:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: web-yaml
  labels:
    app: web
spec:
  containers:
    - name: nginx
      image: nginx:1.27
      ports:
        - containerPort: 80
```

Then run:

```bash
kubectl apply -f pod.yaml
kubectl get pods --show-labels
kubectl delete pod web web-yaml
```

Every manifest has the same four top-level fields: **apiVersion**, **kind**, **metadata** (name, labels) and **spec** (what you want). **Labels** are key-value tags; other objects find pods by their labels.

A bare pod is not restarted on another node if its node dies, and nothing replaces it if you delete it. That is why you almost never create pods directly; you use a Deployment.

### Step 8. ReplicaSets

A ReplicaSet keeps a fixed number of identical pods running. Save as **replicaset.yaml**:

```yaml
apiVersion: apps/v1
kind: ReplicaSet
metadata:
  name: web-rs
spec:
  replicas: 3
  selector:
    matchLabels:
      app: web-rs
  template:
    metadata:
      labels:
        app: web-rs
    spec:
      containers:
        - name: nginx
          image: nginx:1.27
```

Then run:

```bash
kubectl apply -f replicaset.yaml
kubectl get rs,pods
```

Now watch it heal itself. Delete one pod and list the pods again; a new one appears within seconds:

```bash
kubectl delete pod <one-of-the-web-rs-pod-names>
kubectl get pods
```

The **selector** must match the labels in the **template**; that is how the ReplicaSet counts its pods. Clean up with **kubectl delete rs web-rs**. In practice you do not create ReplicaSets yourself: a Deployment creates and manages them for you.

### Step 9. Deployments

#### 9.1 Create a Deployment

Save as **deployment.yaml**:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
  labels:
    app: web
spec:
  replicas: 3
  selector:
    matchLabels:
      app: web
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
        - name: nginx
          image: nginx:1.27
          ports:
            - containerPort: 80
```

Then run:

```bash
kubectl apply -f deployment.yaml
kubectl get deploy,rs,pods
```

You see one Deployment, one ReplicaSet it created, and three pods.

#### 9.2 Scale

```bash
kubectl scale deployment web --replicas=5
kubectl get pods
```

For a lasting change, edit **replicas** in the YAML and run **kubectl apply** again, so the file stays the source of truth.

#### 9.3 Rolling update

Change the image version. Kubernetes starts new pods one at a time (maxSurge 1) and only removes an old pod when a new one is ready (maxUnavailable 0), so the app never goes down:

```bash
kubectl set image deployment/web nginx=nginx:1.28
kubectl rollout status deployment/web
kubectl get rs
```

**kubectl get rs** now shows two ReplicaSets: the new one with all the pods, and the old one scaled to 0, kept so you can roll back.

#### 9.4 History and rollback

```bash
kubectl rollout history deployment/web
kubectl rollout undo deployment/web
kubectl rollout undo deployment/web --to-revision=1
```

Try a broken update to see why this matters:

```bash
kubectl set image deployment/web nginx=nginx:does-not-exist
kubectl get pods
kubectl rollout undo deployment/web
```

The new pods show **ImagePullBackOff**, but because maxUnavailable is 0 the old pods keep serving. The undo brings everything back.

Other rollout commands: **kubectl rollout restart deployment/web** (recreate all pods, for example after changing a ConfigMap), **kubectl rollout pause** and **resume**.

### Step 10. Services

Pods come and go and their IP addresses change. A Service gives a group of pods (picked by label) one stable IP address and DNS name, and spreads traffic across them.

| Type | Reachable from | Use it for |
| --- | --- | --- |
| ClusterIP (default) | Inside the cluster only | Talking between your own apps, for example web to API to database. |
| NodePort | Every node's IP on a port from 30000 to 32767 | Quick tests; rarely used directly in production. |
| LoadBalancer | An external load balancer the cloud creates | Exposing one app to the internet. On EKS this creates an AWS load balancer. |
| ExternalName | Inside the cluster | A DNS alias to a name outside the cluster, such as an RDS endpoint. |

#### 10.1 ClusterIP

Save as **service-clusterip.yaml**:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  type: ClusterIP
  selector:
    app: web
  ports:
    - port: 80
      targetPort: 80
```

Then run:

```bash
kubectl apply -f service-clusterip.yaml
kubectl get svc web
kubectl get endpointslices -l kubernetes.io/service-name=web
```

The EndpointSlice lists the pod IPs behind the Service. Test it from a temporary pod inside the cluster:

```bash
kubectl run tmp --rm -it --image=busybox:1.36 --restart=Never -- wget -qO- http://web
```

Inside the cluster a Service is reachable by its name (**web**), or in full as **web.default.svc.cluster.local** (name.namespace.svc.cluster.local). CoreDNS provides these names.

#### 10.2 NodePort

Save as **service-nodeport.yaml**:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-nodeport
spec:
  type: NodePort
  selector:
    app: web
  ports:
    - port: 80
      targetPort: 80
      nodePort: 30080
```

Then run:

```bash
kubectl apply -f service-nodeport.yaml
curl http://$(minikube ip):30080
```

**minikube service web-nodeport --url** also prints a working address.

#### 10.3 LoadBalancer

Save as **service-lb.yaml**:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-lb
spec:
  type: LoadBalancer
  selector:
    app: web
  ports:
    - port: 80
      targetPort: 80
```

Minikube has no cloud to create a load balancer, so EXTERNAL-IP stays **pending**. Run a tunnel in a second terminal (it asks for sudo and must stay open):

```
minikube tunnel
kubectl apply -f service-lb.yaml
kubectl get svc web-lb
curl http://<EXTERNAL-IP>
```

On EKS the same YAML creates a real AWS load balancer with a public DNS name. Remove the two test Services when you are done: **kubectl delete svc web-nodeport web-lb**.

### Step 11. Ingress with an Nginx ingress controller

A LoadBalancer Service per app gets expensive and gives you no host or path routing. An **Ingress** is one entry point with rules such as "app.example.com goes to the web Service, /api goes to the api Service". The Ingress object is only the rules; an **ingress controller** (a reverse proxy running in the cluster) carries them out.

**Know this before you rely on it:** the community ingress-nginx project (kubernetes/ingress-nginx) was retired in March 2026 and no longer gets releases or security fixes. It is still fine for learning the Ingress concept on Minikube, and the Ingress API itself is not going away. For real clusters, look at the newer **Gateway API** and a maintained controller; on EKS the usual choice is the AWS Load Balancer Controller, which turns an Ingress into an Application Load Balancer.

#### 11.1 Turn on the ingress add-on

```
minikube addons enable ingress
kubectl get pods -n ingress-nginx
```

Wait until the controller pod is Running.

#### 11.2 Write the Ingress

Save as **ingress.yaml**. It sends requests for the host **web.local** to the **web** Service from step 10:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: web
spec:
  ingressClassName: nginx
  rules:
    - host: web.local
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: web
                port:
                  number: 80
```

Then run:

```bash
kubectl apply -f ingress.yaml
kubectl get ingress
```

#### 11.3 Test it

Send a request with the right Host header to the Minikube IP:

```bash
curl --resolve web.local:80:$(minikube ip) http://web.local/
```

You should get the nginx welcome page. A **404** from nginx means the controller is working but no rule matched the host or path. On a laptop with Docker Desktop you may need **minikube tunnel** and 127.0.0.1 instead of the Minikube IP.

### Step 12. Namespaces

Namespaces split one cluster into separate areas, for example dev and staging, or one per app. Names only need to be unique inside a namespace.

```bash
kubectl create namespace dev
kubectl get namespaces
kubectl apply -f deployment.yaml -n dev
kubectl get pods -n dev
kubectl get pods -A
```

Make dev your default for the current context, and switch back later:

```bash
kubectl config set-context --current --namespace=dev
kubectl config set-context --current --namespace=default
```

Deleting a namespace deletes everything in it: **kubectl delete namespace dev**. The built-in namespaces are **default**, **kube-system** (cluster parts), **kube-public** and **kube-node-lease**; leave the last three alone.

### Step 13. ConfigMaps and Secrets

Keep settings out of the image so the same image runs in dev and production. A **ConfigMap** holds normal settings; a **Secret** holds passwords, keys and tokens.

#### 13.1 Create them

```bash
kubectl create configmap app-config --from-literal=APP_ENV=dev --from-literal=APP_DEBUG=true
kubectl create secret generic app-secret --from-literal=DB_PASSWORD='change-me'
kubectl get configmap app-config -o yaml
kubectl get secret app-secret -o yaml
```

The same ConfigMap as YAML (Secrets are best created from the command line or a secret manager, so the value never sits in a file in Git):

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  APP_ENV: dev
  APP_DEBUG: "true"
```

#### 13.2 Use them in a pod

Save as **env-demo.yaml**. It loads every ConfigMap key as an environment variable and one Secret key as another:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: env-demo
spec:
  restartPolicy: Never
  containers:
    - name: demo
      image: busybox:1.36
      command: ["sh", "-c", "env | sort; sleep 3600"]
      envFrom:
        - configMapRef:
            name: app-config
      env:
        - name: DB_PASSWORD
          valueFrom:
            secretKeyRef:
              name: app-secret
              key: DB_PASSWORD
```

Then run:

```bash
kubectl apply -f env-demo.yaml
kubectl logs env-demo | grep -E 'APP_|DB_'
kubectl delete pod env-demo
```

ConfigMaps can also be mounted as files; the sample app in Part C does that for an HTML page.

**Important:** a Secret is only base64-encoded, not encrypted. Anyone who can read Secrets in the namespace can decode it:

```bash
kubectl get secret app-secret -o jsonpath='{.data.DB_PASSWORD}' | base64 -d
```

Protect Secrets with RBAC (limit who can read them), never commit them to Git, and on EKS turn on envelope encryption or load them from AWS Secrets Manager.

### Step 14. Resource requests and limits

Each container should say how much CPU and memory it needs. CPU is measured in cores (**250m** = a quarter of a core); memory in bytes (**128Mi**, **1Gi**).

| Setting | What it does | What happens if exceeded |
| --- | --- | --- |
| requests | The amount the scheduler reserves for the container. A pod only goes on a node with this much free. | Nothing; it is a reservation, not a cap. |
| limits.cpu | The most CPU the container may use. | The container is slowed down (throttled), not killed. |
| limits.memory | The most memory the container may use. | The container is killed and restarted with reason OOMKilled. |

Add this under the container in **deployment.yaml**, at the same level as **image**:

```
          resources:
            requests:
              cpu: 100m
              memory: 64Mi
            limits:
              cpu: 250m
              memory: 128Mi
kubectl apply -f deployment.yaml
kubectl describe node minikube | grep -A 8 'Allocated resources'
```

To see live usage, turn on metrics-server, wait a minute, then use top:

```
minikube addons enable metrics-server
kubectl top nodes
kubectl top pods
```

If requests are larger than any node has free, the pod stays **Pending** (see the troubleshooting table).

### Step 15. Liveness and readiness probes

Probes let Kubernetes check a container's health instead of only checking that the process is running.

| Probe | Question it asks | If it fails |
| --- | --- | --- |
| readinessProbe | Is the app ready to take traffic? | The pod is taken out of the Service's endpoints until it passes again. Not restarted. |
| livenessProbe | Is the app still alive, or stuck? | The container is restarted. |
| startupProbe | Has a slow app finished starting? | Liveness and readiness wait until it passes, so slow starts are not killed. |

Add this to the nginx container in **deployment.yaml**, next to **resources**:

```
          readinessProbe:
            httpGet:
              path: /
              port: 80
            initialDelaySeconds: 3
            periodSeconds: 5
          livenessProbe:
            httpGet:
              path: /
              port: 80
            initialDelaySeconds: 10
            periodSeconds: 10
            failureThreshold: 3
kubectl apply -f deployment.yaml
kubectl describe pod -l app=web | grep -E 'Liveness|Readiness'
```

Use a cheap endpoint such as **/health** in your own apps. Keep liveness checks simple: if liveness depends on the database, a database outage restarts every pod and makes things worse. Besides **httpGet**, probes can use **tcpSocket** (port open?) or **exec** (run a command).

### Step 16. Persistent volumes

A container's own disk is wiped when the container restarts. For data that must survive (database files, uploads) you use persistent storage:

| Object | What it is |
| --- | --- |
| PersistentVolume (PV) | A piece of real storage in the cluster: on AWS an EBS volume, on Minikube a folder on the node. |
| PersistentVolumeClaim (PVC) | A pod's request for storage: "I need 1 Gi, read-write". Kubernetes binds it to a PV. |
| StorageClass | A recipe for creating PVs on demand (dynamic provisioning). Minikube's default is named standard; on EKS it is gp3 EBS. |

```bash
kubectl get storageclass
```

Save as **pvc-demo.yaml**. It claims 1 Gi and mounts it into a pod:

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: data
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
---
apiVersion: v1
kind: Pod
metadata:
  name: pvc-demo
spec:
  containers:
    - name: app
      image: busybox:1.36
      command: ["sh", "-c", "date >> /data/log.txt; sleep 3600"]
      volumeMounts:
        - name: data
          mountPath: /data
  volumes:
    - name: data
      persistentVolumeClaim:
        claimName: data
```

Then run:

```bash
kubectl apply -f pvc-demo.yaml
kubectl get pvc,pv
kubectl exec pvc-demo -- cat /data/log.txt
kubectl delete pod pvc-demo
kubectl apply -f pvc-demo.yaml
kubectl exec pvc-demo -- cat /data/log.txt
```

The second cat shows two lines: the data outlived the pod. **ReadWriteOnce** means one node at a time can mount it, which is what EBS supports. Delete with **kubectl delete -f pvc-demo.yaml**; with the default reclaim policy (Delete) the volume is removed too. For databases with several replicas you would use a **StatefulSet**, which gives each pod its own PVC.

### Step 17. Helm basics

Helm is a package manager for Kubernetes. A **chart** is a folder of YAML templates plus a **values.yaml** file; you install the same chart many times with different values. Each install is a **release** you can upgrade and roll back.

#### 17.1 Install Helm

```bash
sudo snap install helm --classic
helm version
```

On a Mac: **brew install helm**. On Windows: **winget install Helm.Helm**.

#### 17.2 Make and install your own chart

```bash
cd ~/k8s-lab
helm create mychart
ls mychart mychart/templates
```

**helm create** makes a working chart for an nginx Deployment, Service and optional Ingress. Open **mychart/values.yaml** to see the settings (replicaCount, image, service type). Then:

```bash
helm lint mychart
helm template demo mychart | less
helm install demo mychart
helm list
kubectl get deploy,svc -l app.kubernetes.io/instance=demo
```

**helm template** shows the final YAML without installing it: use it to learn what a chart will do.

#### 17.3 Upgrade, roll back, remove

```bash
helm upgrade demo mychart --set replicaCount=3
helm history demo
helm rollback demo 1
helm uninstall demo
```

Charts from others are added as repositories, for example **helm repo add \<name\> \<url\>**, **helm repo update**, **helm search repo \<name\>**, then **helm install**. Always read a chart's values and run **helm template** before installing it.

## Part C: Sample app, end to end

This puts the pieces together: a namespace, a ConfigMap holding the web page, a Deployment with 3 replicas, resources and probes, a ClusterIP Service and an Ingress. Everything is in one file.

### Step 18. Write the manifest

Save as **~/k8s-lab/demo-app.yaml**:

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: demo
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: site
  namespace: demo
data:
  index.html: |
    <h1>Hello from Kubernetes</h1>
    <p>Version 1</p>
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: site
  namespace: demo
  labels:
    app: site
spec:
  replicas: 3
  selector:
    matchLabels:
      app: site
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: site
    spec:
      containers:
        - name: nginx
          image: nginx:1.27
          ports:
            - containerPort: 80
          resources:
            requests:
              cpu: 50m
              memory: 32Mi
            limits:
              cpu: 200m
              memory: 128Mi
          readinessProbe:
            httpGet:
              path: /
              port: 80
            periodSeconds: 5
          livenessProbe:
            httpGet:
              path: /
              port: 80
            initialDelaySeconds: 10
            periodSeconds: 10
          volumeMounts:
            - name: site
              mountPath: /usr/share/nginx/html
      volumes:
        - name: site
          configMap:
            name: site
---
apiVersion: v1
kind: Service
metadata:
  name: site
  namespace: demo
spec:
  selector:
    app: site
  ports:
    - port: 80
      targetPort: 80
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: site
  namespace: demo
spec:
  ingressClassName: nginx
  rules:
    - host: demo.local
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: site
                port:
                  number: 80
```

### Step 19. Deploy it and check each layer

```bash
kubectl apply -f demo-app.yaml
kubectl get all -n demo
kubectl rollout status deployment/site -n demo
```

Check from the inside out, so you know which layer is broken if something fails:

1. Pods: **kubectl get pods -n demo** shows 3 pods, READY 1/1, STATUS Running.
2. Service: **kubectl get endpointslices -n demo** lists 3 pod IPs.
3. Ingress: **kubectl get ingress -n demo** shows the host demo.local and an address.
4. End to end, from your shell:

```bash
curl --resolve demo.local:80:$(minikube ip) http://demo.local/
```

You should see "Hello from Kubernetes" and "Version 1".

### Step 20. Change it the Kubernetes way

Edit **demo-app.yaml**: change **Version 1** to **Version 2** and **replicas: 3** to **replicas: 4**. Then apply and restart, because pods only read a mounted ConfigMap's new value after a while:

```bash
kubectl apply -f demo-app.yaml
kubectl rollout restart deployment/site -n demo
kubectl rollout status deployment/site -n demo
curl --resolve demo.local:80:$(minikube ip) http://demo.local/
```

Test self-healing too: delete a pod (**kubectl delete pod -n demo \<pod-name\>**) and keep running the curl; the site stays up while a new pod starts.

### Step 21. Clean up

```bash
kubectl delete -f demo-app.yaml
kubectl delete -f deployment.yaml -f service-clusterip.yaml -f ingress.yaml
minikube stop
```

**minikube delete** removes the whole cluster. If you used EC2, stop the instance in the console when you finish for the day.

## Part D: Reference

### Useful kubectl commands

| Command | What it does |
| --- | --- |
| `kubectl get pods -A -o wide` | All pods in all namespaces, with IPs and nodes. |
| `kubectl get all -n <ns>` | Deployments, ReplicaSets, pods and Services in a namespace. |
| `kubectl describe <kind> <name>` | Full details plus recent Events. Start here when debugging. |
| `kubectl logs <pod> -f` | Follow a pod's logs. Add -c for multi-container pods. |
| `kubectl logs <pod> --previous` | Logs of the container's last crashed run. |
| `kubectl exec -it <pod> -- sh` | Open a shell inside a running container. |
| `kubectl port-forward svc/<name> 8080:80` | Reach a Service from your machine for testing. |
| `kubectl apply -f <file-or-folder>` | Create or update objects from YAML. |
| `kubectl diff -f <file>` | Show what apply would change, before you apply. |
| `kubectl delete -f <file>` | Delete the objects a file describes. |
| `kubectl get <kind> <name> -o yaml` | The live object as YAML, including status. |
| `kubectl explain deployment.spec.strategy` | Built-in documentation for any field. |
| `kubectl get events -n <ns> --sort-by=.lastTimestamp` | Recent events in time order. |
| `kubectl top pods` | CPU and memory use (needs metrics-server). |
| `kubectl rollout status\|history\|undo\|restart deploy/<name>` | Manage Deployment rollouts. |
| `kubectl scale deploy/<name> --replicas=N` | Change the number of pods. |
| `kubectl config get-contexts` | List clusters you can talk to; the current one is marked \*. |
| `kubectl config use-context <name>` | Switch cluster, for example from Minikube to EKS. |
| `kubectl create deployment x --image=nginx --dry-run=client -o yaml` | Generate starter YAML instead of writing it by hand. |

### Troubleshooting

| Symptom | Likely cause | How to check and fix |
| --- | --- | --- |
| Pod status **CrashLoopBackOff** | The container starts and then exits or crashes, again and again. Often a wrong command, a missing setting or Secret, or a failing liveness probe. | `kubectl logs <pod> --previous` shows why the last run died. `kubectl describe pod <pod>` shows exit codes and probe failures. Fix the config or image and re-apply. |
| **ImagePullBackOff** or **ErrImagePull** | Wrong image name or tag, a private registry without credentials, or no internet from the node. | Read the Events in `kubectl describe pod`. Check the tag exists. For a private registry add imagePullSecrets (on EKS with ECR, give the nodes ECR read access). |
| Pod stuck in **Pending** | No node has enough free CPU or memory for the requests, a PVC is not bound, or a node selector or taint blocks it. | `kubectl describe pod` Events say why, for example "Insufficient memory". Lower requests, add capacity, or fix the PVC (`kubectl get pvc`). |
| Container restarts with reason **OOMKilled** | It used more memory than limits.memory. | Raise the memory limit or fix the memory use. `kubectl describe pod` shows Last State: OOMKilled. |
| **CreateContainerConfigError** | A ConfigMap or Secret the pod references does not exist, or a key name is wrong. | Check names with `kubectl get cm,secret -n <ns>`. Names and keys are case-sensitive. |
| Pods Running but **READY 0/1** | The readiness probe fails: wrong path or port, or the app is slow to start. | Check probe settings in `kubectl describe pod`. Test the path with `kubectl exec <pod> -- curl -s localhost:<port>/<path>`. |
| Service returns nothing or connection refused | The selector does not match the pod labels, or targetPort is wrong, so the Service has no endpoints. | Run `kubectl get endpointslices -l kubernetes.io/service-name=<svc>`. If empty, compare the Service selector with `kubectl get pods --show-labels`. |
| Ingress gives **404** | The controller works but no rule matches the host or path, or ingressClassName is missing. | Send the right Host header. Check `kubectl describe ingress <name>` and that ingressClassName matches `kubectl get ingressclass`. |
| LoadBalancer EXTERNAL-IP stays **pending** | On Minikube there is no cloud load balancer. | Run `minikube tunnel` in another terminal. On EKS check the AWS Load Balancer Controller logs. |
| `kubectl`: connection refused or no context | The cluster is stopped or kubectl points at the wrong cluster. | `minikube status`, then `minikube start`. Check `kubectl config current-context`. |
| Minikube will not start | Docker not running, your user not in the docker group, or too little CPU or memory. | `docker ps` must work without sudo. Try `minikube delete` then start again with --cpus=2 --memory=3072. |

### Next: EKS

Everything above works on EKS unchanged: the same YAML, the same kubectl and Helm commands. What changes is who runs what and how the cluster plugs into AWS:

- **Control plane:** AWS runs it for you across availability zones. You pay an hourly fee per cluster, plus the nodes.
- **Nodes:** managed node groups (EC2 instances AWS helps you run), Fargate (no servers to manage), or EKS Auto Mode.
- **Getting access:**  **aws eks update-kubeconfig** adds the cluster to your kubeconfig; IAM decides who may use it.
- **Networking:** pods get real VPC IP addresses from your subnets (the VPC CNI), so your lab-vpc subnet planning matters.
- **Ingress and load balancers:** the AWS Load Balancer Controller turns an Ingress into an ALB and a LoadBalancer Service into an NLB.
- **Storage:** the EBS CSI driver creates EBS volumes for your PVCs.
- **Images:** store them in Amazon ECR.
- **Pod permissions:** EKS Pod Identity (or IRSA) gives a pod an IAM role, so no AWS keys go into Secrets.

The [ECS and EKS guide](03-ecs-and-eks.md) comes next in this series. Before it, make sure you can do Part C from memory: that is the core skill.

### Related guides

- Linux commands for AWS EC2 servers
- Nginx on AWS: setup guide for public and private servers
- SSL certificate setup on AWS, step by step
- Route 53 setup guide (AWS DNS, step by step)
- AWS Session Manager: zero-trust access to EC2, step by step
- AWS load balancer setup guide (Application Load Balancer)

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Docker on AWS](01-docker.md) · [Phase index](README.md) · [Next: ECS and EKS →](03-ecs-and-eks.md)

<!-- /github-only -->
