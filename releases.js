const burger = document.querySelector('.burger');
const nav = document.querySelector('nav');
function setMenu(open) {
  nav.classList.toggle('open', open);
  burger.setAttribute('aria-expanded', String(open));
  burger.setAttribute('aria-label', open ? 'Закрыть меню' : 'Открыть меню');
}
burger.onclick = () => setMenu(!nav.classList.contains('open'));
nav.onclick = () => setMenu(false);
document.addEventListener('keydown', e => { if (e.key === 'Escape') setMenu(false); });

const notes = {
  '2.37': ['Боком навстречу', 'В поездку с друзьями можно включить встречные машины, одни на всех. Поездка втроём больше не обрывается, если у двоих нет связи между собой. На встречке появились лихачи, лес не пропадает после 20 километров, помощники вождения выключаются одной кнопкой.'],
  '2.36': ['Честная таблица лидеров', 'Часы онлайн идут, только когда ты за рулём: в паузе, в меню и на стоящей машине счёт останавливается. Маты в именах таблица запикивает.'],
  '2.35': ['Живой руль', 'В заносе руль в салоне крутится как настоящий: сам уходит в сторону заноса, проворачивается до упора и дрожит от колёс. Коробка больше не щёлкает передачами, пока колёса буксуют.'],
  '2.34': ['Отстрелы из глушителя', 'Раскрути мотор и отпусти газ: машина стреляет из глушителя. Хлопки настоящие, вырезаны из записей живых BMW. Громкость меняется в настройках звука.'],
  '2.33': ['Новое меню', 'Главное меню, пауза и настройки сделаны заново, понятнее стало и окно поездки с друзьями. После аварии игра пишет, во что ты врезался на самом деле, а свой результат в таблице лидеров виден сразу.'],
  '2.32': ['Таблица лидеров', 'Кто дольше всех катается с друзьями и кто проехал больше километров в одиночку. Открой «Лидеры» в главном меню, введи имя и нажми «Участвовать».'],
  '2.31': ['Онлайн ровнее и гора исправлений', 'Машины друзей едут плавнее, после обрыва игра сама возвращается в поездку. Ведущий меняет погоду и время на ходу, а у всех включена физика «Как в оригинале».'],
  '2.30': ['Моды в поездках и новая музыка', 'Если у вас с другом установлен один и тот же мод, вы увидите в поездке его машину. В магнитоле появились четыре трека, а сбитые столбы теперь видны всем.'],
  '2.29': ['Голос, чат и столкновения', 'Удерживай F2 для разговора или нажми T, чтобы написать в чат. При столкновении обе машины получают повреждения.'],
  '2.28': ['Журнал поездок', 'В журнале сохраняются совместные поездки. Если потерял друга на трассе, нажми F8, чтобы вернуться к нему.'],
  '2.27': ['Поездки с друзьями', 'Собери до четырёх игроков на одной дороге. Создай поездку в главном меню и отправь друзьям код из шести знаков.'],
  '2.26': ['Более плавная езда', 'Улучшили загрузку видеокарты между кадрами и работу ограничителя FPS. Изменения особенно заметны в 4K на «Ультра».'],
  '2.24': ['Поддержка DEXP Pro GT', 'Исправили ошибку, из-за которой игра не реагировала на поворот руля.'],
  '2.23': ['Настройка руля с педалями', 'Добавили настройку рулей, которые Windows определяет как геймпад Xbox.'],
  '2.20': ['Поддержка старых видеокарт', 'Добавили упрощённую графику для компьютеров, на которых игра раньше не запускалась.'],
  '2.18': ['Глубокий снег', 'Машина приминает сугробы днищем и оставляет колеи. При ударе снег разлетается в стороны.']
};
const images = {'2.37':'2.37','2.36':'2.36','2.35':'2.35','2.34':'2.34','2.33':'2.33','2.32':'2.32','2.31':'2.31-new-year','2.30':'2.30','2.29':'2.29','2.28':'cabin','2.27':'2.27','2.26':'2.26'};
const repo = 'haidadm72-maker/polar-night';
const dateFormat = new Intl.DateTimeFormat('ru-RU',{dateStyle:'long', timeZone:'UTC'});
const numbers = new Intl.NumberFormat('ru-RU');
function element(tag,text) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  return node;
}
function article({version,date},compact) {
  const row = element('article');
  const copy = element('div');
  if (images[version] || compact) {
    const image = element('img');
    image.src = 'img/' + (images[version] || 'aurora') + '.webp';
    image.alt = '';
    image.loading = 'lazy';
    row.append(image);
  }
  copy.append(element('small','v' + version + '  ·  ' + dateFormat.format(new Date(date))));
  const [title,description] = notes[version] || ['Полярная ночь ' + version];
  copy.append(element('h3',title));
  if (description) copy.append(element('p',description));
  const link = element('a',compact ? 'Подробнее →' : 'Релиз на GitHub ↗');
  link.href = compact ? 'updates.html#v' + version : 'https://github.com/' + repo + '/releases/tag/v' + version;
  row.id = 'v' + version;
  copy.append(link);
  row.append(copy);
  return row;
}
function renderReleases(data, live) {
  if (!data.length) return;
  const set = (key,value) => document.querySelector('[data-'+key+']').textContent = value;
  set('version',data[0].version);
  set('count',numbers.format(data.length));
  set('launcher',numbers.format(data.reduce((sum,r)=>sum+r.launcher,0)));
  if (live) set('status','Данные GitHub · ' + new Date().toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'}));
  const news = document.querySelector('[data-news]');
  const chart = document.getElementById('chart');
  if (!chart) {
    news.replaceChildren(...data.slice(0,3).map(r=>article(r,true)));
    return;
  }
  const bars = data.filter(r=>Number.isInteger(r.block)).slice(0,8);
  const max = Math.max(1,...bars.map(r=>r.block));
  chart.replaceChildren(...bars.map(r=>{
    const bar = element('div');
    const fill = element('i');
    fill.style.width = (100*r.block/max)+'%';
    bar.append(element('span','v'+r.version),fill,element('b',numbers.format(r.block)));
    return bar;
  }));
  const expanded = news.querySelector('details')?.open;
  news.replaceChildren(...data.slice(0,6).map(r=>article(r,false)));
  if (data.length>6) {
    const rest = element('details');
    rest.open = Boolean(expanded);
    rest.append(element('summary','Предыдущие версии ('+(data.length-6)+')'),...data.slice(6).map(r=>article(r,false)));
    news.append(rest);
  }
  if (/^#v[0-9.]+$/.test(location.hash)) {
    const target = document.getElementById(location.hash.slice(1));
    if (target?.closest('details')) target.closest('details').open = true;
    target?.scrollIntoView({behavior:'instant'});
  }
}
async function publicReleases() {
  const all = [];
  for (let page=1; ;page++) {
    const response = await fetch('https://api.github.com/repos/'+repo+'/releases?per_page=100&page='+page, {
      credentials:'omit', signal:AbortSignal.timeout(8000)
    });
    if (!response.ok) throw new Error('GitHub '+response.status);
    const list = await response.json();
    for (const r of list) {
      if (r.draft || r.prerelease || !r.published_at || !/^v\d+\.\d+$/.test(r.tag_name)) continue;
      const version = r.tag_name.slice(1);
      const count = name => r.assets.find(a=>a.name===name)?.download_count;
      all.push({version,date:r.published_at,launcher:count('PolarNight-Launcher.exe') || 0,block:count('blocks-'+version+'-1.bin')});
    }
    if (list.length<100) break;
  }
  return all.sort((a,b)=>Date.parse(b.date)-Date.parse(a.date));
}
async function startFeed() {
  try {
    const local = await fetch('releases.json?v=728475b6d2');
    if (local.ok) renderReleases(await local.json(),false);
  } catch (error) { console.warn('Снимок релизов недоступен',error); }
  try { renderReleases(await publicReleases(),true); }
  catch (error) { console.warn('Нет свежих данных GitHub',error); }
}
startFeed();
