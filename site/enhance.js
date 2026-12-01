// The no-script disclosures, cost example and footer are usable before enhancement.
const resources = new Map([
  [document.querySelector('#sample-output'), () => loadScript('/samples.js')],
  [document.querySelector('#cost'), () => loadScript('/calculator.js')],
  [document.querySelector('.afl-network-footer'), loadFooterStyles]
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
