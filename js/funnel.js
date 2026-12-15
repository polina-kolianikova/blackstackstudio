(function (root) {
    "use strict";
    const pages = new Set([
        "home", "design", "video", "instagram", "web-development", "custom-software", "automation-ai",
        "corporate-websites", "landing-pages", "ecommerce-development", "website-maintenance",
        "telegram-bots", "lead-automation", "ai-assistants", "mvp-development", "website-enquiry-bot",
        "services", "industries", "cases", "tenders", "messenger-automation",
        "data-and-reporting", "mobile-app-development", "event-platforms",
    ]);
    const endpoint = root.document.querySelector('meta[name="blackstack-funnel"]')?.content;
    const current = new URL(root.location.href);
    const lang = root.document.documentElement.lang;
    const [, path] = current.pathname.match(/^\/(?:en\/|uk\/|ka\/)?(.*)$/);
    const route = path.split("/").filter(Boolean).filter(part => part !== "index.html");
    const leaf = route.at(-1) || "home";
    const page = leaf === "montage" ? "video" : leaf;
    if (!endpoint || !pages.has(page) || !["ru", "en", "uk", "ka"].includes(lang)) return;

    function referral() {
        if (root.BlackStackPrivacy?.allows("attribution") &&
                (page === "instagram" || current.searchParams.get("utm_source")?.toLowerCase() === "instagram")) {
            return "instagram";
        }
        if (!root.document.referrer) return "unknown";
        const from = new URL(root.document.referrer);
        if (from.origin === current.origin) return "same_site";
        const paid = ["gclid", "gbraid", "wbraid", "msclkid", "yclid"].some(key => current.searchParams.has(key))
            || /^(cpc|ppc|paid|sem)/i.test(current.searchParams.get("utm_medium") || "");
        const searchHosts = /^(?:www\.)?(?:google\.(?:com|co\.uk|com\.ua|ge|de|fr|ru|ca|com\.au)|bing\.com|duckduckgo\.com|yandex\.(?:ru|com|kz))$/i;
        return !paid && searchHosts.test(from.hostname) ? "search_referral" : "other";
    }

    const sent = new Set();
    function count(event, target = "") {
        if (!root.BlackStackPrivacy?.allows("measurement")) return;
        const key = event + ":" + target;
        if (sent.has(key)) return;
        sent.add(key);
        const device = root.matchMedia("(pointer: coarse)").matches ? "mobile" : "desktop";
        root.fetch(endpoint, {
            method: "POST",
            credentials: "omit",
            referrerPolicy: "no-referrer",
            keepalive: true,
            body: JSON.stringify({event, lang, page, referral: referral(), device, target}),
        }).catch(() => {});
    }

    function contact(event) {
        const link = event.target.closest?.("a[href]");
        if (!link || event.type === "auxclick" && event.button !== 1) return;
        const url = new URL(link.href);
        if (url.hostname === "t.me" && url.pathname === "/blackstackstudio_bot") count("cta_click", "bot");
        else if (url.hostname === "t.me" && url.pathname === "/blackstack_manager2") count("cta_click", "manager");
        else if (url.protocol === "mailto:" || link.dataset.emailLink !== undefined) count("cta_click", "email");
    }

    root.document.addEventListener("click", contact, true);
    root.document.addEventListener("auxclick", contact, true);
    root.addEventListener("blackstackprivacychange", () => count("page_view"));
    count("page_view");
})(window);
