const networkFooter = document.querySelector('.afl-network-footer');

function loadFooterStyles() {
  const stylesheet = document.createElement('link');
  stylesheet.rel = 'stylesheet';
  stylesheet.href = '/network-footer.css';
  document.head.append(stylesheet);
}

if ('IntersectionObserver' in window) {
  const footerObserver = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return;
    footerObserver.disconnect();
    loadFooterStyles();
  }, { rootMargin: '800px' });
  footerObserver.observe(networkFooter);
} else {
  loadFooterStyles();
}
