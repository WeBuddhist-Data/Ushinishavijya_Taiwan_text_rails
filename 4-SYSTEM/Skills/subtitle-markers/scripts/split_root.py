"""Mark subtitle cut points inside long segments of a root text (subtitle-markers skill, step 2). Any script.

A segment runs from the previous ^id tag or heading to its ^id tag and may span lines. Segments wider than --max
columns get ' ↩️' at the end of each piece; pieces aim for --min..--max columns and cut at the strongest break
available: sentence ends, then ; : –, then commas, elisions, line ends, list commas (、), word gaps; never inside a
word, and inside parentheses only when nothing else fits. Where a cut may go and how wide a piece is are the same for every script (breaks.py): word gaps where the
script has spaces, after punctuation where it has none (Chinese 。，、, Tibetan ། ། …), and line ends. Columns count a
wide (CJK) character as two and a combining mark as none. Removing every ' ↩️' restores the input; the file's line
ends (LF or CRLF) are kept.

A piece wider than --max is left only where there is no cut point at all (one unbreakable stretch); the summary
lists them.

A profile with 'lines' (breaks.PROFILES, e.g. zh) treats a segment of several lines as line-structured verse: a
single stanza stays whole, cuts fall only at line ends (inside a line only when that line alone is wider than the
maximum, i.e. prose), on stanza boundaries (every 'stanza' lines, a short header line such as 嗡 not counted), and a
sentence end beats a comma. Lines set apart by internal space runs (mantras, spaced half-lines) use the 'spaced'
settings.

usage: split_root.py <root.md> <out.md> [--min 90] [--max 120] [--lang pi]
  --min/--max: default from the profile, else 90/120.  --lang: the language profile (default: the file's lang_tag)."""
import re, sys, argparse, json
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import breaks as B

ap = argparse.ArgumentParser(description="Insert ' ↩️' subtitle break markers into long segments of a root text.")
ap.add_argument('src'); ap.add_argument('dst')
ap.add_argument('--min', type=int, help="preferred minimum piece width, columns (default: the profile's, else 90)")
ap.add_argument('--max', type=int, help="hard maximum piece width, columns (default: the profile's, else 120)")
ap.add_argument('--lang', help="language profile (default: the file's lang_tag)")
a = ap.parse_args()
text, NL = B.read(a.src)
PROF = B.profile(a.lang or B.lang_tag(text))
MIN = a.min if a.min is not None else PROF.get('min', 90)
MAX = a.max if a.max is not None else PROF.get('max', 120)
MARK = B.MARK
LP = PROF.get('lines')
SPACED = re.compile(r'\S {2,}\S')
lines = text.split('\n')
FN = B.FN
SID = re.compile(r'\s*\^[A-Za-z0-9-]+\s*$')
LABEL = re.compile(r'^\(\w+\)$')
COST = {'S': 0, ';': 2, 'D': 3, 'E': 7, ',': 9, 'c': 15}


def cut_cost(prev, nxt, eol):
    """Cost of a cut after prev (None: no cut there)."""
    if eol:
        return 0 if B.kind(prev, True, PROF) in 'SE' else 2
    if not B.can_start(nxt):
        return None
    p = FN.sub('', prev)
    if LABEL.match(p):
        return None
    k = B.kind(prev, False, PROF)
    if k in COST:
        return COST[k]
    if p in PROF.get('particles', ()):
        return 20
    return 40


out = list(lines); stats = [0, 0]; chunks = []; over = []


def verse_cuts(idxs, toks, L):
    """Line-structured verse (profile 'lines'). -> None when a line alone is wider than the maximum (prose: the
    token-level split applies), else the cut points as token counts (an empty list keeps the segment whole).

    A piece is a run of whole lines: at most 'stanza' lines (a short header line such as 嗡 rides with the first
    piece) and at most 'max' columns; pieces as even as possible; a sentence end (。！？) at a line end is the
    preferred cut. A segment of at most whole = (columns, lines) stays whole unless a sentence ends inside it."""
    lw, last = {}, {}
    for g, ((li, _, _, _), w) in enumerate(zip(toks, L)):
        lw[li] = lw.get(li, 0) + w; last[li] = g
    bodies = [SID.sub('', lines[li]).strip() for li in idxs]
    spaced = sum(1 for t in bodies if SPACED.search(t)) * 2 >= len(bodies)
    R = dict(LP, **LP['spaced']) if spaced and 'spaced' in LP else LP
    maxw, cap = R.get('max', MAX), R['stanza']
    if any(lw[li] > maxw for li in idxs):
        return None
    ends = [B.kind(toks[last[li]][2], True, PROF) for li in idxs]
    head = 1 if len(idxs) > 1 and lw[idxs[0]] <= LP.get('header_max', 0) else 0
    ww, wn = R['whole']
    if sum(L) <= ww and len(idxs) <= wn and 'S' not in ends[:-1]:
        return []
    n = len(idxs); INF = 1e9
    best = [INF] * (n + 1); back = [0] * (n + 1); best[0] = 0
    for j in range(1, n + 1):
        bonus = 0 if j == n else {'S': -6, ';': -3}.get(ends[j - 1], 0)
        for i in range(j - 1, -1, -1):
            k = j - i - (head if i == 0 else 0)          # verse lines in the piece
            w = sum(lw[idxs[x]] for x in range(i, j))
            if (k > cap or w > maxw) and j - i > 1:
                break
            if best[i] >= INF: continue
            c = best[i] + 10 + 2 * (cap - max(k, 0)) ** 2 + bonus
            if c < best[j]: best[j] = c; back[j] = i
    if best[n] >= INF:
        return None
    j = n; cuts = []
    while j > 0:
        j = back[j]
        if j > 0: cuts.append(last[idxs[j - 1]] + 1)
    return sorted(cuts)


