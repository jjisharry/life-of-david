from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import urlencode
import re
import json

root=Path(__file__).resolve().parents[1]
public=root/'public'
source=(root/'supplied-plan.md').read_text()
main,appendices=source.split('# APPENDIX A',1)
acts=[]
for a in re.split(r'^# ACT ',main,flags=re.M)[1:]:
    head,*ss=re.split(r'^## Session ',a,flags=re.M)
    title,desc=next(re.finditer(r'^([IVX]+) — (.+)\n\s*\n\*(.+?)\*', head, re.M)).groups()[1:]
    act=dict(title=title.title(),desc=desc,sessions=[])
    acts.append(act)
    for s in ss:
        n,title,tail=re.match(r'(\d+) — (.+)\n\s*\n\*\*Reading:\*\*(.*)', s, re.S).groups()
        n=int(n)
        read,description=tail.strip().split('\n\n',1)
        description=description.split('\n---')[0].strip()
        if read.startswith('- '):
            readings=[l[2:] for l in read.splitlines() if l.startswith('- ')]
        else:
            readings=[]
            for part in read.split('; '):
                if part.startswith('Psalms '):
                    readings.extend('Psalm '+v for v in part[7:].split(', '))
                elif re.fullmatch(r'1 Chronicles [0-9–, ]+',part) and ', ' in part:
                    readings.extend('1 Chronicles '+x for x in part[13:].split(', '))
                else:
                    readings.append(part)
        act['sessions'].append(dict(n=n,title=title,readings=readings,description=description))

expected=[int(v) for v in re.search(r'^3, [\d, ]+\.',appendices,re.M).group().strip('.').split(', ')]
assert len(acts)==7 and len(expected)==len(set(expected))==73
entries=[s for a in acts for s in a['sessions']]
assert [s['n'] for s in entries]==list(range(1,41))
psalms = Counter(int(ref[6:]) for s in entries for ref in s['readings'] if re.fullmatch(r'Psalm \d+',ref))
assert set(psalms)==set(expected)|{2,89} and set(psalms.values())=={1}, psalms
notes={}
for line in (root/'src'/'commentary.txt').read_text().splitlines():
    if line.strip():
        n,h,t,q=line.split('|')
        assert int(n) not in notes and all(x.strip() for x in (h,t,q))
        notes[int(n)]=(h,t,q)
assert sorted(notes)==list(range(1,41))

associations={3:'The heading names David’s flight from Absalom.',7:'The heading names Cush the Benjaminite; the event is unknown.',18:'The heading names rescue from Saul and other enemies, and the song parallels 2 Samuel 22.',30:'The heading associates the psalm with a dedication; its precise occasion is uncertain.',34:'The heading describes David feigning madness before Abimelech; 1 Samuel 21 calls the ruler Achish.',51:'The heading connects the psalm with Nathan’s visit after David went to Bathsheba.',52:'The heading names Doeg the Edomite and his report to Saul.',54:'The heading names the Ziphites’ report to Saul.',56:'The heading describes the Philistines seizing David in Gath.',57:'The heading describes David fleeing Saul into a cave; the cave is not named.',59:'The heading names Saul’s surveillance of David’s house.',60:'The heading associates the psalm with campaigns involving Aram and Edom.',63:'The heading names the wilderness of Judah; it does not date the event.',142:'The heading mentions a cave but does not say which one.'}
extra={2:'Additional reading. Acts 4:25 attributes its words to David, but it has no Davidic heading in the Hebrew Psalter.',89:'Additional reading. Its Hebrew heading names Ethan the Ezrahite.'}

BOOKS = dict(zip(
    ('Ruth','1 Samuel','2 Samuel','1 Kings','2 Kings','1 Chronicles','2 Chronicles',
     'Psalm','Isaiah','Jeremiah','Ezekiel','Hosea','Amos','Micah','Zechariah',
     'Matthew','Luke','John','Acts','Romans','2 Timothy','Hebrews','Revelation'),
    'RUT 1SA 2SA 1KI 2KI 1CH 2CH PSA ISA JER EZK HOS AMO MIC ZEC MAT LUK JHN ACT ROM 2TI HEB REV'.split()))
catalog = {}

def parts(ref):
    book, chapter, verse, last, endverse = re.fullmatch(
        r'(.+) (\d+)(?::(\d+))?(?:[–-](\d+)(?::(\d+))?)?',ref).groups()
    code = BOOKS[book]
    if verse:
        start = f'{code}.{chapter}.{verse}'
        finish = f'{code}.{last}.{endverse}' if endverse else f'{code}.{chapter}.{last}'
        return [('passages',f'{start}-{finish}',ref)] if last else [('verses',start,ref)]
    return [('chapters',f'{code}.{c}',f'{book} {c}') for c in range(int(chapter),int(last or chapter)+1)]

