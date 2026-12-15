"""Build crawlable pages for the existing static GitHub Pages site."""
import json
import re
import subprocess
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup, NavigableString

import public_catalogue as catalogue

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://blackstackstudio.com"
LANGS = ("ru", "en", "uk", "ka")
LOCALES = {"ru": "ru_RU", "en": "en_US", "uk": "uk_UA", "ka": "ka_GE"}
SERVICES = json.loads((ROOT / "seo/services.json").read_text(encoding="utf-8"))
LANDINGS = json.loads((ROOT / "seo/landing-pages.json").read_text(encoding="utf-8")) + catalogue.OFFERS
FUNNEL_ENDPOINT = json.loads((ROOT / "seo/funnel.json").read_text(encoding="utf-8"))["endpoint"]
CASES = json.loads((ROOT / "seo/cases.json").read_text(encoding="utf-8"))
CATALOGUE = json.loads((ROOT / "seo/catalogue.json").read_text(encoding="utf-8"))
MANAGER = "https://t.me/blackstack_manager2"
CASE_LABELS = {
    "ru": ("Пример работы", "Сценарий", "Написать менеджеру"),
    "en": ("Related project", "How it works", "Message the team"),
    "uk": ("Приклад роботи", "Сценарій", "Написати менеджеру"),
    "ka": ("პროექტის მაგალითი", "სცენარი", "მენეჯერს მისწერეთ"),
}
COMMERCIAL = {
    "ru": ("Контакт менеджера", "Оставить заявку", "Услуги", "Частые вопросы"),
    "en": ("Contact the manager", "Send an enquiry", "Services", "Common questions"),
    "uk": ("Контакт менеджера", "Залишити заявку", "Послуги", "Поширені запитання"),
    "ka": ("მენეჯერის კონტაქტი", "განაცხადის გაგზავნა", "სერვისები", "ხშირი კითხვები"),
}
I18N = json.loads(subprocess.check_output(
    ["node", "-e", "process.stdout.write(JSON.stringify(require('./js/i18n.js')))"],
    cwd=ROOT, encoding="utf-8",
))
I18N["ka"] = json.loads((ROOT / "seo/ka.json").read_text(encoding="utf-8"))
KA_SERVICES = json.loads((ROOT / "seo/ka-services.json").read_text(encoding="utf-8"))
PAGE_ROWS = json.loads((ROOT / "seo/page-translations.json").read_text(encoding="utf-8"))
PAGE_COPY = {lang: {row[0]: row[index] for row in PAGE_ROWS} for index, lang in enumerate(LANGS)}
PAGE_COPY["ka"].update(json.loads((ROOT / "seo/ka-design-tags.json").read_text(encoding="utf-8")))
LEGAL = json.loads((ROOT / 'seo/legal.json').read_text(encoding='utf-8'))
LEGAL_LABELS = {
    'ru': ('Приватность', 'Cookies', 'Условия'), 'en': ('Privacy', 'Cookies', 'Terms'),
    'uk': ('Приватність', 'Cookies', 'Умови'), 'ka': ('კონფიდენციალურობა', 'Cookies', 'პირობები'),
}
VIDEO_I18N = json.loads(subprocess.check_output(["node", "-e", r"""
const fs = require('node:fs'), vm = require('node:vm');
const context = {};
vm.runInNewContext(fs.readFileSync('js/video-runtime.js','utf8').split('const STORAGE_KEY')[0] + ';result=I18N;', context);
const text = fs.readFileSync('js/video-page.js','utf8');
for (const match of text.matchAll(/Object\.assign\(I18N\.(ru|en|uk), (\{[\s\S]*?\})\);/g)) {
  vm.runInNewContext('Object.assign(result.' + match[1] + ',' + match[2] + ')', context);
}
process.stdout.write(JSON.stringify(context.result));
"""], cwd=ROOT, encoding="utf-8"))
VIDEO_I18N["ka"] = I18N["ka"]
for service in SERVICES:
    service["ka"] = KA_SERVICES[service["slug"]]
COPY = {
    "ka": {
        "title": "ვებსაიტები, პროგრამები და AI ავტომატიზაცია | BlackStack Studio",
        "description": "BlackStack Studio ქმნის ვებსაიტებს, აპლიკაციებს, Telegram ბოტებსა და AI ავტომატიზაციას ბიზნესისთვის. დიზაინი, ინტეგრაციები, გაშვება და მხარდაჭერა.",
        "home": "მთავარი", "services": "სერვისები", "scope": "რას ვქმნით",
        "delivery": "როგორ ვმუშაობთ", "estimate": "ფასი, ვადები და სამუშაოს დაწყება",
        "proof": "რით დავიწყოთ", "related": "სხვა მიმართულებები", "more": "ვრცლად სერვისის შესახებ",
        "cta": "განვიხილოთ პროექტი", "design": "დიზაინის პორტფოლიო", "contact": "დაუკავშირდით BlackStack-ს",
        "note": "აღწერეთ ამოცანა, მიმდინარე პროცესი და სასურველი შედეგი. შეგიძლიათ დაურთოთ ბმულები და მაგალითები.",
        "privacy": "კონფიდენციალურობა (რუსულად)", "terms": "მუშაობის პირობები (რუსულად)",
    },
    "ru": {
        "title": "Разработка сайтов, Telegram-ботов и ПО | BlackStack Studio",
        "description": "BlackStack Studio: разработка сайтов и приложений, Telegram-боты, AI-агенты и автоматизация бизнеса. Дизайн, интеграции, запуск и поддержка проектов.",
        "home": "Главная", "services": "Услуги", "scope": "Что можем сделать",
        "delivery": "Как проходит работа", "estimate": "От чего зависит цена",
        "proof": "Что ещё учесть", "related": "Другие услуги", "more": "Подробнее об услуге",
        "cta": "Обсудить проект", "design": "Портфолио дизайна", "contact": "Связаться с BlackStack",
        "note": "В боте можно описать задачу и приложить ссылку или скриншот.",
        "privacy": "Конфиденциальность", "terms": "Условия работы",
    },
    "en": {
        "title": "Website and Software Development | BlackStack Studio",
        "description": "BlackStack Studio builds websites, applications, Telegram bots and AI automation. Design, API integrations, launch and support for your business.",
        "home": "Home", "services": "Services", "scope": "What we build",
        "delivery": "How the work happens", "estimate": "What affects the price",
        "proof": "A detail worth checking", "related": "Related services", "more": "Explore this service",
        "cta": "Discuss your project", "design": "Design portfolio", "contact": "Contact BlackStack",
        "note": "Tell us what you need in the bot. Add a link or screenshot if you have one.",
        "privacy": "Privacy policy (Russian)", "terms": "Terms (Russian)",
    },
    "uk": {
        "title": "Розробка сайтів, ПЗ та AI-автоматизація | BlackStack Studio",
        "description": "BlackStack Studio: розробка сайтів і застосунків, Telegram-боти, AI-агенти та автоматизація бізнесу. Дизайн, інтеграції, запуск і підтримка проєктів.",
        "home": "Головна", "services": "Послуги", "scope": "Які завдання вирішуємо",
        "delivery": "Як відбувається робота", "estimate": "Вартість, строки та початок роботи",
        "proof": "З чого почати", "related": "Інші напрями", "more": "Докладніше про послугу",
        "cta": "Обговорити проєкт", "design": "Портфоліо дизайну", "contact": "Зв’язатися з BlackStack",
        "note": "Опишіть завдання, поточний процес і бажаний результат. Можна додати посилання та приклади.",
        "privacy": "Конфіденційність (російською)", "terms": "Умови роботи (російською)",
    },
}


