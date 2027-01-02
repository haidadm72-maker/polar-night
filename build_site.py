"""Run from the gh-pages checkout with gh api --paginate --slurp output."""
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

BASE = 'https://pollarnight.com/'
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
            if not re.fullmatch(r'v[0-9]+(\.[0-9]+){1,2}', r['tag_name']):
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


# System requirements, one source for requirements.html, en.html, index.html, the answers and the structured data.
# '~' after a value: nobody measured it, shown as an estimate. The figures belong to SPEC_VERSION and are renewed by hand.
SPEC_VERSION = '2.51'
SPEC_CSS = """<style>
.specs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:26px 0 14px}
.spec{border:1px solid var(--line);border-radius:16px;background:#101e29;padding:20px 18px}
.story .spec h2,.story .spec h3{margin:0 0 6px;font:650 19px/1.3 var(--display);letter-spacing:-.035em}
.spec dl{margin:14px 0 0}
.spec dt{color:var(--dim);font-size:13px;margin-top:12px}
.spec dd{margin:2px 0 0;line-height:1.5;overflow-wrap:anywhere}
.story .spec p{line-height:1.5;color:var(--dim)}
.story .spec i{font-style:normal;font-size:12px;white-space:nowrap;color:#ffd28a;border:1px solid #ffd28a55;border-radius:6px;padding:0 5px}
.story .specNotes{margin:0;padding-left:20px;max-width:72ch;color:#d5e2ea;line-height:1.7}
.story .specNotes{list-style:disc}
.story .specNotes li{display:list-item;margin:9px 0;padding:0;font-size:16px;font-weight:500;line-height:1.7}
.story .specNotes li:before{content:none}
@supports(grid-template-rows:subgrid){@media(min-width:901px){.spec,.spec dl{display:grid;grid-template-rows:subgrid}.spec{grid-row:span 11;row-gap:0}.spec dl{grid-row:span 9;row-gap:0}}}
@media(max-width:900px){.specs{grid-template-columns:1fr}}
</style>"""
SPEC = {
    'ru': dict(mark='оценка', rows=['Картинка', 'Кадры в секунду', 'Windows', 'Процессор', 'Оперативная память', 'Видеокарта', 'Драйвер', 'Диск', 'Интернет'], levels=[
        ('Минимальные', 'Игра идёт, картинка простая', [
            '1920×1080, качество «Низкое», «Ускорение картинки» включено',
            'около 30–37. У игроков в среднем: RX 570 — 37, RX 470 — 29 на горном перевале (версия 2.43)',
            'Windows 10 (версия 1809 или новее) или Windows 11, 64 бита',
            'AMD FX-6300 или Intel Core i7-3770~',
            '8 ГБ~, файл подкачки Windows на «Автоматически»',
            'AMD Radeon RX 470 или RX 570 8 ГБ, NVIDIA GeForce GTX 1060 6 ГБ~',
            'Свежий с сайта AMD или NVIDIA. С драйвером AMD 26.20 игра вылетает',
            '5 ГБ свободно',
            'Для установки (около 2 ГБ), обновлений и входа в аккаунт']),
        ('Рекомендуемые', 'Для качества «Высокое» в 1080p', [
            '1920×1080, качество «Высокое», на картах RTX с DLSS и трассировкой лучей',
            '60 и больше~. У игроков в среднем в 1080p: GTX 1070 Ti — 69 без трассировки, RTX 5060 Ti — 97',
            'Windows 10 (22H2) или Windows 11, 64 бита',
            'AMD Ryzen 5 3600 или Intel Core i3-12100~. У игрока с FX-6300 и RTX 3060 на рекомендуемых 40–50 кадров',
            '16 ГБ. Сама игра берёт около 5 ГБ',
            'NVIDIA GeForce RTX 3060~ или AMD Radeon RX 6700 XT~, от 8 ГБ видеопамяти~',
            'Свежий с сайта NVIDIA или AMD',
            '5 ГБ свободно, лучше на SSD',
            'То же и ещё поездки с друзьями']),
        ('Максимальные', 'Для качества «Ультра» в 4K', [
            '3840×2160, «Ультра»: каждый луч света рассчитан, DLSS Ray Reconstruction',
            'около 60. Замер: 15,5 мс на кадр на RTX 4080 SUPER, версия 2.26',
            'Windows 10 (22H2) или Windows 11, 64 бита',
            'AMD Ryzen 7 7800X3D или Intel Core i7-13700K~. Замер сделан на Ryzen 9 7950X3D',
            '16 ГБ~, с браузером и записью видео удобнее 32 ГБ~',
            'NVIDIA GeForce RTX 4080 SUPER 16 ГБ. На AMD и Intel «Ультра» пробная, нужна карта с трассировкой лучей',
            'NVIDIA 537.2 или новее',
            '5 ГБ свободно, лучше на SSD',
            'То же и ещё поездки с друзьями'])]),
    'en': dict(mark='estimate', rows=['Picture', 'Frames per second', 'Windows', 'Processor', 'Memory (RAM)', 'Graphics card', 'Driver', 'Disk', 'Internet'], levels=[
        ('Minimum', 'The game runs with a simple picture', [
            '1920×1080, Low quality, upscaling on',
            'about 30–37. Players’ averages: RX 570 — 37, RX 470 — 29 on the mountain pass (version 2.43)',
            'Windows 10 (version 1809 or newer) or Windows 11, 64-bit',
            'AMD FX-6300 or Intel Core i7-3770~',
            '8 GB~, Windows page file set to automatic',
            'AMD Radeon RX 470 or RX 570 8 GB, NVIDIA GeForce GTX 1060 6 GB~',
            'A current one from AMD or NVIDIA. The game crashes with AMD driver 26.20',
            '5 GB free',
            'For the installation (about 2 GB), updates and signing in']),
        ('Recommended', 'For High quality at 1080p', [
            '1920×1080, High quality, with DLSS and ray tracing on RTX cards',
            '60 or more~. Players’ averages at 1080p: GTX 1070 Ti — 69 without ray tracing, RTX 5060 Ti — 97',
            'Windows 10 (22H2) or Windows 11, 64-bit',
            'AMD Ryzen 5 3600 or Intel Core i3-12100~. A player with an FX-6300 and an RTX 3060 gets 40–50 frames at the recommended level',
            '16 GB. The game itself takes about 5 GB',
            'NVIDIA GeForce RTX 3060~ or AMD Radeon RX 6700 XT~, 8 GB of video memory or more~',
            'A current one from NVIDIA or AMD',
            '5 GB free, preferably on an SSD',
            'The same, plus trips with friends']),
        ('Maximum', 'For Ultra quality at 4K', [
            '3840×2160, Ultra: path tracing with DLSS Ray Reconstruction',
            'about 60. Measured: 15.5 ms per frame on an RTX 4080 SUPER, version 2.26',
            'Windows 10 (22H2) or Windows 11, 64-bit',
            'AMD Ryzen 7 7800X3D or Intel Core i7-13700K~. Measured on a Ryzen 9 7950X3D',
            '16 GB~, 32 GB~ is more comfortable with a browser and video recording',
            'NVIDIA GeForce RTX 4080 SUPER 16 GB. On AMD and Intel Ultra is a trial and needs a card with ray tracing',
            'NVIDIA 537.2 or newer',
            '5 GB free, preferably on an SSD',
            'The same, plus trips with friends'])]),
}
SPEC_DATA = {   # schema.org, the same figures as in the table
    'ru': dict(processorRequirements='Минимум: AMD FX-6300 или Intel Core i7-3770 (оценка). Рекомендуется: AMD Ryzen 5 3600 или Intel Core i3-12100 (оценка)',
               memoryRequirements='Минимум 8 ГБ (оценка), рекомендуется 16 ГБ', storageRequirements='5 ГБ',
               softwareRequirements='Windows 10 (1809) или 11, 64 бита, DirectX 12. Видеокарта: минимум AMD Radeon RX 470 или NVIDIA GeForce GTX 1060 6 ГБ (оценка), рекомендуется NVIDIA GeForce RTX 3060 (оценка)'),
    'en': dict(processorRequirements='Minimum: AMD FX-6300 or Intel Core i7-3770 (estimate). Recommended: AMD Ryzen 5 3600 or Intel Core i3-12100 (estimate)',
               memoryRequirements='8 GB minimum (estimate), 16 GB recommended', storageRequirements='5 GB',
               softwareRequirements='Windows 10 (1809) or 11, 64-bit, DirectX 12. Graphics card: AMD Radeon RX 470 or NVIDIA GeForce GTX 1060 6 GB minimum (estimate), NVIDIA GeForce RTX 3060 recommended (estimate)'),
}


