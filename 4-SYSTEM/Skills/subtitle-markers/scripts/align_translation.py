"""Give a block-aligned translation the same ↩️ piece structure as its marked root (subtitle-markers skill, step 3).
Generic aligner, used for every language without its own profile in lang/ (English, Hindi, Marathi, Burmese,
Russian, Sinhala, …) and for AI translation tracks. A unit is a translation paragraph ending in ^id; the Pāḷi it
covers is the ![[…#^id]] lines above it (or its own ^id if there are none). The unit gets (sum of the covered
Pāḷi pieces) − 1 markers, placed by dynamic programming: as close as possible to the Pāḷi cut positions (by
proportional length), preferring the same kind of break (? . ; – …pe…), never mid-word, never a piece starting
with punctuation. Units with too few legal cut points are left unmarked and reported as "short".
Cut points and widths are those of breaks.py, so the root and the translation may be in any script: word gaps where
the script has spaces, right after punctuation where it has none (Chinese 。，、, Tibetan །), line ends. The
translation's line ends (LF or CRLF) are kept.
usage: python3 -I align_translation.py <marked-root.md> <translation.md> <out.md>   (prints JSON stats)"""
import re,sys,json
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import breaks as B
MARK=' ↩️'; MK='↩️'
pi_path,tr_path,dst=sys.argv[1:4]
FN=re.compile(r'\[\^[^\]]+\]')
SID=re.compile(r'\s*\^([A-Za-z0-9-]+)\s*$')
EMB=re.compile(r'^!\[\[([^#\]]+)#\^([A-Za-z0-9-]+)\]\]\s*$')
def vis(s): return len(re.sub(r'\s','',FN.sub('',s).replace(MK,'')))   # a proportion within one text: characters will do for any script
def segs(lines,want_emb=False):
    infm=False; cur=[]; emb=[]
    for i,l in enumerate(lines):
        if i==0 and l=='---': infm=True; continue
        if infm:
            if l=='---': infm=False
            continue
        m=EMB.match(l)
        if m: emb.append(m.group(2)); continue
        if l.startswith('[^') or l.startswith('![[') or not l.strip(): continue
        if l.startswith('#'): cur=[]; emb=[]; continue
        cur.append(i)
        m=SID.search(l)
        if m: yield (m.group(1),cur,emb) if want_emb else (m.group(1),cur); cur=[]; emb=[]
NUM=re.compile(r'^[\[(]?[\d০-৯๐-๙០-៩]+[\].)]?$|^\(.{1,3}\)$|^\[.{1,4}\]$')
def btype(tok,eol,prof=None):
    k=B.kind(tok,eol,prof)
    return ',' if k=='c' else k
def last_atom(piece):
    return B.atoms(piece.rstrip().split('\n')[-1].rstrip())[-1][0]
PT=B.read(pi_path)[0]; P=PT.split('\n'); PP=B.profile(B.lang_tag(PT))
pinfo={}
for sid,idxs in segs(P):
    txt='\n'.join(SID.sub('',P[i]) if i==idxs[-1] else P[i] for i in idxs)
    pieces,seps=B.split_marked(txt)
    # a root cut at a verse line end without punctuation is a line-end cut ('L'): the translation should cut at a line end too
    types=[('L' if sep=='\n' and k=='W' else k) for k,sep in ((btype(last_atom(c),False,PP),sep) for c,sep in zip(pieces[:-1],seps))]
    endt=btype(last_atom(pieces[-1]),True,PP)
    pinfo[sid]=([vis(c) for c in pieces],types,endt)
T,NL=B.read(tr_path); TP=B.profile(B.lang_tag(T))
TL=T.split('\n'); out=list(TL)
NOSTART={'ๆ','ฯ','។','៕','៖','ៗ','।'}
STOP=set('''the a an of to and or in on at by for with from as is are that which who its their this these not no nor both either neither into one being
và của là các những sự được một không trong với cho có
และ หรือ กับ ของ ใน ที่ แห่ง ซึ่ง
និង ឬ នៃ ក្នុង ដែល ជា
ও এবং বা যে
හා හෝ ද'''.split())
def bcost(tok,nxt,eol):
    t=FN.sub('',tok)
    if t=='' : return None
    if NUM.match(t): return None
    if eol: return 0 if btype(tok,True,TP) in 'SE' else 2
    if not B.can_start(nxt): return None
    if not nxt or re.match(r'^[–—…\W]+$',nxt) or nxt.startswith('...') or nxt.startswith('…'): return None
    if nxt=='បេ' or nxt=='។ល។': return None
    if nxt in NOSTART or re.match(r'^[,.;:!?।॥။၊)»”’ๆฯ។៕៖ៗ]',nxt): return None
    b=B.kind(tok,False,TP)
    if re.match(r'^[\d০-৯๐-๙០-៩]+[).,។:;]*$',nxt): return 45
    return {'S':0,';':2,'D':3,'E':4,',':6,'c':10}.get(b, 40 if t.lower() in STOP else 25)