def path_for(lang, slug=""):
    return ("/" if lang == "ru" else f"/{lang}/") + (f"services/{slug}/" if slug else "")


def write(path, content):
    destination = ROOT / path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content.rstrip() + "\n", encoding="utf-8", newline='\n')


def soup_of(html):
    return BeautifulSoup(html, "html.parser")


def tag(soup, tag_name, **attrs):
    return soup.new_tag(tag_name, attrs=attrs)


def localized_route(lang, route):
    return ("" if lang == "ru" else f"/{lang}") + route


def language_menu(lang, route, languages=LANGS):
    names = {"ru": "Русский", "en": "English", "uk": "Українська", "ka": "ქართული"}
    labels = {"ru": "Выбрать язык", "en": "Choose language", "uk": "Обрати мову", "ka": "ენის არჩევა"}
    links = "".join(f'<a data-language="{code}" href="{localized_route(code, route)}" hreflang="{code}" lang="{code}"'
                    f'{" aria-current=\"page\"" if code == lang else ""}>{names[code]}</a>' for code in languages)
    return soup_of(f'''<details class="language-menu" data-ui="language"><summary aria-label="{lang.upper()}, {labels[lang]}">
<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c5 5 5 13 0 18-5-5-5-13 0-18Z"/></svg>
<span>{lang.upper()}</span><svg class="language-chevron" aria-hidden="true" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.5"><path d="m2 4 4 4 4-4"/></svg>
</summary><nav aria-label="{labels[lang]}">{links}</nav></details>''').details


