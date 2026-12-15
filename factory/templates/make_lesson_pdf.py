#!/usr/bin/env python3
"""Render one Adab lesson page into a printable lesson PDF (cover + full card text + exercises + answers).
usage: mklp.py <site_root> <out_dir> <lesson_id> [<lesson_id> ...]
"""
import sys, os, re, json, html, subprocess, datetime

SITE, OUT = sys.argv[1], sys.argv[2]
ONLY = sys.argv[3:]
os.makedirs(OUT, exist_ok=True)
EMO = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200d]')

def clean(h):
    h = re.sub(r'<span class="em">.*?</span>', '', h)
    return EMO.sub('', h)

CSS = r'''
@font-face{font-family:T;src:url(file://%(r)s/assets/fonts/thmanyah-sans-regular.woff2);font-weight:400}
@font-face{font-family:T;src:url(file://%(r)s/assets/fonts/thmanyah-sans-medium.woff2);font-weight:500}
@font-face{font-family:T;src:url(file://%(r)s/assets/fonts/thmanyah-sans-bold.woff2);font-weight:700}
@font-face{font-family:T;src:url(file://%(r)s/assets/fonts/thmanyah-sans-black.woff2);font-weight:900}
@font-face{font-family:N;src:url(file://%(r)s/assets/fonts/nunito-400.woff2);font-weight:400}
@font-face{font-family:N;src:url(file://%(r)s/assets/fonts/nunito-700.woff2);font-weight:700}
@page{size:A4;margin:20mm 18mm 18mm}
*{box-sizing:border-box}
body{font-family:T,N,sans-serif;font-size:12.5pt;line-height:1.95;color:#14213D;direction:rtl;margin:0;background:#fff}
.cover{page-break-after:always;height:245mm;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;background:#fff}
.badge{border:1px solid #E6DCCA;border-radius:999px;padding:5pt 16pt;font-size:10.5pt;color:#8A7B4A;font-weight:500;margin-bottom:34pt}
.cover h1{font-size:25pt;line-height:1.45;font-weight:900;color:#14213D;margin:0 0 16pt;max-width:150mm}
.rule1{width:46mm;height:2.2pt;background:#C8A96A;margin:0 auto 4pt}
.rule2{width:96mm;height:1pt;background:#C8A96A;margin:0 auto 22pt}
.meta{font-size:11.5pt;color:#8A6D2F;font-weight:500;margin-bottom:56pt}
.cfoot{font-size:10pt;color:#828998;line-height:1.9}
.cfoot b{display:block;font-weight:500;color:#828998}
h2{font-size:16.5pt;font-weight:900;color:#7A1F2B;margin:20pt 0 8pt;break-after:avoid;line-height:1.6}
h2:first-of-type{margin-top:0}
.u,.li,p{margin:0 0 8pt;break-inside:avoid;text-align:right}
.lead{font-weight:700;color:#14213D}
.li{position:relative;padding-right:14pt}
.li:before{content:"";position:absolute;right:0;top:9pt;width:4.5pt;height:4.5pt;border-radius:50%%;background:#C8A96A}
.en{font-family:N,T,sans-serif;direction:ltr;unicode-bidi:isolate;font-weight:700}
.bi-qe{font-family:N,T,sans-serif;direction:ltr;text-align:left;font-weight:700;margin:2pt 0 2pt}
.bi-qa{font-weight:700;margin:0 0 2pt}
.bi-oe{font-family:N,T,sans-serif;direction:ltr;unicode-bidi:isolate;font-weight:700;color:#1F3340}
.bi-oa{color:#5A6274}
.tf-opts{margin:0 0 6pt}
.tf-opt{display:inline-block;border:1pt solid #C9CDD6;border-radius:999px;padding:2pt 14pt;margin-left:8pt;font-weight:700;color:#14213D}
.sep{border-top:1pt dashed #E6DCCA;margin:14pt 0}
.qbox{break-inside:avoid;margin:12pt 0 6pt}
.q{margin:0 0 4pt;font-weight:700}
.q .num{color:#7A1F2B}
.opt{margin:0 18pt 3pt 0;color:#14213D}
.opt:before{content:"";display:inline-block;width:5pt;height:5pt;border:1pt solid #A7ABB6;border-radius:50%%;margin-inline-start:8pt;vertical-align:middle}
.blank{border-bottom:1pt solid #C9CDD6;height:26pt;margin:0 0 4pt}
.ansbox{background:#FAF8F5;border-right:3pt solid #C8A96A;padding:8pt 12pt;margin:6pt 0;break-inside:avoid}
.ansh{font-size:15pt;font-weight:900;color:#7A1F2B;margin:18pt 0 8pt;break-after:avoid}
.src{font-size:10pt;color:#5A6274;margin-top:18pt;border-top:1pt solid #E6DCCA;padding-top:8pt;line-height:1.8}
'''

