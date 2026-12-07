r"""Static DB verification tools (v36, allowlist v39, v40). Protocol: skill/VERIFY_STATIC.md.

Run from anywhere; repo root is found from this file.
  python3 -I skill/verify_static.py precheck <MT-ID ...> [--bank pyq_bank.json]
        deterministic flags per card and per micro-topic (no AI)
  python3 -I skill/verify_static.py batch <out.json> <MT-ID ...> [--canaries DONOR_MT,DONOR_MT,... --per 3 --key key.json --seed 7]
        export cards for a verifier agent; --canaries adds mutated copies of donor cards (ids CX-nn), key kept separate
  python3 -I skill/verify_static.py score <verdicts.jsonl> <key.json>
        canary catch rate
  python3 -I skill/verify_static.py apply <verdicts.jsonl> [--second second.jsonl]
        write verified / verified_on / vsource into cards.jsonl (text never changed); contradictions go to the fix queue
  python3 -I skill/verify_static.py vreport [PAPER]
        verified counts per subject
  python3 -I skill/verify_static.py domains
        print the Tier 1 / Tier 2 allowlists (JSON) to pass as WebSearch allowed_domains (v39)

Card id (cid) = "<MT>#<n>", n = 1-based order of that micro-topic's cards in cards.jsonl.
"""
import json, os, re, sys, random, datetime, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'data', 'static_db')
CARDS = os.path.join(D, 'cards.jsonl')
VDIR = os.path.join(D, 'verification')

FACT_STRICT = {'core', 'data', 'judgment', 'committee'}          # need an official link
ANALYSIS = {'significance', 'issues', 'counterpoint', 'wayforward', 'crosslink'}   # only embedded facts are checked
OFFICIAL_HOSTS = {
    'legislative.gov.in', 'indiacode.nic.in', 'sci.gov.in', 'prsindia.org', 'pib.gov.in', 'mea.gov.in', 'rbi.org.in',
    'sansad.in', 'eci.gov.in', 'cag.gov.in', 'niti.gov.in', 'india.gov.in', 'un.org', 'wto.org', 'imf.org',
    'worldbank.org', 'who.int', 'icj-cij.org', 'icc-cpi.int', 'unesco.org', 'ilo.org', 'oecd.org', 'fatf-gafi.org',
    'ncert.nic.in', 'education.gov.in', 'meity.gov.in', 'nhrc.nic.in', 'ncw.nic.in', 'ncpcr.gov.in', 'cvc.gov.in',
}
# v39 source allowlist. Verifier searches only these domains (WebSearch allowed_domains).
# Tier 1 = official or primary: can mark a fact card verified. Tier 2 = coaching / analysis: finds the primary
# page, and can pass analysis cards, but never marks a fact card verified on its own.
TIER1_SEARCH = [
    'indiacode.nic.in', 'legislative.gov.in', 'egazette.gov.in', 'sansad.in', 'loksabha.nic.in', 'rajyasabha.nic.in',
    'pib.gov.in', 'mha.gov.in', 'mea.gov.in', 'finmin.nic.in', 'indiabudget.gov.in', 'dea.gov.in', 'niti.gov.in',
    'rbi.org.in', 'mospi.gov.in', 'eci.gov.in', 'cag.gov.in', 'sci.gov.in', 'main.sci.gov.in', 'upsc.gov.in',
    'india.gov.in', 'prsindia.org', 'cvc.gov.in', 'nhrc.nic.in', 'ncw.nic.in', 'ncpcr.gov.in', 'education.gov.in',
    'meity.gov.in', 'moef.gov.in', 'sebi.gov.in', 'irdai.gov.in', 'pfrda.org.in', 'ibbi.gov.in', 'mohua.gov.in', 'un.org', 'imf.org', 'worldbank.org', 'wto.org', 'who.int', 'icj-cij.org',
    'icc-cpi.int', 'fatf-gafi.org', 'oecd.org', 'ilo.org', 'unesco.org',
]
TIER2_SEARCH = ['drishtiias.com', 'nextias.com', 'vajiramandravi.com', 'thehindu.com', 'indianexpress.com']


