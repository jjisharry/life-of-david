from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import re

class Site(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=[]; self.links=[]; self.checks=[]; self.assets=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a: self.ids.append(a['id'])
        if tag=='a': self.links.append(a['href'])
        if tag=='input' and a.get('aria-label','').startswith('Mark session'): self.checks.append(a['aria-label'])
        if tag in ('script','img'): self.assets.append(a['src'])
        if tag=='link': self.assets.append(a['href'])

public=Path(__file__).resolve().parents[1]/'public'
site=Site()
site.feed((public/'index.html').read_text())
assert len(site.ids)==len(set(site.ids))
assert all(link[1:] in site.ids for link in site.links if link.startswith('#'))
assert len([i for i in site.ids if re.fullmatch(r'act-\d+',i)])==7
assert len(site.checks)==len(set(site.checks))==40
assert all((public/urlsplit(p).path).is_file() for p in site.assets)
guide=Site()
guide.feed((public/'guide.html').read_text())
assert len(guide.ids)==len(set(guide.ids))
assert all((public/urlsplit(p).path).is_file() for p in guide.assets)
assert all(link[1:] in guide.ids for link in guide.links if link.startswith('#'))
assert 'guide.html' in site.links and 'site-menu' in site.ids and 'site-menu' in guide.ids
assert not guide.checks
for path,heading in [('index.html','The Life of David'),('guide.html','Study Guide')]:
    page=(public/path).read_text()
    bar=re.search(r'<header class="site-bar">.*?</header>',page,re.S).group(0)
    assert 'id="menu-open"' in bar and '<h1' not in bar
    assert page.index(bar) < page.index('<main') < page.index(f'<h1 id="title">{heading}</h1>')
    assert 'style.css?v=uniform-cards-1' in page
psalm_links=[link for link in guide.links if link.startswith('./#session-')]
assert len(psalm_links)==73 and all(link.split('#',1)[1] in site.ids for link in psalm_links)
assert any(parse_qs(urlsplit(link).query).get('search') == ['2 Samuel 7:8-16'] for link in guide.links)
home=(public/'index.html').read_text()
historical_notes=re.findall(r'<h4>Historical context</h4><p class="historical-context">(.*?)</p>',home)
assert len(historical_notes)==40 and all(len(note.split())>=45 for note in historical_notes)
assert not re.search(r'<h4>Theology</h4>|<strong>Reflect:</strong>|class="reflection"',home)
session_bodies=home.split('<div class="session-body">')[1:]
assert len(session_bodies)==40
for session in session_bodies:
    assert session.index('class="historical-context"') < session.index('class="readings"')
    assert '<details class="inline-reading" data-reading=' in session
refs=[]
for link in site.links:
    p=urlsplit(link)
    if p.netloc=='www.biblegateway.com':
        q=parse_qs(p.query)
        assert p.scheme=='https' and p.path=='/passage/' and q['version']==['NLT']
        refs+=q['search']
assert len(refs)==161 and all('–' not in ref for ref in refs)
assert set(['1 Chronicles 11-12','1 Chronicles 14','1 Chronicles 13','1 Chronicles 15-16','Zechariah 12:7-13:1']) <= set(refs)
expected=[*range(3,10),*range(11,33),*range(34,42),*range(51,66),68,69,70,86,101,103,108,109,110,122,124,131,133,*range(138,146)]
assert len(expected)==73
assert Counter(int(ref.split()[1]) for ref in refs if re.fullmatch(r'Psalm \d+',ref)) == Counter([2,89,*expected])
print('PASS: 40 controls, 7 acts, 73+2 unique Psalms, all anchors/assets and all 161 session NLT URLs, and 73 guide links.')

css=(public/'style.css').read_text()
font_urls=re.findall(r"src:url\('([^']+\.woff2)'\)",css)
assert sorted(font_urls)==['fonts/inter-roman.woff2','fonts/source-serif-4-roman.woff2']
assert all((public/p).read_bytes().startswith(b'wOF2') for p in font_urls)
print('PASS: both local WOFF2 font files are present.')

assert '.session[open]>summary::after,.inline-reading[open]>summary::after{content:"−"}' in css
assert '.session>summary::after,.inline-reading>summary::after{content:"+"' in css
assert '.session[open] summary::after' not in css
print('PASS: each summary icon is scoped to its own disclosure state.')

assert ".session:target" not in css and ":focus-visible{outline:" in css