def language_assets(soup, lang, route, languages=LANGS):
    if lang in catalogue.LOCALES and not soup.select_one('link[href^="/css/capabilities.css"]'):
        soup.head.append(tag(soup, "link", rel="stylesheet", href="/css/capabilities.css?v=20261215"))
    for old in soup.select('.language-menu, script[src^="/js/language.js"], script[src^="/js/privacy.js"], link[href^="/css/privacy.css"], link[href^="/assets/fonts/legacy.css"], link[href^="/css/language.css"], link[href="/assets/fonts/georgian.css"], link[href*="fonts.googleapis.com"], link[href*="fonts.gstatic.com"]'):
        old.decompose()
    menu = language_menu(lang, route, languages)
    old = soup.select_one("#langSwitch") or soup.select_one('.service-nav nav[aria-label="Language"]')
    if old:
        old.replace_with(menu)
    else:
        header = soup.select_one(".design-nav, .terms-nav, .privacy-nav, .case-nav, .legal-nav")
        if header:
            header.append(menu)
    soup.head.insert(0, tag(soup, "script", src="/js/language.js?v=seo20261213"))
    soup.head.insert(0, tag(soup, "script", src="/js/privacy.js?v=20261215"))
    if FUNNEL_ENDPOINT:
        endpoint = urlsplit(FUNNEL_ENDPOINT)
        if (endpoint.scheme != "https" or endpoint.path != "/funnel" or endpoint.query or endpoint.fragment
                or not endpoint.hostname or not endpoint.hostname.endswith(".blackstackstudio.com")
                or endpoint.username or endpoint.password or endpoint.port):
            raise ValueError("The funnel collector must use /funnel on an HTTPS subdomain of blackstackstudio.com")
        soup.head.insert(0, tag(soup, "meta", name="blackstack-funnel", content=FUNNEL_ENDPOINT))
        soup.head.append(tag(soup, "script", src="/js/funnel.js?v=20261215", defer=""))
    soup.head.append(tag(soup, "link", rel="stylesheet", href="/css/privacy.css?v=20261127b"))
    if not soup.select_one('link[href^="/assets/fonts/legacy.css"]'):
        soup.head.append(tag(soup, "link", rel="stylesheet", href="/assets/fonts/legacy.css?v=20261127"))
    soup.head.append(tag(soup, "link", rel="stylesheet", href="/css/language.css?v=20261027"))
    if not soup.select_one('link[href="/assets/fonts/georgian.css"]'):
        soup.head.append(tag(soup, "link", rel="stylesheet", href="/assets/fonts/georgian.css"))
    if lang == "ka" and not soup.select_one('script[src^="/js/i18n-ka.js"]'):
        soup.head.insert(1, tag(soup, "script", src="/js/i18n-ka.js?v=20261027"))
    changed_scripts = {"/js/main.js", "/js/site.js", "/js/video-runtime.js", "/js/refinement.js",
                       "/js/spiral-integration.js", "/portfolio/showcase.js"}
    for script in soup.select('script[src]'):
        path = script["src"].split("?")[0]
        if path in changed_scripts:
            script["src"] = path + "?v=locale20261027"
        if path == "/js/spiral-integration.js":
            script["src"] = path + "?v=spiral20261119"
        if path in {"/js/site.js", "/js/i18n.js", "/js/i18n-ka.js", "/js/video-runtime.js"}:
            script["src"] = path + "?v=contact20261120"
        if path in {'/js/site.js', '/js/i18n.js', '/js/i18n-ka.js', '/js/video-runtime.js', '/js/video-page.js', '/js/spiral-integration.js', '/js/three-scene.js'}:
            script['src'] = path + '?v=privacy20261127'
        if path in {'/js/site.js', '/js/i18n.js', '/js/i18n-ka.js'}:
            script['src'] = path + '?v=seo20261213b'
        if path == '/js/site.js':
            script['src'] = path + '?v=seo20261215'
    for link in soup.select('link[href]'):
        if link["href"].split("?")[0] == "/css/spiral-integration.css":
            link["href"] = "/css/spiral-integration.css?v=spiral20261119"
    for link in soup.select('a[href]'):
        if link.has_attr("data-language"):
            continue
        href = link["href"]
        if href in ('/privacy.html', '/cookies.html', '/terms.html'):
            link['href'] = localized_route(lang, href)
            link.string = LEGAL_LABELS[lang][('privacy', 'cookies', 'terms').index(href[1:-5])]
            for attribute in ('data-i18n', 'data-i18n-attr'):
                link.attrs.pop(attribute, None)
            continue
        if href.startswith(("/design/", "/montage/", "/services/")) or href in ("/industries/", "/cases/", "/tenders/"):
            link["href"] = localized_route(lang, href)
        elif href == "/" or href.startswith("/#"):
            link["href"] = localized_route(lang, href)
    footer = soup.select_one('footer')
    if footer:
        privacy_link = footer.select_one('a[href$="/privacy.html"]')
        if privacy_link:
            target = privacy_link.parent
        else:
            target = tag(soup, 'nav', **{'class':'privacy-footer-links', 'aria-label':LEGAL[lang]['settings']})
            footer.append(target)
        for index, kind in enumerate(('privacy', 'cookies', 'terms')):
            href = localized_route(lang, '/' + kind + '.html')
            if not footer.select_one(f'a[href="{href}"]'):
                link = tag(soup, 'a', href=href)
                link.string = LEGAL_LABELS[lang][index]; target.append(link)
        if not footer.select_one('[data-privacy-settings]'):
            button = tag(soup, 'button', type='button', **{'data-privacy-settings': ''})
            button.string = LEGAL[lang]['settings']; target.append(button)


def translate_page(soup, lang):
    for text in list(soup.body.find_all(string=True)):
        if text.parent.name in ("script", "style"):
            continue
        value = text.strip()
        if value in PAGE_COPY[lang]:
            text.replace_with(str(text).replace(value, PAGE_COPY[lang][value]))
    for element in soup.select('[aria-label], [placeholder], [title]'):
        for attr in ("aria-label", "placeholder", "title"):
            if element.get(attr) in PAGE_COPY[lang]:
                element[attr] = PAGE_COPY[lang][element[attr]]




def portfolio_index(lang, video):
    labels = {
        "ru": ("Список работ по дизайну", "Список видео и анимации"),
        "en": ("Design work index", "Video and animation index"),
        "uk": ("Список дизайн-робіт", "Список відео й анімації"),
        "ka": ("დიზაინის ნამუშევრების სია", "ვიდეოსა და ანიმაციის სია"),
    }
    if video:
        categories, works = VIDEO_INVENTORY
        names = {item["id"]: VIDEO_I18N[lang].get(item["labelKey"], "") for item in categories}
    else:
        categories, works = DESIGN_INVENTORY
        names = {item["id"]: PAGE_COPY[lang].get(item["label"], item["label"]) for item in categories}
    rows = []
    for item in sorted(works, key=lambda work: work["order"]):
        title = item.get("title")
        if not title:
            continue
        category = ", ".join(names[key] for key in item["categories"] if names.get(key))
        extra = f' <span class="work-index-category">{escape(category)}</span>' if category else ""
        rows.append(f'<li><span data-project-title>{escape(title)}</span>{extra}</li>')
    return soup_of(f'<details class="work-index" id="work-index"><summary>{labels[lang][int(video)]}</summary>'
                   f'<ul>{"".join(rows)}</ul></details>').details

DESIGN_INVENTORY = json.loads(subprocess.check_output(
    ["node", "--disable-warning=MODULE_TYPELESS_PACKAGE_JSON", "--input-type=module", "-e",
     "import {CATEGORIES, WORKS} from './portfolio/works.js'; "
     "process.stdout.write(JSON.stringify([CATEGORIES, WORKS]));"],
    cwd=ROOT, encoding="utf-8",
))
VIDEO_INVENTORY = json.loads(subprocess.check_output(
    ["node", "-e", r"""const fs = require('node:fs'), vm = require('node:vm');
    const source = fs.readFileSync('js/video-works.js', 'utf8');
    process.stdout.write(JSON.stringify(vm.runInNewContext(source + ';[VIDEO_CATEGORIES, VIDEO_WORKS]')));"""],
    cwd=ROOT, encoding="utf-8",
))


