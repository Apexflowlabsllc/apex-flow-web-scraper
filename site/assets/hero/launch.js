/* Cover the page until the poster and the scroll-linked crawl are both ready, then fade them in together. */
const boot = document.getElementById('boot');
const fill = document.getElementById('boot-fill');
const pct = document.getElementById('boot-pct');
const hero = document.querySelector('.hero');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
let progress = 6;
let revealed = false;

function setProgress(value) {
  progress = Math.max(progress, Math.min(100, value));
  if (fill) fill.style.width = progress + '%';
  if (pct) pct.textContent = Math.round(progress) + '%';
}

function reveal() {
  if (revealed) return;
  revealed = true;
  if (hero && !document.querySelector('#crawl-scene')?.classList.contains('on')) hero.classList.remove('immersive');
  setProgress(100);
  document.documentElement.classList.remove('booting');
  if (!boot) return;
  boot.classList.add('done');
  const hide = () => { boot.hidden = true; };
  if (reducedMotion.matches) hide();
  else boot.addEventListener('transitionend', hide, { once: true });
  setTimeout(hide, 700);
}

function canDraw() {
  return !!(window.Worker && window.OffscreenCanvas && HTMLCanvasElement.prototype.transferControlToOffscreen && document.createElement('canvas').getContext('webgl2'));
}

setProgress(8);
const poster = document.querySelector('.hero-art img');
if (poster) {
  const seen = () => setProgress(30);
  if (poster.complete && poster.naturalWidth) seen();
  else poster.addEventListener('load', seen, { once: true });
}

window.addEventListener('crawl-progress', (event) => setProgress(event.detail));
window.addEventListener('crawl-ready', () => { setProgress(100); reveal(); });
window.addEventListener('crawl-fallback', reveal);
setTimeout(reveal, 4000);

if (reducedMotion.matches || !hero || !canDraw()) {
  if (poster && poster.complete) reveal();
  else poster?.addEventListener('load', reveal, { once: true });
} else {
  hero.classList.add('immersive');
  import('./scene.js').then((mod) => mod.startScene()).catch(() => {
    hero.classList.remove('immersive');
    reveal();
  });
}
