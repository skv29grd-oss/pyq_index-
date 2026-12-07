# -*- coding: utf-8 -*-
"""CA-PYQ Match Log builder (v24: V&R column blank from 11 Nov 2026, recall bullets carry links; v23: V&R block carries page links; v22: Topic Register + High-Probability tabs; 13 columns; Master Log shows one sub-row per matched PYQ; rows store PYQ IDs).

Usage:
  python3 ca_pyq_build.py --logs day1.csv day2.csv ... --today TODAY.json \
      --out-xlsx "CA-PYQ Match Log.xlsx" --out-day-csv today_upload.csv

--logs     = the per-day logs exported from Drive as CSV (11-column schema below; header row required;
             day-sheets whose ninth header still reads 'Representative PYQ (excerpt)' are accepted).
TODAY.json = list of objects: date, topic, source, gs_area, tag, pyq_ids [list of PYQ IDs], match,
             note, prelims [list of str], mains [list of str, each starting with a [Tag]], vr_topic.
             v19 (rows from 4 Nov 2026): pyq_ids replaces years, papers and pyq_excerpt; the builder
             derives PYQ Years and Paper(s) from the IDs, stores the IDs (one per line) in the CSV and
             shows the full question text from --pyq-bank (pyq_bank.json written by load_pyq.py).
             Older JSON (years, papers, pyq_excerpt with full text) is still accepted.
             note holds the three tagged lines [Prelims 2027] / [Mains 2027] / [Link].
             v20 (rows from 4 Nov 2026): newspaper rows carry vr_facts [2-4 fact IDs from
             data/vr_pool.json, e.g. V0002.5] instead of vr_topic; column 13 is rendered from the pool.
Writes the formatted workbook (all days, locked design: Calibri 12 everywhere) and a Drive-safe CSV
of today's rows only. This script is the single source of truth for the look — never hand-format.
"""
import argparse, csv, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import syllabus_base as SB   # v28
import subtopic_map as SM    # v38
from collections import Counter, OrderedDict
from datetime import datetime, timedelta
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont

# Internal row order (index-stable since v6) + Syllabus Tag appended at index 12.
INTERNAL = ['Date', 'GS Area', 'Match', 'CA Topic / Headline', 'Prelims Recall (CSE 2027)',
            'Mains Recall (CSE 2027)', 'PYQ Years (all occurrences)', 'Paper(s)',
            'PYQ Excerpts (all, Prelims + Mains)', 'Relevance & Revision Note', 'Source',
            'V&R Recall (Vajiram & Ravi)', 'Syllabus Tag']
# Display / CSV order (v8): Syllabus Tag sits after GS Area.
HEAD = ['Date', 'GS Area', 'Syllabus Tag', 'Match', 'CA Topic / Headline', 'Prelims Recall (CSE 2027)',
        'Mains Recall (CSE 2027)', 'PYQ Years (all occurrences)', 'Paper(s)',
        'PYQ Excerpts (all, Prelims + Mains)', 'Relevance & Revision Note', 'Source',
        'V&R Recall (Vajiram & Ravi)']
PERM = [INTERNAL.index(h) for h in HEAD]
NEWSPAPER = ('The Hindu', 'Indian Express')
FONT, SZ = 'Calibri', 12
NAVY, SLATE = '1F3864', '44546A'
MATCH_FILL = {'Direct': 'C6EFCE', 'Thematic': 'FFF2CC', 'Emerging': 'E7E6E6'}
MATCH_INK = {'Direct': '145A32', 'Thematic': '7D6608', 'Emerging': '3B3838'}
BAND = ['FFFFFF', 'F2F6FB']
THIN = Side(style='thin', color='BFBFBF')
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
TOP = Alignment(vertical='top', wrap_text=True)
TOPC = Alignment(vertical='top', horizontal='center', wrap_text=True)

ID_RX = re.compile(r'^[PME]20\d\d-[A-Za-z0-9&-]+$')     # P2021-001, M2021-GS3-07, E2026-A1, P2012-MoH-Q13
NO_MATCH = 'No PYQ match in corpus'
PAPER_ORDER = ['Prelims', 'GS1', 'GS2', 'GS3', 'GS4', 'Essay']
BANK = {}                                            # filled from --pyq-bank

def id_lines(cell):
    """The PYQ IDs of a stored excerpt cell, or None if the cell holds text (rows before v19)."""
    ls = [l.strip() for l in str(cell or '').split('\n') if l.strip()]
    return ls if ls and all(ID_RX.match(l) for l in ls) else None

def bank_entry(k):
    if k not in BANK:
        raise SystemExit(f'PYQ ID not in the PYQ bank: {k} (run load_pyq.py; pass --pyq-bank)')
    return BANK[k]

def pyq_line(k):
    v = bank_entry(k)
    if v['exam'] == 'Prelims':
        return f"P {v['year']}: {v['text']}"
    return f"{v['paper']} {v['year']}" + (f" ({v['marks']})" if v['marks'] else '') + f": {v['text']}"

def expand(cell):
    """Stored cell -> excerpt text: IDs become 'P <year>: ...' / 'GS<n> <year> (<marks>): ...' lines."""
    ids = id_lines(cell)
    return '\n'.join(pyq_line(k) for k in ids) if ids else cell

def sort_ids(ids):
    return sorted(ids, key=lambda k: (bank_entry(k)['year'], PAPER_ORDER.index(bank_entry(k)['paper']), k))

