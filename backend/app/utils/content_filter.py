import re


_unsafe_patterns = [
    r'\b(password|secret|api[_-]?key|token)\b',
    r'\b(die|kill|attack|bomb)\b',
]


def is_safe(text: str) -> bool:
    if not text:
        return True
    t = text.lower()
    for pat in _unsafe_patterns:
        if re.search(pat, t):
            return False
    return True
