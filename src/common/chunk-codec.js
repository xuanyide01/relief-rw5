// Compact story chunk decoder with slot-keyed idempotent sprite deduplication.
const EMPTY_SPRITES = [];

function expandSprite(s, i) {
  if (!Array.isArray(s)) {
    const slot = String(s.slot || i + 1);
    return Object.assign({}, s, {
      id: 'slot-' + slot + ':' + (s.src || '') + ':' + (s.left || 0) + ',' + (s.top || 0) + ':' + (s.patch || ''),
      slot,
      opacity: s.opacity == null ? 1 : s.opacity,
    });
  }
  const src = s[0];
  const width = s[1];
  const height = s[2];
  const left = s[3];
  const top = s[4];
  const slot = String(s[5] || i + 1);
  const opacity = s[6] == null ? 1 : s[6];
  const patch = s[7] || '';
  const out = {
    id:
      'slot-' +
      slot +
      ':' +
      src +
      ':' +
      left +
      ',' +
      top +
      ':' +
      patch +
      ':' +
      (patch ? s[14] + ',' + s[15] : ''),
    slot,
    src,
    width,
    height,
    left,
    top,
    opacity,
  };
  if (patch) {
    out.patch = patch;
    out.patchWidth = s[8];
    out.patchHeight = s[9];
    out.patchLeft = s[10];
    out.patchTop = s[11];
    out.patchAtlasWidth = s[12];
    out.patchAtlasHeight = s[13];
    out.patchImageLeft = s[14];
    out.patchImageTop = s[15];
  }
  return out;
}

function dedupeBySlot(spRaw) {
  if (!spRaw || !spRaw.length) return EMPTY_SPRITES;
  const bySlot = {};
  const order = [];
  for (let i = 0; i < spRaw.length; i++) {
    const sp = expandSprite(spRaw[i], i);
    if (!bySlot[sp.slot]) order.push(sp.slot);
    bySlot[sp.slot] = sp;
  }
  return order.map((k) => bySlot[k]);
}

export function decodeChunk(raw) {
  if (!Array.isArray(raw)) throw Error('剧情数据格式错误');
  const out = new Array(raw.length);
  let curBg = '';
  let curSprites = EMPTY_SPRITES;
  let curArt = { background: '', sprites: EMPTY_SPRITES };
  for (let idx = 0; idx < raw.length; idx++) {
    const f = raw[idx];
    if (!f) {
      out[idx] = f;
      continue;
    }
    if (f.kind === 'op') {
      out[idx] = f;
      continue;
    }
    let changed = false;
    if (f.b !== undefined && f.b !== curBg) {
      curBg = f.b;
      changed = true;
    }
    if (f.p !== undefined) {
      curSprites = dedupeBySlot(f.p);
      changed = true;
    }
    if (changed) {
      curArt = { background: curBg, sprites: curSprites };
    }
    out[idx] = {
      speaker: f.s || '',
      text: f.t || '',
      art: curArt,
    };
  }
  return out;
}
