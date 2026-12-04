/* The poster and every chapter are already in the page. Load WebGL only on request. */
const hero = document.querySelector('.hero');
const stage = hero.querySelector('.stage');
const tools = hero.querySelector('.hero-tools');
const motion = hero.querySelector('#crawl-motion');
const robot = hero.querySelector('#robot-opt-in');
const status = hero.querySelector('#motion-status');
const chapterLinks = [...hero.querySelectorAll('.stages a')];
const chapters = [...hero.querySelectorAll('[data-chapter]')];
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const finePointer = matchMedia('(hover: hover) and (pointer: fine)');
let canvas = hero.querySelector('#crawl-scene');
let worker;
let ready = false;
let paused = false;
let visible = true;
let requestedFrame = 0;
let timeout;
let span = 0;
let heroTop = 0;
let sceneWidth = 1;
let sceneHeight = 1;
let pointer;
let lastProgress = -1;
let resetCursor;
let cursorModule;

function setChapter(index) {
  if (stage.dataset.ch !== String(index)) stage.dataset.ch = index;
  for (const [i, link] of chapterLinks.entries()) {
    if (i === index) link.setAttribute('aria-current', 'step');
    else link.removeAttribute('aria-current');
  }
}

function measure() {
  heroTop = hero.offsetTop;
  span = Math.max(1, hero.offsetHeight - stage.offsetHeight);
  const box = canvas.getBoundingClientRect();
  sceneWidth = Math.max(1, box.width || stage.clientWidth);
  sceneHeight = Math.max(1, box.height || Math.min(stage.clientHeight, window.innerHeight));
  return {
    cssW: sceneWidth,
    cssH: sceneHeight,
    dpr: window.devicePixelRatio || 1,
    top: stage.querySelector('nav').offsetHeight,
    sill: Math.round(sceneHeight * 0.22)
  };
}

function queueUpdate() {
  if (ready && visible && !requestedFrame) requestedFrame = requestAnimationFrame(update);
}

function update() {
  requestedFrame = 0;
  const progress = Math.max(0, Math.min(1, (scrollY - heroTop) / span));
  const index = Math.round(progress * (chapters.length - 1));
  const active = chapters[Number(stage.dataset.ch)];
  if (index !== Number(stage.dataset.ch)) {
    if (active.contains(document.activeElement)) chapterLinks[index].focus({ preventScroll: true });
    setChapter(index);
  }
  if (progress !== lastProgress && !paused) {
    worker.postMessage({ t: 'scroll', v: progress });
    lastProgress = progress;
  }
  if (pointer && !paused) {
    worker.postMessage(pointer);
    pointer = null;
  }
}

function canUseCursor() {
  return ready && !paused && visible && !document.hidden && robot.getAttribute('aria-pressed') === 'true';
}

function syncMotion() {
  if (!ready) return;
  worker.postMessage({ t: 'show', on: visible && !paused && !document.hidden });
  if (!canUseCursor()) resetCursor?.();
  if (!paused) queueUpdate();
}

function tell(name) {
  window.dispatchEvent(new CustomEvent(name));
}

function stop(message) {
  clearTimeout(timeout);
  cancelAnimationFrame(requestedFrame);
  requestedFrame = 0;
  worker?.terminate();
  worker = undefined;
  ready = false;
  paused = false;
  lastProgress = -1;
  pointer = null;
  resetCursor?.();
  robot.hidden = true;
  robot.setAttribute('aria-pressed', 'false');
  const showing = canvas.classList.contains('on');
  canvas.classList.remove('on');
  tools.hidden = true;
  if (message) {
    motion.textContent = 'Play crawl';
    motion.setAttribute('aria-disabled', 'true');
    status.textContent = message;
  } else {
    motion.textContent = 'Play crawl';
    motion.removeAttribute('aria-disabled');
    status.textContent = '';
  }
  chapterLinks.forEach(link => link.removeAttribute('aria-current'));
  if (!showing) {
    hero.classList.remove('immersive');
    tell('crawl-fallback');
  }
}

