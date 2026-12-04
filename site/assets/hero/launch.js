/* Scroll moves the poster plane and the chapter. Nothing here is required to paint the page. */
const hero = document.querySelector('.hero');
if (!hero || matchMedia('(prefers-reduced-motion: reduce)').matches) {
  /* The poster and the first chapter are already on screen. */
} else {
  const stage = hero.querySelector('.stage');
  const chapters = [...hero.querySelectorAll('[data-chapter]')];
  const links = [...hero.querySelectorAll('.stages a')];
  let frame = 0;

  function place() {
    frame = 0;
    const span = Math.max(1, hero.offsetHeight - stage.offsetHeight);
    const progress = Math.max(0, Math.min(1, (scrollY - hero.offsetTop) / span));
    hero.style.setProperty('--p', progress.toFixed(4));
    const index = Math.round(progress * (chapters.length - 1));
    if (stage.dataset.ch !== String(index)) {
      stage.dataset.ch = String(index);
      links.forEach((link, i) => {
        if (i === index) link.setAttribute('aria-current', 'step');
        else link.removeAttribute('aria-current');
      });
    }
  }

  addEventListener('scroll', () => { if (!frame) frame = requestAnimationFrame(place); }, { passive: true });
  links.forEach((link, index) => link.addEventListener('click', event => {
    if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    const span = Math.max(1, hero.offsetHeight - stage.offsetHeight);
    scrollTo({ top: hero.offsetTop + span * index / (chapters.length - 1), behavior: 'instant' });
    place();
  }));
  place();
}
