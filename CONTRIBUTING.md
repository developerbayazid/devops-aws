# Contributing

Thank you for helping people learn AWS and DevOps. Anyone can contribute, from fixing a typo to adding a missing troubleshooting step. You do not need to be an expert, and you do not need to ask first for a small fix.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to help

| You found | What to do |
| --- | --- |
| A typo, broken link or unclear sentence | Fix it yourself (see [Quick fix from the website](#quick-fix-from-the-website)) |
| A step that fails, a wrong command or an AWS screen that changed | [Open a "Something is wrong" issue](https://github.com/developerbayazid/devops-aws/issues/new?template=problem.yml), or fix it in a pull request |
| A missing topic | [Suggest a topic](https://github.com/developerbayazid/devops-aws/issues/new?template=topic.yml) |
| A leaked key or an instruction that exposes an AWS account | Do **not** open a public issue. Follow [SECURITY.md](SECURITY.md) |

Search the [open issues](https://github.com/developerbayazid/devops-aws/issues) first, so you do not report something twice. For a large change, such as a new guide or a rewrite, open an issue and talk it through before you write it.

## Quick fix from the website

1. On any page of the [documentation site](https://developerbayazid.github.io/devops-aws/), scroll to the bottom and click **Suggest a change on GitHub**.
2. GitHub opens the page's Markdown file in an editor. Sign in, make your change and click **Commit changes**.
3. Choose **Create a new branch and start a pull request**, describe the change and submit.

You can do the same from any file on GitHub with the pencil icon.

## Larger changes on your computer

You need Git, Python 3 and Node.js 22.

1. Fork the repository and clone your fork.
2. Create a branch: `git switch -c fix-nginx-test-command`.
3. Preview the site while you edit: `npm ci`, then `npm run docs:dev`.
4. Run the checks: `python tools/check.py`. They look for broken links, secrets and private links, and check the search titles and descriptions.
5. Build the site once before you push: `npm run docs:build`.
6. Push your branch and open a pull request. The template asks what changed and how you checked it.

## What a good pull request looks like

- **One change per pull request.** Small pull requests are reviewed faster.
- **Say how you checked it.** For a command, say where you ran it and what it printed. Do not submit a command you have not run.
- **Give a source for facts that go out of date.** For a price, a limit, a version or a default, link the official page in your pull request (and in the guide where it helps the reader). If you could not check a fact, say so.
- **Keep the author's lab.** The guides use one lab (`lab-vpc`, `app-private`, `bayazid-admin` and so on). Keep these names so the guides still fit together.
- **Update the right files.** A new guide also needs an entry in `tools/guides.json` and `tools/seo.json`. See [AGENTS.md](AGENTS.md). A change worth noting goes in [CHANGELOG.md](CHANGELOG.md).
- **Write commit messages** as a short sentence in the imperative: "Fix the SSL test command". Explain why in the body when it is not obvious.

The pull request runs the checks automatically. It needs to pass before it is merged. This is a one-person project, so a review can take a few days. A reply from you to review comments keeps it moving.

## Writing style

- Write in English, in plain words, with short sentences and numbered steps.
- Say what the reader should see after a step.
- Mark anything that costs money, and give its clean-up step.
- In code blocks, keep one file per block and put the commands that use the file in a separate block. Add a language label such as `bash`, `json` or `yaml`.
- Guides are text only: no screenshots or diagrams. Diagrams live on the [handbook website](https://devops-aws-handbooks.vercel.app/).
- Use `123456789012` as the example account ID, and placeholders for keys and passwords.
- Never include access keys, passwords, real account IDs, personal email addresses or private Google Docs links.

## How the guides are made

The Markdown files in `docs/` are the source of truth. There is no other source document: edit the page you see, and the documentation site is built from it. The first version of the guides was generated from the author's Google Docs, which are no longer used. Please do not run `tools/build.py`: it would overwrite the guides.

## Licensing of contributions

This project uses [CC BY 4.0](LICENSE) for text and [MIT](LICENSE-CODE) for code. See [Licensing](LICENSING.md) for which applies to what.

By submitting a contribution you agree that:

- it is licensed under the same license as the file you change: CC BY 4.0 for text and MIT for code;
- you wrote it, or you have the right to submit it under that license;
- you did not copy it from another source, such as the AWS documentation, a book or a course. Write it in your own words and link to the source instead.

There is no contributor license agreement to sign. If you use an AI tool to draft a change, you are still responsible for checking that it is correct and that you ran the commands.

## Credit

Every contributor is listed on the repository's [contributors page](https://github.com/developerbayazid/devops-aws/graphs/contributors). Your commits keep your name.

## Questions

Open an issue and ask. There are no silly questions here, because a confusing step is often a bug in the guide.