def spec_table(lang, tag='h2'):
    q = SPEC[lang]
    mark = f' <i>{q["mark"]}</i>'
    return '<div class="specs">' + ''.join(
        f'<section class="spec"><{tag}>{name}</{tag}><p>{about}</p><dl>'
        + ''.join(f'<div><dt>{key}</dt><dd>{re.sub(r"(?<=[0-9]) (?=ГБ|GB|мс|ms)", " ", escape(value)).replace("~", mark)}</dd></div>' for key,value in zip(q['rows'], values, strict=True))
        + '</dl></section>' for name,about,values in q['levels']) + '</div>'


def sign(html):
    html = html.split('<main', 1)[-1].split('</main>', 1)[0]
    html = re.sub(r'<script\b.*?</script>|<strong data-\w+>.*?</strong>|<small data-status>.*?</small>|<div class="paths">.*?</div>', '', html, flags=re.S)
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html)).strip()


before = {p.name: sign(read(p)) for p in Path('.').glob('*.html')}
dates = dict(re.findall(r'<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>', read('sitemap.xml')))


def lastmod(path):
    if path == 'android/':
        return ''  # Published independently, no inferred date from archive rebuilds.
    name = path or 'index.html'
    day = (datetime.now(timezone.utc).strftime('%Y-%m-%d') if before.get(name) != sign(read(name)) else dates.get(BASE + path))
    return f'<lastmod>{day}</lastmod>' if day else ''


rows = load_releases(sys.argv[1])
news = json.loads(read('news.json'))
snapshot = [{k:r[k] for k in ('version','date','launcher','block')} for r in rows]
write('releases.json', json.dumps(snapshot, separators=(',',':'))+'\n')
js = re.sub(r'releases\.json\?v=\w+',versioned('releases.json'),read('releases.js'))
write('releases.js',js)
home, archive = read('index.html'), read('updates.html')
for old,new in [   # written by hand in index.html, found again on every run
        (r'(<h2 id="setup">[^<]*</h2>\s*<p>).*?(?=</p>)',
         r'\g<1>Минимум: Windows 10 или 11, видеокарта уровня Radeon RX 470, 8 ГБ памяти (оценка) и 5 ГБ на диске. Для высокого качества советуем 16 ГБ памяти и GeForce RTX 3060 (оценка). <a href="requirements.html">Все требования</a>'),
        (r'около [0-9,]+ ГБ трафика', 'около 2 ГБ трафика'),
        (r'(<script type="application/ld\+json">\n)(\{.*?\})(?=\n  </script>)',
         lambda m: m[1] + json.dumps((lambda d: d | {'mainEntity': d['mainEntity'] | SPEC_DATA['ru']})(json.loads(m[2])), ensure_ascii=False, indent=2))]:
    home, found = re.subn(old, new, home, count=1, flags=re.S)
    if not found:
        print('::warning::requirements: a place in index.html was not found:', old[:40])
