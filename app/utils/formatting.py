import re


def format_markdown(text: str) -> str:
    """
    Форматирует участки текста с Markdown в Telegram HTML, остальное оставляет как есть.

    Поддерживаемые элементы:
    - Тройные бэктики (блок кода): ```code``` -> <pre><code>…</code></pre>
    - Одиночные бэктики (инлайн-код): `code` -> <code>…</code>
    - Жирный: **text** или *text* -> <b>…</b>
    - Курсив: __text__ или _text_ -> <i>…</i>

    Все HTML-символы экранируются; внутри кода символы отображаются как есть (уже экранированные).
    """

    def escape_html(raw: str) -> str:
        return (
            raw.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    # Экранируем весь текст сперва, затем будем вставлять теги
    escaped = escape_html(text)

    # 1) Обрабатываем блоки кода ```...```
    code_block_pattern = re.compile(r"```([\s\S]*?)```", re.MULTILINE)
    code_blocks: list[str] = []

    def _store_code_block(match: re.Match[str]) -> str:
        code_content = match.group(1)
        # Содержимое уже экранировано на уровне escaped
        code_blocks.append(f"<pre><code>{code_content}</code></pre>")
        return f"\u0000CB{len(code_blocks)-1}\u0000"  # placeholder

    escaped = code_block_pattern.sub(_store_code_block, escaped)

    # 2) Обрабатываем инлайн-код `...`
    inline_code_pattern = re.compile(r"(?<!`)`([^`\n]+?)`(?!`)")
    inline_codes: list[str] = []

    def _store_inline_code(match: re.Match[str]) -> str:
        code_content = match.group(1)
        inline_codes.append(f"<code>{code_content}</code>")
        return f"\u0000IC{len(inline_codes)-1}\u0000"  # placeholder

    escaped = inline_code_pattern.sub(_store_inline_code, escaped)

    # 3) Жирный текст: сначала **...**, затем *...*
    escaped = re.sub(r"\*\*([\S][^*]*?)\*\*", r"<b>\1</b>", escaped)
    escaped = re.sub(r"(?<!\*)\*([\S][^*]*?)\*(?!\*)", r"<b>\1</b>", escaped)

    # 4) Курсив: сначала __...__, затем _..._
    escaped = re.sub(r"__([\S][^_]*?)__", r"<i>\1</i>", escaped)
    escaped = re.sub(r"(?<!_)_([\S][^_]*?)_(?!_)", r"<i>\1</i>", escaped)

    # 5) Возвращаем плейсхолдеры к реальному HTML
    def _restore_inline_code(m: re.Match[str]) -> str:
        idx = int(m.group(1))
        return inline_codes[idx]

    def _restore_code_block(m: re.Match[str]) -> str:
        idx = int(m.group(1))
        return code_blocks[idx]

    escaped = re.sub(r"\u0000IC(\d+)\u0000", _restore_inline_code, escaped)
    escaped = re.sub(r"\u0000CB(\d+)\u0000", _restore_code_block, escaped)

    return escaped
