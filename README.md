# specproof.eu

Статический сайт сервиса SpecProof (LINARA d.o.o.): проверка технических характеристик товаров
интернет-магазинов по базе EPREL и данным производителей.

## Устройство

- `src/pages/*.html` — тексты страниц. Каждый текст есть на трёх языках:
  `<span data-l="sl">…</span><span data-l="en">…</span><span data-l="ru">…</span>`.
- `src/assets/` — стили, шрифты (свои копии Google Fonts, лицензия SIL OFL), значок, скрипт.
- `build.py` — собирает `public/`. Корень `/` — общая страница на английском со ссылками на
  исследования по странам. Папка рынка (код страны: `/si/`, позже `/hr/`, `/at/`, `/de/`) —
  исследование на языке страны. `legal-notice/` и `privacy/` есть в корне и в каждой папке рынка.
  Новая страна: страница в `src/pages/`, строки в `PAGES` и `LINKS` в `build.py`, карточка на `home.html`.
  Русский — только для вычитки владельцем, собирается в `preview/ru/` (не в git, не на сервер).
- `public/` — готовый сайт. Хранится в git: на сервере ничего не собирается.

## Как править и выкладывать

1. Поправить текст в `src/pages/…` (все три языка).
2. `python build.py`
3. Commit и push.
4. Выкладка автоматическая: GitHub Actions (`.github/workflows/deploy.yml`) при push в `main`
   с изменениями в `public/` копирует `public/` в `$HOME/public_html/` по SSH. Ход и итог — на
   вкладке Actions репозитория; повторить вручную: Actions → Deploy → Run workflow.
   Нужны секреты репозитория `SSH_HOST`, `SSH_PORT`, `SSH_USER`, `SSH_KEY`, `SSH_KNOWN_HOSTS`.
   Запасной путь: cPanel → Git Version Control → репозиторий → Manage → Pull or Deploy →
   «Update from Remote», затем «Deploy HEAD Commit» (выполняет `.cpanel.yml`).

Репозиторий на GitHub публичный: внутренние заметки, отчёты аудита и доступы сюда не класть.

До рассылки: заполнить реквизиты и сроки хранения (`TODO`) в `src/pages/legal.html` и
`src/pages/privacy.html`.

## Правила

- Без cookies, аналитики и внешних скриптов/шрифтов (GDPR; строгий CSP в `.htaccess` запрещает
  inline-стили и чужие источники — стили только классами в `site.css`).
- Магазины и бренды на сайте не называем; цифры — только из подтверждённых итогов аудита
  (`C:\Work\Servers\igrisce.si\_tmp_3d_research\audit\results\final2\`).
