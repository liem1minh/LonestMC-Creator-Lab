"""Trend research: official YouTube Data API, Google Trends RSS and CSV export."""
import csv, io, re, json
import urllib.request, urllib.parse, urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

YT='https://www.googleapis.com/youtube/v3'
RSS='https://trends.google.com/trending/rss?geo=VN'
def now(): return datetime.now(timezone.utc)
def timestamp(): return now().isoformat(timespec='seconds').replace('+00:00','Z')
def clean(x,n=200): return str(x or '').strip()[:n]
VI_MARKS=re.compile(r'[ăâđêôơưạ-ỹ]',re.I)
VI_WORDS=re.compile(r'\b(?:tôi|mình|chơi|sinh tồn|thử thách|quái vật|khám phá|đánh bại|biến thành|thế giới|ngày|xây dựng)\b',re.I)
def is_vi(lang):
    return clean(lang,30).lower().replace('_','-').split('-')[0]=='vi'
def vietnamese_signal(snippet):
    audio=clean(snippet.get('defaultAudioLanguage'),30)
    lang=clean(snippet.get('defaultLanguage'),30)
    if is_vi(audio): return 'Âm thanh: vi'
    if audio and audio.lower() not in ('und','zxx','mul'): return ''
    if is_vi(lang): return 'Ngôn ngữ video: vi'
    title=clean(snippet.get('title'),300)
    if VI_WORDS.search(title) or len(VI_MARKS.findall(title))>=2: return 'Tiêu đề có dấu hiệu tiếng Việt'
    return ''

def youtube(d, request):
    key=clean(d.get('key'),1024)
    if not key or not re.fullmatch(r'[A-Za-z0-9_-]{10,200}',key): raise ValueError('Nhập YouTube Data API key hợp lệ (khác key Gemini).')
    query=clean(d.get('query'),120) or 'Minecraft sinh tồn'
    days=d.get('days',7)
    if days not in (1,7,30,90): raise ValueError('Khung thời gian không hợp lệ.')
    order=d.get('order','relevance')
    if order not in ('date','viewCount','relevance'): order='relevance'
    duration=d.get('duration','long')
    if duration not in ('any','long','medium'): duration='long'
    mode=d.get('mode','vi')
    if mode not in ('vi','vn','all'): mode='vi'
    # VN region means availability to viewers, not the creator or audience country.
    params={'part':'snippet','type':'video','q':query,'regionCode':'VN','relevanceLanguage':'vi','publishedAfter':(now()-timedelta(days=days)).isoformat(timespec='seconds').replace('+00:00','Z'),'order':order,'videoDuration':duration,'maxResults':50,'key':key}
    items=[]; seen=set(); scanned=0
    for page in range(2 if mode!='all' else 1):
        data=request(YT+'/search?'+urllib.parse.urlencode(params))
        ids=list(dict.fromkeys(x.get('id',{}).get('videoId','') for x in data.get('items',[]) if re.fullmatch(r'[A-Za-z0-9_-]{11}',x.get('id',{}).get('videoId','')) and x.get('id',{}).get('videoId','') not in seen))
        seen.update(ids)
        if ids:
            detail=request(YT+'/videos?'+urllib.parse.urlencode({'part':'snippet,statistics,contentDetails','id':','.join(ids),'key':key}))
            byid={x['id']:x for x in detail.get('items',[])}
            countries={}
            if mode=='vn':
                channel_ids=list(dict.fromkeys(x.get('snippet',{}).get('channelId','') for x in byid.values() if re.fullmatch(r'[A-Za-z0-9_-]{1,64}',x.get('snippet',{}).get('channelId',''))))
                if channel_ids:
                    channels=request(YT+'/channels?'+urllib.parse.urlencode({'part':'snippet','id':','.join(channel_ids),'key':key}))
                    countries={c['id']:c.get('snippet',{}).get('country','').upper() for c in channels.get('items',[])}
            for id in ids:
                x=byid.get(id)
                if not x: continue
                scanned+=1
                s=x.get('snippet',{}); st=x.get('statistics',{})
                signal=vietnamese_signal(s)
                if mode=='vi' and not signal: continue
                if mode=='vn' and countries.get(s.get('channelId'))!='VN': continue
                items.append({'id':id,'title':clean(s.get('title'),300),'channel':clean(s.get('channelTitle')),'published':clean(s.get('publishedAt'),30),'views':clean(st.get('viewCount'),30),'duration':clean(x.get('contentDetails',{}).get('duration'),30),'language':signal,'country':countries.get(s.get('channelId'),'')})
        if len(items)>=15 or not data.get('nextPageToken'): break
        params['pageToken']=data['nextPageToken']
    return {'items':items[:30],'at':timestamp(),'query':query,'days':days,'mode':mode,'scanned':scanned}

