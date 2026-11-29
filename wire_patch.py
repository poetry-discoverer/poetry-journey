#!/usr/bin/env python3
"""wire_patch.py <repo_root> <wire.json> [<default_repo>|-] [--dry]
Adds clip id ("a"), text hash ("x") and the manifest entry for every clip in the
wire json. Per-clip "repo" in the json wins over the default. Idempotent.
"""
import json,re,sys,os
R,wiref=sys.argv[1],sys.argv[2]
repo=sys.argv[3] if len(sys.argv)>3 and not sys.argv[3].startswith('--') else '-'
dry='--dry' in sys.argv
wire=json.load(open(wiref,encoding='utf-8'))
mp=R+'/audio/manifest.js'
M=open(mp,encoding='utf-8').read(); pre=M[:M.index('{')]
man=json.loads(M[M.index('{'):].rstrip().rstrip(';'))
changed=0; steps_changed=0; man_added=0; missing_lessons=[]
for lid,rows in sorted(wire.items()):
    f=R+'/lessons/%s.html'%lid
    if not os.path.exists(f): missing_lessons.append(lid); continue
    t=open(f,encoding='utf-8').read()
    m=re.search(r'window\.STEPS=(\[.*?\]);',t,re.S)
    steps=json.loads(m.group(1)); dirty=False
    for row in rows:
        si=row['step']
        if si>=len(steps) or steps[si].get('t')!='learn':
            print('WARN step mismatch',lid,si); continue
        if steps[si].get('a')!=row['clip'] or steps[si].get('x')!=row['x']:
            steps[si]['a']=row['clip']; steps[si]['x']=row['x']; dirty=True; steps_changed+=1
        rp=row.get('repo') or repo
        if rp!='-':
            want='/%s/%s.mp3'%(rp,row['clip'])
            if man['audio'].get(row['clip'])!=want: man['audio'][row['clip']]=want; man_added+=1
    if dirty:
        changed+=1
        if not dry:
            new='window.STEPS='+json.dumps(steps,ensure_ascii=False)+';'
            t=t[:m.start()]+new+t[m.end():]
            open(f,'w',encoding='utf-8').write(t)
if not dry:
    open(mp,'w',encoding='utf-8').write(pre+json.dumps(man,ensure_ascii=False)+';')
print(json.dumps({'lessons_changed':changed,'steps_wired':steps_changed,'manifest_entries_added':man_added,'manifest_total':len(man['audio']),'missing_lessons':missing_lessons,'dry':dry},ensure_ascii=False))
