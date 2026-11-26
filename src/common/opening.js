// ReLieF OP movie timeline (video/ReLief_OP.wmv, 224x126 JPEG @ 5fps).
export const OPENING_DURATION = 113130;
export const OPENING_FRAMES = 563;
export const OPENING_FPS = 5;
export const OPENING_INTERVAL = 1000 / OPENING_FPS;

export function makeOpeningClock(schedule, cancel, now, draw, done) {
  let timer = null;
  let elapsed = 0;
  let started = 0;
  let running = false;
  let index = -1;
  let generation = 0;

  function framePath(i) {
    const dir = ('0' + Math.floor(i / 48)).slice(-2);
    const file = ('0' + (i % 48)).slice(-2);
    return '/common/opening/' + dir + '/' + file + '.jpg';
  }

  function show() {
    const frame = Math.min(OPENING_FRAMES - 1, Math.floor((elapsed * OPENING_FPS) / 1000));
    if (frame === index) return;
    index = frame;
    draw(framePath(frame), 0, 0, frame);
  }

  function position() {
    return Math.min(OPENING_DURATION, elapsed + (running ? Math.max(0, now() - started) : 0));
  }

  function pause() {
    elapsed = position();
    running = false;
    generation++;
    if (timer !== null) cancel(timer);
    timer = null;
  }

  function tick() {
    if (!running) return;
    timer = null;
    elapsed = position();
    started = now();
    if (elapsed >= OPENING_DURATION) {
      running = false;
      generation++;
      done();
      return;
    }
    show();
    const due = Math.min(OPENING_DURATION, Math.ceil(((index + 1) * 1000) / OPENING_FPS));
    const token = generation;
    timer = schedule(() => {
      if (token === generation && running) tick();
    }, Math.max(16, Math.ceil(due - elapsed)));
  }

  return {
    reset() {
      pause();
      elapsed = 0;
      index = -1;
      show();
    },
    resume() {
      if (running) return;
      running = true;
      started = now();
      tick();
    },
    pause,
    position,
    stop() {
      pause();
      elapsed = 0;
      index = -1;
    },
  };
}