def rss():
    try:
        req=urllib.request.Request(RSS,headers={'User-Agent':'LonestMC-Creator-Lab/3.0','Accept':'application/rss+xml, application/xml'})
        with urllib.request.urlopen(req,timeout=20) as r: raw=r.read(1000000)
        root=ET.fromstring(raw)
        if root.tag!='rss': raise ValueError()
        items=[]
        for x in root.findall('./channel/item')[:40]:
            title=clean(x.findtext('title'))
            if not title: continue
            traffic=next((e.text for e in x if e.tag.split('}')[-1]=='approx_traffic'),'')
            items.append({'title':title,'traffic':clean(traffic,40),'published':clean(x.findtext('pubDate'),80)})
        return {'items':items,'at':timestamp()}
    except (urllib.error.URLError,TimeoutError,OSError,ET.ParseError,ValueError):
        raise ValueError('Không tải được RSS Google Trends Việt Nam. Mở trang Trends hoặc nhập CSV xuất từ đó.') from None

def trends_csv(d):
    """Parse official public Explore CSV or Trending Now export; no inferred numbers."""
    raw=d.get('csv','')
    if not isinstance(raw,str) or not raw.strip() or len(raw)>220000: raise ValueError('Tệp CSV trống hoặc quá lớn (tối đa 220 KB).')
    try:
        sample=raw.lstrip('\ufeff')
        try: dialect=csv.Sniffer().sniff(sample[:4000],delimiters=',;\t')
        except csv.Error: dialect='excel'
        rows=[[clean(c,350) for c in r] for r in csv.reader(io.StringIO(sample),dialect) if any(c.strip() for c in r)]
    except (csv.Error,ValueError): raise ValueError('Không đọc được CSV.')
    if not rows: raise ValueError('CSV không có dữ liệu.')
    # Explore interest over time: preserve the original last observations, never interpret 0–100 as searches.
    for idx,row in enumerate(rows):
        first=row[0].casefold()
        if len(row)>1 and first in ('day','week','month','date','hour','ngày','tuần','tháng','giờ','thời gian'):
            data=[r for r in rows[idx+1:] if len(r)>=2 and re.match(r'\d{4}[-/]',r[0])]
            if not data: break
            return {'kind':'series','headers':row[:6],'rows':[r[:len(row[:6])] for r in data[-12:]],'at':timestamp()}
    items=[]; section=''
    for row in rows:
        first=row[0].casefold()
        if first in ('top','rising','hàng đầu','tăng','tăng lên','tăng mạnh','đang tăng','tăng vọt'): section=row[0];continue
        if len(row)<2 or first.startswith(('category','danh mục','trends','xu hướng','search query','cụm từ','query','related','chủ đề','search volume')): continue
        if not row[0] or not re.search(r'\d|breakout|đột phá|tăng vọt',row[1],re.I): continue
        items.append({'title':row[0],'value':row[1],'section':section})
        if len(items)>=80: break
    if not items: raise ValueError('Không nhận diện được CSV. Hãy xuất biểu đồ Mức độ quan tâm theo thời gian, Cụm từ tìm kiếm có liên quan hoặc danh sách Trending Now.')
    return {'kind':'terms','items':items,'at':timestamp()}
