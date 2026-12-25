"""Run from the gh-pages checkout with gh api --paginate --slurp output."""
import hashlib
import json
import re
import sys
from datetime import datetime
from html import escape
from pathlib import Path

BASE = 'https://haidadm72-maker.github.io/polar-night/'
GITHUB = 'https://github.com/haidadm72-maker/polar-night/releases/tag/v'


def read(name):
    return Path(name).read_text(encoding='utf-8')


def write(name, content):
    Path(name).write_bytes(content.encode('utf-8'))


def versioned(name):
    return name + '?v=' + hashlib.sha256(read(name).encode()).hexdigest()[:10]


def insert(page, section, body):
    start, end = f'<!--{section}-->', f'<!--end-{section}-->'
    if page.count(start) != 1 or page.count(end) != 1:
        raise ValueError(section)
    return page.split(start)[0] + start + '\n' + body + '\n' + end + page.split(end)[1]


def load_releases(path):
    rows = []
    for batch in json.loads(read(path)):
        for r in batch:
            if r['draft'] or r['prerelease'] or not r['published_at']:
                continue
            if not re.fullmatch(r'v[0-9]+\.[0-9]+', r['tag_name']):
                continue
            v = r['tag_name'][1:]
            assets = {a['name']: a for a in r['assets']}
            block = assets.get('blocks-' + v + '-1.bin', {})
            rows.append(dict(version=v, date=r['published_at'],
                             launcher=assets.get('PolarNight-Launcher.exe', {}).get('download_count', 0),
                             block=block.get('download_count'),
                             size=sum(a['size'] for name,a in assets.items() if name.endswith('.bin')),
                             body=(r['body'] or '').strip()))
    if not rows or len({r['version'] for r in rows}) != len(rows):
        raise ValueError('Incomplete release list')
    return sorted(rows, key=lambda r:r['date'], reverse=True)


rows = load_releases(sys.argv[1])
news = json.loads(read('news.json'))
snapshot = [{k:r[k] for k in ('version','date','launcher','block')} for r in rows]
write('releases.json', json.dumps(snapshot, separators=(',',':'))+'\n')
js = re.sub(r'releases\.json\?v=\w+',versioned('releases.json'),read('releases.js'))
write('releases.js',js)
home, archive = read('index.html'), read('updates.html')
urls = ['', 'updates.html']
cards = []
compact = []
pages = set()
header = archive[archive.index('<body>'):archive.index('  <main>')].replace(' aria-current="page"','')
footer = archive[archive.index('  <footer'):]


def page(file, title, desc, content, photo='', index=True):
    pages.add(file)
    if index:
        urls.append(file)
    robots = '' if index else '<meta name="robots" content="noindex,follow">'
    picture = f'<img class="scene" src="img/{photo}.webp" alt="Кадр из игры «Полярная ночь»">' if photo else ''
    image = f'img/{photo}.webp' if photo else 'img/share.jpg'
    write(file, f'''<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} — Полярная ночь</title>
<meta name="description" content="{escape(desc[:170])}">
{robots}
<link rel="canonical" href="{BASE}{file}">
<meta property="og:title" content="{escape(title)} — Полярная ночь">
<meta property="og:description" content="{escape(desc[:170])}">
<meta property="og:url" content="{BASE}{file}">
<meta property="og:image" content="{BASE}{image}">
<link rel="icon" href="img/flake.svg">
<link rel="stylesheet" href="{versioned('style.css')}">
<link rel="stylesheet" href="{versioned('guide.css')}">
<script defer src="{versioned('releases.js')}"></script>
<script defer src="{versioned('winter.js')}"></script>
</head>
{header}
<main class="wrap story">
<a href="./">← Полярная ночь</a>
<h1>{escape(title)}</h1>
{picture}
{content}
<div class="paths"><a href="./#install">Скачать игру для Windows →</a>
<a href="updates.html">История обновлений</a><a href="./#garage">Гараж</a></div>
</main>
{footer}''')


