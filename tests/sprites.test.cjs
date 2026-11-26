const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');

function loadSpriteMachine() {
  const ctx = {};
  const code = fs
    .readFileSync(path.join(root, 'src/common/sprite-machine.js'), 'utf8')
    .replace(/export /g, '') + '\nglobalThis.createSpriteMachine = createSpriteMachine;';
  vm.runInNewContext(code, ctx);
  return ctx.createSpriteMachine;
}

function parseAttrs(str) {
  const attrs = {};
  const re = /(\w+)\s*=\s*(?:"([^"]*)"|'([^']*)'|(\S+))/g;
  let m;
  while ((m = re.exec(str))) {
    attrs[m[1].toLowerCase()] = m[2] ?? m[3] ?? m[4];
  }
  return attrs;
}

function parseKsSpriteCommands(ksRel) {
  const full = path.join(root, 'probe/extracted/data/scenario/script', ksRel);
  const text = fs.readFileSync(full).toString('utf16le').replace(/^\ufeff/, '');
  const cmds = [];
  for (const raw of text.split(/\r?\n/)) {
    const s = raw.trim();
    if (!s || s.startsWith(';')) continue;
    if (s.startsWith('@')) {
      const [tag, rest = ''] = s.slice(1).split(/\s+(.+)/);
      const t = tag.toLowerCase();
      if (['chara', 'charaout', 'noch', 'drive_mode_in', 'drive_mode_out', 'blackout', 'all_layer_out', 'all_out', 'freeimage'].includes(t)) {
        cmds.push(Object.assign({ tag: t }, parseAttrs(rest)));
      }
    }
    const bracketRe = /\[([^\[\]]+)\]/g;
    let m;
    while ((m = bracketRe.exec(raw))) {
      const inner = m[1].trim();
      const [tag, rest = ''] = inner.split(/\s+(.+)/);
      const t = tag.toLowerCase();
      if (['chara', 'charaout', 'noch', 'drive_mode_in', 'drive_mode_out', 'blackout', 'all_layer_out', 'all_out', 'freeimage'].includes(t)) {
        cmds.push(Object.assign({ tag: t }, parseAttrs(rest)));
      }
    }
  }
  return cmds;
}

test('instruction-stream replay on real .ks scripts maintains <=1 instance per slot at every step', () => {
  const createSpriteMachine = loadSpriteMachine();
  const scripts = ['1_1.ks', '1_2.ks', '2_3.ks', 'もも/momo_1301H.ks', 'もも/momo_1302.ks'];
  let totalCmds = 0;

  for (const rel of scripts) {
    const machine = createSpriteMachine();
    const cmds = parseKsSpriteCommands(rel);
    assert.ok(cmds.length > 0, `Expected sprite commands in ${rel}`);
    for (const cmd of cmds) {
      totalCmds++;
      const active = machine.apply(cmd);
      const slots = active.map((x) => x.slot);
      assert.equal(new Set(slots).size, slots.length, `Duplicate slot in ${rel}: ${JSON.stringify(slots)}`);
      assert.ok(active.length <= 4, `Unexpected active slot count in ${rel}`);
    }
  }
  assert.ok(totalCmds >= 300, `Expected >= 300 replayed commands, got ${totalCmds}`);
});

test('idempotent slot updates, unhidden reshow, mutual-exclusive cl/cr vs c/l/r, and chapter cleanup', () => {
  const createSpriteMachine = loadSpriteMachine();
  const m = createSpriteMachine();

  // Repeated show on same slot updates without adding duplicate
  m.apply({ tag: 'chara', pos: 'c', base: '日向子/日向子01', body: '制服', eye: '通常' });
  m.apply({ tag: 'chara', pos: 'c', base: '日向子/日向子01', body: '制服', eye: '笑い' });
  let list = m.list();
  assert.equal(list.length, 1);
  assert.equal(list[0].slot, '1');
  assert.ok(list[0].asset.includes('笑い'));

  // cl/cr clears c/l/r
  m.apply({ tag: 'chara', pos: 'cl', base: '司/司01', body: '制服' });
  m.apply({ tag: 'chara', pos: 'cr', base: '日向子/日向子01', body: '制服' });
  list = m.list();
  assert.deepEqual([...list.map((x) => x.slot)], ['4', '5']);

  // c clears cl/cr
  m.apply({ tag: 'chara', pos: 'c', base: 'もも/もも01', body: '制服' });
  list = m.list();
  assert.deepEqual([...list.map((x) => x.slot)], ['1']);

  // Chapter-jump cleanup leaves 0 sprites
  m.apply({ tag: 'reset' });
  assert.equal(m.list().length, 0);
});

test('decodeChunk keys each sprite instance by slot + visual state to prevent stale XVM reuse', () => {
  const ctx = {};
  const codec = fs.readFileSync(path.join(root, 'src/common/chunk-codec.js'), 'utf8').replace(/export /g, '') + '\nglobalThis.decodeChunk = decodeChunk;';
  vm.runInNewContext(codec, ctx);
  const frames = ctx.decodeChunk([
    { s: '日向子', t: 'a', b: '/common/images/bg/00/00.jpg', p: [['/common/images/fg/a.png', 100, 200, 10, 0, '1', 1, '/common/faces/00.png', 40, 40, 20, 20, 256, 256, -10, -20]] },
    { s: '日向子', t: 'b', p: [['/common/images/fg/a.png', 100, 200, 10, 0, '1', 1, '/common/faces/00.png', 40, 40, 20, 20, 256, 256, -50, -20]] },
    { s: '日向子', t: 'c' },
  ]);
  assert.notEqual(frames[0].art.sprites[0].id, frames[1].art.sprites[0].id);
  assert.equal(frames[1].art.sprites[0].id, frames[2].art.sprites[0].id);
});
