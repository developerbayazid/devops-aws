<!-- github-only -->

[Home](../../README.md) / [Phase 9: Security, governance and advanced networking](README.md) / AWS Organizations and multi-account setup

[← Previous: DevSecOps](02-devsecops.md) · [Phase index](README.md) · [Next: Advanced networking: peering, Transit Gateway, VPN and endpoints →](04-advanced-networking.md)

<!-- /github-only -->

# AWS Organizations and multi-account setup

> 🎬 **Visual lessons:** browse the [handbook website](https://devops-aws-handbooks.vercel.app/)\
> **Guide 3 of 4** in Phase 9: Security, governance and advanced networking\
> **Know first:** IAM in depth and the billing guide.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

- [Part A: The ideas](#part-a-the-ideas)
  - [Why use several AWS accounts](#why-use-several-aws-accounts)
  - [Key terms](#key-terms)
  - [The account layout for this lab](#the-account-layout-for-this-lab)
- [Part B: Create the organization](#part-b-create-the-organization)
  - [Step 0: Before you start](#step-0-before-you-start)
  - [Step 1: Create the organization](#step-1-create-the-organization)
  - [Step 2: Create the organizational units](#step-2-create-the-organizational-units)
  - [Step 3: Create new member accounts](#step-3-create-new-member-accounts)
  - [Step 4: Invite an existing account (your current lab)](#step-4-invite-an-existing-account-your-current-lab)
  - [Step 5: Move accounts into their OUs](#step-5-move-accounts-into-their-ous)
  - [Step 6: Switch roles into a member account](#step-6-switch-roles-into-a-member-account)
- [Part C: Sign in with IAM Identity Center](#part-c-sign-in-with-iam-identity-center)
  - [Step 7: Enable IAM Identity Center](#step-7-enable-iam-identity-center)
  - [Step 8: Create your user and groups](#step-8-create-your-user-and-groups)
  - [Step 9: Create permission sets](#step-9-create-permission-sets)
  - [Step 10: Assign groups to accounts](#step-10-assign-groups-to-accounts)
  - [Step 11: Use Identity Center from the CLI](#step-11-use-identity-center-from-the-cli)
- [Part D: Guardrails with service control policies](#part-d-guardrails-with-service-control-policies)
  - [How SCPs work](#how-scps-work)
  - [Step 12: Turn on SCPs](#step-12-turn-on-scps)
  - [Step 13: SCP 1, stop accounts leaving the organization](#step-13-scp-1-stop-accounts-leaving-the-organization)
  - [Step 14: SCP 2, keep work in Mumbai](#step-14-scp-2-keep-work-in-mumbai)
  - [Step 15: SCP 3, protect logging and security settings](#step-15-scp-3-protect-logging-and-security-settings)
  - [Step 16: Test the guardrails](#step-16-test-the-guardrails)
  - [Other policy types, one line each](#other-policy-types-one-line-each)
- [Part E: One bill and central services](#part-e-one-bill-and-central-services)
  - [Step 17: Consolidated billing](#step-17-consolidated-billing)
  - [Step 18: Trusted access and delegated administrators](#step-18-trusted-access-and-delegated-administrators)
  - [Step 19: Organization-wide CloudTrail](#step-19-organization-wide-cloudtrail)
  - [Step 20: AWS Config across accounts](#step-20-aws-config-across-accounts)
  - [Step 21: AWS Control Tower, the guided option](#step-21-aws-control-tower-the-guided-option)
- [Part F: Keep it safe](#part-f-keep-it-safe)
  - [Step 22: Root users and break-glass access](#step-22-root-users-and-break-glass-access)
  - [Step 23: Good habits](#step-23-good-habits)
- [Part G: Clean up](#part-g-clean-up)
  - [Step 24: Close accounts and remove the organization](#step-24-close-accounts-and-remove-the-organization)
- [Troubleshooting](#troubleshooting)
- [Quick reference](#quick-reference)
- [Related guides](#related-guides)

<!-- /github-only -->

This guide sets up AWS Organizations for your Mumbai lab (ap-south-1): one management account, a few member accounts sorted into organizational units, single sign-on with IAM Identity Center, service control policies as guardrails, one bill, and org-wide logging. Each step has numbered console clicks, the matching CLI commands, and a check that it worked. Cost alerts are in the [Billing alerts and cost control guide](../01-foundations/01-billing-alerts-and-cost-control.md), and reaching EC2 servers without SSH is in the [Session Manager guide](../02-website-on-ec2/02-session-manager.md), so this guide points to them instead of repeating them.

Feature names and limits were checked on AWS's own documentation on December 15, 2026. No prices are quoted. Check the AWS pricing pages before you turn on anything that records or stores data, such as AWS Config or a CloudTrail trail with extra event types.

## Part A: The ideas

### Why use several AWS accounts

An AWS account is the strongest boundary AWS gives you. IAM policies inside one account can be wrong; a separate account keeps a mistake, a leaked key or a runaway bill in one place.

- **Blast radius:** a mistake in the dev account cannot delete the prod database, because prod is another account.
- **Security:** logs live in an account that developers cannot change, so nobody can hide what they did.
- **Billing:** each account's spend shows on its own line, so you see what dev costs against prod without tagging every resource.
- **Limits:** service quotas (EC2 vCPUs, Elastic IPs and so on) are per account, so one team cannot use up another's.
- **Clean experiments:** a sandbox account can be closed when you are done, and everything in it goes with it.

AWS Organizations is the free service that groups these accounts, gives them one bill, and lets you apply guardrails from one place.

### Key terms

| Term | What it means | In your lab |
| --- | --- | --- |
| Organization | The group of accounts you manage together. It has one ID like o-exampleorgid. | One organization |
| Management account | The account that created the organization. It pays the bill and manages the rest. Service control policies never restrict it. | lab-management |
| Member account | Any other account in the organization. | lab-log-archive, lab-security, lab-dev, lab-prod, lab-sandbox |
| Root | The top container of the organization (not the same thing as the root user). Policies attached here reach every member account. | Root |
| Organizational unit (OU) | A folder of accounts. Policies attached to an OU reach every account inside it. OUs can nest up to 5 levels. | Security, Infrastructure, Workloads, Sandbox |
| Service control policy (SCP) | A guardrail that sets the most that IAM users and roles in member accounts can do. It never grants anything by itself. | Deny leaving, region lock, protect logging |
| IAM Identity Center | Single sign-on. One sign-in page gives each person roles in the accounts you choose, so you need no IAM users. | Your daily sign-in |
| Permission set | A template of permissions that Identity Center turns into a role in each account you assign it to. | AdministratorAccess, ReadOnlyAccess |
| Delegated administrator | A member account you allow to run an AWS service for the whole organization, so you can stay out of the management account. | lab-security |

### The account layout for this lab

The layout below follows AWS's multi-account guidance at a size that suits one person learning. You can create every account now or only the ones you need today. The OUs cost nothing, so create all of them.

```
Root
├── Security OU
│   ├── lab-log-archive   (CloudTrail and Config logs, read-only for everyone)
│   └── lab-security      (security tools, delegated administrator)
├── Infrastructure OU     (later: shared networking, DNS)
├── Workloads OU
│   ├── Dev OU
│   │   └── lab-dev       (your current lab: VPC, EC2, ALB, RDS)
│   ├── Staging OU        (empty for now)
│   └── Prod OU
│       └── lab-prod
└── Sandbox OU
    └── lab-sandbox       (try anything, close it when done)
lab-management sits at the root and runs nothing but the organization.
```

Rules that keep this layout useful:

- Run no workloads in lab-management. SCPs never apply to it, so it is the one account your guardrails cannot protect.
- Put policies on OUs, not on single accounts. A new account placed in the Prod OU then gets every prod rule at once.
- Keep Dev and Prod in different accounts even when they hold the same app. That is the whole point of the layout.

## Part B: Create the organization

### Step 0: Before you start

1. **Pick the management account.** AWS recommends a clean account that holds nothing but the organization. If your current lab account already has the VPC, EC2, ALB and RDS in it, the cleaner route is to sign up a new account to be lab-management and then invite the current lab account in as lab-dev (Step 4). The quicker route is to turn the current account into the management account, but then SCPs will never apply to your lab resources.
2. **Know the free plan rule.** AWS's Free Tier page says a free account plan upgrades to the paid plan automatically when the account creates or joins AWS Organizations or sets up an AWS Control Tower landing zone. Read the Free Tier terms and check your credits before you create or join an organization.
3. **Plan your email addresses.** Every AWS account needs its own email address, which becomes its root user sign-in. With Gmail you can use plus addresses that all land in one inbox, for example you+aws-mgmt@gmail.com, you+aws-dev@gmail.com and you+aws-prod@gmail.com.
4. **Secure the management account first.** Turn on MFA for its root user (Step 22), and sign in for daily work as an IAM user or role with admin rights, not as root.
5. **Set your Region.** Organizations is a global service, but pick **Asia Pacific (Mumbai) ap-south-1** at the top right anyway, because Identity Center, CloudTrail and Config in later steps are created in the Region you are in.
6. **Set up the CLI profile for the management account** if you will use the CLI steps:

```bash
aws configure --profile mgmt
aws sts get-caller-identity --profile mgmt
```

### Step 1: Create the organization

1. Sign in to lab-management and open the **AWS Organizations** console.
2. Choose **Create an organization**.
3. Confirm. The organization is created with **All features** turned on, which you need for SCPs, Identity Center and the rest of this guide. (The other mode, consolidated billing only, gives you one bill and nothing else.)
4. AWS sends a verification email to the management account's address. Open it and choose **Verify email address**. You must verify before you can invite existing accounts.
5. On the **AWS accounts** page you now see **Root** with lab-management under it, marked as the management account.

CLI:

```bash
aws organizations create-organization --feature-set ALL --profile mgmt
aws organizations describe-organization --profile mgmt
aws organizations list-roots --profile mgmt
```

Check: describe-organization shows "FeatureSet": "ALL" and your management account ID. Write down the organization ID (o-...) and root ID (r-...).

### Step 2: Create the organizational units

1. In the Organizations console, open **AWS accounts**.
2. Select the checkbox next to **Root**, then choose **Actions** and **Create new** under Organizational unit.
3. Name it **Security** and choose **Create organizational unit**.
4. Repeat for **Infrastructure**, **Workloads** and **Sandbox** under Root.
5. Select **Workloads**, choose **Actions**, **Create new**, and create **Dev**, **Staging** and **Prod** inside it.

CLI (replace r-exampleroot with your root ID and ou-exam-workloads with the Workloads OU ID that the first command group prints):

```bash
aws organizations create-organizational-unit --parent-id r-exampleroot --name Security --profile mgmt
aws organizations create-organizational-unit --parent-id r-exampleroot --name Infrastructure --profile mgmt
aws organizations create-organizational-unit --parent-id r-exampleroot --name Workloads --profile mgmt
aws organizations create-organizational-unit --parent-id r-exampleroot --name Sandbox --profile mgmt
aws organizations create-organizational-unit --parent-id ou-exam-workloads --name Dev --profile mgmt
aws organizations create-organizational-unit --parent-id ou-exam-workloads --name Staging --profile mgmt
aws organizations create-organizational-unit --parent-id ou-exam-workloads --name Prod --profile mgmt
aws organizations list-organizational-units-for-parent --parent-id r-exampleroot --profile mgmt
```

Check: the AWS accounts page shows the tree from Part A, with Dev, Staging and Prod nested under Workloads.

### Step 3: Create new member accounts

New accounts are always created at the Root. You move them into an OU in Step 5.

1. On the **AWS accounts** page, choose **Add an AWS account**.
2. Keep **Create an AWS account** selected.
3. **AWS account name:** lab-log-archive.
4. **Email address of the account's owner:** an address no other AWS account uses, for example you+aws-logs@gmail.com.
5. **IAM role name:** leave it blank. Organizations then creates a role called **OrganizationAccountAccessRole** in the new account, which lets admins in the management account act in it. Keep this default name in every account.
6. Optional tags, for example Key **Environment**, Value **security**.
7. Choose **Create AWS account**. It takes a few minutes.
8. Repeat for lab-security, lab-prod and lab-sandbox. If you chose the quick route in Step 0, also create lab-dev here.

CLI:

```bash
aws organizations create-account --email you+aws-logs@gmail.com --account-name lab-log-archive --profile mgmt
aws organizations describe-create-account-status --create-account-request-id car-example111 --profile mgmt
aws organizations list-accounts --profile mgmt
```

Check: the State in describe-create-account-status moves from IN_PROGRESS to SUCCEEDED and gives the new AccountId.

Good to know about new accounts:

- An organization allows 10 accounts by default. You can ask for more in the **Service Quotas** console from the management account.
- New accounts copy the management account's contact details and get no AWS marketing email.
- Accounts created by Organizations have no root user password. That is safer, and Step 22 shows how to keep it that way.
- Any policy attached to Root applies to the new account the moment it is created.

### Step 4: Invite an existing account (your current lab)

Use this when lab-dev already exists as its own AWS account.

1. In lab-management, on **AWS accounts**, choose **Add an AWS account**, then **Invite an existing AWS account**.
2. Enter the lab account's email address or 12-digit account ID, add a note if you like, and choose **Send invitation**.
3. Sign in to the lab account. Open the **AWS Organizations** console, choose **Invitations**, read it and choose **Accept invitation**. Remember the free plan rule from Step 0.
4. **Create OrganizationAccountAccessRole by hand.** Invited accounts do not get it automatically. In the lab account open **IAM**, **Roles**, **Create role**.
5. Choose **AWS account**, then **Another AWS account**, and enter the management account ID.
6. Attach the **AdministratorAccess** policy, name the role **OrganizationAccountAccessRole** and choose **Create role**.

CLI (run in the lab account for the role):

```bash
aws organizations invite-account-to-organization --target Type=ACCOUNT,Id=222222222222 --profile mgmt
aws organizations list-handshakes-for-account --profile lab
aws organizations accept-handshake --handshake-id h-example111 --profile lab
aws iam create-role --role-name OrganizationAccountAccessRole --assume-role-policy-document file://trust-mgmt.json --profile lab
aws iam attach-role-policy --role-name OrganizationAccountAccessRole --policy-arn arn:aws:iam::aws:policy/AdministratorAccess --profile lab
```

trust-mgmt.json (111111111111 is the management account ID):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::111111111111:root" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

Check: the lab account shows on the AWS accounts page, and Step 6 switching into it works.

### Step 5: Move accounts into their OUs

1. On **AWS accounts**, select the checkbox next to lab-log-archive.
2. Choose **Actions**, then **Move** under AWS account.
3. Choose the **Security** OU and choose **Move AWS account**.
4. Move lab-security to Security, lab-dev to Workloads \> Dev, lab-prod to Workloads \> Prod and lab-sandbox to Sandbox. lab-management stays at Root.

CLI:

```bash
aws organizations move-account --account-id 333333333333 --source-parent-id r-exampleroot --destination-parent-id ou-exam-security --profile mgmt
aws organizations list-accounts-for-parent --parent-id ou-exam-security --profile mgmt
```

Check: each OU lists the right accounts.

### Step 6: Switch roles into a member account

This is the quick way in before Identity Center is set up, and the fallback if Identity Center ever breaks.

1. Signed in to lab-management as an admin IAM user or role, open the account menu at the top right and choose **Switch role**.
2. **Account ID:** the member account ID, for example lab-dev's.
3. **IAM role name:** OrganizationAccountAccessRole.
4. **Display name:** lab-dev, and pick a colour (for example green for dev, red for prod) so you always see where you are.
5. Choose **Switch role**. The top bar now shows lab-dev. Choose **Switch back** to return.

The root user cannot switch roles, which is one more reason not to use it.

CLI profile in ~/.aws/config:

```ini
[profile lab-dev-admin]
role_arn = arn:aws:iam::222222222222:role/OrganizationAccountAccessRole
source_profile = mgmt
region = ap-south-1
```

Then run:

```bash
aws sts get-caller-identity --profile lab-dev-admin
```

Check: the Account in the output is lab-dev's ID and the Arn ends in assumed-role/OrganizationAccountAccessRole/...

## Part C: Sign in with IAM Identity Center

Identity Center replaces IAM users. You get one sign-in page (the AWS access portal), one password with MFA, and short-lived credentials for each account. Nothing long-lived sits in ~/.aws/credentials.

### Step 7: Enable IAM Identity Center

1. In lab-management, with **ap-south-1** selected, open **IAM Identity Center** and choose **Enable**.
2. Choose the organization instance (enable with AWS Organizations). An account instance cannot give access to AWS accounts.
3. If the console lets you choose whether to manage AWS account access, make sure it is turned on, because this guide needs it. If you skipped it, turn it on later in the instance settings.
4. The identity source is the **Identity Center directory** by default. Keep it; you can connect Google Workspace or Microsoft Entra ID later.
5. Open **Settings** and note the **AWS access portal URL**. Bookmark it. You can set a friendlier subdomain there.
6. Under **Authentication**, require MFA for every sign-in.

Identity Center lives in one Region. Pick it once, because moving it later means setting it up again.

Optional but recommended: register lab-security as the **delegated administrator** for Identity Center (Settings, Management), so day-to-day user changes happen outside the management account.

### Step 8: Create your user and groups

1. Choose **Groups**, **Create group**, and create **Admins**, **Developers** and **ReadOnly**.
2. Choose **Users**, **Add user**.
3. **Username:** your name (it cannot be changed later). Choose **Send an email to this user with password setup instructions**, fill in email and names, then **Next**.
4. Add the user to **Admins**, choose **Next** and **Add user**.
5. Open the invitation email (from no-reply@signin.aws or no-reply@login.awsapps.com), set your password and register an MFA device.

### Step 9: Create permission sets

1. Under **Multi-account permissions**, choose **Permission sets**, then **Create permission set**.
2. Choose **Predefined permission set** and pick **AdministratorAccess**. Choose **Next**.
3. Set **Session duration** to 1 hour or more as you like, then **Next** and **Create**.
4. Repeat with **ReadOnlyAccess**. You can also create **PowerUserAccess** (everything except IAM and Organizations), which suits developers.
5. For a custom set, choose **Custom permission set** and attach AWS managed policies or paste an inline policy.

### Step 10: Assign groups to accounts

1. Choose **AWS accounts** under Multi-account permissions.
2. Select lab-dev, lab-sandbox and lab-prod, then **Assign users or groups**.
3. Choose the **Admins** group, **Next**, choose **AdministratorAccess**, **Next**, **Submit**.
4. Assign **ReadOnly** with **ReadOnlyAccess** to lab-prod, lab-security and lab-log-archive.
5. Keep assignments to lab-management to the fewest people possible.

Identity Center creates a role named AWSReservedSSO_AdministratorAccess\_... in each assigned account. Do not edit those roles in IAM; change the permission set instead.

Check: open your access portal URL, sign in, and you see each account with its roles. Choose **AdministratorAccess** next to lab-dev to open its console.

### Step 11: Use Identity Center from the CLI

```bash
aws configure sso
```

Answer the prompts:

- **SSO session name:** lab
- **SSO start URL:** your AWS access portal URL
- **SSO region:** ap-south-1
- **SSO registration scopes:** press Enter for the default (sso:account:access)
- Pick lab-dev and AdministratorAccess in the browser window, set default Region ap-south-1, and name the profile **lab-dev**.

```bash
aws sso login --sso-session lab
aws sts get-caller-identity --profile lab-dev
aws ec2 describe-instances --profile lab-dev --region ap-south-1
aws sso logout
```

The credentials expire with the session, so you never store access keys. Your Session Manager guide works the same way with this profile: add --profile lab-dev to the aws ssm start-session command.

After Identity Center works, delete any old IAM users and access keys you made for yourself in member accounts.

## Part D: Guardrails with service control policies

### How SCPs work

- An SCP limits what IAM users and roles in member accounts can do, including the member account's root user. It never grants anything. A person still needs an IAM policy or permission set that allows the action.
- When SCPs are turned on, AWS attaches **FullAWSAccess** to the root, every OU and every account. Keep it there and add Deny policies next to it. If you detach it without putting another allow in its place, every action in the member accounts fails.
- SCPs do not affect the management account or service-linked roles.
- An action must be allowed at every level from Root down to the account. A Deny anywhere on that path wins.
- Limits: 10,240 characters per SCP and up to 10 SCPs on each root, OU or account.
- Allow statements can now use Condition, but their Resource must be "\*". The Principal and NotPrincipal elements are not supported.

### Step 12: Turn on SCPs

1. In the Organizations console choose **Policies**, then **Service control policies**.
2. Choose **Enable service control policies**.

CLI:

```bash
aws organizations enable-policy-type --root-id r-exampleroot --policy-type SERVICE_CONTROL_POLICY --profile mgmt
```

### Step 13: SCP 1, stop accounts leaving the organization

Without this, an admin in a member account could take the account out of your guardrails and your bill.

1. Choose **Service control policies**, **Create policy**.
2. **Policy name:** deny-leave-org. Paste the JSON below in the editor and choose **Create policy**.
3. Select the policy, choose **Targets**, **Attach**, select **Root** and choose **Attach policy**.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyLeaveOrganization",
      "Effect": "Deny",
      "Action": "organizations:LeaveOrganization",
      "Resource": "*"
    }
  ]
}
```

### Step 14: SCP 2, keep work in Mumbai

This blocks Regions you do not use, so a leaked key cannot start servers in a Region you never look at. It allows ap-south-1 for the lab and us-east-1, because billing alarms, ACM certificates for CloudFront and some global services run there. Global services are listed under NotAction so they keep working. The exception at the bottom lets OrganizationAccountAccessRole fix things anywhere.

Attach it to the **Workloads** and **Sandbox** OUs first, test, then decide whether Security needs it.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyOutsideMumbaiAndUsEast1",
      "Effect": "Deny",
      "NotAction": [
        "cloudfront:*",
        "iam:*",
        "organizations:*",
        "route53:*",
        "route53domains:*",
        "support:*",
        "budgets:*",
        "ce:*",
        "health:*",
        "sts:*",
        "waf:*",
        "globalaccelerator:*"
      ],
      "Resource": "*",
      "Condition": {
        "StringNotEquals": {
          "aws:RequestedRegion": ["ap-south-1", "us-east-1"]
        },
        "ArnNotLike": {
          "aws:PrincipalArn": "arn:aws:iam::*:role/OrganizationAccountAccessRole"
        }
      }
    }
  ]
}
```

Name it region-lock-mumbai. If a service you use breaks with an explicit deny in a service control policy error, check whether it is global and add it to NotAction.

### Step 15: SCP 3, protect logging and security settings

Organization trails live in the management account, so member accounts already cannot change them. This SCP also stops anyone in a member account from turning off their own trails, AWS Config or GuardDuty.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ProtectAuditServices",
      "Effect": "Deny",
      "Action": [
        "cloudtrail:StopLogging",
        "cloudtrail:DeleteTrail",
        "cloudtrail:UpdateTrail",
        "cloudtrail:PutEventSelectors",
        "config:StopConfigurationRecorder",
        "config:DeleteConfigurationRecorder",
        "config:DeleteDeliveryChannel",
        "guardduty:DeleteDetector",
        "guardduty:DisassociateFromAdministratorAccount"
      ],
      "Resource": "*",
      "Condition": {
        "ArnNotLike": {
          "aws:PrincipalArn": "arn:aws:iam::*:role/OrganizationAccountAccessRole"
        }
      }
    }
  ]
}
```

Name it protect-audit and attach it to Root.

### Step 16: Test the guardrails

1. Sign in through the access portal to lab-sandbox with AdministratorAccess.
2. Switch the console Region to **Europe (Ireland)** and try to launch an EC2 instance. You should get an error that says the action was denied by a service control policy.
3. Back in ap-south-1, launching works as before.
4. From the CLI, aws organizations leave-organization --profile lab-sandbox should fail with AccessDenied.
5. In the Organizations console, open an account and its **Policies** tab to see every SCP that reaches it, inherited ones included.

CLI to see what is attached:

```bash
aws organizations list-policies-for-target --target-id 222222222222 --filter SERVICE_CONTROL_POLICY --profile mgmt
```

### Other policy types, one line each

- **Resource control policies (RCPs):** like SCPs but set the most that can be done to your resources (for example S3 buckets or KMS keys), even by principals from outside the organization. Up to 5 per target, 5,120 characters each.
- **Tag policies:** set allowed tag keys and values, such as Environment = dev, staging or prod, and report or block resources that do not follow them.
- **Backup policies:** push AWS Backup plans to every account in an OU.
- **AI services opt-out policies:** stop AWS AI services from storing or using your content to improve the services.
- **Declarative policies:** set a service's configuration across accounts and keep it set. AWS lists EC2, S3, GuardDuty, Inspector, Security Hub, Amazon Bedrock and others. An example is blocking public access to EC2 AMIs everywhere.
- **Chat applications policies:** control which Slack or Microsoft Teams channels can reach your accounts.

## Part E: One bill and central services

### Step 17: Consolidated billing

This works as soon as the organization exists.

1. In lab-management open **Billing and Cost Management**. The bill now covers every member account.
2. In **Cost Explorer**, group by **Linked account** to see each account's spend.
3. Create one budget per account by filtering on its linked account. Your Billing alerts guide has the budget and alarm steps; add the account filter there.
4. Cost allocation tags are activated only in the management account, and then apply to the whole organization.
5. Usage across accounts is combined for volume pricing tiers, so the organization can reach lower tier prices sooner than one account alone.

Member account admins can see only their own account's costs unless you give them more.

### Step 18: Trusted access and delegated administrators

Many AWS services can work across the whole organization. Two settings control this:

- **Trusted access** lets the service create what it needs in every account. Turn it on from the service's own console where you can, because the service then sets itself up correctly.
- **Delegated administrator** lets a member account run that service for everyone, so you rarely sign in to lab-management.
1. In the Organizations console open **Services** to see which services can integrate and whether trusted access is on.
2. In each service's own console (for example GuardDuty, Security Hub, IAM Access Analyzer, AWS Config, CloudTrail, Identity Center), look for the delegated administrator setting and enter lab-security's account ID.

CLI to check:

```bash
aws organizations list-aws-service-access-for-organization --profile mgmt
aws organizations list-delegated-administrators --profile mgmt
```

CloudTrail allows up to three delegated administrators. The management account still owns organization trails, even ones a delegated administrator creates.

### Step 19: Organization-wide CloudTrail

One trail in ap-south-1 records API activity in every account, including accounts you add later.

1. In lab-management (or the CloudTrail delegated administrator), open **CloudTrail**, then **Trails**, **Create trail**.
2. **Trail name:** lab-org-trail.
3. Tick **Enable for all accounts in my organization**.
4. **Storage location:** create a new S3 bucket, or pick a bucket in lab-log-archive whose bucket policy allows CloudTrail to write. Keeping logs in lab-log-archive is the AWS pattern, so nobody who works in dev or prod can delete them.
5. Keep **Log file SSE-KMS encryption** on if you want to manage the key; otherwise keep the default S3 encryption.
6. Turn on **Log file validation**.
7. Keep management events only to start. Data events and Insights cost more.
8. Choose **Create trail**.

Check: after about 15 minutes the bucket has folders under AWSLogs/o-exampleorgid/ for each account ID. Member accounts can see the trail in their CloudTrail console but cannot change or delete it.

### Step 20: AWS Config across accounts

AWS Config records how resources are set up and checks them against rules. It charges per item recorded and per rule check, so turn it on with care in a lab.

1. In each account and Region you want covered, turn on the configuration recorder. A quick way is a CloudFormation StackSet from lab-management that targets the Workloads OU.
2. Register lab-security as the delegated administrator for AWS Config.
3. In lab-security, open **AWS Config**, **Aggregators**, **Create aggregator**, and choose **Add my organization** so one view shows all accounts.
4. Add a few managed rules through a conformance pack, for example checks that S3 buckets block public access and that EBS volumes are encrypted.

For a cheaper lab, record only the resource types you care about (EC2, security groups, S3, IAM) instead of all of them.

### Step 21: AWS Control Tower, the guided option

Control Tower builds most of Parts B to E for you as a landing zone: an organization, shared Log Archive and Audit accounts, an org-wide trail, Identity Center, and a library of controls (preventive SCPs, detective Config rules, proactive checks). New accounts come from **Account Factory** with the baseline already in place.

- Landing zone version 4.0 lets you turn each integration (AWS Config, CloudTrail, security roles, AWS Backup) on or off, and no longer forces a Security OU on you.
- Choose your home Region (ap-south-1) carefully. Changing it later means taking the landing zone down with AWS Support's help.
- If you use Control Tower, create accounts with Account Factory, not straight from Organizations, or they will not be enrolled.
- Setting up a landing zone also moves a free plan account to the paid plan.
- When to use it: once you understand the pieces from this guide and want them kept in line automatically. Building by hand first is the better way to learn.

## Part F: Keep it safe

### Step 22: Root users and break-glass access

1. **Management account root:** turn on MFA (IAM, **Security credentials**, **Assign MFA device**). You can register more than one device, so add a second as a backup. Delete any root access keys.
2. **Use root only for the few tasks that need it**, such as changing the account's contact details or closing the account. Everything else goes through Identity Center.
3. **Member account roots:** in lab-management open **IAM**, **Root access management**, choose **Enable**, and turn on both **Root credentials management** and **Privileged root actions in member accounts**. Optionally make lab-security the delegated administrator. Then for any member account that has root credentials (an invited account), choose **Take privileged action** and **Delete root user credentials**.
4. **Break-glass access:** keep one emergency way in that does not depend on Identity Center. This is the management account root with MFA, plus one IAM user in lab-management with AdministratorAccess, MFA and no access keys. Store its password offline. Test it every few months.
5. **Alert on use:** in lab-management, create an EventBridge rule for ConsoleLogin events by the root user or the break-glass user and send them to an SNS topic that emails you. Your Billing alerts guide shows the SNS steps.
6. **Daily work:** always through the access portal. Use ReadOnlyAccess in prod unless you are changing something.

### Step 23: Good habits

- Attach SCPs to OUs, not to single accounts, and test them in Sandbox first.
- Keep at least one allow policy (FullAWSAccess) on every level.
- Never run workloads in lab-management.
- Tag every account with Environment and Owner.
- Look at the **Policies** tab of an account before blaming IAM for an access denied error.
- Review the IAM Access Analyzer findings in lab-security for anything shared outside the organization.

## Part G: Clean up

### Step 24: Close accounts and remove the organization

Do this in order when you finish the lab or want to start again.

1. In each member account, delete the paid resources first (EC2, NAT gateway, ALB, RDS, Elastic IPs). The clean-up list in your Billing alerts guide covers them.
2. Detach your custom SCPs from Root and the OUs, or the clean-up steps inside the accounts may be blocked.
3. To close a member account: on **AWS accounts**, select it, choose **Close Account**, read the notice, type the account ID and choose **Close account**. It shows a CLOSED label for up to 90 days, then it is closed for good and leaves the organization a few days later.
4. You can close at least 250 accounts in any 30 days, so a small lab never reaches that limit. The limit cannot be raised.
5. To keep an account but leave the organization, choose **Remove from organization** instead. The account then needs its own payment method, contact details and a root password before it can stand alone.
6. Once only lab-management is left, open **Settings** and choose **Delete organization**.
7. In Identity Center, delete the permission sets, users and the instance if you no longer need them.

CLI:

```bash
aws organizations close-account --account-id 444444444444 --profile mgmt
aws organizations list-accounts --query "Accounts[].[Name,Status]" --output table --profile mgmt
aws organizations remove-account-from-organization --account-id 222222222222 --profile mgmt
aws organizations delete-organization --profile mgmt
```

## Troubleshooting

| Problem | Likely cause | Fix |
| --- | --- | --- |
| "You must verify your email address" when inviting | The management account email was never verified | Open the verification email from Step 1, or resend it from the Organizations dashboard |
| Create account fails with a quota error | The organization already has 10 accounts (closed ones count until they leave) | Request more in Service Quotas, or wait for closed accounts to drop off |
| Create account fails because the email is in use | Every account needs a unique root email | Use a new plus address |
| Switch role fails with "invalid information" | Wrong account ID, the role does not exist (invited account), or you are signed in as root | Check the ID, create OrganizationAccountAccessRole (Step 4), sign in as an IAM user or role |
| Access denied "with an explicit deny in a service control policy" | An SCP on Root, an OU or the account blocks the action | Open the account's Policies tab, find the Deny, test the policy in Sandbox |
| Every action in an account fails after editing SCPs | FullAWSAccess was detached and nothing allows the actions | Attach FullAWSAccess again at each level |
| A service breaks after the region lock | It is global or calls us-east-1 in a way the policy does not expect | Add the service to NotAction or allow its Region |
| SCP seems to do nothing in lab-management | SCPs never apply to the management account | Expected. Move the workload to a member account |
| Access portal shows no accounts | No assignment yet, or account access management was not turned on for the instance | Assign the group and permission set (Step 10) and check the instance settings |
| aws sso login opens the browser but the CLI shows expired credentials | The session timed out | Run aws sso login --sso-session lab again |
| Member account cannot accept the invitation | It is already in another organization, or the invitation expired | Leave the other organization first, or send a new invitation |
| Cannot delete the organization | Member accounts are still in it | Close or remove every member account first |
| Cannot remove an account from the organization | It lacks the details a standalone account needs | Sign in to the account and add a payment method, contact details and root password |
| Organization trail has no logs for an account | Bucket policy does not allow the account path, or the trail was created before the account joined and logging is still catching up | Check the bucket policy for AWSLogs/o-exampleorgid/\*, wait 15 minutes |

## Quick reference

| Task | Command |
| --- | --- |
| Show the organization | aws organizations describe-organization |
| List accounts | aws organizations list-accounts |
| List OUs under a parent | aws organizations list-organizational-units-for-parent --parent-id r-exampleroot |
| Move an account | aws organizations move-account --account-id ID --source-parent-id FROM --destination-parent-id TO |
| List SCPs | aws organizations list-policies --filter SERVICE_CONTROL_POLICY |
| SCPs on an account | aws organizations list-policies-for-target --target-id ID --filter SERVICE_CONTROL_POLICY |
| Delegated administrators | aws organizations list-delegated-administrators |
| SSO sign-in | aws sso login --sso-session lab |
| Who am I | aws sts get-caller-identity --profile lab-dev |

## Related guides

- [Billing alerts and cost control on AWS](../01-foundations/01-billing-alerts-and-cost-control.md): budgets, billing alarms, Cost Explorer and the clean-up list.
- [Session Manager guide](../02-website-on-ec2/02-session-manager.md): reach EC2 servers in any member account without SSH, using your Identity Center profile.
- [Nginx on AWS: setup guide for public and private servers](../02-website-on-ec2/01-nginx-public-and-private.md): the web servers that now live in lab-dev.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: DevSecOps](02-devsecops.md) · [Phase index](README.md) · [Next: Advanced networking: peering, Transit Gateway, VPN and endpoints →](04-advanced-networking.md)

<!-- /github-only -->
