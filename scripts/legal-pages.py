#!/usr/bin/env python3
"""生成 cookies / accessibility / disclaimer 三个合规页，并给全站页脚加法律链接。"""
import re
import sys
from pathlib import Path

DIST = Path(sys.argv[1] if len(sys.argv) > 1 else "dist").resolve()
SITE = "https://frenchfriespro.com"
TEMPLATE = DIST / "privacy-policy" / "index.html"

PAGES = {
    "cookies": (
        "Cookie Policy",
        "How this website uses cookies and similar technologies.",
        """
        <h1>Cookie Policy</h1>
        <p>This policy explains how this website uses cookies and similar technologies. It applies to the public pages of frenchfriespro.com.</p>
        <h2>1. What cookies are</h2>
        <p>Cookies are small text files stored on your device. They can remember a preference, keep a session secure, or help measure how a site is used. Similar technologies include local storage and pixels.</p>
        <h2>2. Cookies we use</h2>
        <ul>
          <li><strong>Essential:</strong> language preference and basic security. These are required for the site to work and cannot be switched off through the site.</li>
          <li><strong>Preference:</strong> remembering choices such as a selected language or region.</li>
          <li><strong>Analytics and advertising:</strong> this static edition of the site does not set advertising cookies. If analytics are enabled in a future release, this page will list the provider and retention period before launch.</li>
        </ul>
        <h2>3. Third-party resources</h2>
        <p>Pages load web fonts from Google Fonts. When your browser requests those files, Google receives technical information such as your IP address. We do not control Google's cookies or retention; see Google's privacy policy for details.</p>
        <h2>4. Managing cookies</h2>
        <p>You can block or delete cookies in your browser settings. Blocking essential cookies may affect language switching and security features. Browser help pages explain how to manage cookies for Chrome, Safari, Firefox and Edge.</p>
        <h2>5. Retention</h2>
        <p>Essential cookies last for the session or, for a language preference, up to twelve months. Preference cookies are refreshed when you change a setting. We do not keep advertising identifiers because this edition does not set advertising cookies.</p>
        <h2>6. Your choices</h2>
        <p>You can accept, block or delete cookies in your browser. Blocking all cookies may break language switching and some security features. Where local law gives you a right to access, correct or delete personal data, send the request to the contact address below and we will respond within the period required by that law.</p>
        <h2>7. Changes and contact</h2>
        <p>We review this policy when the site's technology changes and will update the effective date above. Questions can be sent to <a href="mailto:martin@dinweys.com">martin@dinweys.com</a> or by post to the registered address on the contact page.</p>
        """,
    ),
    "accessibility": (
        "Accessibility Statement",
        "Our commitment to making this website usable for everyone.",
        """
        <h1>Accessibility Statement</h1>
        <p>Dinweys wants this website to be usable by as many people as possible, including visitors who use screen readers, keyboard navigation or magnification.</p>
        <h2>1. Our target</h2>
        <p>We aim to meet the Web Content Accessibility Guidelines (WCAG) 2.1 Level AA for the public pages of this site.</p>
        <h2>2. What we have done</h2>
        <ul>
          <li>Semantic headings and landmarks so screen readers can move between sections.</li>
          <li>Keyboard-operable navigation, including a mobile menu that can be opened and closed without a mouse.</li>
          <li>Text alternatives for images, and colour combinations chosen for readable contrast.</li>
          <li>Responsive layouts that reflow on small screens without horizontal scrolling.</li>
        </ul>
        <h2>3. Known limitations</h2>
        <p>Some older PDF documents and third-party embedded media were published before this accessibility work and may not be fully tagged. If a document is essential to your enquiry, contact us and we will provide the information in another format.</p>
        <h2>4. Standards and testing</h2>
        <p>We check the public pages with keyboard-only navigation, a screen reader, automated contrast checks and browser zoom up to 200%. These checks are repeated when the design or navigation changes. Automated tools catch only part of the problem, so manual checks remain part of the process.</p>
        <h2>5. Third-party content</h2>
        <p>Some pages embed fonts or media served by other providers. We choose providers that support accessible delivery, but we cannot control changes they make to their players or players' keyboard behaviour.</p>
        <h2>6. Formal complaints</h2>
        <p>If a response does not resolve the issue, ask for it to be escalated in writing. We will record the page, the barrier and the fix, and we will tell you when the fix is live. Buyers who need a document in an alternative format for a tender can request it at the same address.</p>
        <h2>7. Feedback</h2>
        <p>If you meet a barrier, tell us the page and what happened: <a href="mailto:martin@dinweys.com">martin@dinweys.com</a>. We aim to respond within five working days and will describe the fix or a workaround.</p>
        """,
    ),
    "disclaimer": (
        "Disclaimer",
        "Scope of the information published on this website.",
        """
        <h1>Disclaimer</h1>
        <p>The information on this website is provided for general business information. It is not a specification, a certificate or a binding offer.</p>
        <h2>1. Product information</h2>
        <p>Product descriptions, cut sizes, packaging and images describe our standard range. The specification that applies to your order is the one written in the signed contract and the batch certificate of analysis (COA). Where a page and a contract differ, the contract governs.</p>
        <h2>2. Food and health content</h2>
        <p>Articles about nutrition, calories, ingredients or preparation are general information for foodservice buyers. They are not medical or dietary advice and should not be used to diagnose or treat any condition.</p>
        <h2>3. External links</h2>
        <p>Links to third-party sites are provided for reference. We do not control their content and are not responsible for their accuracy or availability.</p>
        <h2>4. Liability</h2>
        <p>We take care to keep this site accurate, but we do not warrant that every page is complete or current. To the extent permitted by law, we are not liable for loss arising from reliance on general information published here.</p>
        <h2>5. Trademarks</h2>
        <p>Brand names, logos and product names mentioned on this site belong to their respective owners. A reference to another manufacturer or product is for comparison or explanation only and does not imply endorsement, partnership or supply.</p>
        <h2>6. Changes to this notice</h2>
        <p>We may update this notice when products, suppliers or the legal environment change. The version published on this page is the current one; the date of the last revision appears in the page metadata.</p>
        <h2>7. Contact</h2>
        <p>Questions about a statement on this site: <a href="mailto:martin@dinweys.com">martin@dinweys.com</a>. For contractual matters, use the contact named in your order confirmation rather than this general address.</p>
        """,
    ),
}