urls = ['', 'updates.html']
if Path('android/index.html').is_file():
    urls.append('android/')
cards = []
compact = []
pages = set()
header = archive[archive.index('<body>'):archive.index('  <main>')].replace(' aria-current="page"','')
footer = archive[archive.index('  <footer'):]


def page(file, title, desc, content, photo='', index=True, video=None, head=''):
    pages.add(file)
    bottom = '<a href="guide.html">Первый заезд →</a>' if file == 'download.html' else '<a href="download.html">Скачать игру для Windows →</a>'
    urls.append(file)   # every page may be found, the small old versions too (user, 28.12)
    robots = ''
    picture = f'<img class="scene" src="img/{photo}.webp" alt="Кадр из игры «Полярная ночь»">' if photo else ''
    image = f'img/{photo}.webp' if photo else 'img/share.jpg'
    back = '<a href="./">← Полярная ночь</a>' if not video else ''
    video_meta = ''
    if video:
        image = video['thumbnailUrl'].removeprefix(BASE)
        video_meta = ('<meta property="og:type" content="video.other">\n'
                      '<script type="application/ld+json">' + json.dumps(video, ensure_ascii=False) + '</script>')
    write(file, f'''<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} — Полярная ночь</title>
<meta name="description" content="{escape(desc[:170])}">
{robots}{video_meta}{head}
<link rel="canonical" href="{BASE}{file}">
<meta property="og:title" content="{escape(title)} — Полярная ночь">
<meta property="og:description" content="{escape(desc[:170])}">
<meta property="og:url" content="{BASE}{file}">
<meta property="og:image" content="{BASE}{image}">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon.png">
<link rel="apple-touch-icon" sizes="192x192" href="/favicon.png">
<link rel="stylesheet" href="{versioned('style.css')}">
<link rel="stylesheet" href="{versioned('guide.css')}">
<script defer src="{versioned('analytics.js')}"></script>
<script defer src="{versioned('releases.js')}"></script>
<script defer src="{versioned('winter.js')}"></script>
</head>
{header}
<main class="wrap story">
{back}
<h1>{escape(title)}</h1>
{picture}
{content}
<div class="paths">{bottom}
<a href="updates.html">История обновлений</a><a href="./#garage">Гараж</a><a href="midnight-pass.html">MIDNIGHT PASS</a><a href="faq.html">Помощь</a><a href="mobile.html">Android · Альфа</a></div>
</main>
{footer}''')


# Keep published changelogs independent of binary retention. Only the public
# release feed supplies downloads, counters and the current launcher version.
history = json.loads(read(Path(__file__).with_name('history.json')))
public = {r['version']: r for r in rows}
versions = sorted(public.keys() | history.keys(),
                  key=lambda v: tuple(map(int, v.split('.'))), reverse=True)
for i, v in enumerate(versions):
    note = history.get(v)
    r = public.get(v)
    date = ((datetime.fromisoformat(r['date'][:19]) + timedelta(hours=3)).strftime('%d.%m.%Y')
            if r else note['archive_date'])
    photo = news['images'].get(v,'')
    title, desc = news['notes'].get(v, (f'Полярная ночь {v}', ''))
    if note:
        title = note['title']
        desc = next(line for line in note['lines'] if not line.startswith('## '))
    if r and not desc and not r['body'].startswith('Файлы для лаунчера.'):
        desc = r['body'][:2000]
    size = f"Объём блоков игры в этом выпуске — {r['size']/1048576:.1f} МиБ." if r and r['size'] else ''
    file = f'v{v}.html'
    details = f'<p>{escape(desc)}</p>' if desc else ''
    if note:
        details = ''.join(f'<h2>{escape(line[3:])}</h2>' if line.startswith('## ')
                          else f'<p>{escape(line)}</p>' for line in note['lines'])
    if Path(f'full/{v}.html').exists():
        details = read(f'full/{v}.html')
    if v in news.get('sources',{}):
        post = int(news['sources'][v])
        details += f'<a href="https://t.me/polarnight96/{post}">Полный разбор в Telegram ↗</a>'
    release_link = (f'<a href="{GITHUB}{v}">Открыть релиз {v} на GitHub ↗</a>'
                    if r else '<p>Архивная версия. Для игры используй актуальную сборку.</p>')
    github_link = f' · <a href="{GITHUB}{v}">GitHub ↗</a>' if r else ''
    adjacent = ''.join(f'<a href="v{versions[j]}.html">{label} · {versions[j]}</a>'
                       for j,label in [(i+1,'Раньше'),(i-1,'Позже')] if 0 <= j < len(versions))
    page(file, f'Версия {v}' + (f' · {title}' if note or v in news['notes'] else ''),
         desc or f'Полярная ночь {v} от {date}. {size}',
         f'''<small>Обновление от {date}</small>{details}
<p>{size} Для установки актуальной версии перезапусти лаунчер. Скачивать блоки вручную не нужно.</p>
{release_link}
<div class="paths">{adjacent}</div>''',photo, bool(desc))
    image = f'<img src="img/{photo or "aurora-small"}.webp" loading="lazy" alt="">'
    text = f'<small>v{v} · {date}</small><h3>{escape(title)}</h3>'
    if desc:
        text += '<p>'+escape(desc[:260])+('…' if len(desc)>260 else '')+'</p>'
    link = f'<a href="{file}">Подробнее о версии {v} →</a>'
    cards.append(f'<article id="v{v}">{image if photo else ""}<div>{text}{link}{github_link}</div></article>')
    if r and r in rows[:3]:
        compact.append(f'<article>{image}<div>{text}{link}</div></article>')