def portfolio_page(lang, route, source):
    soup = soup_of(source)
    soup.html["lang"] = lang
    translate_page(soup, lang)
    video = route == "/montage/"
    if not video:
        soup.body["class"] = list(soup.body.get("class", [])) + ["bs-design"]
    if video:
        for element in soup.select('[data-i18n]'):
            key = element["data-i18n"]
            if key not in VIDEO_I18N[lang]:
                raise ValueError(f'Missing {lang} video translation: {key}')
            element.string = VIDEO_I18N[lang][key]
    titles = {
        "ru": ("Веб-дизайн и графический дизайн | BlackStack Studio", "Видеомонтаж для бизнеса | BlackStack Studio"),
        "en": ("Web and Graphic Design | BlackStack Studio", "Video Editing for Business | BlackStack Studio"),
        "uk": ("Дизайн-портфоліо | BlackStack Studio", "Відеомонтаж | BlackStack Studio"),
        "ka": ("დიზაინი | BlackStack Studio", "ვიდეომონტაჟი | BlackStack Studio"),
    }
    descriptions = {
        "ru": ("Инфографика, презентации, веб-дизайн, логотипы, фирменный стиль и графика. Портфолио участников BlackStack Studio.", "Монтаж BlackStack Studio: Reels, Shorts, YouTube, 2D- и 3D-анимация, горизонтальные и AI-видео. Работы специалистов нашей команды."),
        "en": ("Infographics, presentations, web design, logos, brand identities and graphics. Explore work by the designers at BlackStack Studio.", "BlackStack Studio video editing: Reels, Shorts, YouTube, 2D and 3D animation, landscape and AI videos. Work by our team’s editors."),
        "uk": ("Інфографіка, презентації, вебдизайн, логотипи, фірмовий стиль і графіка. Портфоліо учасників BlackStack Studio.", "Відеомонтаж BlackStack Studio: Reels, Shorts, YouTube, 2D- та 3D-анімація, горизонтальні й AI-відео. Роботи фахівців нашої команди."),
        "ka": ("ინფოგრაფიკა, პრეზენტაციები, ვებდიზაინი, ლოგოტიპები, ბრენდის იდენტობა და გრაფიკა. BlackStack Studio-ს დიზაინერების პორტფოლიო.", "BlackStack Studio: Reels, Shorts, YouTube, 2D და 3D ანიმაცია, ჰორიზონტალური და AI ვიდეოები. ჩვენი გუნდის მონტაჟის სპეციალისტების ნამუშევრები."),
    }
    for link in soup.select('a[data-bot-link]'):
        link["href"] = f'https://t.me/blackstackstudio_bot?start=web_{lang}_{"video" if video else "design"}_{link["data-bot-link"]}'
    soup.main.append(portfolio_index(lang, video))
    if lang not in catalogue.LOCALES:
        soup.head.append(tag(soup, "link", rel="stylesheet", href="/css/capabilities.css?v=20261215"))
    capabilities = catalogue.capability_section(lang, "montage" if video else "design")
    if capabilities:
        soup.main.append(soup_of(capabilities).section)
    path = localized_route(lang, route)
    alternates = {**{code: localized_route(code, route) for code in LANGS}, "x-default": route}
    metadata(soup, lang, path, titles[lang][int(video)], descriptions[lang][int(video)], alternates)
    language_assets(soup, lang, route)
    if not video:
        soup.head.insert(2, tag(soup, "script", src="/js/page-copy.js?v=20261027"))
    write(path.lstrip("/") + "index.html", str(soup))


def refinement(soup):
    """Keep the accepted visual layer on every generated public page."""
    soup.html["data-refined"] = "20261026b"
    classes = list(soup.body.get("class", []))
    if "bs-refined" not in classes:
        classes.append("bs-refined")
    if soup.select_one("#heroCanvas") and "bs-home" not in classes:
        classes.append("bs-home")
    soup.body["class"] = classes
    styles = ("/assets/fonts/onest.css", "/css/refinement.css?v=usability20261026")
    for href in styles:
        for old in soup.select("link[href]"):
            if old["href"].split("?")[0] == href.split("?")[0]:
                old.decompose()
        soup.head.append(tag(soup, "link", rel="stylesheet", href=href))
    for script in list(soup.select("script[src]")):
        path = script["src"].split("?")[0]
        if path == "/js/refinement.js":
            script.decompose()
        elif path in ("/js/main.js", "/js/cursor.js", "/js/three-scene.js", "/js/spiral-integration.js", "/portfolio/showcase.js"):
            script["src"] = path + "?v=usability20261026"
    for link in soup.select('link[href]'):
        if link["href"].split("?")[0] == "/css/spiral-integration.css":
            link["href"] = "/css/spiral-integration.css?v=usability20261026"
    soup.body.append(tag(soup, "script", src="/js/refinement.js?v=usability20261026", defer=""))


