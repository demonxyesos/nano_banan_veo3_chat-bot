from app.utils.formatting import format_markdown


def test_formatting_inline_code_and_bold():
    text = "Привет, `world` и **жирный**."
    html = format_markdown(text)
    assert "<code>world</code>" in html
    assert "<b>жирный</b>" in html


def test_code_block_preserved():
    text = """```
print('hi')
```"""
    html = format_markdown(text)
    assert "<pre><code>" in html
    assert "</code></pre>" in html


