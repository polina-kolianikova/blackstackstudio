"""Public service index, industry examples, references and procurement pages."""
import json
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / "seo" / name).read_text(encoding="utf-8-sig"))


OFFERS = read("new-offers.json")
CAPABILITIES = read("capabilities.json")
INDUSTRIES = read("industries.json")
DEMOS = read("demos.json")
LOCALES = ("ru", "en")
NAV = {
    "services": {"ru": "Все услуги", "en": "All services"},
    "industries": {"ru": "Решения по отраслям", "en": "Industry solutions"},
    "cases": {"ru": "Работы и демо", "en": "Work and demos"},
    "tenders": {"ru": "Тендеры и закупки", "en": "Tenders and procurement"},
}
GROUPS = {
    "health": ("Здоровье, уход и спорт", "Health, personal care and fitness"),
    "food-retail": ("Торговля и общепит", "Retail and hospitality"),
    "education": ("Образование", "Education"),
    "services": ("Услуги и профессиональная практика", "Professional and local services"),
    "property-travel": ("Недвижимость, поездки и события", "Property, travel and events"),
    "operations": ("Производство, логистика и сети", "Operations and distribution"),
    "creators": ("Медиа, бренды и сообщества", "Media, brands and communities"),
    "digital": ("IT и цифровые продукты", "Technology and digital products"),
}
SHOWCASE = {
    "ru": ("Дизайн и оформление", "Видео и анимация"),
    "en": ("Design and visual identity", "Video and animation"),
}
COPY = {
    "ru": {
        "services": ("Услуги BlackStack Studio", "Каталог услуг BlackStack Studio: сайты, приложения, Telegram-боты, интеграции, ИИ, техническое сопровождение, дизайн и видео.", "Найдите свою задачу и откройте услугу. Можно заказать отдельный модуль или собрать проект из нескольких направлений."),
        "industries": ("Цифровые решения для разных отраслей", "Сайты, боты, запись и автоматизация для клиник, салонов, торговли, производства, образования и других отраслей.", "Примеры задач, которые можем реализовать для вашей отрасли. Состав и интеграции зависят от ваших процессов и систем."),
        "cases": ("Работы и демонстрационные проекты", "Открытые работы BlackStack Studio, собственный бот для заявок, портфолио дизайна и видео, отраслевые демонстрации Telegram-ботов.", "Здесь собраны открытые работы и отраслевые демонстрации. По запросу подберём примеры под вашу задачу и поделимся материалами, которые разрешено раскрывать."),
        "tenders": ("Разработка для тендеров и закупок", "BlackStack Studio участвует в тендерах по разработке сайтов, приложений, ботов, интеграциям и автоматизации. Примеры работ по запросу в пределах NDA.", "Участвуем в тендерах на разработку и доработку цифровых продуктов. Можем ответить на ТЗ, описать состав работ и подготовить оценку, этапы и зависимости для заявки."),
        "tools": "Что можем сделать", "scope": "Варианты работ", "nav": "Разделы сайта",
        "portfolio": "Открытое портфолио", "demos": "Демонстрационные Telegram-боты",
        "demo_note": "Названия и данные в демо условные. Можно посмотреть сценарии заявки. CRM, календарь и оплата в демо не подключены.",
        "brief_cta": "Отправить задачу", "tender_cta": "Отправить ТЗ на оценку",
        "contact": "Написать менеджеру", "case": "Как мы принимаем заявки через Telegram",
        "tender_sections": [
            ("Какие задачи берём", "Сайты и личные кабинеты, мобильные приложения, боты, интеграции и автоматизация. Берём новые проекты и отдельные модули в действующих системах. В оценке указываем границы работ и зависимости от сервисов заказчика."),
            ("Что приложить к запросу", "Пришлите ТЗ или ссылку на закупку, срок подачи, критерии отбора, обязательный состав ответа и требования к безопасности или инфраструктуре, если они есть."),
            ("Что можно включить в предложение", "По исходным требованиям подготовим технический подход, смету, этапы и критерии приёмки. Заранее отметим вопросы по доступам, интеграциям, поддержке и передаче исходников."),
            ("Опыт и конфиденциальность", "Часть проектов выполнена под NDA. По запросу подберём открытые или разрешённые обезличенные материалы. Формат раскрытия согласуем с учётом обязательств перед заказчиками."),
        ],
    },
    "en": {
        "services": ("BlackStack Studio services", "Browse BlackStack Studio services: websites, software, Telegram bots, integrations, AI, technical support, design and video.", "Find what you need and open the relevant service page. We can take on a single module or combine disciplines for a larger project."),
        "industries": ("Digital solutions by industry", "Websites, bots, booking and automation for clinics, retail, education, manufacturing, hospitality and other industries.", "Examples of what we can build for your industry. The scope depends on your processes and the systems you use."),
        "cases": ("Selected work and demos", "Explore BlackStack Studio work, our own enquiry bot, design and video portfolios, and industry-specific Telegram bot demonstrations.", "Explore the work and demos we can share publicly. For a specific brief, we can provide relevant examples where client agreements allow."),
        "tenders": ("Software development for tenders and procurement", "BlackStack Studio responds to tenders for websites, apps, bots, integrations and automation. Relevant work examples are available where agreements allow.", "We take part in tenders for new builds and improvements to existing digital products. Send the requirements if you need a scope, estimate, delivery stages and dependencies for a submission."),
        "tools": "What we can build", "scope": "Available services", "nav": "Site sections",
        "portfolio": "Public portfolio", "demos": "Telegram bot demos",
        "demo_note": "The names and data in the demos are fictional. You can try example enquiry flows. The demos have no live CRM, calendar or payment integration.",
        "brief_cta": "Send a brief", "tender_cta": "Send tender requirements",
        "contact": "Message the team", "case": "How our team handles website enquiries in Telegram",
        "tender_sections": [
            ("Project scope", "Websites and portals, mobile apps, bots, integrations and automation. We can deliver a new build or a defined module within an existing system. Our estimate covers the scope and dependencies on client systems."),
            ("What to send", "Share the brief or procurement link, submission deadline, evaluation criteria, required response format, and any security or hosting requirements."),
            ("What we can include in a proposal", "We can prepare a delivery approach, estimate, milestones and acceptance criteria. We flag dependencies around access, integrations, support and source code handover."),
            ("References and confidentiality", "Some work is covered by confidentiality agreements. We can provide public or anonymised references if sharing is permitted under the relevant agreement."),
        ],
    },
}


