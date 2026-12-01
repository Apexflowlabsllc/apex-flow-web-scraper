const calculator = document.querySelector('#cost');

function mountCalculator() {
  const slider = calculator.querySelector('#calc-pages');
  const exact = calculator.querySelector('#calc-exact');
  const pageTypes = calculator.querySelectorAll('input[name="page-kind"]');
  const plans = [...document.querySelectorAll('.plan-credits')].map(credits => {
    const card = credits.closest('.plan');
    return { name: card.querySelector('h3').textContent, price: Number(card.querySelector('.pr data').value), credits: Number(credits.value) };
  });

  // Published monthly prices and top-up steps, checked 22 November 2026.
  const firecrawl = [
    { name: 'Free', price: 0, credits: 1000 },
    { name: 'Hobby', price: 19, credits: 5000, topUp: 1000 },
    { name: 'Standard', price: 99, credits: 100000, topUp: 2000 },
    { name: 'Growth', price: 399, credits: 500000, topUp: 2500 },
    { name: 'Scale', price: 749, credits: 1000000, topUp: 5000 }
  ];
  let format;
  const n = value => (format ??= new Intl.NumberFormat('en-US')).format(value);
  const money = value => '$' + n(value);
  const min = Number(exact.min);
  const sliderMax = Number(slider.max);
  let unit = Number(calculator.querySelector('input[name="page-kind"]:checked').value);
  let volume = Number(exact.value);

  function maxPages() {
    return Math.floor(plans.at(-1).credits / unit);
  }

  function update() {
    const credits = volume * unit;
    const plan = plans.find(option => option.credits >= credits);
    const rival = firecrawl.reduce((best, option) => {
      const extra = Math.max(0, volume - option.credits);
      if (extra && !option.topUp) return best;
      const blocks = extra ? Math.ceil(extra / option.topUp) : 0;
      const total = option.price + blocks * 5;
      return best && best.total <= total ? best : { ...option, total, extra: blocks * (option.topUp || 0) };
    }, null);
    const type = unit === 1 ? 'plain pages' : 'JavaScript-rendered pages';
    slider.setAttribute('aria-valuetext', n(volume) + ' ' + type + ' per month');
    calculator.querySelector('#calc-conversion').textContent =
      `${n(volume)} ${type} × ${unit} ${unit === 1 ? 'credit' : 'credits'} = ${n(credits)} Apex credits per month.`;
    calculator.querySelector('[data-us]').textContent = money(plan.price);
    calculator.querySelector('[data-us-plan]').textContent = `${plan.name} · ${n(plan.credits)} credits per month`;
    calculator.querySelector('[data-them]').textContent = money(rival.total);
    calculator.querySelector('[data-them-plan]').textContent =
      `${rival.name} · ${n(rival.credits)} credits per month` + (rival.extra ? ` + ${n(rival.extra)} extra credits` : '');
    const difference = rival.total - plan.price;
    let verdict = 'The same price at this volume.';
    if (difference > 0) verdict = `You save ${money(difference)} a month.`;
    if (difference < 0) verdict = `Firecrawl is cheaper by ${money(-difference)} a month.`;
    calculator.querySelector('#calc-verdict').textContent = verdict;
  }

  function syncSlider() {
    slider.value = Math.round(sliderMax * Math.log(volume / min) / Math.log(maxPages() / min));
    update();
  }

  slider.addEventListener('input', () => {
    // Map the endpoints directly. Round intermediate values for practical browsing.
    const step = Number(slider.value);
    const max = maxPages();
    const raw = min * (max / min) ** (step / sliderMax);
    const rounding = 10 ** (Math.floor(Math.log10(raw)) - 1);
    volume = Math.min(max, Math.round(raw / rounding) * rounding);
    if (step === 0) volume = min;
    if (step === sliderMax) volume = max;
    exact.value = volume;
    update();
  });

  exact.addEventListener('input', () => {
    if (!exact.value || !exact.validity.valid) return;
    volume = exact.valueAsNumber;
    syncSlider();
  });
  exact.addEventListener('change', () => {
    volume = Math.min(maxPages(), Math.max(min, Math.round(exact.valueAsNumber || volume)));
    exact.value = volume;
    syncSlider();
  });
  pageTypes.forEach(input => input.addEventListener('change', () => {
    unit = Number(input.value);
    exact.max = maxPages();
    volume = Math.min(volume, maxPages());
    exact.value = volume;
    syncSlider();
  }));
  calculator.querySelector('.calc-controls').hidden = false;
}

// The static example remains usable before the calculator enters the viewport.
if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return;
    observer.disconnect();
    mountCalculator();
  }, { rootMargin: '600px' });
  observer.observe(calculator);
} else {
  mountCalculator();
}
