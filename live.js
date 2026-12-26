(() => {
  const root = document.querySelector('[data-live-stats]');
  if (!root) return;
  const format = new Intl.NumberFormat('ru-RU');
  let busy = false;
  async function refresh() {
    if (document.hidden || busy) return;
    busy = true;
    let data;
    try {
      const response = await fetch('https://polar-night-players.molsph.workers.dev/v1/live', {
        credentials: 'omit', signal: AbortSignal.timeout(8000)
      });
      if (response.ok) data = await response.json();
    } catch {
      // Missing readings must not look like zero players.
    } finally {
      for (const key of ['playing', 'together']) {
        const value = data?.[key];
        const field = root.querySelector('[data-' + key + ']');
        const valid = Number.isSafeInteger(value) && value >= 0;
        field.textContent = valid ? format.format(value) : '—';
        field.toggleAttribute('data-ready', valid);
        field.title = valid ? 'По данным игрового сервера' : 'Данные временно недоступны';
      }
      busy = false;
    }
  }
  refresh();
  setInterval(refresh, 60000);
  document.addEventListener('visibilitychange', refresh);
})();
