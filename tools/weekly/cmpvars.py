import re, json, sys
def grab(path):
    src = open(path, encoding='utf-8').read()
    names = re.findall(r'^var ([A-Za-z_][A-Za-z0-9_]*) =', src, re.M)
    out = {}
    for n in names:
        m = re.search(r'^var %s = (.*?);[ \t]*(//.*|/\*.*\*/)?[ \t]*$' % re.escape(n), src, re.M)
        if m and not re.match(r'^[\{\[\(]?\s*$', m.group(1)) and len(m.group(1)) < 5_000_000:
            out[n] = m.group(1)
        else:
            m2 = re.search(r'^var %s = (.*?)\n[\}\]];' % re.escape(n), src, re.M | re.S)
            if m2: out[n] = m2.group(1)
    return out
def val(t):
    try: return json.loads(t)
    except Exception: return None
if __name__ == '__main__':
    a, b = grab(sys.argv[1]), grab(sys.argv[2])
    for k in b:
        if k not in a: print('NEW   %-14s %8d' % (k, len(b[k]))); continue
        if a[k] == b[k]: continue
        va, vb = val(a[k]), val(b[k]); n = 'js text'
        if isinstance(va, dict) and isinstance(vb, dict): n = 'dict keys %d→%d, changed %d, new %d, gone %d' % (len(va), len(vb), sum(1 for x in vb if x in va and va[x] != vb[x]), sum(1 for x in vb if x not in va), sum(1 for x in va if x not in vb))
        elif isinstance(va, list) and isinstance(vb, list): n = 'list len %d→%d' % (len(va), len(vb))
        elif vb is not None: n = '%r → %r' % (va, vb)
        print('CHG   %-14s %8d → %8d  %s' % (k, len(a[k]), len(b[k]), n))
    print('GONE:', ' '.join(k for k in a if k not in b))
    print('SAME:', ' '.join(k for k in b if k in a and a[k] == b[k]))