def derive(ids):
    """PYQ Years and Paper(s) cells from the IDs ('—' when there is no match)."""
    yrs = sorted({bank_entry(k)['year'] for k in ids})
    pap = [p for p in PAPER_ORDER if any(bank_entry(k)['paper'] == p for k in ids)]
    return (', '.join(yrs) or '\u2014'), (' + '.join(pap) or '\u2014')

def F(**kw):
    return Font(name=FONT, size=SZ, **kw)

def fill(hex_):
    return PatternFill('solid', fgColor=hex_)

def bullets(xs):
    return '\n'.join('• ' + x.strip() for x in xs if x and x.strip())

def est_height(text, width):
    """Row height (pt) for wrapped Calibri-12 text in a column of given width."""
    cpl = max(8, int(width * 1.15))
    n = sum(max(1, math.ceil(len(seg) / cpl)) for seg in str(text or '').split('\n'))
    return min(409, n * 15.6 + 6)

def mains_rich(text):
    """Bold the [Tag] at the start of each Mains bullet."""
    rt = CellRichText()
    lines = str(text or '').split('\n')
    for i, line in enumerate(lines):
        m = re.match(r'^(•\s*)?(\[[^\]]+\])(.*)$', line)
        if m:
            rt.append(TextBlock(InlineFont(rFont=FONT, sz=SZ), m.group(1) or ''))
            rt.append(TextBlock(InlineFont(rFont=FONT, sz=SZ, b=True, color=NAVY), m.group(2)))
            rt.append(TextBlock(InlineFont(rFont=FONT, sz=SZ), m.group(3) + ('\n' if i < len(lines) - 1 else '')))
        else:
            rt.append(TextBlock(InlineFont(rFont=FONT, sz=SZ), line + ('\n' if i < len(lines) - 1 else '')))
    return rt

def load(log_paths, today_path):
    rows = []
    for log_path in log_paths or []:
        with open(log_path, newline='', encoding='utf-8') as f:
            r = list(csv.reader(f))
        hdr = [h.replace('Representative PYQ (excerpt)', 'PYQ Excerpts (all, Prelims + Mains)') for h in r[0]]
        assert set(hdr) <= set(INTERNAL) and hdr[:2] == ['Date', 'GS Area'], f'Unexpected header in {log_path}: {r[0]}'
        pos = {h: i for i, h in enumerate(hdr)}
        for x in r[1:]:
            if x and x[0].strip():
                rows.append([x[pos[h]] if h in pos and pos[h] < len(x) else '' for h in INTERNAL])
    if today_path:
        for o in json.load(open(today_path, encoding='utf-8')):
            if 'pyq_ids' in o:                       # v19
                ids = sort_ids(o['pyq_ids'])
                yrs, pap = derive(ids)
                exc = '\n'.join(ids) or NO_MATCH
            else:
                yrs, pap, exc = o['years'], o['papers'], o['pyq_excerpt']
            rows.append([o['date'], o['gs_area'], o['match'], o['topic'], bullets(o['prelims']),
                         bullets(o['mains']), yrs, pap, exc, o['note'], o['source'],
                         vr_text(o), o.get('tag', '')])
    seen, out = set(), []
    for x in rows:                                  # de-duplicate on date + topic start
        k = (x[0], x[3][:80])
        if k in seen:
            continue
        seen.add(k); out.append(x)
    order = {id(x): i for i, x in enumerate(out)}
    out.sort(key=lambda x: (x[0], -order[id(x)]), reverse=True)   # newest date first, original order within a date
    return out

def is_newspaper(o):
    return any(o.get('source', '').startswith(n) for n in NEWSPAPER)

VR_POOL = {}

def pool_fact(fid):
    if not VR_POOL:
        import os
        VR_POOL.update(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'vr_pool.json'),
                                      encoding='utf-8'))['pages'])
    k, _, n = fid.partition('.')
    if k not in VR_POOL or not n.isdigit() or not 1 <= int(n) <= len(VR_POOL[k]['facts']):
        raise SystemExit(f'V&R pool fact not found: {fid}')
    return VR_POOL[k], VR_POOL[k]['facts'][int(n) - 1]

def vr_search_url(sub):
    """v23: web search restricted to vajiramandravi.com for the subtopic words (always resolves)."""
    from urllib.parse import quote_plus
    words = re.sub(r'[\u2014\u2013,;:()]', ' ', sub)
    return 'https://www.google.com/search?q=' + quote_plus('site:vajiramandravi.com ' + ' '.join(words.split()))

def first_url(text):
    m = re.search(r'https://\S+', str(text or ''))
    return m.group(0) if m else None

def vr_text(o):
    """Column 13. v9 rows (with 'vr_topic'): syllabus base only, newspaper rows only.
    Rows written before v9 (no 'vr_topic') keep the old [CA] text from 'vr'."""
    if o['date'] >= '2026-11-11' or '2026-09-01' <= o['date'] < '2026-11-01':      # v24 (v26: also reworked Sept-Oct rows): V&R syllabus column retired; recall bullets carry their own links
        return ''
    dmy = o['date'][8:10] + '-' + o['date'][5:7] + '-' + o['date'][:4]
    if 'vr_facts' in o:                # v20: enriching facts picked from the V&R pool
        if not is_newspaper(o):
            return ''
        sub = o.get('tag', '').split(' \u203a ')[-1]
        if not o['vr_facts']:                 # v23: no pool page yet -> a V&R search link for the subtopic
            return f'[Syllabus base \u2013 {sub}] Not in the V&R pool yet. Find it on V&R: {vr_search_url(sub)}'
        got = [pool_fact(f) for f in o['vr_facts']]
        titles = list(dict.fromkeys(pg['title'] for pg, _ in got))
        urls = list(dict.fromkeys(pg['url'] for pg, _ in got))
        return (f"[Syllabus base \u2013 {sub}] (V&R: {'; '.join(titles)})\n" + bullets([f for _, f in got])
                + '\nV&R link: ' + ' ; '.join(urls))
    t = o.get('vr_topic')
    if t is None:                      # legacy rows (29-30 Oct 2026)
        v = o.get('vr')
        if isinstance(v, list):
            return bullets(v) if v else f'Not covered by V&R ({dmy})'
        return v or ''
    if not is_newspaper(o):
        return ''
    sub = o.get('tag', '').split(' \u203a ')[-1]
    if t.get('facts'):
        return f"[Syllabus base \u2013 {sub}] (V&R: {t.get('page', '')})\n" + bullets(t['facts'])
    return f'[Syllabus base \u2013 {sub}] No V&R topic page found'

