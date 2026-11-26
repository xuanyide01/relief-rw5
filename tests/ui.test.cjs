const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');

function make(options = {}) {
  const map = new Map();
  const timers = new Map();
  let serial = 0;
  let time = 0;
  const plays = [];
  const stops = [];
  const waiting = [];
  const pendingReads = [];
  let audioActive = false;

  const box = {
    console: { log() {}, error() {} },
    graph: null,
    storage: {
      get(o) {
        if (options.deferSettings && o.key.endsWith('settings_v1')) {
          waiting.push(o);
          return;
        }
        o.success(map.get(o.key) ?? o.default);
      },
      set(o) {
        map.set(o.key, o.value);
        o.success?.();
      },
    },
    file: {
      readText(o) {
        const text = fs.readFileSync(path.join(root, 'src', o.uri), 'utf8');
        if (options.deferStoryRead && o.uri.startsWith('/common/story/')) {
          pendingReads.push({ o, text });
          return;
        }
        o.success({ text });
      },
    },
    prompt: { showToast() {} },
    audio: {
      stop() {
        if (audioActive) {
          audioActive = false;
          stops.push(this.src);
        }
        this.onstop?.();
      },
      play() {
        audioActive = true;
        plays.push(this.src);
        this.onplay?.();
      },
    },
    setTimeout(f, ms) {
      const id = ++serial;
      timers.set(id, { f, at: time + ms });
      return id;
    },
    clearTimeout(id) {
      timers.delete(id);
    },
    Date: {
      now() {
        return time;
      },
    },
  };
  Object.defineProperty(box.audio, 'volume', {
    set() {
      throw Error('Shared volume write forbidden');
    },
  });

  let code = fs.readFileSync(path.join(root, 'src/common/graph.js'), 'utf8').replace('export const graph=', 'globalThis.graph=');
  code += '\n' + fs.readFileSync(path.join(root, 'src/common/engine.js'), 'utf8').replace(/export \{[^}]+\};/, '');
  code += '\n' + fs.readFileSync(path.join(root, 'src/common/auto-reader.js'), 'utf8').replace(/export /g, '') + '\nglobalThis.__auto={autoSpeeds,autoWait};';
  code += '\n' + fs.readFileSync(path.join(root, 'src/common/title-music.js'), 'utf8').replace(/^import[^\n]+\n/gm, '').replace(/export /g, '');
  code += '\n' + fs.readFileSync(path.join(root, 'src/common/opening.js'), 'utf8').replace(/export /g, '');
  code += '\n' + fs.readFileSync(path.join(root, 'src/common/chunk-codec.js'), 'utf8').replace(/export /g, '');

  const uxScript = fs
    .readFileSync(path.join(root, 'src/pages/index/index.ux'), 'utf8')
    .match(/<script>([\s\S]*?)<\/script>/)[1]
    .replace(/^import[^\n]+\n/gm, '')
    .replace('export default', 'globalThis.page=');

  vm.runInNewContext(code + '\n' + uxScript, box);
  const p = box.page;
  Object.assign(p, JSON.parse(JSON.stringify(p.private)));
  p.$element = () => ({ scrollTo() {} });
  p.onInit();

  return {
    p,
    map,
    timers,
    plays,
    stops,
    pendingReads,
    graph: box.graph,
    auto: box.__auto,
    isAudioActive: () => audioActive,
    flushStoryRead() {
      const next = pendingReads.shift();
      if (!next) throw Error('No pending story read');
      next.o.success({ text: next.text });
    },
    replySettings(soundEnabled) {
      const o = waiting.shift();
      o.success(JSON.stringify({ soundEnabled }));
    },
    advance(ms) {
      const end = time + ms;
      let guard = 0;
      for (;;) {
        const list = [...timers.entries()].filter(([, t]) => t.at <= end).sort((a, b) => a[1].at - b[1].at);
        if (!list.length) break;
        const [id, t] = list[0];
        time = t.at;
        timers.delete(id);
        t.f();
        if (++guard > 200000) throw Error('Timer loop');
      }
      time = end;
    },
  };
}

