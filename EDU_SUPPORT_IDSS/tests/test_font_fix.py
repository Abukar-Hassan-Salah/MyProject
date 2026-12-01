from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_css_uses_text_font_and_has_no_unsafe_inter_dependency():
    css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
    assert "font-family:Arial,Helvetica,Tahoma,sans-serif" in css
    assert "html, body, body *" in css
    assert "font-family: Arial, Helvetica, Tahoma, sans-serif !important" in css
    assert "font-family:Inter," not in css


def test_template_cache_busts_font_fix_stylesheet():
    base = (ROOT / "templates" / "base.html").read_text(encoding="utf-8")
    assert '/static/styles.css?v=textfix2' in base