units=[];empty=[];short=[];missing=[];nonseg=[]
for sid,idxs,emb in segs(TL,True):
    cover=emb if emb else [sid]
    if sid not in cover: cover=cover+[sid]  # safety
    L=[];types=[];bad=False
    for j,c in enumerate(cover):
        if c not in pinfo: nonseg.append((sid,c)); continue
        Lc,tc,endt=pinfo[c]
        if L: types.append(prev_end)
        L+=Lc; types+=tc; prev_end=endt
    if not L: missing.append(sid); continue
    k=len(L)-1
    tot=sum(L); fr=[];acc=0
    for x in L[:-1]: acc+=x; fr.append(acc/tot)
    toks=[];parts={}
    for li in idxs:
        l=TL[li]; m=SID.search(l)
        body,tail=(l[:m.start()],l[m.start():]) if m else (l.rstrip(' '),l[len(l.rstrip(' ')):])
        ats=B.atoms(body); parts[li]=[ats,tail]
        for j,(t,_) in enumerate(ats): toks.append((li,j,t,j==len(ats)-1))
    units.append((sid,cover,k))
    if k==0: continue
    if sum(vis(t[2]) for t in toks if t[2]!='-')==0: empty.append(sid); units[-1]=(sid,cover,0); continue
    n=len(toks); Lt=[vis(t[2]) for t in toks]; tt=sum(Lt) or 1
    cum=[];a=0
    for x in Lt: a+=x; cum.append(a/tt)
    depth=[];dd=0
    for t in toks:
        dd=max(0,dd+t[2].count('(')+t[2].count('（')-t[2].count(')')-t[2].count('）')); depth.append(dd)
    cand=[]
    for g in range(n-1):
        c=bcost(toks[g][2],toks[g+1][2],toks[g][3])
        if c is not None and depth[g]>0: c+=30
        if c is not None: cand.append((g,c,btype(toks[g][2],toks[g][3],TP)))
    if len(cand)<k: short.append((sid,k,len(cand))); units[-1]=(sid,cover,-k); continue
    INF=1e18; m_=len(cand)
    def cost(r,ci):
        g,c,bt=cand[ci]; d=(cum[g]-fr[r])*100
        if types[r]=='L':   # the root cuts at a verse line end: so should the translation, but not at a hard wrap
            wrap=bt=='L' and FN.sub('',toks[g+1][2])[:1].islower()
            match=-20 if toks[g][3] and not wrap else 0
        else:
            match=(-12 if bt in 'SDE;' else -4) if (bt==types[r] or (bt=='L' and types[r]=='S')) else 0
        return d*d*0.15+c+match
    prev=[cost(0,ci) for ci in range(m_)]; bks=[]
    for r in range(1,k):
        cur=[INF]*m_; bk=[-1]*m_; best=INF; bi=-1
        for ci in range(m_):
            if ci>0 and prev[ci-1]<best: best=prev[ci-1]; bi=ci-1
            if bi>=0: cur[ci]=best+cost(r,ci); bk[ci]=bi
        bks.append(bk); prev=cur
    ci=min(range(m_),key=lambda c:prev[c]); sel=[cand[ci][0]]
    for r in range(k-2,-1,-1): ci=bks[r][ci]; sel.append(cand[ci][0])
    for g in sel:
        li,j,_,_=toks[g]; parts[li][0][j][0]+=MARK
    for li in idxs: out[li]=B.join(parts[li][0])+parts[li][1]
res='\n'.join(out)
assert res.replace(MARK,'')==T
RL=res.split('\n')
exp={s:abs(k) if k>0 else 0 for s,c,k in units}
bad=[]
for s,ix,e in segs(RL,True):
    cnt=' '.join(RL[i] for i in ix).count(MK)
    if s in exp and cnt!=exp[s] : bad.append(s)
assert sum(1 for _ in segs(RL))==sum(1 for _ in segs(TL))
B.write(dst,res,NL)
st=dict(units=len(units),merged=sum(1 for u in units if len(u[1])>1),split=sum(1 for u in units if u[2]>0),markers=res.count(MK),short=len(short),nonseg=len(nonseg),missing=len(missing),empty=len(empty),bad=len(bad))
print(json.dumps(dict(file=tr_path,stats=st,short=[x[0] for x in short],short_detail=short[:40],nonseg=nonseg[:20],missing=missing[:20],bad=bad[:10]),ensure_ascii=False))
