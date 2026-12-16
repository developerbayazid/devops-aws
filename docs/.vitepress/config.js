import { readFileSync } from 'node:fs'
import { posix } from 'node:path'
import { defineConfig } from 'vitepress'

const repo = 'https://github.com/developerbayazid/devops-aws'
const data = JSON.parse(readFileSync(new URL('../../tools/guides.json', import.meta.url), 'utf8'))

const sidebar = data.phases.map((phase) => ({
  text: phase.title,
  collapsed: !phase.guides.some((g) => g.published),
  items: [
    { text: 'Overview', link: `/${phase.dir}/` },
    ...phase.guides
      .filter((g) => g.published)
      .map((g) => ({ text: g.title, link: `/${phase.dir}/${String(g.num).padStart(2, '0')}-${g.slug}` })),
  ],
}))

// GitHub shows README.md in folders; the site serves those pages as index pages.
// Links that leave docs/ go to GitHub, except the root README, which is the home page.
function siteLinks(md) {
  md.core.ruler.push('site-links', (state) => {
    const from = posix.dirname(state.env.relativePath || '')
    for (const block of state.tokens) {
      for (const token of block.children || []) {
        if (token.type !== 'link_open') continue
        const href = token.attrGet('href')
        if (/^([a-z]+:|#)/i.test(href)) continue
        const [path, hash] = href.split('#')
        const target = posix.join(from, path)
        let next = path.replace(/README\.md$/, 'index.md')
        if (target === '../README.md') next = '/'
        else if (target.startsWith('../')) next = `${repo}/blob/main/${target.slice(3)}`
        token.attrSet('href', hash ? `${next}#${hash}` : next)
      }
    }
  })
}

export default defineConfig({
  title: 'AWS and DevOps Handbook',
  description: 'A free, step-by-step path to AWS and DevOps by Bayazid Hasan.',
  lang: 'en-US',
  base: '/devops-aws/',
  srcExclude: ['superpowers/**'],
  ignoreDeadLinks: 'localhostLinks',
  rewrites: { ':phase/README.md': ':phase/index.md' },
  vite: {
    plugins: [
      {
        name: 'hide-github-only',
        enforce: 'pre',
        transform(code, id) {
          if (id.endsWith('.md')) return code.replace(/<!-- github-only -->[\s\S]*?<!-- \/github-only -->/g, '')
        },
      },
    ],
  },
  markdown: {
    config: (md) => {
      siteLinks(md)
      // Guides show template syntax such as {{ .Values }}; stop Vue from reading it.
      const text = md.renderer.rules.text || ((tokens, i) => md.utils.escapeHtml(tokens[i].content))
      md.renderer.rules.text = (tokens, i, ...rest) => {
        const out = text(tokens, i, ...rest)
        return tokens[i].content.includes('{{') ? `<span v-pre>${out}</span>` : out
      }
    },
    // Use the same heading anchors as GitHub.
    anchor: { slugify: (s) => s.trim().toLowerCase().replace(/[^\p{L}\p{N}_\- ]/gu, '').replace(/ /g, '-') },
  },
  themeConfig: {
    nav: [
      { text: 'Guides', link: '/00-start-here/' },
      { text: 'Visual lessons', link: `${data.site}/` },
    ],
    sidebar,
    outline: { level: [2, 3], label: 'On this page' },
    search: { provider: 'local' },
    socialLinks: [{ icon: 'github', link: repo }],
    editLink: { pattern: `${repo}/edit/main/docs/:path`, text: 'Suggest a change on GitHub' },
    footer: { message: 'Text: CC BY 4.0. Code: MIT.', copyright: 'Copyright © 2026 Bayazid Hasan' },
  },
})
