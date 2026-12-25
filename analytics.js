(() => {
  'use strict';
  const id = 115767412;
  const key = 'pn:analytics:v1';
  const en = document.documentElement.lang === 'en';
  const footer = document.querySelector('footer');
  if (!footer) return;
  const panel = document.createElement('section');
  panel.className = 'wrap';
  panel.style.cssText = 'padding:16px 0 28px;color:var(--dim);font-size:14px;border-top:1px solid var(--line);line-height:1.55';
  footer.after(panel);
  const text = en ? 'Analytics preferences' : 'Настройки аналитики';
  panel.setAttribute('aria-label', text);
  let choice;
  try { choice = localStorage.getItem(key); } catch {}
  function start() {
    if (window.ym || choice !== 'yes') return;
    window.ym = function () { (window.ym.a ||= []).push(arguments); };
    window.ym.l = Date.now();
    const script = document.createElement('script');
    script.async = true;
    script.src = 'https://mc.yandex.ru/metrika/tag.js?id=' + id;
    document.head.append(script);
    window.ym(id, 'init', {webvisor:false,clickmap:false,trackLinks:false,
      accurateTrackBounce:false, url:location.origin + location.pathname,
      referrer:document.referrer ? new URL(document.referrer).origin : ''});
  }
  function button(label, action) {
    const node = document.createElement('button');
    node.type = 'button';
    node.textContent = label;
    node.style.cssText = 'display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;width:auto;max-width:calc(100% - 8px);height:auto;min-height:44px;white-space:normal;overflow-wrap:anywhere;font:inherit;cursor:pointer;background:transparent;color:var(--ice);border:1px solid var(--line);border-radius:10px;padding:8px 14px;margin:6px 8px 0 0';
    node.onclick = action;
    panel.append(node);
  }
  function save(next) {
    const revoke = choice === 'yes' && next === 'no';
    choice = next;
    try { localStorage.setItem(key, next); } catch {}
    if (revoke && window.ym) window.ym(id, 'destruct');
    if (next === 'yes' && window.ym) { location.reload(); return; }
    start();
    render(false);
  }
  function render(open) {
    panel.replaceChildren();
    if (!open) {
      button(text + (choice === 'yes' ? (en ? ' · on' : ' · включена') : (en ? ' · off' : ' · выключена')), () => render(true));
      return;
    }
    panel.append(en ? 'Allow Yandex Metrica to use cookies to count visits and clicks on the launcher download link? No session replay. You can change your choice here anytime. ' :
      'Разрешить Яндекс Метрике использовать cookie для подсчёта посещений и кликов по ссылке на лаунчер? Запись сеансов отключена. Выбор можно изменить здесь в любой момент. ');
    const privacy = document.createElement('a');
    privacy.href = en ? 'https://yandex.com/legal/confidential/' : 'https://yandex.ru/legal/confidential/';
    privacy.textContent = en ? 'Yandex privacy policy' : 'Политика Яндекса';
    privacy.style.textDecoration = 'underline';
    panel.append(privacy, document.createElement('br'));
    button(en ? 'Allow' : 'Разрешить', () => save('yes'));
    button(en ? 'Decline' : 'Отказаться', () => save('no'));
  }
  document.addEventListener('click', event => {
    if (choice !== 'yes' || !window.ym) return;
    const link = event.target.closest('a[href]');
    if (link && link.origin === 'https://github.com' && link.pathname.endsWith('/PolarNight-Launcher.exe'))
      window.ym(id, 'file', link.href);
  });
  window.addEventListener('storage', event => {
    if ((event.key === key || event.key === null) && choice === 'yes' && event.newValue !== 'yes') {
      choice = 'no';
      if (window.ym) window.ym(id, 'destruct');
      render(false);
    }
  });
  render(!['yes','no'].includes(choice));
  start();
})();
