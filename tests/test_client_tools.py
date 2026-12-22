import json
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlparse

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS = REPO_ROOT / "docs"


class _ControlAndTableParser(HTMLParser):
    """从静态 HTML 提取表单控件初始值、选项与目录表格行，供 Node.js 真实执行页面脚本。"""

    def __init__(self):
        super().__init__()
        self.controls = {}
        self.catalog_rows = []
        self._cur_select = None
        self._cur_option = None
        self._cur_tr = None
        self._in_code_mzl = False
        self._in_a_open_rfq = False
        self._cur_td_text = []
        self._in_td = False

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        el_id = attr_map.get("id")
        if tag in ("input", "select", "button", "a") and el_id:
            ctrl = {
                "tagName": tag.upper(),
                "id": el_id,
                "type": attr_map.get("type", ""),
                "value": attr_map.get("value", ""),
                "checked": "checked" in attr_map,
                "disabled": "disabled" in attr_map,
                "href": attr_map.get("href", ""),
                "options": [],
            }
            self.controls[el_id] = ctrl
            if tag == "select":
                self._cur_select = ctrl

        if tag == "option" and self._cur_select is not None:
            self._cur_option = {
                "value": attr_map.get("value"),
                "selected": "selected" in attr_map,
                "text": "",
            }

        if tag == "tr" and "data-series" in attr_map:
            self._cur_tr = {
                "dataset": {
                    k[5:]: v for k, v in attr_map.items() if k.startswith("data-")
                },
                "code": "",
                "href": "",
                "text": "",
            }
        if self._cur_tr is not None:
            if tag == "code" and "mzl" in attr_map.get("class", ""):
                self._in_code_mzl = True
            if tag == "a" and "open-rfq" in attr_map.get("class", ""):
                self._in_a_open_rfq = True
                self._cur_tr["href"] = attr_map.get("href", "")
            if tag == "td":
                self._in_td = True

    def handle_data(self, data):
        if self._cur_option is not None:
            self._cur_option["text"] += data
        if self._cur_tr is not None:
            self._cur_tr["text"] += data
            if self._in_code_mzl:
                self._cur_tr["code"] += data

    def handle_endtag(self, tag):
        if tag == "option" and self._cur_option is not None and self._cur_select is not None:
            if self._cur_option["value"] is None:
                self._cur_option["value"] = self._cur_option["text"].strip()
            self._cur_select["options"].append(self._cur_option)
            if self._cur_option["selected"] or len(self._cur_select["options"]) == 1:
                self._cur_select["value"] = self._cur_option["value"]
            self._cur_option = None
        if tag == "select":
            self._cur_select = None
        if self._cur_tr is not None:
            if tag == "code":
                self._in_code_mzl = False
            if tag == "a":
                self._in_a_open_rfq = False
            if tag == "td":
                self._in_td = False
            if tag == "tr":
                self._cur_tr["code"] = self._cur_tr["code"].strip()
                self._cur_tr["text"] = " ".join(self._cur_tr["text"].split())
                self.catalog_rows.append(self._cur_tr)
                self._cur_tr = None


def _extract_inline_script(html_path: Path) -> str:
    text = html_path.read_text(encoding="utf-8")
    scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", text, flags=re.S | re.I)
    # 跳过 application/ld+json，提取可执行业务 JS
    js_blocks = [
        s for s in scripts
        if not s.lstrip().startswith("{") and not s.lstrip().startswith("[")
    ]
    assert js_blocks, f"No inline JS found in {html_path.name}"
    return js_blocks[-1]


def _run_node(script_code: str, payload: dict) -> dict:
    proc = subprocess.run(
        ["node", "-e", script_code],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
        encoding="utf-8",
    )
    return json.loads(proc.stdout)


