const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');

function loadEngine() {
  const ctx = {};
  const graphCode = fs
    .readFileSync(path.join(root, 'src/common/graph.js'), 'utf8')
    .replace('export const graph=', 'globalThis.graph=');
  const engineCode = fs
    .readFileSync(path.join(root, 'src/common/engine.js'), 'utf8')
    .replace(/export \{[^}]+\};/, 'globalThis.engine = { create, checkpoint, restore, locate, advance, choose, skipChapter, previous, flags, matches };');
  vm.runInNewContext(graphCode + '\n' + engineCode, ctx);
  return { graph: ctx.graph, engine: ctx.engine };
}

test('graph loads with 115 nodes, 10 adult nodes, and 4 complete route endings', () => {
  const { graph } = loadEngine();
  assert.equal(Object.keys(graph.nodes).length, 115);
  assert.equal(Object.values(graph.nodes).filter((n) => n.adult).length, 10);
  const completes = new Set(Object.values(graph.nodes).flatMap((n) => n.complete || []));
  assert.deepEqual([...completes].sort(), ['ai', 'hinako', 'momo', 'ruka']);
});

test('2_6 true-route choice is gated by clearing hinako, ruka, and momo', () => {
  const { graph, engine } = loadEngine();
  const s1 = engine.create(graph, {}, true);
  s1.node = '2_6';
  s1.index = graph.nodes['2_6'].count;
  const locked = engine.locate(graph, s1);
  assert.equal(locked.type, 'choice');
  assert.equal(locked.items.length, 3);

  const s2 = engine.create(graph, { hinako: true, ruka: true, momo: true }, true);
  s2.node = '2_6';
  s2.index = graph.nodes['2_6'].count;
  const unlocked = engine.locate(graph, s2);
  assert.equal(unlocked.type, 'choice');
  assert.equal(unlocked.items.length, 4);
  assert.equal(unlocked.items[3].text, '无法局限于一个方面');
});

test('adultMode toggle ON enters all 5 main H scenes, OFF skips all 5 H scenes', () => {
  const { graph, engine } = loadEngine();
  const pairs = [
    ['momo_13', 'momo_1301H', 'momo_1302'],
    ['3_6', '3_6H', '3_7'],
    ['6_2', '6_2H', '4_3'],
    ['hinako_14', 'hinako_1401H', 'hinako_15'],
    ['ruka_7', 'ruka_801H', 'ruka_9'],
  ];
  for (const [pre, hNode, post] of pairs) {
    const onState = engine.create(graph, {}, true);
    onState.node = pre;
    onState.index = graph.nodes[pre].count;
    const locOn = engine.locate(graph, onState);
    assert.equal(locOn.chapter, hNode);
    assert.equal(locOn.adult, true);

    const offState = engine.create(graph, {}, false);
    offState.node = pre;
    offState.index = graph.nodes[pre].count;
    const locOff = engine.locate(graph, offState);
    assert.equal(locOff.chapter, post);
    assert.equal(locOff.adult, false);
  }
});

test('checkpoint, restore, skipChapter, and previous work cleanly across branches', () => {
  const { graph, engine } = loadEngine();
  const s = engine.create(graph, {}, true);
  engine.advance(graph, s);
  engine.advance(graph, s);
  const snap = engine.checkpoint(s);
  const restored = engine.restore(graph, snap);
  assert.equal(restored.node, s.node);
  assert.equal(restored.index, s.index);

  const beforeBack = s.index;
  engine.previous(graph, s);
  assert.equal(s.index, beforeBack - 1);

  const nextLoc = engine.skipChapter(graph, s);
  assert.notEqual(nextLoc.chapter, '1_0');
});
