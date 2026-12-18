// SPDX-License-Identifier: MIT
import { readFileSync } from 'node:fs'
import { posix } from 'node:path'
import { defineConfig } from 'vitepress'
import { codeWindows } from './code-windows.js'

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

const siteUrl = 'https://developerbayazid.github.io/devops-aws/'

// Search-result titles and descriptions, keyed by guide slug or phase folder.
const seo = JSON.parse(readFileSync(new URL('../../tools/seo.json', import.meta.url), 'utf8'))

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
  sitemap: { hostname: siteUrl },
  // Google Search Console ownership (docs/public/google639979d969760f14.html is the second method).
  head: [['meta', { name: 'google-site-verification', content: 'JE3RGaJHieWPM0YbEef_RwHpwVwJu-yIB8l7WXenhJk' }]],
  transformPageData(pageData) {
    const [folder, file] = pageData.filePath.split('/')
    const key = !file ? folder.replace(/\.md$/, '') : file === 'README.md' ? folder : file.replace(/^\d\d-|\.md$/g, '')
    const meta = seo[key]
    if (!meta) return
    pageData.title = meta.title
    pageData.titleTemplate = false
    pageData.description = meta.description
  },
  transformHead({ pageData, title, description }) {
    const url = siteUrl + pageData.relativePath.replace(/index\.md$/, '').replace(/\.md$/, '.html')
    return [
      ['link', { rel: 'canonical', href: url }],
      ['meta', { name: 'author', content: 'Bayazid Hasan' }],
      ['link', { rel: 'author', href: 'https://bayazid.xyz/' }],
      ['meta', { property: 'og:type', content: 'article' }],
      ['meta', { property: 'og:site_name', content: 'AWS and DevOps Handbook' }],
      ['meta', { property: 'og:title', content: title }],
      ['meta', { property: 'og:description', content: description }],
      ['meta', { property: 'og:url', content: url }],
      ['meta', { name: 'twitter:card', content: 'summary' }],
    ]
  },
  rewrites: { ':phase/README.md': ':phase/index.md' },
  vite: {
    plugins: [
      {
        // docs/contributing.md and docs/licensing.md show the root files, so there is one source for each.
        name: 'include-root-files',
        enforce: 'pre',
        transform(code, id) {
          const match = id.endsWith('.md') && code.match(/<!-- include: (\S+) -->/)
          if (!match) return
          const file = new URL(match[1], `file://${id}`)
          const pages = { 'CONTRIBUTING.md': 'contributing', 'LICENSING.md': 'licensing' }
          const text = readFileSync(file, 'utf8').replace(/\]\(([^)\s]+)\)/g, (all, href) => {
            if (/^([a-z]+:|#)/i.test(href)) return all
            const [path, hash = ''] = href.split('#')
            return pages[path] ? `](${pages[path]}${hash && '#' + hash})` : `](${repo}/blob/main/${path}${hash && '#' + hash})`
          })
          return code.replace(match[0], text)
        },
      },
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
      codeWindows(md)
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
      { text: 'Quick setup', link: `${data.site}/practice/` },
      { text: 'Contribute', link: '/contributing' },
      { text: 'License', link: '/licensing' },
      { text: 'Visual lessons', link: `${data.site}/` },
    ],
    sidebar,
    outline: { level: [2, 3], label: 'On this page' },
    search: { provider: 'local' },
    socialLinks: [{ icon: 'github', link: repo }],
    editLink: { pattern: `${repo}/edit/main/docs/:path`, text: 'Suggest a change on GitHub' },
    footer: { message: 'Text: CC BY 4.0. Code: MIT. <a href="/devops-aws/licensing">Licensing</a> · <a href="/devops-aws/contributing">Contributing</a>', copyright: 'Copyright © 2026 <a href="https://bayazid.xyz/" target="_blank" rel="noopener">Bayazid Hasan</a>' },
  },
})
