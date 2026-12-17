# Changelog

## 2026-12-17

- Project setup: licenses, contribution files, build and check tools.
- Published Step 0 (2 guides) and Phase 1, Foundations (3 guides), with links to the visual lessons.
- Documentation site on GitHub Pages and a full clickable contents in the README.
- Published Phases 2 to 11: the handbook is complete, with all 40 guides.
- Added page descriptions, social meta tags, canonical links and a sitemap to the site.
- Documentation site: shell commands appear in a terminal window, files and code in an editor window with line numbers.
- Linked the quick-setup practice guides from the website: a line at the top of each guide, a Quick setup column in every table, a navigation link and a home page card.
- Added LICENSING.md (which license applies to which file, how to give credit) and a full CONTRIBUTING.md; both are also pages on the documentation site. Added a license line to every guide, SPDX headers, issue template config, CODEOWNERS and Dependabot.
- The Markdown guides are now the source of truth (AGENTS.md and CONTRIBUTING.md updated; the old generator needs `--overwrite-guides`).
- Step 0: repaired 31 code blocks that had lost their first line; `AmazonEC2FullAccess` plus `AmazonVPCFullAccess` no longer offered without `iam:PassRole`; NAT gateway availability mode, `ec2messages` endpoint, status check and free plan wording updated.
- Code blocks: files and commands are in separate blocks; files that were split into pieces are joined; about 220 blocks got a language label.
- GitHub Actions: current action versions; the new GitHub OIDC `sub` format for repositories created after 15 July 2026 is explained.
- Prometheus alert text uses the documented `$labels` and `$value` templating.
- Audit fixes for every phase: Session Manager and ACM wording, Route 53 and ALB cost notes, Terraform apt line and `user_data` behaviour, Node 26 base images, Powertools layer version, Trivy advisory details, Inspector ECR scan window, WAF capacity wording, SRE and finops claims, and AIOps and MLOps dates and Region statements that could not be verified.
- Removed or softened statements that could not be checked against an official AWS page.