test('title/sub audio state machine: 标题->二级保持播放, 开始->菜单->返回正文 BGM 轨道为空', () => {
  const m = make();
  assert.deepEqual(m.plays, ['/common/title-bgm.opus']);
  assert.equal(m.isAudioActive(), true);

  m.p.openExtra();
  assert.equal(m.p._music.getScreenState(), 'TITLE_SUB');
  assert.equal(m.plays.length, 1);

  m.p.openConfig();
  assert.equal(m.p._music.getScreenState(), 'TITLE_SUB');
  assert.equal(m.plays.length, 1);

  m.p.toTitle();
  assert.equal(m.p._music.getScreenState(), 'TITLE');
  assert.equal(m.plays.length, 1);

  // Start game -> GAME: BGM stops
  m.p.startNew();
  assert.equal(m.p.mode, 'play');
  assert.equal(m.p._music.getScreenState(), 'GAME');
  assert.equal(m.p._music.getCurrentTrack(), '');
  assert.equal(m.isAudioActive(), false);

  // In-game Menu & Slots: must stay silent (no title BGM leak!)
  m.p.showMenu();
  assert.equal(m.p.mode, 'menu');
  assert.equal(m.p._music.getScreenState(), 'GAME');
  assert.equal(m.p._music.getCurrentTrack(), '');
  assert.equal(m.isAudioActive(), false);

  m.p.saveGame();
  assert.equal(m.p.mode, 'slots');
  assert.equal(m.p._music.getScreenState(), 'GAME');
  assert.equal(m.isAudioActive(), false);
  m.p.closeSlots();

  m.p.resume();
  assert.equal(m.p.mode, 'play');
  assert.equal(m.p._music.getCurrentTrack(), '');
  assert.equal(m.isAudioActive(), false);

  // Return to title -> title BGM restarts
  m.p.toTitle();
  assert.equal(m.p._music.getScreenState(), 'TITLE');
  assert.equal(m.p._music.getCurrentTrack(), 'title');
  assert.equal(m.isAudioActive(), true);
  assert.equal(m.plays.length, 2);
  m.p.onDestroy();
});

test('30 save slots support save, overwrite confirm, and exact position restore', () => {
  const { p } = make();
  p.startNew();
  p.advance();
  const wanted = p.session.index;
  p.saveGame();
  p.selectSlot(29);
  assert.equal(p.mode, 'play');
  p.advance();
  p.loadGame();
  assert.equal(p._slotData.length, 30);
  p.selectSlot(29);
  assert.equal(p.session.index, wanted);
  p.saveGame();
  p.selectSlot(29);
  assert.equal(p.mode, 'overwrite');
  p.confirmOverwrite();
  assert.equal(p.storageBusy, false);
  p.onDestroy();
});

test('dual CG gallery covers all non-noise CGs with zero duplicates and instant tab switch', () => {
  const gal = JSON.parse(fs.readFileSync(path.join(root, 'converted/gallery.json'), 'utf8'));
  const raw = JSON.parse(fs.readFileSync(path.join(root, 'converted/gallery-raw.json'), 'utf8'));
  const imap = JSON.parse(fs.readFileSync(path.join(root, 'converted/image-map.json'), 'utf8'));

  const seenR18 = new Set();
  for (const t of raw.r18.tabs) {
    for (const g of t.groups) {
      for (const v of g.variants) {
        assert.equal(seenR18.has(v.assetKey), false, `Duplicate R18 key: ${v.assetKey}`);
        seenR18.add(v.assetKey);
      }
    }
  }
  const seenAll = new Set();
  for (const t of raw.allage.tabs) {
    for (const g of t.groups) {
      for (const v of g.variants) {
        assert.equal(seenAll.has(v.assetKey), false, `Duplicate AllAge key: ${v.assetKey}`);
        seenAll.add(v.assetKey);
      }
    }
  }
  const expectedR18Cgs = Object.entries(imap).filter(([k, v]) => v.kind === 'cg' && !k.includes('ノイズ')).map(([k]) => k);
  assert.deepEqual([...expectedR18Cgs.filter((k) => !seenR18.has(k))], []);
  assert.ok(seenR18.size > seenAll.size);
  assert.equal(gal.r18.tabs.length, 6);

  const { p } = make();
  p.openExtra();
  p.openGallery();
  assert.equal(p.cgMode, 'r18');
  assert.equal(p.galleryTab, 'hinako');

  p.selectGalleryTab('momo');
  assert.equal(p.galleryTab, 'momo');
  const r18Momo = p._gallery.length;
  p.toggleCgMode();
  assert.equal(p.adultMode, false);
  assert.equal(p.cgMode, 'allage');
  assert.ok(p._gallery.length < r18Momo);

  p.viewCg(0);
  assert.equal(p.mode, 'cg');
  assert.ok(p.cgSrc.startsWith('/common/images/'));
  p.onDestroy();
});

