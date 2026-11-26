// Idempotent slot-keyed sprite state machine strictly matching ReLieF macro.ks rules.
export const SLOT_FROM_POS = { c: '1', l: '2', r: '3', cl: '4', cr: '5', drive: '7' };
export const SLOT_ORDER = { '2': 0, '4': 1, '1': 2, '5': 3, '3': 4, '7': 5 };

export function createSpriteMachine() {
  const slots = {};

  function clearAll() {
    for (const k of Object.keys(slots)) delete slots[k];
  }

  function apply(cmd) {
    if (!cmd || !cmd.tag) return list();
    const tag = String(cmd.tag).toLowerCase();
    if (tag === 'noch' || tag === 'all_layer_out' || tag === 'blackout' || tag === 'all_out' || tag === 'reset') {
      clearAll();
      return list();
    }
    if (tag === 'charaout') {
      const slot = SLOT_FROM_POS[String(cmd.pos || '').toLowerCase()];
      if (slot) delete slots[slot];
      return list();
    }
    if (tag === 'drive_mode_out') {
      delete slots['7'];
      return list();
    }
    if (tag === 'freeimage') {
      const layer = String(cmd.layer || '');
      if (slots[layer]) delete slots[layer];
      return list();
    }
    if (tag === 'chara' || tag === 'drive_mode_in') {
      const isDrive = tag === 'drive_mode_in';
      const pos = isDrive ? 'drive' : String(cmd.pos || 'c').toLowerCase();
      const slot = isDrive ? '7' : SLOT_FROM_POS[pos] || '1';
      if (slot === '1' || slot === '2' || slot === '3') {
        delete slots['4'];
        delete slots['5'];
      } else if (slot === '4' || slot === '5') {
        delete slots['1'];
        delete slots['2'];
        delete slots['3'];
      }
      const key =
        cmd.id ||
        cmd.asset ||
        [cmd.base || '', cmd.body || '', cmd.mayu || '', cmd.eye || '', cmd.noeye || '', cmd.mouth || '', cmd.effect || '', cmd.mask || ''].join('|');
      // Slot is primary key: repeated show on the same slot overwrites in-place without adding a duplicate.
      slots[slot] = {
        id: 'slot-' + slot,
        slot,
        pos,
        asset: key,
        src: cmd.src || key,
        width: cmd.width || 0,
        height: cmd.height || 0,
        left: cmd.left || 0,
        top: cmd.top || 0,
        opacity: cmd.opacity == null ? 1 : cmd.opacity,
      };
      return list();
    }
    return list();
  }

  function setFrameSprites(arr) {
    clearAll();
    if (!arr || !arr.length) return [];
    for (let i = 0; i < arr.length; i++) {
      const s = arr[i];
      const slot = String(s.slot || '1');
      slots[slot] = Object.assign({}, s, { id: 'slot-' + slot, slot });
    }
    return list();
  }

  function list() {
    return Object.keys(slots)
      .sort((a, b) => (SLOT_ORDER[a] ?? 99) - (SLOT_ORDER[b] ?? 99))
      .map((k) => slots[k]);
  }

  function getSlots() {
    return Object.assign({}, slots);
  }

  return { apply, setFrameSprites, clear: clearAll, list, getSlots };
}
