from pathlib import Path


def test_manual_flange_downloads_match_source():
    root = Path(__file__).resolve().parents[1]
    for suffix in ("csv", "json"):
        filename = "dn100_multi_standard_flanges." + suffix
        assert (root / "docs" / filename).read_text("utf8") == (
            root / "data" / filename
        ).read_text("utf8")
