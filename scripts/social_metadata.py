"""Validate static, crawler-visible preview metadata without executing JavaScript."""
from collections import defaultdict
from html.parser import HTMLParser


class _Head(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_head = False
        self.meta = defaultdict(list)
        self.canonical = []
        self.themes = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.themes.append(a.get("data-theme"))
        elif tag == "head":
            self.in_head = True
        elif self.in_head and tag == "meta":
            for key in ("property", "name"):
                if key in a:
                    self.meta[a[key]].append(a.get("content"))
        elif self.in_head and tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical.append(a.get("href"))

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False


def check_share_metadata(html, base, route=""):
    """Fail on missing, conflicting, duplicated or non-dark preview metadata."""
    page = base + route
    image = base + "portal/social-preview-dark.png"
    head = _Head()
    head.feed(html)
    head.close()

    def require(condition, message):
        if not condition:
            raise ValueError(f"{page}: {message}")

    require(head.themes == ["dark"], "missing static dark theme default")
    require(head.canonical == [page], "missing or conflicting canonical URL")
    expected = {
        "theme-color": "#0B1016",
        "og:type": "website",
        "og:locale": "ru_RU",
        "og:site_name": "Финансовый клуб 21%",
        "og:url": page,
        "og:image": image,
        "og:image:type": "image/png",
        "og:image:width": "1280",
        "og:image:height": "640",
        "twitter:card": "summary_large_image",
        "twitter:image": image,
    }
    for key, value in expected.items():
        require(head.meta[key] == [value], f"missing or conflicting {key}")
    for key in ("og:title", "og:description", "og:image:alt",
                "twitter:title", "twitter:description", "twitter:image:alt"):
        values = head.meta[key]
        require(len(values) == 1 and bool((values[0] or "").strip()),
                f"missing or conflicting {key}")
    for key in ("og:image:url", "og:image:secure_url", "twitter:image:src"):
        require(key not in head.meta or head.meta[key] == [image],
                f"conflicting alternate image {key}")