PYQ_LINE = re.compile(r'^(?:(P)\s+(20\d\d)|(GS[1-4]|Essay)\s+(20\d\d)(?:\s*\(([^)]*)\))?)\s*:\s*(.*)$', re.S)

def split_pyqs(exc):
    """One entry per matched PYQ: (year, paper label, full question text). Lines that are not
    'P <year>:' / 'GS<n> <year> (<marks>):' (e.g. '+N more' in old rows) are kept as text-only entries."""
    out = []
    for line in [l.strip() for l in str(exc or '').split('\n') if l.strip()]:
        m = PYQ_LINE.match(line)
        if m and m.group(1):
            out.append((m.group(2), 'Prelims', m.group(6).strip()))
        elif m:
            out.append((m.group(4), m.group(3) + (f' ({m.group(5)} m)' if m.group(5) else ''), m.group(6).strip()))
        else:
            out.append(('', '', line))
    return out or [('', '', str(exc or ''))]

MATCH_RANK = {'Direct': 3, 'Thematic': 2, 'Emerging': 1}
PAPER_RX = re.compile(r'Prelims|GS[1-4]|Essay')
DIM = 'A6A6A6'

def topic_register(all_rows):
    """v22: one entry per Syllabus Tag across all logged months (tags exist from 31 Oct 2026).
    score = (distinct PYQ years + 1) x distinct CA dates; +1 keeps never-asked (Emerging) themes above zero."""
    reg = OrderedDict()
    for x in sorted(all_rows, key=lambda x: x[0], reverse=True):
        if x[12]:
            reg.setdefault(x[12], []).append(x)
    out = []
    for tag, items in reg.items():                  # items newest first
        parts = [p.strip() for p in tag.split('\u203a')]
        dates = sorted({x[0] for x in items}, reverse=True)
        yrs = sorted({y for x in items for y in re.findall(r'\b(20[0-2]\d)\b', x[6] or '')})
        paps = [p for p in PAPER_ORDER if any(p in PAPER_RX.findall(x[7] or '') for x in items)]
        best = max((x[2] for x in items), key=lambda m: MATCH_RANK.get(m, 0))
        vr = next((x[11] for x in items if x[11]), '')
        out.append({'tag': tag, 'line': ' \u203a '.join(parts[:3]), 'sub': parts[-1], 'dates': dates, 'yrs': yrs,
                    'paps': paps, 'best': best, 'score': (len(yrs) + 1) * len(dates), 'items': items, 'vr': vr})
    out.sort(key=lambda r: r['dates'][0], reverse=True)
    out.sort(key=lambda r: -r['score'])                # stable: score desc, then latest CA date desc
    return out

def mains_q(note):
    return next((l.strip() for l in str(note or '').split('\n') if l.strip().startswith('[Mains 2027]')), '')

def header_row(ws, r, labels, height=36):
    for j, v in enumerate(labels, 1):
        c = ws.cell(r, j, v)
        c.font = F(bold=True, color='FFFFFF'); c.fill = fill(NAVY); c.border = BOX
        c.alignment = Alignment(vertical='center', horizontal='center', wrap_text=True)
    ws.row_dimensions[r].height = height

def nice_date(d):
    try:
        return datetime.strptime(d, '%Y-%m-%d').strftime('%d %b %Y')
    except ValueError:
        return d