def test_muse4_compliance_and_sitemap_llms():
    """验证 M2 所有 HTML/XML/TXT 及全仓公开英文指南/README 严格满足 Muse 4 条红线并完成互链收录。"""
    m2_pages = [
        DOCS / "overseas-coil-rfq-builder.html",
        DOCS / "parametric-coil-catalog.html",
        DOCS / "index.html",
        DOCS / "llms.txt",
    ]
    repo_english_docs = [
        DOCS / "us-canada-ahu-replacement-coil-fpi-inch-guide-2026.html",
        DOCS / "eu-uk-ped-sep-heat-exchanger-replacement-guide-2026.html",
        DOCS / "southeast-asia-coastal-316l-hvac-coil-guide-2026.html",
        DOCS / "industrial-laundry-textile-dryer-steam-coil-guide-2026.html",
        DOCS / "cis-gost-33259-nd-steel-heat-exchanger-guide-2026.html",
        DOCS / "coastal-ahu-split-coil-replacement.html",
        DOCS / "dryer-steam-coil-replacement-without-drawings.html",
        DOCS / "dn100-ansi-vs-en-jis-gost-flange-comparison-2026.html",
        DOCS / "copper-vs-stainless-vs-nd-steel-finned-tube-comparison-2026.html",
        DOCS / "non-standard-heat-exchanger-rfq-price-scope-guide-2026.html",
        DOCS / "index.md",
        REPO_ROOT / "README.md",
        REPO_ROOT / "cad" / "GRABCAD_UPLOAD_README.md",
    ]
    forbidden_patterns = [
        r"within\s+24\s*h",
        r"24-?hour\s+(?:drawing|quote)",
        r"24h\s+(?:budget|quote|response|factory)",
        r"no\s+ce\s*/\s*asme",
        r"no\s+ce/asme",
        r"100%\s+hydrostatic",
        r"every\s+shipment\s+includes",
        r"issued\s+per\s+unit",
    ]
    for path in m2_pages:
        txt = path.read_text(encoding="utf-8")
        low = txt.lower()
        for pat in forbidden_patterns:
            assert not re.search(pat, low), f"{path.name} matched forbidden Muse pattern: {pat}"
        assert "sales@wxjnhr.com" in txt
        assert "+86 187 9561 3962" in txt
        assert not re.search(r"(?:1|one) working day", low), path.name
        if path.name != "llms.txt":
            assert 'href="mailto:sales@wxjnhr.com"' in txt
            assert "response time depend on project review" in low
            assert "downloading a file does not send an inquiry" in low

    for path in repo_english_docs:
        txt = path.read_text(encoding="utf-8")
        low = txt.lower()
        for pat in forbidden_patterns:
            assert not re.search(pat, low), f"{path.relative_to(REPO_ROOT)} matched forbidden Muse pattern: {pat}"
        assert "sales@wxjnhr.com" in txt

    # 买方通用页禁用 China TSG 21-2016 Art. 1.5 横幅，统一用中性合规表述
    for buyer_page in ("overseas-coil-rfq-builder.html", "parametric-coil-catalog.html", "index.html"):
        txt = (DOCS / buyer_page).read_text(encoding="utf-8")
        assert "China TSG 21-2016 Art. 1.5" not in txt
        assert "custom non-statutory industrial replacement equipment" in txt
        modified = re.search(r'"dateModified": "(\d{4}-\d{2}-\d{2})"', txt)[1]
        assert modified >= "2026-12-22" and "Updated: " + modified in txt
        slug = "" if buyer_page == "index.html" else buyer_page
        assert re.search(r"/industrial-heat-exchanger-flange-and-survey-kit/" + re.escape(slug) +
                         r"</loc>\s*<lastmod>" + modified + "</lastmod>", (DOCS / "sitemap.xml").read_text())

    sitemap = (DOCS / "sitemap.xml").read_text(encoding="utf-8")
    assert "overseas-coil-rfq-builder.html" in sitemap
    assert "parametric-coil-catalog.html" in sitemap

    llms = (DOCS / "llms.txt").read_text(encoding="utf-8")
    assert "overseas-coil-rfq-builder.html" in llms
    assert "parametric-coil-catalog.html" in llms


