import re

def normalize_pdf_text(s: str) -> str:
    """修正 PDF 文本层提取的常见垃圾：字间空格、数字被拆开等。"""
    if not s:
        return ""
    lines_out = []
    for line in s.split("\n"):
        parts = line.split()
        if len(parts) >= 3 and all(len(p) == 1 for p in parts):
            lines_out.append("".join(parts))
        else:
            lines_out.append(line)
    t = "\n".join(lines_out)
    han = r"[\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF]"
    prev = None
    while prev != t:
        prev = t
        t = re.sub(rf"({han})\s+({han})", r"\1\2", t)
        t = re.sub(r"(\d)\s+(\d)", r"\1\2", t)
    return t.strip()