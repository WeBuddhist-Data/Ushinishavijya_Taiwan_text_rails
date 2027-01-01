"""Write a Traditional Chinese note by sound: pinyin (Latin letters) or Tibetan script.

  python -X utf8 transliterate.py "<Chinese note>" --to pinyin  --config texts/<text>.json --out "<new note>"
  python -X utf8 transliterate.py "<Chinese note>" --to tibetan --config texts/<text>.json --out "<new note>"

Verses are converted by sound. Mantras are never converted from the Chinese: they are copied from the English
(Sanskrit) or Tibetan note named in the config. Needs: pip install pypinyin opencc
"""
import argparse, json, re, sys
from pathlib import Path
from opencc import OpenCC
from pypinyin import lazy_pinyin, Style
from tibetan import tibetan, toneless
HERE = Path(__file__).resolve().parent
HAN = '\u3400-\u9fff'
T2S = OpenCC('t2s')

def load_readings(p=HERE / 'readings.tsv'):
    d = {}
    for n, l in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
        if not l.strip() or l.startswith('#'): continue
        w, r = l.split('\t')[:2]
        if len(re.findall(f'[{HAN}]', w)) != len(r.split()): raise SystemExit(f'readings.tsv line {n}: {w} needs one syllable per character')
        if w in d: raise SystemExit(f'readings.tsv line {n}: {w} is listed twice')
        d[w] = r.split()
    return d

def read(text, words):
    """[(character, syllable or None)] for a line; None for anything that is not Chinese."""
    out = [[c, None] for c in text]
    for m in re.finditer(f'[{HAN}]+', text):          # general readings, from the Simplified form
        simp = T2S.convert(m[0])
        syl = lazy_pinyin(simp, style=Style.TONE)
        if not len(simp) == len(m[0]) == len(syl): raise SystemExit(f'cannot align {m[0]}: {syl}')
        for i, s in enumerate(syl): out[m.start() + i][1] = s
    i, longest = 0, max(map(len, words))
    while i < len(text):                              # our word list has the last word
        for n in range(min(longest, len(text) - i), 0, -1):
            w = text[i:i + n]
            if w in words:
                it = iter(words[w])
                for j in range(i, i + n):
                    if re.match(f'[{HAN}]', text[j]): out[j][1] = next(it)
                i += n; break
        else: i += 1
    return out

LAT = {'，': ',', '、': ',', '。': '.', '；': ';', '：': ':', '！': '!', '？': '?', '「': '', '」': '', '（': '(', '）': ')', '－': ' —', '—': '—', '*': '*'}
def line_pinyin(pairs):
    s = ''
    for c, p in pairs:
        if p: s += (' ' if s and s[-1] not in ' (*' else '') + p
        elif c in LAT: s += LAT[c]
        elif c.isspace(): s += ' '
        else: s += c
    s = re.sub('——', ' —', s)
    s = re.sub(r'(?<=[^\s,.;:!?]) {2,}(?=\S)', ', ', s.strip())       # a gap between two phrases
    s = re.sub(r' {2,}', ' ', s)
    return re.sub(r'(^[(*]*|[.!?] )(\w)', lambda m: m[1] + m[2].upper(), s)
def line_tibetan(pairs):
    phrases, cur, gap = [], [], 0
    for c, p in pairs:
        if p:
            if gap >= 2 and cur: phrases.append(cur); cur = []
            gap = 0; cur.append(tibetan(p))
        elif c.isspace(): gap += 1
        elif c in '「」*（）': pass
        else: gap = 2
    if cur: phrases.append(cur)
    # a shad after nga needs a tsheg before it
    return ' '.join('་'.join(x) + ('་།' if x[-1].endswith('ང') else '།') for x in phrases)

