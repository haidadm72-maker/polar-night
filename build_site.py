"""Run from the gh-pages checkout with gh api --paginate --slurp output."""
import hashlib
import json
import re
import sys
from datetime import datetime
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


def page(file, title, desc, content, photo='', index=True, video=None):
    pages.add(file)
    bottom = '<a href="guide.html">Первый заезд →</a>' if file == 'download.html' else '<a href="download.html">Скачать игру для Windows →</a>'
    if index:
        urls.append(file)
    robots = '' if index else '<meta name="robots" content="noindex,follow">'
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
{robots}{video_meta}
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
    if Path(f'full/{v}.html').exists():
        details = read(f'full/{v}.html')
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
page('midnight-pass.html','MIDNIGHT PASS · Гонка по японскому перевалу','Режим MIDNIGHT PASS в «Полярной ночи»: гонка по японскому горному перевалу на Mazda RX-7 и Nissan Skyline GT-R R33. Как начать, какие трассы и погода.',
     '''<p>Дорога длиной 1,9 км идёт с горы вниз, на ней две шпильки. Выбери от одного до трёх соперников или езжай один.</p>
<h2>Как начать</h2><p>Обнови игру до версии 2.45. В лаунчере включи «MIDNIGHT PASS» вверху окна и нажми «Играть» или выбери режим в главном меню игры.</p>
<h2>Трасса и погода</h2><p>Есть зимний и летний перевал. На летнем бывает ясно, туман, дождь или ливень. Можно выбрать гонку или бесконечную дорогу. Время тоже на выбор: ночь, утро или день. Картинку можно сделать чистой или как с видеокассеты 90-х.</p>
<h2>Машины</h2><p>Mazda RX-7 и Miata, Nissan Skyline GT-R R32 и R33, 300ZX, Toyota Supra и AE86, у каждой свой салон и приборы. Остальные машины гаража тоже доступны, в этом режиме у них японские номера.</p>
<img class="scene" src="img/pass-r33.webp" loading="lazy" alt="Nissan Skyline GT-R R33 на ночном перевале">
<img class="scene" src="img/pass-cabin.webp" loading="lazy" alt="Салон Mazda RX-7 с правым рулём">''','pass-winter')
page('online.html','Как играть с друзьями по сети','Мультиплеер «Полярной ночи» для четырёх игроков. Как создать поездку, подключиться по коду, включить голосовой чат и настроить столкновения.',
     '''<h2>1. Обновите игру</h2><p>Перезапустите лаунчер у каждого игрока. В одной поездке могут участвовать до четырёх человек. Если используете мод машины, установите один и тот же мод у всех.</p>
<h2>2. Передайте код друзьям</h2><p>Ведущий создаёт поездку в главном меню и отправляет друзьям код из шести знаков. Остальные выбирают подключение по коду. Для закрытой поездки отправляйте код лично.</p>
<h2>3. Настройте дорогу</h2><p>Ведущий может менять погоду, время суток и столкновения на ходу. Для совместного заезда со встречными автомобилями включите трафик. Машины в потоке общие для всех участников.</p>
<h2>Как связаться и вернуться в колонну</h2><p>Удерживай F2 для голосового чата или нажми T, чтобы написать сообщение. Громкость голосов меняется в настройках «Онлайн». Если отстал, нажми F8. После обрыва связи игра пробует вернуться в ту же поездку автоматически.</p>''','2.37')
launcher = re.search(r'class="primary" href="(https://github[.]com/haidadm72-maker/polar-night/releases/download/[^"]+/PolarNight-Launcher[.]exe)"', home)[1]
help_links = {"download": "Скачать игру", "requirements": "Системные требования", "guide": "Первый заезд",
              "mobile": "На телефоне", "faq": "Помощь", "en": "English"}
help_nav = ''.join(f'<a href="{slug}.html">{label}</a>' for slug,label in help_links.items())
home = insert(home,'guide',f'''    <section class="wrap guide" id="garage">
      <h2>Гараж</h2>
      <p class="summary">Выбери машину и попробуй один из четырёх заездов. Для поездки по сети собери до четырёх игроков по коду.</p>
      <div class="paths"><a href="midnight-pass.html">Режим MIDNIGHT PASS →</a>{links}<a href="online.html">Как играть с друзьями →</a></div>
      <h2>Об игре</h2><div class="paths">{help_nav}</div>
    </section>''')
