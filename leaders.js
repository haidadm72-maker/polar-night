// The table of leaders of the game: names and values come from its own service, as text only.
(() => {
  const root = document.querySelector('[data-leaders]');
  if (!root) return;
  const local = ['localhost','127.0.0.1'].includes(location.hostname) && new URLSearchParams(location.search).get('top');
  const address = local || 'https://polar-night-players.molsph.workers.dev/v1/top';
  const number = (v,digits) => v.toLocaleString('ru-RU',{minimumFractionDigits:digits,maximumFractionDigits:digits});
  const hours = v => v < 3600 ? number(Math.floor(v/60),0)+' мин' : number(v/3600,1)+' ч';
  const road = v => number(v/1000, v < 1e5 ? 1 : 0)+' км';
  const status = document.querySelector('[data-leaders-status]');
  function rows(list,format,from) {
    return list.map(([name,value],i) => {
      const li = document.createElement('li');
      const cells = [['i',String(from+i+1)],['span',name],['b',format(value)]].map(([tag,text]) => {
        const node = document.createElement(tag);
        node.textContent = text;
        return node;
      });
      cells[1].title = name;
      li.append(...cells);
      return li;
    });
  }
  function advert(name) {
    const compact = name.normalize('NFKC').toLowerCase().replace(/[\s\p{Cf}_*|]+/gu,'');
    return /:\/\/|www\.|(?:t\.me|telegram\.me|telegram\.dog|discord\.gg|vk\.com|youtu\.be)(?:\/|$)|joinchat|debugteams-/u.test(compact);
  }
  function show(box,list,format,empty) {
    const clean = Array.isArray(list) ? list.filter(r=>Array.isArray(r)&&typeof r[0]==='string'&&!advert(r[0])&&Number.isFinite(r[1])).slice(0,50) : [];
    const open = box.querySelector('details')?.open;
    if (!clean.length) {
      const p = document.createElement('p');
      p.textContent = empty;
      box.replaceChildren(p);
      return;
    }
    const first = document.createElement('ol');
    first.append(...rows(clean.slice(0,10),format,0));
    box.replaceChildren(first);
    if (clean.length > 10) {
      const more = document.createElement('details'), title = document.createElement('summary'), rest = document.createElement('ol');
      title.textContent = 'Показать ещё '+(clean.length-10);
      rest.append(...rows(clean.slice(10),format,10));
      more.open = Boolean(open);
      more.append(title,rest);
      box.append(more);
    }
  }
  let good = false;
  async function load() {
    if (document.hidden) return;
    try {
      const response = await fetch(address,{credentials:'omit',signal:AbortSignal.timeout(8000)});
      if (!response.ok) throw new Error(response.status);
      const data = await response.json();
      show(root.querySelector('[data-online]'),data.online,hours,'Пока никто не набрал минуты с друзьями. Стань первым!');
      show(root.querySelector('[data-road]'),data.road,road,'Пока никто не проехал и километра. Стань первым!');
      good = true;
      status.textContent = 'Обновлено в '+new Date().toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'});
    } catch (error) {
      console.warn('Таблица лидеров недоступна',error);
      status.textContent = good ? 'Нет связи, показаны прежние данные' : 'Таблица сейчас недоступна. Загляни позже.';
      if (!good) root.querySelectorAll('[data-online],[data-road]').forEach(box=>{ box.replaceChildren(); });
    }
  }
  load();
  setInterval(load,120000);
  document.addEventListener('visibilitychange',load);
})();
