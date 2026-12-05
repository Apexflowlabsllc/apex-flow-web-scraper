if (!document.getElementById('pricing')) {
  fetch('/api/event',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({event:'page_view'}),keepalive:true}).catch(()=>{});
}
if (!window.__apexCheckout) {
  window.__apexCheckout = true;
  document.querySelectorAll('[data-plan]').forEach(button => {
    button.hidden = false;
    button.dataset.ready = '1';
    button.addEventListener('click', openCheckout);
  });
}
async function openCheckout(event) {
  const button = event.currentTarget;
  const buttons = document.querySelectorAll('[data-plan]');
  buttons.forEach(b => b.disabled = true);
  document.querySelectorAll('.checkout-feedback').forEach(e => e.textContent = 'Opening secure checkout…');
  try {
    const response = await fetch('/api/checkout', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({plan:button.dataset.plan})});
    const data = await response.json().catch(() => ({ error: 'Checkout is unavailable right now. Please retry in a moment.' }));
    if (!response.ok || !data.url) throw new Error(data.error || 'Checkout is unavailable. Please retry.');
    const url = new URL(data.url);
    if (url.hostname !== 'checkout.stripe.com') throw new Error('Checkout could not be verified.');
    location.assign(url.href);
  } catch (error) {
    document.querySelectorAll('.checkout-feedback').forEach(e => e.textContent = error.message);
    buttons.forEach(b => b.disabled = false);
  }
}