faq = [
    ('Где скачать «Полярную ночь» бесплатно?', 'На этой странице нажми «Скачать бесплатно». Лаунчер установит игру и будет загружать обновления при запуске. Подписка для игры не нужна.'),
    ('Можно играть на телефоне?', 'Здесь доступна версия для ПК с Windows 10 или 11. Файл .exe не предназначен для Android и iPhone.'),
    ('Что нужно для запуска на ПК?', 'Нужны Windows 10 или 11, DirectX 12 и 5 ГБ свободного места. Для установки через лаунчер понадобится интернет.'),
    ('Сколько человек может ехать вместе?', 'До четырёх, включая ведущего. Создайте поездку и передайте друзьям код из шести знаков.'),
    ('Подойдёт ли руль с педалями?', 'Игра поддерживает руль с обратной связью и клавиатуру. В настройках игры можно настроить руль и педали.'),
    ('Как обновить игру?', 'Закрой игру и в лаунчере нажми «Проверить обновления» → «Обновить». Если кнопка не появилась, полностью закрой лаунчер и открой его снова.'),
    ('Почему при входе пишут про читы и нет кнопки «ОК»?', 'Это текст пользовательского соглашения. Само окно не означает, что тебя забанили. В лаунчере 23 кнопка «ОК» была невидимой. Обнови лаунчер, прочитай условия и нажми «ОК», если согласен. Вход продолжится через выбранный сервис.')
]
answers = '\n'.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q,a in faq)
home = insert(home,'faq',f'<section class="wrap questions" id="faq"><h2>Частые вопросы</h2>\n{answers}\n</section>')
page('download.html','Скачать Polar Night бесплатно на ПК',
     'Официальный лаунчер «Полярной ночи» для Windows 10 и 11. Как проверить файл, установить игру и получить обновления.',
     f'''<p>Для установки нужен один файл — PolarNight-Launcher.exe. Игра бесплатная. Регистрация на GitHub и подписка на канал не нужны.</p>
<div class="paths"><a href="{launcher}">Скачать лаунчер для Windows ↓</a><a href="requirements.html">Проверить требования</a></div>
<h2>Как проверить скачанный файл</h2>
<p>Кнопка ведёт в официальный репозиторий haidadm72-maker/polar-night на GitHub. У лаунчера нет цифровой подписи Windows. До запуска <a href="./#check">сверь SHA-256 с опубликованным значением</a>. Если хеш отличается или антивирус сообщает об угрозе, не запускай файл.</p>
<h2>Установка и обновление</h2>
<p>Выбери папку с 5 ГБ свободного места и нажми «Установить». Оставь подключение к интернету включённым до конца загрузки. Файлы .bin и .manifest лаунчер скачает сам.</p>
<p>Игра уже установлена? Закрой игру и в лаунчере нажми «Проверить обновления» → «Обновить». Если кнопка не появилась, полностью закрой лаунчер и открой его снова.</p>
<h2>Как вернуть кнопку «ОК»</h2>
<p>Кнопку вернули в лаунчере 24, в новом она тоже есть. Если обновление недоступно, скачай лаунчер по кнопке выше. Переустанавливать игру не нужно.</p>''')
page('requirements.html','Системные требования Polar Night',
     'Что нужно для запуска «Полярной ночи» на ПК и где в Windows посмотреть версию DirectX, объём памяти и модель видеокарты.',
     '''<h2>Что нужно для установки</h2><p>Windows 10 или 11, DirectX 12, интернет и 5 ГБ свободного места на выбранном диске. Размер установщика меньше размера полной игры.</p>
<h2>Как проверить свой компьютер</h2><p>Нажми Win + R, введи dxdiag и нажми Enter. На вкладке «Система» посмотри версию Windows, объём оперативной памяти и версию DirectX. На вкладке «Экран» найди модель видеокарты.</p>
<p>Рекомендуем 16 ГБ оперативной памяти и видеокарту NVIDIA RTX. Это ориентир для выбора компьютера. Частота кадров зависит от разрешения, настроек и нагрузки на процессор.</p>
<h2>Перед загрузкой</h2><p>В проводнике открой «Этот компьютер» и проверь остаток места именно на диске с папкой игры. Для управления можно использовать клавиатуру или руль с педалями.</p>''')
page('guide.html','Первый заезд в Polar Night',
     'Как начать поездку в «Полярной ночи», настроить управление и вернуться к друзьям на зимней трассе.',
     '''<h2>Сначала проверь управление</h2><p>Открой настройки управления и посмотри назначения газа, тормоза, ручника и смены камеры. Если играешь с рулём, проверь направление поворота и отклик обеих педалей до выезда.</p>
<h2>Почувствуй сцепление</h2><p>Начни одиночную поездку на <a href="bmw-e36.html">BMW E36</a>. На прямом участке разгонись и плавно затормози. Запомни, сколько места заняла остановка. Перед следующим поворотом сбрось скорость заранее и добавляй газ, когда машина выровняется.</p>
<h2>Как вернуться к друзьям</h2><p>В <a href="online.html">сетевой поездке</a> удерживай F2 для голосового чата или нажми T для сообщения. Если потерял колонну, нажми F8.</p>''','cabin')
page('mobile.html','Можно ли играть в Polar Night на телефоне?',
     'Чем версия «Полярной ночи» для Windows отличается от мобильного приложения и где следить за объявлениями для Android и iPhone.',
     '''<p>На официальном сайте сейчас доступна версия для компьютера с Windows 10 или 11. Лаунчер .exe не устанавливается на Android и iPhone.</p>
<h2>Если ты открыл сайт на телефоне</h2><p>Перешли себе ссылку <a href="download.html">pollarnight.com/download.html</a> и открой её на компьютере. На телефоне можно посмотреть <a href="watch-trailer.html">трейлер</a> и <a href="./#shots">кадры из игры</a>.</p>
<h2>Где узнать о мобильной версии</h2><p>Следи за <a href="https://t.me/polarnight96">официальным Telegram-каналом</a>. Здесь нет официальной ссылки на APK или приложение для iOS. Не устанавливай файлы от имени проекта из сторонних раздач.</p>''')
page('faq.html','Помощь игрокам Polar Night',
     'Почему лаунчер и игра имеют разные версии, как проверить загрузку, подключиться к друзьям и настроить звук.',
     '''<h2>Почему при входе пишут про читы и нет кнопки «ОК»?</h2><p>Это предупреждение в соглашении. Само окно не означает бан. В лаунчере 24 вернули кнопку «ОК». Закрой игру и нажми «Проверить обновления» → «Обновить» или <a href="download.html">скачай новый лаунчер</a>. После обновления прочитай условия и нажми «ОК», если согласен.</p>
<h2 id="live">Как считаются игроки онлайн?</h2><p>«Сейчас играют» показывает, сколько игроков с включённой статистикой запускали игру или были в ней за последние шесть минут. Открытый лаунчер сам по себе не учитывается.</p>
<p>«Играют вместе» — оценка по последним событиям сервера поездок. Считаем участников комнат, где есть хотя бы два человека. Источники разные, поэтому складывать числа не нужно. Страница обновляет данные раз в минуту. Прочерк означает, что данных пока нет.</p>
<h2>Почему скачивается старый релиз?</h2><p>Номер в адресе на GitHub относится к лаунчеру. Запусти его для обновления и сравни версию установленной игры с <a href="updates.html">историей версий</a>.</p>
<h2>Нашёл копию игры со сбором денег. Это обязательно?</h2><p>Нет. Игра доступна бесплатно на <a href="download.html">официальной странице загрузки</a>. Для установки не нужно оплачивать публикацию игры в Steam.</p>
<h2>Почему друг не может подключиться?</h2><p>Сравните версии игры, проверьте код из шести знаков и набор модов. В одной поездке помещаются четыре игрока вместе с ведущим. <a href="online.html">Инструкция для ведущего и гостей</a>.</p>
<h2>Почему я слышу мотор, но не слышу друзей?</h2><p>Проверь громкость голосов в настройках «Онлайн» и устройство вывода в разделе «Звук». Попроси друга удерживать F2 во время разговора.</p>''')
en_header = header
for ru,en in [('Навигация','Navigation'),('Видео','Trailer'),('./#media','watch-trailer.html'),('Галерея','Gallery'),
              ('Лидеры','Rankings'),('Обновления','Updates (RU)'),('Установка','Install'),('./#install','#install'),
              ('Поддержать','Support'),('Открыть меню','Open menu'),('Официальный Telegram-канал Полярной ночи','Official Telegram channel')]:
    en_header = en_header.replace(ru,en)