def process(idxs):
    toks = []   # (line, atom index, text, eol)
    parts = {}
    for li in idxs:
        l = lines[li]; m = SID.search(l)
        body, tail = (l[:m.start()], l[m.start():]) if m else (l.rstrip(' '), l[len(l.rstrip(' ')):])
        ats = B.atoms(body); parts[li] = [ats, tail]
        for k, (t, _) in enumerate(ats):
            toks.append((li, k, t, k == len(ats) - 1))
    n = len(toks); L = [B.width(t[2]) for t in toks]
    depth, d = [], 0                 # inside ( ) or （ ）: a cut there splits a note or an aside (+30)
    for t in toks:
        d = max(0, d + t[2].count('(') + t[2].count('（') - t[2].count(')') - t[2].count('）')); depth.append(d)
    maxw = MAX
    vc = verse_cuts(idxs, toks, L) if LP and len(idxs) > 1 else None
    if vc is not None:
        prev = 0
        for c in vc + [n]:
            chunks.append(sum(L[prev:c])); prev = c
            if c < n:
                li, k, _, _ = toks[c - 1]; parts[li][0][k][0] += MARK; stats[1] += 1
        if vc:
            stats[0] += 1
            for li in idxs: out[li] = B.join(parts[li][0]) + parts[li][1]
        return
    if sum(L) <= maxw:
        chunks.append(sum(L)); return
    INF = 1e9; best = [INF] * (n + 1); back = [0] * (n + 1); best[0] = 0
    scale = MIN / 9
    for j in range(1, n + 1):
        if j < n:
            c = cut_cost(toks[j - 1][2], toks[j][2], toks[j - 1][3])
            if c is None:
                continue
            if depth[j - 1] > 0:
                c += 30
        else:
            c = 0
        ln = 0
        for i in range(j - 1, -1, -1):
            ln += L[i]
            if ln > maxw and i < j - 1: break
            if best[i] >= INF: continue
            cost = best[i] + 4 + c + (((MIN - ln) / scale) ** 2 * 3 if ln < MIN else 0)
            if cost < best[j]: best[j] = cost; back[j] = i
    if best[n] >= INF:            # no way to stay under --max: cut wherever possible, longest stretches as they are
        for j in range(1, n + 1):
            c = 0 if j == n else cut_cost(toks[j - 1][2], toks[j][2], toks[j - 1][3])
            if c is None: continue
            if j < n and depth[j - 1] > 0: c += 30
            for i in range(j - 1, -1, -1):
                if best[i] >= INF: continue
                ln = sum(L[i:j])
                cost = best[i] + 4 + c + max(0, ln - maxw) * 100 + (((MIN - ln) / scale) ** 2 * 3 if ln < MIN else 0)
                if cost < best[j]: best[j] = cost; back[j] = i
    j = n; cuts = []
    while j > 0: cuts.append(j); j = back[j]
    cuts = sorted(cuts); prev = 0
    for c in cuts:
        w = sum(L[prev:c]); chunks.append(w)
        if w > maxw:
            over.append((SID.search(lines[idxs[-1]]).group().strip() if SID.search(lines[idxs[-1]]) else idxs[0], w))
        prev = c
        if c < n:
            li, k, _, _ = toks[c - 1]; parts[li][0][k][0] += MARK; stats[1] += 1
    stats[0] += 1
    for li in idxs: out[li] = B.join(parts[li][0]) + parts[li][1]


infm = False; cur = []
for idx, l in enumerate(lines):
    if idx == 0 and l == '---': infm = True; continue
    if infm:
        if l == '---': infm = False
        continue
    if l.startswith('[^'):
        if cur: process(cur); cur = []
        continue
    if l.startswith('#'):
        if cur: process(cur); cur = []
        continue
    if not l.strip(): continue
    cur.append(idx)
    if SID.search(l): process(cur); cur = []
if cur: process(cur)
res = '\n'.join(out)
assert res.replace(MARK, '') == text
B.write(a.dst, res, NL)
print(f'segments split {stats[0]} markers {stats[1]} pieces {len(chunks)} max {max(chunks)} '
      f'avg {sum(chunks) / len(chunks):.1f} (columns)')
print(f'under {MIN}: {sum(1 for c in chunks if c < MIN)}, under {MIN * 2 // 3}: '
      f'{sum(1 for c in chunks if c < MIN * 2 // 3)}, over {MAX}: {len(over)}'
      + (' ' + json.dumps(over[:20], ensure_ascii=False) if over else ''))
