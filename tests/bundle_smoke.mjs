// Bundle smoke: load the DSH plugin from a directory with a fake ctx and replay
// the skill registry's candidate/definition validation rules (mirrors
// @deepseek-ai/dsh-skill 0.3.0-rc.2). Used by scripts/pack_smoke.py against the
// npm-packed tarball; also runnable on the checkout:
//   node tests/bundle_smoke.mjs            # tests the repository root
//   node tests/bundle_smoke.mjs <root>     # tests an extracted package dir
import { existsSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const arg = process.argv[2]
const root = arg
  ? resolve(arg)
  : resolve(dirname(fileURLToPath(import.meta.url)), '..')
const SKILL_NAME = /^[a-z0-9]+(?:-[a-z0-9]+)*$/
const fail = (m) => { throw new Error(m) }

try {
  const mod = await import(pathToFileURL(join(root, 'dsh', 'index.js')).href)
  if (mod.name !== 'embed-skill') fail('export name mismatch: ' + mod.name)
  if (JSON.stringify(mod.inject) !== '["skills"]') fail('inject mismatch')
  if (typeof mod.apply !== 'function') fail('apply is not exported as a function')

  // The registry calls the factory with a control object; the plugin ignores it.
  let provider = null
  const ctx = {
    skills: {
      registerProvider(create) {
        provider = create({ signal: new AbortController().signal, invalidate() {} })
        return () => {}
      },
    },
  }
  mod.apply(ctx)
  if (!provider) fail('ctx.skills.registerProvider was not called')
  if (provider.name !== 'embed-skill') fail('provider name ' + provider.name)

  const list = await provider.list()
  if (!Array.isArray(list) || list.length !== 1) fail('list() must return exactly one candidate')
  const c = list[0]
  const inv = (p, s) => {
    if (typeof p !== 'object' || p === null || Array.isArray(p)) fail(s + ': non-object invocation')
    if (typeof p.modelInvocable !== 'boolean' || typeof p.userInvocable !== 'boolean') fail(s + ': non-boolean policy')
  }
  // validateCandidate rules
  if (typeof c.name !== 'string' || !SKILL_NAME.test(c.name)) fail('invalid skill name ' + c.name)
  if (typeof c.description !== 'string' || !c.description) fail('candidate description')
  inv(c.invocation, 'candidate')
  if (c.whenToUse !== undefined && typeof c.whenToUse !== 'string') fail('whenToUse')
  if (typeof c.source !== 'string') fail('source')
  if (typeof c.rank !== 'number' || !Number.isFinite(c.rank)) fail('rank')
  if (typeof c.provider !== 'string' || c.provider !== provider.name) fail('provider ownership')
  if (c.path !== undefined && typeof c.path !== 'string') fail('path')

  const def = await provider.get(c, { signal: undefined })
  // validateDefinition rules + name match
  if (def.name !== c.name) fail('loaded name differs from candidate')
  if (typeof def.description !== 'string' || !def.description) fail('definition description')
  inv(def.invocation, 'definition')
  if (typeof def.source !== 'string' || typeof def.provider !== 'string') fail('definition source/provider')
  if (typeof def.content !== 'string' || def.content.length < 500) fail('definition content (missing SKILL.md body)')
  if (def.content.startsWith('---')) fail('definition content still carries frontmatter')

  // Resource base must be the package root and hold every file the skill needs.
  if (def.resourceBase?.kind !== 'directory') fail('resourceBase kind')
  const base = def.resourceBase.path
  if (resolve(base) !== root) fail(`resourceBase (${base}) is not the package root (${root})`)
  for (const rel of [
    'SKILL.md', 'references/index.md', 'references/known-pitfalls.md',
    'scripts/validate_generated.py', 'scripts/detect_mcu_project.py',
    'templates/main.c', 'examples/blink_uart_demo/main.c', 'tests/evals.json',
    'assets/spl-project-template.md', 'locale/en.json', 'locale/zh.json',
  ]) {
    if (!existsSync(join(base, rel))) fail('resource missing under resourceBase: ' + rel)
  }
  // Every relative link inside SKILL.md must exist under the package root.
  const raw = readFileSync(join(base, 'SKILL.md'), 'utf8')
  const links = [...new Set(
    [...raw.matchAll(/\]\(([^)#\s]+)(?:#[^)]*)?\)/g)]
      .map((m) => m[1])
      .filter((t) => !/^(?:[a-z]+:|#|\/)/.test(t)),
  )]
  const missing = links.filter((l) => !existsSync(join(base, l)))
  if (missing.length) fail('SKILL.md links missing on disk: ' + missing.join(', '))

  const localeOk = ['en', 'zh'].every((l) => {
    const m = JSON.parse(readFileSync(join(root, 'locale', l + '.json'), 'utf8')).meta
    return typeof m?.title === 'string' && m.title.trim() && typeof m?.description === 'string' && m.description.trim()
  })
  if (!localeOk) fail('locale meta title/description empty')

  console.log('BUNDLE SMOKE OK ' + JSON.stringify({
    name: c.name, provider: c.provider, source: c.source, rank: c.rank,
    contentLines: def.content.split('\n').length, links: links.length,
  }))
} catch (err) {
  console.error('BUNDLE SMOKE FAIL: ' + (err && err.message ? err.message : String(err)))
  process.exit(1)
}
