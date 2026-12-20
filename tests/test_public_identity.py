import json
import re
from pathlib import Path
from xml.etree import ElementTree

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_project_contacts():
    html = (DOCS / "index.html").read_text(encoding="utf8")
    items = [json.loads(s) for s in re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]
    cn = next(x for x in items if x["@type"] == "Organization")
    overseas = next(x["author"] for x in items if x["@type"] == "SoftwareApplication")
    assert cn["@id"] != overseas["@id"]
    assert cn["identifier"] == "91320583MA1MKWGX7C"
    assert overseas["identifier"] == "91320211MAE9BLQ11B"
    for company in (cn, overseas):
        assert company["email"] == "sales@wxjnhr.com"
        assert company["telephone"] == "+86 187 9561 3962"
        assert company["identifier"] in html.split("<body>")[-1]
        assert not any("npmjs.com" in u or "github.com" in u
                       for u in company.get("sameAs", []))


def test_pages_sitemap():
    base = "https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/"
    urls = [x.text for x in ElementTree.parse(DOCS / "sitemap.xml").findall(".//{*}loc")]
    assert len(urls) == len(set(urls))
    for page in DOCS.glob("*.html"):
        assert base + ("" if page.name == "index.html" else page.name) in urls