def metadata(soup, lang, path, title, description, alternates=None, service=None):
    refinement(soup)
    title, description = str(title), str(description)
    head = soup.head
    for item in head.select('title, meta[name="description"], meta[name="robots"], meta[property^="og:"], meta[name^="twitter:"], link[rel="canonical"], link[hreflang], script[type="application/ld+json"]'):
        item.decompose()
    for item in list(head.children):
        if isinstance(item, NavigableString) and not item.strip():
            item.extract()
    title_tag = tag(soup, "title")
    title_tag.string = title
    head.append(title_tag)
    head.append(tag(soup, "meta", **{"name": "description", "content": description}))
    head.append(tag(soup, "meta", **{"name": "robots", "content": "index, follow, max-image-preview:large"}))
    head.append(tag(soup, "link", rel="canonical", href=ORIGIN + path))
    for key, href in (alternates or {}).items():
        head.append(tag(soup, "link", rel="alternate", hreflang=key, href=ORIGIN + href))
    values = {
        "og:type": "website", "og:site_name": "BlackStack Studio", "og:title": title,
        "og:description": description, "og:url": ORIGIN + path,
        "og:image": ORIGIN + "/assets/logo.png", "og:image:width": "640", "og:image:height": "640",
        "og:image:alt": "BlackStack Studio", "og:locale": LOCALES[lang],
    }
    for key, value in values.items():
        head.append(tag(soup, "meta", property=key, content=value))
    for key in (alternates or {}):
        if key in LOCALES and key != lang:
            head.append(tag(soup, "meta", property="og:locale:alternate", content=LOCALES[key]))
    for key, value in {"card": "summary", "title": title, "description": description,
                       "image": ORIGIN + "/assets/logo.png", "image:alt": "BlackStack Studio"}.items():
        head.append(tag(soup, "meta", **{"name": "twitter:" + key, "content": value}))
    graph = [
        {"@type": "Organization", "@id": ORIGIN + "/#organization", "name": "BlackStack Studio",
         "url": ORIGIN + "/", "logo": ORIGIN + "/assets/logo.png", "email": "blackstackst@gmail.com",
         "description": I18N[lang]['hero.typed'],
         "sameAs": ["https://www.instagram.com/blackstack_studio/"],
         "contactPoint": {"@type":"ContactPoint", "contactType":"customer service", "email":"blackstackst@gmail.com", "url":"https://t.me/blackstack_manager2", "availableLanguage":list(LANGS)}},
        {"@type": "WebSite", "@id": ORIGIN + "/#website", "url": ORIGIN + "/",
         "name": "BlackStack Studio", "publisher": {"@id": ORIGIN + "/#organization"}, "inLanguage": list(LANGS)},
        {"@type": "WebPage", "@id": ORIGIN + path + "#webpage", "url": ORIGIN + path,
         "name": title, "description": description, "inLanguage": lang,
         "isPartOf": {"@id": ORIGIN + "/#website"}, "about": {"@id": ORIGIN + "/#organization"}},
    ]
    if service:
        graph.append({"@type": "Service", "@id": ORIGIN + path + "#service", "name": service["title"],
                      "description": service["description"], "url": ORIGIN + path,
                      "provider": {"@id": ORIGIN + "/#organization"}})
        graph[2]["mainEntity"] = {"@id": ORIGIN + path + "#service"}
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": COPY[lang]["home"], "item": ORIGIN + path_for(lang)},
            {"@type": "ListItem", "position": 2, "name": service["title"], "item": ORIGIN + path},
        ]})
    script = tag(soup, "script", type="application/ld+json")
    script.string = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("<", "\\u003c")
    head.append(script)


def alternatives(route="/", languages=LANGS):
    return {**{lang: localized_route(lang, route) for lang in languages}, "x-default": route}


def published_languages(item):
    return tuple(lang for lang in LANGS if lang in item)


def linked_item(url, label):
    return f'<li><a href="{url}">{escape(label)}</a></li>'


def home_services(lang):
    _, _, label, _ = COMMERCIAL[lang]
    groups = []
    for group in CATALOGUE:
        title, body = group[lang]
        rows = "".join(linked_item(path_for("ru", item["slug"]), item[lang]["title"])
                       for item in LANDINGS if item["parent"] == group["slug"] and lang in item)
        links = f"<ul>{rows}</ul>" if rows else ""
        url = group.get("route", path_for("ru", group["slug"]))
        groups.append(f'<div class="home-services__group"><div><h3><a href="{url}">{escape(title)}</a></h3>'
                      f'<p>{escape(body)}</p></div>{links}</div>')
    return soup_of(f'<section class="section home-services" id="services"><div class="section__header">'
                   f'<h2 class="section__title">{escape(label)}</h2></div>{catalogue.navigation(lang)}'
                   f'<div>{"".join(groups)}</div></section>').section