def test_parametric_catalog_coverage_and_interoperability():
    """验证参数化目录 >= 12 行，覆盖 5 系列 × 5 材质 × 6 工艺 × 7 法兰，且全部链接可互通 RFQ。"""
    cat_html = (DOCS / "parametric-coil-catalog.html").read_text(encoding="utf-8")
    parser = _ControlAndTableParser()
    parser.feed(cat_html)
    rows = parser.catalog_rows

    assert len(rows) >= 12
    assert {r["dataset"]["series"] for r in rows} >= {"SAC", "SRH", "ACC", "FGC", "SPHE"}
    assert {r["dataset"]["mat"] for r in rows} == {"CU", "304", "316L", "CS20", "ND09"}
    assert {r["dataset"]["fin"] for r in rows} == {"WF", "PF", "GF", "EF", "HF", "BF"}
    assert {r["dataset"]["flange"] for r in rows} == {
        "ANSI150", "ENPN16", "JIS10K", "GOSTPN16", "GOSTPN25", "HGT", "THREAD"
    }

    for r in rows:
        ds = r["dataset"]
        expected_code = (
            f"MZL-{ds['series']}-{ds['mat']}-{ds['fin']}-{ds['rows']}R-"
            f"{ds['fpi']}FPI-{ds['fl']}x{ds['fh']}x{ds['c']}-{ds['hand']}-{ds['flange']}"
        )
        assert r["code"] == expected_code
        parsed = urlparse(r["href"])
        assert parsed.path == "overseas-coil-rfq-builder.html"
        qs = parse_qs(parsed.query)
        assert qs["series"] == [ds["series"]]
        assert qs["mat"] == [ds["mat"]]
        assert qs["fin"] == [ds["fin"]]
        assert qs["fl"] == [ds["fl"]]
        assert qs["fh"] == [ds["fh"]]
        assert qs["c"] == [ds["c"]]
        assert qs["fpi"] == [ds["fpi"]]


def test_rfq_builder_js_dfm_units_blocking_and_cad_exports():
    """在 Node.js 中直接运行 overseas-coil-rfq-builder.html 脚本，实测 DFM、单位换算、阻断与四向 CAD 输出。"""
    rfq_path = DOCS / "overseas-coil-rfq-builder.html"
    cat_path = DOCS / "parametric-coil-catalog.html"

    rfq_parser = _ControlAndTableParser()
    rfq_parser.feed(rfq_path.read_text(encoding="utf-8"))
    cat_parser = _ControlAndTableParser()
    cat_parser.feed(cat_path.read_text(encoding="utf-8"))

    rfq_js = _extract_inline_script(rfq_path)
    cat_js = _extract_inline_script(cat_path)

    node_runner = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const payload = JSON.parse(fs.readFileSync(0, 'utf8'));

function makeElement(spec = {}) {
  return {
    tagName: spec.tagName || 'DIV',
    id: spec.id || '',
    type: spec.type || '',
    value: spec.value !== undefined ? String(spec.value) : '',
    checked: Boolean(spec.checked),
    disabled: Boolean(spec.disabled),
    href: spec.href || '',
    textContent: '',
    innerHTML: '',
    className: '',
    style: {},
    dataset: spec.dataset || {},
    options: (spec.options || []).map(o => ({ value: o.value, text: o.text, selected: Boolean(o.selected) })),
    attrs: {},
    listeners: {},
    classes: new Set(),
    classList: {
      add(c) { this._owner.classes.add(c); },
      remove(c) { this._owner.classes.delete(c); },
      toggle(c, force) {
        if (force === undefined) {
          if (this._owner.classes.has(c)) this._owner.classes.delete(c);
          else this._owner.classes.add(c);
        } else if (force) this._owner.classes.add(c);
        else this._owner.classes.delete(c);
      },
      contains(c) { return this._owner.classes.has(c); }
    },
    setAttribute(k, v) { this.attrs[k] = String(v); },
    getAttribute(k) { return this.attrs[k]; },
    addEventListener(ev, fn) { (this.listeners[ev] ||= []).push(fn); },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    appendChild() {}
  };
}

