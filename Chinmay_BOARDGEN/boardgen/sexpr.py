"""Minimal reader and writer for KiCad s-expressions (standard library only)."""
import re

_TOKEN = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)
_UNESC = {'n': '\n', 't': '\t', 'r': '\r', '"': '"', '\\': '\\'}


class Q(str):
    """A quoted string. Plain ``str`` is a bare atom."""
    __slots__ = ()


def parse(text):
    stack, cur, pos, n = [], [], 0, len(text)
    while True:
        m = _TOKEN.match(text, pos)
        if not m:
            if text[pos:].strip():
                raise ValueError(f'bad s-expression near offset {pos}: {text[pos:pos + 40]!r}')
            break
        pos = m.end()
        if m.group(1):
            stack.append(cur)
            cur = []
        elif m.group(2):
            if not stack:
                raise ValueError(f'unbalanced ")" at offset {pos}')
            done, cur = cur, stack.pop()
            cur.append(done)
        elif m.group(4) is not None:
            cur.append(m.group(4))
        else:
            cur.append(Q(re.sub(r'\\(.)', lambda k: _UNESC.get(k[1], k[1]), m.group(3), flags=re.S)))
    if stack or len(cur) != 1:
        raise ValueError('unbalanced s-expression')
    return cur[0]


def quote(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '').replace('\t', '\\t') + '"'


def _flat(e):
    if isinstance(e, list):
        return '(' + ' '.join(_flat(x) for x in e) + ')'
    return quote(e) if isinstance(e, Q) else str(e)


def dump(e, depth=0):
    """One line for short lists, otherwise one child list per line. Stable output."""
    pad = '\t' * depth
    if not isinstance(e, list):
        return pad + _flat(e)
    if not any(isinstance(x, list) for x in e):
        return pad + _flat(e)
    flat = _flat(e)
    if len(flat) <= 100:
        return pad + flat
    head, i = [], 0
    while i < len(e) and not isinstance(e[i], list):
        head.append(_flat(e[i]))
        i += 1
    out = [pad + '(' + ' '.join(head)]
    out += [dump(x, depth + 1) for x in e[i:]]
    out.append(pad + ')')
    return '\n'.join(out)


# --- helpers on nodes ---------------------------------------------------------
def tag(e):
    return e[0] if isinstance(e, list) and e and isinstance(e[0], str) else None


def kids(e, name):
    return [x for x in e if isinstance(x, list) and x and x[0] == name]


def kid(e, name):
    for x in e:
        if isinstance(x, list) and x and x[0] == name:
            return x
    return None


def val(e, name, default=None):
    k = kid(e, name)
    return k[1] if k is not None and len(k) > 1 else default


def prop(sym, name, default=''):
    for p in kids(sym, 'property'):
        if p[1] == name:
            return p[2]
    return default


def set_prop(sym, name, value):
    for p in kids(sym, 'property'):
        if p[1] == name:
            p[2] = Q(value)
            return True
    return False
