"""Builds the static site from src/ into public/.

Structure: English in the root (general page + links to the country studies),
one folder per market with its study in the local language (/si/, later /hr/, /at/, /de/).
Legal notice and privacy exist in every site language.

src/pages/*.html hold page bodies; every text exists per language as
<span data-l="sl|en|ru">…</span>. The build keeps one language per output page.
RU is only for internal proofreading: it goes to preview/ru/, never to public/.

Run: python build.py
"""
import html
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')
SITE = 'https://specproof.eu'

# page id -> {lang: (path, source file)}; versions of one page are language alternates
PAGES = {
    'index':   {'en': ('', 'home'),                    'sl': ('si/', 'si')},
    'legal':   {'en': ('legal-notice/', 'legal'),      'sl': ('si/legal-notice/', 'legal')},
    'privacy': {'en': ('privacy/', 'privacy'),         'sl': ('si/privacy/', 'privacy')},
}
# placeholders in page sources -> page links
LINKS = {'__STUDY_SI__': ('index', 'sl')}

T = {
    'title': {
        'index': {'en': 'SpecProof · product specification checks',
                  'sl': 'SpecProof · tehnični podatki v slovenskih spletnih trgovinah',
                  'ru': 'SpecProof · проверка характеристик товаров'},
        'legal': {'en': 'Legal notice · SpecProof', 'sl': 'Pravno obvestilo · SpecProof',
                  'ru': 'Правовая информация · SpecProof'},
        'privacy': {'en': 'Privacy notice · SpecProof', 'sl': 'Varstvo osebnih podatkov · SpecProof',
                    'ru': 'Защита персональных данных · SpecProof'},
    },
    'desc': {
        'en': 'We check the specifications on web shop product pages against the EU EPREL database and official manufacturer data. Every error comes with evidence.',
        'sl': 'Tehnične podatke na straneh izdelkov spletnih trgovin preverjamo z bazo EPREL in uradnimi podatki proizvajalcev. Vsaka napaka z dokazom.',
        'ru': 'Проверяем характеристики на страницах товаров интернет-магазинов по базе EPREL и официальным данным производителей. Каждая ошибка с доказательством.',
    },
    # menu of the home page of each site language (anchors exist in that page)
    'nav': {
        'en': [('#studies', 'Studies'), ('#metoda', 'Method'), ('#storitve', 'Services'), ('#kontakt', 'Contact')],
        'sl': [('#ugotovitve', 'Ugotovitve'), ('#metoda', 'Metoda'), ('#storitve', 'Storitve'), ('#kontakt', 'Kontakt')],
    },
    'nav_ru': {
        'en': ['Исследования', 'Метод', 'Услуги', 'Контакт'],
        'sl': ['Результаты', 'Метод', 'Услуги', 'Контакт'],
    },
    'legal': {'en': 'Legal notice', 'sl': 'Pravno obvestilo', 'ru': 'Правовая информация'},
    'privacy': {'en': 'Privacy', 'sl': 'Zasebnost', 'ru': 'Конфиденциальность'},
    'footer': {
        'en': 'SpecProof is a service of LINARA d.o.o. We are not affiliated with the European Commission. EPREL is the EU\'s public database for product energy labelling.',
        'sl': 'SpecProof je storitev podjetja LINARA d.o.o. Nismo povezani z Evropsko komisijo. EPREL je javna zbirka podatkov EU o energijskem označevanju izdelkov.',
        'ru': 'SpecProof — сервис компании LINARA d.o.o. Мы не связаны с Европейской комиссией. EPREL — публичная база данных ЕС по энергетической маркировке товаров.',
    },
    'copied': {'en': 'Copied', 'sl': 'Kopirano', 'ru': 'Скопировано'},
}

OPEN = re.compile(r'<span data-l="(sl|en|ru)">')
TAG = re.compile(r'<span\b[^>]*>|</span>')
CUR = ' aria-current="true"'


def keep_lang(text, lang):
    """Keeps the content of <span data-l="lang">, drops other languages (nesting-aware)."""
    out, pos = [], 0
    while True:
        m = OPEN.search(text, pos)
        if not m:
            out.append(text[pos:])
            return ''.join(out)
        out.append(text[pos:m.start()])
        depth, i = 1, m.end()
        while depth:
            t = TAG.search(text, i)
            if t is None:
                raise ValueError('unclosed data-l span near: ' + text[m.start():m.start() + 80])
            depth += -1 if t.group(0) == '</span>' else 1
            i = t.end()
        if m.group(1) == lang:
            out.append(keep_lang(text[m.end():t.start()], lang))
        pos = i


