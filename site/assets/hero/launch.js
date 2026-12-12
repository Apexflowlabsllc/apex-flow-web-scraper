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
  setProgress(100);
  document.documentElement.classList.remove('booting');
  if (!boot) return;
  boot.classList.add('done');
  const hide = () => { boot.hidden = true; };
  if (reducedMotion.matches) hide();
  else boot.addEventListener('transitionend', hide, { once: true });
  setTimeout(hide, 700);
}

/* No WebGL context is created here: making one on the page thread blocked it for seconds on weak CPUs.
   The worker creates the context off-thread and reports 'fail' if WebGL2 is missing, which restores the poster layout. */
function canDraw() {
  return !!(window.Worker && window.OffscreenCanvas && HTMLCanvasElement.prototype.transferControlToOffscreen);
}

setProgress(8);
const poster = document.querySelector('.hero-art img');
if (poster) {
  const seen = () => { setProgress(30); reveal(); };
  if (poster.complete && poster.naturalWidth) seen();
  else poster.addEventListener('load', seen, { once: true });
}

window.addEventListener('crawl-progress', (event) => setProgress(event.detail));
window.addEventListener('crawl-ready', () => { setProgress(100); reveal(); });
window.addEventListener('crawl-fallback', () => { hero?.classList.remove('immersive'); reveal(); });
setTimeout(reveal, poster ? 1500 : 0);

if (reducedMotion.matches || !hero || !canDraw()) {
  if (poster && poster.complete) reveal();
  else poster?.addEventListener('load', reveal, { once: true });
} else {
  hero.classList.add('immersive');
  const begin = () => {
    if (begun) return;
    begun = true;
    for (const name of wake) removeEventListener(name, begin);
    import('./scene.js').then((mod) => mod.startScene()).catch(() => {
      hero.classList.remove('immersive');
      reveal();
    });
  };
  let begun = false;
  const wake = ['pointerdown', 'keydown', 'wheel', 'touchstart', 'scroll'];
  for (const name of wake) addEventListener(name, begin, { passive: true, once: true });
  /* The poster is the first picture. Start the 3D scene once the page has loaded and the main thread is quiet,
     or on the first touch, key or scroll, or after at most 2.5 s, whichever comes first. */
  const arm = () => {
    if (begun) return;
    if ('requestIdleCallback' in window) requestIdleCallback(begin, { timeout: 2500 });
    else setTimeout(begin, 300);
  };
  if (document.readyState === 'complete') arm();
  else addEventListener('load', arm, { once: true });
}
