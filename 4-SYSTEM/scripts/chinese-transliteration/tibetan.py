"""Mandarin syllable -> Tibetan script, after 汉藏对照词典 as tabulated on
zh.wikipedia.org 汉语的藏文转写 (revision 96153811). Tones are not written."""
import re, unicodedata
INIT = dict(b='པ', p='ཕ', m='མ', f='ཧྥ', d='ཏ', t='ཐ', n='ན', l='ལ', g='ཀ', k='ཁ', h='ཧ', j='ཅ', q='ཆ', x='ཞ',
            zh='ཀྲ', ch='ཁྲ', sh='ཧྲ', r='ར', z='ཙ', c='ཚ', s='ས')
# finals after an initial consonant
FIN = dict(a='', o='ོ', e='ེ', ai='འེ', ei='ེ', ao='འོ', ou='ོའུ', an='ན', en='ེན', ang='ང', eng='ེང',
           i='ི', ia='', ie='ིའེ', iao='ིའོ', iu='ིའུ', ian='ེན', iang='ང', ing='ིང', u='ུའུ', ua='ྭ', uo='ུའོ', uai='ོའེ',
           ui='ུའེ', uan='ོན', un='ུན', uang='ོང', ong='ུང', iong='ུང', ü='ུས', üe='ུའེ', üan='ོན', ün='ུན')
FIN['in'] = 'ིན'
# syllables without an initial consonant
ZERO = dict(a='ཨ', o='ཨོ', e='ཨེ', ai='ཨའེ', ei='ཨེ', ao='ཨའོ', ou='ཨོའུ', an='ཨན', en='ཨེན', ang='ཨང', eng='ཨེང', er='ཨེར',
            yi='དབྱི', wu='ཝུའུ', yu='ཡུས', ya='ཡ', yo='ཡོ', ye='ཡེ', yai='ཡའེ', yao='ཡའོ', you='ཡིའུ', yan='ཡན', yin='དབྱིན',
            yang='དབྱང', ying='ཡིང', wa='ཝ', wo='ཝོ', wai='ཝའེ', wei='ཝེ', wan='ཝན', wen='ཝུན', wang='ཝང', weng='ཝུང',
            yue='ཡུའེ', yuan='ཡོན', yun='ཡུན', yong='ཡུང')
# the dictionary's own exceptions
EXC = dict(mi='སྨི', min='རྨིན', men='མོན', ben='པུན', pen='ཕུན', fen='ཧྥུན', fu='ཧྥུ', ge='ཀོ', ke='ཁོ', he='ཧོ', zei='ཙེའེ',
           jie='ཅེ', qie='ཆེ', xie='ཞེ', jiao='ཅའོ', qiao='ཆའོ', xiao='ཞའོ', jian='ཅན', qian='ཆན', xian='ཞན', liang='ལིའང',
           lü='ལུའི', ni='ཉི', nian='ཉན', niang='ཉང', niao='ཉའོ', nie='ཉེ', nin='ཉིན', ning='ཉིང', niu='ཉིའུ', nü='ཉུས', nüe='ཉུའེ')
SEED = {'oṃ': 'ཨོཾ', 'hūṃ': 'ཧཱུྃ', 'āḥ': 'ཨཱཿ', 'hoḥ': 'ཧོ', 'bhrūṃ': 'བྷྲཱུྃ'}
TONES = {'\u0304', '\u0301', '\u030c', '\u0300'}

def toneless(s):
    d = unicodedata.normalize('NFD', s)
    return unicodedata.normalize('NFC', ''.join(c for c in d if c not in TONES))

def tibetan(syl):
    """One pinyin syllable (tone marks allowed) or seed syllable -> one Tibetan syllable."""
    if syl in SEED: return SEED[syl]
    s = toneless(syl)
    if s in EXC: return EXC[s]
    if s in ZERO: return ZERO[s]
    m = re.fullmatch(r'(zh|ch|sh|[bpmfdtnlgkhjqxrzcs])(.+)', s)
    if not m: raise ValueError(f'not a Mandarin syllable: {syl!r}')
    i, f = m.groups()
    if i in 'jqx' and f[0] == 'u': f = 'ü' + f[1:]
    if f not in FIN: raise ValueError(f'no Tibetan final for {syl!r}')
    return INIT[i] + FIN[f]
