"""Builds the static site from src/ into public/.

Structure: English in the root (general page + links to the country studies),
one folder per market with its study in the local language (/si/, /hr/, /at/, /it/).
Legal notice and privacy exist in every site version.

src/pages/*.html hold page bodies; every text exists per language as
<span data-l="sl|hr|de|it|en|ru">…</span>. The build keeps one language per output page.

Country figures not known yet are written as {{name}} placeholders. A site version whose
pages still contain a placeholder is a draft: it is left out of public/ (pages, sitemap,
hreflang, language switch and its card on the home page, which sits between
<!-- study:<site> --> and <!-- /study -->) and is built only into preview/.

preview/ is git-ignored and never deployed; serve it as a web root (python -m http.server -d preview):
  preview/all/ — every site version in its own language, drafts included, placeholders highlighted
  preview/ru/  — the same in Russian, for the owner's proofreading

Run: python build.py
"""
import html
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')
SITE = 'https://specproof.eu'

# site version -> (text language, hreflang, folder)
SITES = {
    'en': ('en', 'en', ''),
    'si': ('sl', 'sl', 'si/'),
    'hr': ('hr', 'hr', 'hr/'),
    'at': ('de', 'de-AT', 'at/'),
    'it': ('it', 'it', 'it/'),
}
# page id -> (path inside the site folder, source file or {site: source file});
# versions of one page are language alternates
PAGES = {
    'index':   ('', {'en': 'home', 'si': 'si', 'hr': 'hr', 'at': 'at', 'it': 'it'}),
    'legal':   ('legal-notice/', 'legal'),
    'privacy': ('privacy/', 'privacy'),
}