def reader(ref):
    key = str(len(catalog)+1)
    ps = parts(ref)
    catalog[key] = [[kind, ident] for kind, ident, _ in ps]
    controls = ''.join(
        f'<option value="{i}">{escape(label)}</option>' for i,(_,_,label) in enumerate(ps))
    selector = f'<label>Chapter <select aria-label="Chapter in {escape(ref)}">{controls}</select></label>' if len(ps)>1 else ''
    url='https://www.biblegateway.com/passage/?'+urlencode({'search':ref.replace('–','-'),'version':'NLT'})
    return (f'<details class="inline-reading" data-reading="{key}">'
            f'<summary>{escape(ref)}</summary><div class="reading-panel">{selector}'
            '<p class="reading-status" role="status"></p><div class="reading-result"></div>'
            f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">Read {escape(ref)} on Bible Gateway ↗</a>'
            '</div></details>')

def link(ref):
    url='https://www.biblegateway.com/passage/?'+urlencode({'search':ref.replace('–','-'),'version':'NLT'})
    return f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{escape(ref)}</a>'

def session(s):
    n=s['n']
    h,t,q=notes[n]
    found=[x for x in (int(v[6:]) for v in s['readings'] if v.startswith('Psalm ')) if x in associations or x in extra]
    hints=''.join(f'<p class="note"><strong>Psalm {x}:</strong> {escape(associations.get(x) or extra[x])}</p>' for x in found)
    return f'''<details class="session" id="session-{n}" data-session="{n}">
  <summary><span class="num" aria-hidden="true"><span class="plain-num">{n:02}</span><span class="done-glyph">✓</span></span><span class="sr-only">Session {n}. </span><strong>{escape(s['title'])}</strong></summary>
  <div class="session-body">
  <h4>Read <span class="nlt">NLT</span></h4>
  <div class="readings">{''.join(reader(ref) for ref in s['readings'])}</div>
  {hints}<p>{escape(s['description'])}</p>
  <h4>Historical context</h4><p>{escape(h)}</p>
  <h4>Theology</h4><p>{escape(t)}</p>
  <p class="reflection"><strong>Reflect:</strong> {escape(q)}</p>
  <label class="completion" hidden><input type="checkbox" aria-label="Mark session {n} complete"> Mark complete</label>
  </div></details>'''

romans=['I','II','III','IV','V','VI','VII']
toc=''.join(f'<a href="#act-{i}"><span>{roman}</span>{escape(a["title"])}</a>' for i,(roman,a) in enumerate(zip(romans,acts),1))
sections=''.join(f'''<section id="act-{i}" class="act" aria-labelledby="act-title-{i}">
<div class="act-head"><p class="eyebrow">ACT {roman}</p><h3 id="act-title-{i}">{escape(a['title'])}</h3><p class="strand">{escape(a['desc'])}</p></div>
{''.join(map(session,a['sessions']))}</section>''' for i,(roman,a) in enumerate(zip(romans,acts),1))
themes=appendices.split('# APPENDIX C',1)[1].split('# APPENDIX D',1)[0]
pairs=re.findall(r'^## \d+\. (.+)\n\n([^\n]+)',themes,re.M)
assert len(pairs)==7
guide=f'''<h2>The central passage</h2><p>{link('2 Samuel 7:8–16')} is the theological center of the plan. God’s promise to David carries the story beyond the achievements and failures of one king.</p>
<h2>Seven themes to follow</h2><ul>{''.join(f'<li><strong>{escape(title)}.</strong> {escape(question)}</li>' for title,question in pairs)}</ul>
<h2>Psalm index</h2><p class="note">Find each of the 73 traditionally Davidic Psalms by the session where it is read.</p>
<ul class="chips">{''.join(f'<li><a href="./#session-{next(s["n"] for s in entries if "Psalm "+str(p) in s["readings"])}" aria-label="Find Psalm {p} in the plan">{p}</a></li>' for p in expected)}</ul>'''
def with_menu(page, current, heading):
    menu=(root/'src'/'menu.html').read_text(encoding='utf-8')
    values={'PLAN': ' aria-current="location"', 'GUIDE': ' aria-current="page"'}
    for place, value in values.items():
        menu=menu.replace(f'%%{place}_CURRENT%%', value if place==current else '')
    return page.replace('%%MENU%%',menu.rstrip()).replace('%%PAGE_HEADING%%',escape(heading))

html=(root/'src'/'template.html').read_text(encoding='utf-8').replace('%%TOC%%',toc).replace('%%ACTS%%',sections)
(public/'index.html').write_text(with_menu(html,'PLAN','The Life of David'),encoding='utf-8')
guide_html=(root/'src'/'guide.html').read_text(encoding='utf-8').replace('%%GUIDE%%',guide)
(public/'guide.html').write_text(with_menu(guide_html,'GUIDE','Study Guide'),encoding='utf-8')
(root/'src'/'readings.json').write_text(json.dumps(catalog,indent=2)+'\n')
print(f'Built {len(entries)} sessions, {len(acts)} acts, {len(expected)} Davidic Psalms plus {len(extra)} supplemental psalms, {sum(len(s["readings"]) for s in entries)} session links.')