def render(page, site_lang, text_lang, prefix=''):
    """site_lang: which version of the page (en/sl); text_lang: language of the texts (ru for the preview)."""
    path = prefix + PAGES[page][site_lang][0]
    src = open(os.path.join(SRC, 'pages', PAGES[page][site_lang][1] + '.html'), encoding='utf-8').read()
    body = keep_lang(src, text_lang)

    def link(p, l):
        return '/' + prefix + PAGES[p][l][0]

    for key, (p, l) in LINKS.items():
        body = body.replace(key, link(p, l))
    body = body.replace('__LEGAL__', link('legal', site_lang))
    up = '../' * path.count('/')
    home = link('index', site_lang)
    labels = T['nav_ru'][site_lang] if text_lang == 'ru' else [t for _, t in T['nav'][site_lang]]
    nav = ''.join(f'<a class="nl" href="{"" if page == "index" else home}{h}">{t}</a>'
                  for (h, _), t in zip(T['nav'][site_lang], labels))
    # home and country pages are separate pages, not translations: countries are reached from the
    # studies list on the home page, so only the legal pages get a language switch
    switch = '' if page == 'index' else '<div class="langs">' + ''.join(
        f'<a href="{link(page, l)}" hreflang="{l}" lang="{l}"{CUR if l == site_lang else ""}>{l.upper()}</a>'
        for l in PAGES[page]) + '</div>'
    if text_lang == 'ru':
        head = '<meta name="robots" content="noindex">\n'
    else:
        head = f'<link rel="canonical" href="{SITE}/{path}">\n'
        head += ''.join(f'<link rel="alternate" hreflang="{l}" href="{SITE}/{PAGES[page][l][0]}">\n' for l in PAGES[page])
        head += f'<link rel="alternate" hreflang="x-default" href="{SITE}/{PAGES[page]["en"][0]}">\n'
    title = T['title'][page]['ru' if text_lang == 'ru' else site_lang]
    return path, f'''<!doctype html>
<html lang="{text_lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(T['desc'][text_lang])}">
{head}<link rel="icon" href="{up}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}assets/fonts.css">
<link rel="stylesheet" href="{up}assets/site.css">
</head>
<body>
<header class="top">
  <div class="wrap">
    <a class="logo" href="{link('index', 'en')}" aria-label="SpecProof">
      <span class="mark" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></span>
      <span>Spec<b>Proof</b></span>
    </a>
    <nav class="links">
      {nav}
      {switch}
    </nav>
  </div>
</header>
{body}
<footer>
  <div class="wrap">
    <p>{T['footer'][text_lang]}</p>
    <p><a href="{link('legal', site_lang)}">{T['legal'][text_lang]}</a> · <a href="{link('privacy', site_lang)}">{T['privacy'][text_lang]}</a></p>
  </div>
</footer>
<script src="{up}assets/site.js" data-copied="{T['copied'][text_lang]}"></script>
</body>
</html>
'''


def write(base, rel, content):
    p = os.path.join(base, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(content)


def fresh(base):
    if os.path.isdir(base):
        shutil.rmtree(base)
    shutil.copytree(os.path.join(SRC, 'assets'), os.path.join(base, 'assets'))


def main():
    pub = os.path.join(ROOT, 'public')
    fresh(pub)
    for page, versions in PAGES.items():
        for lang in versions:
            path, content = render(page, lang, lang)
            write(pub, path + 'index.html', content)
    for name in ('robots.txt', '.htaccess'):
        shutil.copy(os.path.join(SRC, name), os.path.join(pub, name))
    urls = ''.join(f'  <url><loc>{SITE}/{v[0]}</loc></url>\n' for vs in PAGES.values() for v in vs.values())
    write(pub, 'sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + '</urlset>\n')

    # internal Russian preview for proofreading (git-ignored, never deployed): preview/ru/…
    prev = os.path.join(ROOT, 'preview')
    fresh(prev)
    for page, versions in PAGES.items():
        for lang in versions:
            path, content = render(page, lang, 'ru', prefix='ru/')
            write(prev, path + 'index.html', content)
    print('built public/ and preview/')


if __name__ == '__main__':
    main()
