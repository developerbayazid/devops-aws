<!-- github-only -->

[Home](../../README.md) / [Phase 4: IAM and infrastructure as code](README.md) / AWS IAM in depth

[← Previous: CloudWatch monitoring](../03-storage-databases-monitoring/07-cloudwatch.md) · [Phase index](README.md) · [Next: Terraform on AWS →](02-terraform.md)

<!-- /github-only -->

# AWS IAM in depth

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/iam-in-depth/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/iam-in-depth/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 1 of 3** in Phase 4: IAM and infrastructure as code\
> **Know first:** The IAM basics from the study guide and Session Manager.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. The IAM pieces at a glance](#1-the-iam-pieces-at-a-glance)
- [Part A: How IAM decides](#part-a-how-iam-decides)
  - [2. Anatomy of a policy](#2-anatomy-of-a-policy)
  - [3. The kinds of policy](#3-the-kinds-of-policy)
  - [4. How a request is evaluated](#4-how-a-request-is-evaluated)
  - [5. Roles, trust policies and AssumeRole](#5-roles-trust-policies-and-assumerole)
  - [6. Instance profiles and how a server gets credentials](#6-instance-profiles-and-how-a-server-gets-credentials)
  - [7. Least privilege in practice](#7-least-privilege-in-practice)
- [Part B: Hands-on in your lab](#part-b-hands-on-in-your-lab)
  - [Step 1. Inspect EC2-SSM-Role](#step-1-inspect-ec2-ssm-role)
  - [Step 2. Require IMDSv2 on app-private](#step-2-require-imdsv2-on-app-private)
  - [Step 3. Create a bucket for the next steps](#step-3-create-a-bucket-for-the-next-steps)
  - [Step 4. Give EC2-SSM-Role least-privilege access to one folder](#step-4-give-ec2-ssm-role-least-privilege-access-to-one-folder)
  - [Step 5. Test with the policy simulator](#step-5-test-with-the-policy-simulator)
  - [Step 6. See an explicit deny win](#step-6-see-an-explicit-deny-win)
  - [Step 7. Create a role you assume yourself](#step-7-create-a-role-you-assume-yourself)
  - [Step 8. Set a permissions boundary](#step-8-set-a-permissions-boundary)
  - [Step 9. Narrow a session with a session policy](#step-9-narrow-a-session-with-a-session-policy)
  - [Step 10. Turn on IAM Access Analyzer](#step-10-turn-on-iam-access-analyzer)
  - [Step 11. Generate a policy from real activity](#step-11-generate-a-policy-from-real-activity)
  - [Step 12. Restrict who can use Session Manager](#step-12-restrict-who-can-use-session-manager)
- [Part C: Credentials, identity and housekeeping](#part-c-credentials-identity-and-housekeeping)
  - [Step 13. MFA and credential hygiene](#step-13-mfa-and-credential-hygiene)
  - [Step 14. IAM Identity Center for people](#step-14-iam-identity-center-for-people)
  - [Step 15. Clean up](#step-15-clean-up)
  - [16. Troubleshooting](#16-troubleshooting)
  - [17. Related guides](#17-related-guides)
  - [18. Quick reference](#18-quick-reference)

<!-- /github-only -->

This guide goes deeper into IAM than the first lab step did. It covers who can do what in an AWS account, how AWS decides whether a request is allowed, and how to give each person and server only the access it needs. Part A explains the ideas, Part B practises them on the lab you already built, and Part C covers credential habits, troubleshooting and clean-up.

It uses the same names as your AWS lab:

- **Region:** ap-south-1 (Mumbai)
- **Network:** lab-vpc (10.0.0.0/16) with public-subnet-1a, private-subnet-1a, lab-nat and the load balancer lab-alb
- **Private server:** app-private, running Nginx, with the instance profile EC2-SSM-Role, reached only through Session Manager
- **Your console user:** bayazid-admin, in the group DevOps-Lab

Run the CLI commands in AWS CloudShell (the terminal icon at the top of the console, with the Region set to Mumbai) unless a step says to run them on app-private. Replace anything in angle brackets, such as \<ACCOUNT_ID\>, with your own value.

### 1. The IAM pieces at a glance

| Piece | What it is | Lab example |
| --- | --- | --- |
| Root user | The email login that created the account. It can do everything and can't be limited by IAM policies. | Used only for account-level tasks, with MFA |
| IAM user | A person or program with long-term credentials: a console password, access keys, or both. | bayazid-admin |
| Group | A set of users that share policies. A group can't be a principal in a policy and can't contain other groups. | DevOps-Lab |
| Role | An identity with no password or keys of its own. Whoever is allowed to assume it gets temporary credentials. | EC2-SSM-Role |
| Policy | A JSON document that allows or denies actions on resources. | AmazonSSMManagedInstanceCore |
| Instance profile | The container that hands a role to an EC2 instance. | EC2-SSM-Role (same name as the role) |
| IAM Identity Center | Single sign-on for people across one or many accounts, with permission sets instead of IAM users. | Covered in your Organizations guide |

The short rule for real work: people sign in through IAM Identity Center or an IAM user with MFA, and software (servers, Lambda functions, containers, CI pipelines) uses roles. Long-term access keys are the last choice.

## Part A: How IAM decides

### 2. Anatomy of a policy

Every policy is a list of statements. Each statement has these parts:

| Element | Meaning | Example |
| --- | --- | --- |
| Effect | Allow or Deny | Allow |
| Action | API actions, as service:Action. Wildcards are allowed. | s3:GetObject, ec2:Describe\* |
| Resource | ARNs the actions apply to | arn:aws:s3:::my-bucket/\* |
| Condition | Extra tests that must be true | aws:SourceIp, aws:MultiFactorAuthPresent |
| Principal | Who the statement applies to. Only in resource-based and trust policies. | {"Service": "ec2.amazonaws.com"} |
| NotAction / NotResource | Everything except the listed items. Easy to get wrong, so use them with care. | Used in the MFA policy in Step 13 |

A small example that lets someone read one bucket and nothing else:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ListTheBucket",
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::lab-app-files-<ACCOUNT_ID>"
    },
    {
      "Sid": "ReadObjects",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::lab-app-files-<ACCOUNT_ID>/*"
    }
  ]
}
```

Notice the two resources. s3:ListBucket acts on the bucket itself, and s3:GetObject acts on the objects inside it (the /\* form). Mixing these up is one of the most common reasons an S3 policy doesn't work.

### 3. The kinds of policy

| Policy type | Attached to | Grants access? | Use it for |
| --- | --- | --- | --- |
| Identity-based (managed or inline) | A user, group or role | Yes | Everyday permissions |
| Resource-based | A resource: S3 bucket, KMS key, SQS queue, role trust policy and others | Yes, and it can grant to other accounts | Sharing a resource, cross-account access |
| Trust policy | A role (it is the role's resource-based policy) | Says who may assume the role | EC2, Lambda, other accounts, Identity Center |
| Permissions boundary | A user or role | No, it only sets a ceiling | Letting others create roles safely |
| Service control policy (SCP) | An organization, OU or account | No, it only sets a ceiling | Guardrails for every account in an OU |
| Resource control policy (RCP) | An organization, OU or account | No, it only sets a ceiling | Guardrails on resources, such as S3 buckets, across accounts |
| Session policy | Passed when a role session starts | No, it only narrows that session | Handing out a reduced version of a role |

Managed policies come in two kinds. AWS managed policies (such as AmazonSSMManagedInstanceCore) are written and updated by AWS. Customer managed policies are written by you and can be reused on many identities. An inline policy lives inside one user, group or role and is deleted with it. Prefer customer managed policies for anything you reuse, and inline policies for a permission that belongs to exactly one role.

Some limits worth knowing (from the IAM quotas page, checked December 2026): a customer managed policy can be 6,144 characters, a role can carry 20 managed policies by default, and the inline policies on one role can total 10,240 characters.

### 4. How a request is evaluated

Every API call starts as denied. AWS then checks the policies in this order:

1. **Explicit deny:** if any policy that applies says Deny for this action, the answer is Deny. Nothing can override an explicit deny.
2. **Organization ceilings:** if the account is in AWS Organizations, the SCPs on the account and its OUs must allow the action, and the RCPs must allow it on the resource. SCPs don't affect the management account or service-linked roles.
3. **Resource-based policy:** if the resource has a policy that allows this principal, that can be enough on its own within the same account.
4. **Identity-based policy:** the user's or role's own policies must allow the action, unless a resource-based policy already did.
5. **Permissions boundary:** if the user or role has one, the action must also be inside it.
6. **Session policy:** if the session was started with one, the action must also be inside it.

Put together: the effective permission is what the identity policy allows, cut down by every ceiling that applies (SCP, RCP, boundary, session policy), with any explicit deny removing it completely.

| Situation | Result |
| --- | --- |
| Identity policy allows, nothing denies, no ceilings | Allowed |
| Identity policy allows, boundary doesn't include it | Denied (implicit deny) |
| Identity policy allows, an SCP denies it | Denied (explicit deny) |
| Nothing mentions the action | Denied (default) |
| Same account: bucket policy allows the role, role's own policies don't mention S3 | Allowed |
| Other account: bucket policy allows the role, role's own policies don't mention S3 | Denied. Across accounts, both sides must allow. |

There is one edge case to know about: within one account, a resource-based policy that names an IAM user, or a role session ARN, directly can grant access even when that identity's permissions boundary doesn't include it. A resource-based policy that names the role's own ARN is still limited by the boundary.

### 5. Roles, trust policies and AssumeRole

A role has two policies that do different jobs:

- **Trust policy:** who may become the role (the Principal). For EC2-SSM-Role this is the EC2 service.
- **Permissions policies:** what the role may do once someone has become it.

The trust policy of EC2-SSM-Role looks like this:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "ec2.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

When something assumes a role, AWS STS returns temporary credentials: an access key ID, a secret access key and a session token. They expire, by default after one hour. A role's maximum session duration can be set from 1 to 12 hours. If you use one role's credentials to assume a second role (role chaining), that second session is limited to one hour ([Roles terms and concepts](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_terms-and-concepts.html)).

For a person or another account to assume a role, two things must be true: the role's trust policy must name them, and their own identity policy must allow sts:AssumeRole on that role's ARN (unless they are in the same account and the trust policy names them directly as an IAM user or role ARN).

Cross-account roles should be trusted narrowly. When another company's account assumes a role in yours, add an external ID condition (sts:ExternalId) so a third party can't trick that company into using the role for them. This is called the confused deputy problem.

### 6. Instance profiles and how a server gets credentials

An EC2 instance can't hold a role directly. It holds an instance profile, and the instance profile holds one role. When you create a role for EC2 in the console, AWS creates an instance profile with the same name, which is why the launch screen showed EC2-SSM-Role. With the CLI you create both yourself:

```bash
aws iam create-instance-profile --instance-profile-name App-Profile
aws iam add-role-to-instance-profile --instance-profile-name App-Profile --role-name EC2-SSM-Role
```

Software on the instance gets the role's credentials from the instance metadata service (IMDS). The AWS CLI and SDKs do this for you and refresh the credentials before they expire, so you never store keys on a server. Require IMDSv2 on every instance: it needs a session token for each request, which blocks a class of attacks where a bug in a web app is used to read the metadata.

### 7. Least privilege in practice

Least privilege means each identity gets only the actions and resources it needs, and nothing more. A workable way to get there:

1. Start with an AWS managed policy while you learn what the workload needs.
2. Watch what it actually uses: last accessed information in IAM, CloudTrail events, or Access Analyzer policy generation (Step 11).
3. Replace the broad policy with a customer managed or inline policy that names the exact actions and ARNs.
4. Add conditions where they help: a Region, a VPC endpoint, a tag, MFA.
5. Check it with the policy simulator and Access Analyzer validation before you attach it.
6. Review regularly and remove what isn't used.

Watch for these permissions in any policy you write, because each one lets a user give themselves more access: iam:PutRolePolicy, iam:PutUserPolicy, iam:PutGroupPolicy, iam:AttachRolePolicy, iam:AttachUserPolicy, iam:AttachGroupPolicy, iam:CreatePolicy, iam:CreatePolicyVersion, and iam:PassRole with Resource set to \* combined with the right to launch EC2 instances, Lambda functions or similar. Scope iam:PassRole to specific role ARNs.

## Part B: Hands-on in your lab

Each step builds on the one before. You need console access as bayazid-admin with enough IAM rights to create policies and roles (AdministratorAccess is fine for a lab).

### Step 1. Inspect EC2-SSM-Role

In CloudShell, look at the role from the outside:

```bash
aws iam get-role --role-name EC2-SSM-Role --query 'Role.AssumeRolePolicyDocument'
aws iam list-attached-role-policies --role-name EC2-SSM-Role
aws iam list-role-policies --role-name EC2-SSM-Role
aws iam list-instance-profiles-for-role --role-name EC2-SSM-Role --query 'InstanceProfiles[].InstanceProfileName'
```

You should see the EC2 trust policy from section 5, one attached policy (AmazonSSMManagedInstanceCore), no inline policies, and one instance profile.

Now look from the inside. Open a Session Manager shell on app-private (EC2 console, select app-private, Connect, Session Manager, Connect) and run:

```bash
TOKEN=$(curl -sX PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 300")
curl -sH "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/iam/security-credentials/
```

It prints the role name, EC2-SSM-Role. Don't go one level further and print the credentials themselves, and never paste them anywhere.

Ubuntu doesn't include the AWS CLI. Install it on app-private (it downloads through lab-nat):

```bash
sudo snap install aws-cli --classic
aws --version
aws sts get-caller-identity
```

The last command shows an ARN like arn:aws:sts::\<ACCOUNT_ID\>:assumed-role/EC2-SSM-Role/i-0abc... That is a role session: the role name plus the instance ID as the session name.

Try something the role can't do:

```bash
aws s3 ls
```

You get AccessDenied, because AmazonSSMManagedInstanceCore doesn't include s3:ListAllMyBuckets. That is what you want.

### Step 2. Require IMDSv2 on app-private

In CloudShell, find the instance ID and require tokens:

```bash
INSTANCE_ID=$(aws ec2 describe-instances --filters "Name=tag:Name,Values=app-private" "Name=instance-state-name,Values=running" --query 'Reservations[0].Instances[0].InstanceId' --output text)
aws ec2 modify-instance-metadata-options --instance-id $INSTANCE_ID --http-tokens required --http-endpoint enabled
aws ec2 describe-instances --instance-ids $INSTANCE_ID --query 'Reservations[0].Instances[0].MetadataOptions'
```

HttpTokens should now read required. On app-private, the token commands from Step 1 still work, but a plain curl to the metadata address without a token returns 401 Unauthorized. Do the same for web-public.

### Step 3. Create a bucket for the next steps

```bash
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET=lab-app-files-$ACCOUNT_ID
aws s3api create-bucket --bucket $BUCKET --region ap-south-1 --create-bucket-configuration LocationConstraint=ap-south-1
echo "hello from s3" > hello.txt
aws s3 cp hello.txt s3://$BUCKET/app/hello.txt
aws s3 cp hello.txt s3://$BUCKET/secret/hello.txt
```

Bucket names are global, so adding your account ID keeps the name unique. New buckets block public access by default. Leave that on.

### Step 4. Give EC2-SSM-Role least-privilege access to one folder

The app on app-private should read and write only the app/ folder of this bucket. Save this as app-s3-policy.json in CloudShell (replace \<ACCOUNT_ID\>):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ListOnlyAppFolder",
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::lab-app-files-<ACCOUNT_ID>",
      "Condition": { "StringLike": { "s3:prefix": ["app/", "app/*"] } }
    },
    {
      "Sid": "ReadWriteAppFolder",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::lab-app-files-<ACCOUNT_ID>/app/*"
    }
  ]
}
```

Check the policy before you attach it:

```bash
aws accessanalyzer validate-policy --policy-type IDENTITY_POLICY --policy-document file://app-s3-policy.json
```

An empty findings list means no errors or warnings. Then attach it to the role as an inline policy, since it belongs to this one app:

```bash
aws iam put-role-policy --role-name EC2-SSM-Role --policy-name AppS3Access --policy-document file://app-s3-policy.json
```

Test from app-private (replace \<ACCOUNT_ID\>):

```bash
aws s3 ls s3://lab-app-files-<ACCOUNT_ID>/app/                       # works
aws s3 cp s3://lab-app-files-<ACCOUNT_ID>/app/hello.txt -              # works, prints the file
echo test | aws s3 cp - s3://lab-app-files-<ACCOUNT_ID>/app/test.txt   # works
aws s3 ls s3://lab-app-files-<ACCOUNT_ID>/secret/                      # AccessDenied
aws s3 cp s3://lab-app-files-<ACCOUNT_ID>/secret/hello.txt -           # AccessDenied
aws s3 rm s3://lab-app-files-<ACCOUNT_ID>/app/test.txt                 # AccessDenied, no s3:DeleteObject
```

Changes to a role's policies take effect within a few seconds. If a test fails right after an edit, wait and try once more.

App secrets such as database passwords belong in Secrets Manager, not in this bucket. Your [Secrets Manager guide](../03-storage-databases-monitoring/03-secrets-manager.md) shows the same least-privilege pattern for secretsmanager:GetSecretValue on one secret.

### Step 5. Test with the policy simulator

The simulator answers "would this call be allowed?" without making the call. In CloudShell:

```
ROLE_ARN=arn:aws:iam::$ACCOUNT_ID:role/EC2-SSM-Role
aws iam simulate-principal-policy --policy-source-arn $ROLE_ARN \
  --action-names s3:GetObject s3:PutObject s3:DeleteObject \
  --resource-arns arn:aws:s3:::$BUCKET/app/hello.txt \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output table
```

Expected: s3:GetObject and s3:PutObject allowed, s3:DeleteObject implicitDeny. Run it again with the resource arn:aws:s3:::$BUCKET/secret/hello.txt and all three show implicitDeny.

You can test a policy before it exists, too:

```bash
aws iam simulate-custom-policy --policy-input-list file://app-s3-policy.json \
  --action-names s3:GetObject --resource-arns arn:aws:s3:::$BUCKET/app/x.txt
```

The same tool is in the console: IAM, Roles, EC2-SSM-Role, then the Simulate button on the Permissions tab. The simulator is a check, not proof. Confirm important results with a real call, as in Step 4.

### Step 6. See an explicit deny win

Add a deny that overlaps the allow:

```bash
cat > deny-put.json <<'EOF'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Deny",
    "Action": "s3:PutObject",
    "Resource": "*"
  }]
}
EOF
aws iam put-role-policy --role-name EC2-SSM-Role --policy-name DenyPutTest --policy-document file://deny-put.json
```

On app-private, the upload from Step 4 now fails with AccessDenied, even though AppS3Access still allows it. The error message names an explicit deny in an identity-based policy. Remove the test deny:

```bash
aws iam delete-role-policy --role-name EC2-SSM-Role --policy-name DenyPutTest
```

### Step 7. Create a role you assume yourself

This step shows a person using a role instead of their own permissions, which is how cross-account access and Identity Center work underneath. Save trust.json (replace \<ACCOUNT_ID\>). It lets only bayazid-admin assume the role, and only with MFA:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "AWS": "arn:aws:iam::<ACCOUNT_ID>:user/bayazid-admin" },
    "Action": "sts:AssumeRole",
    "Condition": { "Bool": { "aws:MultiFactorAuthPresent": "true" } }
  }]
}
```

Then run:

```bash
aws iam create-role --role-name LabS3Role --assume-role-policy-document file://trust.json --max-session-duration 3600
aws iam attach-role-policy --role-name LabS3Role --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess
```

To switch to it in the console: account menu at the top right, Switch role, enter your account ID and LabS3Role. You must have signed in with MFA. While you are in the role, S3 works and EC2 shows errors, because the role has only S3 permissions. Choose Switch back to return.

If Switch role is refused, check that your own user can call sts:AssumeRole. With only the DevOps-Lab group's EC2 and VPC policies it can't. Add an inline policy to bayazid-admin that allows sts:AssumeRole on arn:aws:iam::\<ACCOUNT_ID\>:role/LabS3Role.

### Step 8. Set a permissions boundary

LabS3Role has AmazonS3FullAccess. Put a ceiling on it so that, whatever is attached later, it can only ever touch the lab bucket. Save boundary.json:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "OnlyTheLabBucket",
      "Effect": "Allow",
      "Action": "s3:*",
      "Resource": [
        "arn:aws:s3:::lab-app-files-<ACCOUNT_ID>",
        "arn:aws:s3:::lab-app-files-<ACCOUNT_ID>/*"
      ]
    },
    {
      "Sid": "SeeBucketList",
      "Effect": "Allow",
      "Action": "s3:ListAllMyBuckets",
      "Resource": "*"
    }
  ]
}
```

Then run:

```bash
aws iam create-policy --policy-name LabBoundary --policy-document file://boundary.json
aws iam put-role-permissions-boundary --role-name LabS3Role --permissions-boundary arn:aws:iam::$ACCOUNT_ID:policy/LabBoundary
```

Switch to LabS3Role again. You can still list every bucket name, but opening any bucket other than lab-app-files-\<ACCOUNT_ID\> fails. The role's effective permissions are the overlap of AmazonS3FullAccess and LabBoundary.

Check it with the simulator, which includes the boundary:

```bash
aws iam simulate-principal-policy --policy-source-arn arn:aws:iam::$ACCOUNT_ID:role/LabS3Role \
  --action-names s3:GetObject --resource-arns arn:aws:s3:::$BUCKET/app/hello.txt arn:aws:s3:::some-other-bucket/x \
  --query 'EvaluationResults[].[EvalResourceName,EvalDecision]' --output table
```

Where boundaries really earn their place is delegation. Say a developer may create roles for their own Lambda functions. Allow iam:CreateRole only when the new role carries your boundary, so they can't create a role more powerful than you meant:

```json
{
  "Effect": "Allow",
  "Action": ["iam:CreateRole", "iam:PutRolePermissionsBoundary"],
  "Resource": "arn:aws:iam::<ACCOUNT_ID>:role/app-*",
  "Condition": {
    "StringEquals": { "iam:PermissionsBoundary": "arn:aws:iam::<ACCOUNT_ID>:policy/LabBoundary" }
  }
}
```

A full delegation policy also stops them from editing or deleting the boundary policy itself and from removing the boundary from a role. Build that out only when you need it.

### Step 9. Narrow a session with a session policy

A session policy cuts down one session of a role without changing the role. From CloudShell (as bayazid-admin, signed in with MFA), assume LabS3Role with a read-only session policy:

```bash
cat > readonly-session.json <<'EOF'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:GetObject", "s3:ListBucket"],
    "Resource": "*"
  }]
}
EOF
aws sts assume-role --role-arn arn:aws:iam::$ACCOUNT_ID:role/LabS3Role \
  --role-session-name readonly-test --policy file://readonly-session.json \
  --serial-number <YOUR_MFA_DEVICE_ARN> --token-code <6_DIGIT_CODE>
```

The MFA serial number is on your user's Security credentials tab. The command returns temporary credentials. Load them into the shell to try them, then clear them:

```bash
export AWS_ACCESS_KEY_ID=<AccessKeyId from the output>
export AWS_SECRET_ACCESS_KEY=<SecretAccessKey>
export AWS_SESSION_TOKEN=<SessionToken>
aws sts get-caller-identity                                   # assumed-role/LabS3Role/readonly-test
aws s3 ls s3://$BUCKET/app/                                   # works
echo x | aws s3 cp - s3://$BUCKET/app/x.txt                   # AccessDenied, session policy has no PutObject
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
```

The session can do only what the role allows, inside the boundary, and inside the session policy. A session policy never adds access.

### Step 10. Turn on IAM Access Analyzer

Access Analyzer finds access you may not have meant to give. Create an external access analyzer in Mumbai:

```bash
aws accessanalyzer create-analyzer --analyzer-name lab-external --type ACCOUNT
aws accessanalyzer list-findings-v2 --analyzer-arn $(aws accessanalyzer list-analyzers --query 'analyzers[?name==`lab-external`].arn' --output text)
```

It reports resources in this Region that are shared outside your account: a bucket policy open to the world, a role another account can assume, a KMS key shared with someone else. External access analyzers are regional, so create one in each Region you use. To see it work, temporarily add a bucket policy to a test bucket that grants s3:GetObject to another account ID, wait for the finding, then remove the policy.

Other analyzer types exist. An unused access analyzer lists roles, keys, passwords and permissions nobody has used for a set number of days, and an internal access analyzer shows who inside your organization can reach chosen important resources. Both are charged per role, user or resource analyzed, so read the Access Analyzer pricing page before you turn them on. In the console they are under IAM, Access Analyzer.

Custom policy checks compare two versions of a policy and tell you whether the new one grants new access, which suits a CI pipeline that reviews IAM changes. Your [DevSecOps guide](../09-security-networking/02-devsecops.md) shows where such checks fit in a pipeline.

### Step 11. Generate a policy from real activity

Access Analyzer can read CloudTrail and write a policy from what a role actually called. It needs a CloudTrail trail that logs management events to an S3 bucket (event history alone isn't enough).

1. Use the app on app-private for a while so there is activity to read.
2. IAM, Roles, EC2-SSM-Role, Permissions tab, Generate policy (at the bottom, under Generate policy based on CloudTrail events).
3. Choose the time period, the Region ap-south-1 and your trail, and let it create the service role it needs.
4. When it finishes (it can take several minutes), open the generated policy, replace any wildcards with your real ARNs, and compare it with what you attached in Step 4.

Generated policies list the actions used, but they don't know which resources should be allowed, so always finish them by hand.

### Step 12. Restrict who can use Session Manager

Session Manager is controlled entirely by IAM, which is why app-private needs no SSH port. The instance side is EC2-SSM-Role. The person side is ssm:StartSession on the instances they may reach. Your [Session Manager guide](../02-website-on-ec2/02-session-manager.md) has the full setup and a section called "Giving a person Session Manager access" with an IP-restricted policy. This guide doesn't repeat it.

One IAM idea to add on top of that guide: scope StartSession by tag instead of by instance ID, so new servers are covered automatically.

```json
{
  "Effect": "Allow",
  "Action": "ssm:StartSession",
  "Resource": "arn:aws:ec2:ap-south-1:<ACCOUNT_ID>:instance/*",
  "Condition": { "StringEquals": { "ssm:resourceTag/Env": "lab" } }
}
```

Add the tag Env=lab to app-private and web-public, and this person can open sessions to those two and nothing else. Keep the other statements from the Session Manager guide (such as ssm:TerminateSession on their own sessions) alongside it.

## Part C: Credentials, identity and housekeeping

### Step 13. MFA and credential hygiene

Root user:

1. Sign in as root once and turn on MFA: account menu at the top right, Security credentials, Assign MFA device. A passkey or hardware key is stronger than an authenticator app.
2. Delete any root access keys. The root user should have none.
3. Sign out and use bayazid-admin for everything else.

In an AWS Organization you can go further and remove root credentials from member accounts altogether with centralized root access management. Your [AWS Organizations guide](../09-security-networking/03-aws-organizations.md) covers it in the root and break-glass section.

IAM users:

- Every user with a console password has MFA. A user can have more than one MFA device.
- Set a password policy: IAM, Account settings, Password policy.
- Avoid access keys for people. Use CloudShell, or aws configure sso with Identity Center, or aws login, which gives short-lived credentials. If a key is unavoidable, rotate it and delete it when it is no longer used.
- Never put access keys in code, Git, an AMI or a user-data script. Servers use roles.

Find old credentials with the credential report:

```bash
aws iam generate-credential-report
aws iam get-credential-report --query Content --output text | base64 -d | cut -d, -f1,4,5,8,9,10,11 | column -t -s,
```

It lists every user, whether they have a password and MFA, and when each key was last used. Last accessed information shows which services a user or role has used recently:

```bash
JOB=$(aws iam generate-service-last-accessed-details --arn arn:aws:iam::$ACCOUNT_ID:role/EC2-SSM-Role --query JobId --output text)
sleep 5
aws iam get-service-last-accessed-details --job-id $JOB --query 'ServicesLastAccessed[?TotalAuthenticatedEntities>`0`].[ServiceNamespace,LastAuthenticated]' --output table
```

A policy that blocks almost everything until the user signs in with MFA, adapted from the AWS example. Attach it to a test user first, because a mistake here can lock a user out:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "DenyMostWithoutMFA",
    "Effect": "Deny",
    "NotAction": [
      "iam:CreateVirtualMFADevice",
      "iam:EnableMFADevice",
      "iam:GetUser",
      "iam:ListMFADevices",
      "iam:ListVirtualMFADevices",
      "iam:ResyncMFADevice",
      "iam:ChangePassword",
      "iam:GetAccountPasswordPolicy",
      "sts:GetSessionToken"
    ],
    "Resource": "*",
    "Condition": { "BoolIfExists": { "aws:MultiFactorAuthPresent": "false" } }
  }]
}
```

BoolIfExists matters: with plain Bool, requests made with long-term access keys (where the MFA key is missing) would not be denied.

### Step 14. IAM Identity Center for people

IAM users are fine for one lab account. Once you have several accounts, people should sign in through IAM Identity Center instead:

- **Users and groups** live in Identity Center (or come from Google Workspace, Okta or Microsoft Entra ID).
- **Permission sets** are templates of policies, such as AdministratorAccess or a custom read-only set.
- **Assignments** give a group a permission set in an account. Behind the scenes Identity Center creates a role in that account, and signing in assumes it.
- **Sign-in** is one portal with MFA, and the CLI gets short-lived credentials with aws configure sso and aws sso login. No access keys.

Setting it up, creating permission sets and the CLI login are step by step in the [AWS Organizations guide](../09-security-networking/03-aws-organizations.md) (the Identity Center steps). The same guide covers SCPs and RCPs, the organization-level ceilings from section 4.

### Step 15. Clean up

Remove what this guide created. In CloudShell:

```bash
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET=lab-app-files-$ACCOUNT_ID
aws iam delete-role-policy --role-name EC2-SSM-Role --policy-name AppS3Access
aws iam delete-role-permissions-boundary --role-name LabS3Role
aws iam detach-role-policy --role-name LabS3Role --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess
aws iam delete-role --role-name LabS3Role
aws iam delete-policy --policy-arn arn:aws:iam::$ACCOUNT_ID:policy/LabBoundary
aws s3 rm s3://$BUCKET --recursive
aws s3api delete-bucket --bucket $BUCKET
aws accessanalyzer delete-analyzer --analyzer-name lab-external
```

Also remove the inline sts:AssumeRole policy from bayazid-admin if you added one in Step 7, and delete any CloudTrail trail and policy-generation role you created only for Step 11. Keep IMDSv2 required and keep EC2-SSM-Role: the lab needs it for Session Manager.

### 16. Troubleshooting

Commands to run first:

```bash
aws sts get-caller-identity                     # who am I right now
aws iam simulate-principal-policy ...           # would this be allowed (Step 5)
aws iam list-attached-role-policies --role-name <ROLE>
aws iam list-role-policies --role-name <ROLE>
aws iam get-role --role-name <ROLE> --query 'Role.[AssumeRolePolicyDocument,PermissionsBoundary]'
```

Most AccessDenied messages now say which kind of policy blocked the call (identity-based, resource-based, permissions boundary, session policy or SCP) and whether it was an explicit or implicit deny. Read the whole message first.

| What you see | Usual cause and fix |
| --- | --- |
| AccessDenied ... because no identity-based policy allows the action | The user or role has no Allow for it. Add the action to its policy, with the right resource ARN. |
| AccessDenied ... with an explicit deny in an identity-based policy | A Deny statement matches. Find it with list-role-policies and list-attached-role-policies, and narrow or remove it. |
| AccessDenied ... because no permissions boundary allows the action | The identity policy allows it but the boundary doesn't. Add it to the boundary policy if it should be allowed. |
| AccessDenied ... with an explicit deny in a service control policy | An SCP on the account or OU blocks it. Only the management account can change that. |
| s3 ls works but s3 cp of an object fails (or the other way round) | Bucket ARN and object ARN mixed up. ListBucket needs the bucket ARN, GetObject and PutObject need bucket/\*. |
| aws s3 ls with no bucket name fails on the server | s3:ListAllMyBuckets isn't granted, which is normal for a least-privilege role. List the bucket by name instead. |
| Unable to locate credentials on an EC2 instance | No instance profile attached, or IMDS is turned off. EC2, Actions, Security, Modify IAM role. Check the metadata options. |
| curl to 169.254.169.254 returns 401 | IMDSv2 is required and the request had no token. Use the token commands from Step 1. The CLI and SDKs handle this themselves. |
| Instance shows as not managed in Session Manager | EC2-SSM-Role missing from the instance, no route to the SSM endpoints, or the agent stopped. See the Session Manager guide's troubleshooting. |
| Switch role says invalid information | The role's trust policy doesn't name you, you lack sts:AssumeRole, or the trust policy needs MFA and you signed in without it. |
| not authorized to perform iam:PassRole | Launching an instance or service with a role needs iam:PassRole on that role's ARN. Add it, scoped to that role. |
| New policy works in the simulator but the real call fails | The simulator only checks the policies it is given and the context you pass it. Check the bucket or key policy, conditions such as source IP or MFA, and the exact resource ARN. |
| Change doesn't seem to apply | IAM is eventually consistent. Wait a few seconds and retry before changing anything else. |
| MalformedPolicyDocument | JSON error, a typo in an action, or Principal used in an identity policy. Run aws accessanalyzer validate-policy on the file. |
| LimitExceeded when attaching a policy | Too many managed policies on the role or user. Merge policies, or raise the quota in Service Quotas. |

### 17. Related guides

- [Session Manager guide](../02-website-on-ec2/02-session-manager.md): the instance role, the agent, VPC endpoints and IP-restricted access for a person.
- [AWS Organizations guide](../09-security-networking/03-aws-organizations.md): SCPs, RCPs, IAM Identity Center and root access management.
- [Secrets Manager guide](../03-storage-databases-monitoring/03-secrets-manager.md): storing app secrets and giving a role access to one secret.
- [DevSecOps guide](../09-security-networking/02-devsecops.md): checking IAM policies and secrets in a pipeline.

### 18. Quick reference

```bash
aws sts get-caller-identity
aws iam get-role --role-name <ROLE>
aws iam list-attached-role-policies --role-name <ROLE>
aws iam put-role-policy --role-name <ROLE> --policy-name <NAME> --policy-document file://p.json
aws iam put-role-permissions-boundary --role-name <ROLE> --permissions-boundary <POLICY_ARN>
aws iam simulate-principal-policy --policy-source-arn <ARN> --action-names <ACTION> --resource-arns <ARN>
aws accessanalyzer validate-policy --policy-type IDENTITY_POLICY --policy-document file://p.json
aws sts assume-role --role-arn <ARN> --role-session-name test
aws iam generate-credential-report
```

Order to remember: explicit deny first, then the ceilings (SCP, RCP, boundary, session policy), then at least one Allow. Servers use roles, people use MFA, and nobody uses root.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/iam-in-depth/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/iam-in-depth/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: CloudWatch monitoring](../03-storage-databases-monitoring/07-cloudwatch.md) · [Phase index](README.md) · [Next: Terraform on AWS →](02-terraform.md)

<!-- /github-only -->
