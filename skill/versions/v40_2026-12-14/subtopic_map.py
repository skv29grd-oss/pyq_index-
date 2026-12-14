r"""Subtopic -> Static DB micro-topic map and card rendering for the 'Subtopic Cards' tab (v38).

  python3 skill/subtopic_map.py candidates [CSV ...]   subtopics in the logs with no entry yet, grouped by syllabus line, with candidate micro-topics (JSON on stdout)
  python3 skill/subtopic_map.py add <file.json>        {"<subtopic>": ["POL-040", ...]}  (empty list = reviewed, no match)
  python3 skill/subtopic_map.py missing [CSV ...]      counts: mapped / reviewed-no-match / not yet reviewed
  python3 skill/subtopic_map.py check                  every mapped micro-topic exists and has cards

Data: data/subtopic_map.json = {"<subtopic>": {"mts": [...], "checked": "YYYY-MM-DD"}}.
Cards are read from data/static_db/cards.jsonl at build time (one source of truth, nothing copied).
A micro-topic on another syllabus line is allowed (e.g. water disputes under the dispute-redressal line map to POL-040).
Rule: map only if the micro-topic's cards would teach the static background of the subtopic. Wrong mapping shows wrong facts: when in doubt, leave the list empty.
"""
import csv, glob, json, os, re, sys, collections
from datetime import date

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
MAP = os.path.join(ROOT, 'data', 'subtopic_map.json')
CARDS = os.path.join(ROOT, 'data', 'static_db', 'cards.jsonl')
TMAP = os.path.join(ROOT, 'data', 'static_db', 'topic_map.json')

# slot order shown in the tab; analysis slots only for GS2/GS3 micro-topics that have them
PRELIMS_SLOTS = [('core', 'Core'), ('lens', 'Lens'), ('judgment', 'Judgment'), ('committee', 'Committee / report'),
                 ('data', 'Data'), ('example', 'Example'), ('trap', 'Prelims trap')]
MAINS_SLOTS = [('significance', 'Significance'), ('issues', 'Issues'), ('counterpoint', 'Counterpoint'),
               ('wayforward', 'Way forward'), ('quote', 'Quote'), ('crosslink', 'Cross-link')]
HIDE = {'contradicted', 'outdated'}          # never shown; fixed cards come back with a new status
MARK = {'official': '✓', 'analysis': '✓', 'disputed': '⚠'}   # anything else: '?'


def load_map():
    return json.load(open(MAP, encoding='utf-8')) if os.path.exists(MAP) else {}


def load_cards():
    by = collections.defaultdict(list)
    if os.path.exists(CARDS):
        for line in open(CARDS, encoding='utf-8'):
            if line.strip():
                c = json.loads(line)
                by[c['mt']].append(c)
    return by


def _host(u):
    m = re.match(r'https?://([^/]+)', u or '')
    return re.sub(r'^www\.', '', m.group(1).lower()) if m else ''


def _ref(c):
    us = [s['url'] for s in c.get('src', []) if s.get('url') and 'drive.google' not in s['url']]
    off = [u for u in us if _host(u).endswith(('.gov.in', '.nic.in', '.int', '.gov')) or _host(u) in ('un.org', 'prsindia.org', 'wto.org', 'imf.org')]
    if off:
        return ' ' + off[0]
    note = next((s['note'] for s in c.get('src', []) if s.get('note')), '')
    if us:
        return ' ' + us[0]
    return f' [Notes: {note}]' if note else ''


_TM = None
_ID = re.compile(r'\b[A-Z]{2,4}-\d{3}\b')


def short(mt):
    """Reader-facing name of a micro-topic (its title up to the first dash); ids never appear in the tab."""
    global _TM
    if _TM is None:
        _TM = json.load(open(TMAP, encoding='utf-8'))
    t = _TM.get(mt, {}).get('title')
    return t.split(' \u2014 ')[0] if t else mt


def deid(text):
    global _TM
    if _TM is None:
        _TM = json.load(open(TMAP, encoding='utf-8'))
    return _ID.sub(lambda m: short(m.group(0)) if m.group(0) in _TM else m.group(0), text)


def render(sub, mp=None, by=None, mains=True):
    """Return [(label, text)] rows for one subtopic: one bullet per card, verified mark first."""
    mp = mp if mp is not None else load_map()
    by = by if by is not None else load_cards()
    e = mp.get(sub)
    if not e or not e.get('mts'):
        return []
    mts = e['mts']
    rows = []
    for slot, label in PRELIMS_SLOTS + (MAINS_SLOTS if mains else []):
        bl = []
        for mt in mts:
            for c in by.get(mt, []):
                if c['slot'] != slot or c.get('verified') in HIDE:
                    continue
                tag = f'[{short(mt)}] ' if len(mts) > 1 else ''
                bl.append(f"{MARK.get(c.get('verified'), '?')} {tag}{deid(c['text'])}{_ref(c)}")
        if bl:
            rows.append((label, '\n'.join(bl)))
    return rows


def subtopics(csvs=None):
    """{subtopic: syllabus line} from the month CSVs (Syllabus Tag = Paper > Subject > Topic > Subtopic)."""
    csvs = csvs or sorted(glob.glob(os.path.join(ROOT, 'data', 'CA-PYQ Data *.csv')))
    out = {}
    for f in csvs:
        for r in csv.DictReader(open(f, encoding='utf-8', newline='')):
            t = (r.get('Syllabus Tag') or '').strip()
            if t:
                p = [x.strip() for x in t.split('›')]
                out[p[-1]] = (p[0], p[2] if len(p) > 2 else '')
    return out


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    tm = json.load(open(TMAP, encoding='utf-8'))
    by = load_cards()
    mp = load_map()
    if cmd == 'candidates':
        subs = subtopics(sys.argv[2:])
        lines = collections.defaultdict(lambda: {'subtopics': [], 'candidates': []})
        for k, v in tm.items():
            if k in by:
                lines[v['line']]['candidates'].append({'mt': k, 'title': v['title']})
        out = {}
        for s, (paper, line) in subs.items():
            if s in mp or line not in lines:
                continue
            out.setdefault(line, {'subtopics': [], 'candidates': lines[line]['candidates']})['subtopics'].append(s)
        json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    elif cmd == 'add':
        new = json.load(open(sys.argv[2], encoding='utf-8'))
        subs = subtopics()
        for s, mts in new.items():
            assert s in subs, f'subtopic not in any log: {s}'
            for mt in mts:
                assert mt in tm and mt in by, f'{s}: {mt} has no Static DB cards'
            mp[s] = {'mts': mts, 'checked': date.today().isoformat()}
        json.dump(mp, open(MAP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('subtopic map:', len(mp), 'entries,', sum(1 for e in mp.values() if e['mts']), 'mapped')
    elif cmd == 'missing':
        subs = subtopics(sys.argv[2:])
        withcards = {v['line'] for k, v in tm.items() if k in by}
        todo = [s for s, (p, l) in subs.items() if s not in mp and l in withcards]
        nocards = [s for s, (p, l) in subs.items() if l not in withcards]
        print(f"subtopics {len(subs)}: mapped {sum(1 for s in subs if mp.get(s, {}).get('mts'))}, reviewed-no-match {sum(1 for s in subs if s in mp and not mp[s]['mts'])}, "
              f"to review {len(todo)}, on lines with no Static DB cards {len(nocards)}")
        print('\n'.join(todo))
    elif cmd == 'check':
        for s, e in mp.items():
            for mt in e['mts']:
                assert mt in tm and mt in by, f'{s}: {mt} missing'
        print('OK', len(mp), 'entries')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
