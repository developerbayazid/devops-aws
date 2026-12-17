<!-- github-only -->

[Home](../../README.md) / [Phase 6: CI/CD and GitOps](README.md) / Helm and Argo CD on EKS

[← Previous: Jenkins](02-jenkins.md) · [Phase index](README.md) · [Next: AWS Lambda →](../07-serverless/01-lambda.md)

<!-- /github-only -->

# Helm and Argo CD on EKS

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 3 of 3** in Phase 6: CI/CD and GitOps\
> **Know first:** Kubernetes, ECS and EKS, and CI/CD.\
> **Cost warning:** this lab has resources that bill by the hour. Do the clean-up the same day.\
> **Author:** Bayazid Hasan

<!-- github-only -->

## Contents

  - [1. Costs to know before you start](#1-costs-to-know-before-you-start)
  - [2. Before you start](#2-before-you-start)
- [Part A: Helm](#part-a-helm)
  - [3. What Helm is](#3-what-helm-is)
  - [Step 4. Install Helm 4 on your laptop](#step-4-install-helm-4-on-your-laptop)
  - [Step 5. Repositories and searching for charts](#step-5-repositories-and-searching-for-charts)
  - [Step 6. Install, upgrade, roll back and uninstall](#step-6-install-upgrade-roll-back-and-uninstall)
  - [Step 7. How values are combined](#step-7-how-values-are-combined)
  - [Step 8. Write your own chart for myapp](#step-8-write-your-own-chart-for-myapp)
  - [Step 9. Check the chart before you install it](#step-9-check-the-chart-before-you-install-it)
  - [Step 10. Install your chart by hand once](#step-10-install-your-chart-by-hand-once)
  - [Step 11. Push the chart to ECR as an OCI artifact (optional)](#step-11-push-the-chart-to-ecr-as-an-oci-artifact-optional)
- [Part B: Argo CD and GitOps](#part-b-argo-cd-and-gitops)
  - [12. What GitOps is, and when to use it](#12-what-gitops-is-and-when-to-use-it)
  - [Step 13. Install Argo CD on lab-eks](#step-13-install-argo-cd-on-lab-eks)
  - [Step 14. Install the CLI and log in](#step-14-install-the-cli-and-log-in)
  - [Step 15. Optional: reach the UI through the lab ALB](#step-15-optional-reach-the-ui-through-the-lab-alb)
  - [Step 16. Create the GitOps repository myapp-deploy](#step-16-create-the-gitops-repository-myapp-deploy)
  - [Step 17. Give Argo CD read access to the repository](#step-17-give-argo-cd-read-access-to-the-repository)
  - [Step 18. Create the project lab](#step-18-create-the-project-lab)
  - [Step 19. Your first Application: myapp-dev](#step-19-your-first-application-myapp-dev)
  - [Step 20. Sync policies: auto-sync, prune and self-heal](#step-20-sync-policies-auto-sync-prune-and-self-heal)
  - [Step 21. Prod and the app of apps](#step-21-prod-and-the-app-of-apps)
  - [Step 22. Roll back](#step-22-roll-back)
- [Part C: From CI to the cluster](#part-c-from-ci-to-the-cluster)
  - [Step 23. Image updates: CI bumps the tag in Git](#step-23-image-updates-ci-bumps-the-tag-in-git)
- [Part D: Secrets and access control](#part-d-secrets-and-access-control)
  - [24. Secrets: what not to put in Git](#24-secrets-what-not-to-put-in-git)
  - [25. Access control (RBAC) basics](#25-access-control-rbac-basics)
- [Part E: Clean-up, troubleshooting and reference](#part-e-clean-up-troubleshooting-and-reference)
  - [26. Clean-up](#26-clean-up)
  - [27. Troubleshooting](#27-troubleshooting)
  - [28. Related guides](#28-related-guides)
  - [29. Quick reference](#29-quick-reference)

<!-- /github-only -->

This guide adds two tools on top of your EKS cluster. Helm packages your Kubernetes YAML into a reusable chart with settings per environment. Argo CD then keeps the cluster in step with a Git repository (GitOps): you change Git, and Argo CD deploys the change and puts back anything changed by hand. It uses the same names as your AWS lab in Mumbai and your other guides, so you can follow it on the cluster you already built.

- **Region:** ap-south-1 (Mumbai)
- **Cluster (from the ECS and EKS guide):** lab-eks, Kubernetes 1.36, node group ng-1 (two t3.medium nodes in private-subnet-1a and private-subnet-1b), AWS Load Balancer Controller installed, Ingress group name lab
- **Image (from the Docker guide):** 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp, tags such as 1.0 or a 12-character commit ID from the CI/CD guide, listens on port 3000, answers /health
- **AWS account ID in the examples:** 123456789012. Replace it with yours everywhere. Replace YOUR-GITHUB-USER with your GitHub user name.
- **New names in this guide:** practice namespace helm-lab, your chart myapp, GitOps repository myapp-deploy, namespaces myapp-dev and myapp-prod, Argo CD project lab, applications myapp-dev, myapp-prod and root, ECR chart repository charts/myapp, GitHub secret GITOPS_TOKEN

Your other guides cover the basics this one builds on, so it does not repeat them:

- [Kubernetes basics, step by step](../05-containers/02-kubernetes-basics.md): pods, Deployments, Services, probes, ConfigMaps and Secrets.
- [ECS and EKS on AWS, step by step](../05-containers/03-ecs-and-eks.md): creating lab-eks, kubectl access, the load balancer controller, Pod Identity and clean-up.
- [CI/CD with GitHub Actions on AWS, step by step](01-github-actions.md): the GitHub repository myapp, OIDC role github-actions-deploy and the build job that pushes images to ECR.

Versions checked on December 15, 2026: Helm 4.3 is current, and Helm 3 gets security fixes only until February 10, 2027, so this guide uses Helm 4. Argo CD 3.6.6 (released December 10, 2026) is the newest release; 3.4, 3.5 and 3.6 are supported. Check the Helm and Argo CD release pages for newer versions before you start.

### 1. Costs to know before you start

I didn't check current prices for this guide, so none are quoted. Open the pricing pages for EKS, EC2, NAT gateway and Elastic Load Balancing, choose Asia Pacific (Mumbai), and check them yourself.

- **EKS control plane:** lab-eks is charged for every hour it exists, even with nothing running on it. This is the biggest item.
- **Nodes:** the two t3.medium nodes, their EBS volumes and public IPv4 addresses (none here, nodes are private) are charged per hour.
- **NAT gateway:** charged per hour plus per GB. Image pulls and Argo CD's Git fetches go through it.
- **Load balancers:** each ALB is charged per hour. This guide uses port-forward for the Argo CD UI, so it adds no ALB unless you do the optional Step 15.
- **Helm and Argo CD:** free, open-source software. Argo CD runs as pods on your nodes.
- **ECR:** charts stored in ECR are charged per GB like images (tiny).

Build and practise in one sitting, and run the clean-up in Part E the same day. Remember: lab-eks costs money every hour it runs.

### 2. Before you start

1. lab-eks is running and kubectl works: kubectl get nodes shows two nodes in Ready (ECS and EKS guide, Steps 16 and 17).
2. The AWS Load Balancer Controller is installed (ECS and EKS guide, Step 19). Only needed for the Ingress parts.
3. The myapp image is in ECR: aws ecr describe-images --repository-name myapp --region ap-south-1
4. A GitHub account, git on your laptop, and the myapp repository from the CI/CD guide.
5. If you deployed myapp by hand in the ECS and EKS guide (namespace myapp), remove it so it does not clash: kubectl delete -f myapp-eks.yaml

## Part A: Helm

### 3. What Helm is

Helm is the package manager for Kubernetes. Instead of keeping many YAML files with values typed into them, you keep one chart with placeholders, and fill in the placeholders per environment.

| Word | What it means |
| --- | --- |
| Chart | A folder (or a .tgz file) with templates for Kubernetes objects, default settings and a Chart.yaml that names and versions it. |
| Values | The settings that fill the templates: image tag, replica count, ports. Defaults live in values.yaml; you override them per environment. |
| Release | One installed copy of a chart in a namespace, with a name you choose. You can install the same chart many times. |
| Revision | Every install, upgrade or rollback of a release gets a new revision number, so you can go back. |
| Repository | A place to download charts from: a classic HTTP repo (helm repo add) or an OCI registry such as ECR or GitHub's ghcr.io. |
| Template | A YAML file with Go template code in double curly braces, such as {{ .Values.image.tag }}. Helm renders it into plain YAML. |

Helm stores each release's history as a Secret in the release's namespace. Helm 4 uses server-side apply for new releases, waits on resources using their real status, and renamed two flags: --atomic is now --rollback-on-failure and --force is now --force-replace (the old names still work with a warning).

### Step 4. Install Helm 4 on your laptop

You may already have Helm from the ECS and EKS guide. Check the version first:

```
helm version
```

If it shows v3, or Helm is missing, install Helm 4:

```
# Mac (Homebrew)
brew install helm
```

```
# Ubuntu (snap)
sudo snap install helm --classic
```

```
# Any Linux: download the release from the Helm GitHub releases page, then
tar -xzf helm-v4.3.3-linux-amd64.tar.gz
sudo install -m 0755 linux-amd64/helm /usr/local/bin/helm
helm version
```

Helm uses the same kubeconfig as kubectl, so it talks to whatever cluster kubectl talks to. Check with kubectl config current-context before you install anything.

### Step 5. Repositories and searching for charts

Classic chart repositories are added by name. Add the Argo project's repo (you meet it again in Part B) and look around:

```
helm repo add argo https://argoproj.github.io/argo-helm
helm repo update
helm repo list
helm search repo argo
helm search repo argo/argo-cd --versions | head
helm show chart argo/argo-cd
```

Many charts are now published in OCI registries instead, and are used by their full address with no repo add. The practice chart below, podinfo (a small demo web app), is one of them:

```
helm show chart oci://ghcr.io/stefanprodan/charts/podinfo
helm show values oci://ghcr.io/stefanprodan/charts/podinfo > podinfo-values.yaml
```

Read podinfo-values.yaml: every setting you can change is listed there with its default. Always read a chart's values before installing it.

### Step 6. Install, upgrade, roll back and uninstall

Practise the release life cycle with podinfo in its own namespace:

```
# 6.1 Install release "demo"
helm install demo oci://ghcr.io/stefanprodan/charts/podinfo \
  --namespace helm-lab --create-namespace \
  --set replicaCount=2 --wait
```

```
helm list -n helm-lab
kubectl -n helm-lab get pods,svc
```

```
# 6.2 Open it
kubectl -n helm-lab port-forward svc/demo-podinfo 9898:9898
```

Open http://localhost:9898, then stop port-forward with Ctrl+C.

```
# 6.3 Upgrade: change settings
helm upgrade demo oci://ghcr.io/stefanprodan/charts/podinfo -n helm-lab \
  --reuse-values --set ui.message="Hello from Helm" --set replicaCount=3 --wait
```

```
helm history demo -n helm-lab
helm get values demo -n helm-lab
helm get manifest demo -n helm-lab | head -40
```

```
# 6.4 Roll back to revision 1
helm rollback demo 1 -n helm-lab --wait
helm history demo -n helm-lab
```

```
# 6.5 Uninstall
helm uninstall demo -n helm-lab
kubectl delete namespace helm-lab
```

What to notice:

- **helm history** shows revisions 1, 2 and 3. The rollback did not delete revision 2; it made revision 3 as a copy of revision 1.
- **--reuse-values** keeps the values from the last revision and adds your new --set values. Without it, an upgrade starts from the chart's defaults plus only what you pass now.
- **helm upgrade --install** installs the release if it does not exist and upgrades it if it does. Pipelines use this form so the same command works every time.
- **--wait** makes Helm wait until pods are ready. Add --rollback-on-failure so a failed upgrade rolls itself back, and --timeout 5m to change the wait time.
- **Pin a version** in real use with --version, for example --version 6.9.0, so the same command gives the same result next month.

### Step 7. How values are combined

From lowest to highest priority:

1. The chart's own values.yaml.
2. Each file passed with -f (or --values), in the order you give them. A later file wins.
3. Each --set or --set-string, in order. These win over files.

```
helm upgrade --install myapp ./myapp -n myapp-dev \
  -f myapp/values.yaml -f myapp/values-dev.yaml --set image.tag=1.1
```

Keep real settings in files committed to Git and use --set only for quick tests. Never put passwords in values files; Part D shows where secrets go.

### Step 8. Write your own chart for myapp

**8.1 Create the chart skeleton.** In a new folder for your GitOps repository (Part B uses it):

```bash
mkdir -p ~/myapp-deploy/charts && cd ~/myapp-deploy/charts
helm create myapp
cd myapp
rm -rf templates/tests templates/httproute.yaml
ls templates
```

helm create makes a working example chart. Keep templates/\_helpers.tpl (shared name and label snippets) and templates/serviceaccount.yaml, and replace the other files with the ones below. If ls shows a file not listed in this step (newer Helm versions add some), delete it, because it may read settings your values.yaml does not have.

**8.2 Chart.yaml.** version is the chart's own version (bump it when you change templates). appVersion is the app version shown in helm list.

```
apiVersion: v2
name: myapp
description: myapp web service for the AWS lab
type: application
version: 0.1.0
appVersion: "1.0"
```

**8.3 values.yaml** (defaults for every environment):

```
replicaCount: 2
```

```
image:
  repository: 123456789012.dkr.ecr.ap-south-1.amazonaws.com/myapp
  tag: "1.0"
  pullPolicy: IfNotPresent
```

```
containerPort: 3000
```

```
env:
  PORT: "3000"
```

```
serviceAccount:
  create: true
  automount: true
  annotations: {}
  name: ""
```

```
service:
  type: ClusterIP
  port: 80
```

```
ingress:
  enabled: false
  groupName: lab
  certificateArn: ""
  host: ""
```

```
resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    memory: 256Mi
```

```
autoscaling:
  enabled: false
  minReplicas: 2
  maxReplicas: 6
  targetCPUUtilizationPercentage: 60
```

```
podDisruptionBudget:
  enabled: true
  minAvailable: 1
```

**8.4 templates/deployment.yaml.** The helpers myapp.fullname, myapp.labels, myapp.selectorLabels and myapp.serviceAccountName come from \_helpers.tpl. replicas is left out when autoscaling is on, so the HPA and Helm (or Argo CD) do not fight over it.

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "myapp.fullname" . }}
  labels:
    {{- include "myapp.labels" . | nindent 4 }}
spec:
  {{- if not .Values.autoscaling.enabled }}
  replicas: {{ .Values.replicaCount }}
  {{- end }}
  selector:
    matchLabels:
      {{- include "myapp.selectorLabels" . | nindent 6 }}
  template:
    metadata:
      labels:
        {{- include "myapp.selectorLabels" . | nindent 8 }}
    spec:
      serviceAccountName: {{ include "myapp.serviceAccountName" . }}
      topologySpreadConstraints:
        - maxSkew: 1
          topologyKey: topology.kubernetes.io/zone
          whenUnsatisfiable: ScheduleAnyway
          labelSelector:
            matchLabels:
              {{- include "myapp.selectorLabels" . | nindent 14 }}
      containers:
        - name: {{ .Chart.Name }}
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}"
          imagePullPolicy: {{ .Values.image.pullPolicy }}
          ports:
            - name: http
              containerPort: {{ .Values.containerPort }}
          env:
            {{- range $name, $value := .Values.env }}
            - name: {{ $name }}
              value: {{ $value | quote }}
            {{- end }}
          readinessProbe:
            httpGet: { path: /health, port: http }
            periodSeconds: 5
          livenessProbe:
            httpGet: { path: /health, port: http }
            periodSeconds: 15
          resources:
            {{- toYaml .Values.resources | nindent 12 }}
```

**8.5 templates/service.yaml:**

```
apiVersion: v1
kind: Service
metadata:
  name: {{ include "myapp.fullname" . }}
  labels:
    {{- include "myapp.labels" . | nindent 4 }}
spec:
  type: {{ .Values.service.type }}
  selector:
    {{- include "myapp.selectorLabels" . | nindent 4 }}
  ports:
    - name: http
      port: {{ .Values.service.port }}
      targetPort: http
```

**8.6 templates/ingress.yaml** (only created when ingress.enabled is true; it joins the shared lab ALB from the ECS and EKS guide):

```json
{{- if .Values.ingress.enabled }}
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: {{ include "myapp.fullname" . }}
  labels:
    {{- include "myapp.labels" . | nindent 4 }}
  annotations:
    alb.ingress.kubernetes.io/scheme: internet-facing
    alb.ingress.kubernetes.io/target-type: ip
    alb.ingress.kubernetes.io/healthcheck-path: /health
    alb.ingress.kubernetes.io/group.name: {{ .Values.ingress.groupName }}
    {{- if .Values.ingress.certificateArn }}
    alb.ingress.kubernetes.io/certificate-arn: {{ .Values.ingress.certificateArn }}
    alb.ingress.kubernetes.io/listen-ports: '[{"HTTP": 80}, {"HTTPS": 443}]'
    alb.ingress.kubernetes.io/ssl-redirect: "443"
    {{- end }}
spec:
  ingressClassName: alb
  rules:
    - http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: {{ include "myapp.fullname" . }}
                port:
                  number: {{ .Values.service.port }}
      {{- with .Values.ingress.host }}
      host: {{ . }}
      {{- end }}
{{- end }}
```

**8.7 templates/hpa.yaml and templates/pdb.yaml:**

```json
{{- if .Values.autoscaling.enabled }}
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: {{ include "myapp.fullname" . }}
  labels:
    {{- include "myapp.labels" . | nindent 4 }}
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: {{ include "myapp.fullname" . }}
  minReplicas: {{ .Values.autoscaling.minReplicas }}
  maxReplicas: {{ .Values.autoscaling.maxReplicas }}
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: {{ .Values.autoscaling.targetCPUUtilizationPercentage }}
{{- end }}
```

```json
{{- if .Values.podDisruptionBudget.enabled }}
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: {{ include "myapp.fullname" . }}
  labels:
    {{- include "myapp.labels" . | nindent 4 }}
spec:
  minAvailable: {{ .Values.podDisruptionBudget.minAvailable }}
  selector:
    matchLabels:
      {{- include "myapp.selectorLabels" . | nindent 6 }}
{{- end }}
```

**8.8 templates/NOTES.txt** (the text Helm prints after an install; replace the generated one, which reads settings this chart does not have):

```
myapp {{ .Values.image.tag }} is deployed as {{ include "myapp.fullname" . }} in namespace {{ .Release.Namespace }}.
Test it: kubectl -n {{ .Release.Namespace }} port-forward svc/{{ include "myapp.fullname" . }} 8080:{{ .Values.service.port }}
```

templates/serviceaccount.yaml stays as helm create made it; it reads the serviceAccount settings in values.yaml. The HPA needs metrics-server on the cluster (ECS and EKS guide, Step 23).

**8.9 Values per environment.** Put them next to values.yaml inside the chart folder, so Argo CD can find them in Part B:

values-dev.yaml:

```
replicaCount: 1
image:
  tag: "1.0"
podDisruptionBudget:
  enabled: false
```

values-prod.yaml:

```
image:
  tag: "1.0"
ingress:
  enabled: true
  # host: app.example.com
  # certificateArn: arn:aws:acm:ap-south-1:123456789012:certificate/xxxx
autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 4
resources:
  requests:
    cpu: 200m
    memory: 256Mi
  limits:
    memory: 512Mi
```

Only what differs from values.yaml goes in these files. Dev runs one copy with no load balancer; prod gets the Ingress, autoscaling and bigger resources.

### Step 9. Check the chart before you install it

```bash
cd ~/myapp-deploy/charts
```

```
# Find mistakes in templates and YAML
helm lint myapp -f myapp/values-dev.yaml
helm lint myapp -f myapp/values-prod.yaml
```

```
# Show the plain YAML Helm would send, without touching the cluster
helm template myapp ./myapp -n myapp-dev -f myapp/values-dev.yaml
helm template myapp ./myapp -n myapp-prod -f myapp/values-prod.yaml | less
```

```
# Ask the cluster to check it too (API validation, no changes)
helm install myapp ./myapp -n myapp-dev --create-namespace \
  -f myapp/values-dev.yaml --dry-run=server
```

Read the helm template output once from top to bottom: it is exactly what lands in the cluster. Most chart bugs are wrong indentation from nindent, which helm template shows at once.

**helm diff** (a plugin) shows what an upgrade would change, line by line. Helm 4 checks plugin signatures by default, so install it from the release file, not the Git address. Follow the steps in the helm-diff README on GitHub (import the signing key, then install the release .tgz), for example:

```
helm plugin install https://github.com/databus23/helm-diff/releases/latest/download/helm-diff-linux-amd64.tgz
helm diff upgrade myapp ./myapp -n myapp-dev -f myapp/values-dev.yaml
```

Use helm-diff-macos-arm64.tgz (or the file for your system) on a Mac. Argo CD shows the same kind of diff in its UI, so helm diff matters most when you run Helm by hand.

### Step 10. Install your chart by hand once

Before Argo CD takes over, install it with Helm once so you see it work:

```
helm upgrade --install myapp ./myapp -n myapp-dev --create-namespace \
  -f myapp/values-dev.yaml --wait --rollback-on-failure --timeout 5m
```

```bash
kubectl -n myapp-dev get deploy,pods,svc
kubectl -n myapp-dev port-forward svc/myapp 8080:80
```

Open http://localhost:8080, then Ctrl+C. Try a new image tag that exists in ECR with --set image.tag=TAG and watch the rolling update, then roll back with helm rollback myapp -n myapp-dev.

Now remove it, because Argo CD will install it in Part B (Helm and Argo CD should not both manage the same release):

```
helm uninstall myapp -n myapp-dev
kubectl delete namespace myapp-dev
```

### Step 11. Push the chart to ECR as an OCI artifact (optional)

Sharing a versioned chart, for other teams or other clusters, works best from a registry. ECR stores Helm charts the same way it stores images. Use a separate repository under charts/ so the chart never mixes with the immutable myapp image repository.

```
# 11.1 Create the repository (once)
aws ecr create-repository --repository-name charts/myapp \
  --image-tag-mutability IMMUTABLE --region ap-south-1
```

```
# 11.2 Log Helm in to ECR (the token lasts 12 hours). Domain only, no https://
aws ecr get-login-password --region ap-south-1 | helm registry login \
  --username AWS --password-stdin 123456789012.dkr.ecr.ap-south-1.amazonaws.com
```

```
# 11.3 Package and push
cd ~/myapp-deploy/charts
helm package myapp
helm push myapp-0.1.0.tgz oci://123456789012.dkr.ecr.ap-south-1.amazonaws.com/charts
```

```
# 11.4 Use it from anywhere that is logged in
helm show chart oci://123456789012.dkr.ecr.ap-south-1.amazonaws.com/charts/myapp --version 0.1.0
helm install myapp oci://123456789012.dkr.ecr.ap-south-1.amazonaws.com/charts/myapp \
  --version 0.1.0 -n myapp-dev --create-namespace
```

The chart name (myapp) plus the path after the registry (charts) must match the ECR repository name charts/myapp, or the push fails with "repository does not exist". The repository is immutable, so bump version in Chart.yaml before every push. Delete the test release afterwards with helm uninstall myapp -n myapp-dev.

In CI, the deploy role needs ecr:GetAuthorizationToken plus push actions on the charts/myapp repository, the same as for images in the CI/CD guide. This guide's Argo CD setup reads the chart from Git, which is simpler; Argo CD can also read OCI charts from ECR, but the 12-hour ECR token then needs refreshing, so leave that for later.

## Part B: Argo CD and GitOps

### 12. What GitOps is, and when to use it

GitOps means Git holds the desired state of the cluster, and a controller inside the cluster keeps the real state equal to it.

- **How a change ships:** you (or CI) commit to the GitOps repository, for example a new image tag. Argo CD notices, renders the chart and applies it. Nobody runs kubectl apply or helm upgrade against production.
- **Drift is fixed:** if someone edits the cluster by hand, Argo CD shows OutOfSync and, with self-heal on, puts Git's version back.
- **Pull, not push:** CI never needs cluster credentials. Argo CD runs inside lab-eks and pulls from GitHub, so there is no EKS admin key in GitHub.
- **History and rollback:** every change is a Git commit with an author and a message. Rolling back is a git revert.

Use it when you run Kubernetes for more than a quick test, have more than one environment or more than one person, or want an audit trail. It is overkill for a single throwaway cluster, and it does not replace CI: CI still tests and builds the image.

| Word | What it means |
| --- | --- |
| Application | An Argo CD object that says: take this path in this Git repo (or this chart), and keep it deployed in this cluster and namespace. |
| Project (AppProject) | A group of applications with limits: which repos they may use and which clusters and namespaces they may deploy to. |
| Sync | Applying Git's state to the cluster. Sync status is Synced or OutOfSync. |
| Health | Whether the deployed objects work: Healthy, Progressing, Degraded, Suspended or Missing. |
| Auto-sync, prune, self-heal | Sync on every Git change; delete objects removed from Git; undo changes made by hand in the cluster. |
| App of apps | One Application whose folder contains more Application files, so one sync creates all your apps. |
| ApplicationSet | A generator that creates many Applications from one template (per cluster, per folder, per pull request). |

### Step 13. Install Argo CD on lab-eks

Use the pinned version you checked (3.6.6 on December 15, 2026; use the newest stable release on the Argo CD GitHub releases page):

```bash
kubectl config current-context # must be lab-eks
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.6/manifests/install.yaml
```

```bash
kubectl -n argocd get pods -w
```

--server-side is needed because some Argo CD CRDs are too big for normal kubectl apply. Wait until all pods are Running (about 2 minutes): argocd-server, argocd-repo-server, argocd-application-controller, argocd-applicationset-controller, argocd-redis, argocd-dex-server and argocd-notifications-controller.

**Other ways to install:** the Argo CD Helm chart (helm install argocd argo/argo-cd -n argocd --create-namespace, settings in values), or the managed Argo CD capability that Amazon EKS offers, where AWS runs and upgrades Argo CD for you (check its pricing page first). Installing it yourself once is the best way to learn the parts.

### Step 14. Install the CLI and log in

```
# Mac
brew install argocd
```

```
# Linux (x86_64)
curl -sSL -o argocd https://github.com/argoproj/argo-cd/releases/download/v3.6.6/argocd-linux-amd64
sudo install -m 0555 argocd /usr/local/bin/argocd && rm argocd
argocd version --client
```

Open the API server on your laptop with port-forward (no load balancer, no cost). Keep this running in its own terminal:

```bash
kubectl port-forward svc/argocd-server -n argocd 8080:443
```

Get the first admin password and log in:

```
argocd admin initial-password -n argocd
argocd login localhost:8080 --username admin --insecure
argocd account update-password
kubectl -n argocd delete secret argocd-initial-admin-secret
```

--insecure is needed because the default install uses a self-signed certificate; only use it with port-forward. Open https://localhost:8080 in the browser, accept the certificate warning, and sign in as admin with your new password.

**The UI in one minute:** the Applications page shows a tile per app with its Sync and Health status. Opening an app shows a tree of every object (Deployment, ReplicaSet, pods, Service), with live logs and events per pod, a Diff button (Git against cluster), a History and Rollback list, and Sync and Refresh buttons. Settings holds repositories, projects, clusters and accounts.

### Step 15. Optional: reach the UI through the lab ALB

Port-forward is enough for the lab. If you want a URL, put Argo CD behind the shared lab ALB with HTTPS from ACM, and let the ALB end TLS:

```
# Let argocd-server serve plain HTTP behind the ALB
kubectl -n argocd patch configmap argocd-cmd-params-cm \
  --type merge -p '{"data":{"server.insecure":"true"}}'
kubectl -n argocd rollout restart deployment argocd-server
```

Save as argocd-ingress.yaml, with your certificate ARN, host name and your own public IP:

```
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: argocd
  namespace: argocd
  annotations:
    alb.ingress.kubernetes.io/scheme: internet-facing
    alb.ingress.kubernetes.io/target-type: ip
    alb.ingress.kubernetes.io/group.name: lab
    alb.ingress.kubernetes.io/listen-ports: '[{"HTTPS": 443}]'
    alb.ingress.kubernetes.io/certificate-arn: arn:aws:acm:ap-south-1:123456789012:certificate/xxxx
    alb.ingress.kubernetes.io/backend-protocol: HTTP
    alb.ingress.kubernetes.io/healthcheck-path: /healthz
    alb.ingress.kubernetes.io/inbound-cidrs: 203.0.113.10/32
spec:
  ingressClassName: alb
  rules:
    - host: argocd.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: argocd-server
                port:
                  number: 80
```

Apply it, point a Route 53 record at the ALB (Route 53 guide), and log in with argocd login argocd.example.com --grpc-web (the CLI needs --grpc-web through an ALB). inbound-cidrs keeps the login page closed to everyone but your IP. Never expose Argo CD to the whole internet with the admin account still on.

### Step 16. Create the GitOps repository myapp-deploy

Keep app code and deploy settings in two repositories: myapp (code, tests, Dockerfile, from the CI/CD guide) and myapp-deploy (what runs where). CI then commits only to myapp-deploy, and a deploy change never starts a new build.

1. On github.com, New repository, name myapp-deploy, Private, no README, Create repository.
2. Add the app-of-apps folder (you fill it in Step 21) and push the chart from Part A:

```bash
cd ~/myapp-deploy
mkdir -p apps
printf "*.tgz\n" > .gitignore
git init -b main
git add .
git commit -m "Add myapp Helm chart"
git remote add origin git@github.com:YOUR-GITHUB-USER/myapp-deploy.git
git push -u origin main
```

Your repository now looks like this:

```
myapp-deploy/
  apps/ # Argo CD Application files (Step 21)
  charts/myapp/
    Chart.yaml
    values.yaml
    values-dev.yaml
    values-prod.yaml
    templates/
```

### Step 17. Give Argo CD read access to the repository

Argo CD needs to read the private repository. A deploy key is an SSH key that works for one repository only, read only.

```bash
ssh-keygen -t ed25519 -N "" -C "argocd-lab-eks" -f ~/.ssh/argocd_myapp_deploy
cat ~/.ssh/argocd_myapp_deploy.pub
```

1. GitHub, myapp-deploy, Settings, Deploy keys, Add deploy key.
2. Title: argocd lab-eks. Key: paste the .pub line. Leave Allow write access off. Add key.
3. Register the private key with Argo CD:

```
argocd repo add git@github.com:YOUR-GITHUB-USER/myapp-deploy.git \
  --ssh-private-key-path ~/.ssh/argocd_myapp_deploy
argocd repo list
```

STATUS Successful means Argo CD can read it. Argo CD stores the key as a Secret in the argocd namespace. Keep the private key file on your laptop safe or delete it; you can always make a new one.

### Step 18. Create the project lab

The default project allows any repo and any namespace. A project limits what its apps can do. Save as apps/project-lab.yaml in myapp-deploy:

```
apiVersion: argoproj.io/v1alpha1
kind: AppProject
metadata:
  name: lab
  namespace: argocd
spec:
  description: AWS lab apps
  sourceRepos:
    - git@github.com:YOUR-GITHUB-USER/myapp-deploy.git
  destinations:
    - server: https://kubernetes.default.svc
      namespace: myapp-dev
    - server: https://kubernetes.default.svc
      namespace: myapp-prod
  clusterResourceWhitelist:
    - group: ""
      kind: Namespace
  namespaceResourceWhitelist:
    - group: "*"
      kind: "*"
```

```bash
kubectl apply -f apps/project-lab.yaml
argocd proj get lab
```

https://kubernetes.default.svc means "the cluster Argo CD runs in". Apps in lab can now only deploy from myapp-deploy into myapp-dev or myapp-prod, and the only cluster-wide object they may create is a Namespace.

### Step 19. Your first Application: myapp-dev

Save as apps/myapp-dev.yaml:

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: myapp-dev
  namespace: argocd
  finalizers:
    - resources-finalizer.argocd.argoproj.io
spec:
  project: lab
  source:
    repoURL: git@github.com:YOUR-GITHUB-USER/myapp-deploy.git
    targetRevision: main
    path: charts/myapp
    helm:
      releaseName: myapp
      valueFiles:
        - values-dev.yaml
  destination:
    server: https://kubernetes.default.svc
    namespace: myapp-dev
  syncPolicy:
    syncOptions:
      - CreateNamespace=true
```

```bash
kubectl apply -f apps/myapp-dev.yaml
argocd app get myapp-dev # OutOfSync, Missing: nothing deployed yet
argocd app diff myapp-dev # what a sync would create
argocd app sync myapp-dev
argocd app wait myapp-dev --health --timeout 300
kubectl -n myapp-dev get deploy,pods,svc
```

In the UI the tile turns Synced and Healthy, and the tree shows the Deployment, ReplicaSet, pod and Service. The finalizer line makes Argo CD delete the app's objects from the cluster when you delete the Application.

The same with the CLI, if you prefer (it creates the same object; keep the YAML file in Git anyway):

```
argocd app create myapp-dev --project lab \
  --repo git@github.com:YOUR-GITHUB-USER/myapp-deploy.git --revision main \
  --path charts/myapp --values values-dev.yaml --release-name myapp \
  --dest-server https://kubernetes.default.svc --dest-namespace myapp-dev \
  --sync-option CreateNamespace=true
```

**Argo CD and Helm together:** Argo CD runs helm template to render the chart, then applies the YAML itself. So helm list -n myapp-dev shows nothing, and you never run helm upgrade or helm rollback on this app. Argo CD's History tab and Git take their place.

### Step 20. Sync policies: auto-sync, prune and self-heal

Turn on automatic sync in apps/myapp-dev.yaml:

```
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
      - PruneLast=true
    retry:
      limit: 3
      backoff:
        duration: 10s
        factor: 2
        maxDuration: 2m
```

```bash
kubectl apply -f apps/myapp-dev.yaml
```

| Setting | What it does |
| --- | --- |
| automated | Syncs on its own when Git changes. Argo CD checks Git every 3 minutes by default; a GitHub webhook makes it instant. |
| prune: true | Deletes objects from the cluster when you delete them from Git. Off by default, as a safety catch. |
| selfHeal: true | Puts Git's version back when someone changes the cluster by hand. |
| PruneLast=true | Deletes removed objects only after the new ones are healthy. |
| CreateNamespace=true | Creates the destination namespace if missing. |
| ServerSideApply=true | Uses server-side apply; useful for big objects such as CRDs. |
| retry | Retries a failed sync with growing waits. |

**Test self-heal (drift):**

```bash
kubectl -n myapp-dev scale deployment myapp --replicas=3
kubectl -n myapp-dev get pods -w
```

Within seconds Argo CD scales it back to 1, because Git says 1. To change it for real, change values-dev.yaml and push.

**Test a Git change:** set replicaCount: 2 in charts/myapp/values-dev.yaml, commit and push. Within 3 minutes (or click Refresh) the app goes OutOfSync, then syncs, and a second pod starts.

**Sync waves** order objects inside one sync: add the annotation argocd.argoproj.io/sync-wave: "-1" to something that must exist first (a ConfigMap or a database migration Job); lower numbers go first.

### Step 21. Prod and the app of apps

**21.1 myapp-prod.** Save as apps/myapp-prod.yaml. It is the same as dev with values-prod.yaml and its own namespace. Auto-sync is on, but prod only changes when you merge a pull request that changes values-prod.yaml, so the pull request is your approval step.

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: myapp-prod
  namespace: argocd
  finalizers:
    - resources-finalizer.argocd.argoproj.io
spec:
  project: lab
  source:
    repoURL: git@github.com:YOUR-GITHUB-USER/myapp-deploy.git
    targetRevision: main
    path: charts/myapp
    helm:
      releaseName: myapp
      valueFiles:
        - values-prod.yaml
  destination:
    server: https://kubernetes.default.svc
    namespace: myapp-prod
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
      - PruneLast=true
```

**21.2 The root app.** Instead of running kubectl apply for every Application, make one Application that watches the apps folder. Save as root.yaml at the top of myapp-deploy (outside apps, so it does not manage itself):

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: root
  namespace: argocd
spec:
  project: default
  source:
    repoURL: git@github.com:YOUR-GITHUB-USER/myapp-deploy.git
    targetRevision: main
    path: apps
  destination:
    server: https://kubernetes.default.svc
    namespace: argocd
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
```

```bash
cd ~/myapp-deploy
git add apps root.yaml
git commit -m "Add Argo CD apps: project lab, myapp-dev, myapp-prod, root"
git push
kubectl apply -f root.yaml
argocd app list
```

argocd app list now shows root, myapp-dev and myapp-prod. From here on, adding an app means adding a file to apps/ and pushing; removing the file removes the app (and, through its finalizer, its objects). root uses the default project because it creates Application and AppProject objects in argocd, which project lab is not allowed to do.

The prod Ingress joins the shared lab ALB. Find its address with kubectl -n myapp-prod get ingress, and open it in the browser (point your Route 53 record at it, as in the Route 53 guide).

**ApplicationSet**, for later: when you have many similar apps (one per environment, per cluster or per folder), one ApplicationSet with a Git directory or list generator can create them all from a template, instead of one file each.

### Step 22. Roll back

**The GitOps way (recommended):** undo the commit that caused the problem. Argo CD deploys the previous state like any other change, and the history stays honest.

```bash
cd ~/myapp-deploy
git log --oneline -5 -- charts/myapp/values-prod.yaml
git revert COMMIT_ID
git push
```

**The emergency way:** Argo CD can redeploy an earlier synced revision from its History, but only while auto-sync is off for that app (otherwise it would sync straight back to Git):

```
argocd app set myapp-prod --sync-policy none
argocd app history myapp-prod
argocd app rollback myapp-prod HISTORY_ID
```

Then fix Git (revert or a new commit), and turn auto-sync back on with argocd app set myapp-prod --sync-policy automated --auto-prune --self-heal. While auto-sync is off the app shows OutOfSync, which is your reminder.

## Part C: From CI to the cluster

### Step 23. Image updates: CI bumps the tag in Git

In the CI/CD guide, the build job pushes myapp:COMMIT_ID to ECR and outputs image_tag. For EKS with Argo CD, add one job that writes that tag into values-dev.yaml in myapp-deploy. CI never touches the cluster; Argo CD sees the commit and rolls out the new image.

**23.1 A token that can write only to myapp-deploy.** GitHub, your profile, Settings, Developer settings, Personal access tokens, Fine-grained tokens, Generate new token:

1. Name: myapp-ci-gitops. Expiration: 90 days (set a reminder to renew it).
2. Repository access: Only select repositories, myapp-deploy.
3. Permissions, Repository permissions: Contents, Read and write. Nothing else.
4. Generate, copy the token.
5. In the myapp repository (the app code), Settings, Secrets and variables, Actions, Secrets tab, New repository secret: name GITOPS_TOKEN, paste the token.

**23.2 Add the job to .github/workflows/deploy.yml** in the myapp repository, after the build job. If you deploy only to EKS now, remove the old deploy job (SSM to app-private) or leave it for the EC2 lab.

```
  update-gitops:
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 10
    concurrency:
      group: gitops-dev
      cancel-in-progress: false
    steps:
      - name: Check out myapp-deploy
        uses: actions/checkout@v7
        with:
          repository: YOUR-GITHUB-USER/myapp-deploy
          token: ${{ secrets.GITOPS_TOKEN }}
          path: myapp-deploy
```

```
      - name: Set the new image tag for dev
        working-directory: myapp-deploy
        env:
          TAG: ${{ needs.build.outputs.image_tag }}
        run: |
          yq -i '.image.tag = strenv(TAG)' charts/myapp/values-dev.yaml
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add charts/myapp/values-dev.yaml
          if git diff --cached --quiet; then echo "Tag already set"; exit 0; fi
          git commit -m "myapp dev: image $TAG"
          git push
```

yq is installed on GitHub's ubuntu-latest runners. The tag goes through env: (not straight into run:), as in the CI/CD guide. The concurrency group stops two runs from pushing to myapp-deploy at the same moment.

**23.3 Watch it flow:** merge a change into myapp's main. Actions builds and pushes the image, then update-gitops commits "myapp dev: image abc123def456" to myapp-deploy. Within 3 minutes Argo CD syncs myapp-dev and the pods roll to the new image. In the Argo CD UI the app's History shows the Git commit that caused each sync.

**23.4 Promote to prod by pull request.** When dev looks good, change image.tag in charts/myapp/values-prod.yaml to the same tag on a branch, open a pull request in myapp-deploy and merge it. Protect myapp-deploy's main with a ruleset that requires a pull request (CI/CD guide, Step 4), so nothing reaches prod without review.

**23.5 Faster sync with a webhook (optional).** Argo CD checks Git every 3 minutes. A GitHub webhook to https://argocd.example.com/api/webhook makes it sync at once, but it only works if Step 15's URL is reachable from GitHub, so with inbound-cidrs set to your IP it will not. For the lab, click Refresh or wait.

**Other ways to update images:** Argo CD Image Updater (a separate add-on) watches ECR for new tags and writes them back to Git itself, so CI does not need a token for myapp-deploy. Kargo goes further with promotion stages. Start with the CI job above; it is the easiest to understand and debug.

## Part D: Secrets and access control

### 24. Secrets: what not to put in Git

Never commit a password, API key or database URL with a password to myapp-deploy, even in a private repository: Git keeps it forever in its history. Choose one of these:

| Option | How it works | Good for |
| --- | --- | --- |
| External Secrets Operator (recommended for you) | The secret stays in AWS Secrets Manager (your Secrets Manager guide). An ExternalSecret object in Git says which secret to copy; the operator creates the Kubernetes Secret and keeps it updated. | AWS-based teams; rotation in Secrets Manager reaches the pods. |
| Sealed Secrets | You encrypt a Secret with the cluster's public key; only the controller in the cluster can decrypt it. The encrypted file goes in Git. | No cloud secret store; one cluster. |
| SOPS with AWS KMS | Values files are encrypted with a KMS key; a plugin decrypts them while Argo CD renders the chart. | Teams already using SOPS; needs an Argo CD plugin. |
| Secrets Store CSI Driver | Mounts Secrets Manager values into pods as files, without a Kubernetes Secret. | Apps that read secrets from files. |

**External Secrets Operator, in short:**

1. Install it with Helm (it gets its own Application in apps/ later, or install it once by hand): helm repo add external-secrets https://charts.external-secrets.io, then helm install external-secrets external-secrets/external-secrets -n external-secrets --create-namespace. Check the chart's newest version first.
2. Give its service account read access to your secrets with Pod Identity (ECS and EKS guide, Step 21): a policy that allows secretsmanager:GetSecretValue and secretsmanager:DescribeSecret only on arn:aws:secretsmanager:ap-south-1:123456789012:secret:lab/\*, associated with namespace external-secrets, service account external-secrets.
3. In Secrets Manager, create a secret named lab/myapp with keys such as DB_PASSWORD (Secrets Manager guide).
4. Add a store and an ExternalSecret to the chart (or to Git next to it):

```
apiVersion: external-secrets.io/v1
kind: ClusterSecretStore
metadata:
  name: aws-secrets-manager
spec:
  provider:
    aws:
      service: SecretsManager
      region: ap-south-1
---
apiVersion: external-secrets.io/v1
kind: ExternalSecret
metadata:
  name: myapp-secrets
  namespace: myapp-dev
spec:
  refreshInterval: 1h
  secretStoreRef:
    kind: ClusterSecretStore
    name: aws-secrets-manager
  target:
    name: myapp-secrets
  dataFrom:
    - extract:
        key: lab/myapp
```

Then give the container the values with envFrom: - secretRef: name: myapp-secrets in the Deployment template. The ClusterSecretStore has no keys in it: the operator uses its own Pod Identity role. project lab must also allow these kinds, so add ClusterSecretStore (group external-secrets.io) to clusterResourceWhitelist if Argo CD manages it.

### 25. Access control (RBAC) basics

Argo CD has its own users and roles on top of Kubernetes RBAC. Three layers:

1. **Projects** (Step 18) limit what apps can deploy and where.
2. **Accounts:** local users, or single sign-on (SSO) through GitHub, Google or AWS IAM Identity Center with Dex or OIDC. SSO is the real-world choice; local users are fine for the lab.
3. **Policies** in the ConfigMap argocd-rbac-cm say which role can do what.

Add a read-only local user called dev:

```bash
kubectl -n argocd patch configmap argocd-cm --type merge \
  -p '{"data":{"accounts.dev":"login"}}'
```

```bash
kubectl -n argocd patch configmap argocd-rbac-cm --type merge -p '{"data":{
  "policy.default":"",
  "policy.csv":"p, role:lab-viewer, applications, get, lab/*, allow\np, role:lab-viewer, logs, get, lab/*, allow\ng, dev, role:lab-viewer\n"
}}'
```

```
argocd account update-password --account dev
argocd account list
```

Policy lines read: p, ROLE, RESOURCE, ACTION, PROJECT/APP, allow or deny. g, USER, ROLE puts a user in a role. Built-in roles are role:readonly and role:admin. Leaving policy.default empty means users get nothing unless a line gives it to them. To let a team sync only dev, add p, role:dev-team, applications, sync, lab/myapp-dev, allow.

Also: disable the admin user once you have SSO or another admin (admin.enabled: "false" in argocd-cm), and keep the argocd namespace off-limits to people who should not be Argo CD admins, because anyone who can edit Secrets there can change what Argo CD trusts.

## Part E: Clean-up, troubleshooting and reference

### 26. Clean-up

Order matters: delete apps first so their load balancers are removed, then Argo CD, then the cluster.

```
# Apps (finalizers delete their objects, including the prod Ingress ALB rule)
kubectl -n argocd delete application root
argocd app delete myapp-prod --yes
argocd app delete myapp-dev --yes
kubectl get ns myapp-dev myapp-prod # wait until both are gone
```

```
# Argo CD UI Ingress, if you made one (Step 15)
kubectl -n argocd delete ingress argocd
```

```
# Argo CD itself
kubectl delete -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.6/manifests/install.yaml
kubectl delete namespace argocd
```

```
# Helm practice leftovers
helm list -A
```

1. If you pushed the chart: aws ecr delete-repository --repository-name charts/myapp --force --region ap-south-1
2. GitHub: delete the deploy key on myapp-deploy, and revoke the token myapp-ci-gitops (Developer settings, Fine-grained tokens). Remove the GITOPS_TOKEN secret from myapp.
3. If you are done with EKS for today, delete lab-eks and everything with it, following Part C of the ECS and EKS guide (it costs money every hour it runs). Keep the myapp-deploy repository: next time, create the cluster, install Argo CD, apply root.yaml, and everything comes back.

### 27. Troubleshooting

| What you see | Usual cause and fix |
| --- | --- |
| Error: INSTALLATION FAILED: cannot re-use a name that is still in use | A release with that name exists in the namespace. Use helm upgrade --install, or helm uninstall first. Check helm list -n NAMESPACE -a. |
| UPGRADE FAILED: another operation (install/upgrade/rollback) is in progress | An earlier command was stopped halfway. helm history shows a pending revision; run helm rollback RELEASE LAST_GOOD_REVISION. |
| context deadline exceeded with --wait | Pods never became ready. kubectl describe pod and kubectl logs show why (image, probe, resources). Fix and upgrade again. |
| YAML parse error, or "mapping values are not allowed" | Wrong indentation in a template, usually a nindent number. Run helm template and look at the line it names. |
| Helm 4: conflict with field manager on upgrade | Something else (kubectl apply, Argo CD) also manages those fields. Let only one tool manage each release. |
| helm plugin install fails on verification | Helm 4 checks plugin signatures. Install from the release .tgz with the signing key, as in the plugin's README. |
| helm push: 401 Unauthorized, or name unknown: repository does not exist | The ECR login expired (12 hours) or the repository charts/myapp is missing or named differently. Log in again; create the repository. |
| Argo CD pods Pending after install | Nodes are full (t3.medium has a pod limit). kubectl -n argocd describe pod; add a node or remove test apps. |
| argocd login: connection refused | port-forward is not running, or stopped. Start it again in its own terminal. |
| Repo status Failed: authentication required or permission denied (publickey) | Deploy key not added on GitHub, wrong private key, or the repo URL in Argo CD differs (ssh vs https). Run argocd repo list and add it again. |
| App error: app is not permitted in project, or namespace not permitted | The repo or destination namespace is not in project lab. Add it to sourceRepos or destinations. |
| App stuck OutOfSync right after syncing | A field changed by a controller (an HPA's replicas, a webhook default). Leave replicas out when the HPA is on, or add ignoreDifferences for that field. |
| Health Degraded, pods ImagePullBackOff | The tag in values does not exist in ECR (typo, or CI pushed a different tag), or nodes cannot reach ECR. Check aws ecr describe-images. |
| Health Progressing for a long time | Readiness probe failing or Ingress waiting for the ALB. Open the object in the UI to see its events. |
| CI job: remote rejected or 403 on git push | GITOPS_TOKEN expired, is not for myapp-deploy, or lacks Contents write. Make a new token. |
| Rollback button greyed out or "rollback cannot be initiated when auto-sync is enabled" | Turn off auto-sync for that app first (Step 22), or roll back with git revert. |
| Deleting an Application hangs | Its finalizer waits for objects to be deleted, often an Ingress waiting for the load balancer controller. Check the controller is running; do not remove the finalizer unless you will delete the objects yourself. |

### 28. Related guides

- [**Kubernetes basics, step by step**](../05-containers/02-kubernetes-basics.md)**:** the objects your chart creates.
- [**ECS and EKS on AWS, step by step**](../05-containers/03-ecs-and-eks.md)**:** creating and deleting lab-eks, the load balancer controller, Pod Identity and metrics-server.
- [**CI/CD with GitHub Actions on AWS, step by step**](01-github-actions.md)**:** the build job and image tags that Part C plugs into.
- **Secrets Manager guide:** the secrets External Secrets Operator reads.
- **SSL and Route 53 guides:** the certificate and domain for the prod Ingress and the Argo CD URL.
- **CloudWatch guide:** Container Insights and alarms for the pods Argo CD deploys.

### 29. Quick reference

```
# Helm
helm repo add NAME URL && helm repo update
helm show values CHART > values.yaml
helm upgrade --install RELEASE CHART -n NS --create-namespace -f values-dev.yaml --wait --rollback-on-failure
helm list -n NS
helm history RELEASE -n NS
helm rollback RELEASE REVISION -n NS
helm uninstall RELEASE -n NS
helm lint ./myapp -f myapp/values-dev.yaml
helm template myapp ./myapp -f myapp/values-prod.yaml
helm package myapp && helm push myapp-0.1.0.tgz oci://123456789012.dkr.ecr.ap-south-1.amazonaws.com/charts
```

```
# Argo CD
kubectl port-forward svc/argocd-server -n argocd 8080:443
argocd login localhost:8080 --username admin --insecure
argocd app list
argocd app get myapp-dev
argocd app diff myapp-dev
argocd app sync myapp-dev
argocd app wait myapp-dev --health
argocd app history myapp-prod
argocd app set myapp-prod --sync-policy none
argocd app rollback myapp-prod HISTORY_ID
argocd repo list
argocd proj get lab
```

**Order to remember:** install Helm 4, practise install, upgrade, rollback and uninstall, write the myapp chart with values per environment, lint and template it, install it once by hand, push it to Git (and optionally ECR). Then install Argo CD on lab-eks, log in through port-forward, connect myapp-deploy with a deploy key, create project lab, create myapp-dev, turn on auto-sync, prune and self-heal, add myapp-prod and the root app, let CI bump the image tag in Git, promote to prod by pull request, keep secrets in Secrets Manager, and delete lab-eks the same day.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Jenkins](02-jenkins.md) · [Phase index](README.md) · [Next: AWS Lambda →](../07-serverless/01-lambda.md)

<!-- /github-only -->