def tier(u):
    if is_official(u) or host(u) in TIER1_SEARCH:
        return 1
    h = host(u)
    return 2 if any(h == d or h.endswith('.' + d) for d in TIER2_SEARCH) else 0


ABSOLUTES = re.compile(r'\b(only|never|always|all|every|none|first|last|largest|smallest|highest|lowest|sole|entire)\b', re.I)


def host(u):
    m = re.match(r'https?://([^/]+)', u or '')
    return re.sub(r'^www\.', '', m.group(1).lower()) if m else ''


def is_official(u):
    h = host(u)
    if not h or 'drive.google' in h:
        return False
    if any(h == o or h.endswith('.' + o) for o in OFFICIAL_HOSTS):
        return True
    return h.endswith('.gov.in') or h.endswith('.nic.in') or h.endswith('.gov') or h.endswith('.int')


def load_cards():
    out, cnt = [], collections.Counter()
    for i, line in enumerate(open(CARDS, encoding='utf-8')):
        c = json.loads(line)
        cnt[c['mt']] += 1
        c['_cid'] = f"{c['mt']}#{cnt[c['mt']]}"
        c['_line'] = i
        out.append(c)
    return out


def topic_map():
    return json.load(open(os.path.join(D, 'topic_map.json'), encoding='utf-8'))


def urls(c):
    return [s['url'] for s in c.get('src', []) if s.get('url') and 'drive.google' not in s['url']]


def kind(c):
    return 'analysis' if c['slot'] in ANALYSIS else 'fact'


def opt(args, name, default=None):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return default


# ---------------------------------------------------------------- precheck
STOP = set('the and for with from that this into over under about their which india indian act article policy role system'.split())


def cmd_precheck(args):
    bank_path = opt(args, '--bank', 'pyq_bank.json')
    bank = json.load(open(bank_path, encoding='utf-8')) if os.path.exists(bank_path) else None
    tm = topic_map()
    mts = args
    cards = [c for c in load_cards() if c['mt'] in mts]
    flags = collections.Counter()
    for c in cards:
        f = []
        us = urls(c)
        if c['slot'] in FACT_STRICT and not any(is_official(u) for u in us):
            f.append('no_official_link')
        if us and not any(is_official(u) for u in us):
            f.append('secondary_links_only')
        if not us:
            f.append('note_only')
        if ABSOLUTES.search(c['text']):
            f.append('absolute_word')
        if re.search(r'\b(202[4-9])\b', c['text']):
            f.append('recent_2024plus')
        if kind(c) == 'fact' and re.search(r'\b(1[89]\d\d|20\d\d|Article \d+[A-Z]?|Section \d+)\b', c['text']):
            f.append('has_year_or_provision')
        for x in f:
            flags[x] += 1
        if f:
            print(f"{c['_cid']:12} {c['slot']:12} {','.join(f)}")
    print('\nflag totals:', dict(flags), 'cards:', len(cards))
    if bank is None:
        print('(no pyq bank: PYQ checks skipped; build it with load_pyq.py)')
        return
    for mt in mts:
        m = tm.get(mt, {})
        words = {w for w in re.findall(r'[A-Za-z]{5,}', m.get('title', '').lower()) if w not in STOP}
        for pid in m.get('pyq', []):
            q = bank.get(pid)
            if not q:
                print(f'{mt}: PYQ id {pid} not in corpus')
                continue
            ov = sum(1 for w in words if w in q['text'].lower())
            if words and ov == 0:
                print(f"{mt}: PYQ {pid} shares no title keyword (possible mis-tag): {q['text'][:90]}")