NUM = '<span class="num">س%d)</span> '

def qblock(qn, q):
    q = clean(q)
    if 'class="bi-qa"' in q:
        q = q.replace('class="bi-qa"', 'class="bi-qa"', 1)
        q = re.sub(r'(<div class="bi-qa"[^>]*>)', lambda m: m.group(1) + (NUM % qn), q, count=1)
        return '<div class="q">%s</div>' % q
    return '<div class="q">%s%s</div>' % (NUM % qn, q)


def build(lid, H, root):
    i = H.find('window.STEPS=')
    j = H.find(';</script>', i)
    S = [x for x in json.loads(H[i + 13:j]) if not x.get('hide')]
    m = re.search(r'<h1>(.*?)</h1>', H, re.S)
    title = re.sub(r'<[^>]+>', '', html.unescape(m.group(1))).strip() if m else lid
    head = H[:H.find('window.STEPS=')]
    head = re.sub(r'<span class="em">.*?</span>', '', head, flags=re.S)
    tags = re.findall(r'<span class="tag">(.*?)</span>', head, re.S)
    tags = [EMO.sub('', re.sub(r'<[^>]+>', '', html.unescape(t))).strip(' :·|') for t in tags]
    tags = [t for t in tags if t]
    meta = ' · '.join(tags)
    AR_MONTHS = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
    _d = datetime.date.today()
    date = '%d %s %d' % (_d.day, AR_MONTHS[_d.month - 1], _d.year)
    body = ['<div class="cover"><div class="badge">آداب الإنجليزية · قواعد</div>',
            '<h1>%s</h1><div class="rule1"></div><div class="rule2"></div>' % html.escape(EMO.sub('', title)),
            '<div class="meta">%s</div>' % html.escape(meta),
            '<div class="cfoot"><b>الدرس كامل بالتمارين</b>كل كروت الشرح والأمثلة والأسئلة مع الإجابات في ترتيب الدرس<br>%s</div></div>' % date]
    key = []
    qn = 0
    for s in S:
        t = s['t']
        if t == 'section':
            body.append('<h2>' + clean(s['h']).strip() + '</h2>')
        elif t == 'learn':
            body.append(clean(s['h']))
        elif t in ('mc', 'tf'):
            qn += 1
            qb = [qblock(qn, s['q'])]
            if t == 'tf':
                qb.append('<div class="tf-opts"><span class="tf-opt">صح</span><span class="tf-opt">غلط</span></div>')
                why = clean(s.get('why', '') or '')
                key.append('س%d: %s%s' % (qn, 'صح' if s['ans'] else 'غلط', (' — ' + why) if why and why not in ('صح', 'غلط') else ''))
            else:
                for o in s['opts']:
                    qb.append('<div class="opt">%s</div>' % clean(o))
                key.append('س%d: %s' % (qn, clean(s['opts'][s['ans']])))
            body.append('<div class="qbox">%s</div>' % ''.join(qb))
        elif t == 'recall':
            qn += 1
            body.append('<div class="qbox">%s<div class="blank"></div><div class="blank"></div></div>' % qblock(qn, s['q']))
            key.append('س%d: %s' % (qn, clean(s['a'])))
        elif t == 'write':
            qn += 1
            body.append('<div class="qbox">%s<div class="blank"></div><div class="blank"></div><div class="blank"></div></div>' % qblock(qn, s['q']))
            if s.get('a'):
                key.append('س%d (إجابة نموذجية): %s' % (qn, clean(s['a'])))
        elif t == 'end':
            if s.get('teaser'):
                body.append('<div class="u">%s</div>' % clean(s['teaser']))
            if s.get('extra'):
                body.append('<div class="src">%s</div>' % clean(s['extra']))
    if key:
        body.append('<div class="ansh">الإجابات</div>')
        body.extend('<div class="ansbox">%s</div>' % k for k in key)
    return ('<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>%s</title>'
            '<style>%s</style></head><body>' % (html.escape(title), CSS % {'r': root}) + '\n'.join(body) + '</body></html>')

for lid in ONLY:
    f = os.path.join(SITE, 'lessons', lid + '.html')
    H = open(f, encoding='utf-8').read()
    if 'window.STEPS=' not in H:
        print('skip (no STEPS)', lid); continue
    hp = os.path.join('/tmp/pdfbuild', lid + '.html')
    open(hp, 'w', encoding='utf-8').write(build(lid, H, SITE))
    pdf = os.path.join(OUT, lid + '.pdf')
    r = subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu',
                        '--allow-file-access-from-files', '--no-pdf-header-footer',
                        '--virtual-time-budget=4000', '--print-to-pdf=' + pdf, 'file://' + hp],
                       capture_output=True, text=True)
    print(lid, os.path.getsize(pdf) if os.path.exists(pdf) else 'FAILED', r.stderr[-200:] if not os.path.exists(pdf) else '')
