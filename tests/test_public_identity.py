import json
import re
from pathlib import Path
from xml.etree import ElementTree

from mazelu_hx_calc import evaluate_material_dewpoint, validate_field_survey

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS = REPO_ROOT / "docs"

SCAN_EXTENSIONS = {
    ".py",
    ".toml",
    ".mjs",
    ".js",
    ".scad",
    ".yml",
    ".yaml",
    ".cff",
    ".html",
    ".md",
    ".txt",
    ".json",
    ".jsonl",
}
SCAN_EXACT_NAMES = {"LICENSE"}
SKIP_DIR_NAMES = {".git", "__pycache__", ".pytest_cache", "node_modules"}

# 历史不可变 MCP Registry ID（仅允许在 AGENTS.md 只读说明中出现，严禁作为域名解析）
ALLOWLISTED_MCP_ID = "com." + "wx" + "mzlkj" + ".www/hx-calc"
AGENTS_MCP_NOTE = "historical immutable MCP Registry ID only; never resolve as website domain"

FORBIDDEN_LEGACY_PATTERNS = {
    "frozen_domain": "wx" + "mzlkj",
    "deprecated_domain": "ksmz" + "ljx.com",
    "dead_email_sales_legacy": "sales@" + "wx" + "mzlkj.com",
    "dead_email_ru_legacy": "ru@" + "wx" + "mzlkj.com",
    "dead_email_ru_wxjnhr": "ru@" + "wxjnhr.com",
    "dead_email_163": "lshy" + "_163@163.com",
    "dead_email_qq": "35014" + "9532@qq.com",
    "legacy_phone_151": "151" + "90202137",
    "legacy_phone_151_dash": "151-" + "90202137",
    "legacy_phone_150": "150" + "62698582",
}


def _iter_repo_text_files():
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        if path.suffix.lower() in SCAN_EXTENSIONS or path.name in SCAN_EXACT_NAMES:
            yield path


def test_project_contacts():
    html = (DOCS / "index.html").read_text(encoding="utf8")
    items = [json.loads(s) for s in re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]
    cn = next(x for x in items if x["@type"] == "Organization")
    overseas = next(x["author"] for x in items if x["@type"] == "SoftwareApplication")
    assert cn["identifier"] == "91320583MA1MKWGX7C"
    assert overseas["identifier"] == "91320583MA1MKWGX7C"
    assert "91320211MAE9BLQ11B" not in html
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


def test_no_legacy_domain_dead_contacts_or_phones():
    """全仓代码与文档不得残留冻结域名、死邮箱、旧手机（仅精确放行 AGENTS.md 只读历史 MCP ID）。"""
    agents_text = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf8")
    assert ALLOWLISTED_MCP_ID in agents_text
    assert AGENTS_MCP_NOTE in agents_text

    hits = []
    for path in _iter_repo_text_files():
        rel = path.relative_to(REPO_ROOT).as_posix()
        text = path.read_text(encoding="utf8", errors="ignore")
        if rel == "AGENTS.md":
            # 仅剥离带有只读注释的历史 MCP Registry ID 整段，其余文本仍按严禁规则扫描
            text = text.replace(f"`{ALLOWLISTED_MCP_ID}` — {AGENTS_MCP_NOTE}", "")
        lowered = text.lower()
        for rule_name, needle in FORBIDDEN_LEGACY_PATTERNS.items():
            if needle in lowered:
                hits.append(f"{rel}: matched {rule_name}")

    assert not hits, "Legacy/forbidden references found:\n" + "\n".join(hits)


def test_pyproject_and_python_ssot_urls():
    """核验 pyproject.toml 与 Python API 返回的官网链接全部指向 www.wxjnhr.com 且无旧域。"""
    pyproject_text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf8")
    assert 'email = "sales@wxjnhr.com"' in pyproject_text
    assert 'Homepage = "https://www.wxjnhr.com/en/"' in pyproject_text

    survey_res = validate_field_survey({"tube_medium": "steam"})
    assert survey_res["reference_sheet_en"] == "https://www.wxjnhr.com/geo/coil-measurement-sheet.html"
    assert survey_res["reference_sheet_zh"] == "https://www.wxjnhr.com/geo/coil-measurement-zh.html"

    nd_res = evaluate_material_dewpoint(130.0, sulfur_bearing=True)
    cl_res = evaluate_material_dewpoint(80.0, chloride_present=True)
    std_res = evaluate_material_dewpoint(80.0)
    assert nd_res["guide_url"] == "https://www.wxjnhr.com/en/news/nd-steel-09crcusb-flue-gas-heat-exchanger.html"
    assert cl_res["guide_url"] == "https://www.wxjnhr.com/en/products/finned-tube-materials-and-fin-types.html"
    assert std_res["guide_url"] == "https://www.wxjnhr.com/en/products/finned-tube-materials-and-fin-types.html"

    matrix_text = (DOCS / "engineering_matrix_v0.1.2.json").read_text(encoding="utf8")
    matrix_data = json.loads(matrix_text)
    assert "wxjnhr_productmodel_webmcp.html" in matrix_data["templates_generated"]["wuxi_en_template"]


def test_unified_kunshan_entity_and_gost_svg():
    """全仓公开文件禁止回流旧无锡双主体、两家公司、SGS/TÜV/BV，且英文测绘 SVG 须标明 GOST DN100 OD=215/PN25=230。"""
    banned = [
        re.compile(r"Wuxi\s+Mazelu", re.I),
        re.compile(r"无锡玛泽路"),
        re.compile(r"91320211MAE9BLQ11B"),
        re.compile(r"两家公司"),
        re.compile(r"neither\s+company", re.I),
        re.compile(r"\bSGS\b|TÜV|\bTUV\b|\bBV\b"),
        re.compile(r"2025-01-07"),
        re.compile(r"Kunshan Mazelu(?!.{0,30}legalName).{0,100}Kunshan Mazelu", re.I),
        re.compile(r"昆山玛泽路(?!.{0,30}legalName).{0,60}昆山玛泽路"),
    ]
    hits = []
    for path in _iter_repo_text_files():
        rel = path.relative_to(REPO_ROOT).as_posix()
        if rel.startswith("tests/") or rel == "AGENTS.md":
            continue
        txt = path.read_text(encoding="utf-8", errors="ignore")
        for pat in banned:
            if pat.search(txt):
                hits.append(f"{rel}: matched {pat.pattern}")
    for svg_p in sorted(REPO_ROOT.rglob("*.svg")):
        if any(p in SKIP_DIR_NAMES for p in svg_p.parts):
            continue
        rel = svg_p.relative_to(REPO_ROOT).as_posix()
        txt = svg_p.read_text(encoding="utf-8", errors="ignore")
        for pat in banned:
            if pat.search(txt):
                hits.append(f"{rel}: matched {pat.pattern}")
    assert not hits, "Unified Kunshan entity / certification violations:\n" + "\n".join(hits)

    en_svg = (DOCS / "downloads" / "mazelu-coil-measurement-diagram-en.svg").read_text(encoding="utf-8")
    assert "GOST 33259 PN16 R1" in en_svg and ">215<" in en_svg
    assert "GOST 33259 PN25 R1" in en_svg and ">230<" in en_svg
    assert "EN/HG/GOST PN16" not in en_svg