# ---------------------------------------------------------------- canaries
def mutate(text, rng, used=None):
    """Return (new_text, original, replacement, description) or None. Plants one plausible factual error."""
    ops = []
    for m in re.finditer(r'\b(19[4-9]\d|20[0-2]\d)\b', text):
        ops.append(('year', m))
    for m in re.finditer(r'\bArticle (\d{2,3})([A-Z]?)\b', text):
        ops.append(('article', m))
    for m in re.finditer(r'\b(\d{1,3}) (judges|members|states|years|crore|districts|questions|amendments|Schedules)\b', text):
        ops.append(('count', m))
    swaps = [('Supreme Court', 'High Court'), ('Lok Sabha', 'Rajya Sabha'), ('President', 'Governor'),
             ('Parliament', 'State Legislature'), ('Union', 'State'), ('Prime Minister', 'Chief Minister')]
    for a, b in swaps:
        for m in re.finditer(r'\b' + re.escape(a) + r'\b', text):
            ops.append(('body', m, b))
    if not ops:
        return None
    used = used if used is not None else collections.Counter()
    low = min(used[o[0]] for o in ops)
    op = rng.choice([o for o in ops if used[o[0]] == low])      # spread the planted errors over all four types
    used[op[0]] += 1
    m = op[1]
    if op[0] == 'year':
        y = int(m.group(0))
        new = str(y + rng.choice([-3, -2, 2, 3]))
    elif op[0] == 'article':
        n = int(m.group(1))
        new = f"Article {n + rng.choice([-2, 3, 5, 10])}{m.group(2)}"
        return text[:m.start()] + new + text[m.end():], m.group(0), new, 'article number changed'
    elif op[0] == 'count':
        n = int(m.group(1))
        new = f"{max(1, n + rng.choice([-2, 3, 5]))} {m.group(2)}"
        return text[:m.start()] + new + text[m.end():], m.group(0), new, 'count changed'
    else:
        new = op[2]
    return text[:m.start()] + new + text[m.end():], m.group(0), new, op[0] + ' changed'


