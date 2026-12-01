const sampleOutput = document.querySelector('#sample-output');

function mountTabs() {
  const samples = [...sampleOutput.querySelectorAll('.sample')];
  const focusedIndex = samples.findIndex(sample => sample.querySelector('summary') === document.activeElement);
  const openIndex = samples.findIndex(sample => sample.open);
  const tabList = document.createElement('div');
  tabList.className = 'diff-tabs';
  tabList.setAttribute('role', 'tablist');
  tabList.setAttribute('aria-label', 'Sample pages');

  const entries = samples.map((sample, index) => {
    const panel = sample.querySelector('div');
    const tab = document.createElement('button');
    tab.type = 'button';
    tab.id = 'sample-tab-' + index;
    tab.textContent = sample.querySelector('summary').textContent;
    tab.setAttribute('role', 'tab');
    tab.setAttribute('aria-controls', panel.id);
    panel.setAttribute('role', 'tabpanel');
    panel.setAttribute('aria-labelledby', tab.id);
    tabList.append(tab);
    sample.replaceWith(panel);
    return { tab, panel };
  });

  function select(index, focus = false) {
    entries.forEach(({ tab, panel }, position) => {
      const active = position === index;
      tab.setAttribute('aria-selected', String(active));
      tab.tabIndex = active ? 0 : -1;
      panel.hidden = !active;
    });
    if (focus) entries[index].tab.focus();
  }

  entries.forEach(({ tab }, index) => {
    tab.addEventListener('click', () => select(index));
    tab.addEventListener('keydown', event => {
      let next;
      if (event.key === 'ArrowRight') next = (index + 1) % entries.length;
      else if (event.key === 'ArrowLeft') next = (index - 1 + entries.length) % entries.length;
      else if (event.key === 'Home') next = 0;
      else if (event.key === 'End') next = entries.length - 1;
      else return;
      event.preventDefault();
      select(next, true);
    });
  });
  sampleOutput.prepend(tabList);
  select(focusedIndex >= 0 ? focusedIndex : Math.max(0, openIndex), focusedIndex >= 0);
}

// Native disclosures work immediately. Upgrade when the examples approach the viewport.
if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return;
    observer.disconnect();
    mountTabs();
  }, { rootMargin: '500px' });
  observer.observe(sampleOutput);
} else {
  mountTabs();
}
