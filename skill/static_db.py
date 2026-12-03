r"""Static DB tools (v30; v32: GS2/GS3 need Prelims + Mains slots). See skill/STATIC_DB.md.

  python3 pyq_index-/skill/static_db.py check          validate topic map, cards, ledger
  python3 pyq_index-/skill/static_db.py report         coverage % by paper and subject
  python3 pyq_index-/skill/static_db.py gaps [Subject] micro-topics with missing mandatory slots (Prelims)
  python3 pyq_index-/skill/static_db.py gaps [Subject] --mains-marks   list Mains pointers left for Phase 2
"""
import json, os, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, '..', 'data', 'static_db')
SLOTS_MIN = {'core': 3, 'lens': 1, 'judgment|committee': 1, 'data': 1, 'example': 1, 'trap': 1, 'pyq': 1}
SLOTS_MAINS = {'significance': 1, 'issues': 2, 'counterpoint': 1, 'wayforward': 2, 'quote': 1, 'crosslink': 1}   # Phase 2 (after Prelims 2027): not built now
MAINS_SLOTS = set(SLOTS_MAINS)
MAINS_NOW = {'GS2', 'GS3'}   # v32: GS2 + GS3 build Prelims + Mains cards now; other papers stay Phase 1 (Prelims) with mains_marks pointers
PRELIMS_SLOTS = {'core', 'lens', 'judgment', 'committee', 'data', 'example', 'trap', 'pyq'}
ALL_SLOTS = PRELIMS_SLOTS | MAINS_SLOTS


def _load(name, default):
    p = os.path.join(DB, name)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else default


def cards():
    p = os.path.join(DB, 'cards.jsonl')
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()] if os.path.exists(p) else []


def status(mains=False):
    tm = _load('topic_map.json', {})          # {mt_id: {"paper","subject","line","title","na": {slot: reason}}}
    have = defaultdict(lambda: defaultdict(int))
    for c in cards():
        have[c['mt']][c['slot']] += 1
    out = {}
    if not mains:
        tm = {k: v for k, v in tm.items() if v.get('phase', 1) == 1}   # Phase-2 skeleton (GS4/Essay) not counted now
    for mt, m in tm.items():
        need = dict(SLOTS_MIN, **(SLOTS_MAINS if (mains or m['paper'] in MAINS_NOW) else {}))
        miss = []
        for slot, n in need.items():
            got = sum(have[mt][s] for s in slot.split('|'))
            if got < n and not any(s in m.get('na', {}) for s in slot.split('|')):
                miss.append(slot)
        out[mt] = miss
    return tm, out


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'report'
    tm, st = status(mains='--mains' in sys.argv)
    if cmd == 'check':
        for c in cards():
            assert c['mt'] in tm, f"card for unknown micro-topic: {c['mt']}"
            assert c['slot'] in ALL_SLOTS, f"bad slot {c['slot']}"
            assert c['text'].strip() and len(c['text'].split()) <= 35, f"text empty or >35 words: {c['text'][:50]}"
            assert c.get('src'), f"card needs a source: {c['text'][:50]}"
            assert c['slot'] in PRELIMS_SLOTS or tm[c['mt']]['paper'] in MAINS_NOW or '--mains' in sys.argv, f"{c['mt']}: Mains slot '{c['slot']}' allowed now only for GS2/GS3; record a mains_marks pointer instead"
        for mt, m in tm.items():
            for mk in m.get('mains_marks', []):
                assert set(mk) <= {'slot', 'note', 'url'} and mk.get('slot') in MAINS_SLOTS and mk.get('note'), f"{mt}: mains_marks entries are pointers only: slot + note (+url)"
        print('OK', len(tm), 'micro-topics,', len(cards()), 'cards')
    elif cmd == 'report':
        agg = defaultdict(lambda: [0, 0])
        for mt, m in tm.items():
            k = f"{m['paper']} › {m['subject']}"
            agg[k][1] += 1; agg[k][0] += not st[mt]
        tot = [sum(v[0] for v in agg.values()), sum(v[1] for v in agg.values())]
        for k, (a, b) in sorted(agg.items()):
            print(f'{k:45s} {a:4d}/{b:<4d} {100*a/b:5.1f}%')
        print(f"{'TOTAL':45s} {tot[0]:4d}/{tot[1]:<4d} {100*tot[0]/max(tot[1],1):5.1f}%")
        print('(GS2/GS3 count as complete only with Prelims + Mains slots, v32)')
        marks = sum(len(m.get('mains_marks', [])) for m in tm.values())
        print(f'Mains phase 2: {marks} pointers marked (no cards yet)')
        led = _load('file_ledger.json', {})
        if led:
            n = sum(1 for v in led.values() if v.get('status') in ('done', 'duplicate'))
            print(f'Note files processed: {n}/{len(led)}')
    elif cmd == 'gaps':
        subj = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else None
        if '--mains-marks' in sys.argv:
            for mt, m in tm.items():
                for mk in m.get('mains_marks', []):
                    if not subj or m['subject'] == subj:
                        print(mt, '|', mk['slot'], '|', mk['note'])
            return
        for mt, miss in st.items():
            if miss and (not subj or tm[mt]['subject'] == subj):
                print(mt, '|', tm[mt]['title'], '| missing:', ', '.join(miss))


if __name__ == '__main__':
    main()
