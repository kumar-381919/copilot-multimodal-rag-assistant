import re


def sanitize_input(text: str) -> str:
    if not text:
        return ''
    # Remove control characters and excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    # Strip non-printable
    text = ''.join(ch for ch in text if ch.isprintable())
    return text.strip()
