"""Public channel/video metadata, no OAuth or arbitrary URL requests."""
import re
from urllib.parse import urlsplit, unquote, urlencode
from datetime import datetime, timedelta
from trends import YT, clean, now, timestamp
CHANNEL=re.compile(r'UC[A-Za-z0-9_-]{22}')
VIDEO=re.compile(r'[A-Za-z0-9_-]{11}')

def channel_ref(value):
    ref=clean(value,300)
    if '://' in ref or ref.startswith(('youtube.com/','www.youtube.com/')):
        u=urlsplit(ref if '://' in ref else 'https://'+ref)
        if u.scheme not in ('https','http') or u.hostname not in ('www.youtube.com','youtube.com','m.youtube.com'):
            raise ValueError('Chỉ nhập URL kênh YouTube.')
        p=[unquote(x) for x in u.path.split('/') if x]
        if not p: raise ValueError('URL không phải kênh.')
        if p[0] in ('channel','user') and len(p)>=2: ref=p[1] if p[0]=='channel' else 'user:'+p[1]
        elif p[0].startswith('@'): ref=p[0]
        else: raise ValueError('Dùng link @handle hoặc /channel/UC…; không dùng link video hay /c/.')
    if CHANNEL.fullmatch(ref): return {'id':ref}
    if ref.startswith('@') and 2<=len(ref)<=101 and not re.search(r'[\s/?#&]',ref): return {'forHandle':ref}
    if re.fullmatch(r'user:[A-Za-z0-9_.-]{1,100}',ref): return {'forUsername':ref[5:]}
    raise ValueError('Nhập @handle, ID UC… hoặc URL kênh YouTube.')

def duration_seconds(value):
    m=re.fullmatch(r'P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?',value or '')
    if not m: return None
    return sum(int(x or 0)*factor for x,factor in zip(m.groups(),(86400,3600,60,1)))

def count(v):
    return str(v) if re.fullmatch(r'\d{1,20}',str(v)) else None

def channel_data(d,request):
    key=clean(d.get('key'),200)
    if not re.fullmatch(r'[A-Za-z0-9_-]{10,200}',key): raise ValueError('Nhập YouTube Data API key hợp lệ.')
    ref=channel_ref(d.get('channel'))
    limit=d.get('limit',30)
    if limit not in (15,30,50): raise ValueError('Số video cần lấy không hợp lệ.')
    def get(path,params): return request(YT+'/'+path+'?'+urlencode({**params,'key':key}))
    result=get('channels',{'part':'snippet,statistics,contentDetails',**ref})
    channels=result.get('items',[])
    if not channels: raise ValueError('Không tìm thấy kênh. Kiểm tra @handle hoặc ID.')
    c=channels[0]; cid=c.get('id','')
    if not CHANNEL.fullmatch(cid): raise ValueError('YouTube trả ID kênh không hợp lệ.')
    sn=c.get('snippet',{}); st=c.get('statistics',{}); uploads=c.get('contentDetails',{}).get('relatedPlaylists',{}).get('uploads','')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',uploads): raise ValueError('Kênh không có danh sách video tải lên.')
    pl=get('playlistItems',{'part':'contentDetails','playlistId':uploads,'maxResults':limit})
    ids=list(dict.fromkeys(x.get('contentDetails',{}).get('videoId','') for x in pl.get('items',[]) if VIDEO.fullmatch(x.get('contentDetails',{}).get('videoId',''))))
    data=get('videos',{'part':'snippet,statistics,contentDetails','id':','.join(ids)}) if ids else {'items':[]}
    items=[]
    for v in data.get('items',[]):
        vid=v.get('id',''); vs=v.get('snippet',{}); stats=v.get('statistics',{})
        if vid not in ids or vs.get('channelId')!=cid: continue
        items.append({'id':vid,'title':clean(vs.get('title'),300),'published':clean(vs.get('publishedAt'),40),
                      'duration':duration_seconds(v.get('contentDetails',{}).get('duration')),
                      'views':count(stats.get('viewCount')),'likes':count(stats.get('likeCount')),'comments':count(stats.get('commentCount'))})
    return {'channel':{'id':cid,'title':clean(sn.get('title'),200),'country':clean(sn.get('country'),5),
            'subscribers':None if st.get('hiddenSubscriberCount') else count(st.get('subscriberCount')),
            'views':count(st.get('viewCount')),'videoCount':count(st.get('videoCount'))},'items':items,'at':timestamp(),'limit':limit}