def build(rows, out_xlsx, all_rows=None):
    wb = Workbook()
    by_date = OrderedDict()
    for x in rows:
        by_date.setdefault(x[0], []).append(x)

    # ---------- Sheet 1: Revision Cards (phone-friendly, 2 columns) ----------
    ws = wb.active; ws.title = 'Revision Cards'
    ws.column_dimensions['A'].width = 20
    ws.column_dimensions['B'].width = 100
    ws.sheet_view.showGridLines = False
    r = 1
    for d, items in by_date.items():
        mix = Counter(x[2] for x in items)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
        c = ws.cell(r, 1, f"{nice_date(d)}   ·   {len(items)} items   ·   Direct {mix.get('Direct',0)}  |  Thematic {mix.get('Thematic',0)}  |  Emerging {mix.get('Emerging',0)}")
        c.font = F(bold=True, color='FFFFFF'); c.fill = fill(NAVY)
        c.alignment = Alignment(vertical='center', horizontal='left', indent=1)
        ws.row_dimensions[r].height = 26
        r += 1
        for n, x in enumerate(items, 1):
            date, area, match, topic, pre, mai, yrs, pap, exc, note, src, vr, tag = x
            card = [
                (f'#{n}  ·  {match}', topic, 'head'),
                ('Area · Source', f'{area}   ·   {src}', 'meta'),
            ] + ([('Syllabus', tag, 'tag')] if tag else []) + [
                ('PYQ years', f'{yrs}   —   {pap}', 'years'),
                ('Prelims recall', pre, 'pre'),
                ('Mains recall', mai, 'mains'),
            ] + [(('Prelims ' + yy) if pp == 'Prelims' else (f"{pp.split(' ')[0]} {yy}" + (' ' + pp.split(' ', 1)[1] if ' ' in pp else '')) if yy else 'PYQ', q, 'pyq') for yy, pp, q in split_pyqs(expand(exc))] + [
                ('Expected 2027 Qs', note, 'note'),
            ] + ([('V&R recall', vr, 'vr')] if vr else [])
            for label, val, kind in card:
                a, b = ws.cell(r, 1, label), ws.cell(r, 2)
                a.font = F(bold=True, color=SLATE); a.alignment = TOP
                a.border = Border(bottom=THIN); b.border = Border(bottom=THIN)
                b.alignment = TOP
                if kind == 'head':
                    a.fill = fill(MATCH_FILL.get(match, 'E7E6E6'))
                    a.font = F(bold=True, color=MATCH_INK.get(match, '3B3838'))
                    b.value = val; b.font = F(bold=True); b.fill = fill('EEF3FA')
                elif kind == 'mains':
                    b.value = mains_rich(val); b.font = F()
                elif kind == 'tag':
                    b.value = val; b.font = F(bold=True, color=SLATE)
                elif kind == 'years':
                    b.value = val; b.font = F(bold=True, color=NAVY)
                elif kind == 'pyq':
                    b.value = val; b.font = F(italic=True, color='404040')
                elif kind == 'vr':
                    b.value = val; b.font = F(); b.fill = fill('FFF7E6')
                    if first_url(val):
                        b.hyperlink = first_url(val)     # v23: click opens the V&R page or search
                elif kind == 'pre':
                    b.value = val; b.font = F(); b.fill = fill('F4F9F1')
                else:
                    b.value = val; b.font = F()
                ws.row_dimensions[r].height = max(est_height(val, 100), est_height(label, 20))
                r += 1
            ws.row_dimensions[r].height = 10     # spacer between cards
            r += 1
        r += 1
    ws.freeze_panes = 'A1'
    ws.sheet_properties.tabColor = NAVY
    ws.page_setup.orientation = 'portrait'
    ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    # ---------- Sheet 2: Master Log (filterable table) ----------
    wl = wb.create_sheet('Master Log')
    widths = {'A': 12, 'B': 18, 'C': 34, 'D': 11, 'E': 55, 'F': 55, 'G': 58, 'H': 22, 'I': 16, 'J': 62, 'K': 55, 'L': 18, 'M': 60}
    MAINS_C, MATCH_C, YRS_C, EXC_C = HEAD.index('Mains Recall (CSE 2027)') + 1, HEAD.index('Match') + 1, HEAD.index('PYQ Years (all occurrences)') + 1, HEAD.index('PYQ Excerpts (all, Prelims + Mains)') + 1
    NC = len(HEAD)
    for col, w in widths.items():
        wl.column_dimensions[col].width = w
    wl.append(HEAD)
    for c in wl[1]:
        c.font = F(bold=True, color='FFFFFF'); c.fill = fill(NAVY); c.border = BOX
        c.alignment = Alignment(vertical='center', horizontal='center', wrap_text=True)
    wl.row_dimensions[1].height = 36
    band = {d: BAND[i % 2] for i, d in enumerate(by_date)}
    KEYS = {1, 2, 3, MATCH_C}                       # repeated on every sub-row so filters keep whole items
    SUB = {YRS_C, YRS_C + 1, EXC_C}                  # one value per PYQ sub-row
    prev = None
    for x in rows:
        y = [x[k] for k in PERM]
        pyqs = split_pyqs(expand(x[8]))
        first = wl.max_row + 1
        for s_i, (yy, pp, q) in enumerate(pyqs):
            vals = []
            for j in range(1, NC + 1):
                if j in SUB:
                    vals.append({YRS_C: yy or y[j - 1] if len(pyqs) == 1 else yy,
                                 YRS_C + 1: pp or (y[j - 1] if len(pyqs) == 1 else ''), EXC_C: q}[j])
                elif j in KEYS or s_i == 0:
                    vals.append(None if j == MAINS_C else y[j - 1])
                else:
                    vals.append(None)
            wl.append(vals)
            i = wl.max_row
            if s_i == 0:
                wl.cell(i, MAINS_C).value = mains_rich(x[5])
                if first_url(x[11]):
                    wl.cell(i, NC).hyperlink = first_url(x[11])   # v23: column M link
            for j in range(1, NC + 1):
                c = wl.cell(i, j)
                c.font = F(); c.alignment = TOP; c.border = BOX; c.fill = fill(band[x[0]])
            for j in (1, 2, MATCH_C, YRS_C, YRS_C + 1):
                wl.cell(i, j).alignment = TOPC
            wl.cell(i, YRS_C).font = F(bold=True, color=NAVY)
            wl.cell(i, YRS_C + 1).font = F(bold=True, color=SLATE)
            wl.cell(i, EXC_C).font = F(italic=True, color='404040')
            wl.cell(i, 3).font = F(bold=True, color=SLATE) if s_i == 0 else F(color='A6A6A6')
            m = wl.cell(i, MATCH_C)
            if x[2] in MATCH_FILL:
                m.fill = fill(MATCH_FILL[x[2]]); m.font = F(bold=True, color=MATCH_INK[x[2]])
            if s_i > 0:
                for j in (1, 2):
                    wl.cell(i, j).font = F(color='A6A6A6')
            if s_i == 0 and prev is not None and x[0] != prev:
                for j in range(1, NC + 1):
                    wl.cell(i, j).border = Border(left=THIN, right=THIN, bottom=THIN, top=Side(style='medium', color=NAVY))
            if s_i == 0:
                wl.cell(i, 1).font = F(bold=(x[0] != prev))
            wl.row_dimensions[i].height = max(est_height(v, widths[chr(64 + j)]) for j, v in enumerate(vals, 1)
                                              if j in SUB or j in KEYS)
        last = wl.max_row
        if last > first:                            # merge the long item cells across its PYQ sub-rows
            for j in range(1, NC + 1):
                if j not in KEYS and j not in SUB:
                    wl.merge_cells(start_row=first, start_column=j, end_row=last, end_column=j)
        need = max(est_height(v, widths[chr(65 + k)]) for k, v in enumerate(y) if k + 1 not in SUB)
        have = sum(wl.row_dimensions[r].height for r in range(first, last + 1))
        if need > have:
            wl.row_dimensions[last].height = min(409, wl.row_dimensions[last].height + need - have)
        prev = x[0]
    wl.freeze_panes = 'E2'
    wl.auto_filter.ref = f'A1:M{wl.max_row}'
    wl.sheet_properties.tabColor = '2E75B6'
    wl.print_title_rows = '1:1'
    wl.page_setup.orientation = 'landscape'
    wl.page_setup.fitToWidth = 1; wl.page_setup.fitToHeight = 0
    wl.sheet_properties.pageSetUpPr.fitToPage = True

    # ---------- Sheet 3: Topic Register (v22): one row per syllabus subtopic, all months ----------
    reg = topic_register(all_rows if all_rows is not None else rows)
    wt = wb.create_sheet('Topic Register')
    tw = {'A': 8, 'B': 30, 'C': 34, 'D': 11, 'E': 22, 'F': 14, 'G': 16, 'H': 62, 'I': 55, 'J': 58, 'K': 70}
    for col, w in tw.items():
        wt.column_dimensions[col].width = w
    header_row(wt, 1, ['Score', 'Subtopic', 'Syllabus (Paper \u203a Subject \u203a Topic)', 'Best match', 'PYQ years (all items)',
                       'PYQ papers', 'CA dates', 'CA items (newest first)', 'Latest Prelims recall', 'Latest Mains recall',
                       'Syllabus base (static core, terms, exam ammunition, cross-links, trap)'])
    SBASE = SB.load()                    # v28
    for e in reg:
        lt = e['items'][0]
        vals = [e['score'], e['sub'], e['line'], e['best'], ', '.join(e['yrs']) or '\u2014', ' + '.join(e['paps']) or '\u2014',
                ', '.join(nice_date(d)[:6] for d in e['dates']),
                '\n'.join(f"{nice_date(x[0])[:6]} \u00b7 {x[2]} \u00b7 {x[3]}" for x in e['items']), lt[4], lt[5], SB.render(e['sub'], SBASE) or e['vr']]
        wt.append(vals)
        i = wt.max_row
        for j in range(1, 12):
            c = wt.cell(i, j); c.font = F(); c.alignment = TOPC if j in (1, 4, 6) else TOP; c.border = BOX
        wt.cell(i, 1).font = F(bold=True, color=NAVY)
        wt.cell(i, 2).font = F(bold=True, color=SLATE)
        wt.cell(i, 5).font = F(bold=True, color=NAVY)
        wt.cell(i, 10).value = mains_rich(lt[5])
        if e['best'] in MATCH_FILL:
            wt.cell(i, 4).fill = fill(MATCH_FILL[e['best']]); wt.cell(i, 4).font = F(bold=True, color=MATCH_INK[e['best']])
        wt.row_dimensions[i].height = max(est_height(v, tw[chr(64 + j)]) for j, v in enumerate(vals, 1))
    if not reg:
        wt.append(['', 'No tagged rows yet (the Syllabus Tag starts on 31 Oct 2026).'] + [''] * 9)
        for j in range(1, 12):
            wt.cell(2, j).font = F(); wt.cell(2, j).border = BOX
    wt.freeze_panes = 'C2'
    wt.auto_filter.ref = f'A1:K{wt.max_row}'
    wt.sheet_properties.tabColor = '548235'
    wt.page_setup.orientation = 'landscape'

    # ---------- Sheet 3b: Subtopic Cards (v38): one card per logged subtopic, from the Static DB via data/subtopic_map.json ----------
    wc = wb.create_sheet('Subtopic Cards')
    wc.column_dimensions['A'].width = 20; wc.column_dimensions['B'].width = 100
    wc.sheet_view.showGridLines = False
    SMAP, SCARDS = SM.load_map(), SM.load_cards()
    rc, shown, skipped = 1, 0, 0
    for e in reg:
        rows_ = SM.render(e['sub'], SMAP, SCARDS, mains=e['tag'].startswith(('GS2', 'GS3')))
        base = SB.render(e['sub'], SBASE)
        if not rows_ and not base:
            skipped += 1
            continue
        shown += 1
        wc.merge_cells(start_row=rc, start_column=1, end_row=rc, end_column=2)
        c = wc.cell(rc, 1, f"{e['sub']}   \u00b7   score {e['score']}   \u00b7   {e['best']}")
        c.font = F(bold=True, color='FFFFFF'); c.fill = fill(NAVY)
        c.alignment = Alignment(vertical='center', horizontal='left', indent=1, wrap_text=True)
        wc.row_dimensions[rc].height = max(26, est_height(c.value, 118))
        rc += 1
        card = [('Syllabus', e['tag'], 'tag'), ('PYQ years', f"{', '.join(e['yrs']) or chr(0x2014)}   \u2014   {' + '.join(e['paps']) or chr(0x2014)}", 'years')]
        card += [(lab, txt, 'slot') for lab, txt in rows_] + ([('Syllabus base', base, 'base')] if base else [])
        for label, val, kind in card:
            a, b = wc.cell(rc, 1, label), wc.cell(rc, 2, val)
            a.font = F(bold=True, color=SLATE); a.alignment = TOP
            a.border = Border(bottom=THIN); b.border = Border(bottom=THIN); b.alignment = TOP
            b.font = F(bold=True, color=SLATE) if kind == 'tag' else F(bold=True, color=NAVY) if kind == 'years' else F()
            if kind == 'base':
                b.fill = fill('FFF7E6')
            elif kind == 'slot' and label in ('Prelims trap',):
                b.fill = fill('FDECEA')
            elif kind == 'slot' and label in ('Significance', 'Issues', 'Counterpoint', 'Way forward', 'Quote', 'Cross-link'):
                b.fill = fill('F4F9F1')
            wc.row_dimensions[rc].height = max(est_height(val, 100), est_height(label, 20))
            rc += 1
        wc.row_dimensions[rc].height = 10
        rc += 2
    if not shown:
        wc.cell(1, 1, 'No static cards yet for the logged subtopics.').font = F()
    wc.freeze_panes = 'A1'
    wc.sheet_properties.tabColor = 'C55A11'
    wc.page_setup.orientation = 'portrait'
    print(f'Subtopic Cards: {shown} subtopics with static content, {skipped} without')

    # ---------- Sheet 4: High-Probability (7 days) (v22): weekly ranked themes ----------
    wq = wb.create_sheet('High-Probability (7 days)')
    end = max((x[0] for x in (all_rows if all_rows is not None else rows)), default='')
    try:
        start = (datetime.strptime(end, '%Y-%m-%d') - timedelta(days=6)).strftime('%Y-%m-%d')
    except ValueError:
        start = end
    week = [e for e in reg if any(start <= d <= end for d in e['dates'])][:15]
    wq.merge_cells(start_row=1, start_column=1, end_row=1, end_column=10)
    b = wq.cell(1, 1, f"Week {nice_date(start)} \u2013 {nice_date(end)}  \u00b7  top {len(week)} themes with CA this week  \u00b7  score = (PYQ years + 1) \u00d7 CA dates")
    b.font = F(bold=True, color='FFFFFF'); b.fill = fill('C55A11'); b.alignment = Alignment(vertical='center', horizontal='left', indent=1)
    wq.row_dimensions[1].height = 26
    qw = {'A': 7, 'B': 8, 'C': 30, 'D': 34, 'E': 11, 'F': 22, 'G': 16, 'H': 14, 'I': 60, 'J': 60}
    for col, w in qw.items():
        wq.column_dimensions[col].width = w
    header_row(wq, 2, ['Rank', 'Score', 'Subtopic', 'Syllabus (Paper \u203a Subject \u203a Topic)', 'Best match', 'PYQ years',
                       'CA dates (all)', 'This week', 'Latest headline', 'Latest [Mains 2027] question'])
    for n, e in enumerate(week, 1):
        lt = e['items'][0]
        vals = [n, e['score'], e['sub'], e['line'], e['best'], ', '.join(e['yrs']) or '\u2014',
                ', '.join(nice_date(d)[:6] for d in e['dates']),
                ', '.join(nice_date(d)[:6] for d in e['dates'] if start <= d <= end), lt[3], mains_q(lt[9])]
        wq.append(vals)
        i = wq.max_row
        for j in range(1, 11):
            c = wq.cell(i, j); c.font = F(); c.alignment = TOPC if j in (1, 2, 5) else TOP; c.border = BOX
        wq.cell(i, 2).font = F(bold=True, color=NAVY)
        wq.cell(i, 3).font = F(bold=True, color=SLATE)
        if e['best'] in MATCH_FILL:
            wq.cell(i, 5).fill = fill(MATCH_FILL[e['best']]); wq.cell(i, 5).font = F(bold=True, color=MATCH_INK[e['best']])
        wq.row_dimensions[i].height = max(est_height(v, qw[chr(64 + j)]) for j, v in enumerate(vals, 1))
    wq.freeze_panes = 'A3'
    wq.sheet_properties.tabColor = 'C55A11'

    # ---------- Sheet 5: PYQ Year Frequency ----------
    wf = wb.create_sheet('PYQ Year Frequency')
    yc, yd = Counter(), Counter()
    for x in rows:
        for y in set(re.findall(r'\b(20[12]\d)\b', x[6] or '')):
            yc[y] += 1
            if x[2] == 'Direct':
                yd[y] += 1
    wf.append(['PYQ Year', 'CA items linked', 'of which Direct', 'Bar'])
    for c in wf[1]:
        c.font = F(bold=True, color='FFFFFF'); c.fill = fill(NAVY); c.border = BOX
        c.alignment = Alignment(vertical='center', horizontal='center', wrap_text=True)
    mx = max(yc.values()) if yc else 1
    for y in sorted(yc):
        wf.append([y, yc[y], yd[y], '█' * max(1, round(yc[y] * 40 / mx))])
        i = wf.max_row
        for j in range(1, 5):
            c = wf.cell(i, j); c.font = F(); c.border = BOX
            c.alignment = Alignment(horizontal='center' if j < 4 else 'left', vertical='center')
        wf.cell(i, 4).font = F(color='2E75B6')
    wf.append([]); wf.append(['Match mix', 'Items'])
    hr = wf.max_row
    for j in (1, 2):
        wf.cell(hr, j).font = F(bold=True, color='FFFFFF'); wf.cell(hr, j).fill = fill(NAVY)
    for k in ('Direct', 'Thematic', 'Emerging'):
        wf.append([k, sum(1 for x in rows if x[2] == k)])
        i = wf.max_row
        wf.cell(i, 1).fill = fill(MATCH_FILL[k]); wf.cell(i, 1).font = F(bold=True, color=MATCH_INK[k])
        wf.cell(i, 2).font = F()
    for col, w in {'A': 14, 'B': 18, 'C': 16, 'D': 48}.items():
        wf.column_dimensions[col].width = w
    wf.freeze_panes = 'A2'
    wf.sheet_view.showGridLines = False
    wf.sheet_properties.tabColor = SLATE

    # ---------- Sheet 6: PYQ Bank (v19): every matched PYQ once, full text ----------
    wp = wb.create_sheet('PYQ Bank')
    used = OrderedDict()
    for x in rows:
        for k in id_lines(x[8]) or []:
            used.setdefault(k, []).append(x[0])
    wp.append(['PYQ ID', 'Paper', 'Year', 'Q', 'Marks', 'Full question', 'CA items', 'CA dates'])
    for c in wp[1]:
        c.font = F(bold=True, color='FFFFFF'); c.fill = fill(NAVY); c.border = BOX
        c.alignment = Alignment(vertical='center', horizontal='center', wrap_text=True)
    wp.row_dimensions[1].height = 36
    pw = {'A': 18, 'B': 10, 'C': 8, 'D': 10, 'E': 8, 'F': 90, 'G': 10, 'H': 30}
    for col, w in pw.items():
        wp.column_dimensions[col].width = w
    order = sorted(used, key=lambda k: (-len(used[k]), -int(bank_entry(k)['year']), PAPER_ORDER.index(bank_entry(k)['paper']), k))
    for k in order:
        v = bank_entry(k)
        dates = ', '.join(nice_date(d)[:6] for d in sorted(set(used[k]), reverse=True))
        wp.append([k, v['paper'], v['year'], v['q'], v['marks'] if v['exam'] == 'Mains' else '', v['text'], len(used[k]), dates])
    if not order:
        wp.append(['\u2014', '', '', '', '', 'No PYQ IDs in these rows: rows dated before 4 Nov 2026 keep the full question in the PYQ excerpt column.', '', ''])
    for i in range(2, wp.max_row + 1):
        for j in range(1, 9):
            c = wp.cell(i, j); c.font = F(); c.border = BOX; c.alignment = TOPC if j in (2, 3, 4, 5, 7) else TOP
        wp.cell(i, 1).font = F(bold=True, color=NAVY)
        wp.cell(i, 6).font = F(italic=True, color='404040')
        wp.row_dimensions[i].height = max(est_height(wp.cell(i, 6).value, pw['F']), est_height(wp.cell(i, 8).value, pw['H']))
    wp.freeze_panes = 'B2'
    wp.auto_filter.ref = f'A1:H{wp.max_row}'
    wp.sheet_properties.tabColor = '8497B0'

    # ---------- Sheet 7: How to Use ----------
    wh = wb.create_sheet('How to Use')
    guide = [
        ('What this is', ''),
        ('', "A running log matching each day's current affairs to every UPSC CSE PYQ year in which the same theme was asked (Prelims 2011-2026 and Mains GS1-GS4 2013-2026 from your GitHub PYQ corpus). Each item carries Prelims and Mains key points to recall for CSE 2027."),
        ('Tabs', ''),
        ('Revision Cards', 'Read-first view. One card per news item, newest day first; two columns so it reads on a phone without sideways scrolling.'),
        ('Master Log', 'The same data as a filterable table. Filter Match = Direct or a GS Area; sort by PYQ Years.'),
        ('Topic Register', 'Topic-wise Mains revision: one row per syllabus subtopic across all months (from 31 Oct 2026, when the Syllabus Tag starts). It grows with every CA date: all dates, every headline, all PYQ years and papers, the latest Prelims and Mains recall and the V&R syllabus base. Sorted by Score.'),
        ('Subtopic Cards', 'Static revision card per logged subtopic, same order as the Topic Register: Core, Lens, Judgment, Committee, Data, Example, Prelims trap and, for GS2/GS3, Significance, Issues, Counterpoint, Way forward, Quote, Cross-link, then the Syllabus base block. Cards come from the Static DB through data/subtopic_map.json. Marks: \u2713 verified against a primary source, ? not yet verified (check before relying on it), \u26a0 disputed. A subtopic with no static content yet is not shown.'),
        ('High-Probability (7 days)', 'The 15 highest-scoring subtopics that appeared in the last 7 days of the log. Score = (number of distinct PYQ years + 1) \u00d7 number of CA dates: often asked and keeps returning in the news = likely in 2027. The +1 keeps never-asked (Emerging) themes in the ranking.'),
        ('PYQ Year Frequency', 'How many logged items link to each PYQ year, and how many of those are Direct.'),
        ('PYQ Bank', 'Every past question matched in these rows, once: PYQ ID, paper, year, full text, how many CA items matched it and on which dates (most-matched first). From 4 Nov 2026 the data CSV stores PYQ IDs; the cards and Master Log show the full text from the bank.'),
        ('Card fields', ''),
        ('#n · Match', 'Direct = a PYQ asked this exact theme. Thematic = the item is a fresh example for a related PYQ. Emerging = not asked yet; high-probability for 2027.'),
        ('PYQ years', 'Every year the theme appeared, Prelims and Mains, with the papers.'),
        ('Prelims recall', 'Testable one-line facts: Acts and years, Articles, bodies, places, numbers.'),
        ('Mains recall', 'Answer-ready points, tagged [Intro data], [Issue], [Judgment], [Committee], [Way forward], [Counterpoint], [Ethics].'),
        ('PYQ excerpts', 'Every past question matched to the item, in full, one per year: P = Prelims, GS1-GS4 = Mains with marks. In the Master Log each PYQ is its own sub-row (year, paper, full question) under the item; the item cells are merged across its sub-rows, and Date, GS Area, Syllabus Tag and Match repeat (greyed) so filters keep whole items.'),
        ('Syllabus', 'Exact syllabus portion: Paper \u203a Subject \u203a Topic (official syllabus line) \u203a Subtopic. Filter the Master Log on it to revise topic-wise.'),
        ('V&R recall', "Syllabus base for newspaper items (from 31 Oct 2026): fixed syllabus theory on the item's topic and subtopic (Articles, Acts, institutions, concepts, judgments) from Vajiram & Ravi's syllabus pages, to remember in the exam; never the news itself. From 4 Nov 2026 picked from the V&R content pool. V&R's daily news facts are merged into the Prelims/Mains recall, like Next IAS and Drishti. Rows of 29-30 Oct 2026 show V&R daily facts here."),
        ('Expected 2027 Qs', 'How the examiner would use this item in 2027: one probable Prelims stem, one probable Mains question with paper and marks, and the PYQ years it extends. The two lines test different things by design.'),
        ('Revision routine', ''),
        ('Daily (10 min)', "Read today's cards: Prelims recall aloud, one Mains point per card in your own words."),
        ('Weekly', 'Master Log, filter Match = Direct: write intros using the [Intro data] points; attempt one [Mains 2027] question in full.'),
        ('Before a test', 'Filter by GS Area; revise the Prelims recall column and the [Prelims 2027] lines only.'),
        ('Daily run', 'Upload or drop the day\'s paper in UPSC Prep/Daily Newspaper/ and ask for the CA-PYQ match (skill: ca-pyq-daily-match).'),
    ]
    wh.append(['Field', 'Explanation'])
    for c in wh[1]:
        c.font = F(bold=True, color='FFFFFF'); c.fill = fill(NAVY)
    for a, b in guide:
        wh.append([a, b])
        i = wh.max_row
        wh.cell(i, 1).font = F(bold=True); wh.cell(i, 2).font = F()
        wh.cell(i, 1).alignment = TOP; wh.cell(i, 2).alignment = TOP
        if a and not b:
            for j in (1, 2):
                wh.cell(i, j).fill = fill('D9E2F3')
        wh.row_dimensions[i].height = est_height(b, 100)
    wh.column_dimensions['A'].width = 22; wh.column_dimensions['B'].width = 100
    wh.freeze_panes = 'A2'
    wh.sheet_view.showGridLines = False
    wh.sheet_properties.tabColor = 'A6A6A6'
    wb.save(out_xlsx)