for i,r in enumerate(rows):
    v = r['version']
    date = datetime.fromisoformat(r['date'][:10]).strftime('%d.%m.%Y')
    photo = news['images'].get(v,'')
    title, desc = news['notes'].get(v, (f'Полярная ночь {v}', ''))
    if not desc and not r['body'].startswith('Файлы для лаунчера.'):
        desc = r['body'][:2000]
    size = f"Объём блоков игры в этом выпуске — {r['size']/1048576:.1f} МиБ." if r['size'] else ''
    file = f'v{v}.html'
    details = f'<p>{escape(desc)}</p>' if desc else ''
    if v in news.get('sources',{}):
        post = int(news['sources'][v])
        details += f'<a href="https://t.me/polarnight96/{post}">Полный разбор в Telegram ↗</a>'
    adjacent = ''.join(f'<a href="v{rows[j]["version"]}.html">{label} · {rows[j]["version"]}</a>'
                       for j,label in [(i+1,'Раньше'),(i-1,'Позже')] if 0 <= j < len(rows))
    page(file, f'Версия {v}' + (f' · {title}' if v in news['notes'] else ''),
         desc or f'Полярная ночь {v} от {date}. {size}',
         f'''<small>Обновление от {date}</small>{details}
<p>{size} Для установки актуальной версии перезапусти лаунчер. Скачивать блоки вручную не нужно.</p>
<a href="{GITHUB}{v}">Открыть релиз {v} на GitHub ↗</a>
<div class="paths">{adjacent}</div>''',photo, bool(desc))
    image = f'<img src="img/{photo or "aurora-small"}.webp" loading="lazy" alt="">'
    text = f'<small>v{v} · {date}</small><h3>{escape(title)}</h3>'
    if desc:
        text += '<p>'+escape(desc[:260])+('…' if len(desc)>260 else '')+'</p>'
    link = f'<a href="{file}">Подробнее о версии {v} →</a>'
    cards.append(f'<article id="v{v}">{image if photo else ""}<div>{text}{link} · <a href="{GITHUB}{v}">GitHub ↗</a></div></article>')
    if i<3:
        compact.append(f'<article>{image}<div>{text}{link}</div></article>')

for old in Path('.').glob('v*.html'):
    if re.fullmatch(r'v[0-9]+\.[0-9]+\.html',old.name) and old.name not in pages and 'class="wrap story"' in read(old):
        old.unlink()
if len(cards)>6:
    cards.insert(6, f'<details><summary>Предыдущие версии ({len(cards)-6})</summary>')
    cards.append('</details>')
archive = insert(archive,'news','\n'.join(cards))
home = insert(home,'news','\n'.join(compact))

cars = [
    ('bmw-e28','BMW E28','Ночная поездка из салона','cabin',
     'Начни с E28 и выбери вид из салона. На тёмном участке смотри туда, где освещённая часть дороги сходится с обочиной. Затем переключись на камеру сзади и сравни, насколько близко колёса проходят к снегу.',
     'Как проверить руль','На прямой плавно поверни руль в обе стороны и проследи за движением руля в салоне. Если Windows видит твой комплект как геймпад Xbox, попробуй настройку руля с педалями из версии 2.23.'),
    ('bmw-e34','BMW E34','Поездка со встречным движением','forest',
     'Соберите колонну из двух BMW. Один игрок берёт E34, второй — E28. Ведущий включает встречные машины. Вы оба увидите один и тот же поток, поэтому можно заранее предупреждать друг друга о встречных фарах.',
     'Как держаться вместе','Удерживай F2 для разговора. Если потерял напарника, нажми F8, чтобы вернуться к нему. На следующем участке поменяйтесь местами в колонне.'),
    ('bmw-e36','BMW E36','Две настройки физики на одном повороте','night',
     'Выбери E36 и проедь знакомый поворот на настройке «Как в оригинале». Запомни скорость на входе и место, где начинаешь поворот. Затем включи реальную физику в разделе «Игра» и повтори заезд.',
     'Что сравнить','Посмотри из салона, как поворачивается руль при заносе. С камеры сзади легче заметить, в какой момент задние колёса уходят в сторону. Для сравнения оставь время суток и погоду прежними.'),
    ('nissan-350z','Nissan 350Z','Купе в метели','blizzard',
     'На 350Z попробуй один и тот же участок под фонарями и в метель. Сначала проедь его с камерой сзади, затем посмотри из салона, на каком расстоянии различаешь край дороги.',
     'Как сменить погоду','В совместной поездке это делает ведущий прямо на ходу. Для спокойного сравнения отключите столкновения между игроками. Если машина уйдёт с трассы, снаружи будут видны колеи в глубоком снегу.')
]
links = ''.join(f'<a href="{slug}.html">{model}</a>' for slug,model,*_ in cars)
for slug,model,theme,photo,first,heading,second in cars:
    page(slug+'.html',model+' · '+theme,first,
         f'<h2>{theme}</h2><p>{first}</p><h2>{heading}</h2><p>{second}</p><a href="online.html">Как поехать с друзьями →</a>',photo)