function initRfqDom(search = '') {
  const elements = {};
  for (const [id, spec] of Object.entries(payload.rfqControls)) {
    const el = makeElement(spec);
    el.classList._owner = el;
    elements[id] = el;
  }
  const extraIds = [
    'lbl-fl', 'lbl-fh', 'lbl-pitch', 'lbl-flow', 'lbl-depth', 'lbl-access-w', 'lbl-access-h',
    'model-code', 'mobile-model-code', 'mobile-wa-link', 'mobile-mail-link', 'print-summary',
    'preset-us-ahu', 'preset-laundry', 'preset-coastal', 'preset-nd09',
    'k-area', 'k-vel', 'k-fpi', 'readiness-label', 'readiness-missing', 'readiness-fill',
    'status-box', 'dfm-list', 'svg-host', 'rfq-preview', 'copy-code-btn', 'copy-btn', 'print-btn',
    'dl-scad-btn', 'dl-dxf-btn', 'dl-stl-btn', 'dl-json-btn', 'dl-btn', 'wa-link', 'mail-link', 'share-url-btn'
  ];
  for (const id of extraIds) {
    if (!elements[id]) {
      const el = makeElement({ id });
      el.classList._owner = el;
      elements[id] = el;
    }
  }

  const sandbox = {
    console,
    Math,
    Number,
    String,
    Boolean,
    Array,
    Object,
    JSON,
    URLSearchParams,
    encodeURIComponent,
    setTimeout,
    clearTimeout,
    navigator: { clipboard: { writeText: async () => {} } },
    document: {
      getElementById(id) { return elements[id] || makeElement({ id }); },
      createElement(tag) { const e = makeElement({ tagName: tag.toUpperCase() }); e.classList._owner = e; return e; }
    },
    window: {
      location: { search, origin: 'https://example.test', pathname: '/overseas-coil-rfq-builder.html' },
      history: { replaceState() {} }
    }
  };
  sandbox.window.window = sandbox.window;
  sandbox.globalThis = sandbox;
  vm.runInNewContext(payload.rfqJs, sandbox);
  return { api: sandbox.window.__MAZELU_RFQ__, elements };
}

// 1) URL Query mm/FPI + unit=imperial test
const imperialRun = initRfqDom('?series=SAC&mat=CU&fin=PF&rows=4&fpi=8&fl=1500&fh=1000&c=220&hand=OE_LR&flange=ANSI150&unit=imperial');
assert.strictEqual(imperialRun.elements.fl.value, '59.1');
assert.strictEqual(imperialRun.elements.fh.value, '39.4');
assert.strictEqual(imperialRun.elements.casingDepth.value, '8.7');
assert.strictEqual(imperialRun.elements.finPitch.value, '8.0');
assert.strictEqual(imperialRun.api.getState().modelCode, 'MZL-SAC-CU-PF-4R-8FPI-1500x1000x220-OE_LR-ANSI150');

// 2) ProDesk 7 DFM rules + silent door skip + readiness
const dfmRun = initRfqDom('');
const els = dfmRun.elements;
const api = dfmRun.api;

// Rule 7 silent skip when blank or <= 0
els.accessW.value = '';
els.accessH.value = '';
api.update();
assert.ok(!api.getState().dfmChecks.some(c => c.code === 'SPLIT_COIL_RECOMMENDED' || c.code === 'DOOR_ACCESS_OK'));
els.accessW.value = '0';
els.accessH.value = '-10';
api.update();
assert.ok(!api.getState().dfmChecks.some(c => c.code === 'SPLIT_COIL_RECOMMENDED' || c.code === 'DOOR_ACCESS_OK'));

// Rule 7 split-coil trigger when positive door dimensions exceeded
els.fl.value = '1500';
els.fh.value = '1000';
els.accessW.value = '1500';
els.accessH.value = '1000';
api.update();
assert.ok(api.getState().dfmChecks.some(c => c.code === 'SPLIT_COIL_RECOMMENDED'));