test('unified R18 toggle in config syncs adultMode and cgMode and persists', () => {
  const { p, map } = make();
  const ux = fs.readFileSync(path.join(root, 'src/pages/index/index.ux'), 'utf8');
  assert.equal(ux.includes('onclick="toggleCgMode">{{cgModeConfigLabel}}'), false);
  p.openConfig();
  assert.equal(p.adultMode, true);
  assert.equal(p.cgMode, 'r18');
  p.toggleAdultMode();
  assert.equal(p.adultMode, false);
  assert.equal(p.cgMode, 'allage');
  const saved = JSON.parse(map.get('relief_rw5_settings_v1'));
  assert.equal(saved.adultMode, false);
  assert.equal(saved.cgMode, 'allage');
  p.closeConfig();
  p.startNew();
  assert.equal(p.session.adultMode, false);
  p.onDestroy();
});

test('memories and movies are directly watchable without route clears and OP pauses/resumes safely', () => {
  const { p, timers, advance } = make();
  p.openExtra();
  p.openMemories();
  assert.ok(p.memoryRows.length > 0);
  assert.ok(p.memoryRows.every((x) => x.locked === false && !x.title.startsWith('未解锁 · ')));
  p.pickMemory(0);
  assert.equal(p.mode, 'play');
  assert.equal(p.session.node, 'hinako_1401H');

  p.toTitle();
  p.openExtra();
  p.openMovies();
  assert.equal(p.movieUnlockRows.length, 5);
  assert.ok(p.movieUnlockRows.every((x) => x.unlocked === true && x.label.includes('直接观看')));
  p.pickMovie(1);
  assert.equal(p.mode, 'play');
  assert.equal(p.session.node, 'hinako_17');

  p.toTitle();
  p.openExtra();
  p.openMovies();
  p.playExtraOpening();
  assert.equal(p.mode, 'op');
  advance(1000);
  assert.ok(p.openingSrc.startsWith('/common/opening/'));
  p.onHide();
  assert.equal(timers.size, 0);
  p.onShow();
  advance(500);
  p.finishOpening();
  assert.equal(p.mode, 'movies');
  p.onDestroy();
  assert.equal(timers.size, 0);
});

test('startup waits for stored sound settings even when progress arrives first', () => {
  for (const enabled of [false, true]) {
    const m = make({ deferSettings: true });
    assert.equal(m.plays.length, 0);
    m.p.onShow();
    assert.equal(m.plays.length, 0);
    m.replySettings(enabled);
    assert.equal(m.plays.length, enabled ? 1 : 0);
    m.p.onDestroy();
  }
});

test('title keeps 5 original PC-ordered buttons, chapter moved to extra, notebook rules adapt to scroll & font size', () => {
  const ux = fs.readFileSync(path.join(root, 'src/pages/index/index.ux'), 'utf8');
  const titleBtns = [...ux.matchAll(/src="\/common\/ui\/(bt-[a-z]+\.png)"/g)].map((m) => m[1]);
  assert.deepEqual(titleBtns, ['bt-start.png', 'bt-load.png', 'bt-system.png', 'bt-extra.png', 'bt-exit.png']);
  assert.equal(fs.existsSync(path.join(root, 'src/common/ui/bt-chapter.png')), false);
  assert.equal(ux.includes('请选择分支方向'), false);
  const prepUi = fs.readFileSync(path.join(root, 'tools/prepare-ui.py'), 'utf8');
  assert.equal(prepUi.includes('(48, 64)'), false);
  assert.equal(prepUi.includes('range(44, 250, 34)'), false);

  const { p } = make();
  p.openExtra();
  assert.equal(p.mode, 'extra');
  p.openDirectory();
  assert.equal(p.mode, 'directory');
  p.backDirectory();
  assert.equal(p.mode, 'extra');

  p.fullText = '这是一段足够长的测试剧情文本，用来验证笔记本对话框在长文本自动换行超过五行并滑动，以及切换大字号时每一行依然和横线严格对齐，不会有任何错位或者超出纸张边缘的问题。';
  p.displayText = p.fullText;
  p.fontSize = 24;
  p._layoutText = '';
  p.updateLines();
  assert.equal(p.lineHeight, 38);
  assert.ok(p.dialogueLines.length >= 5);
  assert.equal(p.dialogueHeight, p.dialogueLines.length * 38);

  p.toggleFont();
  assert.equal(p.fontSize, 28);
  assert.equal(p.lineHeight, 40);
  assert.ok(p.dialogueLines.length >= 6);
  assert.equal(p.dialogueHeight, p.dialogueLines.length * 40);

  p.fullText = '短句。';
  p.displayText = '短句。';
  p.updateLines();
  const firstId = p.dialogueLines[0].id;
  assert.equal(p.dialogueLines.length, 4);
  assert.equal(p.dialogueHeight, 4 * 40);

  p.fullText = '另一句。';
  p.displayText = '另一句。';
  p.updateLines();
  assert.notEqual(p.dialogueLines[0].id, firstId);
  p.onDestroy();
});

