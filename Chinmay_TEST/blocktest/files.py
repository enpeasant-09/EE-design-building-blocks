"""Reads, writes and validates test files."""
import json
import os
import re

from . import HERE

with open(os.path.join(HERE, 'test.schema.json'), encoding='utf-8') as _f:
    SCHEMA = json.load(_f)
_TYPES = {'object': dict, 'array': list, 'string': str, 'number': (int, float), 'boolean': bool}


def validate(x, schema=SCHEMA, at='file'):
    """The part of JSON Schema that test.schema.json uses. Returns a list of problems."""
    if '$ref' in schema:
        node = SCHEMA
        for k in schema['$ref'].lstrip('#/').split('/'):
            node = node[k]
        return validate(x, node, at)
    out = []
    if 'const' in schema and x != schema['const']:
        out.append(f'{at}: must be {schema["const"]!r}, not {x!r}')
    if 'enum' in schema and x not in schema['enum']:
        out.append(f'{at}: {x!r} is not one of {", ".join(schema["enum"])}')
    t = schema.get('type')
    if t and (not isinstance(x, _TYPES[t]) or t == 'number' and isinstance(x, bool)):
        return out + [f'{at}: must be of the type {t}']
    if isinstance(x, dict):
        out += [f'{at}: "{k}" is missing' for k in schema.get('required', []) if k not in x]
        props, extra = schema.get('properties', {}), schema.get('additionalProperties', True)
        for k, v in x.items():
            if k in props:
                out += validate(v, props[k], f'{at}.{k}')
            elif extra is False:
                out.append(f'{at}: "{k}" is not part of the format')
            elif isinstance(extra, dict):
                out += validate(v, extra, f'{at}.{k}')
    elif isinstance(x, list):
        if len(x) < schema.get('minItems', 0) or len(x) > schema.get('maxItems', len(x)):
            out.append(f'{at}: wrong number of entries')
        for i, v in enumerate(x):
            name = v.get('id') if isinstance(v, dict) and isinstance(v.get('id'), str) else i
            out += validate(v, schema.get('items', {}), f'{at}[{name}]')
    elif isinstance(x, str):
        if len(x) < schema.get('minLength', 0):
            out.append(f'{at}: is empty')
        if 'pattern' in schema and not re.search(schema['pattern'], x):
            out.append(f'{at}: {x!r} has characters that are not allowed')
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        if x < schema.get('minimum', x) or 'exclusiveMinimum' in schema and x <= schema['exclusiveMinimum']:
            out.append(f'{at}: {x} is too small')
    return out


def logic(doc):
    """Rules that a schema cannot express."""
    out, seen = [], set()
    for t in doc['tests']:
        i, lim = t['id'], t.get('limits')
        if i in seen:
            out.append(f'{i}: the id is used twice')
        seen.add(i)
        if t['origin'] == 'blank':
            continue
        if not lim and not t.get('expect'):
            out.append(f'{i}: has no limits and no expected result')
        if lim:
            v = [lim[k] for k in ('min', 'nom', 'max') if k in lim]
            if not v or v == [lim.get('nom')]:
                out.append(f'{i}: has no lower or upper limit')
            if v != sorted(v):
                out.append(f'{i}: the limits are not in order')
    for n, s in doc['model'].get('supplies', {}).items():
        v = [s[k] for k in ('min', 'nom', 'max') if k in s]
        if v != sorted(v):
            out.append(f'supply {n}: min, nom and max are not in order')
    return out


def nets_of(test):
    m = test['measure']
    out = set(m.get('nets', [])) | {x for p in m.get('across', []) for x in p}
    if m.get('reference'):
        out.add(m['reference'])
    if test.get('limits', {}).get('relative_to'):
        out.add(test['limits']['relative_to'])
    return out


def dumps(doc, width=150):
    """JSON with one line for every small entry, so that a change in Git shows one line."""
    def go(x, pad):
        flat = json.dumps(x, ensure_ascii=False)
        if not isinstance(x, (dict, list)) or not x or len(flat) + len(pad) <= width and pad:
            return flat
        inner = pad + ' '
        if isinstance(x, dict):
            return '{\n' + ',\n'.join(f'{inner}{json.dumps(k, ensure_ascii=False)}: {go(v, inner)}' for k, v in x.items()) + f'\n{pad}}}'
        return '[\n' + ',\n'.join(inner + go(v, inner) for v in x) + f'\n{pad}]'
    return go(doc, '') + '\n'


def load(path):
    with open(path, encoding='utf-8-sig') as f:
        return json.load(f)


def save(path, doc):
    text = dumps(doc)
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            if f.read() == text:
                return False
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    return True


def judge(test, value):
    """'pass', 'fail' or None for a reading as it is written on the sheet. Several readings are separated by spaces."""
    if 'limits' not in test:
        return value if value in ('pass', 'fail') else None
    try:
        v = [float(x) for x in re.split(r'[\s;]+', re.sub(r'(\d),(\d)', r'\1.\2', value.strip()))]
    except ValueError:
        return None
    lim = test['limits']
    return 'pass' if all(lim.get('min', x) <= x <= lim.get('max', x) for x in v) else 'fail'
