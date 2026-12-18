<!-- github-only -->

[Home](../../README.md) / [Phase 3: Storage, databases and monitoring](README.md) / AWS Backup and snapshots

[← Previous: ElastiCache](05-elasticache.md) · [Phase index](README.md) · [Next: CloudWatch monitoring →](07-cloudwatch.md)

<!-- /github-only -->

# AWS Backup and snapshots

> 🎬 **[Open the visual lesson](https://devops-aws-handbooks.vercel.app/lessons/aws-backup/)** (animated diagrams)\
> ⚡ **[Quick setup: open the practice guide](https://devops-aws-handbooks.vercel.app/practice/aws-backup/)** (the short steps for this topic; this page is the full A to Z guide)\
> **Guide 6 of 7** in Phase 3: Storage, databases and monitoring\
> **Know first:** RDS.\
> **Author:** [Bayazid Hasan](https://bayazid.xyz/)

<!-- github-only -->

## Contents

  - [1. Why backups, and the two numbers that decide them](#1-why-backups-and-the-two-numbers-that-decide-them)
  - [2. Before you start](#2-before-you-start)
- [Part A: EBS snapshots and AMIs](#part-a-ebs-snapshots-and-amis)
  - [Step 1. Understand what a snapshot is](#step-1-understand-what-a-snapshot-is)
  - [Step 2. Take a snapshot in the console](#step-2-take-a-snapshot-in-the-console)
  - [Step 3. Take a snapshot with the CLI](#step-3-take-a-snapshot-with-the-cli)
  - [Step 4. Make an AMI of a whole server](#step-4-make-an-ami-of-a-whole-server)
  - [Step 5. Launch a server from the AMI](#step-5-launch-a-server-from-the-ami)
  - [Step 6. Restore a single disk from a snapshot](#step-6-restore-a-single-disk-from-a-snapshot)
  - [Step 7. Copy a snapshot or AMI to another region](#step-7-copy-a-snapshot-or-ami-to-another-region)
  - [Step 8. Protect against accidental deletes with Recycle Bin](#step-8-protect-against-accidental-deletes-with-recycle-bin)
  - [Step 9. Archive old snapshots you must keep](#step-9-archive-old-snapshots-you-must-keep)
- [Part B: Scheduled snapshots with Data Lifecycle Manager](#part-b-scheduled-snapshots-with-data-lifecycle-manager)
  - [Step 10. Tag the servers](#step-10-tag-the-servers)
  - [Step 11. Create the lifecycle policy](#step-11-create-the-lifecycle-policy)
- [Part C: RDS backups](#part-c-rds-backups)
  - [Step 12. Automated backups and manual snapshots](#step-12-automated-backups-and-manual-snapshots)
  - [Step 13. Point-in-time restore](#step-13-point-in-time-restore)
  - [Step 14. RDS backups in another region](#step-14-rds-backups-in-another-region)
- [Part D: AWS Backup, one plan for everything](#part-d-aws-backup-one-plan-for-everything)
  - [Step 15. Check the settings and the IAM role](#step-15-check-the-settings-and-the-iam-role)
  - [Step 16. Create a backup vault](#step-16-create-a-backup-vault)
  - [Step 17. Take an on-demand backup](#step-17-take-an-on-demand-backup)
  - [Step 18. Create a backup plan](#step-18-create-a-backup-plan)
  - [Step 19. Assign resources by tag](#step-19-assign-resources-by-tag)
  - [Step 20. Cross-region copy](#step-20-cross-region-copy)
  - [Step 21. Vault Lock basics](#step-21-vault-lock-basics)
- [Part E: S3 versioning and replication (brief)](#part-e-s3-versioning-and-replication-brief)
- [Part F: Restore, test, monitor and clean up](#part-f-restore-test-monitor-and-clean-up)
  - [Step 22. Restore from AWS Backup](#step-22-restore-from-aws-backup)
  - [Step 23. Test a restore end to end](#step-23-test-a-restore-end-to-end)
  - [Step 24. Monitor backup jobs](#step-24-monitor-backup-jobs)
  - [Step 25. Costs](#step-25-costs)
  - [Step 26. Clean up](#step-26-clean-up)
  - [27. Troubleshooting](#27-troubleshooting)
  - [28. Related guides](#28-related-guides)
  - [29. Quick reference](#29-quick-reference)

<!-- /github-only -->

This guide backs up and restores the servers and database in your AWS lab: EBS snapshots, AMIs, scheduled snapshots with Data Lifecycle Manager, RDS backups, and AWS Backup, which runs all of them from one plan. It ends with a full restore test, monitoring, costs and clean-up. It uses the same names as your lab, so you can follow it on what you already built.

- **Region:** ap-south-1 (Mumbai). Second region for disaster-recovery copies in the examples: ap-southeast-1 (Singapore).
- **Servers:** web-public in public-subnet-1a and app-private in private-subnet-1a, both with the EC2-SSM-Role instance profile.
- **Database:** lab-db (RDS MySQL) in lab-db-subnet-group, from the RDS guide.
- **Alerts:** the lab-alerts SNS topic from the CloudWatch guide.
- **Account ID in examples:** 123456789012. Replace it, and every ID in angle brackets, with your own.

New names this guide creates: lab-vault, lab-vault-dr, lab-daily-plan, the tag Backup = daily, and the Data Lifecycle Manager policy lab-daily-snapshots.

### 1. Why backups, and the two numbers that decide them

A backup is a copy you can bring back when something breaks: a bad deploy, a deleted table, a disk that fails, a server someone terminates, or ransomware. A backup you have never restored is only a hope, so this guide treats the restore test as part of the job.

- **RPO (recovery point objective):** how much data you can afford to lose, measured in time. Daily backups mean an RPO of up to 24 hours: you could lose everything since last night.
- **RTO (recovery time objective):** how long you can afford to be down while you restore. Launching a server from an AMI takes minutes. Restoring a large database can take an hour or more.

Pick the method from those two numbers, not the other way round:

| Method | What it protects | Typical RPO | Where in this guide |
| --- | --- | --- | --- |
| EBS snapshot | One disk | When you take it, or the schedule | Part A |
| AMI | A whole server: all its disks plus launch settings | When you take it, or the schedule | Part A |
| Data Lifecycle Manager | EBS snapshots and AMIs on a schedule, by tag | 1 hour at best, daily is usual | Part B |
| RDS automated backups | The database, to any second in the retention period | About 5 minutes | Part C |
| RDS manual snapshot | The database at one moment, kept until you delete it | When you take it | Part C |
| AWS Backup | EC2, EBS, RDS, S3 and more, from one plan, with copies to another region | Hourly to daily, or continuous for RDS and S3 | Part D |
| S3 versioning and replication | Objects in a bucket | Every change | Part E |

The 3-2-1 rule is a good target even for a lab: three copies of the data, on two kinds of storage, with one copy somewhere else. On AWS, "somewhere else" usually means another region or another account.

### 2. Before you start

1. Region selector at the top right says Asia Pacific (Mumbai) ap-south-1.
2. web-public and app-private are running. Note each one's instance ID and root volume ID: EC2, Instances, select the server, Storage tab.
3. lab-db exists and is Available, if you plan to do Part C.
4. The AWS CLI on your laptop is set to the lab account and region. Check with:

```bash
aws sts get-caller-identity
aws configure get region # should print ap-south-1
```

## Part A: EBS snapshots and AMIs

### Step 1. Understand what a snapshot is

- An EBS snapshot is a point-in-time copy of one EBS volume. AWS stores it for you in S3, but you never see it in a bucket.
- The first snapshot copies every used block. Later snapshots of the same volume store only the blocks that changed, so a daily snapshot is cheap if little changes.
- You can delete any snapshot in a chain. AWS keeps the blocks the other snapshots still need, so each remaining snapshot still restores the full volume.
- A snapshot belongs to a region, not an Availability Zone. You can restore it into any AZ in that region, or copy it to another region first.
- A snapshot of a running server is crash-consistent: it looks like the power was pulled at that moment. Files the app had not written to disk yet are missing. For a clean copy, stop the app or the server first, or use an AMI with reboot (Step 4).

### Step 2. Take a snapshot in the console

1. EC2, Volumes (under Elastic Block Store).
2. Select the root volume of web-public. Give it a Name tag first if it has none, for example web-public-root, so it is easy to find later.
3. Actions, Create snapshot.
4. Description: web-public root before nginx upgrade.
5. Add tag: Key Name, Value web-public-root-2026-12-15.
6. Create snapshot.
7. EC2, Snapshots. The status goes from Pending to Completed. The volume keeps working while it runs.

To snapshot every disk of a server at the same moment, use EC2, Snapshots, Create snapshot, Resource type: Instance, then pick the server. This gives one crash-consistent set across all its volumes.

### Step 3. Take a snapshot with the CLI

```bash
# find the root volume of web-public
aws ec2 describe-instances --instance-ids <INSTANCE_ID> --query "Reservations[].Instances[].BlockDeviceMappings[].Ebs.VolumeId" --output text
```

```bash
# take the snapshot, with a Name tag
aws ec2 create-snapshot --volume-id <VOLUME_ID> --description "web-public root manual" --tag-specifications "ResourceType=snapshot,Tags=[{Key=Name,Value=web-public-root-manual}]"
```

```bash
# wait until it is done, then list your snapshots of that volume
aws ec2 wait snapshot-completed --snapshot-ids <SNAPSHOT_ID>
aws ec2 describe-snapshots --owner-ids self --filters Name=volume-id,Values=<VOLUME_ID> --query "Snapshots[].[SnapshotId,StartTime,State]" --output table
```

### Step 4. Make an AMI of a whole server

An AMI (Amazon Machine Image) is a snapshot of every disk of a server plus its launch settings, such as the architecture and the boot mode. You can launch new, identical servers from it. Make one before a risky change, such as an OS upgrade.

1. EC2, Instances, select web-public.
2. Actions, Image and templates, Create image.
3. Image name: web-public-2026-12-15. Image description: before OS upgrade.
4. Reboot instance: leave it ticked. AWS reboots the server so the disks are copied in a consistent state. The server is down for a minute or two. Untick it only when you can't afford the reboot, and accept a crash-consistent copy.
5. Create image.
6. EC2, AMIs (under Images). Wait until Status is Available. EC2, Snapshots now also shows the snapshot behind the AMI.

The same with the CLI. Leave out --no-reboot when you want the consistent copy:

```bash
aws ec2 create-image --instance-id <INSTANCE_ID> --name web-public-2026-12-15 --description "before OS upgrade"
aws ec2 wait image-available --image-ids <AMI_ID>
```

### Step 5. Launch a server from the AMI

1. EC2, AMIs, select web-public-2026-12-15, Launch instance from AMI.
2. Name: web-public-restored.
3. Instance type: the same as the original, for example t3.micro. Key pair: lab-key.
4. Network settings, Edit: VPC lab-vpc, Subnet public-subnet-1a, Auto-assign public IP Enable, Select existing security group public-web-sg.
5. Advanced details, IAM instance profile: EC2-SSM-Role. The AMI does not keep the role, the security group or the subnet: you choose those again at launch.
6. Launch instance. When all status checks have passed, open http://\<NEW_PUBLIC_IP\>. The site from the original server answers.

The new server gets a new instance ID, a new private IP and a new public IP. Anything that pointed at the old server, such as an Elastic IP, a Route 53 record or a load balancer target group, has to be moved to the new one.

### Step 6. Restore a single disk from a snapshot

Use this when you need a few files back, not the whole server. You make a new volume from the snapshot, attach it to a running server as a second disk, and copy the files you need.

1. EC2, Snapshots, select the snapshot, Actions, Create volume from snapshot.
2. Volume type: gp3. Availability Zone: the same AZ as the server you will attach it to, for example ap-south-1a. A volume can only attach to a server in its own AZ.
3. Add tag Name: restore-check. Create volume.
4. Select the new volume, Actions, Attach volume, pick the server, Device name /dev/sdf, Attach volume.

On the server, find the new disk and mount it read-only:

```
lsblk # the new disk shows as nvme1n1, with partition nvme1n1p1
sudo mkdir -p /mnt/restore
sudo mount -o ro /dev/nvme1n1p1 /mnt/restore # Ubuntu (ext4)
sudo mount -o ro,nouuid /dev/nvme1n1p1 /mnt/restore # Amazon Linux (xfs)
ls /mnt/restore/var/www/
sudo cp -a /mnt/restore/var/www/mysite /var/www/mysite-restored
sudo umount /mnt/restore
```

The nouuid option is needed on Amazon Linux because the restored disk has the same file system ID as the disk the server booted from. Afterwards detach the volume (Actions, Detach volume) and delete it, so it stops costing money.

To roll the whole root disk back instead, EC2 has a Replace root volume task: select the server, Actions, Monitor and troubleshoot, Replace root volume, then pick the snapshot. The server keeps its instance ID, IPs and role, and the old root volume is kept for you to delete later.

A restored volume loads its data from S3 the first time each block is read, so the first minutes can be slow. For a production restore, Fast Snapshot Restore removes that delay, but it is charged for every hour it is turned on, so leave it off in the lab.

### Step 7. Copy a snapshot or AMI to another region

A copy in a second region protects you if the whole Mumbai region has a problem.

1. EC2, Snapshots, select the snapshot, Actions, Copy snapshot.
2. Destination Region: Asia Pacific (Singapore) ap-southeast-1. Add a description. Copy snapshot.
3. For an AMI: EC2, AMIs, select it, Actions, Copy AMI, choose the destination region. This copies its snapshots too.

```bash
aws ec2 copy-snapshot --region ap-southeast-1 --source-region ap-south-1 --source-snapshot-id <SNAPSHOT_ID> --description "web-public root, DR copy"
aws ec2 copy-image --region ap-southeast-1 --source-region ap-south-1 --source-image-id <AMI_ID> --name web-public-2026-12-15-dr
```

Switch the console to Singapore to see the copies. They are charged there separately, and the copy itself is charged as data transfer between regions.

### Step 8. Protect against accidental deletes with Recycle Bin

Recycle Bin keeps deleted snapshots and AMIs for a period you choose, so you can bring them back.

1. Open the Recycle Bin console (search for Recycle Bin), Create retention rule.
2. Name: keep-deleted-snapshots. Resource type: EBS snapshots. Apply to all resources. Retention period: 7 days.
3. Create retention rule. Make a second rule for AMIs (Resource type: Amazon EBS-backed AMIs) if you want the same for images.
4. To recover: Recycle Bin, Resources, select the snapshot, Recover.

Snapshots in the Recycle Bin are still charged until the retention period ends.

### Step 9. Archive old snapshots you must keep

Snapshots you keep for months, such as a monthly copy, can move to the archive tier, which costs less to store. An archived snapshot must stay archived for at least 90 days, and bringing it back takes hours, up to about three days. It suits copies you keep for rules, not ones you may need quickly.

1. EC2, Snapshots, select the snapshot, Actions, Archive snapshot, Archive.
2. To use it again: Actions, Restore snapshot from archive, choose a temporary or permanent restore.

## Part B: Scheduled snapshots with Data Lifecycle Manager

Data Lifecycle Manager (DLM) takes snapshots or AMIs on a schedule for every volume or server with a given tag, and deletes old ones for you. It is free; you pay only for the snapshots. If you set up AWS Backup in Part D, you don't need DLM for the same servers. Use one or the other, or you pay twice.

### Step 10. Tag the servers

1. EC2, Instances, select web-public, Tags tab, Manage tags, Add new tag: Key Snapshot, Value daily. Save.
2. Do the same for app-private.

```bash
aws ec2 create-tags --resources <WEB_INSTANCE_ID> <APP_INSTANCE_ID> --tags Key=Snapshot,Value=daily
```

### Step 11. Create the lifecycle policy

1. EC2, Lifecycle Manager (under Elastic Block Store), Create lifecycle policy.
2. Policy type: Custom policy, EBS snapshot policy. Next step.
3. Target resource types: Instance. Target resource tags: Snapshot = daily.
4. Description: lab-daily-snapshots. IAM role: Default role (the console creates AWSDataLifecycleManagerDefaultRole for you).
5. Policy status: Enabled. Next.
6. Schedule 1: Frequency Daily, Every 24 hours, Starting at 21:00 UTC (3:00 AM in Dhaka). Retention type Count, Keep 7.
7. Optional: tick Copy tags from source, and add Cross-Region copy to ap-southeast-1 with its own retention.
8. Review policy, Create policy.

Next day, EC2, Snapshots shows new snapshots for each disk of both servers, tagged by DLM. After the eighth day the oldest one is deleted each time. A policy can hold several schedules (check the current limit on the DLM quotas page), for example daily kept 7, weekly kept 4, monthly kept 12.

For whole-server images instead of disk snapshots, choose EBS-backed AMI policy in step 2. DLM also offers default policies: one switch per region that snapshots every volume or server that no other policy covers. They are quick, but for learning a tagged custom policy shows you more.

## Part C: RDS backups

The RDS guide sets up lab-db and its backup settings. This part covers the restore side and how RDS backups fit with the rest. It does not repeat the database setup.

### Step 12. Automated backups and manual snapshots

|  | Automated backups | Manual snapshot |
| --- | --- | --- |
| **How it starts** | On by default: a daily snapshot in the backup window, plus transaction logs every few minutes | You take it, or AWS Backup takes it |
| **Kept for** | 1 to 35 days (the retention period); 0 turns them off | Until you delete it |
| **Restore to** | Any second in the retention period, usually a few minutes ago (the latest restorable time is shown on the instance) | Only the moment it was taken |
| **When you delete the database** | Deleted with it, unless you tick Retain automated backups | Kept |

Check the settings: RDS, Databases, lab-db, Maintenance and backups tab. Automated backups should be Enabled, with a retention period of 7 days for the lab. To change it: Modify, Backup retention period, Continue, Apply immediately.

Take a manual snapshot before risky work, such as a migration:

1. RDS, Databases, select lab-db, Actions, Take snapshot.
2. Snapshot name: lab-db-before-migration-2026-12-15. Take snapshot.

```bash
aws rds create-db-snapshot --db-instance-identifier lab-db --db-snapshot-identifier lab-db-before-migration-2026-12-15
aws rds wait db-snapshot-available --db-snapshot-identifier lab-db-before-migration-2026-12-15
```

### Step 13. Point-in-time restore

Use this when someone deleted rows at 10:42 and you want the database as it was at 10:41. RDS never overwrites lab-db: a restore always creates a new database, and you point the app at it.

1. RDS, Databases, select lab-db, Actions, Restore to point in time.
2. Restore time: Custom date and time, and enter the time in UTC (Dhaka time minus 6 hours). Or choose Latest restorable time.
3. DB instance identifier: lab-db-restored.
4. Connectivity: VPC lab-vpc, DB subnet group lab-db-subnet-group, Public access No, Existing VPC security group db-sg. Remove the default security group if it is listed.
5. Instance class: the same as lab-db. Restore to point in time.
6. Wait until lab-db-restored is Available. This takes longer for bigger databases.

```bash
aws rds restore-db-instance-to-point-in-time --source-db-instance-identifier lab-db --target-db-instance-identifier lab-db-restored --restore-time 2026-12-15T04:41:00Z --db-subnet-group-name lab-db-subnet-group --vpc-security-group-ids <DB_SG_ID> --no-publicly-accessible
```

Then either copy the lost rows back into lab-db with mysqldump from app-private, or switch the app's DB_HOST in .env to the new endpoint. A restore from a manual snapshot works the same way: RDS, Snapshots, select it, Actions, Restore snapshot.

### Step 14. RDS backups in another region

Two ways to keep a copy outside Mumbai:

- **Copy a snapshot:** RDS, Snapshots, select it, Actions, Copy snapshot, Destination Region Asia Pacific (Singapore). An encrypted snapshot needs a KMS key in the destination region; the console offers the default one.
- **Replicate automated backups:** RDS, Automated backups, select lab-db, and under Actions turn on replication to another Region, then pick Singapore and the retention. This gives point-in-time restore in the second region too. Not every engine version supports it; the option is greyed out when yours doesn't.

AWS Backup's cross-region copy (Step 20) does the same for all resource types at once, so in practice you pick one approach.

## Part D: AWS Backup, one plan for everything

AWS Backup is a central service that backs up EC2 servers, EBS volumes, RDS databases, S3 buckets, EFS, DynamoDB and more, on schedules you set in a backup plan. The backups it makes are called recovery points, and they live in a backup vault. You choose what to back up by tag, so a new server with the tag is covered without touching the plan.

### Step 15. Check the settings and the IAM role

1. Open AWS Backup in ap-south-1. Settings, Service opt-in, Configure resources. Make sure EC2, EBS and RDS are turned on (and S3 if you want it). Confirm.
2. The service needs an IAM role to make and restore backups. The console creates AWSBackupDefaultServiceRole the first time you choose Default role, with the managed policies AWSBackupServiceRolePolicyForBackup and AWSBackupServiceRolePolicyForRestores.
3. For S3 backups, add the managed policies AWSBackupServiceRolePolicyForS3Backup and AWSBackupServiceRolePolicyForS3Restore to that role: IAM, Roles, AWSBackupDefaultServiceRole, Add permissions, Attach policies.

Your own user, bayazid-admin, already has enough rights in the lab. In a team, the managed policy AWSBackupFullAccess is the usual one for people who run backups, and AWSBackupOperatorAccess for people who only start backups and restores.

### Step 16. Create a backup vault

A vault is a container for recovery points, with its own encryption key and access policy. Every region has a vault named Default, but your own vault keeps lab backups apart and lets you lock it later.

1. AWS Backup, Vaults, Create backup vault.
2. Vault type: Backup vault. Backup vault name: lab-vault.
3. Encryption key: leave the default (aws/backup) for the lab.
4. Add tag Project = lab. Create backup vault.
5. Switch the console to ap-southeast-1 (Singapore) and create lab-vault-dr the same way. Cross-region copies in Step 20 go there. Switch back to Mumbai.

```bash
aws backup create-backup-vault --backup-vault-name lab-vault --region ap-south-1
aws backup create-backup-vault --backup-vault-name lab-vault-dr --region ap-southeast-1
```

### Step 17. Take an on-demand backup

Try one backup by hand before you build a plan.

1. AWS Backup, Protected resources, Create on-demand backup.
2. Resource type: EC2. Instance ID: web-public.
3. Backup window: Create backup now. Total retention period: 7 days.
4. Backup vault: lab-vault. IAM role: Default role.
5. Create on-demand backup. Jobs, Backup jobs shows it Running, then Completed.

```bash
aws backup start-backup-job --backup-vault-name lab-vault --resource-arn arn:aws:ec2:ap-south-1:123456789012:instance/<INSTANCE_ID> --iam-role-arn arn:aws:iam::123456789012:role/service-role/AWSBackupDefaultServiceRole --lifecycle DeleteAfterDays=7
aws backup list-backup-jobs --by-backup-vault-name lab-vault --query "BackupJobs[].[ResourceType,State,CreationDate]" --output table
```

An EC2 backup made by AWS Backup is an AMI with its snapshots. You will also see it under EC2, AMIs, but delete it from AWS Backup, not from EC2.

### Step 18. Create a backup plan

1. AWS Backup, Backup plans, Create backup plan.
2. Start options: Build a new plan. Backup plan name: lab-daily-plan.
3. Backup rule name: daily-7d. Backup vault: lab-vault.
4. Backup frequency: Daily. Backup window: Customize, Start time 21:00 UTC (3:00 AM in Dhaka), Start within 1 hour, Complete within 8 hours.
5. Point-in-time recovery: leave off for now. Turning it on gives continuous backups for RDS and S3, restorable to any second, kept up to 35 days.
6. Lifecycle: Total retention period 7 days.
7. Copy to destination: add a copy to Asia Pacific (Singapore), vault lab-vault-dr, retention 7 days. You can also add this later (Step 20).
8. Create plan.

Add a second rule to the same plan for longer-term copies, for example monthly-1y: Frequency Monthly, retention 365 days. For EBS volumes, a rule can move recovery points to cold storage after a set number of days; cold storage needs at least 90 days there, so total retention must be at least 90 days longer than the move. RDS backups can't go to cold storage.

### Step 19. Assign resources by tag

1. Right after creating the plan the console opens Assign resources. Or: Backup plans, lab-daily-plan, Assign resources.
2. Resource assignment name: lab-tagged. IAM role: Default role.
3. Define resource selection: Include specific resource types: EC2, RDS. Or choose Include all resource types.
4. Refine selection using tags: Key Backup, Condition Equals, Value daily.
5. Assign resources.
6. Tag what you want backed up: web-public, app-private and lab-db each get Backup = daily. For lab-db: RDS, Databases, lab-db, Tags tab, Manage tags.

```bash
aws ec2 create-tags --resources <WEB_INSTANCE_ID> <APP_INSTANCE_ID> --tags Key=Backup,Value=daily
aws rds add-tags-to-resource --resource-name arn:aws:rds:ap-south-1:123456789012:db:lab-db --tags Key=Backup,Value=daily
```

Tag keys and values are case-sensitive: backup = Daily will not match. Backing up the EC2 instance already includes its EBS volumes, so don't also tag the volumes for the same plan.

The RDS automated backup window and the AWS Backup window should not overlap. Keep them at least an hour apart, or the AWS Backup job for lab-db can wait or fail. Check the RDS window on lab-db, Maintenance and backups tab.

### Step 20. Cross-region copy

If you skipped it in Step 18: Backup plans, lab-daily-plan, select the rule daily-7d, Edit, Copy to destination, Add, Region Asia Pacific (Singapore), Vault lab-vault-dr, retention 7 days. Save.

After the next backup, Jobs, Copy jobs shows the copy, and the recovery point appears in lab-vault-dr in Singapore. To copy one recovery point by hand: Vaults, lab-vault, select the recovery point, Actions, Copy.

A copy to another account needs AWS Organizations and cross-account backup turned on in Settings, which is beyond a single-account lab.

### Step 21. Vault Lock basics

Vault Lock stops anyone, including you, from deleting recovery points early or shortening their retention. It protects backups against ransomware and against someone who gets into the account.

- **Governance mode:** the lock can be changed or removed by users with the right IAM permission. Safe to try in the lab.
- **Compliance mode:** after a grace period you choose (at least 3 days), nobody can remove the lock or delete recovery points before their retention ends, not even the root user, and AWS Support cannot undo it. Never set it in a lab you plan to delete.
1. AWS Backup, Vaults, lab-vault, Vault lock section, Create vault lock.
2. Vault lock mode: Governance mode. Minimum retention period 1 day, maximum 30 days. Create vault lock, then confirm.
3. Try to delete a recovery point that is younger than the minimum: it is refused.
4. To remove it: Vaults, lab-vault, Vault lock, Manage vault lock, Delete vault lock.

A logically air-gapped vault is a newer vault type that is locked in compliance mode and can be shared with a recovery account. It is worth reading about once you protect real data.

## Part E: S3 versioning and replication (brief)

Your S3 and CloudFront guide covers buckets in detail. For backups, the three settings that matter are:

- **Versioning:** S3, the bucket, Properties, Bucket Versioning, Edit, Enable. Every overwrite or delete keeps the older version, so you can restore a file someone overwrote. Add a lifecycle rule that deletes noncurrent versions after, say, 30 days, or old versions pile up.
- **Replication:** S3, the bucket, Management, Replication rules, Create replication rule, to a bucket in another region (versioning must be on in both). New objects are copied automatically; objects that existed before the rule are not, unless you run a Batch Replication job.
- **AWS Backup for S3:** with S3 turned on in Service opt-in and the S3 policies on the role (Step 15), the tag Backup = daily on a bucket adds it to lab-daily-plan. Versioning must be on.

Replication copies a mistake as fast as a good change, and copies deletes too if you turn on delete marker replication. It is not a replacement for versioning or for backups.

## Part F: Restore, test, monitor and clean up

### Step 22. Restore from AWS Backup

**Restore an EC2 server:**

1. AWS Backup, Vaults, lab-vault, select a recovery point of web-public, Actions, Restore.
2. The settings are filled from the original server. Check Instance type, VPC lab-vpc, Subnet public-subnet-1a, Security groups public-web-sg.
3. Instance IAM role: choose Restore with original IAM role only if the AWS Backup role is allowed to pass it. If the restore fails on this, pick Proceed without an IAM role and attach EC2-SSM-Role afterwards (Actions, Security, Modify IAM role).
4. Restore role: Default role. Restore backup.
5. Jobs, Restore jobs shows it Running, then Completed, with the new instance ID.

**Restore lab-db:** select a recovery point of lab-db, Actions, Restore. Give it a new DB instance identifier such as lab-db-restored, choose lab-db-subnet-group and db-sg, Public access No, then Restore backup. As in Step 13, this makes a new database next to lab-db.

With the CLI a restore needs the recovery point's own settings first:

```bash
aws backup list-recovery-points-by-backup-vault --backup-vault-name lab-vault --query "RecoveryPoints[].[RecoveryPointArn,ResourceType,CreationDate]" --output table
aws backup get-recovery-point-restore-metadata --backup-vault-name lab-vault --recovery-point-arn <RECOVERY_POINT_ARN>
```

The console route is easier while you learn. Use the CLI once you script restores.

### Step 23. Test a restore end to end

Do this once after setting up, then every month or so. Write down the time each step took: that is your real RTO.

1. Note the time. Pick last night's recovery points of web-public, app-private and lab-db.
2. Restore lab-db as lab-db-restored (Step 22). Note when it is Available.
3. Restore app-private into private-subnet-1a with private-app-sg and EC2-SSM-Role.
4. Connect to the restored app-private with Session Manager. Point the app at lab-db-restored: edit DB_HOST in the app's .env, then clear the config cache, for example php artisan config:clear for Laravel.
5. Check the data: run mysql -h \<RESTORED_DB_ENDPOINT\> -u appuser -p labdb and count rows in a table you know.
6. Restore web-public into public-subnet-1a with public-web-sg, and point its Nginx proxy at the restored app-private's private IP.
7. Open the restored web-public's public IP in a browser. The site and its data load.
8. Note the time again. The difference is your RTO for a full restore.
9. Terminate the restored servers and delete lab-db-restored (Skip final snapshot, untick Retain automated backups), so they stop costing money.

AWS Backup can also do this for you on a schedule: Restore testing, Create restore testing plan. It picks recent recovery points, restores them, checks they come up, and deletes the restored copies after a set time. For EC2 you give it the subnet and security group to use.

### Step 24. Monitor backup jobs

- **Dashboard:** AWS Backup, Jobs dashboard shows backup, copy and restore jobs with their state. Check for Failed, Expired and Partial.
- **CLI:** aws backup list-backup-jobs --by-state FAILED lists failed jobs. Add --by-created-after 2026-12-14 to see only recent ones.
- **CloudWatch metrics:** namespace AWS/Backup has job counts such as NumberOfBackupJobsFailed, which you can alarm on as in the CloudWatch guide.

Get an email when a backup job fails, with EventBridge and the lab-alerts SNS topic:

1. EventBridge, Rules, Create rule. Name: backup-job-failed. Event bus: default. Rule type: Rule with an event pattern. Next.
2. Event source: AWS events. Creation method: Custom pattern (JSON editor). Paste the pattern below. Next.
3. Target: AWS service, SNS topic, lab-alerts. Next, Next, Create rule.

```json
{"source": ["aws.backup"], "detail-type": ["Backup Job State Change"], "detail": {"state": ["FAILED", "ABORTED", "EXPIRED"]}}
```

Add a second rule with detail-type "Copy Job State Change" and state FAILED to hear about failed cross-region copies.

For a wider check, Backup Audit Manager (AWS Backup, Frameworks) can report whether every tagged resource is in a plan, whether retention meets a minimum, and whether copies go to another region.

### Step 25. Costs

Prices change and differ by region, so check the current numbers on the AWS pricing pages for EBS, RDS and AWS Backup, for Asia Pacific (Mumbai), before you rely on them. What you pay for:

- **Snapshot and recovery point storage,** per GB per month. EBS snapshots store only changed blocks, so daily snapshots of a quiet server grow slowly. AWS Backup recovery points for EC2 and EBS are snapshots underneath and are charged the same way.
- **Copies in a second region:** storage there, plus data transfer between regions for each copy.
- **Archive tier and cold storage:** cheaper to store, but with a 90-day minimum and a charge to restore.
- **RDS backup storage:** AWS does not charge extra for backup storage up to the size of the database storage you have in the region. Long retention and many manual snapshots go past that.
- **Fast Snapshot Restore:** charged per hour while turned on, for each snapshot and Availability Zone.
- **Restores:** a restored server, volume or database is charged like any other from the moment it exists. Delete test restores straight away.
- **Free:** Data Lifecycle Manager itself, and AWS Backup plans and vaults themselves. You pay for what they store. Restore testing and Backup Audit Manager are charged per job or check, so look them up before leaving them on.

Set an AWS Budgets alert on the account before you leave schedules running, so a forgotten plan shows up in your inbox and not on the bill.

### Step 26. Clean up

In this order, so nothing blocks the next step:

1. Terminate restored servers (web-public-restored and any restore-job servers) and delete lab-db-restored.
2. Detach and delete restored volumes, such as restore-check.
3. AWS Backup, Backup plans, lab-daily-plan: delete the resource assignment lab-tagged, then Delete the plan.
4. Remove any Vault Lock in governance mode (Step 21).
5. Vaults, lab-vault: select all recovery points, Actions, Delete. Then Delete the vault (it must be empty). Do the same for lab-vault-dr in Singapore.
6. EC2, Lifecycle Manager: select lab-daily-snapshots, Actions, Delete lifecycle policy. Snapshots it made stay until you delete them.
7. EC2, AMIs: select your AMIs, Actions, Deregister AMI. Their snapshots stay behind.
8. EC2, Snapshots: filter by your Name tags, select, Actions, Delete snapshot. A snapshot still used by a registered AMI can't be deleted, so deregister first. Check Singapore for copies too.
9. RDS, Snapshots, Manual: delete lab-db-before-migration-2026-12-15 and any copies in Singapore. Stop replicated automated backups if you turned them on.
10. Recycle Bin: anything deleted in the last 7 days waits there and is still charged. Delete the retention rules if you don't want them, then the items expire.
11. Remove the EventBridge rule backup-job-failed and the tags Backup and Snapshot if you no longer need them.

### 27. Troubleshooting

| What you see | Usual cause and fix |
| --- | --- |
| Backup job Failed: access denied or insufficient privileges | The AWS Backup role lacks a policy, or a customer-managed KMS key does not let the role use it. Check the role has AWSBackupServiceRolePolicyForBackup and that the key policy allows it. |
| A tagged server never gets backed up | Tag key or value spelled differently (they are case-sensitive), the resource type is off in Service opt-in, the assignment does not include that resource type, or the server is in another region. |
| Job sits in Created or Pending for hours | Normal: it waits for the plan's backup window. Use an on-demand backup to test now. |
| Job state Expired | It could not start within the Start within time. Make the window longer, or move it away from the RDS backup window. |
| RDS job fails or waits around the backup window | RDS's own automated backup is running. Keep the two windows at least an hour apart. |
| Restore of EC2 fails on the IAM role | The restore role can't pass the original instance role. Restore without a role, then attach EC2-SSM-Role, or give the restore role iam:PassRole for that role. |
| Can't attach a restored volume | The volume is in another Availability Zone. Create it again from the snapshot in the server's AZ. |
| mount: wrong fs type or duplicate UUID on Amazon Linux | XFS refuses a second disk with the same ID. Mount with -o ro,nouuid. |
| Restored server or volume is slow at first | Blocks load from S3 on first read. Wait, read the files once to warm them, or use Fast Snapshot Restore for production. |
| Can't delete a snapshot: in use by an AMI | Deregister the AMI first, then delete its snapshots. |
| Can't delete a recovery point or a vault | Vault Lock is on, the minimum retention has not passed, or the vault is not empty. In compliance mode you must wait for retention to end. |
| Cross-region copy job fails | The destination vault does not exist in that region, or the KMS key there can't be used. Create lab-vault-dr in Singapore and check its key. |
| Point-in-time restore: name already exists | The target identifier is taken. Use a new one, such as lab-db-restored-2. |
| Restored database can't be reached from app-private | Wrong security group or subnet group at restore. Modify the restored database to use db-sg. |
| DLM policy made no snapshots | The policy is Disabled, the tag on the servers does not match, or the first scheduled time has not come yet. |
| Bill grows every month | Two systems back up the same thing (DLM and AWS Backup), retention is long, old AMIs were never deregistered, or copies sit in a second region. Check EC2, Snapshots in both regions. |

### 28. Related guides

- **RDS:** creating lab-db, its subnet group, db-sg, and the backup settings it starts with.
- **S3 and CloudFront:** buckets, versioning and lifecycle rules in detail.
- **CloudWatch:** the lab-alerts topic, alarms on metrics, and EventBridge.
- **Session Manager:** connecting to restored private servers with no SSH.
- **Linux commands for AWS servers:** lsblk, mount, df and the other disk commands used in Step 6.

### 29. Quick reference

```bash
aws ec2 create-snapshot --volume-id <VOLUME_ID> --description "manual" # one disk
aws ec2 create-image --instance-id <INSTANCE_ID> --name <NAME> # whole server, reboots it
aws ec2 describe-snapshots --owner-ids self --output table # your snapshots
aws ec2 copy-snapshot --region ap-southeast-1 --source-region ap-south-1 --source-snapshot-id <SNAPSHOT_ID>
aws rds create-db-snapshot --db-instance-identifier lab-db --db-snapshot-identifier <NAME>
aws rds restore-db-instance-to-point-in-time --source-db-instance-identifier lab-db --target-db-instance-identifier lab-db-restored --use-latest-restorable-time
aws backup list-backup-plans
aws backup list-backup-jobs --by-state FAILED
aws backup list-recovery-points-by-backup-vault --backup-vault-name lab-vault
```

Order to remember: decide RPO and RTO, tag the resources, build the vault and the plan, add a copy to another region, then restore once to prove it works. A backup only counts after a restore from it has worked.

---

Prefer pictures? [Open the handbook website](https://devops-aws-handbooks.vercel.app/lessons/aws-backup/). Want only the short steps? [Quick setup](https://devops-aws-handbooks.vercel.app/practice/aws-backup/). Found a mistake? See [Contributing](../../CONTRIBUTING.md).

License: text [CC BY 4.0](../../LICENSE), commands and code [MIT](../../LICENSE-CODE). See [Licensing](../../LICENSING.md).

<!-- github-only -->

[← Previous: ElastiCache](05-elasticache.md) · [Phase index](README.md) · [Next: CloudWatch monitoring →](07-cloudwatch.md)

<!-- /github-only -->