test('auto-play follows timing table, pause/resume rules, background chunk safety, and persistence', () => {
  const m = make();
  const { p, auto, graph, map, advance } = m;

  // 1. Speed labels & exact wait formula: base (2600/1500/800) + min(5000, max(0, len-60)*55)
  assert.deepEqual([...auto.autoSpeeds], ['慢速', '标准', '快速']);
  assert.equal(auto.autoWait(0, 0), 2600);
  assert.equal(auto.autoWait(0, 60), 2600);
  assert.equal(auto.autoWait(1, 0), 1500);
  assert.equal(auto.autoWait(1, 60), 1500);
  assert.equal(auto.autoWait(2, 0), 800);
  assert.equal(auto.autoWait(2, 60), 800);
  assert.equal(auto.autoWait(1, 70), 1500 + 550);
  assert.equal(auto.autoWait(0, 200), 2600 + 5000);
  assert.equal(auto.autoWait(2, 200), 800 + 5000);

  // 2. Default autoEnabled is false; manual instant mode stays untouched after stopping auto-play
  assert.equal(p.autoEnabled, false);
  assert.equal(p.autoSpeed, 1);
  assert.equal(p.textSpeed, 0);
  p.startNew();
  assert.equal(p.mode, 'play');
  const n0 = p.session.node;
  const i0 = p.session.index;

  // Open menu -> toggleAuto -> resume: auto-play types at 30 ms/char and arms 1500 ms wait
  p.showMenu();
  p.toggleAuto();
  assert.equal(p.autoEnabled, true);
  assert.equal(p.autoLabel, '自动播放：开启');
  p.resume();
  assert.equal(p.mode, 'play');

  // Advancing manually while typing completes current line and restarts wait without skipping
  p.advance();
  assert.equal(p.session.index, i0 + 1); // Wait, typing finished so advancing loaded next line which starts typing at 30ms/char!
  const line1Len = p.fullText.length;
  assert.ok(line1Len > 1);
  assert.ok(p.timer !== null);
  assert.ok(p.displayText.length < line1Len);
  const idxTyping = p.session.index;
  p.advance();
  assert.equal(p.session.index, idxTyping);
  assert.equal(p.displayText, p.fullText);

  // Should NOT advance before wait expires, and SHOULD advance once 1500ms (+extra) elapses
  const wait1 = auto.autoWait(1, line1Len);
  advance(wait1 - 50);
  assert.equal(p.session.index, idxTyping);
  advance(60);
  assert.equal(p.session.index, idxTyping + 1);

  // Let it finish typing & measure wait after completion
  advance((p.fullText.length + 2) * 30);
  assert.equal(p.displayText, p.fullText);

  // 3. Slots / background / touch drag / inertia scroll pause & re-arm
  const idxHold = p.session.index;
  p.openSlots('save');
  assert.equal(p.mode, 'slots');
  advance(5000);
  p.closeSlots();
  assert.equal(p.mode, 'play');
  assert.equal(p.session.index, idxHold);

  p.onHide();
  advance(5000);
  assert.equal(p.session.index, idxHold);
  p.onShow();
  advance(auto.autoWait(1, p.fullText.length) - 50);
  assert.equal(p.session.index, idxHold);

  p.dialogueTouchStart({ touches: [{ clientX: 100, clientY: 200 }] });
  advance(5000);
  assert.equal(p.session.index, idxHold);
  p.dialogueTouchEnd();
  // Scroll inertia resets wait timer
  advance(500);
  p.dialogueScrolled();
  advance(auto.autoWait(1, p.fullText.length) - 100);
  assert.equal(p.session.index, idxHold);
  advance(120);
  assert.equal(p.session.index, idxHold + 1);

  // 4. goBack() turns off auto-play
  p.goBack();
  assert.equal(p.autoEnabled, false);
  advance(5000);
  assert.equal(p.session.index, idxHold);
  assert.equal(p.textSpeed, 0); // Manual instant display preserved!

  // 5. Choices pause auto-play and do not auto-select; picking resumes
  const choiceNode = Object.keys(graph.nodes).find((k) => graph.nodes[k].choices && graph.nodes[k].choices.length > 0 && k !== '7_0');
  assert.ok(choiceNode);
  p.autoEnabled = true;
  p.session.node = choiceNode;
  p.session.index = graph.nodes[choiceNode].count;
  p.renderFrame();
  assert.equal(p.mode, 'choice');
  advance(10000);
  assert.equal(p.mode, 'choice');
  p.pick(0);
  assert.equal(p.mode, 'play');
  assert.equal(p.autoEnabled, true);

  // 6. Ending, fail(), and toTitle() cancel auto-play
  const endNode = Object.keys(graph.nodes).find((k) => (graph.nodes[k].next || []).some((n) => n.to === '@end'));
  assert.ok(endNode);
  p.session.node = endNode;
  p.session.index = graph.nodes[endNode].count;
  p.renderFrame();
  assert.equal(p.mode, 'end');
  assert.equal(p.autoEnabled, false);

  p.startNew();
  p.autoEnabled = true;
  p.fail('simulated error');
  assert.equal(p.mode, 'error');
  assert.equal(p.autoEnabled, false);

  p.toTitle();
  p.startNew();
  p.autoEnabled = true;
  p.toTitle();
  assert.equal(p.mode, 'title');
  assert.equal(p.autoEnabled, false);

  // 7. Persistence: saves autoSpeed only, never autoEnabled
  p.cycleAutoSpeed();
  assert.equal(p.autoSpeed, 2);
  assert.equal(p.autoSpeedLabel, '自动速度：快速');
  const savedSettings = JSON.parse(map.get('relief_rw5_settings_v1'));
  assert.equal(savedSettings.autoSpeed, 2);
  assert.equal('autoEnabled' in savedSettings, false);

  p.startNew();
  p.autoEnabled = true;
  p.saveGame();
  p.selectSlot(0);
  const slotSaved = JSON.parse(map.get('relief_rw5_slot_v1_1'));
  assert.equal('autoEnabled' in slotSaved, false);
  assert.equal('autoEnabled' in slotSaved.state, false);
  p.onDestroy();

  // 8. Background & canceled chunk load safety
  const asyncHarness = make({ deferStoryRead: true });
  asyncHarness.map.set('relief_rw5_settings_v1', map.get('relief_rw5_settings_v1'));
  const p2 = asyncHarness.p;
  p2.onDestroy();
  p2.onInit();
  assert.equal(p2.autoSpeed, 2);
  assert.equal(p2.autoEnabled, false);

  // Background during chunk load must not drop first line of chapter
  p2.startNew();
  p2.autoEnabled = true;
  p2.onHide();
  asyncHarness.flushStoryRead();
  assert.equal(p2.session.index, 0);
  asyncHarness.advance(10000);
  assert.equal(p2.session.index, 0);
  p2.onShow();
  assert.equal(p2.session.index, 0);

  // Canceled chunk load after toTitle() must not reopen play
  p2.toTitle();
  p2.startNew();
  assert.equal(asyncHarness.pendingReads.length, 1);
  p2.toTitle();
  asyncHarness.flushStoryRead();
  assert.equal(p2.mode, 'title');
  assert.equal(p2.autoEnabled, false);
  p2.onDestroy();
});
