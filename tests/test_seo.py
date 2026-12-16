"""Validate the crawlable output, its routes, and the existing site links."""
import json
import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://blackstackstudio.com"


def file_for(url):
    path = unquote(urlsplit(url).path)
    return ROOT / path.lstrip("/") / "index.html" if path.endswith("/") else ROOT / path.lstrip("/")


class SeoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        xml = ET.parse(ROOT / "sitemap.xml")
        cls.urls = [node.text for node in xml.findall(".//{*}loc")]
        cls.pages = {url: BeautifulSoup(file_for(url).read_text(encoding="utf-8"), "html.parser") for url in cls.urls}

    def test_sitemap_and_robots(self):
        self.assertEqual(len(self.urls), 68)
        self.assertFalse(any("/cases/" in url for url in self.urls))
        self.assertEqual(len(set(self.urls)), len(self.urls))
        self.assertIn("Sitemap: " + ORIGIN + "/sitemap.xml", (ROOT / "robots.txt").read_text())
        self.assertNotIn("Disallow: /", (ROOT / "robots.txt").read_text())
        self.assertTrue(all(url.startswith(ORIGIN + "/") and "#" not in url and "?" not in url for url in self.urls))
        self.assertFalse(any("template" in url or "bs-admin" in url for url in self.urls))

    def test_metadata_and_structured_data(self):
        titles = []
        descriptions = []
        for url, page in self.pages.items():
            with self.subTest(url=url):
                self.assertEqual(len(page.select("h1")), 1)
                self.assertEqual(len(page.select("title")), 1)
                titles.append(page.title.get_text())
                description = page.select_one('meta[name="description"]')["content"]
                self.assertTrue(50 < len(description) < 260)
                descriptions.append(description)
                self.assertEqual([el["href"] for el in page.select('link[rel="canonical"]')], [url])
                self.assertNotIn("noindex", page.select_one('meta[name="robots"]')["content"])
                self.assertEqual(page.select_one('meta[property="og:url"]')["content"], url)
                self.assertTrue(file_for(page.select_one('meta[property="og:image"]')["content"]).is_file())
                graph = json.loads(page.select_one('script[type="application/ld+json"]').string)["@graph"]
                self.assertIn("Organization", [node["@type"] for node in graph])
                webpage = next(node for node in graph if node["@type"] == "WebPage")
                self.assertEqual(webpage["url"], url)
                self.assertEqual(webpage["inLanguage"], page.html["lang"])
                if "/services/" in url and not url.endswith("/services/"):
                    service = next(node for node in graph if node["@type"] == "Service")
                    self.assertEqual(service["name"], page.h1.get_text())
        self.assertEqual(len(set(titles)), len(titles))
        self.assertEqual(len(set(descriptions)), len(descriptions))

    def test_reciprocal_languages_and_static_content(self):
        for url, page in self.pages.items():
            links = page.select("link[hreflang]")
            if not links:
                continue
            with self.subTest(url=url):
                alternates = {link["hreflang"]: link["href"] for link in links}
                languages = {"ru", "en"} if len(alternates) == 3 else {"ru", "en", "uk", "ka"}
                self.assertEqual(set(alternates), languages | {"x-default"})
                self.assertEqual(alternates[page.html["lang"]], url)
                self.assertEqual(alternates["x-default"], alternates["ru"])
                for language in languages:
                    other = self.pages[alternates[language]]
                    self.assertEqual(other.html["lang"], language)
                    self.assertEqual({el["hreflang"]: el["href"] for el in other.select("link[hreflang]")}, alternates)
                    anchors = other.select(f'a[hreflang="{language}"]')
                    self.assertTrue(any(urljoin(alternates[language], a["href"]) == alternates[language] for a in anchors))
                portfolio = any(section in urlsplit(url).path for section in ("/design/", "/montage/"))
                self.assertGreater(len(page.body.get_text(" ", strip=True)), 500 if portfolio else 1000)
                if page.html["lang"] == "en":
                    for project in page.select('[data-project-title]'):
                        project.string = 'Project name'
                    text = page.body.get_text(" ", strip=True)
                    text = text.replace("Русский", "").replace("Українська", "")
                    self.assertIsNone(re.search("[А-Яа-яЁёІіЇїЄє]", text))
                if urlsplit(url).path in ("/", "/en/", "/uk/", "/ka/"):
                    self.assertTrue(page.select_one("#typewriter").get_text(strip=True))
                    scripts = [urlsplit(el.get("src", "")).path for el in page.select("script[src]")]
                    self.assertLess(scripts.index("/js/i18n.js"), scripts.index("/js/main.js"))

    def test_local_resources_and_internal_links(self):
        reached = set()
        for url, page in self.pages.items():
            for element in page.select("[href], [src]"):
                for attr in ("href", "src"):
                    raw = element.get(attr)
                    if not raw or raw.startswith(("data:", "mailto:", "tel:")):
                        continue
                    target = urljoin(url, raw)
                    if urlsplit(target).netloc != "blackstackstudio.com":
                        continue
                    with self.subTest(source=url, target=target):
                        self.assertTrue(file_for(target).is_file(), target)
                        if element.name == "a":
                            reached.add(target.split("#")[0])
                            fragment = urlsplit(target).fragment
                            if fragment:
                                destination = BeautifulSoup(file_for(target).read_text(encoding="utf-8"), "html.parser")
                                self.assertIsNotNone(destination.find(id=unquote(fragment)), target)
        self.assertTrue(set(self.urls).issubset(reached), set(self.urls) - reached)


    def test_public_catalogue_covers_all_capabilities_and_industries(self):
        capabilities = json.loads((ROOT / "seo/capabilities.json").read_text(encoding="utf-8-sig"))
        industries = json.loads((ROOT / "seo/industries.json").read_text(encoding="utf-8-sig"))
        self.assertEqual(len({item["id"] for item in capabilities}), 67)
        self.assertEqual(len({item["id"] for item in industries}), 43)
        for prefix in ("", "/en"):
            catalogue = self.pages[f"{ORIGIN}{prefix}/services/"]
            catalogue_links = {anchor["href"] for anchor in catalogue.select("a[href]")}
            industry_page = self.pages[f"{ORIGIN}{prefix}/industries/"]
            for item in capabilities:
                slug = item["page"]
                route = f"/{slug}/" if slug in ("design", "montage") else f"/services/{slug}/"
                url = f"{prefix}{route}"
                if slug in ("design", "montage"):
                    self.assertIn(url, catalogue_links)
                    self.assertIsNotNone(catalogue.find(id=item["id"]))
                else:
                    self.assertIn(f"{url}#{item['id']}", catalogue_links)
                    self.assertIsNotNone(self.pages[ORIGIN + url].find(id=item["id"]))
            for item in industries:
                self.assertIsNotNone(industry_page.find(id=item["id"]))
    def test_guides_are_discoverable_from_commercial_pages(self):
        hub = "/services/web-development/"
        for slug in ("website-for-business", "choose-web-developer"):
            route = f"/guides/{slug}/"
            with self.subTest(route=route):
                guide = self.pages[ORIGIN + route]
                self.assertEqual(guide.html["lang"], "ru")
                self.assertIsNotNone(guide.select_one("main article > h1"))
                self.assertFalse(guide.select("link[hreflang]"))
                self.assertIsNotNone(guide.select_one(f'main a[href="{hub}"]'))
                for entry in (hub, "/services/"):
                    self.assertIsNotNone(self.pages[ORIGIN + entry].select_one(f'main a[href="{route}"]'))

    def test_template_is_not_indexable(self):
        for name in ("cases/template.html", "bs-admin/index.html"):
            page = BeautifulSoup((ROOT / name).read_text(encoding="utf-8"), "html.parser")
            self.assertIn("noindex", page.select_one('meta[name="robots"]')["content"])

    def test_language_menu_is_available_without_javascript_and_keeps_the_section(self):
        for url, page in self.pages.items():
            with self.subTest(url=url):
                menus = page.select('.language-menu')
                supported = {link["hreflang"] for link in page.select("link[hreflang]")} - {"x-default"}
                if urlsplit(url).path.startswith("/guides/"):
                    self.assertFalse(supported)
                    self.assertFalse(menus)
                    continue
                self.assertTrue(supported)
                self.assertEqual(len(menus), 1)
                links = menus[0].select('a[data-language]')
                self.assertEqual({link["data-language"] for link in links}, supported)
                self.assertEqual(len(menus[0].select('a[aria-current="page"]')), 1)
                alternates = {link['hreflang']: link['href'] for link in page.select('link[hreflang]')}
                for link in links:
                    target = urljoin(url, link['href'])
                    self.assertIn(target, self.pages)
                    if alternates:
                        self.assertEqual(target, alternates[link['data-language']])
                self.assertEqual(len(page.select('script[src^="/js/language.js"]')), 1)

    def test_georgian_home_and_video_have_complete_static_copy(self):
        copy = json.loads((ROOT / 'seo/ka.json').read_text(encoding='utf-8'))
        for route in ('ka/index.html', 'ka/montage/index.html'):
            page = BeautifulSoup((ROOT / route).read_text(encoding='utf-8'), 'html.parser')
            for element in page.select('[data-i18n]'):
                self.assertEqual(element.get_text(), copy[element['data-i18n']])
            self.assertEqual(len(page.select('script[src^="/js/i18n-ka.js"]')), 1)

    def test_every_indexable_page_exposes_policies_and_privacy_controls(self):
        for url, page in self.pages.items():
            with self.subTest(url=url):
                prefix = '' if page.html['lang'] == 'ru' else '/' + page.html['lang']
                for kind in ('privacy', 'cookies', 'terms'):
                    self.assertIsNotNone(page.select_one(f'footer a[href="{prefix}/{kind}.html"]'))
                self.assertEqual(len(page.select('[data-privacy-settings]')), 1)
                scripts = [script['src'].split('?')[0] for script in page.select('script[src]')]
                self.assertLess(scripts.index('/js/privacy.js'), scripts.index('/js/language.js'))
                self.assertFalse(page.select('link[href*="fonts.googleapis.com"], script[src*="cdnjs.cloudflare.com"]'))


if __name__ == "__main__":
    unittest.main()
