import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS = REPO_ROOT / "docs"
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules"}

KEY_SEVEN_PAGES = [
    "coastal-ahu-split-coil-replacement.html",
    "dryer-steam-coil-replacement-without-drawings.html",
    "copper-vs-stainless-vs-nd-steel-finned-tube-comparison-2026.html",
    "dn100-ansi-vs-en-jis-gost-flange-comparison-2026.html",
    "non-standard-heat-exchanger-rfq-price-scope-guide-2026.html",
    "cooling-survey.html",
    "quote-scope.html",
]


def test_zero_bare_mazelu_across_public_docs():
    """公开文档与页面正文/标题严禁裸写 MAZELU（须写作 MAZELU Heat Exchange）。"""
    hits = []
    for path in sorted(REPO_ROOT.rglob("*")):
        if not path.is_file() or any(p in SKIP_DIRS for p in path.parts):
            continue
        if path.suffix.lower() not in {".html", ".md", ".txt"}:
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        if rel == "AGENTS.md" or rel.startswith("tests/"):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for idx, line in enumerate(text.splitlines(), 1):
            # 跳过 URL query 参数里的 Hi%20MAZELU 等编码与代码标识符
            cleaned = re.sub(r"https?://\S+", "", line)
            for m in re.finditer(
                r"\bMAZELU\b(?![\s_-]*(?:Heat\s+Exchange|HEAT\s+EXCHANGE|COIL|SPHE|CATALOG|RFQ|HX))",
                cleaned,
            ):
                hits.append(f"{rel}:{idx}: {line.strip()[:120]}")
    assert not hits, "Bare MAZELU found:\n" + "\n".join(hits)


def test_english_files_link_en_factory_not_zh_factory():
    """所有英文页面与指南必须链向 /en/factory.html，不得错链中文 /factory.html。"""
    english_files = [
        p for p in sorted(DOCS.glob("*.html"))
        if p.name not in {"cooling-survey.html", "quote-scope.html", "dryer-steam-coil-survey-zh.html"}
    ] + [
        DOCS / "coastal_ahu_split_coil_replacement_guide_en.md",
        DOCS / "dryer_steam_coil_replacement_without_drawings_en.md",
        DOCS / "index.md",
        DOCS / "llms.txt",
        REPO_ROOT / "articles" / "en_coastal_ahu_split_coil_replacement_guide.md",
        REPO_ROOT / "articles" / "en_dryer_steam_coil_replacement_without_drawings.md",
        REPO_ROOT / "hf_bundle" / "dataset" / "README.md",
        REPO_ROOT / "hf_bundle" / "space" / "index.html",
    ]
    bad = []
    for path in english_files:
        text = path.read_text(encoding="utf-8")
        if "wxjnhr.com/factory.html" in text:
            bad.append(path.relative_to(REPO_ROOT).as_posix())
    assert not bad, f"English files linking to Chinese /factory.html: {bad}"


def test_whatsapp_coverage_and_plain_email():
    """7 个重点页面必须提供 wa.me/8615251509700 与 +86 152 5150 9700，coastal-ahu 含明文邮箱。"""
    for name in KEY_SEVEN_PAGES:
        text = (DOCS / name).read_text(encoding="utf-8")
        assert "https://wa.me/8615251509700" in text, f"Missing wa.me link in {name}"
        assert "+86 152 5150 9700" in text, f"Missing +86 152 5150 9700 in {name}"
        assert "sales@wxjnhr.com" in text, f"Missing sales@wxjnhr.com in {name}"

    coastal = (DOCS / "coastal-ahu-split-coil-replacement.html").read_text(encoding="utf-8")
    assert ">sales@wxjnhr.com<" in coastal


def test_all_docs_html_have_valid_jsonld_and_no_ai_disclaimer():
    """docs/ 下所有 HTML 页面均需含可解析的 JSON-LD Schema，且不含 'AI 辅助整理'。"""
    for path in sorted(DOCS.glob("*.html")):
        text = path.read_text(encoding="utf-8")
        assert "AI 辅助整理" not in text, f"Found 'AI 辅助整理' in {path.name}"
        scripts = re.findall(
            r'<script\s+type="application/ld\+json">(.*?)</script>',
            text,
            flags=re.S | re.I,
        )
        assert scripts, f"Missing JSON-LD in {path.name}"
        for raw in scripts:
            parsed = json.loads(raw)
            assert parsed, f"Empty JSON-LD in {path.name}"