DEFAULT_DISCOVERY_QUERIES=('Minecraft sinh tồn','Minecraft nhưng','Minecraft thử thách','Minecraft mod','Minecraft khám phá')

def discover_videos(d,request):
    """Search multiple broad Vietnamese concept queries, then rank by raw viewCount.
    No channel stats or subscriber filtering; no derived performance metrics."""
    from trends import vietnamese_signal
    key=clean(d.get('key'),200)
    if not re.fullmatch(r'[A-Za-z0-9_-]{10,200}',key):
        raise ValueError('Nhập YouTube Data API key hợp lệ.')
    raw=d.get('queries',list(DEFAULT_DISCOVERY_QUERIES))
    if not isinstance(raw,list): raise ValueError('Danh sách từ khóa không hợp lệ.')
    queries=list(dict.fromkeys(clean(q,120) for q in raw if isinstance(q,str) and q.strip()))[:6]
    if not queries: raise ValueError('Nhập ít nhất một từ khóa.')
    days=d.get('days',30)
    if days not in (7,30,90): raise ValueError('Chọn 7, 30 hoặc 90 ngày.')
    duration=d.get('duration','long')
    if duration not in ('long','medium','any'): raise ValueError('Thời lượng không hợp lệ.')
    pages=d.get('pages',1)
    if pages not in (1,2): raise ValueError('Chọn 1 hoặc 2 trang mỗi từ khóa.')
    minimum=d.get('min_views',0)
    if not isinstance(minimum,int) or not 0<=minimum<=1000000000: raise ValueError('Lượt xem tối thiểu không hợp lệ.')
    def get(path,params): return request(YT+'/'+path+'?'+urlencode({**params,'key':key}))
    cutoff=now()-timedelta(days=days)
    ids={}; searched=0; warnings=[]
    for q in queries:
        params={'part':'snippet','q':q,'type':'video','order':'viewCount','regionCode':'VN','relevanceLanguage':'vi',
                'publishedAfter':cutoff.isoformat(timespec='seconds').replace('+00:00','Z'),
                'videoDuration':duration,'maxResults':50}
        for _ in range(pages):
            try:
                data=get('search',params);searched+=1
            except ValueError as e:
                # Stop instead of repeatedly hitting a quota/auth/network failure.
                if not ids: raise
                warnings.append('Dừng tìm kiếm: '+str(e));break
            for x in data.get('items',[]):
                vid=x.get('id',{}).get('videoId','')
                if VIDEO.fullmatch(vid): ids.setdefault(vid,None)
            if not data.get('nextPageToken'): break
            params['pageToken']=data['nextPageToken']
        if warnings: break
    items=[]; scanned=0
    seq=list(ids)
    for offset in range(0,len(seq),50):
        batch=seq[offset:offset+50]
        try: detail=get('videos',{'part':'snippet,statistics,contentDetails','id':','.join(batch)})
        except ValueError as e:
            if not scanned: raise
            warnings.append('Không thể tải hết video: '+str(e));break
        for v in detail.get('items',[]):
            vid=v.get('id',''); s=v.get('snippet',{}); stats=v.get('statistics',{})
            if vid not in batch: continue
            scanned+=1
            signal=vietnamese_signal(s)
            if not signal or s.get('liveBroadcastContent') in ('live','upcoming'): continue
            try: published=datetime.fromisoformat(s.get('publishedAt','').replace('Z','+00:00'))
            except (ValueError,AttributeError): continue
            if published.tzinfo is None or published<cutoff: continue
            sec=duration_seconds(v.get('contentDetails',{}).get('duration'))
            if duration=='long' and (sec is None or sec<1200): continue
            if duration=='medium' and (sec is None or not 240<=sec<=1200): continue
            views=count(stats.get('viewCount'))
            if views is None or int(views)<minimum: continue
            items.append({'id':vid,'title':clean(s.get('title'),300),'channel':clean(s.get('channelTitle'),200),
                          'published':clean(s.get('publishedAt'),40),'duration':sec,'views':views,'language':signal})
    items.sort(key=lambda v:int(v['views']),reverse=True)
    return {'items':items[:60],'at':timestamp(),'queries':queries,'days':days,'duration':duration,
            'searched':searched,'candidates':len(ids),'scanned':scanned,'matched':len(items),'warnings':warnings}