def service_path(slug):
    return f"/{slug}/" if slug in ("design", "montage") else f"/services/{slug}/"


def link(url, text):
    return f'<a href="{escape(url, quote=True)}">{escape(text)}</a>'


def navigation(lang):
    if lang not in LOCALES:
        return ""
    links = "".join(f'<li>{link(f"/{slug}/", names[lang])}</li>' for slug, names in NAV.items())
    return f'<nav class="catalogue-nav" aria-label="{COPY[lang]["nav"]}"><ul>{links}</ul></nav>'


def capability_section(lang, slug):
    if lang not in LOCALES:
        return ""
    items = [item for item in CAPABILITIES if item["page"] == slug]
    if not items:
        return ""
    parts = []
    for item in items:
        title, detail = item[lang]
        parts.append(f'<div id="{item["id"]}"><dt>{escape(title)}</dt><dd>{escape(detail)}</dd></div>')
    return f'<section class="capabilities"><h2>{COPY[lang]["scope"]}</h2><dl>{"".join(parts)}</dl></section>'


def catalogue_body(lang, service_names):
    groups = {}
    for item in CAPABILITIES:
        groups.setdefault(item["page"], []).append(item)
    sections = []
    directory = []
    for slug, items in groups.items():
        label = service_names[slug]
        directory.append(f'<li>{link("#" + slug, label)}</li>')
        url = service_path(slug)
        options = "".join(f'<li>{link(url + "#" + item["id"], item[lang][0])}</li>' for item in items)
        sections.append(f'<section id="{slug}"><h2>{link(url, label)}</h2><ul>{options}</ul></section>')
    return f'<nav class="catalogue-nav" aria-label="{COPY[lang]["tools"]}"><ul>{"".join(directory)}</ul></nav>' + "".join(sections)


def industries_body(lang, service_names):
    sections = []
    directory = []
    label_index = LOCALES.index(lang)
    for group, labels in GROUPS.items():
        label = labels[label_index]
        directory.append(f'<li>{link("#" + group, label)}</li>')
        scenarios = []
        for item in INDUSTRIES:
            if item["group"] != group:
                continue
            title, detail = item[lang]
            services = " · ".join(link(service_path(slug), service_names[slug]) for slug in item["services"])
            scenarios.append(f'<div id="{item["id"]}"><h3>{escape(title)}</h3><p>{escape(detail)}</p><p>{services}</p></div>')
        sections.append(f'<section id="{group}"><h2>{escape(label)}</h2><div class="industry-grid">{"".join(scenarios)}</div></section>')
    return f'<nav class="catalogue-nav" aria-label="{NAV["industries"][lang]}"><ul>{"".join(directory)}</ul></nav>' + "".join(sections)


def case_directory_body(lang):
    labels = COPY[lang]
    portfolio = [
        link("/cases/website-enquiry-bot/", labels["case"]),
        link("/design/#work-index", SHOWCASE[lang][0]),
        link("/montage/#work-index", SHOWCASE[lang][1]),
    ]
    links = "".join(f'<li>{entry}</li>' for entry in portfolio)
    demos = "".join(f'<li>{link(item["url"], item[lang])}<p>{escape(item["formats"][lang])}</p></li>'
                    for item in DEMOS)
    return (f'<section><h2>{labels["portfolio"]}</h2><ul>{links}</ul></section>'
            f'<section id="telegram-demos"><h2>{labels["demos"]}</h2><p>{labels["demo_note"]}</p><ul>{demos}</ul></section>')


def tender_body(lang):
    return "".join(f'<section><h2>{escape(title)}</h2><p>{escape(detail)}</p></section>'
                   for title, detail in COPY[lang]["tender_sections"])


def directory_markup(lang, slug, title, intro, body, manager):
    labels = COPY[lang]
    cta = labels["tender_cta"] if slug == "tenders" else labels["brief_cta"]
    payload = f"web_{lang}_home_{slug}_contact"
    email_url = "mailto:blackstackst@gmail.com"
    if slug == "tenders":
        email_url += "?subject=" + quote("Тендер BlackStack Studio" if lang == "ru" else "BlackStack Studio tender")
    return f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="/assets/logo.png"><link rel="stylesheet" href="/css/services.css?v=20261215">
<link rel="stylesheet" href="/css/capabilities.css?v=20261215"></head>
<body><header class="service-nav"><a class="brand" href="/">BlackStack Studio</a><nav aria-label="Language"></nav></header>
<main><h1>{escape(title)}</h1><p class="intro">{escape(intro)}</p>
{navigation(lang)}{body}
<section class="contact"><h2>{cta}</h2>
<a class="cta" data-bot-link="contact" data-bot-route="home" data-bot-position="{slug}_contact"
href="https://t.me/blackstackstudio_bot?start={payload}">{cta} ↗</a>
<div class="service-contact-links">{link(manager, labels["contact"])}{link(email_url, "blackstackst@gmail.com")}</div></section>
</main><footer><a href="/">BlackStack Studio</a></footer><script defer src="/js/site.js"></script></body></html>'''