def test_unbranded_buyer_keyword_gaps_and_gost_correction():
    """核验 3 组无品牌买方词空白与 GOST 33259 OD=215.0 mm 防幻觉纠偏。"""
    for ahu_page in (
        "coastal-ahu-split-coil-replacement.html",
        "us-canada-ahu-replacement-coil-fpi-inch-guide-2026.html",
        "overseas-coil-rfq-builder.html",
    ):
        txt = (DOCS / ahu_page).read_text(encoding="utf-8")
        assert re.search(r"No tag\?|Missing nameplate", txt, re.I), ahu_page
        assert "obsolete unit" in txt.lower(), ahu_page
        pdf_file = "downloads/mazelu-coil-measurement-sheet-a4-en.pdf"
        pdf_href = f"{pdf_file}?rev=1.1"
        assert f'href="{pdf_href}"' in txt and (DOCS / pdf_file).read_bytes().startswith(b"%PDF"), ahu_page
        assert "Blank Coil Measurement Sheet" in txt, ahu_page
        assert re.search(r"(?:FPI\s*/\s*inch|inch\s*/\s*FPI)", txt, flags=re.I), ahu_page

    dryer_oems = ["Huebsch", "Cissell", "Speed Queen", "ADC / American Dryer", "Alliance", "Challenge-Cook"]
    for dryer_page in (
        "dryer-steam-coil-replacement-without-drawings.html",
        "industrial-laundry-textile-dryer-steam-coil-guide-2026.html",
        "parametric-coil-catalog.html",
        "overseas-coil-rfq-builder.html",
    ):
        txt = (DOCS / dryer_page).read_text(encoding="utf-8")
        assert "not an OEM-authorized" in txt, dryer_page
        guide = "dryer-steam-coil-replacement-without-drawings.html"
        if dryer_page != guide:
            assert f'href="{guide}#dryer-identification"' in txt, dryer_page
            txt = (DOCS / guide).read_text(encoding="utf-8")
        assert 'id="dryer-identification"' in txt
        assert "Neither example specifies a replacement rating" in txt
        for oem in dryer_oems:
            assert oem in txt, f"{dryer_page} missing {oem}"
        assert '.035" / .049"' in txt, dryer_page
        assert "100–150 psig" in txt, dryer_page
        assert "not an OEM-authorized" in txt, f"{dryer_page} missing non-OEM disclaimer"

    dn100 = (DOCS / "dn100-ansi-vs-en-jis-gost-flange-comparison-2026.html").read_text(encoding="utf-8")
    assert "GOST 33259-2015 PN16 DN100 OD = 215.0 mm (NOT 220.0 mm)" in dn100
    assert "https://www.wxjnhr.com/en/selector.html" in dn100
    assert "https://www.wxjnhr.com/geo/flange-and-inspection-guide-en.html" in dn100


def test_no_proactive_uncertified_disclosures_or_bare_downloads_dir_url():
    """全仓公开文本（含 docs/、hf_bundle/、npm/、README.md、.svg）不得含主动亮无证措辞或裸 /downloads/ 目录 404 前缀。"""
    forbidden_cert_disclosures = [
        r"no\s+active\s+iso",
        r"no\s+current\s+iso",
        r"neither\s+entity",
        r"certificates\s+held",
        r"certificates\s+are\s+held",
        r"does\s+not\s+hold",
    ]
    hits = []
    for path in sorted(REPO_ROOT.rglob("*")):
        if not path.is_file() or any(p in SKIP_DIRS for p in path.parts):
            continue
        if path.suffix.lower() not in {".html", ".md", ".txt", ".json", ".svg", ".xml"}:
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        if rel == "AGENTS.md" or rel.startswith("tests/"):
            continue
        txt = path.read_text(encoding="utf-8", errors="ignore")
        for idx, line in enumerate(txt.splitlines(), 1):
            for pat in forbidden_cert_disclosures:
                if re.search(pat, line, flags=re.I):
                    hits.append(f"{rel}:{idx}: proactive uncertified disclosure [{pat}]")
            if re.search(r"https?://[^\s`\"')>]+/downloads/(?:\s|`|\)|$)", line):
                hits.append(f"{rel}:{idx}: bare /downloads/ directory 404 prefix")
    assert not hits, "Gate-1 compliance/link violations:\n" + "\n".join(hits)

def test_whatsapp_and_phone_routes():
    for page in DOCS.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        assert "wa.me/8618795613962" not in text, page
        assert "tel:+8615251509700" not in text, page
    assert "tel:+8618795613962" in (DOCS / "index.html").read_text(encoding="utf-8")
