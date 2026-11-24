"""GT read PAGE XML-ist (ka nimeruumi eesliitega pc:) või ALTO-st (String CONTENT) lugemisjärjekorras."""
import html, re


def gt_read(s):
    if re.search(r"<(?:\w+:)?alto\b", s[:3000], re.I) or "CONTENT=" in s:
        out = []
        for l in re.findall(r"<(?:\w+:)?TextLine\b.*?</(?:\w+:)?TextLine>", s, re.S):
            sonad = re.findall(r'<(?:\w+:)?String\b[^>]*CONTENT="([^"]*)"', l)
            if sonad:
                out.append(html.unescape(" ".join(sonad)).strip())
        return [x for x in out if x]
    out = []
    for l in re.findall(r"<(?:\w+:)?TextLine\b.*?</(?:\w+:)?TextLine>", s, re.S):
        u = re.findall(r"<(?:\w+:)?Unicode>(.*?)</(?:\w+:)?Unicode>", l, re.S)
        if u:
            out.append(html.unescape(u[-1]).strip())
    return [x for x in out if x]