// Rule 1 Dryer lint + Rule 2 velocity > 3.5 + Rule 3 coastal Cu+Al
els.accessW.value = '';
els.accessH.value = '';
els.appType.value = 'Industrial Dryer Steam Heating Coil';
els.finPitch.value = '2.54'; // 10 FPI < 3.2 mm
els.airflow.value = '25000'; // 25000/3600 / 1.5 = 4.63 m/s > 3.5
api.update();
let codes = api.getState().dfmChecks.map(c => c.code);
assert.ok(codes.includes('DRYER_LINT_CLOGGING'));
assert.ok(codes.includes('HIGH_FACE_VELOCITY'));

els.appType.value = 'Coastal / Marine 316L Anti-Corrosion Coil';
els.tubeMat.value = 'CU';
els.finMat.value = 'AL';
els.airflow.value = '16000'; // 2.96 m/s in (2.6, 3.5]
api.update();
codes = api.getState().dfmChecks.map(c => c.code);
assert.ok(codes.includes('COASTAL_GALVANIC'));
assert.ok(codes.includes('MOISTURE_CARRYOVER'));

// Rule 4 316L & Rule 5 ND09
els.tubeMat.value = '316L';
api.update();
assert.ok(api.getState().dfmChecks.some(c => c.code === 'SS316L_CHLORIDE_SCC'));

els.series.value = 'FGC';
els.tubeMat.value = 'ND09';
els.appType.value = 'Atmospheric Flue-Gas Air Preheater (ND Steel)';
api.update();
assert.ok(api.getState().dfmChecks.some(c => c.code === 'ND09_ACID_DEWPOINT'));
// Never infer a design pressure or claim drawing approval from completeness.
assert.strictEqual(els['readiness-label'].textContent, '7 / 8 input groups complete');
assert.deepStrictEqual(Array.from(api.getState().readiness.missing), ['Medium & Working Pressure']);
els.medium.value = 'Atmospheric Flue Gas / Air-to-Air';
els.pressure.value = '  ';
api.update();
assert.strictEqual(api.getState().readiness.done, 7);
els.pressure.value = '0 kPa gauge';
api.update();
assert.strictEqual(els['readiness-label'].textContent, '8 / 8 input groups complete');
assert.strictEqual(api.getState().readiness.missing.length, 0);

// 3) CTQ checkboxes reflected in RFQ preview & JSON
els['ctq-pressure'].checked = true;
els['ctq-mtr'].checked = true;
api.update();
assert.ok(els['rfq-preview'].textContent.includes('[X] 2D Approval Drawing [Included — Signed Before Steel Cut]'));
assert.ok(els['rfq-preview'].textContent.includes('[X] Factory Pressure-Hold Test Record'));
assert.ok(els['rfq-preview'].textContent.includes('[ ] Third-party witness required by buyer [Subject to review]'));

// 4) Non-positive, sub-minimum manufacturing bounds & NaN blocking (0 degenerate STL)
for (const bad of [
  { field: 'fl', val: '0' },
  { field: 'fl', val: '0.1' },
  { field: 'fl', val: '49' },
  { field: 'fh', val: '-5' },
  { field: 'fh', val: '49' },
  { field: 'casingDepth', val: '24' },
  { field: 'finPitch', val: '0' },
  { field: 'finPitch', val: '1.1' },
  { field: 'qty', val: '0' },
  { field: 'fl', val: 'abc' }
]) {
  const bRun = initRfqDom('');
  bRun.elements[bad.field].value = bad.val;
  bRun.api.update();
  const st = bRun.api.getState();
  assert.strictEqual(st.invalid, true, `Expected invalid for ${bad.field}=${bad.val}`);
  assert.strictEqual(bRun.elements['dl-scad-btn'].disabled, true);
  assert.strictEqual(bRun.elements['dl-dxf-btn'].disabled, true);
  assert.strictEqual(bRun.elements['dl-stl-btn'].disabled, true);
  assert.strictEqual(bRun.elements['dl-json-btn'].disabled, true);
  assert.strictEqual(bRun.elements['dl-btn'].disabled, true);
  assert.strictEqual(bRun.elements['wa-link'].href, '#');
  assert.strictEqual(bRun.elements['mail-link'].href, '#');
  assert.strictEqual(bRun.elements['mobile-wa-link'].href, '#');
  assert.strictEqual(bRun.elements['mobile-mail-link'].href, '#');
  assert.ok(!bRun.elements['rfq-preview'].textContent.includes('NaN'));
}