T = {
    # home page of each site version
    'title': {
        'en': 'SpecProof · product specification checks',
        'si': 'SpecProof · tehnični podatki v slovenskih spletnih trgovinah',
        'hr': 'SpecProof · tehnički podaci u hrvatskim web trgovinama',
        'at': 'SpecProof · technische Daten in österreichischen Onlineshops',
        'it': 'SpecProof · dati tecnici nei negozi online italiani',
        'ru': 'SpecProof · проверка характеристик товаров',
    },
    'desc': {
        'en': 'We check the specifications on web shop product pages against the EU EPREL database and official manufacturer data. Every error comes with evidence.',
        'sl': 'Tehnične podatke na straneh izdelkov spletnih trgovin preverjamo z bazo EPREL in uradnimi podatki proizvajalcev. Vsaka napaka z dokazom.',
        'hr': 'Tehničke podatke na stranicama proizvoda web trgovina provjeravamo prema bazi EPREL i službenim podacima proizvođača. Svaka pogreška s dokazom.',
        'de': 'Wir prüfen die technischen Angaben auf Produktseiten von Onlineshops anhand der EU-Datenbank EPREL und offizieller Herstellerdaten. Jeder Fehler mit Beleg.',
        'it': 'Verifichiamo i dati tecnici delle pagine prodotto dei negozi online con la banca dati UE EPREL e i dati ufficiali dei produttori. Ogni errore con la prova.',
        'ru': 'Проверяем характеристики на страницах товаров интернет-магазинов по базе EPREL и официальным данным производителей. Каждая ошибка с доказательством.',
    },
    # menu of the home page of each site version (anchors exist in that page)
    'nav': {
        'en': [('#studies', 'Studies'), ('#metoda', 'Method'), ('#storitve', 'Services'), ('#kontakt', 'Contact')],
        'si': [('#ugotovitve', 'Ugotovitve'), ('#metoda', 'Metoda'), ('#storitve', 'Storitve'), ('#kontakt', 'Kontakt')],
        'hr': [('#ugotovitve', 'Nalazi'), ('#metoda', 'Metoda'), ('#storitve', 'Usluge'), ('#kontakt', 'Kontakt')],
        'at': [('#ugotovitve', 'Ergebnisse'), ('#metoda', 'Methode'), ('#storitve', 'Leistungen'), ('#kontakt', 'Kontakt')],
        'it': [('#ugotovitve', 'Risultati'), ('#metoda', 'Metodo'), ('#storitve', 'Servizi'), ('#kontakt', 'Contatti')],
    },
    'nav_ru': {
        'en': ['Исследования', 'Метод', 'Услуги', 'Контакт'],
        'country': ['Результаты', 'Метод', 'Услуги', 'Контакт'],
    },
    # by text language
    'title_legal': {'en': 'Legal notice', 'sl': 'Pravno obvestilo', 'hr': 'Pravna obavijest', 'de': 'Impressum',
                    'it': 'Note legali', 'ru': 'Правовая информация'},
    'title_privacy': {'en': 'Privacy notice', 'sl': 'Varstvo osebnih podatkov', 'hr': 'Zaštita osobnih podataka',
                      'de': 'Datenschutzerklärung', 'it': 'Informativa sulla privacy', 'ru': 'Защита персональных данных'},
    'legal': {'en': 'Legal notice', 'sl': 'Pravno obvestilo', 'hr': 'Pravna obavijest', 'de': 'Impressum',
              'it': 'Note legali', 'ru': 'Правовая информация'},
    'privacy': {'en': 'Privacy', 'sl': 'Zasebnost', 'hr': 'Privatnost', 'de': 'Datenschutz',
                'it': 'Privacy', 'ru': 'Конфиденциальность'},
    'footer': {
        'en': 'SpecProof is a service of LINARA d.o.o. We are not affiliated with the European Commission. EPREL is the EU\'s public database for product energy labelling.',
        'sl': 'SpecProof je storitev podjetja LINARA d.o.o. Nismo povezani z Evropsko komisijo. EPREL je javna zbirka podatkov EU o energijskem označevanju izdelkov.',
        'hr': 'SpecProof je usluga tvrtke LINARA d.o.o. Nismo povezani s Europskom komisijom. EPREL je javna baza podataka EU-a o energetskom označivanju proizvoda.',
        'de': 'SpecProof ist ein Dienst der LINARA d.o.o. Wir stehen in keiner Verbindung zur Europäischen Kommission. EPREL ist die öffentliche EU-Datenbank zur Energieverbrauchskennzeichnung von Produkten.',
        'it': 'SpecProof è un servizio di LINARA d.o.o. Non siamo collegati alla Commissione europea. EPREL è la banca dati pubblica dell\'UE sull\'etichettatura energetica dei prodotti.',
        'ru': 'SpecProof — сервис компании LINARA d.o.o. Мы не связаны с Европейской комиссией. EPREL — публичная база данных ЕС по энергетической маркировке товаров.',
    },
    'copied': {'en': 'Copied', 'sl': 'Kopirano', 'hr': 'Kopirano', 'de': 'Kopiert', 'it': 'Copiato', 'ru': 'Скопировано'},
}

OPEN = re.compile(r'<span data-l="([a-z]{2})">')
TAG = re.compile(r'<span\b[^>]*>|</span>')
PH = re.compile(r'\{\{(\w+)\}\}')
CARD = re.compile(r'[ \t]*<!-- study:(\w+) -->\n(.*?)[ \t]*<!-- /study -->\n', re.S)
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


def source(page, site):
    name = PAGES[page][1]
    name = name[site] if isinstance(name, dict) else name
    return open(os.path.join(SRC, 'pages', name + '.html'), encoding='utf-8').read()


def missing(site):
    """Placeholders still open in the site version's own pages and in its study cards on other pages
    (empty list = ready to publish)."""
    lang = SITES[site][0]
    found = set()
    for page in PAGES:
        found.update(PH.findall(keep_lang(CARD.sub('', source(page, site)), lang)))
        for other in SITES:
            found.update(p for m in CARD.finditer(source(page, other)) if m.group(1) == site
                         for p in PH.findall(m.group(2)))
    return sorted(found)


def path_of(page, site):
    return SITES[site][2] + PAGES[page][0]


