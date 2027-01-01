"""Static frontend contract test: same-origin demo only, no external photos or accounts."""
from pathlib import Path
from html.parser import HTMLParser

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.remote = []
    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            assert values["id"] not in self.ids
            self.ids.add(values["id"])
        for name in ("src", "href"):
            if values.get(name, "").startswith(("http://", "https://")):
                self.remote.append(values[name])

def test_synthetic_frontend_no_external_assets_or_legacy_email_login():
    html = (FRONTEND / "index.html").read_text()
    js = (FRONTEND / "app.js").read_text()
    css = (FRONTEND / "styles.css").read_text()
    parser = Page()
    parser.feed(html)
    assert not parser.remote
    for item in ("demoForm", "sessionSelect", "itemForm", "barterIntentForm", "matchesList", "lostFoundForm", "checkFixture"):
        assert item in parser.ids
    assert "Synthetic campus barter prototype" in html
    assert "type=\"email\"" not in html and "type=\"file\"" not in html
    assert "eco-sync-mvp.vercel.app" not in js and "images.unsplash.com" not in js
    assert "localStorage" not in js and "innerHTML" not in js
    assert "fonts.googleapis.com" not in css
    assert "Bearer" in js and "/users/demo-session" in js