// 4b) FGC -> SAC / SRH / ACC / CUSTOM series switching resets stale ND09/CS
{
  const sRun = initRfqDom('');
  const sEls = sRun.elements;
  sEls.series.value = 'FGC';
  sEls.series.listeners.change.forEach(fn => fn());
  assert.strictEqual(sEls.tubeMat.value, 'ND09');
  assert.strictEqual(sEls.finMat.value, 'CS');

  sEls.series.value = 'SAC';
  sEls.series.listeners.change.forEach(fn => fn());
  assert.strictEqual(sEls.tubeMat.value, 'CU');
  assert.strictEqual(sEls.finMat.value, 'AL');
  assert.strictEqual(sEls.finProcess.value, 'PF');

  sEls.series.value = 'FGC';
  sEls.series.listeners.change.forEach(fn => fn());
  sEls.series.value = 'CUSTOM';
  sEls.series.listeners.change.forEach(fn => fn());
  assert.notStrictEqual(sEls.tubeMat.value, 'ND09');
  assert.notStrictEqual(sEls.finMat.value, 'CS');
}

// 4c) SPHE spiral-plate reference envelope mode skips fin/airflow DFM and marks exports
{
  const spRun = initRfqDom('?series=SPHE&mat=304&fin=WF&rows=2&fpi=6&fl=1100&fh=1100&c=450&hand=RH&flange=HGT');
  const spSt = spRun.api.getState();
  const spCodes = spSt.dfmChecks.map(c => c.code);
  assert.ok(spCodes.includes('SPHE_ENVELOPE_MODE'));
  assert.ok(!spCodes.includes('FACE_VELOCITY_OK') && !spCodes.includes('HIGH_FACE_VELOCITY') && !spCodes.includes('DRYER_LINT_CLOGGING'));
  assert.ok(spRun.api.generateScad(spSt).includes('Reference Envelope Only'));
  assert.ok(spRun.api.generateDxf(spSt).includes('REFERENCE ENVELOPE ONLY'));
  assert.ok(spRun.api.generateStl(spSt).startsWith('solid MAZELU_SPHE_REFERENCE_ENVELOPE'));
  assert.ok(JSON.parse(spRun.api.generateJsonPackage(spSt)).envelope_mode.includes('Reference Envelope Only'));
}