function start() {
  status.textContent = '';
  const nextCanvas = canvas.cloneNode(false);
  canvas.replaceWith(nextCanvas);
  canvas = nextCanvas;

  try {
    const surface = canvas.transferControlToOffscreen();
    worker = new Worker(new URL('./scene-worker.js', import.meta.url), { type: 'module' });
    const size = measure();
    const compact = size.cssW < 900 || size.cssW / size.cssH < 1.05;
    const weak = compact || (navigator.deviceMemory || 8) <= 4 || (navigator.hardwareConcurrency || 8) <= 4 || matchMedia('(pointer: coarse)').matches;
    const unavailable = () => stop('The animated crawl is unavailable. All four chapters are shown below.');
    worker.addEventListener('error', event => { event.preventDefault(); unavailable(); }, { once: true });
    worker.addEventListener('message', ({ data }) => {
      if (data.t === 'mark') {
        const step = { context: 36, 'shaders-sent': 48, 'art-ready': 62, 'shaders-ready': 74, textures: 82, geometry: 90, wired: 94, targets: 96, settled: 98 }[data.name];
        if (step) window.dispatchEvent(new CustomEvent('crawl-progress', { detail: step }));
        return;
      }
      if (data.t === 'fail') { unavailable(); return; }
      if (data.t !== 'on' || ready) return;
      if (!document.documentElement.classList.contains('booting')) { unavailable(); return; }
      clearTimeout(timeout);
      ready = true;
      canvas.classList.add('on');
      setChapter(0);
      worker.postMessage({ t: 'size', ...measure() });
      tools.hidden = false;
      motion.textContent = 'Pause motion';
      status.textContent = 'Crawl animation is playing.';
      robot.hidden = !finePointer.matches;
      tell('crawl-ready');
      performance.mark('crawl:first-picture');
      syncMotion();
    });
    worker.postMessage({ t: 'init', canvas: surface, cfg: { ...size, compact, weak } }, [surface]);
    timeout = setTimeout(unavailable, 25000);
  } catch {
    stop('The animated crawl is unavailable. All four chapters are shown below.');
  }
}

export function startScene() {
  if (reducedMotion.matches || worker || motion.hasAttribute('aria-disabled')) return;
  start();
}

export function toggleMotion() {
  if (reducedMotion.matches || motion.hasAttribute('aria-disabled')) return;
  if (!worker) { start(); return; }
  if (!ready) return;
  paused = !paused;
  motion.textContent = paused ? 'Resume motion' : 'Pause motion';
  if (paused) pointer = null;
  syncMotion();
}
motion.addEventListener('click', toggleMotion);

chapterLinks.forEach((link, index) => link.addEventListener('click', event => {
  if (!ready || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
  event.preventDefault();
  scrollTo({ top: heroTop + span * index / (chapters.length - 1), behavior: 'instant' });
  setChapter(index);
  chapters[index].querySelector('h1,h2').focus({ preventScroll: true });
  queueUpdate();
}));

robot.addEventListener('click', async () => {
  const enable = robot.getAttribute('aria-pressed') !== 'true';
  robot.setAttribute('aria-pressed', String(enable));
  if (!enable) { resetCursor?.(); return; }
  try {
    cursorModule ??= import('../cursor.js');
    const { installRobotCursor } = await cursorModule;
    resetCursor ??= installRobotCursor(stage, canUseCursor);
  } catch {
    robot.setAttribute('aria-pressed', 'false');
  }
});

stage.addEventListener('pointermove', event => {
  if (!ready || paused || event.pointerType === 'touch') return;
  pointer = {
    t: 'pointer',
    x: event.clientX / sceneWidth * 2 - 1,
    y: (event.clientY - Math.min(0, heroTop + span - scrollY)) / sceneHeight * 2 - 1
  };
  queueUpdate();
}, { passive: true });
stage.addEventListener('pointerleave', () => {
  pointer = { t: 'pointer', x: null, y: null };
  queueUpdate();
});
window.addEventListener('scroll', queueUpdate, { passive: true });
stage.addEventListener('focusout', queueUpdate);
window.addEventListener('resize', () => {
  if (!ready) return;
  worker.postMessage({ t: 'size', ...measure() });
  queueUpdate();
}, { passive: true });

if ('IntersectionObserver' in window) {
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    syncMotion();
  }).observe(stage);
}
document.addEventListener('visibilitychange', syncMotion);
reducedMotion.addEventListener('change', () => {
  if (reducedMotion.matches) stop();
  tools.hidden = reducedMotion.matches;
});

if (window.Worker && window.OffscreenCanvas && canvas.transferControlToOffscreen) {
  tools.hidden = reducedMotion.matches;
}
