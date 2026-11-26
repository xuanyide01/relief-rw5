// Bounded reader state: current graph node, one text chunk, route flags & adultMode switch.
function copyState(s) {
  const out = {
    format: s.format,
    node: s.node,
    index: s.index,
    flag: Object.assign({}, s.flag),
    progress: Object.assign({}, s.progress),
    adultMode: s.adultMode !== false,
  };
  if (s.progression !== undefined) out.progression = s.progression;
  if (s.preview !== undefined) out.preview = s.preview;
  return out;
}

function create(graph, progress, adultMode = true) {
  return {
    format: 1,
    node: graph.initial,
    index: 0,
    flag: {},
    progress: Object.assign({}, progress || {}),
    adultMode: adultMode !== false,
    history: [],
  };
}

function checkpoint(state) {
  return copyState(state);
}

function restore(graph, saved) {
  if (!saved || saved.format !== 1 || !saved.flag || typeof saved.flag !== 'object') {
    throw Error('存档数据不匹配');
  }
  const node = saved.node;
  if (!graph.nodes[node] || !Number.isInteger(saved.index) || saved.index < 0 || saved.index > graph.nodes[node].count) {
    throw Error('存档数据不匹配');
  }
  const out = copyState(saved);
  out.history = [];
  return out;
}

function remember(state) {
  state.history.push(checkpoint(state));
  if (state.history.length > 24) state.history.shift();
}

function flags(graph, state) {
  const out = Object.assign({}, state.flag);
  const p = state.progress || {};
  out.trueClear = p.hinako && p.ruka && p.momo ? 1 : 0;
  out.adultMode = state.adultMode === false ? 0 : 1;
  return out;
}

function matches(test, graph, state) {
  if (!test) return true;
  const f = flags(graph, state);
  const result = test[0].split('&&').every((part) => {
    part = part.trim();
    const m = /^(\w+)\s*(==|!=)\s*(\d+)$/.exec(part);
    if (!m) throw Error('未知分支条件: ' + part);
    const equal = (f[m[1]] || 0) === +m[3];
    return m[2] === '==' ? equal : !equal;
  });
  return test[1] ? !result : result;
}

function locate(graph, state) {
  for (let steps = 0; steps < 1000; steps++) {
    if (state.node === '@end') return { type: 'end' };
    const n = graph.nodes[state.node];
    if (!n) throw Error('剧情连接缺失: ' + state.node);
    if (state.index < n.count) {
      if (n.ops && n.ops.indexOf(state.index) >= 0) return { type: 'op' };
      let offset = state.index;
      const chunks = n.chunks || [];
      for (let i = 0; i < chunks.length; i++) {
        const c = chunks[i];
        if (offset < c.count) {
          return {
            type: 'text',
            file: c.file,
            index: offset,
            title: n.title,
            chapter: n.chapter,
            route: n.route,
            adult: !!n.adult,
          };
        }
        offset -= c.count;
      }
      throw Error('剧情块下标错误');
    }
    if (state.progression !== 'chapter' && n.complete) {
      for (let i = 0; i < n.complete.length; i++) state.progress[n.complete[i]] = true;
    }
    if (n.choices && n.choices.length) {
      const visible = n.choices.filter((c) => matches(c.when, graph, state));
      return { type: 'choice', items: visible };
    }
    const next = (n.next || []).find((x) => matches(x.when, graph, state));
    if (!next) throw Error('剧情意外中断');
    state.node = next.to;
    state.index = 0;
  }
  throw Error('剧情连接超出范围');
}

function advance(graph, state) {
  const p = locate(graph, state);
  if (p.type !== 'text' && p.type !== 'op') return p;
  remember(state);
  state.index++;
  return locate(graph, state);
}

function choose(graph, state, index) {
  const p = locate(graph, state);
  if (p.type !== 'choice') throw Error('当前位置没有选项');
  const o = p.items[index];
  if (!o) throw Error('选项不存在');
  remember(state);
  state.flag[o.effect[0]] = o.effect[1];
  state.node = o.to;
  state.index = 0;
  return locate(graph, state);
}

function skipChapter(graph, state) {
  const initial = locate(graph, state);
  if (initial.type !== 'text') return initial;
  remember(state);
  for (let steps = 0; steps < 1000; steps++) {
    const n = graph.nodes[state.node];
    const stop = (n.ops || []).find((x) => x > state.index);
    state.index = stop === undefined ? n.count : stop;
    const p = locate(graph, state);
    if (p.type !== 'text' || p.chapter !== initial.chapter) return p;
  }
  throw Error('章节跳转超出范围');
}

function previous(graph, state) {
  if (!state.history.length) return locate(graph, state);
  const h = state.history;
  const s = h.pop();
  Object.assign(state, s, { history: h });
  return locate(graph, state);
}

export { create, checkpoint, restore, locate, advance, choose, skipChapter, previous, flags, matches };