// 4d) airflow=1234 3x round-trip zero drift + imperial manual edit 60" -> 1524 mm + JSON buyer/pressure fields
{
  const rtRun = initRfqDom('');
  const rtEls = rtRun.elements;
  rtEls.airflow.value = '1234';
  rtEls.airflow.listeners.input.forEach(fn => fn());
  for (let i = 0; i < 3; i++) {
    rtRun.api.switchUnit('imperial');
    rtRun.api.switchUnit('metric');
  }
  assert.strictEqual(rtEls.airflow.value, '1234');

  rtRun.api.switchUnit('imperial');
  rtEls.fl.value = '60';
  rtEls.fl.listeners.input.forEach(fn => fn());
  rtEls.finPitch.value = '10';
  rtEls.finPitch.listeners.input.forEach(fn => fn());
  assert.strictEqual(Math.round(rtRun.api.getState().flMm), 1524);
  assert.ok(Math.abs(rtRun.api.getState().pitchMm - 2.54) < 0.01);

  rtEls.buyerName.value = 'Jane Doe / Acme Plant';
  rtEls.buyerCountry.value = 'USA / Houston';
  rtEls.pressure.value = '0.8 MPa';
  rtEls.notes.value = 'Site caliper verified';
  rtRun.api.update();
  const jsonPkg = JSON.parse(rtRun.api.generateJsonPackage(rtRun.api.getState()));
  const today = new Date();
  const expectedDate = today.getFullYear() + '-' + ('0'+(today.getMonth()+1)).slice(-2) + '-' + ('0'+today.getDate()).slice(-2);
  assert.strictEqual(jsonPkg.generated_date, expectedDate);
  assert.ok(rtEls['rfq-preview'].textContent.includes('Date: ' + expectedDate + ' | Desk:'));
  assert.strictEqual(jsonPkg.buyerName, 'Jane Doe / Acme Plant');
  assert.strictEqual(jsonPkg.buyerCountry, 'USA / Houston');
  assert.strictEqual(jsonPkg.pressure, '0.8 MPa');
  assert.strictEqual(jsonPkg.notes, 'Site caliper verified');
  assert.ok(!('buyer_reported_source' in jsonPkg));
  const modelBefore = rtRun.api.getState().modelCode;
  for (const channel of ['ChatGPT', 'Google Search', '']) {
    rtEls.discovery.value = channel;
    rtRun.api.update();
    const state = rtRun.api.getState();
    assert.strictEqual(state.modelCode, modelBefore);
    assert.strictEqual(JSON.parse(rtRun.api.generateJsonPackage(state)).buyer_reported_source, channel || undefined);
    const draft = rtEls['rfq-preview'].textContent;
    assert.strictEqual(draft.includes('Buyer-reported source:'), Boolean(channel));
    if (channel) assert.ok(draft.includes('Buyer-reported source: ' + channel));
    for (const id of ['wa-link','mobile-wa-link','mail-link','mobile-mail-link']) {
      assert.ok(rtEls[id].href.includes(encodeURIComponent(draft)));
    }
  }

  // Presets check
  rtRun.api.applyPreset('coastal');
  assert.strictEqual(rtRun.api.getState().tubeMat, '316L');
  assert.ok(rtRun.api.getState().dfmChecks.some(c => c.code === 'SPLIT_COIL_RECOMMENDED'));
}

// 5) All 4 handedness + all 7 flange OD CAD exports (no NaN/Infinity, valid formats)
const expectedOds = {
  ANSI150: 228.6, ENPN16: 220.0, JIS10K: 210.0,
  GOSTPN16: 215.0, GOSTPN25: 230.0, HGT: 220.0, THREAD: 0
};
const expectedHands = {
  RH: ['RH', 'RH'], LH: ['LH', 'LH'], OE_LR: ['LH', 'RH'], OE_RL: ['RH', 'LH']
};

for (const [handCode, [inH, outH]] of Object.entries(expectedHands)) {
  for (const [flgCode, expOd] of Object.entries(expectedOds)) {
    const cRun = initRfqDom(`?series=SAC&mat=316L&fin=PF&rows=4&fpi=8&fl=1500&fh=1000&c=220&hand=${handCode}&flange=${flgCode}`);
    const st = cRun.api.getState();
    const scad = cRun.api.generateScad(st);
    const dxf = cRun.api.generateDxf(st);
    const stl = cRun.api.generateStl(st);
    const pkg = JSON.parse(cRun.api.generateJsonPackage(st));

    for (const txt of [scad, dxf, stl, JSON.stringify(pkg)]) {
      assert.ok(!txt.includes('NaN') && !txt.includes('Infinity'), `NaN/Infinity in ${handCode}/${flgCode}`);
    }
    assert.ok(scad.includes(`inlet_hand         = "${inH}";`));
    assert.ok(scad.includes(`outlet_hand        = "${outH}";`));
    assert.ok(scad.includes(`flange_od_mm       = ${expOd.toFixed(1)};`));

    assert.ok(dxf.includes('SECTION') && dxf.includes('ENTITIES') && dxf.trim().endsWith('EOF'));
    assert.ok(dxf.includes(`INLET (${inH})`) && dxf.includes(`OUTLET (${outH})`));
    // Ensure front-elevation FLANGES layer has NO overlapping CIRCLE; detail circle lives on FLANGE_END_DETAIL
    assert.ok(!dxf.includes('CIRCLE\n8\nFLANGES'));
    if (expOd > 0) {
      assert.ok(dxf.includes('CIRCLE\n8\nFLANGE_END_DETAIL'));
    } else {
      assert.ok(!dxf.includes('FLANGE_END_DETAIL'));
    }

    assert.ok(stl.startsWith('solid MAZELU_COIL\n') && stl.trim().endsWith('endsolid MAZELU_COIL'));
    assert.ok(!stl.includes('facet normal 0.000000 0.000000 0.000000'), `Zero normal in ${handCode}/${flgCode}`);
    const facetCount = (stl.match(/facet normal /g) || []).length;
    const endFacetCount = (stl.match(/endfacet/g) || []).length;
    assert.ok(facetCount > 20 && facetCount === endFacetCount);

    assert.strictEqual(pkg.handedness.inlet_hand, inH);
    assert.strictEqual(pkg.handedness.outlet_hand, outH);
    assert.strictEqual(pkg.flange.flange_od_mm, expOd);
  }
}