for old in Path('.').glob('v*.html'):
    if re.fullmatch(r'v[0-9]+(\.[0-9]+){1,2}\.html',old.name) and old.name not in pages and 'class="wrap story"' in read(old):
        # published once = stays for ever: only the link to the release that is gone is taken out
        kept = re.sub(r'<a href="' + re.escape(GITHUB) + r'[^"]*">Открыть релиз[^<]*</a>', '<p>Архивная версия. Для игры используй актуальную сборку.</p>', read(old))
        write(old, kept)
        v = old.name[1:-5]
        name = re.search(r'<h1>(.*?)</h1>', kept)[1]
        at = sum(tuple(map(int, x.split('.'))) > tuple(map(int, v.split('.'))) for x in versions)
        versions.insert(at, v)
        cards.insert(at, f'<article id="v{v}"><div><small>v{v}</small><h3>{name}</h3><a href="{old.name}">Подробнее о версии {v} →</a></div></article>')
        pages.add(old.name)
        urls.append(old.name)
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
         f'<h2>{theme}</h2><p>{first}</p><h2>{heading}</h2><p>{second}</p><a href="online.html">Как поехать с друзьями →</a><h2>Другие машины</h2><div class="paths">{links}</div>',photo)
page('midnight-pass.html','MIDNIGHT PASS · Гонка по японскому перевалу','Режим MIDNIGHT PASS в «Полярной ночи»: гонка по японскому горному перевалу на Mazda RX-7 и Nissan Skyline GT-R R33. Как начать, какие трассы и погода.',
     '''<p>Дорога длиной 1,9 км идёт с горы вниз, на ней две шпильки. Выбери от одного до трёх соперников или езжай один.</p>
<h2>Как начать</h2><p>В лаунчере включи «MIDNIGHT PASS» вверху окна и нажми «Играть» или выбери режим в главном меню игры.</p>
<h2>Трасса и погода</h2><p>Есть зимний и летний перевал. На летнем бывает ясно, туман, дождь или ливень. Можно выбрать гонку или бесконечную дорогу. Время тоже на выбор: ночь, утро или день. Картинку можно сделать чистой или как с видеокассеты 90-х.</p>
<h2>Машины</h2><p>Mazda RX-7 и Miata, Nissan Skyline GT-R R32 и R33, Silvia S14, 300ZX, Toyota Supra и AE86, у каждой свой салон и приборы. Остальные машины гаража тоже доступны, в этом режиме у них японские номера.</p>
<h2>Дрифт</h2><p>На клавиатуре и геймпаде помощник держит угол весь поворот и сам переводит машину в занос в следующем. С настоящим рулём всё в твоих руках. <a href="watch-touge.html">Посмотреть занос на видео →</a></p>
<img class="scene" src="img/s14.webp" loading="lazy" alt="Nissan Silvia S14 в заносе на летнем перевале">
<img class="scene" src="img/pass-r33.webp" loading="lazy" alt="Nissan Skyline GT-R R33 на ночном перевале">
<img class="scene" src="img/pass-cabin.webp" loading="lazy" alt="Салон Mazda RX-7 с правым рулём">''','pass-winter')
page('avalanche.html','Лавина · Режим для друзей','Режим «Лавина» в «Полярной ночи»: сзади идёт стена снега, а последний за рулём побеждает. Для поездки на 2–4 игроков.',
     '''<p>Сзади идёт стена снега, валит лес и гасит фонари. Кого накрыло, садится пассажиром к тому, кто впереди. Последний за рулём побеждает.</p>
<h2>Как начать</h2><p>Создай <a href="online.html">поездку с друзьями</a> на 2–4 игроков. Ведущий нажимает «Лавина» в меню поездки. У всех должна быть одна версия игры и машины, в которых хватит мест.</p>
<h2>Что мешает</h2><p>Чем больше пассажиров, тем тяжелее машина. Дорогу сужает снег, на пути падают ели, а под конец приходят темнота и метель.</p>
<img class="scene" src="img/driver.webp" loading="lazy" alt="Водитель в раллийном шлеме за рулём BMW">''','avalanche')
page('online.html','Как играть с друзьями по сети','Мультиплеер «Полярной ночи» до десяти игроков. Как создать поездку, подключиться по коду, включить голосовой чат и настроить столкновения.',
     '''<h2>1. Обновите игру</h2><p>Перезапустите лаунчер у каждого игрока. В одной поездке могут участвовать до десяти человек, и у всех должна быть одна версия игры. Если у друга мод, которого у тебя нет, ты увидишь похожую машину и пометку «(мод)».</p>
<h2>2. Передайте код друзьям</h2><p>Ведущий создаёт поездку в главном меню и отправляет друзьям код из шести знаков. Остальные выбирают подключение по коду. Для закрытой поездки отправляйте код лично.</p>
<h2>3. Настройте дорогу</h2><p>Ведущий может менять погоду, время суток и столкновения на ходу. Для совместного заезда со встречными автомобилями включите трафик. Машины в потоке общие для всех участников.</p>
<h2>Как связаться и вернуться в колонну</h2><p>Удерживай F2 для голосового чата или нажми T, чтобы написать сообщение. Громкость голосов меняется в настройках «Онлайн». Если отстал, нажми F8. После обрыва связи игра пробует вернуться в ту же поездку автоматически.</p>
<h2>Режим для друзей</h2><p>В поездке на 2–4 игроков ведущий может запустить <a href="avalanche.html">«Лавину»</a>.</p>''','2.37')
launcher = re.search(r'class="primary" href="(https://github[.]com/haidadm72-maker/polar-night/releases/download/[^"]+/PolarNight-Launcher[.]exe)"', home)[1]
help_links = {"download": "Скачать игру", "requirements": "Системные требования", "guide": "Первый заезд",
              "mobile": "Android · Альфа", "faq": "Помощь", "en": "English"}
