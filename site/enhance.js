// The no-script disclosures, cost example and footer are usable before enhancement.
const resources = new Map([
  [document.querySelector('#sample-output'), () => loadScript('/samples.js')],
  [document.querySelector('#pricing'), () => loadScript('/checkout.js')],
  [document.querySelector('#cost'), () => loadScript('/calculator.js')]
]);

function loadScript(source) {
  const script = document.createElement('script');
  script.src = source;
  document.head.append(script);
}

function loadFooterStyles() {
  const stylesheet = document.createElement('link');
  stylesheet.rel = 'stylesheet';
  stylesheet.href = '/network-footer.css';
  document.head.append(stylesheet);
}

// A Buy button clicked before checkout.js arrives loads it and replays the click, so no sale is lost.
document.addEventListener('click', event => {
  const button = event.target.closest && event.target.closest('[data-plan]');
  if (!button || button.dataset.ready) return;
  event.preventDefault();
  event.stopPropagation();
  if (window.__apexCheckout) return;
  const script = document.createElement('script');
  script.src = '/checkout.js';
  script.onload = () => button.click();
  document.head.append(script);
}, true);

if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      observer.unobserve(entry.target);
      resources.get(entry.target)();
    }
  }, { rootMargin: '800px' });
  resources.forEach((_, element) => observer.observe(element));
} else {
  resources.forEach(load => load());
}


// Keep the page-view event independent of checkout and outside the first paint.
let pageViewSent = false;
function sendPageView() {
  if (pageViewSent) return;
  pageViewSent = true;
  const body = JSON.stringify({ event: 'page_view' });
  if (navigator.sendBeacon?.('/api/event', new Blob([body], { type: 'application/json' }))) return;
  fetch('/api/event', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body, keepalive: true }).catch(() => {});
}
window.addEventListener('pagehide', sendPageView, { once: true });
window.addEventListener('load', () => {
  if ('requestIdleCallback' in window) requestIdleCallback(sendPageView, { timeout: 1000 });
  else setTimeout(sendPageView, 0);
}, { once: true });

// Pulse status loads lazily after the page is idle so it never competes with first paint.
window.addEventListener('load', () => {
  const start = () => loadScript('/pulse-status.js');
  if ('requestIdleCallback' in window) requestIdleCallback(start, { timeout: 3000 });
  else setTimeout(start, 1500);
}, { once: true });
