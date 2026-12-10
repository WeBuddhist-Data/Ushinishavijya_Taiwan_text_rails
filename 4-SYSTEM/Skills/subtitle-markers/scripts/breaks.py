"""Where a subtitle cut may go, and how wide text is on screen, for any script (subtitle-markers skill).

Every script in this skill asks two questions of a line of text: where may a ' ↩️' go, and how wide is a piece on
screen. Both answers depend on how the script is written, not on the language, so they live here once.

Cut points
  - at a run of spaces, between two words: the marker goes before the spaces ("word ↩️ next");
  - right after punctuation in text written without spaces between words: Chinese and Japanese 。！？；：，、 and
    Tibetan ། ༎ ༔ (with any closing quotes, brackets, further shads and footnote labels that follow it):
    "…世間解、 ↩️無上士…", "…ལ། ། ↩️བྱང་ཆུབ…";
  - at the end of a line inside a segment.
  Never inside a word: a Tibetan tsheg ་ separates syllables, not words, and is never a cut point.
  A piece never starts with closing punctuation (。 ， ） 」 ། – … , . ;) or with a token that has no letter or digit;
  opening brackets and quotes (and the ambiguous " '), Markdown emphasis * _, and the Tibetan head marks ༄༅,
  may start one.

Kinds of cut, strongest first (the scripts weigh them):
  S  sentence end    . ? ! । ॥ ။ ។ ៕ 。 ！ ？ ། ༎ ༔
  ;  semicolon/colon ; : ः ៖ ； ：
  D  dash            – — ―
  E  elision         … ... ฯลฯ ។ល។
  ,  comma           , ၊ ，
  c  list comma      、  (between the items of a list: the weakest punctuation)
  L  line end without punctuation
  W  plain word gap

Width is counted in columns: a combining mark (vowel signs, Tibetan subjoined letters) takes none, a wide character
(Chinese, Japanese, Korean, full-width punctuation) takes two, every other non-space character one. Spaces, footnote
labels [^…] and markers don't count. So a window in columns means the same on screen whatever the script.

Language profiles add what only one language needs, chosen by the file's lang_tag: Pāḷi treats 'ti' after
punctuation as part of the sentence end and has its weak particles (vā, ca, pi)."""
import re
import unicodedata

MARK = ' ↩️'
MK = '↩️'
FN = re.compile(r'\[\^[^\]]+\]')

SENT = set('.?!।॥။។៕。！？｡།༎༏༐༑༔')
SEMI = set(';:ः៖；：')
DASH = set('–—―')
COMMA = set(',၊，､')
LISTC = set('、')
ELLIPSIS = ('…', '...', 'ฯลฯ', '។ល។')
CLOSE = set('"\'”’»)]}」』）〕】〉》〗〙〛')
# Punctuation after which a cut may go with no space: scripts written without spaces between words.
NOSPACE = set('。！？；：，、｡､') | set('།༎༏༐༑༔')
# May start a piece although it is punctuation: opening brackets and quotes, Tibetan head marks.
START_OK = set('"\'*_([{«“‘„「『（〔【〈《〖〘〚') | set('༄༅༆༇༈༉༊')

# A root's profile, by its lang_tag. Keys (all optional):
#   quote_suffix, particles  word-level hints for the cut cost (Pāḷi).
#   min, max                 default window in columns when --min/--max are not given.
#   lines                    line-structured verse (split_root): a segment of several lines is cut only at line ends,
#                            on stanza boundaries, and a single stanza stays whole. See split_root.py.
PROFILES = {
    'pi': {'quote_suffix': 'ti', 'particles': {'vā', 'ca', 'pi'}},
    # Chinese liturgy (learned from the two Ushnishavijaya roots reviewed by a person, 無垢摩尼 and 無死恆常妙音, 2026-12-10): stanzas of 4 lines of 7-9
    # characters stay whole; longer verse is cut at line ends every 4 lines (a lone 嗡/吙/阿 header line not
    # counted); spaced lines (mantras, half-lines set apart by spaces) go 2 by 2, and a mantra of up to 3 lines
    # stays whole; among line ends a sentence end (。！？) beats a comma; a line wider than max (prose) is cut inside
    # at punctuation as usual.
    'zh': {'min': 40, 'max': 66,
           'lines': {'whole': (76, 5), 'stanza': 4, 'max': 72, 'header_max': 4,
                     'spaced': {'whole': (100, 3), 'stanza': 2, 'max': 96}}},
}


def profile(lang_tag):
    return PROFILES.get((lang_tag or '').split('-')[0], {})


def lang_tag(text):
    """The lang_tag (else language) of a file's frontmatter, '' if none."""
    if not text.startswith('---'):
        return ''
    fm = text.replace('\r\n', '\n').split('\n---\n', 1)[0]
    m = re.search(r'^lang_tag:\s*"?([A-Za-z-]+)', fm, re.M)
    return m.group(1) if m else ''