def home(lang):
    soup = soup_of((ROOT / "seo/home.html").read_text(encoding="utf-8"))
    soup.html["lang"] = lang
    translate_page(soup, lang)
    for el in soup.select("[data-i18n]"):
        key = el["data-i18n"]
        if key not in I18N[lang]:
            raise ValueError(f"Missing {lang} translation: {key}")
        el.string = I18N[lang][key]
        if el.get("data-i18n-attr"):
            el[el["data-i18n-attr"]] = I18N[lang][key]
    soup.select_one("#typewriter").string = I18N[lang]["hero.typed"]
    _, bot, label, _ = COMMERCIAL[lang]
    soup.select_one('a[href="#services"]').string = label
    soup.select_one('.nav__cta')["aria-label"] = bot
    projects = soup.select_one('#projects')
    projects.insert_after(home_services(lang))
    if projects:
        projects.clear()
        heading = {'ru':'Проекты и концепты', 'en':'Projects and concepts', 'uk':'Проєкти та концепти', 'ka':'პროექტები და კონცეფციები'}[lang]
        statuses = {'ru':('концепт','под ключ','в запуске'), 'en':('concept','full delivery','launching'), 'uk':('концепт','під ключ','у запуску'), 'ka':('კონცეფცია','სრული პროექტი','გაშვების პროცესში')}[lang]
        gallery = tag(soup, 'div', **{'class':'project-fallback'})
        title = tag(soup, 'h2'); title.string = heading; gallery.append(title)
        listing = tag(soup, 'ul')
        for item in json.loads((ROOT / 'spiral/cases.json').read_text(encoding='utf-8')):
            entry = tag(soup, 'li')
            link = tag(soup, 'a', href=item['url'], target='_blank', rel='noopener noreferrer', **{'data-project-title':''})
            link.string = item['title']; entry.append(link)
            status = tag(soup, 'span'); status.string = statuses[0 if item['status']=='концепт' else 1 if item['status']=='под ключ' else 2]
            entry.append(status); listing.append(entry)
        gallery.append(listing)
        if lang in catalogue.LOCALES:
            gallery.append(soup_of(catalogue.link("/cases/", catalogue.NAV["cases"][lang])).a)
        projects.append(gallery)
        soup.head.append(tag(soup, 'link', rel='stylesheet', href='/css/seo-fallback.css?v=20261127'))
    for el in soup.select(".now__val"):
        if el.get_text() == "1ч":
            el.string = {"ru": "1ч", "en": "1h", "uk": "1 год", "ka": "1 სთ"}[lang]
    # Preserve accessible, real numbers in HTML before counters animate.
    for el in soup.select("[data-count]"):
        suffixes = {"en": {"ч": "h", " дн": " days"}, "uk": {"ч": " год", " дн": " дн"}, "ka": {"ч": " სთ", " дн": " დღე"}}
        if el.get("data-suffix") in suffixes.get(lang, {}):
            el["data-suffix"] = suffixes[lang][el["data-suffix"]]
        el.string = el.get("data-prefix", "") + el["data-count"] + el.get("data-suffix", "")
    for el in soup.select("#langSwitch [data-lang]"):
        language = el["data-lang"]
        el.name = "a"
        el["href"] = path_for(language)
        el["hreflang"] = language
        el["lang"] = language
        el["aria-label"] = {"ru": "Русский", "en": "English", "uk": "Українська"}[language]
        el["class"] = ["lang-switch__btn"] + (["is-active"] if language == lang else [])
        if language == lang:
            el["aria-current"] = "page"
    for el in soup.select("[href], [src]"):
        for attr in ("href", "src"):
            value = el.get(attr, "")
            if value and not value.startswith(("/", "#", "https:", "http:", "mailto:", "data:")):
                el[attr] = "/" + value
    for el in soup.select("[data-email-link]"):
        el["href"] = "mailto:blackstackst@gmail.com"
    for el in soup.select("[data-bot-link]"):
        el["href"] = f"https://t.me/blackstackstudio_bot?start=web_{lang}_home_{el['data-bot-link']}"
        el["target"] = "_blank"
        el["rel"] = "noopener noreferrer"
    for el in soup.select("[data-ig-link]"):
        el["href"] = "https://www.instagram.com/blackstack_studio/"
    for index, key in ((0, "m1.name"), (1, "m2.name")):
        soup.select(".member__photo")[index]["alt"] = I18N[lang][key]
    for el in soup.select(".card__tags span"):
        if el.get_text() == "AI-агенты":
            el.string = {"ru": "AI-агенты", "en": "AI agents", "uk": "AI-агენტი", "ka": "AI აგენტები"}[lang]
    for service in SERVICES:
        title = soup.select_one(f'[data-i18n="card{service["card"]}.title"]')
        if title is None:
            continue
        article = title.find_parent("article")
        link = tag(soup, "a", href=path_for(lang, service["slug"]), **{"class": "service-link"})
        link.string = COPY[lang]["more"] + " →"
        article.append(link)
    if not soup.select_one('main'):
        first, last = soup.select_one('#hero'), soup.select_one('#contact')
        main = tag(soup, 'main', id='mainContent')
        first.insert_before(main)
        node = first
        while node is not None:
            following = node.next_sibling
            main.append(node.extract())
            if node is last:
                break
            node = following
    for key, slug in (("footer.col1.1", "web-development"), ("footer.col1.2", "automation-ai"), ("footer.col1.4", "automation-ai")):
        soup.select_one(f'[data-i18n="{key}"]')["href"] = path_for(lang, slug)
    soup.select_one('[data-i18n="footer.col1.3"]')["href"] = "/design/"
    # Add real links on the interface-design card too.
    design_title = soup.select_one('[data-i18n="card3.title"]')
    if design_title is not None:
        design = design_title.find_parent("article")
        link = tag(soup, "a", href="/design/", **{"class": "service-link"})
        link.string = COPY[lang]["design"] + " →"
        design.append(link)
    main_script = soup.find("script", src=re.compile(r"/js/main\.js"))
    main_script["src"] = "/js/main.js?v=seo2"
    main_script.insert_before(tag(soup, "script", src="/js/i18n.js?v=seo2", defer=""))
    soup.find("link", href=re.compile(r"/css/style\.css"))["href"] = "/css/style.css?v=seo2"
    metadata(soup, lang, path_for(lang), COPY[lang]["title"], COPY[lang]["description"], alternatives())
    language_assets(soup, lang, "/")
    for script in soup.select('script[src^="/js/i18n.js?"], script[src^="/js/i18n-ka.js?"]'):
        script["src"] = script["src"].split("?", 1)[0] + "?v=team20261214"
    soup.head.append(tag(soup, "link", rel="stylesheet", href="/css/home-services.css?v=20261213b"))
    write(path_for(lang).lstrip("/") + "index.html", str(soup))


