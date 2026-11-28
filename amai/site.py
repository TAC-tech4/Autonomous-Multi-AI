"""Constrained static HTML delivery and browser verification."""
import html
from html.parser import HTMLParser
import re

CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; form-action 'none'; base-uri 'none'; sandbox"
ALLOWED = set("main header footer section article nav aside div span p h1 h2 h3 h4 ul ol li dl dt dd details summary strong em small blockquote figure figcaption hr br a time table caption thead tbody tr th td".split())
VOID = {"hr", "br"}
ATTRS = {"class", "id", "lang", "dir", "role", "aria-label", "aria-labelledby", "open", "datetime", "scope"}


class StaticHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.stack = []

    def handle_starttag(self, tag, attrs):
        if tag not in ALLOWED:
            return
        attributes = []
        for name, value in attrs:
            if name in ATTRS or name == "href" and tag == "a" and re.fullmatch(r"#[\w-]+", value or ""):
                attributes.append(f' {name}="{html.escape(value or "", quote=True)}"')
        self.parts.append(f"<{tag}{''.join(attributes)}>")
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.stack:
            while self.stack:
                opened = self.stack.pop()
                self.parts.append(f"</{opened}>")
                if opened == tag:
                    break

    def handle_data(self, data):
        self.parts.append(html.escape(data))

    def finish(self):
        self.close()
        while self.stack:
            self.parts.append(f"</{self.stack.pop()}>")
        return "".join(self.parts)


def compile_site(output, title):
    markup = re.search(r"<main\b.*</main\s*>", output, re.I | re.S)
    styles = re.search(r"<style\b[^>]*>(.*?)</style\s*>", output, re.I | re.S)
    if not markup or not styles:
        raise ValueError("Expected complete <style> and <main> blocks")
    source = markup.group(0)
    if re.search(r"<\s*(script|iframe|object|embed|svg|form|input|img|link|meta)\b", source, re.I):
        raise ValueError("Only the supported static HTML elements are allowed")
    css = re.sub(r"/\*.*?\*/", "", styles.group(1), flags=re.S).strip()
    if not css or re.search(r"<|\\|url\s*\(|@\s*(?:import|font-face)|image-set\s*\(", css, re.I):
        raise ValueError("CSS must use local static styling without remote assets")
    parser = StaticHTML()
    parser.feed(source)
    usable = parser.finish()
    lang = "zh-Hant" if re.search(r"[\u4e00-\u9fff]", title) else "en"
    head = f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>'
    return f"{head}<style>{css}</style></head><body>{usable}</body></html>"


def browser_check(document, title, brief, screenshot):
    import os
    from playwright.sync_api import sync_playwright
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=os.getenv("AMAI_BROWSER") or None,
            args=["--disable-background-networking", "--disable-extensions", "--no-proxy-server"])
        try:
            page = browser.new_page(viewport={"width":390,"height":844}, has_touch=True,
                                    is_mobile=True, java_script_enabled=False)
            page.route("**/*", lambda route: route.abort())
            page.set_content(document, wait_until="domcontentloaded", timeout=15000)
            headings = page.locator("h1").all_text_contents()
            summary = page.locator("summary")
            details = page.locator("details").count()
            failures = []
            if headings != [title]:
                failures.append(f"The single h1 must have exactly the text {title!r}; found {headings!r}.")
            if len(page.locator("main").inner_text().strip()) < 75:
                failures.append("The main landmark must contain at least 75 characters of useful visible content.")
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 2"):
                failures.append("Fix horizontal scroll of the 390px viewport.")
            if re.search(r"\bFAQ\b|常見問題|摺疊|折疊", brief, re.I):
                minimum = 3 if re.search(r"\bthree\b|3\s*(?:interactive|disclosures)|三個|三項", brief, re.I) else 2
                if details < minimum or summary.count() != details:
                    failures.append(f"Use at least {minimum} native details/summary disclosures for the FAQ.")
            replacement = re.search(r"from ([A-Za-z]+) to ([A-Za-z]+)", brief, re.I)
            if replacement:
                before, after = replacement.groups()
                contents = page.locator("main").text_content().casefold()
                if after.casefold() not in contents or before.casefold() in contents:
                    failures.append(f"Replace all mentions of {before!r} with {after!r} in main.")
            checks = page.evaluate("""() => {
              const rgba = value => value.match(/[\\d.]+/g)?.map(Number) ?? [0,0,0,0];
              const lum = color => color.slice(0,3).map(v => {
                v /= 255;
                return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4;
              }).reduce((n, item, i) => n + item * [.2126,.7152,.0722][i],0);
              const base = [255,255,255];
              const mix = (fg,bg) => bg.map((v,i) => v + (fg[i]-v) * (fg[3] ?? 1));
              function background(node) {
                if (!node) return base;
                const fg = rgba(getComputedStyle(node).backgroundColor);
                return (fg[3] ?? 1) >= 1 ? fg.slice(0,3) : mix(fg,background(node.parentElement));
              }
              const ratios = [...document.querySelectorAll('h1, summary, p')].filter(el => el.getClientRects().length)
                  .map(el => {
                    const bg = background(el);
                    const values = [lum(bg),lum(mix(rgba(getComputedStyle(el).color),bg))].sort((a,b)=>a-b);
                    return (values[1]+.05)/(values[0]+.05);
                  });
              const targets = [...document.querySelectorAll('summary')].map(el => el.getBoundingClientRect().height);
              return {contrast: ratios.length ? Math.round(Math.min(...ratios) * 100) / 100 : null,
                      smallestSummary: targets.length ? Math.min(...targets) : null};
            }""")
            if checks["contrast"] is not None and checks["contrast"] < 4.5:
                failures.append("Visible heading, paragraph or summary contrast is below 4.5:1. Use hex cream #fff3dc on navy #13254d, or navy text on cream.")
            if summary.count() and checks["smallestSummary"] < 44:
                failures.append("Make each summary touch target at least 44px tall. Set display:list-item, min-height:44px, padding:12px and box-sizing:border-box.")
            if summary.count():
                parent = summary.first.locator("..")
                was_open = parent.get_attribute("open") is not None
                summary.first.tap(timeout=4000)
                if (parent.get_attribute("open") is not None) == was_open:
                    failures.append("The first disclosure did not toggle when tapped.")
                summary.first.tap(timeout=4000)
            report = {"checks": {"exactHeading": headings == [title], "mobileWidth": 390,
                                 "details":details, "keyboardHeadingCount":len(headings),
                                 "minimumContrast":checks["contrast"], "minimumSummaryHeight":checks["smallestSummary"]},
                      "headings": page.get_by_role("heading").all_text_contents(),
                      "visibleText": page.locator("main").inner_text()[:620],
                      "failures":failures}
            page.screenshot(path=screenshot, full_page=True, timeout=12000)
            page.set_viewport_size({"width":1100,"height":760})
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 2"):
                failures.append("Fix horizontal scroll at 1100px desktop.")
            return report
        finally:
            browser.close()