def render(page, site, text_lang, sites, prefix=''):
    """site: which version of the page; text_lang: language of the texts (ru for the preview);
    sites: site versions included in this build (alternates, language switch, study cards)."""
    lang, hreflang, _ = SITES[site]
    path = prefix + path_of(page, site)
    body = keep_lang(source(page, site), text_lang)
    body = CARD.sub(lambda m: m.group(2) if m.group(1) in sites else '', body)

    def link(p, s):
        return '/' + prefix + path_of(p, s)

    for s in sites:
        body = body.replace(f'__STUDY_{s.upper()}__', link('index', s))
    body = body.replace('__LEGAL__', link('legal', site))
    if prefix:
        body = PH.sub(r'<span class="todo">\1</span>', body)
    elif PH.search(body):
        raise ValueError(f'placeholder left in public page {path or "/"}: {PH.search(body).group(0)}')
    up = '../' * path.count('/')
    home = link('index', site)
    labels = (T['nav_ru']['en' if site == 'en' else 'country'] if text_lang == 'ru'
              else [t for _, t in T['nav'][site]])
    nav = ''.join(f'<a class="nl" href="{"" if page == "index" else home}{h}">{t}</a>'
                  for (h, _), t in zip(T['nav'][site], labels))
    # home and country pages are separate pages, not translations: countries are reached from the
    # studies list on the home page, so only the legal pages get a language switch
    switch = '' if page == 'index' else '<div class="langs">' + ''.join(
        f'<a href="{link(page, s)}" hreflang="{SITES[s][1]}" lang="{SITES[s][1]}"{CUR if s == site else ""}>'
        f'{SITES[s][0].upper()}</a>' for s in sites) + '</div>'
    if text_lang == 'ru' or prefix:
        head = '<meta name="robots" content="noindex">\n'
    else:
        head = f'<link rel="canonical" href="{SITE}/{path}">\n'
        head += ''.join(f'<link rel="alternate" hreflang="{SITES[s][1]}" href="{SITE}/{path_of(page, s)}">\n' for s in sites)
        head += f'<link rel="alternate" hreflang="x-default" href="{SITE}/{path_of(page, "en")}">\n'
    t = 'ru' if text_lang == 'ru' else lang
    title = T['title']['ru' if t == 'ru' else site] if page == 'index' else f'{T["title_" + page][t]} · SpecProof'
    return path, f'''<!doctype html>
<html lang="{'ru' if t == 'ru' else hreflang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(T['desc'][t])}">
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
    <p>{T['footer'][t]}</p>
    <p><a href="{link('legal', site)}">{T['legal'][t]}</a> · <a href="{link('privacy', site)}">{T['privacy'][t]}</a></p>
  </div>
</footer>
<script src="{up}assets/site.js" data-copied="{T['copied'][t]}"></script>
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
    drafts = {s: missing(s) for s in SITES}
    live = [s for s in SITES if not drafts[s]]

    pub = os.path.join(ROOT, 'public')
    fresh(pub)
    for page in PAGES:
        for site in live:
            path, content = render(page, site, SITES[site][0], live)
            write(pub, path + 'index.html', content)
    for name in ('robots.txt', '.htaccess'):
        shutil.copy(os.path.join(SRC, name), os.path.join(pub, name))
    urls = ''.join(f'  <url><loc>{SITE}/{path_of(p, s)}</loc></url>\n' for p in PAGES for s in live)
    write(pub, 'sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + '</urlset>\n')

    # internal preview (git-ignored, never deployed), every site version including drafts
    prev = os.path.join(ROOT, 'preview')
    fresh(prev)
    for page in PAGES:
        for site in SITES:
            for prefix, text_lang in (('all/', SITES[site][0]), ('ru/', 'ru')):
                path, content = render(page, site, text_lang, list(SITES), prefix=prefix)
                write(prev, path + 'index.html', content)

    print('public/:', ', '.join('/' + SITES[s][2] for s in live))
    for s in SITES:
        if drafts[s]:
            print(f'draft /{SITES[s][2]} (preview only), open: {", ".join(drafts[s])}')
    print('built public/ and preview/')


if __name__ == '__main__':
    main()
