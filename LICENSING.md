# Licensing

Copyright © 2026 [Bayazid Hasan](https://bayazid.xyz/).

This repository uses two licenses, one for written text and one for code. The table says which applies to what.

| What | License | Applies to |
| --- | --- | --- |
| **Written text**: explanations, tables, headings, steps and the other prose | [Creative Commons Attribution 4.0 (CC BY 4.0)](LICENSE) | The prose of every guide and phase index in `docs/`, `README.md`, `CONTRIBUTING.md`, `LICENSING.md`, `AGENTS.md`, `CHANGELOG.md` |
| **Code**: commands, code blocks, configuration files and scripts | [MIT](LICENSE-CODE) | Every fenced code block in the guides; everything in `tools/`, `docs/.vitepress/` (including the theme CSS), `.github/` and `package.json` |
| **Names and logos** of other companies and products | Not licensed here | AWS, Amazon Web Services, Terraform, Kubernetes and the like belong to their owners |

A guide page mixes both: its text is CC BY 4.0 and the code blocks inside it are MIT. You can use either part under its own license.

## What this means for you

- **Copy a command or a short snippet:** go ahead. No credit is needed for a few lines.
- **Reuse code in bulk** (a whole script, a full Terraform file or playbook): keep the MIT copyright notice with it.
- **Copy, translate, adapt or republish text:** allowed, including commercially, if you give credit (see below), link to the license and say what you changed.
- **Contribute a change:** your contribution is licensed the same way as the file it changes. See [Contributing](CONTRIBUTING.md#licensing-of-contributions).

## How to give credit

CC BY 4.0 asks for four things: the title, the author, the source and the license, plus a note if you changed the material. For example:

> "Ansible on AWS" by Bayazid Hasan, from the [AWS and DevOps Handbook](https://github.com/developerbayazid/devops-aws), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes: translated to Spanish and shortened.

You must not suggest that the author endorses you or your changes.

## Not covered by these licenses

- **The handbook website** (https://devops-aws-handbooks.vercel.app/) is a separate project and is not part of this repository. Its lessons and diagrams are not licensed by this file.
- **Third-party material.** Product names, trademarks and any quoted AWS output stay with their owners. This project is not affiliated with or endorsed by Amazon Web Services.
- **Dependencies** such as VitePress are not included in this repository. Each has its own license.
- **The author's lab names** (for example `bayazid-admin`) are only examples, and you are free to reuse them.

## Which license is a file under?

1. If the file is a script, a configuration file or part of the build (`tools/`, `docs/.vitepress/`, `.github/`, `package.json`), it is MIT. These files also carry an `SPDX-License-Identifier: MIT` line.
2. If it is written for people to read (Markdown pages), the text is CC BY 4.0.
3. Code inside a Markdown page is MIT.

Questions about reuse? Open an issue and ask.
