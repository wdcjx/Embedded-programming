// DeepSeek Harness (DSH) plugin shell for the embed skill.
//
// Registers the SKILL.md at the package root with the session skill registry
// (ctx.skills), so the model can load the skill and resolve `references/`,
// `scripts/`, `templates/` relative to the package directory. Other agents
// (Claude Code, Codex, ...) just read SKILL.md directly and ignore this file.
//
// No dependencies and no imports of DSH packages: the plugin reads one file.

import { readFile } from 'node:fs/promises'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

export const name = 'embed-skill'
export const inject = ['skills']

const root = dirname(dirname(fileURLToPath(import.meta.url)))
const skillPath = join(root, 'SKILL.md')
const PROVIDER = 'embed-skill'
const SOURCE = 'bundled'
// Same rank the shipped filesystem provider gives a bundled directory. Project
// and user skills (ranks 100-500) win over this copy when both define "embed".
const RANK = 600
const NAME_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/

function parse(raw) {
  const m = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/u.exec(raw)
  if (!m) throw new Error(`embed-skill: ${skillPath} has no frontmatter`)
  const field = (key) => {
    const line = new RegExp(`^${key}:[ \\t]*(.+)$`, 'mu').exec(m[1])
    if (!line) return ''
    let value = line[1].trim()
    if (/^["']/.test(value)) value = value.slice(1, -1).replace(/\\"/g, '"')
    return value
  }
  const skillName = field('name')
  const description = field('description')
  if (!NAME_RE.test(skillName)) {
    throw new Error(`embed-skill: SKILL.md has an invalid name "${skillName}"`)
  }
  if (!description) throw new Error('embed-skill: SKILL.md has no description')
  return { skillName, description, content: raw.slice(m[0].length).trim() }
}

function definition(skillName, description, content) {
  return {
    name: skillName,
    description,
    invocation: { modelInvocable: true, userInvocable: true },
    source: SOURCE,
    provider: PROVIDER,
    resourceBase: { kind: 'directory', path: root.split('\\').join('/') },
    path: skillPath,
    content,
  }
}

export function apply(ctx) {
  const { skillName, description, content } = parse(readFileSync(skillPath, 'utf8'))
  const { content: _content, ...summary } = definition(skillName, description, content)
  const candidate = { ...summary, rank: RANK, locator: skillPath }
  ctx.skills.registerProvider(() => ({
    name: PROVIDER,
    list: () => Promise.resolve([candidate]),
    async get(selected, options) {
      const { rank: _rank, locator, ...rest } = selected
      const raw = await readFile(locator, { encoding: 'utf8', signal: options?.signal })
      return { ...rest, content: parse(raw).content }
    },
  }))
}
