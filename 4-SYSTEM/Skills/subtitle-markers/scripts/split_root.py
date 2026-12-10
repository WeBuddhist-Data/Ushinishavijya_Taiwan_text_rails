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

usage: split_root.py <root.md> <out.md> [--min 90] [--max 120] [--lang pi]
  --lang: the language profile (default: the file's lang_tag)."""
import re, sys, argparse, json
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import breaks as B

ap = argparse.ArgumentParser(description="Insert ' ↩️' subtitle break markers into long segments of a root text.")
ap.add_argument('src'); ap.add_argument('dst')
ap.add_argument('--min', type=int, default=90, help='preferred minimum piece width, columns (default 90)')
ap.add_argument('--max', type=int, default=120, help='hard maximum piece width, columns (default 120)')
ap.add_argument('--lang', help="language profile (default: the file's lang_tag)")
a = ap.parse_args()
MAX, MIN, MARK = a.max, a.min, B.MARK
text, NL = B.read(a.src)
PROF = B.profile(a.lang or B.lang_tag(text))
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
    if sum(L) <= MAX:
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
            if ln > MAX and i < j - 1: break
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
                cost = best[i] + 4 + c + max(0, ln - MAX) * 100 + (((MIN - ln) / scale) ** 2 * 3 if ln < MIN else 0)
                if cost < best[j]: best[j] = cost; back[j] = i
    j = n; cuts = []
    while j > 0: cuts.append(j); j = back[j]
    cuts = sorted(cuts); prev = 0
    for c in cuts:
        w = sum(L[prev:c]); chunks.append(w)
        if w > MAX:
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
