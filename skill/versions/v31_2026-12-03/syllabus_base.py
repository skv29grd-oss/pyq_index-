r"""Syllabus base (v28): one static, exam-ready block per syllabus Subtopic (data/syllabus_base.json),
shown in the Topic Register's last column. Written once per subtopic, reused for every later CA item.

  python3 pyq_index-/skill/syllabus_base.py add batch.json     validate and add/replace entries
  python3 pyq_index-/skill/syllabus_base.py check              validate the whole file
  python3 pyq_index-/skill/syllabus_base.py check-file b.json  validate a batch without writing
  python3 pyq_index-/skill/syllabus_base.py missing data/CA-PYQ\ Data\ 2026-09.csv   subtopics with no entry

Entry format:
{"Subtopic": {
   "static": [{"text": ..., "url": ...}],            4-7 items: origin, legal/constitutional basis, structure, powers, key numbers
   "terms":  [{"text": ..., "url": ...}],            2-3 exact definitions/terms to write as they are
   "ammo":   [{"tag": "[Quote]", "text": ..., "url": ...}],   3-6 items, tags below; [Diagram] needs no url
   "links":  {"register": [Subtopic, ...], "papers": ["GS4: ...", "Essay: ..."]},   register names must exist in the bank
   "trap":   "one or two Prelims confusions"}}
Every url must be on the verify.py allowlist (primary), the user's Drive notes (v29; item also carries "note": "<file title>, p.N"), or, at most 2 per entry, on the secondary list.
Only static facts: no news of the day, nothing that will date within a year.
"""
import ast, json, os, sys
from datetime import date
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, '..', 'data', 'syllabus_base.json')
BANK = os.path.join(HERE, '..', 'data', 'recall_bank.json')
AMMO = ('[Quote]', '[Judgment]', '[Committee]', '[Report]', '[Data]', '[Example]', '[Diagram]')


def _sets():
    src = open(os.path.join(HERE, 'verify.py'), encoding='utf-8').read()
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') in ('ALLOW', 'SECONDARY'):
            out[node.targets[0].id] = ast.literal_eval(node.value)
    return out['ALLOW'], out['SECONDARY']


ALLOW, SECONDARY = _sets()


def _host(u):
    return (urlparse(u).hostname or '').lower()


def primary(u):
    h = _host(u)
    return h.endswith(('.gov.in', '.nic.in')) or any(h == a or h.endswith('.' + a) for a in ALLOW)


NOTES = ('drive.google.com', 'docs.google.com')   # v29: the user's own subject notes in Drive (Extra X / Mains prep notes 26)


def is_note(u):
    h = _host(u)
    return h in NOTES


def secondary(u):
    h = _host(u)
    return any(h == a or h.endswith('.' + a) for a in SECONDARY)


def load(p=PATH):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def validate(sub, e, names):
    t = f'syllabus base [{sub}]'
    assert 4 <= len(e.get('static', [])) <= 7, f'{t}: 4-7 static items'
    assert 2 <= len(e.get('terms', [])) <= 3, f'{t}: 2-3 terms'
    assert 3 <= len(e.get('ammo', [])) <= 6, f'{t}: 3-6 ammo items'
    n_sec = 0
    for k in ('static', 'terms', 'ammo'):
        for i in e[k]:
            assert i.get('text', '').strip(), f'{t}: empty {k} item'
            assert len(i['text'].split()) <= 35, f'{t}: {k} item over 35 words: {i["text"][:50]}'
            if k == 'ammo':
                assert i.get('tag') in AMMO, f'{t}: ammo tag must be one of {AMMO}'
                if i['tag'] == '[Diagram]':
                    continue
            u = i.get('url', '')
            assert u.startswith('https://') and (primary(u) or secondary(u) or is_note(u)), f'{t}: link not allowlisted: {u}'
            if is_note(u):
                assert i.get('note'), f'{t}: a Drive-notes link needs "note": "<file title>, p.N": {i["text"][:50]}'
            n_sec += secondary(u) and not primary(u)
    assert n_sec <= 2, f'{t}: at most 2 secondary links'
    tags = {i['tag'] for i in e['ammo']}
    assert len(tags) >= 3, f'{t}: ammo needs at least 3 different tags'
    L = e.get('links', {})
    assert 2 <= len(L.get('register', [])) <= 5, f'{t}: 2-5 register cross-links'
    for r in L['register']:
        assert r in names and r != sub, f'{t}: cross-link not a register subtopic: {r}'
    assert 1 <= len(L.get('papers', [])) <= 4, f'{t}: 1-4 paper/essay links'
    assert e.get('trap', '').strip() and len(e['trap'].split()) <= 50, f'{t}: trap needed, <=50 words'


def render(sub, base=None):
    e = (base if base is not None else load()).get(sub)
    if not e:
        return ''
    b = lambda i: f"• {(i.get('tag', '') + ' ') if i.get('tag') else ''}{i['text']}" + (f" {i['url']}" if i.get('url') else '')
    return '\n'.join(['[Static core]'] + [b(i) for i in e['static']]
                     + ['[Exact terms]'] + [b(i) for i in e['terms']]
                     + ['[Exam ammunition]'] + [b(i) for i in e['ammo']]
                     + ['[Cross-links] Register: ' + '; '.join(e['links']['register']),
                        '   Papers: ' + '; '.join(e['links']['papers']),
                        '[Prelims trap] ' + e['trap']])


def names():
    return set(json.load(open(BANK, encoding='utf-8')))


def main():
    cmd = sys.argv[1]
    if cmd == 'add':
        base, ns = load(), names()
        for sub, e in json.load(open(sys.argv[2], encoding='utf-8')).items():
            validate(sub, e, ns)
            base[sub] = dict(e, checked=date.today().isoformat())
        json.dump(base, open(PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('syllabus base subtopics:', len(base))
    elif cmd == 'check-file':            # validate a batch without writing (for parallel helpers)
        ns = names()
        d = json.load(open(sys.argv[2], encoding='utf-8'))
        for sub, e in d.items():
            validate(sub, e, ns)
        print('OK', len(d))
    elif cmd == 'check':
        ns = names()
        for sub, e in load().items():
            validate(sub, e, ns)
        print('OK', len(load()))
    elif cmd == 'missing':
        import csv
        have = load()
        subs = sorted({r[2].split(' › ')[-1] for p in sys.argv[2:] for r in list(csv.reader(open(p, encoding='utf-8')))[1:] if r[2]})
        miss = [s for s in subs if s not in have]
        print(len(miss), 'of', len(subs), 'missing'); print('\n'.join(miss))


if __name__ == '__main__':
    main()