help_nav = ''.join(f'<a href="{slug}.html">{label}</a>' for slug,label in help_links.items())
home = insert(home,'guide',f'''    <section class="wrap guide" id="garage">
      <h2>Гараж</h2>
      <p class="summary">Выбери машину и попробуй один из четырёх заездов. Для поездки по сети собери до десяти игроков по коду.</p>
      <div class="paths"><a href="midnight-pass.html">Режим MIDNIGHT PASS →</a><a href="avalanche.html">Режим «Лавина» →</a>{links}<a href="online.html">Как играть с друзьями →</a></div>
      <h2>Об игре</h2><div class="paths">{help_nav}</div>
    </section>''')
faq = [
    ('Где скачать «Полярную ночь» бесплатно?', 'На этой странице нажми «Скачать бесплатно». Лаунчер установит игру и будет загружать обновления при запуске. Подписка для игры не нужна.'),
    ('Можно играть на телефоне?', 'Для Android доступна <a href="android/">альфа-версия в формате APK</a>. Версии для iPhone пока нет.'),
    ('Что нужно для запуска на ПК?', 'Минимум: 64-битная Windows 10 или 11, видеокарта с DirectX 12 уровня Radeon RX 470, 8 ГБ памяти (оценка) и 5 ГБ на диске. Для установки и входа нужен интернет. <a href="requirements.html">Минимальные, рекомендуемые и максимальные требования</a>.'),
    ('Сколько человек может ехать вместе?', 'До десяти, включая ведущего. В режиме «Лавина» — от двух до четырёх. Создайте поездку и передайте друзьям код из шести знаков.'),
    ('Подойдёт ли руль с педалями?', 'Игра поддерживает руль с обратной связью и клавиатуру. В настройках игры можно настроить руль и педали.'),
    ('Как обновить игру?', 'Закрой игру и в лаунчере нажми «Проверить обновления» → «Обновить». Если кнопка не появилась, полностью закрой лаунчер и открой его снова.'),
    ('Windows удалила старый лаунчер. Что делать?', 'Скачай лаунчер 27 на этой странице и укажи прежнюю папку игры. Лаунчер 26 Windows блокирует. Новый не читает номера диска и материнской платы, и 29 декабря 2026 Microsoft проверила его и сняла блокировку. Отключать защиту и добавлять исключения не нужно. Если Windows ругается и на новый, обнови базы Защитника и скачай файл ещё раз.'),
    ('Почему при входе пишут про читы и нет кнопки «ОК»?', 'Это текст пользовательского соглашения. Само окно не означает, что тебя забанили. В лаунчере 23 кнопка «ОК» была невидимой. Обнови лаунчер, прочитай условия и нажми «ОК», если согласен. Вход продолжится через выбранный сервис.')
]
answers = '\n'.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q,a in faq)
home = insert(home,'faq',f'<section class="wrap questions" id="faq"><h2>Частые вопросы</h2>\n{answers}\n</section>')
page('download.html','Скачать Polar Night бесплатно на ПК',
     'Официальный лаунчер «Полярной ночи» для Windows 10 и 11. Как проверить файл, установить игру и получить обновления.',
     f'''<p>Для установки нужен один файл — PolarNight-Launcher.exe. Игра бесплатная. Регистрация на GitHub и подписка на канал не нужны.</p>
<div class="paths"><a href="{launcher}">Скачать лаунчер для Windows ↓</a><a href="requirements.html">Проверить требования</a><a href="android/">Android · Альфа</a></div>
<h2>Как проверить скачанный файл</h2>
<p>Кнопка ведёт в официальный репозиторий haidadm72-maker/polar-night на GitHub. Лаунчер 27 проверила Microsoft: 29 декабря 2026 блокировка снята. Цифровой подписи Windows у него пока нет. До запуска <a href="./#check">сверь SHA-256 с опубликованным значением</a>. Если хеш отличается или антивирус сообщает об угрозе, не запускай файл.</p>
<h2>Установка и обновление</h2>
<p>Выбери папку с 5 ГБ свободного места и нажми «Установить». Оставь подключение к интернету включённым до конца загрузки. Файлы .bin и .manifest лаунчер скачает сам.</p>
<p>Игра уже установлена? Закрой игру и в лаунчере нажми «Проверить обновления» → «Обновить». Если кнопка не появилась, полностью закрой лаунчер и открой его снова.</p>
<h2>Как вернуть кнопку «ОК»</h2>
<p>Кнопку вернули в лаунчере 24, в новом она тоже есть. Если обновление недоступно, скачай лаунчер по кнопке выше. Переустанавливать игру не нужно.</p>''')
game_ref = {'@context': 'https://schema.org', '@type': 'WebPage', 'url': BASE + 'requirements.html', 'inLanguage': 'ru',
            'name': 'Системные требования Polar Night',
            'mainEntity': {'@type': 'VideoGame', '@id': BASE + '#game', 'name': 'Полярная ночь', 'alternateName': 'Polar Night', 'url': BASE,
                           'gamePlatform': 'PC', 'operatingSystem': 'Windows 10, Windows 11', 'applicationCategory': 'GameApplication', **SPEC_DATA['ru']}}