def blocks(p):
    t = Path(p).read_text(encoding='utf-8').replace('\r\n', '\n').split('\n---\n', 1)[1]
    for b in re.split(r'\n\s*\n', t):
        b = re.sub(r'^!\[\[.*\]\]\n?', '', b.strip(), flags=re.M).strip()
        m = re.fullmatch(r'(#* ?)(.*?)\s\^([\d-]+)', b, re.S)
        if m: yield m[3], m[1], m[2]
        elif b: raise SystemExit(f'block without an ID: {b[:60]!r}')

def expand(ids):
    for x in ids:
        m = re.fullmatch(r'(.*-)(\d+)\.\.(\d+)(?:/(\d+))?', x)
        if m: yield from (f'{m[1]}{i}' for i in range(int(m[2]), int(m[3]) + 1, int(m[4] or 1)))
        else: yield x

def convert(note, to, cfg, root):
    words, line = load_readings(), dict(pinyin=line_pinyin, tibetan=line_tibetan)[to]
    src = {i: b for i, _, b in blocks(root / cfg['mantra_source'][to])}
    mantras = set(expand(cfg['mantra_segments'])); used = set(); out = []
    lines = {k: v[to] for k, v in cfg.get('mantra_lines', {}).items()}
    for i, h, body in blocks(note):
        if i in mantras:
            if i not in src: raise SystemExit(f'mantra {i} is missing in {cfg["mantra_source"][to]}')
            out.append((i, h, src[i], 'mantra')); used.add(i); continue
        res = []
        for n, l in enumerate(body.split('\n'), 1):
            key = f'{i}:{n}'
            if key in lines: res.append(lines[key]); used.add(key); continue
            l = re.sub('<.*?>', '', l)
            res.append(line(read(l, words)) if re.search(f'[{HAN}]', l) else l)
        b = '\n'.join(x for x in res if x)
        if h and to == 'tibetan': b = re.sub('་?།$', '', b)       # no closing shad in a heading
        out.append((i, h, b, 'sound'))
    left = (mantras | set(lines)) - used
    if left: raise SystemExit(f'in the config but not in the note: {sorted(left)}')
    return out

def main():
    a = argparse.ArgumentParser(); a.add_argument('note'); a.add_argument('--to', choices=['pinyin', 'tibetan'], required=True)
    a.add_argument('--config', required=True); a.add_argument('--out', required=True); a.add_argument('--force', action='store_true')
    a = a.parse_args(); root = HERE.parents[2]; note = Path(a.note).resolve(); out = Path(a.out)
    if out.exists() and not a.force: raise SystemExit(f'{out} exists already; use --force to replace its text (its details are kept)')
    cfg = json.loads(Path(a.config).read_text(encoding='utf-8')); rel = note.relative_to(root).as_posix()
    res = convert(note, a.to, cfg, root)
    text = ['---', f'title: "{cfg["title"][a.to]}"', 'file_type: transliteration', 'transformation_type: transliteration',
            f'script: {dict(pinyin="Latn", tibetan="Tibt")[a.to]}', f'phonetics_for: {dict(pinyin="en", tibetan="bo")[a.to]}',
            f'transliteration_of: "{rel}"', 'status: draft', 'description: "Draft transliteration: the sound of the Chinese, not a translation. '
            f'Mantras are copied from {cfg["mantra_source"][a.to].split("/")[-1][:-3]}. Not yet checked by a native reader."', '---', '']
    if out.exists():                                  # a rebuild keeps the note's own details (title, library ids)
        text = [out.read_text(encoding='utf-8').replace('\r\n', '\n').split('\n---\n', 1)[0], '---', '']
    for i, h, b, _ in res:
        text += ([f'{h}{b} ^{i}'] if h else [f'![[{rel}#^{i}]]', '', f'{b} ^{i}']) + ['']
    out.write_text('\n'.join(text), encoding='utf-8', newline='\r\n')
    print(f'{out.name}: {len(res)} blocks, {sum(k == "mantra" for *_, k in res)} mantra segments copied')
if __name__ == '__main__': main()
