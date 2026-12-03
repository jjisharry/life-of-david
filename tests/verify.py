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
refs=[]
for link in site.links:
    p=urlsplit(link)
    if p.netloc=='www.biblegateway.com':
        q=parse_qs(p.query)
        assert p.scheme=='https' and p.path=='/passage/' and q['version']==['NLT']
        refs+=q['search']
assert len(refs)==162 and all('–' not in ref for ref in refs)
assert set(['1 Chronicles 11-12','1 Chronicles 14','1 Chronicles 13','1 Chronicles 15-16','Zechariah 12:7-13:1']) <= set(refs)
expected=[*range(3,10),*range(11,33),*range(34,42),*range(51,66),68,69,70,86,101,103,108,109,110,122,124,131,133,*range(138,146)]
assert len(expected)==73
assert Counter(int(ref.split()[1]) for ref in refs if re.fullmatch(r'Psalm \d+',ref)) == Counter([2,89,*expected])
print('PASS: 40 controls, 7 acts, 73+2 unique Psalms, all anchors/assets and all 162 NLT URLs.')