page('requirements.html','Системные требования Polar Night',
     'Минимальные, рекомендуемые и максимальные требования «Полярной ночи» для ПК: видеокарта, процессор, память, место на диске и частота кадров.',
     f'''<p>Требования для версии {SPEC_VERSION}. <a href="en.html#requirements" lang="en" hreflang="en">In English →</a></p>
{spec_table('ru')}
<p>Пометка «оценка» значит, что на таком железе мы игру не замеряли. Частоту кадров у игроков посчитали по журналам игры за всю поездку вместе с меню. Их настройки графики в журналах не указаны.</p>
<h2>Для чего нужна карта RTX</h2><p>Для DLSS и проверенной «Ультры». На картах AMD и Intel с трассировкой лучей «Ультра» работает в пробном режиме. На остальных картах есть качество от «Низкого» до «Максимума» и своё ускорение картинки. Трассировка лучей на «Высоком» и «Максимуме» включается, если её поддерживает карта. «Ультру» на других картах RTX и в других разрешениях мы не замеряли.</p>
<h2>Если видеокарта старая или слабая</h2><ul class="specNotes">
<li>На картах без новых шейдеров игра сама включает упрощённый режим: качество «Низкое» или «Среднее», без трассировки лучей.</li>
<li>4 ГБ видеопамяти хватает: на ноутбучной RTX 3050 с 4 ГБ игрок ездил 44 минуты. Лучше 6 ГБ и больше.</li>
<li>Не рассчитывай на GeForce GT 1030, GT 520M, Radeon R7 240 и R7 350, а также на графику внутри процессора. По отчётам игроков, на них игра вылетала или оставалась на чёрном экране.</li>
<li>На Intel Arc подтверждённых поездок пока нет.</li>
<li>Если кадров мало, открой «Настройки» → «Графика», выбери качество «Низкое» и лес «Лёгкий».</li></ul>
<h2>Диск и первый запуск</h2><p>Игра занимает около 2 ГБ. Ещё столько же нужно на время обновления, поэтому держи свободными 5 ГБ. Моды занимают место отдельно. SSD необязателен, но с ним загрузка быстрее. Первый запуск после установки или обновления может идти минуту-две: игра готовит шейдеры.</p>
<h2>Руль и VR</h2><p>Хватит клавиатуры. Геймпад и руль с педалями можно подключить по желанию. Шлем VR тоже необязателен. Режим VR пробный, с видом из салона, на настоящем шлеме мы его ещё не проверяли.</p>
<h2>Как проверить свой компьютер</h2><p>Нажми Win + R, введи dxdiag и нажми Enter. На вкладке «Система» посмотри версию Windows, процессор, объём оперативной памяти и версию DirectX. На вкладке «Экран» найди модель видеокарты, её память и версию драйвера. Свободное место покажет «Этот компьютер» в проводнике.</p>''',
     head=SPEC_CSS + '\n<script type="application/ld+json">' + json.dumps(game_ref, ensure_ascii=False) + '</script>')
page('guide.html','Первый заезд в Polar Night',
     'Как начать поездку в «Полярной ночи», настроить управление и вернуться к друзьям на зимней трассе.',
     '''<h2>Сначала проверь управление</h2><p>Открой настройки управления и посмотри назначения газа, тормоза, ручника и смены камеры. Если играешь с рулём, проверь направление поворота и отклик обеих педалей до выезда.</p>
<h2>Почувствуй сцепление</h2><p>Начни одиночную поездку на <a href="bmw-e36.html">BMW E36</a>. На прямом участке разгонись и плавно затормози. Запомни, сколько места заняла остановка. Перед следующим поворотом сбрось скорость заранее и добавляй газ, когда машина выровняется.</p>
<h2>Как вернуться к друзьям</h2><p>В <a href="online.html">сетевой поездке</a> удерживай F2 для голосового чата или нажми T для сообщения. Если потерял колонну, нажми F8.</p>''','cabin')
page('mobile.html','Полярная ночь на телефоне',
     'Скачать альфа-версию для Android и узнать, как установить игру и войти через аккаунт ПК.',
     '''<div class="paths"><a href="android/">Скачать APK для Android · Альфа →</a></div>
<p>Понадобятся Android 10 или новее, 64-битное устройство с Vulkan 1.1 и интернет для входа. Сборки для iPhone пока нет.</p>
<h2>Если уже играешь на ПК</h2><p>Выбери тот же способ входа. Официальный пробег и время онлайн загружаются автоматически. Для локальных данных доступен импорт файла с ПК. Инструкция по установке и обновлению есть <a href="android/">на странице Android</a>.</p>''')
page('faq.html','Помощь игрокам Polar Night',
     'Почему лаунчер и игра имеют разные версии, как проверить загрузку, подключиться к друзьям и настроить звук.',
     '''<h2>Потянет ли игру мой компьютер?</h2><p>Для низкого качества в 1080p нужна видеокарта уровня Radeon RX 470 и 8 ГБ памяти (оценка). Для высокого советуем 16 ГБ и GeForce RTX 3060 (оценка). Сравни свой компьютер с <a href="requirements.html">таблицей требований</a>.</p>
<h2>Почему при входе пишут про читы и нет кнопки «ОК»?</h2><p>Это предупреждение в соглашении. Само окно не означает бан. В лаунчере 24 вернули кнопку «ОК». Закрой игру и нажми «Проверить обновления» → «Обновить» или <a href="download.html">скачай новый лаунчер</a>. После обновления прочитай условия и нажми «ОК», если согласен.</p>
<h2 id="live">Как считаются игроки онлайн?</h2><p>«Сейчас играют» показывает, сколько игроков с включённой статистикой запускали игру или были в ней за последние шесть минут. Открытый лаунчер сам по себе не учитывается.</p>
<p>«Играют вместе» — оценка по последним событиям сервера поездок. Считаем участников комнат, где есть хотя бы два человека. Источники разные, поэтому складывать числа не нужно. Страница обновляет данные раз в минуту. Прочерк означает, что данных пока нет.</p>
<h2>Почему скачивается старый релиз?</h2><p>Номер в адресе на GitHub относится к лаунчеру. Запусти его для обновления и сравни версию установленной игры с <a href="updates.html">историей версий</a>.</p>
<h2>Нашёл копию игры со сбором денег. Это обязательно?</h2><p>Нет. Игра доступна бесплатно на <a href="download.html">официальной странице загрузки</a>. Для установки не нужно оплачивать публикацию игры в Steam.</p>
<h2>Почему друг не может подключиться?</h2><p>Сравните версии игры, проверьте код из шести знаков и набор модов. В одной поездке помещаются до десяти игроков вместе с ведущим. <a href="online.html">Инструкция для ведущего и гостей</a>.</p>
<h2>Почему я слышу мотор, но не слышу друзей?</h2><p>Проверь громкость голосов в настройках «Онлайн» и устройство вывода в разделе «Звук». Попроси друга удерживать F2 во время разговора.</p>''')
en_header = header
for ru,en in [('Навигация','Navigation'),('Видео','Trailer'),('./#media','watch-trailer.html'),('Галерея','Gallery'),
              ('Лидеры','Rankings'),('Обновления','Updates (RU)'),('Установка','Install'),('./#install','#install'),
              ('Поддержать','Support'),('Открыть меню','Open menu'),('Официальный Telegram-канал Полярной ночи','Official Telegram channel'),('TikTok Полярной ночи','Polar Night on TikTok')]:
    en_header = en_header.replace(ru,en)