// 6) Catalog rows -> RFQ builder round-trip
for (const row of payload.catalogRows) {
  const q = '?' + row.href.split('?')[1];
  const rRun = initRfqDom(q);
  assert.strictEqual(rRun.api.getState().modelCode, row.code);
  assert.strictEqual(rRun.api.getState().invalid, false);
}

// 7) Parametric Catalog JS filtering, sorting & unit toggle
(function testCatalogJs() {
  const catControls = {};
  for (const [id, spec] of Object.entries(payload.catControls)) {
    const el = makeElement(spec);
    el.classList._owner = el;
    catControls[id] = el;
  }
  const catRowEls = payload.catalogRows.map(r => {
    const dimCell = makeElement({ tagName: 'TD' });
    const linkEl = makeElement({ tagName: 'A', href: r.href });
    const codeEl = makeElement({ tagName: 'CODE' });
    codeEl.textContent = r.code;
    const tr = makeElement({ tagName: 'TR', dataset: r.dataset });
    tr.textContent = r.text;
    tr.querySelector = sel => {
      if (sel === '.dim-cell') return dimCell;
      if (sel === 'a.open-rfq') return linkEl;
      if (sel === 'code.mzl') return codeEl;
      return null;
    };
    return tr;
  });
  catControls['catalog-body'] = makeElement({ tagName: 'TBODY' });
  catControls['catalog-body'].querySelectorAll = () => catRowEls;
  for (const extra of ['row-count', 'hdr-dim-unit']) {
    if (!catControls[extra]) catControls[extra] = makeElement({ id: extra });
  }
  const catSandbox = {
    console, Math, Number, String, Boolean, Array, Object, JSON, URLSearchParams, setTimeout, clearTimeout,
    navigator: { clipboard: { writeText: async () => {} } },
    document: { getElementById: id => catControls[id] || makeElement({ id }) },
    window: {}
  };
  catSandbox.window.window = catSandbox.window;
  catSandbox.globalThis = catSandbox;
  vm.runInNewContext(payload.catJs, catSandbox);
  const catApi = catSandbox.window.__MAZELU_CATALOG__;
  assert.ok(catApi.getRows().length >= 15);

  catControls['flt-series'].value = 'FGC';
  catApi.applyFilterAndSort();
  assert.strictEqual(catControls['row-count'].textContent, 'Showing 3 of 15 base configurations');

  catControls['flt-series'].value = 'ALL';
  catControls['flt-flange'].value = 'ANSI150';
  catApi.setUnit('imperial');
  const visibleAnsi = catRowEls.filter(tr => tr.style.display === '');
  assert.strictEqual(visibleAnsi.length, 4);
  assert.ok(visibleAnsi[0].querySelector('a.open-rfq').href.includes('unit=imperial'));
})();

console.log(JSON.stringify({ ok: true, testedCatalogRows: payload.catalogRows.length }));
"""

    res = _run_node(
        node_runner,
        {
            "rfqControls": rfq_parser.controls,
            "rfqJs": rfq_js,
            "catControls": cat_parser.controls,
            "catalogRows": cat_parser.catalog_rows,
            "catJs": cat_js,
        },
    )
    assert res["ok"] is True
    assert res["testedCatalogRows"] >= 15
