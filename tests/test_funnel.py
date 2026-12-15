import json
import re
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


class FunnelTests(unittest.TestCase):
    def test_every_primary_page_has_localized_bot_entry(self):
        for lang in ("ru", "en", "uk", "ka"):
            prefix = "" if lang == "ru" else lang + "/"
            for route in ("", "services/web-development/", "services/automation-ai/",
                          "services/custom-software/"):
                page = BeautifulSoup((ROOT / (prefix + route + "index.html")).read_text(encoding="utf-8"),
                                     "html.parser")
                links = page.select('a[href^="https://t.me/blackstackstudio_bot?start="]')
                self.assertGreaterEqual(len(links), 2, prefix + route)
                for link in links:
                    value = parse_qs(urlsplit(link["href"]).query)["start"][0]
                    self.assertTrue(value.startswith(f"web_{lang}_"))
                    self.assertRegex(value, r"^[A-Za-z0-9_-]{1,64}$")
                    self.assertFalse(link.has_attr("data-tg-link"))
                    self.assertTrue(link.has_attr("data-bot-link"))
                self.assertEqual(len(page.select('script[src^="/js/site.js?"]')), 1)

    def test_home_keeps_original_hero_and_one_crawlable_project_showcase(self):
        projects = json.loads((ROOT / "spiral/cases.json").read_text(encoding="utf-8"))
        for prefix in ("", "en/", "uk/", "ka/"):
            with self.subTest(locale=prefix):
                page = BeautifulSoup((ROOT / (prefix + "index.html")).read_text(encoding="utf-8"), "html.parser")
                self.assertEqual(page.select_one("#hero h1").get_text(" ", strip=True), "BlackStack Studio")
                self.assertIsNone(page.select_one("#hero .home-actions"))
                self.assertIsNotNone(page.select_one(".nav__cta[data-bot-link='nav']"))
                self.assertIn("blackstackstudio_bot", page.select_one(".nav__cta")["href"])
                fallback = page.select("#projects .project-fallback a")
                self.assertEqual([link["href"] for link in fallback], [item["url"] for item in projects])
                self.assertTrue(all(link.select_one("img[src]") for link in fallback))
                self.assertFalse(page.select("a[href*='/cases/']"))
                self.assertEqual(len(page.select('script[src^="/js/spiral-integration.js"]')), 1)
                self.assertIn("restore20261215", page.select_one('script[src^="/js/spiral-integration.js"]')["src"])
                if prefix in ("", "en/"):
                    self.assertIsNotNone(page.select_one(f"#services a[href='/{prefix}services/']"))

    def test_existing_case_links_return_to_the_selected_work_section(self):
        for prefix in ("", "en/"):
            for route in ("cases/", "cases/website-enquiry-bot/", "cases/js-english/"):
                page = BeautifulSoup((ROOT / (prefix + route + "index.html")).read_text(encoding="utf-8"),
                                     "html.parser")
                self.assertIn(f"/{prefix}#projects", page.select_one('meta[http-equiv="refresh"]')["content"])

    def test_public_measurement_uses_the_studio_collector(self):
        endpoint = "https://91.99.95.9/funnel"
        for path in ("index.html", "en/services/telegram-bots/index.html", "uk/cookies.html", "ka/index.html", "instagram/index.html"):
            page = BeautifulSoup((ROOT / path).read_text(encoding="utf-8"), "html.parser")
            self.assertEqual([tag["content"] for tag in page.select('meta[name="blackstack-funnel"]')], [endpoint])
            self.assertEqual(len(page.select('script[src^="/js/funnel.js"]')), 1)


    def test_new_services_use_bot_as_primary_contact(self):
        landings = json.loads((ROOT / "seo/landing-pages.json").read_text(encoding="utf-8")) + json.loads((ROOT / "seo/new-offers.json").read_text(encoding="utf-8-sig"))
        for landing in landings:
            for lang in ("ru", "en"):
                prefix = "" if lang == "ru" else f"{lang}/"
                route = f'{prefix}services/{landing["slug"]}/index.html'
                page = BeautifulSoup((ROOT / route).read_text(encoding="utf-8"), "html.parser")
                with self.subTest(route=route):
                    self.assertIsNotNone(page.select_one('main .cta[data-bot-link="hero"]'))
                    self.assertIsNotNone(page.select_one('.service-contact-links a[href="https://t.me/blackstack_manager2"]'))
                    self.assertIsNone(page.select_one('.cta[href="https://t.me/blackstack_manager2"]'))
                    for place in ("hero", "contact"):
                        link = page.select_one(f'[data-bot-link="{place}"]')
                        payload = parse_qs(urlsplit(link["href"]).query)["start"][0]
                        self.assertEqual(payload, f'web_{lang}_{landing["parent"]}_{landing["slug"]}_{place}')
                        self.assertLessEqual(len(payload), 64)
                        self.assertEqual(link["data-bot-route"], landing["parent"])

    def test_design_and_video_use_distinct_sources(self):
        for route, source in (("design", "design"), ("montage", "video")):
            page = BeautifulSoup((ROOT / route / "index.html").read_text(encoding="utf-8"), "html.parser")
            links = page.select('a[href^="https://t.me/blackstackstudio_bot?start="]')
            self.assertGreaterEqual(len(links), 2)
            self.assertTrue(all(f"web_ru_{source}_" in link["href"] for link in links))
            self.assertEqual(len(page.select('script[src^="/js/site.js?"]')), 1)

    def test_direct_contact_and_privacy_remain_available(self):
        page = BeautifulSoup((ROOT / "index.html").read_text(encoding="utf-8"), "html.parser")
        self.assertTrue(page.select('a[href="https://t.me/blackstack_manager2"]'))
        self.assertTrue(page.select('a[href="mailto:blackstackst@gmail.com"]'))
        self.assertTrue(page.select('a[href="/privacy.html"]'))

    def test_instagram_entry_and_material_work_without_javascript(self):
        page = BeautifulSoup((ROOT / "instagram/index.html").read_text(encoding="utf-8"), "html.parser")
        links = page.select('a[data-bot-link]')
        self.assertGreaterEqual(len(links), 1)
        self.assertTrue(all(link["href"] == "https://t.me/blackstackstudio_bot?start=web_ru_home_contact" for link in links))
        self.assertEqual(page.select_one('link[rel="canonical"]')["href"], "https://blackstackstudio.com/instagram/")
        self.assertIn("noindex", page.select_one('meta[name="robots"]')["content"])
        material = page.select_one("#brief-template").get_text()
        self.assertEqual(material + "\n", (ROOT / "instagram/brief-template.txt").read_text())
        self.assertTrue(page.select_one('a[href="/instagram/brief-template.txt"][download]'))
        self.assertTrue(page.select_one('a[href$="#projects"]'))
        self.assertNotIn("t.me/+", str(page))
        self.assertEqual(len(page.select("h1")), 1)


if __name__ == "__main__":
    unittest.main()