alternates = '\n'.join(line.strip() for line in home.splitlines() if 'rel="alternate" hreflang=' in line)
urls.append('en.html')
# Reuse the game identity and verified distribution links across locales.
schema = json.loads(home.split('<script type="application/ld+json">', 1)[1].split('</script>', 1)[0])
schema.update(url=BASE+'en.html', inLanguage='en', name='Polar Night — Official Winter Driving Game for PC')
schema['mainEntity'].update(name='Polar Night', alternateName='Полярная ночь', genre='Driving simulation',
                            description='Drive through snowy forests in a free Windows driving simulator for one to four players.')

write('en.html',f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{schema["name"]}</title>
<meta property="og:site_name" content="Polar Night">
<meta property="og:type" content="website">
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
<meta name="description" content="Download Polar Night from the official site. Drive through snowy forests alone or join up to three friends on a winter road under the northern lights.">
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
</head>
{en_header}
<main class="wrap story">
<a href="./" lang="ru" hreflang="ru">На русском →</a>
<h1>Polar Night</h1>
<p>Polar Night (Полярная ночь) is a free winter driving game for Windows. Follow the headlights down a snowy forest road in a BMW E28, E34, E36, M5 E39, 750i E38 or Nissan 350Z, a Mazda RX-7 or Miata, Skyline GT-R R32 or R33, 300ZX, Supra or AE86, and race down a Japanese mountain pass in the MIDNIGHT PASS mode. Switch from the cockpit to a chase camera to see how close your wheels are to the snowbank.</p>
<div class="paths"><a href="{launcher}">Download for Windows ↓</a><a href="watch-trailer.html">Watch the trailer · 24 s</a></div>
<img class="scene" src="img/aurora-small.webp" alt="Driving along a snowy road under the northern lights">
<h2>Where to get Polar Night</h2>
<p>Download the free launcher here on pollarnight.com or from <a href="https://polarnightgame.itch.io/polar-night">PolarNightGame on itch.io</a>. The game supports English and Russian. You can play solo or invite up to three friends.</p>
<h2 id="install">Install on Windows</h2>
<p>You need Windows 10 or 11, DirectX 12, an internet connection and 5 GB of free space. We recommend 16 GB of RAM and an NVIDIA RTX graphics card.</p>
<p>The launcher is unsigned. Compare its SHA-256 hash with the <a href="./#check">official checksum (Russian)</a>. If the hash differs or your antivirus detects a threat, do not run the file.</p>
<p>Choose a folder and click «Установить» (Install). To update an existing installation, close the game and select “Check for updates” → “Update” in the launcher. You do not need a subscription, a GitHub account or a donation.</p>
<h2>Drive with friends</h2>
<p>Use the same game version and car mods. The host creates a session and shares a six-character code with up to three friends. Hold F2 to talk, press T to type or F8 to rejoin the group. The host can change the weather, time of day and collisions during the drive.</p>
<h2>Is there a mobile download?</h2>
<p>The download on this site is for Windows PCs. The installer cannot run on Android or iOS.</p>
</main>
<footer class="wrap"><span>Polar Night</span><a href="./">Русский</a><a href="https://t.me/polarnight96">Official Telegram</a></footer>
</body></html>
''')

clips = [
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
        'uploadDate': '2026-12-25T05:01:53+03:00',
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
    write(name,html)
write('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n'+
      ''.join(f'  <url><loc>{BASE}{path}</loc>{video_entries.get(path, "")}</url>\n' for path in urls)+'</urlset>\n')
print(len(rows),'releases,',len(urls),'sitemap entries')
