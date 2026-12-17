// SPDX-License-Identifier: MIT
// Wraps code blocks in a terminal window (shell commands) or an editor window (files and code).
// The guides are generated from Google Docs, so most blocks carry no language; the kind is detected here.

const SHELL_LANGS = new Set(['bash', 'sh', 'shell', 'zsh', 'console', 'powershell', 'ps1', 'pwsh'])
const COMMANDS = new Set(
  ('aws sudo kubectl helm docker git terraform npm npx node curl wget cd ls cat echo export apt apt-get yum dnf ' +
    'systemctl service ssh scp rsync chmod chown mkdir rm mv cp nano vim tar unzip zip journalctl source python python3 ' +
    'pip pip3 php composer ansible ansible-playbook ansible-vault argocd eksctl sam cdk make kubeadm minikube kind ' +
    'ps top df du free grep sed awk find tail head tee ping dig nslookup openssl ssh-keygen ssh-add id whoami hostname ' +
    'ip ss netstat mount umount crontab su sleep watch time useradd usermod passwd newgrp certbot nginx mysql psql ' +
    'redis-cli session-manager-plugin trivy cosign gh vault flux istioctl linkerd jq yq dpkg rpm snap brew choco winget ' +
    'shred cut for while if sort uniq wc xargs kill pkill killall ln touch diff column date env unset alias read printf set ' +
    'Get-ChildItem Set-Location Invoke-WebRequest New-Item Remove-Item Write-Host').split(/\s+/),
)

const words = (line) => line.trim().split(/\s+/)
const isCommandLine = (line) => {
  const t = line.trim()
  if (t.startsWith('>>> ')) return true // interactive session
  if (/^(\.\/|~\/|\/)\S+/.test(t)) return true
  if (/^[A-Za-z_][A-Za-z0-9_]*=.*(\$|`)/.test(t)) return true // VAR=$(...)
  return COMMANDS.has(words(t)[0])
}

export function detectKind(lang, code) {
  if (SHELL_LANGS.has(lang)) return 'terminal'
  if (lang) return 'editor'
  const lines = code.split('\n').filter((l) => l.trim() && !l.trim().startsWith('#'))
  if (!lines.length) return 'editor'
  let steps = 0
  let commands = 0
  let continued = false
  for (const line of lines) {
    if (continued || /^\s/.test(line)) {
      continued = /\\\s*$/.test(line)
      continue
    }
    steps++
    if (isCommandLine(line)) commands++
    continued = /\\\s*$/.test(line)
  }
  return commands / steps >= 0.5 ? 'terminal' : 'editor'
}

export function guessLanguage(code) {
  const t = code.trim()
  if (/^FROM\s/m.test(t) && /^(RUN|COPY|CMD|WORKDIR)\s/m.test(t)) return ['docker', 'Dockerfile']
  if (/^(resource|provider|variable|module|output|data)\s+"/m.test(t) || /^terraform\s*\{/m.test(t)) return ['hcl', 'Terraform']
  if (/^(import|from)\s+\w+/m.test(t) || /^def\s+\w+\(/m.test(t)) return ['python', 'Python']
  if (/^[{[]/.test(t)) return ['json', 'JSON']
  if (/^\s*[\w.-]+:(\s|$)/m.test(t) && !/^[A-Z_]+=/m.test(t)) return ['yaml', 'YAML']
  if (/^[A-Z][A-Z0-9_]*=/m.test(t)) return ['ini', 'Environment file']
  if (/^\[[\w. -]+\]\s*$/m.test(t)) return ['ini', 'Config file']
  return ['text', 'File']
}

const LABELS = { json: 'JSON', yaml: 'YAML', yml: 'YAML', python: 'Python', py: 'Python', hcl: 'Terraform', docker: 'Dockerfile', ini: 'Config file', js: 'JavaScript', php: 'PHP' }

export function codeWindows(md) {
  const fence = md.renderer.rules.fence
  md.renderer.rules.fence = (tokens, idx, options, env, self) => {
    const token = tokens[idx]
    const lang = token.info.trim().split(/[\s:{]/)[0]
    const kind = detectKind(lang, token.content)
    let label = 'Terminal'
    if (kind === 'editor') {
      if (lang) label = LABELS[lang] || lang
      else {
        const [guessed, name] = guessLanguage(token.content)
        token.info = guessed
        label = name
      }
      token.info += ' :line-numbers'
    }
    const bar = `<div class="win-bar"><span class="win-dots"><i></i><i></i><i></i></span><span class="win-title">${label}</span></div>`
    return `<div class="win win-${kind}">${bar}${fence(tokens, idx, options, env, self)}</div>`
  }
}
