# AGENTS.md

Instructions for AI agents and maintainers working in this repository.

## Project

The AWS and DevOps Handbook by Bayazid Hasan: an open source, step-by-step learning path.

- This repository: the full, detailed guides (Markdown, English).
- Website: https://devops-aws-handbooks.vercel.app/ — short visual lessons built from the same source documents. Link to it from every page.
- Quick setup: the website also has short practice guides at `/practice/<lesson>/`, one for every guide that has a `lesson` in `tools/guides.json` (same slug). `tools/build.py` links them from each guide, phase index and the README. Guides say they are the full A to Z; the practice guides are for readers who want only the steps.
- Source of truth: the author's Google Docs. `tools/guides.json` lists each one by document ID.

## Layout

| Path | What it holds |
| --- | --- |
| `docs/<phase>/` | Guide pages (`NN-slug.md`) and the phase index (`README.md`) |
| `docs/.vitepress/` | Documentation site (GitHub Pages) |
| `tools/guides.json` | Reading order, document IDs, lesson links, published flags |
| `tools/seo.json` | Search title (60 characters at most) and description (160 at most) for every page |
| `tools/build.py` | Builds guide pages, phase indexes and the README roadmap |
| `tools/check.py` | Checks links and looks for secrets |

## Guide order and status

The order of `tools/guides.json` is the reading order. All 40 guides, Step 0 and Phases 1 to 11, are published. A new guide goes into that file at its place in the order, with `published` set to `false` until its page is ready.

## How to publish or update guides

1. Export each changed document from Google Drive as `.docx`, named `<document-id>.docx`, into a folder outside the repository. Export the documents of published phases too: the build regenerates every published page.
2. If the website has a lesson for the guide, set `lesson` in `tools/guides.json`. Check that `/practice/<lesson>/` exists too; the build links it as the quick setup.
- A new guide also needs an entry in `tools/seo.json`: a unique title and a full-sentence description of what the reader learns.
3. Set `published` to `true` and fill in `know_first` from the reading-order document.
4. `python tools/build.py <export-folder>`
5. `python tools/check.py` and `npm run docs:build`, then read the new pages.
6. Update `CHANGELOG.md`.

## Rules

- Guide pages are generated. Fix content in the source document or the build script, not by hand, unless the fix is also made at the source.
- Keep the technical content as the author wrote it. Change only formatting, links and navigation.
- Keep the author's lab names and credit Bayazid Hasan.
- Guides are text only. Diagrams live on the website; link to the lesson, do not copy images.
- Write everything in English.
- Never commit secrets, real account IDs, personal email addresses or private Google Docs and Drive links.
- Do not commit the exported `.docx` files.
- Text between `<!-- github-only -->` markers is hidden on the documentation site.
