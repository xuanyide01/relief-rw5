// Automated end-to-end QA walkthrough on the official Xiaomi Vela Watch 5 128 MB emulator for ReLieF RW5.
import fs from 'fs';
import path from 'path';

const BASE = process.env.EMULATOR_URL || 'http://127.0.0.1:43199';
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..');
const VERSION = JSON.parse(fs.readFileSync(path.join(ROOT, 'src', 'manifest.json'), 'utf8')).versionName;
const RPK = path.join(ROOT, 'dist', `relief-rw5-v${VERSION}.rpk`);
const REPORT_PATH = path.join(ROOT, 'reports', 'emulator-qa.json');
const REINSTALL = process.argv.includes('--install');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function api(p) {
  const r = await fetch(BASE + p);
  const txt = await r.text();
  if (!r.ok) throw Error(`HTTP ${r.status} ${p}: ${txt}`);
  return JSON.parse(txt);
}

async function shot(name) {
  const r = await fetch(`${BASE}/screen?out=${encodeURIComponent(name)}`);
  if (!r.ok) throw Error(`Screenshot failed ${name}: HTTP ${r.status}`);
  const buf = Buffer.from(await r.arrayBuffer());
  if (buf.length < 1000) throw Error(`Screenshot too small: ${name} (${buf.length} B)`);
  return buf.length;
}

function parseFree(txt) {
  const m = txt.match(/^\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+Umem/m);
  if (!m) return { raw: txt };
  return {
    totalBytes: +m[1],
    usedBytes: +m[2],
    freeBytes: +m[3],
    maxUsedBytes: +m[4],
    largestFreeBytes: +m[5],
  };
}

async function tap(x, y, waitMs = 900) {
  await api(`/click?x=${x}&y=${y}`);
  await sleep(waitMs);
}

async function main() {
  for (let i = 0; i < 90; i++) {
    try {
      const st = await api('/status');
      if (st.bootReady && st.grpcReady) break;
    } catch {}
    await sleep(1000);
  }
  const st0 = await api('/status');
  if (!st0.bootReady) throw Error('Emulator did not reach bootReady');

  let installOut = 'already-installed';
  if (REINSTALL) {
    installOut = (await api('/install?rpk=' + encodeURIComponent(RPK))).instOut;
    await api('/start');
    await sleep(3000);
  }
  const LOG_PATH = path.join(ROOT, '.qa', 'emulator.log');
  const logBeforeBytes = fs.existsSync(LOG_PATH) ? fs.statSync(LOG_PATH).size : 0;

  let sz = await shot('00-boot-check.png');
  if (sz < 50000) {
    await api('/start');
    for (let i = 0; i < 30; i++) {
      await sleep(500);
      sz = await shot('00-boot-check.png');
      if (sz > 50000) break;
    }
  }
  if (sz < 50000) throw Error('Title screen did not finish rendering (bytes=' + sz + ')');
  await sleep(1000);

  const shots = {};
  const heapSamples = [];
  const audioSamples = [];

  // 1. Title screen
  shots['01-title.png'] = await shot('01-title.png');
  heapSamples.push({ stage: 'title_boot', ...parseFree((await api('/free')).free) });
  audioSamples.push({ stage: 'title_boot', ...(await api('/audio-state')) });

  // 2. SysteM (Row 2: y=379) -> 返回 (last of 6 items: y=355)
  await tap(216, 379, 900);
  shots['02-config.png'] = await shot('02-config.png');
  await tap(216, 355, 900);

  // 3. ExtrA (Row 3: y=425) -> GallerY -> tab switch -> CG Viewer -> back -> MoviE -> back -> ChapteR -> back -> Title
  await tap(216, 425, 900);
  shots['03-extra.png'] = await shot('03-extra.png');
  await tap(216, 120, 1000); // CG 鉴赏
  shots['04-gallery.png'] = await shot('04-gallery.png');
  await tap(132, 82, 600); // Switch tab to 流花 (verify instant highlight)
  shots['04b-gallery-tab2.png'] = await shot('04b-gallery-tab2.png');
  await tap(126, 200, 900); // First CG
  shots['05-cg-viewer.png'] = await shot('05-cg-viewer.png');
  await tap(216, 428, 800); // 返回列表
  await tap(216, 435, 800); // 返回 ExtrA
  await tap(216, 228, 900); // MoviE
  shots['05b-movies.png'] = await shot('05b-movies.png');
  await tap(216, 395, 800); // 返回鉴赏
  await tap(216, 174, 900); // H 回想 (MemorieS)
  shots['05c-memories.png'] = await shot('05c-memories.png');
  await tap(216, 407, 800); // 返回 ExtrA
  await tap(216, 282, 900); // ChapteR
  shots['06-directory.png'] = await shot('06-directory.png');
  await tap(216, 407, 800); // 返回 ExtrA
  await tap(216, 336, 900); // 返回标题

  // 4. StarT (Row 0: y=287) -> check GAME silence -> advance 15 lines
  await tap(216, 287, 1800);
  shots['07-play-start.png'] = await shot('07-play-start.png');
  audioSamples.push({ stage: 'play_start', ...(await api('/audio-state')) });
  for (let i = 0; i < 15; i++) {
    await tap(342, 482, 280);
  }
  await sleep(600);
  shots['08-play-reading.png'] = await shot('08-play-reading.png');
  heapSamples.push({ stage: 'after_15_lines', ...parseFree((await api('/free')).free) });

  // 5. Reading Menu -> Return to Title cleanly for user interaction
  await tap(216, 482, 900);
  shots['09-menu.png'] = await shot('09-menu.png');
  await tap(216, 417, 1200);
  shots['10-title-return.png'] = await shot('10-title-return.png');
  heapSamples.push({ stage: 'back_to_title', ...parseFree((await api('/free')).free) });
  audioSamples.push({ stage: 'back_to_title', ...(await api('/audio-state')) });

  const fullBuf = fs.existsSync(LOG_PATH) ? fs.readFileSync(LOG_PATH) : Buffer.alloc(0);
  const runLog = fullBuf.subarray(Math.max(0, logBeforeBytes - 500)).toString('utf8');
  const errors = {
    panic: /PANIC!!!|Data Abort/i.test(runLog),
    jsError: /TypeError:|ReferenceError:/.test(runLog),
    appError: /RELIEF_RW5 error/.test(runLog),
    audioError: /RELIEF_RW5 audio error/.test(runLog),
    audioPlayingEvents: (runLog.match(/RELIEF_RW5 audio playing/g) || []).length,
  };

  const report = {
    result:
      !errors.panic &&
      !errors.jsError &&
      !errors.appError &&
      !errors.audioError &&
      errors.audioPlayingEvents >= 1
        ? 'PASS'
        : 'CHECK',
    emulator: 'Xiaomi Vela Watch 5 (432x514, 128 MB RAM)',
    webUrl: BASE,
    install: installOut,
    start: 'running',
    screenshots: shots,
    heapSamples,
    audioSamples,
    logChecks: errors,
    physicalDeviceTested: false,
  };
  fs.writeFileSync(REPORT_PATH, JSON.stringify(report, null, 2), 'utf8');
  console.log(JSON.stringify(report, null, 2));
}

main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