alternates = '\n'.join(line.strip() for line in home.splitlines() if 'rel="alternate" hreflang=' in line)
urls.append('en.html')
# Reuse the game identity and verified distribution links across locales.
schema = json.loads(home.split('<script type="application/ld+json">', 1)[1].split('</script>', 1)[0])
schema.update(url=BASE+'en.html', inLanguage='en', name='Polar Night — Official Winter Driving Game for PC')
schema['mainEntity'].update(name='Polar Night', alternateName='Полярная ночь', genre='Driving simulation',
                            description='Drive through snowy forests in a free Windows driving simulator for one to ten players.', **SPEC_DATA['en'])

write('en.html',f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{schema["name"]}</title>
<meta property="og:site_name" content="Polar Night">
<meta property="og:type" content="website">
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
<meta name="description" content="Download Polar Night from the official site. Drive through snowy forests alone or with up to nine friends on a winter road under the northern lights.">
<link rel="canonical" href="{BASE}en.html">
{alternates}
<meta property="og:title" content="Polar Night — Official PC game">
<meta property="og:image" content="{BASE}img/share.jpg">
<meta property="og:url" content="{BASE}en.html">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon.png">
<link rel="apple-touch-icon" sizes="192x192" href="/favicon.png">
<link rel="stylesheet" href="{versioned('style.css')}">
<link rel="stylesheet" href="{versioned('guide.css')}">
<script defer src="{versioned('analytics.js')}"></script>
<script defer src="{versioned('releases.js')}"></script>
{SPEC_CSS}
</head>
{en_header}
<main class="wrap story">
<a href="./" lang="ru" hreflang="ru">На русском →</a>
<h1>Polar Night</h1>
<p>Polar Night (Полярная ночь) is a free winter driving game for Windows. Follow the headlights down a snowy forest road in a BMW E28, E34, E36, M5 E39, 750i E38 or Nissan 350Z, a Mazda RX-7 or Miata, Skyline GT-R R32 or R33, Silvia S14, 300ZX, Supra or AE86, and race down a Japanese mountain pass in the MIDNIGHT PASS mode. Switch from the cockpit to a chase camera to see how close your wheels are to the snowbank.</p>
<div class="paths"><a href="{launcher}">Download for Windows ↓</a><a href="watch-trailer.html">Watch the trailer · 24 s</a></div>
<img class="scene" src="img/aurora-small.webp" alt="Driving along a snowy road under the northern lights">
<h2>Where to get Polar Night</h2>
<p>Download the free launcher here on pollarnight.com or from <a href="https://polarnightgame.itch.io/polar-night">PolarNightGame on itch.io</a>. The game supports English and Russian. You can play solo or invite up to nine friends.</p>
<h2 id="install">Install on Windows</h2>
<p>You need 64-bit Windows 10 or 11, a DirectX 12 graphics card of the Radeon RX 470 class, 8 GB of RAM (estimate), 5 GB of free space and an internet connection. See the <a href="#requirements">full system requirements</a>.</p>
<p>Microsoft analysed launcher 27 on 29 December 2026 and found that it does not meet its criteria for malware or unwanted applications. It is not signed yet. Compare its SHA-256 hash with the <a href="./#check">official checksum (Russian)</a>. If the hash differs or your antivirus detects a threat, do not run the file.</p>
<p>Choose a folder and click «Установить» (Install). To update an existing installation, close the game and select “Check for updates” → “Update” in the launcher. You do not need a subscription, a GitHub account or a donation.</p>
<h2 id="requirements">System requirements</h2>
<p>For version {SPEC_VERSION}.</p>
{spec_table('en', 'h3')}
<p>“Estimate” means that we have not measured the game on that hardware. Players’ frame rates are averages over a whole session, menus included, taken from the game’s logs. The logs do not state their graphics settings.</p>
<ul class="specNotes">
<li>You need an NVIDIA RTX card only for DLSS and the tested Ultra. On AMD and Intel cards with ray tracing Ultra is a trial. Other cards have the levels from Low to Maximum and the game’s own upscaling. Ray tracing in High and Maximum works if the card supports it. We have not measured Ultra on other RTX cards or at other resolutions.</li>
<li>On cards without the newer shaders the game switches to a simplified mode by itself: Low or Medium quality, no ray tracing.</li>
<li>4 GB of video memory is enough: a player drove for 44 minutes on a laptop RTX 3050 with 4 GB. 6 GB or more is better.</li>
<li>Do not count on a GeForce GT 1030, GT 520M, Radeon R7 240 or R7 350, or on graphics built into the processor. In players’ reports the game crashed or stayed on a black screen. There is no confirmed drive on Intel Arc yet.</li>
<li>The game takes about 2 GB. An update needs the same again for a while, so keep 5 GB free. Mods take extra space. An SSD is optional but loads faster. The first start after an installation or update can take a minute or two while the game prepares its shaders.</li>
<li>VR is optional. It is a trial version with the cockpit view, not yet tested on a real headset.</li></ul>
<h2>Drive with friends</h2>
<p>Use the same game version. The host creates a session and shares a six-character code with up to nine friends. In Avalanche, a mode for two to four players, a wall of snow chases you and the last one driving wins. Hold F2 to talk, press T to type or F8 to rejoin the group. The host can change the weather, time of day and collisions during the drive.</p>
<h2>Is there a mobile download?</h2>
<p><a href="android/">Download the Android alpha (APK)</a>. An iOS version is not available.</p>
</main>
<footer class="wrap"><span>Polar Night</span><a href="./">Русский</a><a href="https://t.me/polarnight96">Official Telegram</a><a href="https://www.tiktok.com/@pollarnight.com">TikTok</a></footer>
</body></html>
''')

clips = [
    ('touge', 'Он не затормозил', 14, 'Mazda RX-7 идёт боком по ночному горному перевалу, а Nissan Skyline её догоняет. Всё снято в самой игре, режим MIDNIGHT PASS.'),
    ('trailer', 'Трейлер Polar Night', 24, 'Зимняя поездка по заснеженной трассе в «Полярной ночи». Посмотри, как выглядит дорога в свете фар и северного сияния.'),
    ('drift', 'Ночной занос', 8, 'Короткий заезд по скользкой трассе в Polar Night. Посмотри, как машина уходит в занос на снегу.'),
    ('wheel', 'За рулём', 6, 'Вид из салона в Polar Night. За лобовым стеклом тёмный лес, а свет фар выхватывает из темноты заснеженную дорогу.'),
]
video_entries = {}
videos = []
for slug, label, seconds, desc in clips:
    file = f'watch-{slug}.html'
    video = {
        '@context': 'https://schema.org', '@type': 'VideoObject',
        '@id': BASE + file + '#video', 'url': BASE + file,
        'mainEntityOfPage': BASE + file, 'name': 'Полярная ночь · ' + label,
        'description': desc, 'thumbnailUrl': BASE + 'img/' + slug + '.webp',
        'contentUrl': BASE + 'video/' + slug + '.mp4', 'duration': f'PT{seconds}S',
        'uploadDate': '2026-12-29T03:00:00+03:00' if slug == 'touge' else '2026-12-25T05:01:53+03:00',
    }
    videos.append(video)
    other = ''.join(f'<a href="watch-{key}.html">{escape(title)} · {length} с</a>'
                    for key, title, length, _ in clips if key != slug)
    player = f'''<video controls playsinline preload="metadata" width="720" height="1280"
    style="display:block;width:auto;max-width:100%;height:68vh;height:clamp(220px,100svh - 265px,760px);aspect-ratio:9/16;object-fit:contain;margin:0 auto 20px;background:black;border-radius:14px"
    aria-label="{escape(label)}" poster="{video['thumbnailUrl']}" src="{video['contentUrl']}"></video>
<p>{escape(desc)}</p>
<a href="{video['contentUrl']}">Открыть MP4 · {seconds} с ↗</a>
<h2>Другие видео из игры</h2><div class="paths">{other}</div>'''
    page(file, label, desc, player, video=video)
    fields = {'thumbnail_loc':video['thumbnailUrl'], 'title':video['name'],
              'description':desc, 'content_loc':video['contentUrl'], 'duration':seconds,
              'publication_date':video['uploadDate']}
    tags = ''.join(f'    <video:{key}>{escape(str(value))}</video:{key}>\n'
                   for key,value in fields.items())
    video_entries[file] = '<video:video>\n' + tags + '  </video:video>'
home = insert(home,'videos','<script type="application/ld+json">'+json.dumps(videos,ensure_ascii=False)+'</script>')
for name,html in [('index.html',home),('updates.html',archive)]:
    for key,val in [('version',rows[0]['version']),('launcher',sum(r['launcher'] for r in rows)),('count',len(rows))]:
        html = re.sub(f'<strong data-{key}>[^<]*',f'<strong data-{key}>{val}',html)
    html = re.sub(r'<small data-status>[^<]*','<small data-status>Статистика GitHub',html)
    for asset in ['releases.js','site.js','guide.css','analytics.js','style.css','live.js','leaders.js']:
        html = re.sub(re.escape(asset)+r'(\?v=\w+)?(?=")',versioned(asset),html)
    if name == 'index.html':
        html = html.replace('href="mobile.html" class="verify"', 'href="android/" class="verify"')
    write(name,html)
write('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n'+
      ''.join(f'  <url><loc>{BASE}{path}</loc>{lastmod(path)}{video_entries.get(path, "")}</url>\n' for path in urls)+'</urlset>\n')
print(len(rows),'releases,',len(urls),'sitemap entries')
