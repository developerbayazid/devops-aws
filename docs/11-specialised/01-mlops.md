<!-- github-only -->

[Home](../../README.md) / [Phase 11: Specialised topics](README.md) / MLOps on AWS

[← Previous: FinOps on AWS](../10-architecture-cost/02-finops.md) · [Phase index](README.md) · [Next: AIOps and agentic DevOps →](02-aiops-and-agentic-devops.md)

<!-- /github-only -->

# MLOps on AWS

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 1 of 2** in Phase 11: Specialised topics\
> **Know first:** Docker, CI/CD, and ECS and EKS.\
> **Cost warning:** this lab has resources that bill by the hour. Do the clean-up the same day.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Part A: What MLOps is](#part-a-what-mlops-is)
- [Part B: Train and track the model on your laptop](#part-b-train-and-track-the-model-on-your-laptop)
- [Part C: Data and models in S3](#part-c-data-and-models-in-s3)
- [Part D: Serve the model as a container](#part-d-serve-the-model-as-a-container)
- [Part E: Run the model behind lab-alb](#part-e-run-the-model-behind-lab-alb)
- [Part F: CI/CD with GitHub Actions](#part-f-cicd-with-github-actions)
- [Part G: Monitoring and retraining](#part-g-monitoring-and-retraining)
- [Part H: The managed path with SageMaker AI](#part-h-the-managed-path-with-sagemaker-ai)
- [Part I: Foundation models with Amazon Bedrock](#part-i-foundation-models-with-amazon-bedrock)
- [Costs and clean-up](#costs-and-clean-up)
- [Troubleshooting](#troubleshooting)
- [Quick reference](#quick-reference)
- [Related guides](#related-guides)

<!-- /github-only -->

This guide takes one small machine learning model from your laptop to a monitored service on AWS, the way a DevOps engineer would: version the data and the model, package the model as a container, deploy it with a pipeline, watch it in production and retrain it when the data changes. The second half shows the same flow with Amazon SageMaker AI, the managed path, and a short section on Amazon Bedrock for foundation models.

**Your lab:** everything runs in Mumbai (ap-south-1), in lab-vpc, behind lab-alb. The example account ID is 123456789012: replace it with yours. You need the AWS CLI v2, Docker, Python 3.12 and Git on your laptop.

**Guides this one builds on** (they are not repeated here): [Docker on AWS](../05-containers/01-docker.md), [CI/CD with GitHub Actions](../06-cicd-gitops/01-github-actions.md), [ECS and EKS](../05-containers/03-ecs-and-eks.md), [S3 and CloudFront](../03-storage-databases-monitoring/01-s3-and-cloudfront.md) and [CloudWatch monitoring](../03-storage-databases-monitoring/07-cloudwatch.md).

## Part A: What MLOps is

### MLOps compared with DevOps

MLOps is DevOps applied to software whose behaviour comes from data. You still build, test, deploy and monitor, but you now ship two extra artifacts, the data and the trained model, and the service can get worse without anyone changing the code.

| Topic | DevOps | MLOps |
| --- | --- | --- |
| What you version | Code and config | Code, config, training data and the model file |
| What a build produces | An image or a package | A trained model, its metrics, then an image that serves it |
| Tests | Unit and integration tests | The same, plus data checks and a quality gate on model metrics |
| How it breaks | A bad deploy or an outage | Also drift: the live data stops looking like the training data, and accuracy falls quietly |
| Rollback | Deploy the previous image | Deploy the previous model version, which needs a model registry |
| Monitoring | Latency, errors, saturation | The same, plus input data and prediction quality |

### The ML lifecycle

1. **Data:** collect, clean and store the data, with a version for every change.
2. **Train:** fit a model and record the run (parameters, metrics, the data version used).
3. **Evaluate:** compare the new model with the current one and stop if it is worse.
4. **Register:** store the approved model version in a registry.
5. **Deploy:** package and serve the model behind an API.
6. **Monitor:** watch latency, errors and drift in the live inputs.
7. **Retrain:** when drift or new data appears, go back to step 2.

### What you will build

- A wine classifier trained with scikit-learn, tracked with MLflow.
- An S3 bucket with versioning that holds the data and every model.
- One Docker image with a FastAPI app that serves the model, pushed to Amazon ECR.
- That image running on ECS Fargate behind lab-alb (or on app-private).
- A GitHub Actions pipeline that tests, trains, checks quality, builds and deploys.
- CloudWatch alarms on latency, errors and a simple data drift score, with a retraining trigger.
- The same model trained, registered and hosted with SageMaker AI.

## Part B: Train and track the model on your laptop

### Step 1: Set up the project

1. Create the project folder and a virtual environment:

```bash
mkdir mlops-lab && cd mlops-lab
mkdir -p app data model tests scripts .github/workflows
python3.12 -m venv .venv
source .venv/bin/activate
```

2. Create **requirements.txt** (what the container needs):

```
scikit-learn
pandas
numpy
joblib
fastapi
uvicorn
boto3
```

3. Create **requirements-dev.txt** (extra tools for your laptop and CI):

```
-r requirements.txt
mlflow
pytest
httpx
```

4. Install them:

```bash
pip install -r requirements-dev.txt
```

In a real project, pin exact versions (for example with pip freeze) so training and serving use the same scikit-learn. A model saved with one scikit-learn version may not load in another.

### Step 2: Prepare the data

The wine dataset ships with scikit-learn: 178 wines, 13 chemical measurements, 3 classes. Save it as a CSV so it behaves like real data you would store and version.

Create **scripts/prepare_data.py**:

```
from sklearn.datasets import load_wine

df = load_wine(as_frame=True).frame
df.to_csv("data/wine.csv", index=False)
print("rows:", len(df), "columns:", list(df.columns))
python scripts/prepare_data.py
```

### Step 3: Train with MLflow tracking

The training script trains the model, checks a quality gate, saves the model and a drift baseline, and logs the run to MLflow when you turn MLflow on. The same script runs on your laptop, in GitHub Actions and inside a SageMaker training job.

Create **app/train.py**:

```
import argparse, json, os
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

p = argparse.ArgumentParser()
p.add_argument("--data", default="data/wine.csv")
p.add_argument("--out", default="model")
p.add_argument("--max-depth", type=int, default=4)
p.add_argument("--n-estimators", type=int, default=200)
p.add_argument("--min-accuracy", type=float, default=0.90)
args = p.parse_args()

df = pd.read_csv(args.data)
X, y = df.drop(columns=["target"]), df["target"]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y)

model = RandomForestClassifier(n_estimators=args.n_estimators,
                               max_depth=args.max_depth, random_state=42)
model.fit(X_train, y_train)
pred = model.predict(X_test)
metrics = {"accuracy": accuracy_score(y_test, pred),
           "f1_macro": f1_score(y_test, pred, average="macro")}
print("metrics:", metrics)

# Drift baseline: 10 quantile bins per feature from the training data
baseline = {}
for col in X_train.columns:
    edges = np.unique(np.quantile(X_train[col], np.linspace(0, 1, 11)))
    counts, _ = np.histogram(X_train[col], bins=edges)
    baseline[col] = {"edges": edges.tolist(),
                     "props": (counts / counts.sum()).tolist()}

os.makedirs(args.out, exist_ok=True)
joblib.dump(model, os.path.join(args.out, "model.joblib"))
json.dump({"features": list(X.columns), **metrics},
          open(os.path.join(args.out, "metrics.json"), "w"), indent=2)
json.dump(baseline, open(os.path.join(args.out, "baseline.json"), "w"))

if os.environ.get("USE_MLFLOW") == "1":
    import mlflow, mlflow.sklearn
    mlflow.set_experiment("wine-classifier")
    with mlflow.start_run():
        mlflow.log_param("max_depth", args.max_depth)
        mlflow.log_param("n_estimators", args.n_estimators)
        mlflow.log_param("data", args.data)
        mlflow.log_param("data_version", os.environ.get("DATA_VERSION", "local"))
        mlflow.log_metrics(metrics)
        mlflow.sklearn.log_model(sk_model=model, name="model",
                                 registered_model_name="wine-classifier",
                                 input_example=X_test.head(2))

if metrics["accuracy"] < args.min_accuracy:
    raise SystemExit(f"Quality gate failed: accuracy {metrics['accuracy']:.3f}")
print("Quality gate passed")
```

1. Point MLflow at a local SQLite database, which also gives you a model registry:

```bash
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db
export USE_MLFLOW=1
```

2. Train three runs with different settings:

```bash
python app/train.py --max-depth 1
python app/train.py --max-depth 2
python app/train.py --max-depth 4
```

Each run prints its metrics and ends with "Quality gate passed". The last run's files are in the model folder: model.joblib, metrics.json and baseline.json.

### Step 4: Compare runs and use the model registry

1. Start the MLflow UI:

```
mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000
```

2. Open http://localhost:5000, choose the **wine-classifier** experiment, tick the three runs and choose **Compare**. You see max_depth next to accuracy and F1 for each run.
3. Open **Models**, then **wine-classifier**. Each run registered a new version (1, 2, 3).
4. Give the best version the alias **champion**. In the UI, open the version and add the alias, or run:

```bash
python - <<'EOF'
from mlflow import MlflowClient
MlflowClient().set_registered_model_alias("wine-classifier", "champion", "2")
EOF
```

5. Load the model by alias, which is how a deploy job asks for "the approved model" without knowing its number:

```bash
python - <<'EOF'
import mlflow.sklearn
m = mlflow.sklearn.load_model("models:/wine-classifier@champion")
print(m)
EOF
```

Aliases are named pointers to a version, such as champion, and they are the recommended way to mark an approved model. The older Staging and Production stages still appear in some MLflow pages. Rolling back means moving the champion alias to the previous version.

## Part C: Data and models in S3

### Step 5: Create a versioned bucket

1. Create the bucket in Mumbai (bucket names are global, so change the name if it is taken):

```bash
aws s3api create-bucket --bucket bayazid-mlops-lab-2026 \
  --region ap-south-1 \
  --create-bucket-configuration LocationConstraint=ap-south-1
```

2. Turn on versioning, so every overwrite keeps the old copy:

```bash
aws s3api put-bucket-versioning --bucket bayazid-mlops-lab-2026 \
  --versioning-configuration Status=Enabled
```

3. Check that Block Public Access is on (it is by default for new buckets):

```bash
aws s3api get-public-access-block --bucket bayazid-mlops-lab-2026
```

4. Use one layout and keep to it:

```
s3://bayazid-mlops-lab-2026/
  data/wine.csv                  training data (versioned by S3)
  data/incoming/                 new labelled data for retraining
  models/<git-sha>/model.joblib  one folder per pipeline run
  models/<git-sha>/metrics.json
  models/<git-sha>/baseline.json
  models/champion.json           which git-sha is live
  sagemaker/                     SageMaker training output
```

The [S3 and CloudFront guide](../03-storage-databases-monitoring/01-s3-and-cloudfront.md) covers bucket policies and lifecycle rules. A lifecycle rule that deletes noncurrent versions after 90 days keeps versioning from growing your bill.

### Step 6: Upload data and models, and read an old version

1. Upload the data and note the version ID S3 returns:

```bash
aws s3api put-object --bucket bayazid-mlops-lab-2026 \
  --key data/wine.csv --body data/wine.csv
```

2. List the versions of the file:

```bash
aws s3api list-object-versions --bucket bayazid-mlops-lab-2026 \
  --prefix data/wine.csv \
  --query 'Versions[].{id:VersionId,latest:IsLatest,date:LastModified}' --output table
```

3. Download an older version when you need to rebuild an old model exactly:

```bash
aws s3api get-object --bucket bayazid-mlops-lab-2026 \
  --key data/wine.csv --version-id YOUR_VERSION_ID old-wine.csv
```

4. Upload the model you trained:

```bash
aws s3 cp model/ s3://bayazid-mlops-lab-2026/models/manual-1/ --recursive
```

Record the data version ID with each training run (train.py logs DATA_VERSION to MLflow). That link between a model and the exact data it saw is what lets you explain or repeat any model later.

### Step 7 (optional): Use a managed MLflow App in SageMaker AI

Your local mlflow.db only lives on your laptop. SageMaker AI offers MLflow Apps, a serverless MLflow (the newer name for MLflow tracking servers) that your laptop, GitHub Actions and SageMaker jobs can all log to. AWS says MLflow Apps cost nothing extra and are available in Mumbai. You still pay for the S3 storage it uses.

1. In the console, open **Amazon SageMaker AI**, then **SageMaker Studio**. If you have no Studio domain yet, create one with the quick setup (a default MLflow App comes with a new domain).
2. In Studio, open the **MLflow** application, choose **Create MLflow App**, name it **lab-mlflow** and keep the default role and bucket. It takes about two minutes.
3. Copy the App's ARN and check the MLflow version it shows.
4. On your laptop, install the AWS plugin and an MLflow client of the same version as the App:

```bash
pip install sagemaker-mlflow "mlflow==THE_APP_VERSION"
```

5. Point MLflow at the ARN and train again:

```bash
export MLFLOW_TRACKING_URI="arn:aws:sagemaker:ap-south-1:123456789012:mlflow-app/YOUR-APP-ID"
export USE_MLFLOW=1
python app/train.py
```

The plugin signs each call with your AWS credentials, so the caller needs IAM permission for the MLflow actions (the console shows a ready-made policy on the App's page, and the SageMaker AI guide "Set up IAM permissions for MLflow" lists them). Copy the ARN format from the console rather than from this page.

## Part D: Serve the model as a container

### Step 8: Write the API

One FastAPI app serves two sets of routes: /health and /predict for ECS and the ALB, and /ping and /invocations, the two routes SageMaker AI calls on port 8080. Each prediction is logged as one JSON line, which CloudWatch Logs stores and the drift check reads later.

Create **app/serve.py**:

```
import json, os, time
import joblib
import numpy as np
from fastapi import FastAPI, HTTPException, Request

# SageMaker unpacks model.tar.gz into /opt/ml/model; the image has a copy in /app/model
MODEL_DIRS = ["/opt/ml/model", "/app/model", "model"]
model_dir = next(d for d in MODEL_DIRS if os.path.exists(os.path.join(d, "model.joblib")))
model = joblib.load(os.path.join(model_dir, "model.joblib"))
meta = json.load(open(os.path.join(model_dir, "metrics.json")))
FEATURES = meta["features"]
MODEL_VERSION = os.environ.get("MODEL_VERSION", "unknown")

app = FastAPI()

def predict_rows(rows):
    X = np.array(rows, dtype=float)
    if X.ndim != 2 or X.shape[1] != len(FEATURES):
        raise HTTPException(400, f"Each row needs {len(FEATURES)} numbers")
    start = time.time()
    preds = model.predict(X).tolist()
    latency_ms = round((time.time() - start) * 1000, 2)
    for row, pred in zip(X.tolist(), preds):
        print(json.dumps({"event": "prediction", "model_version": MODEL_VERSION,
                          "features": dict(zip(FEATURES, row)),
                          "prediction": pred, "latency_ms": latency_ms}), flush=True)
    return preds

@app.get("/health")
def health():
    return {"status": "ok", "model_version": MODEL_VERSION}

@app.post("/predict")
async def predict(request: Request):
    body = await request.json()
    return {"predictions": predict_rows(body["instances"]), "model_version": MODEL_VERSION}

@app.get("/ping")
def ping():
    return {"status": "ok"}

@app.post("/invocations")
async def invocations(request: Request):
    body = await request.json()
    return {"predictions": predict_rows(body["instances"])}
```

Create **app/entrypoint.sh**. SageMaker starts a training container with the argument train and a hosting container with serve:

```bash
#!/bin/sh
set -e
if [ "$1" = "train" ]; then
  exec python /app/train.py --data /opt/ml/input/data/train/wine.csv --out /opt/ml/model
fi
exec uvicorn serve:app --host 0.0.0.0 --port 8080 --app-dir /app
```

### Step 9: Build the image and test it locally

1. Create the **Dockerfile** in the project root:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ /app/
COPY model/ /app/model/
RUN chmod +x /app/entrypoint.sh
EXPOSE 8080
ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["serve"]
```

The image runs as root because SageMaker training jobs write to /opt/ml/model, which a non-root user may not be allowed to do. If you only run it on ECS, add a non-root USER line as the Docker guide shows.

2. Add a **.dockerignore** so the virtual environment and MLflow files stay out of the image:

```
.venv
mlruns
mlflow.db
mlartifacts
.git
```

3. Build for x86 (ECS on X86_64 and the SageMaker ml.m5 instances both use it, even if your laptop is an ARM Mac):

```bash
docker build --platform linux/amd64 -t ml-api:local .
```

4. Run it and call it:

```bash
docker run --rm -p 8080:8080 -e MODEL_VERSION=local ml-api:local
```

In a second terminal, create **sample.json** with one wine (13 numbers) and send it:

```json
{"instances": [[13.2, 1.78, 2.14, 11.2, 100, 2.65, 2.76, 0.26, 1.28, 4.38, 1.05, 3.4, 1050]]}
curl -s localhost:8080/health
curl -s -X POST localhost:8080/predict -H 'Content-Type: application/json' -d @sample.json
```

You get a prediction such as {"predictions":\[0\],"model_version":"local"}, and the container's output shows the JSON prediction line. The [Docker guide](../05-containers/01-docker.md) explains the build and run options if anything here is new.

### Step 10: Push the image to Amazon ECR

1. Create the repository with immutable tags and scan on push:

```bash
aws ecr create-repository --repository-name ml-api --region ap-south-1 \
  --image-tag-mutability IMMUTABLE \
  --image-scanning-configuration scanOnPush=true
```

2. Log in, tag and push (tag with the Git commit, never with latest):

```
ACCOUNT=123456789012
REPO=$ACCOUNT.dkr.ecr.ap-south-1.amazonaws.com/ml-api
TAG=$(git rev-parse --short=12 HEAD)
aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin $ACCOUNT.dkr.ecr.ap-south-1.amazonaws.com
docker tag ml-api:local $REPO:$TAG
docker push $REPO:$TAG
```

## Part E: Run the model behind lab-alb

### Step 11: Run it on ECS Fargate

This follows the Fargate steps in the [ECS and EKS guide](../05-containers/03-ecs-and-eks.md) (cluster lab-ecs and the task execution role). Only the ML-specific values are listed here.

1. **Security group:** create **ml-api-sg** in lab-vpc with one inbound rule, TCP 8080 from **alb-sg**.
2. **Log group:** create **/lab/ml-api** in CloudWatch Logs with 30-day retention.
3. **Task definition:** save this as **taskdef.json**, put in your image tag, then register it:

```json
{
  "family": "ml-api-task",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "runtimePlatform": {"operatingSystemFamily": "LINUX", "cpuArchitecture": "X86_64"},
  "executionRoleArn": "arn:aws:iam::123456789012:role/ecsTaskExecutionRole",
  "containerDefinitions": [{
    "name": "ml-api",
    "image": "123456789012.dkr.ecr.ap-south-1.amazonaws.com/ml-api:YOUR_TAG",
    "portMappings": [{"containerPort": 8080, "protocol": "tcp"}],
    "environment": [{"name": "MODEL_VERSION", "value": "YOUR_TAG"}],
    "essential": true,
    "logConfiguration": {
      "logDriver": "awslogs",
      "options": {
        "awslogs-group": "/lab/ml-api",
        "awslogs-region": "ap-south-1",
        "awslogs-stream-prefix": "ml-api"
      }
    }
  }]
}
```

Then run:

```bash
aws ecs register-task-definition --cli-input-json file://taskdef.json
```

4. **Target group:** in EC2, **Target groups**, **Create target group**. Type **IP addresses**, name **ml-tg**, protocol HTTP, port 8080, VPC lab-vpc, health check path **/health**. Create it without registering targets (ECS does that).
5. **Listener rule:** open lab-alb, select its listener (HTTPS:443 if you followed the SSL guide, otherwise HTTP:80), **Add rule**. Condition: path is **/predict**. Action: forward to **ml-tg**. Priority 20.
6. **Service:** create the service:

```bash
aws ecs create-service --cluster lab-ecs --service-name ml-api-svc \
  --task-definition ml-api-task --desired-count 1 --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[SUBNET_PRIVATE_1A,SUBNET_PRIVATE_1B],securityGroups=[SG_ML_API],assignPublicIp=DISABLED}" \
  --load-balancers "targetGroupArn=ML_TG_ARN,containerName=ml-api,containerPort=8080" \
  --deployment-configuration "deploymentCircuitBreaker={enable=true,rollback=true}"
```

7. Wait until the target in ml-tg shows **healthy**, then test through the load balancer:

```bash
curl -s -X POST https://YOUR_ALB_DNS_OR_DOMAIN/predict \
  -H 'Content-Type: application/json' -d @sample.json
```

The tasks sit in the private subnets and pull the image through lab-nat. If you removed the NAT gateway, add VPC endpoints for ECR, S3 and CloudWatch Logs instead (the ECS guide lists them).

### Step 12 (alternative): Run it on app-private

If you would rather not use ECS yet, run the same image on your existing private server and put it behind lab-alb.

1. Connect to app-private with Session Manager and make sure Docker is installed (Docker guide).
2. Give EC2-SSM-Role the managed policy **AmazonEC2ContainerRegistryReadOnly** so the server can pull from ECR.
3. Log in to ECR and start the container:

```bash
aws ecr get-login-password --region ap-south-1 | sudo docker login --username AWS --password-stdin 123456789012.dkr.ecr.ap-south-1.amazonaws.com
sudo docker run -d --name ml-api --restart unless-stopped -p 8080:8080 \
  --log-driver awslogs --log-opt awslogs-region=ap-south-1 --log-opt awslogs-group=/lab/ml-api \
  -e MODEL_VERSION=YOUR_TAG \
  123456789012.dkr.ecr.ap-south-1.amazonaws.com/ml-api:YOUR_TAG
```

4. Allow TCP 8080 from alb-sg on private-app-sg. The awslogs driver also needs logs:CreateLogStream and logs:PutLogEvents on the role (CloudWatchAgentServerPolicy from the CloudWatch guide covers them).
5. Create an **Instances** type target group **ml-tg-ec2** on port 8080 with health check /health, register app-private, and point the /predict listener rule at it.

## Part F: CI/CD with GitHub Actions

### Step 13: Add tests

Create **tests/test_model.py**. It checks the data and the trained model, which ordinary unit tests do not cover:

```
import json
import pandas as pd

def test_data_has_no_missing_values():
    df = pd.read_csv("data/wine.csv")
    assert df.isna().sum().sum() == 0
    assert set(df["target"].unique()) == {0, 1, 2}

def test_metrics_pass_quality_gate():
    m = json.load(open("model/metrics.json"))
    assert m["accuracy"] >= 0.90
    assert len(m["features"]) == 13
```

Create **tests/test_api.py**:

```
import json
from fastapi.testclient import TestClient
from app.serve import app

client = TestClient(app)
sample = json.load(open("sample.json"))

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_predict_returns_one_class_per_row():
    r = client.post("/predict", json=sample)
    assert r.status_code == 200
    assert r.json()["predictions"][0] in [0, 1, 2]

def test_bad_input_is_rejected():
    assert client.post("/predict", json={"instances": [[1, 2]]}).status_code == 400
```

Add an empty **app/\_\_init\_\_.py**, then run them after training:

```bash
python app/train.py && pytest -q
```

### Step 14: Build the pipeline

The [CI/CD guide](../06-cicd-gitops/01-github-actions.md) sets up the OIDC role **github-actions-deploy**. Give that role these extra permissions: read and write on bayazid-mlops-lab-2026, push to the ml-api repository, and ecs:RegisterTaskDefinition, ecs:DescribeTaskDefinition, ecs:UpdateService, ecs:DescribeServices plus iam:PassRole on ecsTaskExecutionRole.

Create **.github/workflows/ml-pipeline.yml**:

```
name: ml-pipeline
on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  id-token: write
  contents: read

env:
  AWS_REGION: ap-south-1
  BUCKET: bayazid-mlops-lab-2026
  ECR_REPO: ml-api

jobs:
  train-test-build:
    runs-on: ubuntu-latest
    outputs:
      tag: ${{ steps.vars.outputs.tag }}
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: "3.12"
      - uses: aws-actions/configure-aws-credentials@v6
        with:
          role-to-assume: arn:aws:iam::123456789012:role/github-actions-deploy
          aws-region: ${{ env.AWS_REGION }}
      - id: vars
        run: echo "tag=$(echo $GITHUB_SHA | cut -c1-12)" >> "$GITHUB_OUTPUT"
      - name: Get training data from S3
        run: |
          aws s3 cp s3://$BUCKET/data/wine.csv data/wine.csv
          aws s3api head-object --bucket $BUCKET --key data/wine.csv --query VersionId --output text > data/VERSION
      - name: Install
        run: pip install -r requirements-dev.txt
      - name: Train with quality gate
        run: DATA_VERSION=$(cat data/VERSION) python app/train.py --min-accuracy 0.90
      - name: Test
        run: pytest -q
      - name: Save model to S3
        run: aws s3 cp model/ s3://$BUCKET/models/${{ steps.vars.outputs.tag }}/ --recursive
      - uses: aws-actions/amazon-ecr-login@v2
        id: ecr
      - name: Build and push image
        run: |
          IMAGE=${{ steps.ecr.outputs.registry }}/$ECR_REPO:${{ steps.vars.outputs.tag }}
          docker build --platform linux/amd64 -t "$IMAGE" .
          docker push "$IMAGE"

  deploy:
    needs: train-test-build
    runs-on: ubuntu-latest
    environment: production
    steps:
      - uses: aws-actions/configure-aws-credentials@v6
        with:
          role-to-assume: arn:aws:iam::123456789012:role/github-actions-deploy
          aws-region: ${{ env.AWS_REGION }}
      - name: Deploy new task definition
        run: |
          TAG=${{ needs.train-test-build.outputs.tag }}
          IMAGE=123456789012.dkr.ecr.ap-south-1.amazonaws.com/$ECR_REPO:$TAG
          aws ecs describe-task-definition --task-definition ml-api-task \
            --query taskDefinition > td.json
          jq --arg img "$IMAGE" --arg tag "$TAG" '
            .containerDefinitions[0].image = $img
            | .containerDefinitions[0].environment = [{"name":"MODEL_VERSION","value":$tag}]
            | del(.taskDefinitionArn,.revision,.status,.requiresAttributes,.compatibilities,.registeredAt,.registeredBy)' \
            td.json > new-td.json
          aws ecs register-task-definition --cli-input-json file://new-td.json
          aws ecs update-service --cluster lab-ecs --service ml-api-svc --task-definition ml-api-task
          aws ecs wait services-stable --cluster lab-ecs --services ml-api-svc
          echo "{\"tag\": \"$TAG\"}" | aws s3 cp - s3://$BUCKET/models/champion.json
```

1. Commit the project (without .venv, mlflow.db and mlruns: add them to .gitignore) and push to main.
2. In the **Actions** tab, watch train-test-build. If accuracy falls under 0.90 the run stops at the quality gate and nothing is deployed.
3. The deploy job waits for approval on the production environment (set up in the CI/CD guide), then rolls out the new tasks. The ECS circuit breaker rolls back if new tasks fail their health checks.
4. Call /health through the ALB: model_version now shows the new commit tag.

The action versions shown were current for the CI/CD guide in December 2026. Check each action's page for its newest major version when you set this up.

### Step 15: Understand the model registry and roll back

A model registry answers three questions: which model versions exist, which one is approved, and which data and code produced it. In this lab you have two simple registries working together:

- **MLflow registry:** every run registers a version of wine-classifier with its metrics and parameters. The champion alias marks the approved one.
- **S3 and ECR:** models/\<tag\>/ holds each pipeline's model, ECR holds an immutable image with the same tag, and models/champion.json says which tag is live.

To roll back, register the previous task definition revision (or rerun deploy with the old tag) and update champion.json:

```bash
aws ecs list-task-definitions --family-prefix ml-api-task --sort DESC --max-items 3
aws ecs update-service --cluster lab-ecs --service ml-api-svc --task-definition ml-api-task:PREVIOUS_REVISION
```

Part H shows the SageMaker Model Registry, which adds an approval status (pending, approved, rejected) that can start a deployment by itself.

## Part G: Monitoring and retraining

### Step 16: Read latency, errors and predictions in CloudWatch

1. In CloudWatch, **Metrics**, **ApplicationELB**, **Per AppELB, per TG Metrics**. For ml-tg, chart **TargetResponseTime** (use the p95 statistic) and **HTTPCode_Target_5XX_Count** (Sum).
2. In **Logs Insights**, choose /lab/ml-api and run this query to see predictions per class and model version over time:

```
filter event = "prediction"
| stats count(*) as predictions, avg(latency_ms) as avg_ms by prediction, model_version, bin(1h)
```

3. Add these charts to a dashboard named **ml-api**, as shown in the [CloudWatch guide](../03-storage-databases-monitoring/07-cloudwatch.md).

A sudden shift in the share of each predicted class is often the first visible sign of drift.

### Step 17: Alarm on latency and errors

```bash
aws cloudwatch put-metric-alarm --alarm-name ml-api-latency-p95 \
  --namespace AWS/ApplicationELB --metric-name TargetResponseTime \
  --dimensions Name=LoadBalancer,Value=app/lab-alb/YOUR_ALB_ID Name=TargetGroup,Value=targetgroup/ml-tg/YOUR_TG_ID \
  --extended-statistic p95 --period 300 --evaluation-periods 3 \
  --threshold 0.5 --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching \
  --alarm-actions arn:aws:sns:ap-south-1:123456789012:lab-alerts

aws cloudwatch put-metric-alarm --alarm-name ml-api-5xx \
  --namespace AWS/ApplicationELB --metric-name HTTPCode_Target_5XX_Count \
  --dimensions Name=LoadBalancer,Value=app/lab-alb/YOUR_ALB_ID Name=TargetGroup,Value=targetgroup/ml-tg/YOUR_TG_ID \
  --statistic Sum --period 300 --evaluation-periods 1 \
  --threshold 5 --comparison-operator GreaterThanOrEqualToThreshold \
  --treat-missing-data notBreaching \
  --alarm-actions arn:aws:sns:ap-south-1:123456789012:lab-alerts
```

The dimension values are the end of the load balancer and target group ARNs. Copy them from the console. lab-alerts is the SNS topic from the CloudWatch guide.

### Step 18: Check for data drift

Drift means the inputs in production no longer look like the training data. A simple, widely used score is the Population Stability Index (PSI): for each feature, compare the share of values in each training bin with the share in recent traffic. A common rough guide is: under 0.1 is stable, 0.1 to 0.25 is a moderate shift, over 0.25 needs a look. This lab uses 0.2 as its alarm line; teams choose their own limit.

Create **scripts/drift_check.py**. It reads yesterday's prediction logs, scores each feature against baseline.json and publishes the highest score as a custom metric:

```
import json, time
import boto3
import numpy as np

REGION, BUCKET, LOG_GROUP = "ap-south-1", "bayazid-mlops-lab-2026", "/lab/ml-api"
s3 = boto3.client("s3", region_name=REGION)
logs = boto3.client("logs", region_name=REGION)
cw = boto3.client("cloudwatch", region_name=REGION)

tag = json.load(s3.get_object(Bucket=BUCKET, Key="models/champion.json")["Body"])["tag"]
baseline = json.load(s3.get_object(Bucket=BUCKET, Key=f"models/{tag}/baseline.json")["Body"])

rows, start = [], int((time.time() - 86400) * 1000)
for page in logs.get_paginator("filter_log_events").paginate(
        logGroupName=LOG_GROUP, startTime=start,
        filterPattern='{ $.event = "prediction" }'):
    for e in page["events"]:
        rows.append(json.loads(e["message"])["features"])
if len(rows) < 100:
    print(f"Only {len(rows)} predictions, too few to judge drift")
    print("highest: none 0")
    raise SystemExit(0)

def psi(expected, actual):
    expected = np.clip(np.array(expected), 1e-4, None)
    actual = np.clip(np.array(actual), 1e-4, None)
    return float(np.sum((actual - expected) * np.log(actual / expected)))

scores = {}
for feature, b in baseline.items():
    values = np.clip([r[feature] for r in rows], b["edges"][0], b["edges"][-1])
    counts, _ = np.histogram(values, bins=b["edges"])
    scores[feature] = psi(b["props"], counts / counts.sum())

worst = max(scores, key=scores.get)
print("PSI by feature:", json.dumps(scores, indent=1))
print("highest:", worst, round(scores[worst], 3))
cw.put_metric_data(Namespace="MLOps", MetricData=[{
    "MetricName": "DriftMaxPSI", "Value": scores[worst],
    "Dimensions": [{"Name": "Model", "Value": "wine-classifier"}]}])
```

Create an alarm on it:

```bash
aws cloudwatch put-metric-alarm --alarm-name ml-api-drift \
  --namespace MLOps --metric-name DriftMaxPSI \
  --dimensions Name=Model,Value=wine-classifier \
  --statistic Maximum --period 86400 --evaluation-periods 1 \
  --threshold 0.2 --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching \
  --alarm-actions arn:aws:sns:ap-south-1:123456789012:lab-alerts
```

To test it, send 200 requests with one feature pushed far out of range (for example alcohol at 16 for every row) and run the script. The score for alcohol jumps well past 0.2.

PSI only tells you the inputs changed. To know whether accuracy fell, you need the true labels later (for example from a review or a sale) and compare them with the logged predictions. Save those labelled rows to data/incoming/ in S3.

### Step 19: Trigger retraining

| Trigger | When to use it | How in this lab |
| --- | --- | --- |
| Schedule | Data arrives steadily | A cron schedule on the pipeline, for example weekly |
| Drift alarm | Inputs change without warning | The daily drift workflow below starts the pipeline when PSI is over 0.2 |
| New labelled data | Labels come in batches | An S3 event on data/incoming/ through EventBridge to a small Lambda that starts the workflow |
| Manual | After a review or an incident | Run workflow in the Actions tab (workflow_dispatch) |

Create **.github/workflows/drift-check.yml**. It runs every day at 03:00 Dhaka time (21:00 UTC) and starts ml-pipeline when the score is too high:

```
name: drift-check
on:
  schedule:
    - cron: "0 21 * * *"
  workflow_dispatch:

permissions:
  id-token: write
  contents: read
  actions: write

jobs:
  drift:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: "3.12"
      - uses: aws-actions/configure-aws-credentials@v6
        with:
          role-to-assume: arn:aws:iam::123456789012:role/github-actions-deploy
          aws-region: ap-south-1
      - run: pip install boto3 numpy
      - id: drift
        run: |
          python scripts/drift_check.py | tee drift.txt
          SCORE=$(grep '^highest:' drift.txt | awk '{print $3}')
          echo "score=$SCORE" >> "$GITHUB_OUTPUT"
      - name: Start retraining if drift is high
        if: steps.drift.outputs.score > 0.2
        env:
          GH_TOKEN: ${{ github.token }}
        run: gh workflow run ml-pipeline.yml --ref main
```

The role needs logs:FilterLogEvents on /lab/ml-api, s3:GetObject on the bucket and cloudwatch:PutMetricData. Before you retrain on drift, merge the new labelled data from data/incoming/ into data/wine.csv. Retraining on the same old data gives you the same old model.

## Part H: The managed path with SageMaker AI

Everything in Parts B to G is plain DevOps that you own. Amazon SageMaker AI (the new name for SageMaker's ML service; "SageMaker" alone now also covers the wider data and analytics product) runs the same steps as managed services:

| Your lab | SageMaker AI service |
| --- | --- |
| Training on your laptop or in GitHub Actions | Training jobs on managed instances, billed per second while they run |
| MLflow on your laptop | MLflow Apps (Step 7) |
| MLflow alias and champion.json | Model Registry with approval status |
| FastAPI on ECS behind lab-alb | Real-time, serverless or asynchronous endpoints, and batch transform |
| drift_check.py | Model Monitor with data capture |
| The GitHub Actions pipeline | SageMaker Pipelines |

The steps below reuse your ml-api image ("bring your own container"), so the same code trains and serves in both paths. They use the AWS CLI rather than the SageMaker Python SDK, because the SDK's classes changed in version 3 (ModelTrainer and ModelBuilder replace the older Estimator classes) and many examples online still use version 2.

### Step 20: Create the SageMaker execution role

1. In IAM, **Roles**, **Create role**. Trusted entity: AWS service, **SageMaker**. Name it **SageMakerLabRole**.
2. Add the managed policy **AmazonEC2ContainerRegistryReadOnly** and this inline policy named **sagemaker-lab-access**:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect": "Allow",
     "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket"],
     "Resource": ["arn:aws:s3:::bayazid-mlops-lab-2026",
                  "arn:aws:s3:::bayazid-mlops-lab-2026/*"]},
    {"Effect": "Allow",
     "Action": ["logs:CreateLogGroup", "logs:CreateLogStream",
                "logs:PutLogEvents", "logs:DescribeLogStreams",
                "cloudwatch:PutMetricData"],
     "Resource": "*"}
  ]
}
```

The console's quick setup offers AmazonSageMakerFullAccess instead. It is convenient for a first try, but it is much wider than this lab needs.

### Step 21: Run a training job with your image

SageMaker copies the S3 data to /opt/ml/input/data/train/, starts your container with the argument train, and after it finishes packs /opt/ml/model into model.tar.gz in S3. Your entrypoint.sh already handles this.

Save **training-job.json**:

```json
{
  "TrainingJobName": "wine-train-001",
  "AlgorithmSpecification": {
    "TrainingImage": "123456789012.dkr.ecr.ap-south-1.amazonaws.com/ml-api:YOUR_TAG",
    "TrainingInputMode": "File"
  },
  "RoleArn": "arn:aws:iam::123456789012:role/SageMakerLabRole",
  "InputDataConfig": [{
    "ChannelName": "train",
    "DataSource": {"S3DataSource": {
      "S3DataType": "S3Prefix",
      "S3Uri": "s3://bayazid-mlops-lab-2026/data/wine.csv",
      "S3DataDistributionType": "FullyReplicated"}}
  }],
  "OutputDataConfig": {"S3OutputPath": "s3://bayazid-mlops-lab-2026/sagemaker/"},
  "ResourceConfig": {"InstanceType": "ml.m5.large", "InstanceCount": 1, "VolumeSizeInGB": 10},
  "StoppingCondition": {"MaxRuntimeInSeconds": 1800}
}
```

Then run:

```bash
aws sagemaker create-training-job --cli-input-json file://training-job.json --region ap-south-1
aws sagemaker wait training-job-completed-or-stopped --training-job-name wine-train-001
aws sagemaker describe-training-job --training-job-name wine-train-001 \
  --query '{status:TrainingJobStatus,model:ModelArtifacts.S3ModelArtifacts,reason:FailureReason}'
```

The job's output, including the printed metrics, is in CloudWatch Logs under /aws/sagemaker/TrainingJobs. Training job names must be unique, so change the number each time. To log the job to your MLflow App, add an "Environment" block with MLFLOW_TRACKING_URI and USE_MLFLOW=1, and add mlflow and sagemaker-mlflow to the image.

If the instance type is refused with a quota error, open **Service Quotas**, **Amazon SageMaker**, and request "ml.m5.large for training job usage". New accounts can start at zero for some instance types.

### Step 22: Register the model in the SageMaker Model Registry

1. Create a model package group (one per model):

```bash
aws sagemaker create-model-package-group --model-package-group-name wine-classifier \
  --model-package-group-description "Wine classifier from the MLOps lab"
```

2. Register the trained model as a new version. It starts as PendingManualApproval:

```bash
aws sagemaker create-model-package --model-package-group-name wine-classifier \
  --model-approval-status PendingManualApproval \
  --inference-specification '{
    "Containers": [{
      "Image": "123456789012.dkr.ecr.ap-south-1.amazonaws.com/ml-api:YOUR_TAG",
      "ModelDataUrl": "s3://bayazid-mlops-lab-2026/sagemaker/wine-train-001/output/model.tar.gz"}],
    "SupportedContentTypes": ["application/json"],
    "SupportedResponseMIMETypes": ["application/json"]}'
```

3. Review the metrics, then approve it (copy the ARN from the previous command's output):

```bash
aws sagemaker update-model-package \
  --model-package-arn arn:aws:sagemaker:ap-south-1:123456789012:model-package/wine-classifier/1 \
  --model-approval-status Approved
```

Each approval change sends an EventBridge event with detail-type "SageMaker Model Package State Change". A rule on that event can start your deployment (a Lambda, a GitHub workflow or a CodePipeline), so approving a model in the registry is the release button. Setting a version back to Rejected can redeploy the last approved one.

### Step 23: Deploy a real-time endpoint

A real-time endpoint is a managed HTTPS API on instances that run all the time. SageMaker starts your container with serve and calls /ping and /invocations on port 8080. Requests can carry up to 25 MB and must finish within 60 seconds.

1. Create the model, the endpoint configuration and the endpoint:

```bash
aws sagemaker create-model --model-name wine-model-001 \
  --execution-role-arn arn:aws:iam::123456789012:role/SageMakerLabRole \
  --primary-container ModelPackageName=arn:aws:sagemaker:ap-south-1:123456789012:model-package/wine-classifier/1

aws sagemaker create-endpoint-config --endpoint-config-name wine-rt-config-001 \
  --production-variants VariantName=AllTraffic,ModelName=wine-model-001,InstanceType=ml.m5.large,InitialInstanceCount=1

aws sagemaker create-endpoint --endpoint-name wine-endpoint \
  --endpoint-config-name wine-rt-config-001
aws sagemaker wait endpoint-in-service --endpoint-name wine-endpoint
```

2. Call it:

```bash
aws sagemaker-runtime invoke-endpoint --endpoint-name wine-endpoint \
  --content-type application/json --body fileb://sample.json out.json
cat out.json
```

3. To deploy a new model version later, create a new model and endpoint config, then run update-endpoint. SageMaker swaps the instances without downtime, and its deployment guardrails can shift traffic gradually and roll back on a CloudWatch alarm.

```bash
aws sagemaker update-endpoint --endpoint-name wine-endpoint \
  --endpoint-config-name wine-rt-config-002
```

Watch the endpoint in CloudWatch under the **AWS/SageMaker** namespace: ModelLatency (in microseconds), Invocations, Invocation4XXErrors and Invocation5XXErrors. Logs are in /aws/sagemaker/Endpoints/wine-endpoint.

**Important:** a real-time endpoint bills for every hour its instances run, whether or not anyone calls it. Delete it when you finish practising (see Clean-up).

### Step 24: Use serverless or asynchronous inference

| Option | Fits | Limits (when this guide was written; check the SageMaker AI documentation and quotas) |
| --- | --- | --- |
| Real-time | Steady traffic, low latency | 25 MB request, 60 seconds; billed per instance-hour |
| Serverless | Bursty or low traffic, like this lab | 4 MB, 60 seconds, 1 to 6 GB memory, no GPUs, no VPC, no Model Monitor; cold starts after idle time |
| Asynchronous | Large inputs or long processing | Up to 1 GB, up to 1 hour; requests queue and results go to S3; can scale to zero |
| Batch transform | Scoring a whole file at once | No endpoint; runs as a job over data in S3 |

**Serverless:** the same model, a different endpoint config, and you pay only while requests run:

```bash
aws sagemaker create-endpoint-config --endpoint-config-name wine-sl-config-001 \
  --production-variants '[{"VariantName":"AllTraffic","ModelName":"wine-model-001",
    "ServerlessConfig":{"MemorySizeInMB":2048,"MaxConcurrency":5}}]'
aws sagemaker create-endpoint --endpoint-name wine-serverless --endpoint-config-name wine-sl-config-001
```

**Asynchronous:** requests are read from S3 and results written to S3:

```bash
aws sagemaker create-endpoint-config --endpoint-config-name wine-async-config-001 \
  --production-variants VariantName=AllTraffic,ModelName=wine-model-001,InstanceType=ml.m5.large,InitialInstanceCount=1 \
  --async-inference-config '{"OutputConfig":{"S3OutputPath":"s3://bayazid-mlops-lab-2026/sagemaker/async-out/"}}'

aws s3 cp sample.json s3://bayazid-mlops-lab-2026/sagemaker/async-in/sample.json
aws sagemaker-runtime invoke-endpoint-async --endpoint-name wine-async \
  --content-type application/json \
  --input-location s3://bayazid-mlops-lab-2026/sagemaker/async-in/sample.json
```

For an asynchronous endpoint to scale to zero, add an Application Auto Scaling policy with a minimum of 0 instances. Without it, the instance runs (and bills) all the time.

### Step 25: Automate with SageMaker Pipelines

SageMaker Pipelines is SageMaker's own CI/CD for models. A pipeline is a graph of steps, usually:

1. **Processing:** clean and split the data.
2. **Training:** a training job like Step 21.
3. **Evaluation:** a processing step that writes metrics to a JSON file.
4. **Condition:** continue only if accuracy is above your threshold (the same quality gate as train.py).
5. **Register model:** add a version to the wine-classifier group as PendingManualApproval.

You define the pipeline in Python with the SageMaker Python SDK and run it on demand, on a schedule, or from an EventBridge rule. Your approval in the Model Registry then triggers deployment (Step 22). Choose one orchestrator: for a team that already lives in GitHub Actions, keeping the pipeline there and calling SageMaker jobs from it is often simpler than running two systems.

Real-time endpoints can also capture a sample of requests and responses to S3 (data capture). SageMaker Model Monitor compares them with a baseline on a schedule and reports drift to CloudWatch, which replaces your drift_check.py on the managed path.

## Part I: Foundation models with Amazon Bedrock

Training your own model makes sense when you have your own labelled data and a narrow task. For text tasks such as summarising, classifying support tickets or answering questions over documents, calling a ready-made foundation model through Amazon Bedrock is usually faster. Bedrock is a fully managed API: there is no model file, container or endpoint to run, and you pay per request (per token).

### Step 26: Call a model from Mumbai

1. **Model access:** in commercial Regions, Bedrock now turns a model on the first time you call it. The caller needs permission for the AWS Marketplace subscribe actions on that first call. Some older Anthropic models also need a one-time use-case form, which the console asks for when you open the model.
2. **Inference profile:** many models are reached through an inference profile rather than a plain model ID. Depending on the model, Mumbai may offer a geographic profile for India or a global profile. AWS says not to rely on the prefix of a profile ID alone, so check which Regions each profile routes to. Copy the exact ID from the Bedrock console's model catalog or inference profiles page.
3. **IAM:** the caller needs bedrock:InvokeModel (and bedrock:InvokeModelWithResponseStream for streaming) on the inference profile and the models it routes to.
4. Call a model with the Converse API, which works the same way for every model family:

```bash
aws bedrock-runtime converse --region ap-south-1 \
  --model-id YOUR_INFERENCE_PROFILE_ID \
  --messages '[{"role":"user","content":[{"text":"Summarise this support ticket in one sentence: the deploy failed because the ECR image tag already existed."}]}]' \
  --inference-config '{"maxTokens":200}' \
  --query 'output.message.content[0].text' --output text
```

From Python, inside your FastAPI app or a Lambda:

```
import boto3

bedrock = boto3.client("bedrock-runtime", region_name="ap-south-1")
resp = bedrock.converse(
    modelId="YOUR_INFERENCE_PROFILE_ID",
    messages=[{"role": "user", "content": [{"text": "Classify this ticket as bug, question or request: ..."}]}],
    inferenceConfig={"maxTokens": 200},
)
print(resp["output"]["message"]["content"][0]["text"])
print(resp["usage"])  # input and output tokens, which is what you pay for
```

The same MLOps habits apply to Bedrock: keep prompts in Git, test them against a fixed set of examples before you change a prompt or a model, log token usage, and set a CloudWatch alarm on the AWS/Bedrock metrics (Invocations, InvocationLatency, InputTokenCount, OutputTokenCount). Bedrock also offers Knowledge Bases for answering over your own documents, Guardrails for filtering content and model evaluation jobs.

## Costs and clean-up

This guide quotes no prices. Check the AWS pricing pages for Mumbai before you leave anything running. What bills, from most to least likely to surprise you:

- **SageMaker real-time and asynchronous endpoints:** per instance-hour while InService, even with no traffic. This is the most common surprise bill in ML labs.
- **SageMaker Studio:** running spaces and apps (JupyterLab, Code Editor) bill while they run. Stop them when you finish.
- **NAT gateway and ALB:** per hour, plus data processed (shared with your other labs).
- **ECS Fargate:** per vCPU and GB per second while tasks run.
- **Training jobs:** per second of instance time while the job runs.
- **Serverless endpoints and Bedrock:** only per request or token. Cheap for a lab, but a loop that calls them nonstop is not.
- **S3, ECR and CloudWatch Logs:** per GB stored. Old object versions and old images add up.

Set up a budget alert first if you have not (see your Billing alerts guide). Clean up in this order:

```bash
aws sagemaker delete-endpoint --endpoint-name wine-endpoint
aws sagemaker delete-endpoint --endpoint-name wine-serverless
aws sagemaker delete-endpoint --endpoint-name wine-async
aws sagemaker delete-endpoint-config --endpoint-config-name wine-rt-config-001
aws sagemaker delete-endpoint-config --endpoint-config-name wine-sl-config-001
aws sagemaker delete-endpoint-config --endpoint-config-name wine-async-config-001
aws sagemaker delete-model --model-name wine-model-001
aws sagemaker list-endpoints --query 'Endpoints[].EndpointName'

aws ecs update-service --cluster lab-ecs --service ml-api-svc --desired-count 0
aws ecs delete-service --cluster lab-ecs --service ml-api-svc
aws elbv2 delete-rule --rule-arn YOUR_PREDICT_RULE_ARN
aws elbv2 delete-target-group --target-group-arn ML_TG_ARN
```

Then, if you are done with the lab: delete the CloudWatch alarms (ml-api-latency-p95, ml-api-5xx, ml-api-drift), the /lab/ml-api log group, the ECR repository (aws ecr delete-repository --repository-name ml-api --force), the model package group (delete its versions first), the MLflow App and any Studio spaces. Empty the bucket last: with versioning on, you must delete every version, which the console's **Empty** button does for you. The final list-endpoints command must return an empty list.

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Model fails to load: "No module named sklearn..." or an unpickling warning about versions | The model was saved with a different scikit-learn version than the container has | Pin the same scikit-learn version in requirements.txt for training and serving, and retrain |
| Container exits at once with StopIteration | No model.joblib in any of the model folders | Train before docker build so model/ is filled, or check the ModelDataUrl on SageMaker |
| ECS task stops with "exec format error" | Image built for ARM (Apple Silicon) but the task runs on X86_64 | Build with --platform linux/amd64, or set cpuArchitecture to ARM64 in the task definition |
| ECS task cannot pull the image | No route to ECR from the private subnets, or the execution role lacks ECR permissions | Check lab-nat and private-rt, or add ECR and S3 VPC endpoints; check ecsTaskExecutionRole |
| ml-tg targets unhealthy | ml-api-sg does not allow 8080 from alb-sg, or wrong health check path | Allow TCP 8080 from alb-sg; health check path /health on port 8080 |
| ALB returns 404 for /predict | No listener rule, or the rule is on the other listener | Add the /predict rule on the listener you are calling (443 or 80) |
| /predict returns 400 "Each row needs 13 numbers" | Wrong input shape | Send `{"instances": [[13 numbers], ...]}` in the feature order of metrics.json |
| Pipeline stops at "Quality gate failed" | The new model is worse than the threshold | Working as designed. Check the data version and the run in MLflow before lowering the threshold |
| GitHub Actions: "Not authorized to perform sts:AssumeRoleWithWebIdentity" | Trust policy does not match this repository or branch | Fix the sub condition on github-actions-deploy (CI/CD guide) |
| ECR push fails with "tag invalid: already exists" | Immutable tags and the same commit was pushed twice | Use a new commit, or skip the push when the tag exists |
| MLflow with an ARN: "No module named sagemaker_mlflow" or 403 | Plugin missing, or IAM lacks the MLflow permissions | pip install sagemaker-mlflow with the App's MLflow version; add the MLflow policy from the App's page |
| Training job fails with a ResourceLimitExceeded error | Quota for that instance type is 0 | Request it in Service Quotas, or use a smaller type that has quota |
| Training job fails: file not found under /opt/ml/input/data/train | Channel name is not train, or the S3 URI is wrong | Use ChannelName train and check the object exists in S3 |
| Endpoint creation fails: "did not pass the ping health check" | Container does not answer GET /ping on port 8080 in time, or the image is the wrong architecture | Run the image locally and curl localhost:8080/ping; check /aws/sagemaker/Endpoints logs |
| Serverless endpoint slow on the first call | Cold start after idle time | Expected; use provisioned concurrency or a real-time endpoint if it matters |
| Drift check prints "too few to judge drift" | Fewer than 100 predictions in the last day | Send more test traffic or widen the time window |
| Bedrock AccessDeniedException on first call | Missing Marketplace permissions, the use-case form, or setup still in progress | Add the permissions or submit the form, then wait up to 15 minutes |
| Bedrock ValidationException about the model ID | The model needs an inference profile ID in this Region | Copy the inference profile ID from the console |

## Quick reference

| Task | Command |
| --- | --- |
| Train locally with MLflow | USE_MLFLOW=1 python app/train.py |
| MLflow UI | mlflow ui --backend-store-uri sqlite:///mlflow.db |
| Build image | docker build --platform linux/amd64 -t ml-api:local . |
| Test API | curl -X POST localhost:8080/predict -d @sample.json -H 'Content-Type: application/json' |
| List data versions | aws s3api list-object-versions --bucket bayazid-mlops-lab-2026 --prefix data/ |
| Which model is live | aws s3 cp s3://bayazid-mlops-lab-2026/models/champion.json - |
| Roll back ECS | aws ecs update-service --cluster lab-ecs --service ml-api-svc --task-definition ml-api-task:N |
| Run drift check | python scripts/drift_check.py |
| Approve a model version | aws sagemaker update-model-package --model-package-arn ARN --model-approval-status Approved |
| Call SageMaker endpoint | aws sagemaker-runtime invoke-endpoint --endpoint-name wine-endpoint --content-type application/json --body fileb://sample.json out.json |
| Find running endpoints | aws sagemaker list-endpoints |

## Related guides

- [Docker on AWS](../05-containers/01-docker.md): images, builds and running containers.
- [CI/CD with GitHub Actions](../06-cicd-gitops/01-github-actions.md): the OIDC role and approvals used in Part F.
- [ECS and EKS](../05-containers/03-ecs-and-eks.md): lab-ecs, Fargate services and EKS if you want to serve models on Kubernetes.
- [S3 and CloudFront](../03-storage-databases-monitoring/01-s3-and-cloudfront.md): buckets, versioning and lifecycle rules.
- [CloudWatch monitoring](../03-storage-databases-monitoring/07-cloudwatch.md): dashboards, alarms and the lab-alerts topic.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: FinOps on AWS](../10-architecture-cost/02-finops.md) · [Phase index](README.md) · [Next: AIOps and agentic DevOps →](02-aiops-and-agentic-devops.md)

<!-- /github-only -->
