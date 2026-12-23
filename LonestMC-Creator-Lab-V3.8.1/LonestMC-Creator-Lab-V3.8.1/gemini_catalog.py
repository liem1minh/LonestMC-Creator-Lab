"""Fail-closed intersection of Gemini's model API and official Free Tier pricing."""
import html
import re
import urllib.request
from urllib.parse import urlsplit
from html.parser import HTMLParser

PRICING_URL = 'https://aistudio.google.com/docs/pricing.md'

class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables=[]; self.table=None; self.row=None; self.cell=None
    def handle_starttag(self, tag, attrs):
        if tag=='table': self.table=[]
        elif tag=='tr' and self.table is not None: self.row=[]
        elif tag in ('th','td') and self.row is not None: self.cell=[]
    def handle_data(self, data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self, tag):
        if tag in ('th','td') and self.cell is not None:
            self.row.append(' '.join(' '.join(self.cell).split())); self.cell=None
        elif tag=='tr' and self.row is not None:
            self.table.append(self.row); self.row=None
        elif tag=='table' and self.table is not None:
            self.tables.append(self.table); self.table=None

def normalize(value):
    return ' '.join(html.unescape(value).strip().lower().split())

def standard_rows(section):
    # The official page has per-model Standard tables, followed by Batch, Flex etc.
    # Accept the FIRST table only, with an explicitly named Free Tier column.
    parser=Tables(); parser.feed(section)
    if parser.tables: return parser.tables[0]
    # Markdown-table variant.
    rows=[]
    for line in section.splitlines():
        if line.strip().startswith('|'):
            rows.append([x.strip() for x in line.strip().strip('|').split('|')])
        elif rows: break
    return rows

def free_standard(rows):
    if not rows: return False
    head=[normalize(x) for x in rows[0]]
    if 'free tier' not in head or head[0] not in ('feature',''): return False
    idx=head.index('free tier')
    prices={'input':[], 'output':[]}
    for row in rows[1:]:
        if len(row)<=idx: continue
        label=normalize(row[0])
        for key in prices:
            if label.startswith(key+' price'):
                prices[key].append(normalize(row[idx]))
    return all(values and all(re.fullmatch(r'free of charge[*.]*',v) for v in values) for values in prices.values())

def parse_free_models(doc):
    # The model id belongs to the per-model heading, not to an arbitrary link.
    # Accept both official Markdown headings and HTML h2 headings.
    doc=re.sub(r'<h2\b[^>]*\bid=["\'](gemini-[a-z0-9.-]+)["\'][^>]*>.*?</h2>',r'\n## Model {#\1}\n',doc,flags=re.I|re.S)
    blocks=re.split(r'(?m)^##\s+',doc)
    free=set()
    for block in blocks[1:]:
        heading, _, body=block.partition('\n')
        match=re.search(r'\{#(gemini-[a-z0-9.-]+)\}\s*$',heading)
        if not match: continue
        # Require standard pricing, not a free Batch/other service table.
        standard=re.search(r'(?im)^\s*(?:<[^>]+>\s*)?Standard(?:\s*</[^>]+>)?\s*$',body)
        if not standard: continue
        # Don't accidentally interpret a later Batch/Flex table as Standard.
        standard_body=re.split(r'(?im)^\s*(?:<[^>]+>\s*)?(?:Batch|Flex|Priority|Contributor)(?:\s*</[^>]+>)?\s*$',body[standard.end():],maxsplit=1)[0]
        if free_standard(standard_rows(standard_body)):
            free.add(match.group(1))
    return free

def fetch_pricing():
    try:
        req=urllib.request.Request(PRICING_URL,headers={'Accept':'text/markdown, text/plain, text/html','User-Agent':'LonestMC-Creator-Lab/3.5'})
        with urllib.request.urlopen(req,timeout=15) as res:
            if urlsplit(res.geturl()).hostname not in ('aistudio.google.com','ai.google.dev'):
                raise ValueError('Nguồn bảng giá không đúng.')
            data=res.read(4000001)
            if len(data)>4000000: raise ValueError('Bảng giá quá lớn.')
        found=parse_free_models(data.decode('utf-8'))
        if found: return found
    except (OSError, UnicodeError, ValueError): pass
    raise ValueError('Không xác minh được Free Tier từ bảng giá Google; không thử model cloud chưa xác minh.')

def intersect(available, free, is_text, rank):
    return sorted({m for m in available if m in free and is_text('gemini',m)},key=rank)
