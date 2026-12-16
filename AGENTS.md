# AGENTS.md

Instructions for AI agents and maintainers working in this repository.

## Project

The AWS and DevOps Handbook by Bayazid Hasan: an open source, step-by-step learning path.

- This repository: the full, detailed guides (Markdown, English).
- Website: https://devops-aws-handbooks.vercel.app/ — short visual lessons built from the same source documents. Link to it from every page.
- Source of truth: the author's Google Docs. `tools/guides.json` lists each one by document ID.

## Layout

| Path | What it holds |
| --- | --- |
| `docs/<phase>/` | Guide pages (`NN-slug.md`) and the phase index (`README.md`) |
| `docs/.vitepress/` | Documentation site (GitHub Pages) |
| `tools/guides.json` | Reading order, document IDs, lesson links, published flags |
| `tools/build.py` | Builds guide pages, phase indexes and the README roadmap |
| `tools/check.py` | Checks links and looks for secrets |

## Which guide comes next

The order of `tools/guides.json` is the reading order, and it is also the publishing order. A guide is published when its `published` flag is `true`; the next one to publish is the first with `false`.

| Phase | Guides | Status |
| --- | --- | --- |
| Step 0: Start here | 2 | Published |
| 1. Foundations | 3 | Published |
| 2. Run a website on EC2 | 6 | **Next** |
| 3. Storage, databases and monitoring | 7 | Planned |
| 4. IAM and infrastructure as code | 3 | Planned |
| 5. Containers | 3 | Planned |
| 6. CI/CD and GitOps | 3 | Planned |
| 7. Serverless and event-driven | 3 | Planned |
| 8. Observability and reliability | 2 | Planned |
| 9. Security, governance and advanced networking | 4 | Planned |
| 10. Architecture and cost | 2 | Planned |
| 11. Specialised topics | 2 | Planned |

Update this table when you publish a phase.

## How to publish a phase

1. Export each document of the phase from Google Drive as `.docx`, named `<document-id>.docx`, into a folder outside the repository. Export the documents of published phases too: the build regenerates every published page.
2. If the website has a lesson for the guide, set `lesson` in `tools/guides.json`.
3. Set `published` to `true` and fill in `know_first` from the reading-order document.
4. `python tools/build.py <export-folder>`
5. `python tools/check.py` and `npm run docs:build`, then read the new pages.
6. Update the table above and `CHANGELOG.md`.

## Rules

- Guide pages are generated. Fix content in the source document or the build script, not by hand, unless the fix is also made at the source.
- Keep the technical content as the author wrote it. Change only formatting, links and navigation.
- Keep the author's lab names and credit Bayazid Hasan.
- Guides are text only. Diagrams live on the website; link to the lesson, do not copy images.
- Write everything in English.
- Never commit secrets, real account IDs, personal email addresses or private Google Docs and Drive links.
- Do not commit the exported `.docx` files.
- Text between `<!-- github-only -->` markers is hidden on the documentation site.
