// Preview audio monitor for ReLieF RW5 Vela emulator logs.
exports.makeAudioMonitor = function (now = () => Date.now()) {
  let pending = '';
  const state = {
    playing: false,
    track: '',
    source: '',
    loop: false,
    revision: 0,
    position: 0,
    duration: 0,
    updatedAt: now(),
  };

  return {
    get() {
      return Object.assign({}, state);
    },
    feed(chunk) {
      pending += chunk;
      const lines = pending.split('\n');
      pending = lines.pop().slice(-12000);
      for (const line of lines) {
        if (/RELIEF_RW5 (destroyed|audio stopped|audio ended|audio error|title guarded stop)/.test(line)) {
          state.playing = false;
          state.position = 0;
          state.updatedAt = now();
        }
        const m = line.match(/RELIEF_RW5 audio playing (\{.*\})/);
        if (m) {
          try {
            const data = JSON.parse(m[1]);
            state.playing = true;
            state.revision++;
            state.track = data.track || 'title';
            state.source = data.source || '';
            state.duration = Number.isFinite(data.duration) ? data.duration : 0;
            state.position = Number.isFinite(data.currentTime) ? data.currentTime : 0;
            state.loop = state.track !== 'opening';
            state.updatedAt = now();
          } catch (e) {}
        }
        const q = line.match(/audio_media_player_query_cb\(\),volume:\d+ position:(\d+) duration:(\d+)/);
        if (q && state.playing) {
          state.position = Number(q[1]) / 1000;
          if (!state.duration && Number(q[2]) > 0) state.duration = Number(q[2]) / 1000;
          state.updatedAt = now();
        }
      }
    },
  };
};