def width(s):
    """On-screen columns of s (see the module doc)."""
    n = 0
    for c in FN.sub('', s).replace(MARK, '').replace(MK, ''):
        if c.isspace():
            continue
        cat = unicodedata.category(c)
        if cat.startswith('M') or cat == 'Cf':
            continue
        n += 2 if unicodedata.east_asian_width(c) in ('W', 'F') else 1
    return n


def _nospace_end(tok, i):
    """tok[i] is NOSPACE punctuation: the index just past it and what belongs with it (closers, more marks, labels)."""
    j = i + 1
    while j < len(tok):
        if tok[j] in CLOSE or tok[j] in NOSPACE:
            j += 1
            continue
        m = FN.match(tok, j)
        if m:
            j = m.end()
            continue
        break
    return j


def atoms(line):
    """[[text, sep]] for one line (without its ^id): the stretches between cut points, each with what follows it:
    a run of spaces, or '' (a cut after punctuation, or the line end). ''.join(t + s) == line."""
    out = []
    lead = len(line) - len(line.lstrip(' '))
    parts = re.split(r'( +)', line[lead:])
    toks = [(parts[k], parts[k + 1] if k + 1 < len(parts) else '') for k in range(0, len(parts), 2)]
    if not toks:
        return [[line, '']]
    toks[0] = (line[:lead] + toks[0][0], toks[0][1])
    for tok, sep in toks:
        start, i = 0, 0
        while i < len(tok):
            if tok[i] in NOSPACE:
                j = _nospace_end(tok, i)
                if j < len(tok) and j > start:
                    out.append([tok[start:j], ''])
                    start = j
                i = j
            else:
                i += 1
        out.append([tok[start:], sep])
    if out[0][0] == '' and len(out) > 1:          # a line starting with spaces only (indentation)
        out[1][0] = out[0][1] + out[1][0]
        out.pop(0)
    return out


def join(ats):
    return ''.join(t + s for t, s in ats)


def can_start(tok):
    """May a piece start with tok?"""
    t = FN.sub('', tok).lstrip(' ')
    if not t or not re.search(r'\w', t):
        return False
    c = t[0]
    if c in START_OK or unicodedata.category(c) in ('Ps', 'Pi'):      # opening brackets and quotes
        return True
    if t.startswith(ELLIPSIS):
        return False
    return not unicodedata.category(c).startswith('P')


def kind(tok, eol=False, prof=None):
    """The kind of a cut right after tok (see the module doc)."""
    t = FN.sub('', tok).rstrip(' ')
    if t.endswith(ELLIPSIS):
        return 'E'
    core = t.rstrip(''.join(CLOSE))
    suf = (prof or {}).get('quote_suffix')
    if suf and core.endswith(suf) and len(core) > len(suf) and (core[-len(suf) - 1] in SENT or core[-len(suf) - 1] in CLOSE):
        core = core[:-len(suf)].rstrip(''.join(CLOSE))
    last = core[-1:] if core else ''
    if last in SENT:
        return 'S'
    if last in SEMI:
        return ';'
    if last in DASH or t in ('-',):
        return 'D'
    if last in COMMA:
        return ','
    if last in LISTC:
        return 'c'
    return 'L' if eol else 'W'


def nospace_cut(before):
    """Is the end of `before` (text up to a marker) a cut point that needs no space after it?"""
    b = FN.sub('', before).rstrip(''.join(CLOSE))
    return bool(b) and (b[-1] in NOSPACE)


def split_marked(block):
    """Split a marked block into (pieces, separators): a separator is the space or line break after a marker, or ''
    after a cut that needs no space. Raises ValueError on a marker at no cut point."""
    pieces, seps, rest = [], [], block
    while True:
        i = rest.find(MARK)
        if i < 0:
            pieces.append(rest)
            return pieces, seps
        after = rest[i + len(MARK):i + len(MARK) + 1]
        if after in (' ', '\n'):
            sep = after
        elif after and nospace_cut(rest[:i]):
            sep = ''
        else:
            raise ValueError(f'marker followed by {after!r}')
        pieces.append(rest[:i])
        seps.append(sep)
        rest = rest[i + len(MARK) + len(sep):]


def read(path):
    """(text with \\n line ends, the file's own line end) — every script works on \\n and writes back the original."""
    raw = open(path, encoding='utf-8', newline='').read()
    return raw.replace('\r\n', '\n'), ('\r\n' if '\r\n' in raw else '\n')


def write(path, text, nl='\n'):
    open(path, 'w', encoding='utf-8', newline='').write(text.replace('\n', nl))


def spans(text):
    """[(start, end, eol)] of every stretch between cut points in a multi-line text, in text offsets: a marker may go
    at `end` (before the spaces or line break that follow, or straight on where the script needs no space)."""
    out, off = [], 0
    for line in text.split('\n'):
        pos = off
        ats = atoms(line)
        for k, (t, s) in enumerate(ats):
            st = pos + (len(t) - len(t.lstrip(' ')))
            if t.strip():
                out.append((st, pos + len(t), k == len(ats) - 1))
            pos += len(t) + len(s)
        off += len(line) + 1
    return out

