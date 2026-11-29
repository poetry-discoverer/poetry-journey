#!/usr/bin/env python3
# usage: merge_bi.py <bi.json> [site root=/tmp/repo]   Adab bilingual quiz merge. Idempotent: originals kept in q0/o0 (bank, steps) and re-derived from them.
import sys,re,json,glob,os,html
J=json.load(open(sys.argv[1],encoding='utf-8')); R=sys.argv[2] if len(sys.argv)>2 else '/tmp/repo'
def esc(t): return t  # texts are plain; they come from our own quiz agent
def qh(en,ar): return '<div class="bi-qe" dir="ltr">'+en+'</div><div class="bi-qa">'+ar+'</div>'
def oh(en,ar): return '<span class="bi-oe" dir="ltr">'+en+'</span><span class="bi-oa">'+ar+'</span>'
def ok(v,n):
    return v and 'oen' in v and 'oar' in v and len(v['oen'])==n and len(v['oar'])==n
st={'steps':0,'bank':0,'exam':0,'skip':0}
# --- lessons
for f in glob.glob(R+'/lessons/*.html'):
    lid=os.path.basename(f)[:-5]
    if not any(k.startswith(lid+':') for k in J): continue
    h=open(f,encoding='utf-8').read(); m=re.search(r'window\.STEPS=(\[.*?\]);',h,re.S)
    if not m: continue
    S=json.loads(m.group(1)); ch=False
    for x in S:
        if x.get('t') not in('mc','tf'): continue
        v=J.get(f"{lid}:{x.get('i')}")
        if not v or 'qen' not in v: continue
        n=len(x['opts']) if x['t']=='mc' else 2
        if not ok(v,n): st['skip']+=1; continue
        q0=x.get('q0',x['q']); o0=x.get('o0',x.get('opts'))
        x['q0']=q0; x['q']=qh(v['qen'],v.get('qar') or q0)
        if x['t']=='mc': x['o0']=o0; x['opts']=[oh(a,b) for a,b in zip(v['oen'],v['oar'])]
        else: x['tfo']=[oh(v['oen'][0],v['oar'][0]),oh(v['oen'][1],v['oar'][1])]
        st['steps']+=1; ch=True
    if ch: open(f,'w',encoding='utf-8').write(h[:m.start(1)]+json.dumps(S,ensure_ascii=False)+h[m.end(1):])
# --- bank
p=R+'/assets/bank.js'; s=open(p,encoding='utf-8').read(); B=json.loads(s[s.index('['):s.rindex(']')+1]); ch=False
for b in B:
    v=J.get(b['id'])
    if not v or 'qen' not in v: continue
    if not ok(v,len(b['o'])): st['skip']+=1; continue
    q0=b.get('q0',b['q']); o0=b.get('o0',b['o']); b['q0']=q0; b['o0']=o0
    b['q']=qh(v['qen'],v.get('qar') or q0); b['o']=[oh(a,c) for a,c in zip(v['oen'],v['oar'])]; st['bank']+=1; ch=True
if ch: open(p,'w',encoding='utf-8').write('window.BANK='+json.dumps(B,ensure_ascii=False)+';\n')
# --- exams (oar only)
p=R+'/assets/exams.js'; s=open(p,encoding='utf-8').read(); E=json.loads(s[s.index('['):s.rindex(']')+1]); ch=False
for e in E:
    for it in e.get('items',[]):
        v=J.get(it['id'])
        if not v or 'oar' not in v or 'o' not in it: continue
        if 'qen' in v and 'oen' in v:
            if len(v['oar'])!=len(it['o']) or len(v['oen'])!=len(it['o']): st['skip']+=1; continue
            it['q0']=it.get('q0',it['q']); it['o0']=it.get('o0',it['o'])
            it['q']=qh(v['qen'],v.get('qar') or it['q0']); it['o']=[oh(a,c) for a,c in zip(v['oen'],v['oar'])]; st['exam']+=1; ch=True; continue
        if len(v['oar'])!=len(it['o']): st['skip']+=1; continue
        o0=it.get('o0',it['o']); it['o0']=o0
        it['o']=[oh(a,c) if not str(a).startswith('<span class="bi-') else a for a,c in zip(o0,v['oar'])] if False else [oh(a,c) for a,c in zip(o0,v['oar'])]
        st['exam']+=1; ch=True
if ch: open(p,'w',encoding='utf-8').write('window.EXAMS='+json.dumps(E,ensure_ascii=False)+';\n')
print(st)