def build_page(slug: str, title: str, desc: str, body: str) -> str:
    html = TEMPLATE.read_text(errors="ignore")
    html = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", html, count=1, flags=re.S | re.I)
    html = re.sub(
        r'<meta\s+name="description"\s+content="[^"]*"\s*/?>',
        f'<meta name="description" content="{desc}">',
        html,
        count=1,
        flags=re.I,
    )
    html = re.sub(
        r'<link\s+rel="canonical"\s+href="[^"]*"\s*/?>',
        f'<link rel="canonical" href="{SITE}/{slug}/" />',
        html,
        count=1,
        flags=re.I,
    )
    html = re.sub(r'<meta\s+name="robots"\s+content="[^"]*"\s*/?>', '<meta name="robots" content="index, follow">', html, count=1, flags=re.I)
    main = re.search(r"(<main\b[^>]*>)(.*?)(</main>)", html, re.S | re.I)
    if not main:
        raise SystemExit("no <main> in template")
    inner = f'<div class="inside-article"><article class="post"><div class="entry-content">{body}</div></article></div>'
    html = html[: main.start(2)] + inner + html[main.end(2) :]
    return html


FOOTER_LINKS = (
    '<p class="seo-legal-links" style="margin-top:8px;">'
    '<a href="/privacy-policy/">Privacy Policy</a> · '
    '<a href="/terms-and-conditions/">Terms</a> · '
    '<a href="/refund_returns/">Refunds</a> · '
    '<a href="/cookies/">Cookies</a> · '
    '<a href="/accessibility/">Accessibility</a> · '
    '<a href="/disclaimer/">Disclaimer</a></p>'
)


def main() -> None:
    for slug, (title, desc, body) in PAGES.items():
        target = DIST / slug / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(build_page(slug, title, desc, body))

    changed = 0
    for f in DIST.rglob("*.html"):
        if "/theme/" in f.as_posix():
            continue
        txt = f.read_text(errors="ignore")
        if ".seo-legal-links" in txt or "<footer" not in txt:
            continue
        new = txt
        idx = txt.rfind("</footer>")
        if idx != -1:
            new = txt[:idx] + FOOTER_LINKS + txt[idx:]
        if new != txt:
            f.write_text(new)
            changed += 1
    print(f"legal pages: {len(PAGES)} | footers updated: {changed}")


if __name__ == "__main__":
    main()
