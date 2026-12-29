import re
def extract(path, name):
    s = open(path, encoding='utf-8').read()
    i = s.find('(symbol "%s"' % name)
    if i < 0: raise KeyError(name)
    d = 0; j = i
    while True:
        c = s[j]
        if c == '"':
            j += 1
            while s[j] != '"':
                if s[j] == '\\': j += 1
                j += 1
        elif c == '(': d += 1
        elif c == ')':
            d -= 1
            if d == 0: break
        j += 1
    return s[i:j+1]
def pins(sym):
    out = []
    for m in re.finditer(r'\(pin (\w+) (\w+)\s+\(at ([-\d.]+) ([-\d.]+) (\d+)\)\s+\(length ([\d.]+)\)(?:\s*\(hide yes\))?\s+\(name "([^"]*)".*?\)\s+\(number "([^"]*)"', sym, re.S):
        out.append(dict(et=m.group(1), x=float(m.group(3)), y=float(m.group(4)), ang=int(m.group(5)), name=m.group(7), num=m.group(8)))
    return out
def prop(sym, k):
    m = re.search(r'\(property "%s" "([^"]*)"' % k, sym)
    return m.group(1) if m else None
def extract_txt(s, name):
    """same as extract, from a symbol text instead of a library file"""
    i = s.index('(symbol "%s"' % name); d = 0; j = i
    while True:
        c = s[j]
        if c == '"':
            j += 1
            while s[j] != '"': j += 2 if s[j] == '\\' else 1
        elif c == '(': d += 1
        elif c == ')':
            d -= 1
            if d == 0: return s[i:j + 1]
        j += 1
