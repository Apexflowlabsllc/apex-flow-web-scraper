const mobileNav = document.querySelector('.mobile-nav');
const menuButton = mobileNav.querySelector('summary');

document.addEventListener('keydown', event => {
  if (event.key !== 'Escape' || !mobileNav.open) return;
  mobileNav.open = false;
  menuButton.focus();
});

mobileNav.querySelectorAll('a').forEach(link => link.addEventListener('click', () => {
  mobileNav.open = false;
}));

function focusAnchor() {
  // Native fragment navigation scrolls immediately. Move keyboard focus to the heading.
  const target = document.getElementById(location.hash.slice(1));
  target?.querySelector('[data-anchor-heading]')?.focus({ preventScroll: true });
}

window.addEventListener('hashchange', focusAnchor);
if (location.hash) focusAnchor();
if (location.pathname === '/') {
  document.querySelectorAll('a[href^="#"], .mobile-nav a[href^="/#"]').forEach(link => {
    link.addEventListener('click', () => {
      if (link.hash === location.hash) requestAnimationFrame(focusAnchor);
    });
  });
}
