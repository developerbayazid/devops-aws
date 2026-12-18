<!-- github-only -->

[Home](../../README.md) / [Phase 3: Storage, databases and monitoring](README.md) / S3 and CloudFront

[← Previous: Three-tier app on a single EC2 instance](../02-website-on-ec2/06-three-tier-app.md) · [Phase index](README.md) · [Next: RDS →](02-rds.md)

<!-- /github-only -->

# S3 and CloudFront

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/s3-cloudfront/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/s3-cloudfront/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 1 of 7** in Phase 3: Storage, databases and monitoring\
> **Know first:** Route 53 and SSL.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. The two ways to host a static site](#1-the-two-ways-to-host-a-static-site)
  - [2. Before you start](#2-before-you-start)
- [Part A: S3 basics](#part-a-s3-basics)
  - [Step 1. Create the bucket](#step-1-create-the-bucket)
  - [Step 2. Upload files](#step-2-upload-files)
  - [Step 3. Storage classes](#step-3-storage-classes)
  - [Step 4. Block Public Access and bucket policies](#step-4-block-public-access-and-bucket-policies)
  - [Step 5. Versioning](#step-5-versioning)
  - [Step 6. Lifecycle rules](#step-6-lifecycle-rules)
- [Part B: A static website from S3 alone (quick test)](#part-b-a-static-website-from-s3-alone-quick-test)
  - [Step 7. Turn on static website hosting](#step-7-turn-on-static-website-hosting)
- [Part C: CloudFront in front of a private bucket](#part-c-cloudfront-in-front-of-a-private-bucket)
  - [Step 8. Create the distribution](#step-8-create-the-distribution)
  - [Step 9. Lock the bucket to CloudFront](#step-9-lock-the-bucket-to-cloudfront)
  - [Step 10. Test](#step-10-test)
  - [Step 11. Error pages, single-page apps and subfolders](#step-11-error-pages-single-page-apps-and-subfolders)
- [Part D: HTTPS and your own domain](#part-d-https-and-your-own-domain)
  - [Step 12. Request a certificate in us-east-1](#step-12-request-a-certificate-in-us-east-1)
  - [Step 13. Add the domain to the distribution](#step-13-add-the-domain-to-the-distribution)
  - [Step 14. Point the domain at CloudFront in Route 53](#step-14-point-the-domain-at-cloudfront-in-route-53)
- [Part E: Running it](#part-e-running-it)
  - [Step 15. Deploy updates and clear the cache](#step-15-deploy-updates-and-clear-the-cache)
  - [16. AWS CLI commands](#16-aws-cli-commands)
  - [17. Costs](#17-costs)
  - [18. Clean-up order](#18-clean-up-order)
  - [19. Troubleshooting](#19-troubleshooting)
  - [20. Related guides](#20-related-guides)
  - [21. Quick checklist](#21-quick-checklist)

<!-- /github-only -->

This guide stores files in Amazon S3, serves a static website from it, and puts the CloudFront CDN in front with HTTPS and your own domain. It uses the same names as the AWS lab in your study guide, so you can follow it in the account you already built.

- **Region for the bucket:** ap-south-1 (Mumbai)
- **Bucket:** bayazid-lab-site-2026 (bucket names are global, so add a number or word if it is taken)
- **Site files on your laptop:** a folder called site/ with index.html and error.html
- **Domain:** example.com in the examples, with www.example.com for the site. Use the domain from your Route 53 guide.
- **IAM user:** bayazid-admin from the DevOps-Lab group
- **Certificate region:** us-east-1 (N. Virginia). CloudFront only uses certificates from that region.

Replace these with your own values wherever they differ. Nothing in this guide needs the VPC, subnets or EC2 servers: S3 and CloudFront are managed services that sit outside your VPC.

### 1. The two ways to host a static site

|  | S3 website endpoint alone | CloudFront in front of a private bucket |
| --- | --- | --- |
| **Bucket public?** | Yes, Block Public Access off and a public-read policy | No, Block Public Access stays on |
| **HTTPS** | No, HTTP only | Yes, with an ACM certificate |
| **Custom domain** | Only if the bucket name equals the domain, HTTP only | Any domain, through an alias record in Route 53 |
| **Speed for visitors** | Every request goes to Mumbai | Files are cached at edge locations near visitors |
| **Use it for** | A quick test (Part B) | Real sites (Parts C and D) |

Build Part B once to see how S3 hosting works, then move to CloudFront and close the bucket again.

### 2. Before you start

1. Add the managed policies AmazonS3FullAccess and CloudFrontFullAccess to the DevOps-Lab group (IAM, User groups, DevOps-Lab, Permissions, Add permissions, Attach policies). For Part D also add AWSCertificateManagerFullAccess and AmazonRoute53FullAccess, or use AdministratorAccess in the lab.
2. Install the AWS CLI on your laptop and run aws configure with the access key of bayazid-admin, default region ap-south-1. Check it with aws sts get-caller-identity.
3. Make a test site folder:

```bash
mkdir -p ~/site/about
echo '<h1>Hello from S3</h1>' > ~/site/index.html
echo '<h1>About page</h1>' > ~/site/about/index.html
echo '<h1>Page not found</h1>' > ~/site/error.html
```

For Part D you also need a public hosted zone for your domain in Route 53 (see the Route 53 guide).

## Part A: S3 basics

### Step 1. Create the bucket

1. Open **S3**, **Buckets**, **Create bucket**. Check that the region at the top right is **Asia Pacific (Mumbai)**.
2. **Bucket type:** General purpose.
3. **Bucket name:** bayazid-lab-site-2026. Lowercase letters, numbers, dots and hyphens only, 3 to 63 characters. Avoid dots: they break HTTPS on the bucket's own address.
4. **Object Ownership:** ACLs disabled (recommended). Access is then controlled only by policies.
5. **Block Public Access settings:** leave **Block all public access** ticked.
6. **Bucket Versioning:** Disable for now (Step 5 turns it on).
7. **Default encryption:** Server-side encryption with Amazon S3 managed keys (SSE-S3). Leave **Bucket Key** enabled.
8. Click **Create bucket**.

The same with the CLI:

```bash
aws s3 mb s3://bayazid-lab-site-2026 --region ap-south-1
aws s3 ls
```

### Step 2. Upload files

**Console:** open the bucket, **Upload**, **Add files** or **Add folder**, then **Upload**. S3 has no real folders: about/index.html is one object whose key contains a slash, and the console shows the part before the slash as a folder.

**CLI:** sync copies only new or changed files, and --delete removes objects that you deleted locally:

```bash
aws s3 sync ~/site s3://bayazid-lab-site-2026/ --delete
aws s3 ls s3://bayazid-lab-site-2026/ --recursive --human-readable --summarize
```

Other everyday commands:

```bash
aws s3 cp ~/site/index.html s3://bayazid-lab-site-2026/index.html   # one file
aws s3 cp s3://bayazid-lab-site-2026/index.html ./index.html          # download
aws s3 mv s3://bayazid-lab-site-2026/old.html s3://bayazid-lab-site-2026/new.html
aws s3 rm s3://bayazid-lab-site-2026/new.html
aws s3 presign s3://bayazid-lab-site-2026/index.html --expires-in 3600   # temporary link to a private object
```

### Step 3. Storage classes

Each object has a storage class. It decides what you pay for storage and for reading it back, and how fast you get it. Set it per object when you upload, or move objects later with a lifecycle rule (Step 6).

| Class | Use it for | Things to know |
| --- | --- | --- |
| Standard | Website files, anything read often | The default. No minimum storage time, no retrieval fee. |
| Intelligent-Tiering | Data with unknown or changing access | Moves objects between tiers by itself based on use. Small monitoring fee per object. |
| Standard-IA | Read less than about once a month, needed fast | Minimum 30 days and 128 KB billed per object, plus a fee per GB read. |
| One Zone-IA | Copies you can rebuild | Like Standard-IA but stored in one Availability Zone, so it is lost if that zone is lost. |
| Glacier Instant Retrieval | Archives read a few times a year | Milliseconds to read. Minimum 90 days. |
| Glacier Flexible Retrieval | Backups you rarely restore | Restore takes minutes to hours. Minimum 90 days. |
| Glacier Deep Archive | Long-term records | Cheapest storage. Restore takes up to about 12 hours or more. Minimum 180 days. |
| Express One Zone | Very fast access for jobs in one zone | Uses a different bucket type (directory bucket). Not needed for this lab. |

Keep website files in Standard. CloudFront reads them often, and the infrequent-access classes charge for every read.

```bash
aws s3 cp backup.zip s3://bayazid-lab-site-2026/backups/ --storage-class STANDARD_IA
```

### Step 4. Block Public Access and bucket policies

Three things decide who can read a bucket. In order of what wins:

1. **Block Public Access** (on the account and on each bucket). While it is on, S3 refuses any policy or ACL that would make objects public. It is on by default and should stay on.
2. **Bucket policy**: a JSON document on the bucket that allows or denies actions to principals (users, roles, AWS services).
3. **IAM policies** on your users and roles. An IAM user in your own account can use the bucket if its IAM policy allows it; the bucket policy is not needed for that.

Open a policy at: bucket, **Permissions** tab, **Bucket policy**, **Edit**. Replace the bucket name in every Resource line. The /\* at the end means every object in the bucket.

**A policy that forces HTTPS** for everyone who uses the bucket. Safe to add to any bucket:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyInsecureTransport",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": [
        "arn:aws:s3:::bayazid-lab-site-2026",
        "arn:aws:s3:::bayazid-lab-site-2026/*"
      ],
      "Condition": { "Bool": { "aws:SecureTransport": "false" } }
    }
  ]
}
```

Part B shows the public-read policy and Part C the CloudFront-only policy. A bucket has one policy document, so put several statements in its Statement list when you need more than one.

### Step 5. Versioning

With versioning on, S3 keeps every version of an object. Overwriting a file adds a new version, and deleting it only adds a delete marker, so you can bring back old or deleted files.

1. Bucket, **Properties**, **Bucket Versioning**, **Edit**.
2. Choose **Enable**, **Save changes**.
3. To see old versions: **Objects** tab, turn on **Show versions**.
4. To restore a deleted file: with Show versions on, select its **Delete marker** and delete it. The previous version becomes the current one again.
5. To restore an older version: download it and upload it again, or copy it over the current one with the CLI.

```bash
aws s3api put-bucket-versioning --bucket bayazid-lab-site-2026 \
  --versioning-configuration Status=Enabled
aws s3api get-bucket-versioning --bucket bayazid-lab-site-2026
aws s3api list-object-versions --bucket bayazid-lab-site-2026 --prefix index.html
```

Once enabled, versioning can only be suspended, not turned off. Every old version is stored and billed, so pair versioning with a lifecycle rule that deletes old versions (Step 6).

### Step 6. Lifecycle rules

A lifecycle rule moves objects to cheaper classes or deletes them after a number of days, with no script.

1. Bucket, **Management** tab, **Create lifecycle rule**.
2. **Lifecycle rule name:** cleanup-old-versions. **Choose a rule scope:** Apply to all objects in the bucket, and tick the acknowledgement. (Or limit it with a prefix such as backups/.)
3. Under **Lifecycle rule actions** tick what you need:
- **Transition current versions**: for example to Standard-IA after 30 days, Glacier Flexible Retrieval after 90. Use it for backups and logs, not for website files.
- **Permanently delete noncurrent versions**: 30 days after they become noncurrent. This is the one to use with versioning.
- **Delete expired object delete markers or incomplete multipart uploads**: tick both, with incomplete uploads deleted after 7 days.

Click **Create rule**. Rules run once a day, so changes are not instant.

The same rule with the CLI. Save it as lifecycle.json:

```json
{
  "Rules": [
    {
      "ID": "cleanup-old-versions",
      "Status": "Enabled",
      "Filter": {},
      "NoncurrentVersionExpiration": { "NoncurrentDays": 30 },
      "AbortIncompleteMultipartUpload": { "DaysAfterInitiation": 7 }
    },
    {
      "ID": "archive-backups",
      "Status": "Enabled",
      "Filter": { "Prefix": "backups/" },
      "Transitions": [
        { "Days": 30, "StorageClass": "STANDARD_IA" },
        { "Days": 90, "StorageClass": "GLACIER" }
      ]
    }
  ]
}
```

Then run:

```bash
aws s3api put-bucket-lifecycle-configuration --bucket bayazid-lab-site-2026 \
  --lifecycle-configuration file://lifecycle.json
aws s3api get-bucket-lifecycle-configuration --bucket bayazid-lab-site-2026
```

## Part B: A static website from S3 alone (quick test)

### Step 7. Turn on static website hosting

1. Bucket, **Properties**, scroll to **Static website hosting**, **Edit**.
2. **Static website hosting:** Enable. **Hosting type:** Host a static website.
3. **Index document:** index.html. **Error document:** error.html. **Save changes**.
4. Back in the same panel, copy the **Bucket website endpoint**. For Mumbai it looks like http://bayazid-lab-site-2026.s3-website.ap-south-1.amazonaws.com.
5. **Permissions** tab, **Block public access (bucket settings)**, **Edit**, untick **Block all public access**, **Save changes**, type confirm.
6. **Permissions**, **Bucket policy**, **Edit**, paste the policy below, **Save changes**.
7. Open the website endpoint in a browser. You see Hello from S3, and /about/ shows the about page.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "PublicReadGetObject",
      "Effect": "Allow",
      "Principal": "*",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::bayazid-lab-site-2026/*"
    }
  ]
}
```

If the account-level Block Public Access is on (S3, **Block Public Access settings for this account**), the bucket policy save fails with Access denied. Turn it off there only for this test, and back on after Step 9.

The website endpoint is HTTP only and the whole bucket is public. When the test works, go on to Part C, which undoes both.

## Part C: CloudFront in front of a private bucket

CloudFront reads the files from S3 with its own identity, called Origin Access Control (OAC), and the bucket allows only that. Visitors can no longer open the bucket directly.

### Step 8. Create the distribution

CloudFront is global, so the region selector shows Global. The create screens have changed more than once; if yours look different, look for the same settings by name. After creation you can check and change all of them on the distribution's tabs.

1. Open **CloudFront**, **Distributions**, **Create distribution**. If it asks you to choose a pricing plan, read what each one includes and costs before you pick; pay-as-you-go suits a lab.
2. **Origin domain:** choose bayazid-lab-site-2026.s3.ap-south-1.amazonaws.com from the list. Pick this bucket address, not the s3-website address: OAC only works with the bucket address.
3. **Origin access:** Origin access control settings (recommended). Click **Create new OAC**, keep **Sign requests (recommended)**, **Create**. On the newer guided screen this is a checkbox called **Allow private S3 bucket access to CloudFront**.
4. **Viewer protocol policy:** Redirect HTTP to HTTPS.
5. **Allowed HTTP methods:** GET, HEAD.
6. **Cache policy:** CachingOptimized.
7. **Web Application Firewall (WAF):** Do not enable security protections, for the lab. WAF is billed separately.
8. **Default root object:** index.html. Without it, the home page returns an error.
9. Leave **Alternate domain name** and **Custom SSL certificate** empty for now (Part D).
10. Click **Create distribution**. A yellow banner offers the bucket policy: click **Copy policy** and keep it for Step 9.
11. Wait until **Last modified** changes from Deploying to a date. Note the **Distribution domain name**, for example d1234abcd.cloudfront.net.

### Step 9. Lock the bucket to CloudFront

The policy you copied in Step 8 looks like this, with your account ID and distribution ID:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowCloudFrontServicePrincipalReadOnly",
      "Effect": "Allow",
      "Principal": { "Service": "cloudfront.amazonaws.com" },
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::bayazid-lab-site-2026/*",
      "Condition": {
        "StringEquals": {
          "AWS:SourceArn": "arn:aws:cloudfront::ACCOUNT_ID:distribution/DISTRIBUTION_ID"
        }
      }
    }
  ]
}
```

1. Bucket, Permissions, Bucket policy, Edit. Replace the public policy from Part B with the policy you copied, then Save changes.
2. **Block public access (bucket settings)**, **Edit**, tick **Block all public access** again, **Save changes**. The CloudFront policy still works, because it is not public: it names one service and one distribution.
3. If you turned off the account-level Block Public Access in Part B, turn it back on.
4. **Properties**, **Static website hosting**, **Edit**, Disable. CloudFront does not use it.

The Condition line is what stops other people's CloudFront distributions from reading your bucket. If the bucket uses an SSE-KMS key instead of SSE-S3, the KMS key policy must also allow cloudfront.amazonaws.com to decrypt; with SSE-S3 nothing more is needed.

### Step 10. Test

```bash
curl -I https://d1234abcd.cloudfront.net/                       # 200, from CloudFront
curl -I https://d1234abcd.cloudfront.net/index.html
curl -I https://bayazid-lab-site-2026.s3.ap-south-1.amazonaws.com/index.html   # 403: bucket is private
curl -I http://d1234abcd.cloudfront.net/                        # 301 to https
```

Run the first command twice and look at the x-cache header. Miss from cloudfront means CloudFront fetched the file from S3; Hit from cloudfront means it served its cached copy.

### Step 11. Error pages, single-page apps and subfolders

**Custom error page.** Distribution, **Error pages** tab, **Create custom error response**:

- **HTTP error code:** 403. With OAC, a missing file returns 403, not 404, because CloudFront has no permission to list the bucket.
- **Customize error response:** Yes. **Response page path:** /error.html. **HTTP Response code:** 404.
- Create the same for error code 404.

**React, Vue or Next.js static export (single-page app).** Use response page path /index.html with HTTP Response code 200 for both 403 and 404, so the app's own router handles every path.

**Subfolder index pages.** Default root object only covers the home page. A request for /about/ asks S3 for an object named about/, which does not exist. Fix it with a CloudFront Function:

1. **CloudFront**, **Functions**, **Create function**. Name: add-index-html. Runtime: the newest cloudfront-js version offered.
2. Paste the code below in the **Development** tab, **Save changes**, then **Publish** tab, **Publish function**.
3. Distribution, **Behaviors**, select Default (\*), **Edit**. Under **Function associations**, **Viewer request**: CloudFront Functions, add-index-html. **Save changes**.

```
function handler(event) {
    var request = event.request;
    var uri = request.uri;
    if (uri.endsWith('/')) {
        request.uri += 'index.html';
    } else if (!uri.includes('.')) {
        request.uri += '/index.html';
    }
    return request;
}
```

Then https://d1234abcd.cloudfront.net/about/ and /about both show the about page.

## Part D: HTTPS and your own domain

### Step 12. Request a certificate in us-east-1

1. Switch the region at the top right to **US East (N. Virginia) us-east-1**. A certificate in Mumbai will not appear in CloudFront.
2. Open **Certificate Manager**, **Request**, **Request a public certificate**, **Next**.
3. **Fully qualified domain name:** www.example.com. **Add another name**: example.com (both, so the bare domain works too).
4. **Validation method:** DNS validation. **Key algorithm:** RSA 2048. **Request**.
5. Open the certificate, click **Create records in Route 53**, tick both names, **Create records**.
6. Refresh until **Status** is Issued. It usually takes a few minutes. ACM renews it by itself while those CNAME records stay in the hosted zone.
7. Switch the region back to Mumbai for S3 work.

The SSL guide explains certificate validity and renewal in more detail.

### Step 13. Add the domain to the distribution

1. CloudFront, your distribution, **General** tab, **Settings**, **Edit**.
2. **Alternate domain name (CNAME):**  **Add item** for www.example.com and another for example.com.
3. **Custom SSL certificate:** choose the certificate from Step 12.
4. **Security policy:** keep the recommended one (TLSv1.2_2021 or newer).
5. **Save changes** and wait for Deploying to finish.

If the names do not match a name on the certificate, CloudFront refuses to save. That is the most common error at this step.

### Step 14. Point the domain at CloudFront in Route 53

1. **Route 53**, **Hosted zones**, example.com, **Create record**.
2. **Record name:** www. **Record type:** A. Turn on **Alias**.
3. **Route traffic to:** Alias to CloudFront distribution, then pick your distribution.
4. **Create records**.
5. Repeat with Record type AAAA (IPv6), and again for the bare domain with an empty record name (A and AAAA).

```bash
dig +short www.example.com
curl -I https://www.example.com/
curl -I https://example.com/about/
```

Alias records work on the bare domain, where a CNAME is not allowed.

## Part E: Running it

### Step 15. Deploy updates and clear the cache

CloudFront keeps cached copies at each edge location, by default for up to 24 hours with CachingOptimized. After uploading new files, either wait or clear the cache with an invalidation.

```bash
aws s3 sync ~/site s3://bayazid-lab-site-2026/ --delete
aws cloudfront create-invalidation --distribution-id DISTRIBUTION_ID --paths "/*"
aws cloudfront get-invalidation --distribution-id DISTRIBUTION_ID --id INVALIDATION_ID
```

Console: distribution, **Invalidations** tab, **Create invalidation**, object path /\* or a single path such as /index.html, **Create invalidation**. Invalidations are counted per path for billing, and /\* counts as one path, so prefer one wildcard over many single paths.

**A better long-term setup:** give build files with a hash in the name (app.3f9a1c.js) a long cache time and index.html a short one. Then a new deploy only needs index.html to refresh, and it does so within a minute without an invalidation:

```bash
aws s3 sync ~/site s3://bayazid-lab-site-2026/ --delete \
  --exclude "index.html" --cache-control "public,max-age=31536000,immutable"
aws s3 cp ~/site/index.html s3://bayazid-lab-site-2026/index.html \
  --cache-control "public,max-age=60"
```

### 16. AWS CLI commands

| Task | Command |
| --- | --- |
| Make a bucket | aws s3 mb s3://BUCKET --region ap-south-1 |
| List buckets / objects | aws s3 ls and aws s3 ls s3://BUCKET/ --recursive |
| Upload a folder | aws s3 sync ./site s3://BUCKET/ --delete |
| Check Block Public Access | aws s3api get-public-access-block --bucket BUCKET |
| Turn Block Public Access on | aws s3api put-public-access-block --bucket BUCKET --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true |
| Read / set the bucket policy | aws s3api get-bucket-policy --bucket BUCKET and aws s3api put-bucket-policy --bucket BUCKET --policy file://policy.json |
| Versioning status | aws s3api get-bucket-versioning --bucket BUCKET |
| Lifecycle rules | aws s3api get-bucket-lifecycle-configuration --bucket BUCKET |
| Bucket size | aws s3 ls s3://BUCKET --recursive --summarize --human-readable |
| List distributions | aws cloudfront list-distributions --query "DistributionList.Items\[\].\[Id,DomainName,Aliases.Items\]" --output table |
| Clear the cache | aws cloudfront create-invalidation --distribution-id ID --paths "/\*" |
| List certificates for CloudFront | aws acm list-certificates --region us-east-1 |

### 17. Costs

Prices were not checked for this guide. Look them up on the Amazon S3 pricing page (choose Asia Pacific (Mumbai)) and the Amazon CloudFront pricing page before you leave anything running. What you pay for:

- **S3:** GB stored per month (by storage class), requests (PUT, GET, LIST), retrievals from the IA and Glacier classes, and data sent out to the internet. Old versions count as stored data.
- **CloudFront:** data sent to visitors and requests, priced by the region of the edge location, or a monthly plan if you chose one, plus invalidation paths.
- **Route 53:** each hosted zone per month and DNS queries.
- **ACM:** check the ACM pricing page for whether your certificate type has a charge.
- **Watch out for:** a public bucket that someone links to, versioning with no lifecycle rule, and WAF if you turned it on.

Set a billing budget with an email alert (Billing and Cost Management, Budgets) before practice, as with the NAT gateway in your study guide.

### 18. Clean-up order

1. Route 53: delete the A and AAAA alias records for example.com and www. Keep the certificate's validation CNAMEs only if you keep the certificate.
2. CloudFront: distribution, **Disable**, wait until Deploying finishes, then **Delete**. It cannot be deleted while enabled or while it has alternate domain names attached elsewhere.
3. CloudFront: delete the function add-index-html and the origin access control (Security, Origin access) once no distribution uses them.
4. ACM in us-east-1: delete the certificate once no distribution uses it.
5. S3: empty the bucket, then delete it. With versioning on, the console's **Empty** button removes all versions; the CLI command below removes only current objects, so use the console for a versioned bucket.

```bash
aws s3 rm s3://bayazid-lab-site-2026 --recursive   # current objects only
aws s3 rb s3://bayazid-lab-site-2026 --force        # unversioned bucket: empty and delete
```

### 19. Troubleshooting

| What you see | Usual cause and fix |
| --- | --- |
| S3 website endpoint shows 403 Forbidden | Block Public Access is still on (bucket or account level), or the public-read policy is missing or names the wrong bucket. |
| S3 website endpoint shows 404 NoSuchKey | No index.html at the top of the bucket, or the upload put files inside an extra folder (site/index.html). Check with aws s3 ls. |
| Saving the bucket policy fails with Access denied | Block Public Access refuses a public policy. Turn it off for the test, or you are saving a public policy where the CloudFront policy belongs. |
| CloudFront returns 403 AccessDenied on every page | The bucket policy has the wrong distribution ID or account ID, the origin is the s3-website address instead of the bucket address, or OAC is not attached to the origin. |
| CloudFront home page 403, other files work | Default root object is not set to index.html. |
| /about/ gives 403 but /about/index.html works | Add the add-index-html CloudFront Function (Step 11). |
| Refreshing a page in a React app gives 403 or 404 | Add custom error responses for 403 and 404 that return /index.html with 200. |
| Old version of the site still showing | Cached at the edge. Create an invalidation for /\* and hard-refresh the browser. |
| Certificate not in the CloudFront list | It was requested in Mumbai. Request it in us-east-1. |
| Saving alternate domain names fails | The names are not on the certificate, or the domain is already attached to another distribution. |
| Certificate stuck on Pending validation | The validation CNAME records are missing from the hosted zone, or the domain's name servers do not point at this Route 53 hosted zone. |
| Domain does not open, CloudFront address works | No A/AAAA alias record, or DNS has not updated yet. Check with dig +short www.example.com. |
| Files download instead of showing in the browser | Wrong Content-Type on upload. aws s3 sync guesses it from the extension; set it with --content-type when uploading files without one. |
| Bill higher than expected | Old versions kept forever, files read from IA or Glacier classes, or a public bucket being downloaded. Check the bucket size including versions and add a lifecycle rule. |

### 20. Related guides

- **Route 53:** hosted zones, name servers and alias records.
- **SSL certificates:** ACM and Certbot in more depth, including renewal.
- **Load balancer:** for dynamic apps on EC2. A common layout puts CloudFront in front of both: static files from S3, and /api/\* from the load balancer as a second origin.
- **Nginx:** when the site needs a server instead of static files.
- **Linux commands for AWS servers** and the **AWS networking and EC2 study guide**.

### 21. Quick checklist

1. Bucket in ap-south-1, Block Public Access on, SSE-S3, ACLs disabled.
2. Files uploaded with aws s3 sync.
3. Versioning on and a lifecycle rule that deletes noncurrent versions.
4. CloudFront distribution with the bucket address as origin, OAC, Redirect HTTP to HTTPS, default root object index.html.
5. Bucket policy allows only cloudfront.amazonaws.com from your distribution.
6. Error responses and the subfolder function if the site needs them.
7. Certificate in us-east-1, alternate domain names on the distribution, A and AAAA alias records in Route 53.
8. After each deploy: sync, then invalidate /\* (or use cache-control headers).

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/s3-cloudfront/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/s3-cloudfront/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: Three-tier app on a single EC2 instance](../02-website-on-ec2/06-three-tier-app.md) · [Phase index](README.md) · [Next: RDS →](02-rds.md)

<!-- /github-only -->