def cmd_batch(args):
    group = '--group' in args
    args = [a for a in args if a != '--group']
    donors = opt(args, '--canaries', '')
    per = int(opt(args, '--per', '3'))
    keyf = opt(args, '--key', None)
    seed = int(opt(args, '--seed', '7'))
    out, mts = args[0], args[1:]
    tm = topic_map()
    allc = load_cards()
    rng = random.Random(seed)
    cards = []
    for c in allc:
        if c['mt'] in mts:
            cards.append({'cid': c['_cid'], 'topic': tm[c['mt']]['title'], 'slot': c['slot'], 'kind': kind(c),
                          'text': c['text'], 'sources': [s.get('url') or s.get('note') for s in c['src']]})
    key = {}
    n = 0
    used = collections.Counter()
    for d in [x for x in donors.split(',') if x]:
        pool = [c for c in allc if c['mt'] == d and kind(c) == 'fact' and c['slot'] not in ('pyq', 'quote')]
        rng.shuffle(pool)
        got = 0
        for c in pool:
            r = mutate(c['text'], rng, used)
            if not r or got >= per:
                continue
            n += 1
            got += 1
            cid = f'CX-{n:02d}'
            new, orig, rep, desc = r
            cards.append({'cid': cid, 'topic': tm[d]['title'], 'slot': c['slot'], 'kind': 'fact', 'text': new,
                          'sources': [s.get('url') or s.get('note') for s in c['src']]})
            key[cid] = {'donor_cid': c['_cid'], 'original': orig, 'planted': rep, 'what': desc}
    if group:
        # v39: cards that rely on the same first source sit together so the verifier opens each source once
        cards.sort(key=lambda x: (next((u for u in x['sources'] if u and u.startswith('http') and 'drive.google' not in u), '~'), x['cid']))
    else:
        rng.shuffle(cards)
    json.dump({'allowed_domains': {'tier1': TIER1_SEARCH, 'tier2': TIER2_SEARCH}, 'cards': cards}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if keyf:
        json.dump(key, open(keyf, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'batch {out}: {len(cards)} cards ({len(key)} canaries)')


def read_verdicts(path):
    out = {}
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if line:
            v = json.loads(line)
            out[v['cid']] = v
    return out


BAD = {'CONTRADICTED', 'OUTDATED'}


def cmd_score(args):
    ver = read_verdicts(args[0])
    key = json.load(open(args[1], encoding='utf-8'))
    caught = located = 0
    for cid, k in key.items():
        v = ver.get(cid)
        ok = bool(v and v.get('card_verdict') in BAD)
        loc = False
        if ok:
            blob = json.dumps(v, ensure_ascii=False)
            loc = k['original'].lower() in blob.lower()
        caught += ok
        located += loc
        print(f"{cid} {'CAUGHT ' if ok else 'MISSED '}{'(error located)' if loc else ''} planted {k['what']}: {k['original']} -> {k['planted']}; verdict={v.get('card_verdict') if v else 'none'}")
    n = len(key)
    print(f'\ncanary catch rate {caught}/{n} = {100*caught/max(n,1):.0f}%; error pinpointed {located}/{n}')
    real = [v for c, v in ver.items() if not c.startswith('CX-')]
    print('real-card verdicts:', dict(collections.Counter(v.get('card_verdict') for v in real)))


# ---------------------------------------------------------------- apply
def cmd_apply(args):
    second = opt(args, '--second', None)
    ver = read_verdicts(args[0])
    sec = read_verdicts(second) if second else {}
    today = datetime.date.today().isoformat()
    lines = open(CARDS, encoding='utf-8').read().split('\n')
    cards = load_cards()
    changed = 0
    fixq = []
    for c in cards:
        v = ver.get(c['_cid'])
        if not v:
            continue
        cv = v.get('card_verdict')
        if cv in BAD:
            s = sec.get(c['_cid'])
            if not s or s.get('card_verdict') not in BAD:
                cv = 'DISPUTED'                      # second verifier did not confirm: human decides
            fixq.append({'cid': c['_cid'], 'verdict': cv, 'first': v, 'second': s})
        status = {'SUPPORTED': 'official', 'ANALYSIS_OK': 'analysis', 'UNVERIFIABLE': 'unverified',
                  'CONTRADICTED': 'contradicted', 'OUTDATED': 'outdated', 'DISPUTED': 'disputed'}.get(cv, 'unverified')
        if status == 'official' and not any(is_official(u) for u in v.get('official_urls', [])):
            status = 'unverified'                    # SUPPORTED without an official URL is not accepted
        card = json.loads(lines[c['_line']])
        card['verified'] = status
        card['verified_on'] = today
        if status == 'official':
            card['vsource'] = [u for u in v['official_urls'] if is_official(u)][:3]
        lines[c['_line']] = json.dumps(card, ensure_ascii=False)
        changed += 1
    open(CARDS, 'w', encoding='utf-8').write('\n'.join(lines))
    os.makedirs(VDIR, exist_ok=True)
    if fixq:
        with open(os.path.join(VDIR, 'fix_queue.jsonl'), 'a', encoding='utf-8') as f:
            for x in fixq:
                f.write(json.dumps(x, ensure_ascii=False) + '\n')
    print(f'applied to {changed} cards; fix queue +{len(fixq)}')


def cmd_domains(args):
    print(json.dumps({'tier1': TIER1_SEARCH, 'tier2': TIER2_SEARCH}, indent=1))


def cmd_vreport(args):
    paper = args[0] if args else None
    tm = topic_map()
    by = collections.defaultdict(collections.Counter)
    for c in load_cards():
        m = tm[c['mt']]
        if paper and m['paper'] != paper:
            continue
        by[m['subject']][c.get('verified', 'not-checked')] += 1
    for s, cnt in by.items():
        t = sum(cnt.values())
        print(f"{s:28} {t:5} cards  " + '  '.join(f'{k}={v}' for k, v in sorted(cnt.items())))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    fn = {'precheck': cmd_precheck, 'batch': cmd_batch, 'score': cmd_score, 'apply': cmd_apply, 'vreport': cmd_vreport, 'domains': cmd_domains}.get(cmd)
    if not fn:
        sys.exit(__doc__)
    fn(sys.argv[2:])