def commercial_page(lang, page):
    content = page[lang]
    ui = COPY[lang]
    direct, bot, _, faq_label = COMMERCIAL[lang]
    project_label, scenario_label, message_label = CASE_LABELS[lang]
    languages = published_languages(page)
    slug = page["slug"]
    route = path_for("ru", slug)
    path = localized_route(lang, route)
    group = page.get("parent", slug)
    parent = next(item for item in SERVICES if item["slug"] == group)
    parent_link = (f'<a href="{path_for("ru", group)}">{escape(parent[lang]["title"])}</a>'
                   if "parent" in page else escape(ui["services"]))

    def section(title, text):
        return f'<section><h2>{escape(title)}</h2><p>{escape(text)}</p></section>'

    bot = content.get("cta", bot)

    def actions(position):
        origin = f'{slug}_{position}' if "parent" in page else position
        bot_url = f'https://t.me/blackstackstudio_bot?start=web_{lang}_{group}_{origin}'
        return (f'<a class="cta" data-bot-link="{position}" data-bot-route="{group}" '
                f'data-bot-position="{origin}" href="{bot_url}">{escape(bot)} ↗</a>')

    primary = actions("hero")
    if "cta" in content:
        primary = (f'<div class="service-actions">{primary}'
                   f'<a data-tg-link href="{MANAGER}">{message_label}</a></div>')
    points = "".join(f"<li>{escape(point)}</li>" for point in content["scope"])
    sections = f'<section><h2>{ui["scope"]}</h2><ul>{points}</ul></section>'
    if content.get("scenario"):
        sections = section(scenario_label, content["scenario"]) + sections
    sections += "".join(section(ui[key], content[key]) for key in ("delivery", "estimate", "proof") if content.get(key))
    sections += catalogue.capability_section(lang, slug)
    if "case" in page:
        project = CASES[page["case"]][lang]
        project_url = localized_route(lang, f'/cases/{page["case"]}/')
        sections += (f'<section><h2>{project_label}</h2>'
                     f'<a href="{project_url}">{escape(project["title"])}</a></section>')
    if content.get("faq"):
        answers = "".join(f'<div><h3>{escape(q)}</h3><p>{escape(a)}</p></div>' for q, a in content["faq"])
        sections += f'<section class="service-faq"><h2>{escape(faq_label)}</h2>{answers}</section>'
    related = [item for item in LANDINGS if item["parent"] == group and item != page and lang in item]
    related += [item for item in LANDINGS
                if item["slug"] in page.get("related_services", ()) and lang in item and item not in related]
    related += [item for item in SERVICES if item != page]
    links = "".join(linked_item(path_for("ru", item["slug"]), item[lang]["title"]) for item in related)
    links += linked_item("/design/", ui["design"])
    if slug == "telegram-bots" and lang in catalogue.LOCALES:
        label = catalogue.COPY[lang]["demos"]
        demo_path = localized_route(lang, "/cases/") + "#telegram-demos"
        sections += f'<section><h2>{label}</h2>{catalogue.link(demo_path, label)}</section>'
    contact = actions("contact")
    soup = soup_of(f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#080808"><link rel="icon" href="/assets/logo.png" type="image/png">
<link rel="stylesheet" href="/css/services.css?v=20261215"></head><body>
<header class="service-nav"><a class="brand" href="{path_for(lang)}">BlackStack Studio</a>
<a class="service-nav__services" href="{path_for(lang)}#services">{ui["services"]}</a><nav aria-label="Language"></nav></header>
<main><nav class="breadcrumb" aria-label="{ui["services"]}"><a href="{path_for(lang)}">{ui["home"]}</a> / {parent_link}</nav>
<h1>{escape(content["title"])}</h1><p class="intro">{escape(content["intro"])}</p>
{primary}{sections}
<section><h2>{ui["related"]}</h2><ul>{links}</ul></section>
<section class="contact"><h2>{ui["contact"]}</h2><p>{ui["note"]}</p>{contact}
<div class="service-contact-links"><a data-tg-link href="{MANAGER}">{escape(direct)}</a>
<a href="mailto:blackstackst@gmail.com">blackstackst@gmail.com</a></div></section></main>
<footer><a href="{path_for(lang)}">BlackStack Studio</a>{catalogue.navigation(lang)}</footer>
<script defer src="/js/site.js"></script></body></html>""")
    metadata(soup, lang, path, content["title"] + " | BlackStack Studio", content["description"],
             alternatives(route, languages), content)
    language_assets(soup, lang, route, languages)
    write(path.lstrip("/") + "index.html", str(soup))
    return path



def case_page(lang, slug, project):
    route = f"/cases/{slug}/"
    path = localized_route(lang, route)
    languages = tuple(project)
    content = project[lang]
    title = escape(content["title"])
    ui = COPY[lang]
    contact = COMMERCIAL[lang][1]
    paragraphs = "".join(f'<section><h2>{escape(heading)}</h2><p>{escape(body)}</p></section>'
                         for heading, body in content["sections"])
    links = "".join(linked_item(path_for("ru", service["slug"]), service[lang]["title"])
                    for service in LANDINGS if service["slug"] in ("telegram-bots", "lead-automation", "corporate-websites"))
    payload = f"web_{lang}_automation-ai_{slug}_contact"
    soup = soup_of(f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="/assets/logo.png"><link rel="stylesheet" href="/css/services.css?v=20261215"></head>
<body><header class="service-nav"><a class="brand" href="/">BlackStack Studio</a><nav aria-label="Language"></nav></header>
<main><nav class="breadcrumb" aria-label="{ui["services"]}"><a href="/"> {ui["home"]}</a></nav>
<h1>{title}</h1><p class="intro">{escape(content["intro"])}</p>{paragraphs}
<section><h2>{ui["related"]}</h2><ul>{links}</ul></section>
<section class="contact"><h2>{ui["contact"]}</h2>
<a class="cta" data-bot-link="contact" data-bot-route="automation-ai" data-bot-position="{slug}_contact"
href="https://t.me/blackstackstudio_bot?start={payload}">{contact} ↗</a>
<div class="service-contact-links"><a data-tg-link href="{MANAGER}">{CASE_LABELS[lang][2]}</a>
<a href="mailto:blackstackst@gmail.com">blackstackst@gmail.com</a></div></section></main>
<footer><a href="/">BlackStack Studio</a></footer><script defer src="/js/site.js"></script></body></html>''')
    metadata(soup, lang, path, content["title"] + " | BlackStack Studio", content["description"], alternatives(route, languages))
    language_assets(soup, lang, route, languages)
    write(path.lstrip("/") + "index.html", str(soup))
    return path



def public_directory(lang, slug):
    names = {item["slug"]: item[lang]["title"] for item in [*SERVICES, *LANDINGS] if lang in item}
    names.update(zip(("design", "montage"), catalogue.SHOWCASE[lang]))
    if slug == "services":
        body = catalogue.catalogue_body(lang, names)
    elif slug == "industries":
        body = catalogue.industries_body(lang, names)
    elif slug == "cases":
        body = catalogue.case_directory_body(lang)
    else:
        body = catalogue.tender_body(lang)
    title, description, intro = catalogue.COPY[lang][slug]
    route = f"/{slug}/"
    path = localized_route(lang, route)
    soup = soup_of(catalogue.directory_markup(lang, slug, title, intro, body, MANAGER))
    metadata(soup, lang, path, title + " | BlackStack Studio", description, alternatives(route, catalogue.LOCALES))
    language_assets(soup, lang, route, catalogue.LOCALES)
    write(path.lstrip("/") + "index.html", str(soup))
    return path


def legal_page(lang, kind):
    ui, document = LEGAL[lang], LEGAL[lang][kind]
    path = localized_route(lang, '/' + kind + '.html')
    policy_sections = document['sections']
    if FUNNEL_ENDPOINT and kind == 'cookies':
        measurement = json.loads((ROOT / 'seo/funnel-policy.json').read_text(encoding='utf-8'))
        policy_sections = [*policy_sections, measurement[lang]]
    sections = ''.join('<section><h2>' + escape(section[0]) + '</h2>' + ''.join('<p>' + escape(p) + '</p>' for p in section[1:]) + '</section>' for section in policy_sections)
    links = ''.join(f'<a href="/{name}.html">{escape(LEGAL_LABELS[lang][index])}</a>' for index, name in enumerate(('privacy', 'cookies', 'terms')))
    operator = LEGAL['operator']
    details = ''
    if operator.get('name'):
        details = f'<section><h2>{escape(ui["operatorLabel"])}</h2><p>' + '<br>'.join(escape(str(operator[key])) for key in ('name','country','address') if operator.get(key)) + '</p></section>'
    providers = ''
    if kind != 'terms':
        providers = '<section><h2>' + escape(ui['providers']) + '</h2><ul>' + ''.join(f'<li><a href="{url}" target="_blank" rel="noopener noreferrer">{label}</a></li>' for label,url in (
            ('GitHub Pages / GitHub','https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement'),
            ('Telegram','https://telegram.org/privacy'),('Google / YouTube / Gmail','https://policies.google.com/privacy'),
            ('Hetzner','https://www.hetzner.com/legal/privacy-policy/'))) + '</ul></section>'
    soup = soup_of(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#090b0c"><link rel="icon" href="/assets/logo.png"><link rel="stylesheet" href="/assets/fonts/onest.css"><link rel="stylesheet" href="/css/legal.css?v=20261127"></head><body class="legal-page"><header class="legal-nav"><a class="legal-brand" href="{path_for(lang)}">BlackStack Studio</a></header><main class="legal-main"><a href="{path_for(lang)}">{escape(ui['home'])}</a><h1>{escape(document['title'])}</h1><p class="legal-updated">{escape(ui['updated'])}</p><nav class="legal-toc">{links}</nav>{details}{sections}{providers}<div class="legal-contact"><p>{escape(ui['contact'])}</p><a href="mailto:blackstackst@gmail.com">blackstackst@gmail.com</a> · <a data-tg-link href="https://t.me/blackstack_manager2">@blackstack_manager2</a></div></main><footer class="legal-footer">{links}<a href="{path_for(lang)}">BlackStack Studio</a></footer><script defer src="/js/site.js"></script></body></html>''')
    metadata(soup, lang, path, document['title'] + ' | BlackStack Studio', document['description'],
             {**{code:localized_route(code, '/' + kind + '.html') for code in LANGS}, 'x-default':'/' + kind + '.html'})
    language_assets(soup, lang, '/' + kind + '.html')
    write(path.lstrip('/'), str(soup))
    return path


def main():
    write("js/i18n-ka.js", "window.BlackStackGeorgian = " + json.dumps(I18N["ka"], ensure_ascii=False) + ";")
    write("js/page-copy.js", "window.BlackStackPages = " + json.dumps(PAGE_COPY, ensure_ascii=False) + ";")
    paths = []
    for lang in LANGS:
        home(lang)
        paths.append(path_for(lang))
        for service in [*SERVICES, *LANDINGS]:
            if lang in service:
                paths.append(commercial_page(lang, service))
    for lang in catalogue.LOCALES:
        for slug in catalogue.NAV:
            paths.append(public_directory(lang, slug))
    for slug, project in CASES.items():
        for lang in project:
            paths.append(case_page(lang, slug, project))
    for route in ("/design/", "/montage/"):
        template_path = ROOT / ("seo/" + route.strip("/") + ".html")
        source = template_path.read_text(encoding="utf-8")
        for lang in LANGS:
            portfolio_page(lang, route, source)
            paths.append(localized_route(lang, route))
    for lang in LANGS:
        for kind in ('privacy', 'cookies', 'terms'):
            paths.append(legal_page(lang, kind))
    instagram = soup_of((ROOT / 'instagram/index.html').read_text(encoding='utf-8'))
    language_assets(instagram, 'ru', '/')
    for link in instagram.select('[data-bot-link]'):
        link['href'] = 'https://t.me/blackstackstudio_bot?start=web_ru_home_contact'
    write('instagram/index.html', str(instagram))
    template = soup_of((ROOT / "cases/template.html").read_text(encoding="utf-8"))
    if not template.find("meta", attrs={"name": "robots"}):
        template.head.append(tag(template, "meta", **{"name": "robots", "content": "noindex, follow"}))
    write("cases/template.html", str(template))
    ET.register_namespace("", "http://www.sitemaps.org/schemas/sitemap/0.9")
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    urlset = ET.Element(ns + "urlset")
    for path in paths:
        ET.SubElement(ET.SubElement(urlset, ns + "url"), ns + "loc").text = ORIGIN + path
    ET.indent(urlset)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(urlset, encoding="unicode"))
    write("robots.txt", "User-agent: *\nAllow: /\n\nSitemap: " + ORIGIN + "/sitemap.xml")
    print(f"Built {len(paths)} indexable pages with static content and metadata.")


if __name__ == "__main__":
    main()