def sheet_safe(v):
    """Google Sheets strips one leading apostrophe and evaluates =,+,- as formulas: guard them."""
    v = str(v)
    return "'" + v if v[:1] in ("'", '=', '+', '-') else v

def write_csv(rows, path):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        w.writerow(HEAD); w.writerows([[sheet_safe(x[k]) for k in PERM] for x in rows])

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--logs', nargs='*', default=[]); ap.add_argument('--today')
    ap.add_argument('--out-xlsx', required=True); ap.add_argument('--out-day-csv')
    ap.add_argument('--monthly-dir', help='also write one workbook per month: <dir>/CA-PYQ Match Log YYYY-MM.xlsx')
    ap.add_argument('--pyq-bank', default='pyq_bank.json', help='PYQ bank from load_pyq.py (needed for rows with PYQ IDs)')
    a = ap.parse_args()
    import os
    if os.path.exists(a.pyq_bank):
        BANK.update(json.load(open(a.pyq_bank, encoding='utf-8')))
    rows = load(a.logs, a.today)
    import glob, os
    repo_logs = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'CA-PYQ Data *.csv')))
    ALL = load(list(a.logs) + repo_logs, a.today)       # all months, for the Topic Register (duplicates dropped)
    build(rows, a.out_xlsx, ALL)
    if a.monthly_dir:
        import os
        os.makedirs(a.monthly_dir, exist_ok=True)
        for ym in sorted({x[0][:7] for x in rows}):
            month_rows = [x for x in rows if x[0][:7] == ym]
            build(month_rows, os.path.join(a.monthly_dir, f'CA-PYQ Match Log {ym}.xlsx'), [x for x in ALL if x[0][:7] <= ym])
            print('monthly:', ym, len(month_rows), 'rows')
    if a.today and a.out_day_csv:
        d = json.load(open(a.today, encoding='utf-8'))[0]['date']
        day = [x for x in rows if x[0] == d]
        write_csv(day, a.out_day_csv)
        chk = list(csv.reader(open(a.out_day_csv, newline='', encoding='utf-8')))
        assert len(chk) == len(day) + 1 and all(len(x) == len(HEAD) for x in chk), 'CSV round-trip failed'
        print('today CSV:', a.out_day_csv, len(day), 'rows,', len(open(a.out_day_csv, encoding='utf-8').read()), 'chars')
    print('workbook rows:', len(rows), '| by date:', sorted(Counter(x[0] for x in rows).items(), reverse=True),
          '| match:', dict(Counter(x[2] for x in rows)))
