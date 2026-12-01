const tools = document.querySelector('.hero-tools');
const play = tools.querySelector('#crawl-motion');
const canvas = document.querySelector('#crawl-scene');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

if (window.Worker && window.OffscreenCanvas && canvas.transferControlToOffscreen) {
  const update = () => { tools.hidden = reducedMotion.matches; };
  update();
  reducedMotion.addEventListener('change', update);
  play.addEventListener('click', async () => {
    play.textContent = 'Loading crawl…';
    try {
      const { toggleMotion } = await import('./scene.js');
      reducedMotion.removeEventListener('change', update);
      toggleMotion();
      if (reducedMotion.matches) play.textContent = 'Play crawl';
    } catch {
      play.textContent = 'Still view';
      play.setAttribute('aria-disabled', 'true');
      tools.querySelector('#motion-status').textContent =
        'The animated crawl is unavailable. All four chapters are shown below.';
    }
  }, { once: true });
}
