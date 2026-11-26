const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');

function makeAudioHarness() {
  let time = 0;
  let id = 0;
  const plays = [];
  const stops = [];
  const timers = new Map();
  let active = false;

  const audio = {
    play() {
      active = true;
      plays.push(this.src);
      this.onplay?.();
    },
    stop() {
      if (active) {
        active = false;
        stops.push(this.src);
      }
      this.onstop?.();
    },
  };
  Object.defineProperty(audio, 'volume', {
    set() {
      throw Error('Shared system volume must never be written');
    },
  });

  const ctx = {
    console: { log() {}, error() {} },
    setTimeout(fn, ms) {
      const n = ++id;
      timers.set(n, { fn, at: time + ms });
      return n;
    },
    clearTimeout(n) {
      timers.delete(n);
    },
  };
  const code = fs
    .readFileSync(path.join(root, 'src/common/title-music.js'), 'utf8')
    .replace(/export /g, '') + '\nglobalThis.api = { makeTitleMusic, SCREEN_STATE, TRACKS };';
  vm.runInNewContext(code, ctx);
  const player = ctx.api.makeTitleMusic(audio);

  return {
    player,
    audio,
    plays,
    stops,
    timers,
    isActive: () => active,
    SCREEN_STATE: ctx.api.SCREEN_STATE,
    tick(ms) {
      const end = time + ms;
      for (let n = 0; n < 10000; n++) {
        const next = [...timers].filter((x) => x[1].at <= end).sort((a, b) => a[1].at - b[1].at)[0];
        if (!next) {
          time = end;
          return;
        }
        timers.delete(next[0]);
        time = next[1].at;
        next[1].fn();
      }
      throw Error('Timer loop');
    },
  };
}

test('TITLE -> TITLE_SUB keeps title BGM playing without restarting or duplicating', () => {
  const m = makeAudioHarness();
  m.player.setScreenState(m.SCREEN_STATE.TITLE, true);
  assert.deepEqual(m.plays, ['/common/title-bgm.opus']);
  assert.equal(m.player.getCurrentTrack(), 'title');
  assert.equal(m.isActive(), true);

  // Entering title sub-screens (Extra, Gallery, Config, Directory) must not restart or double-play
  m.player.setScreenState(m.SCREEN_STATE.TITLE_SUB, true);
  m.player.setScreenState(m.SCREEN_STATE.TITLE, true);
  assert.equal(m.plays.length, 1);
  assert.equal(m.player.getCurrentTrack(), 'title');
  m.player.destroy();
  assert.equal(m.timers.size, 0);
});

test('标题 -> 开始 -> 游戏内打开菜单 -> 返回正文：GAME 内 BGM 轨道必须为空', () => {
  const m = makeAudioHarness();
  // 1. 标题界面：起播标题曲
  m.player.setScreenState(m.SCREEN_STATE.TITLE, true);
  assert.equal(m.player.getCurrentTrack(), 'title');
  assert.equal(m.isActive(), true);

  // 2. 点击开始游戏进入 GAME：淡出/停止，轨道为空
  m.player.setScreenState(m.SCREEN_STATE.GAME, true);
  assert.equal(m.player.getCurrentTrack(), '');
  assert.equal(m.isActive(), false);

  // 3. 游戏内打开菜单 / 存档 / 设置：即使 soundEnabled=true，GAME 状态不得触发标题曲
  m.player.setScreenState(m.SCREEN_STATE.GAME, true);
  assert.equal(m.player.getCurrentTrack(), '');
  assert.equal(m.isActive(), false);
  assert.equal(m.plays.length, 1);

  // 4. 返回正文：依然为空
  m.player.setScreenState(m.SCREEN_STATE.GAME, true);
  assert.equal(m.player.getCurrentTrack(), '');
  assert.equal(m.isActive(), false);

  // 5. 返回标题：重新起播标题曲
  m.player.setScreenState(m.SCREEN_STATE.TITLE, true);
  assert.equal(m.player.getCurrentTrack(), 'title');
  assert.equal(m.isActive(), true);
  assert.equal(m.plays.length, 2);
  m.player.destroy();
});

test('OP playback stops title BGM cleanly and restores title BGM after cooldown', () => {
  const m = makeAudioHarness();
  m.player.setScreenState(m.SCREEN_STATE.TITLE_SUB, true);
  assert.equal(m.plays.length, 1);

  m.player.playOpening(500);
  assert.equal(m.plays.at(-1), '/common/opening-bgm.opus');
  assert.equal(m.audio.currentTime, 0.5);
  assert.equal(m.player.getCurrentTrack(), 'opening');

  m.player.stop();
  m.player.setScreenState(m.SCREEN_STATE.TITLE_SUB, true);
  m.tick(400);
  assert.equal(m.plays.at(-1), '/common/title-bgm.opus');
  assert.equal(m.player.getCurrentTrack(), 'title');
  m.player.destroy();
});