page('online.html','Как играть с друзьями по сети','Мультиплеер «Полярной ночи» для четырёх игроков. Как создать поездку, подключиться по коду, включить голосовой чат и настроить столкновения.',
     '''<h2>1. Обновите игру</h2><p>Перезапустите лаунчер у каждого игрока. В одной поездке могут участвовать до четырёх человек. Если используете мод машины, установите один и тот же мод у всех.</p>
<h2>2. Передайте код друзьям</h2><p>Ведущий создаёт поездку в главном меню и отправляет друзьям код из шести знаков. Остальные выбирают подключение по коду. Для закрытой поездки отправляйте код лично.</p>
<h2>3. Настройте дорогу</h2><p>Ведущий может менять погоду, время суток и столкновения на ходу. Для совместного заезда со встречными автомобилями включите трафик. Машины в потоке общие для всех участников.</p>
<h2>Как связаться и вернуться в колонну</h2><p>Удерживай F2 для голосового чата или нажми T, чтобы написать сообщение. Громкость голосов меняется в настройках «Онлайн». Если отстал, нажми F8. После обрыва связи игра пробует вернуться в ту же поездку автоматически.</p>''','2.37')
home = insert(home,'guide',f'''    <section class="wrap guide" id="garage">
      <h2>Гараж</h2>
      <p class="summary">Выбери машину и попробуй один из четырёх заездов. Для поездки по сети собери до четырёх игроков по коду.</p>
      <div class="paths">{links}<a href="online.html">Как играть с друзьями →</a></div>
    </section>''')
faq = [
    ('Где скачать «Полярную ночь» бесплатно?', 'На этой странице нажми «Скачать бесплатно». Лаунчер установит игру и будет загружать обновления при запуске. Подписка для игры не нужна.'),
    ('Можно играть на телефоне?', 'Здесь доступна версия для ПК с Windows 10 или 11. Файл .exe не предназначен для Android и iPhone.'),
    ('Что нужно для запуска на ПК?', 'Нужны Windows 10 или 11, DirectX 12 и 5 ГБ свободного места. Для установки через лаунчер понадобится интернет.'),
    ('Сколько человек может ехать вместе?', 'До четырёх, включая ведущего. Создайте поездку и передайте друзьям код из шести знаков.'),
    ('Подойдёт ли руль с педалями?', 'Игра поддерживает руль с обратной связью и клавиатуру. В настройках игры можно настроить руль и педали.'),
    ('Как обновить игру?', 'Закрой игру и заново запусти лаунчер. Скачивать блоки с GitHub вручную не нужно.')
]
answers = '\n'.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q,a in faq)
home = insert(home,'faq',f'<section class="wrap questions" id="faq"><h2>Частые вопросы</h2>\n{answers}\n</section>')
videos = []
for slug,label,seconds in [('trailer','Трейлер игры',24),('drift','Ночной занос',8),('wheel','За рулём',6)]:
    videos.append({'@context':'https://schema.org','@type':'VideoObject','name':'Полярная ночь · '+label,
                   'thumbnailUrl':BASE+'img/'+slug+'.webp','contentUrl':BASE+'video/'+slug+'.mp4',
                   'duration':f'PT{seconds}S','uploadDate':'2026-12-25T05:01:53+03:00'})
home = insert(home,'videos','<script type="application/ld+json">'+json.dumps(videos,ensure_ascii=False)+'</script>')
for name,html in [('index.html',home),('updates.html',archive)]:
    for key,val in [('version',rows[0]['version']),('launcher',sum(r['launcher'] for r in rows)),('count',len(rows))]:
        html = re.sub(f'<strong data-{key}>[^<]*',f'<strong data-{key}>{val}',html)
    html = re.sub(r'<small data-status>[^<]*','<small data-status>Статистика GitHub',html)
    for asset in ['releases.js','site.js','guide.css']:
        html = re.sub(re.escape(asset)+r'(\?v=\w+)?(?=")',versioned(asset),html)
    write(name,html)
write('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+
      ''.join(f'  <url><loc>{BASE}{path}</loc></url>\n' for path in urls)+'</urlset>\n')
print(len(rows),'releases,',len(urls),'sitemap entries')
