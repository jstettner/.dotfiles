import assert from 'node:assert/strict';
import { readFileSync, existsSync, readdirSync } from 'node:fs';
import { homedir } from 'node:os';
import { resolve, join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { execFileSync } from 'node:child_process';

const install = join(homedir(), '.pi/agent/install');
const versionFile = join(install, 'current-version');
const modules = existsSync(versionFile)
  ? join(install, 'releases', readFileSync(versionFile, 'utf8').trim(), 'node_modules')
  : execFileSync('npm', ['root', '-g'], { encoding: 'utf8' }).trim();
const loader = join(modules, '@earendil-works/pi-coding-agent/dist/core/skills.js');
const { loadSkills } = await import(pathToFileURL(loader));

const root = join(homedir(), '.pi/agent/skills');
const expected = [
  'create-tech-design', 'iterate-tech-design', 'init-task', 'show-me', 'ci-commit', 'describe-pr', 'setup-worktree',
  'create-research-questions', 'create-research', 'create-design-discussion',
  'create-prd', 'create-tdd', 'create-structure-outline', 'create-plan',
  'implement-plan', 'implement-outline', 'iterate-research-questions',
  'iterate-research', 'iterate-design-discussion', 'iterate-prd',
  'iterate-tdd', 'iterate-structure-outline', 'iterate-plan', 'iterate-implementation',
].sort();
const loaded = loadSkills({
  cwd: homedir(), agentDir: join(homedir(), '.pi/agent'), includeDefaults: true,
  skillPaths: [],
});
assert.deepEqual(loaded.diagnostics, [], 'Pi skill loader diagnostics');
assert.deepEqual(loaded.skills.filter(s => s.filePath.startsWith(root + '/')).map(s => s.name).sort(), expected);
let references = 0;
let commands = 0;
for (const name of expected) {
  const vendor = existsSync(join(root, 'humanlayer', name));
  const base = vendor ? join(root, 'humanlayer', name) : join(root, name);
  const skill = loaded.skills.find(s => s.name === name);
  assert.equal(skill.filePath, join(base, 'SKILL.md'));
  assert.equal(skill.disableModelInvocation, true);
  // The vendored workflows and show-me have no per-skill LICENSE file.
  if (!vendor && name !== 'show-me') assert(existsSync(join(base, 'LICENSE')));
  const refs = join(base, 'references');
  const files = [skill.filePath];
  if (existsSync(refs)) {
    files.push(...readdirSync(refs).filter(f => f.endsWith('.md')).map(f => join(refs, f)));
  }
  for (const file of files) {
    const raw = readFileSync(file, 'utf8');
    // Vendored instructions use Pi’s runtime path placeholder.
    const text = vendor ? raw.replaceAll('{SKILLBASE}', base) : raw;
    assert(!/\.humanlayer|\/rpi:|\{SKILLBASE\}|task-artifact|Agent\(|subagent_type|TodoWrite|workspace\.json|additionalContext/.test(text), file);
    for (const match of text.matchAll(/\/skill:([a-z][a-z0-9-]*)/g)) {
      assert(expected.includes(match[1]), `${file}: unknown command ${match[0]}`);
      commands++;
    }
    // Skill instructions have resolvable reference links; artifact templates intentionally
    // contain example links to files that will be produced during actual task execution.
    if (file.endsWith('/SKILL.md')) {
      for (const match of text.matchAll(/\]\(([^)]+)\)/g)) {
        const path = match[1];
        if (/^(?:https?|file):/.test(path)) continue;
        assert(existsSync(resolve(base, path)), `${file}: broken reference ${path}`);
        references++;
      }
    }
  }
}
const settings = JSON.parse(readFileSync(join(homedir(), '.pi/agent/settings.json'), 'utf8'));
assert.notEqual(settings.enableSkillCommands, false, 'Native skill commands are disabled');
const projectDiscovery = loadSkills({
  cwd: process.cwd(), agentDir: join(homedir(), '.pi/agent'), includeDefaults: true,
  skillPaths: [join(homedir(), '.agents/skills'), join(process.cwd(), '.agents/skills')]
    .filter(existsSync),
});
for (const name of expected) {
  assert.equal(projectDiscovery.skills.find(s => s.name === name)?.filePath, loaded.skills.find(s => s.name === name).filePath);
}
console.log(JSON.stringify({ skillCount: expected.length, diagnostics: loaded.diagnostics,
  projectDiagnostics: projectDiscovery.diagnostics,
  referenceLinksChecked: references, commandReferencesChecked: commands,
  commands: expected.map(name => `/skill:${name}`) }, null, 2));
