"""Gameplay-first discovery; metadata-based relevance, not a compatibility guarantee."""
import re, json, random, unicodedata, urllib.parse
from concurrent.futures import ThreadPoolExecutor

GAMEPLAY={'adventure','worldgen','mobs','equipment','magic','technology','food','transportation','decoration','storage'}
# Known utility names and common utility-only project descriptions. Category labels alone are imperfect.
UTILITY_TITLE=re.compile(r"\b(?:xaero\w*|minimap|journey\s*map|world\s*map|sodium|embeddium|lithium|ferritecore|vein\s*miner|jei|rei|emi|jade|waila|iris|oculus|entity culling|mod menu|inventory tweaks|inventory profiles|appleskin|mouse tweaks|cloth config|architectury|geckolib|curios api|patchouli|kubejs|ftb quests|lootjs|framework|library|lib|api|performance|optimization|shader|resource pack)\b",re.I)
UTILITY_DESC=re.compile(r'^(?:a |an |the )?(?:client.side |server.side )?(?:library|api |framework|performance mod|optimization mod|mini.?map|world map|config library|utility library)\b',re.I)
# VN title/seed → English search vocabulary and relevant Modrinth categories.
THEMES=[
 ('Đảo & đại dương',('island','ocean','shipwreck','pirate','underwater','treasure','biển','đảo','hải tặc','đại dương','kho báu','thủy cung'),('island','ocean','pirate','shipwreck','treasure'),('worldgen','adventure','mobs')),
 ('Zombie',('zombie','undead','apocalypse','xác sống','thây ma','tận thế'),('zombie','apocalypse','horde','undead'),('mobs','adventure','worldgen')),
 ('Kinh dị',('horror','dweller','scary','kinh dị','ma quái','đáng sợ','bị nguyền'),('horror','dweller','creature','haunted'),('mobs','adventure','worldgen')),
 ('Rồng & quái thú',('dragon','dinosaur','khủng long','rồng','quái thú'),('dragon','dinosaur','creature','beast'),('mobs','adventure','equipment')),
 ('Tiến hóa & biến hình',('transformation','evolution','morph','biến hình','tiến hóa','hóa thân','biến thành'),('transformation','morph','evolution','origins'),('adventure','magic','mobs','equipment')),
 ('Boss & vũ khí',('boss','combat','weapon','sword','chiến đấu','vũ khí','thanh kiếm','thần linh','đánh bại'),('boss','combat','weapon','dungeon'),('mobs','equipment','adventure','magic')),
 ('Phép thuật',('magic','spell','wizard','phép thuật','pháp sư','ma thuật','siêu năng lực'),('magic','spell','wizard','ritual'),('magic','equipment','adventure')),
 ('Hầm ngục & chiều không gian',('dungeon','dimension','cave','hầm ngục','hang động','chiều không gian','khám phá','cổ vật'),('dungeon','dimension','cave','ruins'),('adventure','worldgen','mobs')),
 ('Máy móc & công nghệ',('technology','robot','factory','machine','công nghệ','nhà máy','robot','máy móc','tự động'),('automation','machine','technology','robot'),('technology','transportation','equipment')),
 ('Xây dựng & thuộc địa',('building','colony','village','xây dựng','thành phố','làng','đế chế','căn cứ'),('colony','village','building','settlement'),('adventure','decoration','technology')),
 ('Thế giới khắc nghiệt',('survival','winter','temperature','survival island','sinh tồn','băng giá','sa mạc','thiên tai'),('survival','temperature','weather','disaster'),('adventure','worldgen','mobs')),
 ('Không gian',('space','planet','rocket','không gian','vũ trụ','hành tinh'),('space','planet','rocket'),('worldgen','technology','adventure')),
 ('Sinh vật & sưu tập',('collection','animal','creature','thu thập','sưu tập','vườn thú','sinh vật'),('creature','animal','collection','artifact'),('mobs','adventure','equipment')),
]
def norm(x):
    text=unicodedata.normalize('NFD',str(x or '').casefold()).replace('đ','d')
    return ''.join(c for c in text if unicodedata.category(c)!='Mn')
def matches(text,keys):
    text=norm(text)
    return [k for k in keys if re.search(r'(?<!\w)'+re.escape(norm(k))+(r'(?:s|es)?' if k.isascii() and ' ' not in k else '')+r'(?!\w)',text)]
def choose_theme(d, rng=random):
    query=str(d.get('query','')).strip()[:120]
    # Explicit query outranks seed and category. Specific themes outrank generic survival.
    for text in [query, str(d.get('seed',''))+' '+str(d.get('prompt','')),str(d.get('category',''))]:
        ranked=[(len(matches(text,t[1])),i,t) for i,t in enumerate(THEMES)]
        score,_,theme=max(ranked,key=lambda r:(r[0],-r[1]))
        if score: return theme,query
    if query:
        return ('Từ khóa riêng',(),(query,),tuple(sorted(GAMEPLAY))),query
    return rng.choice(THEMES),''
def gameplay_hit(hit):
    cats=set(hit.get('categories') or [])|set(hit.get('display_categories') or [])
    title=str(hit.get('title',''));desc=str(hit.get('description',''))
    if not (cats & GAMEPLAY): return False
    if cats & {'library','optimization'} or UTILITY_TITLE.search(title) or UTILITY_DESC.search(desc): return False
    # Exclude mods clearly marked client-only (e.g. HUD/map tools), but allow ordinary content mods with unknown metadata.
    if hit.get('environment')=='client_only' or hit.get('client_side')=='required' and hit.get('server_side')=='unsupported': return False
    return True
def discover(d,request,verify,base,version_map,rng=random):
    v,l=version_map.get(d.get('version'),(None,None))
    if not v: raise ValueError('Hãy chọn đúng phiên bản Minecraft.')
    theme,query=choose_theme(d,rng)
    anchor=None
    anchor_id=str(d.get('anchor',''))
    if anchor_id:
        if not re.fullmatch(r'[A-Za-z0-9]{1,64}',anchor_id): raise ValueError('Mod trung tâm không hợp lệ.')
        project=request(base+'/project/'+anchor_id)
        hit={**project,'project_id':project.get('id'),'categories':(project.get('categories') or [])+(project.get('additional_categories') or [])}
        if hit.get('project_id')!=anchor_id or not gameplay_hit(hit): raise ValueError('Mod trung tâm không phải mod gameplay đủ điều kiện.')
        anchor=verify(hit)
        if not anchor: raise ValueError('Mod trung tâm không có file tương thích phiên bản/loader đã chọn.')
        query=hit.get('title','')[:120]
        theme,_=choose_theme({**d,'query':query,'seed':hit.get('description','')},rng)
    label,_,words,cats=theme
    mode=d.get('discovery','balanced')
    if mode not in ('balanced','novel','popular'): mode='balanced'
    search_terms=list(dict.fromkeys(([query] if query else [])+list(words)))[:3]
    if not query and mode!='popular': rng.shuffle(search_terms)
    alternate=search_terms[1:3]
    plans=[(search_terms[0],'relevance',False)]
    if alternate: plans.append((alternate[0],'relevance',False))
    # A separate low-download search, still within a real topic, discovers less familiar mods.
    if mode in ('novel','balanced'): plans.append((search_terms[0] if not alternate else alternate[-1],'relevance',True))
    elif mode=='popular': plans[0]=(search_terms[0],'downloads',False)
    hits={}; novel_ids=set()
    for q,order,novel in plans:
        facets=[['project_type:mod'],['versions:'+v],['categories:'+l],['categories:'+c for c in cats]]
        if novel: facets.append(['downloads<=250000'])
        result=request(base+'/search?'+urllib.parse.urlencode({'query':q,'facets':json.dumps(facets),'index':order,'limit':30}))
        for x in result.get('hits',[]):
            id=x.get('project_id','')
            if not re.fullmatch(r'[A-Za-z0-9]+',id) or not gameplay_hit(x): continue
            # Demand a term match for recognized subjects, even when Modrinth's relevance is fuzzy.
            broad=list(words)+([query] if query else [])
            if label!='Từ khóa riêng' and not matches(x.get('title','')+' '+x.get('description',''),broad):
                # Modrinth may use synonyms; skip when we cannot establish any topical cue.
                continue
            if id not in hits: hits[id]=x
            if novel: novel_ids.add(id)
    if not hits and not anchor: raise ValueError('Không tìm thấy mod gameplay đúng chủ đề/loader. Thử từ khóa tiếng Anh khác (boss, dungeon, dragon, island...) hoặc đổi phiên bản; không dùng mod tiện ích thay thế.')
    def rank(x):
        name=x.get('title','');description=x.get('description','')
        return len(matches(name,list(words)+([query] if query else [])))*4+len(matches(description,list(words)+([query] if query else [])))
    ranked=sorted(hits.values(),key=rank,reverse=True)
    if mode=='popular':
        ranked=sorted(ranked,key=lambda x:(rank(x),x.get('downloads') or 0),reverse=True)
    elif mode=='novel':
        ranked=sorted(ranked,key=lambda x:(x['project_id'] in novel_ids or (x.get('downloads') or 0)<=250000,rank(x)),reverse=True)
    else:
        # Interleave top topical results and long-tail results, not just the biggest downloads.
        rare=[x for x in ranked if x['project_id'] in novel_ids or (x.get('downloads') or 0)<=250000]
        mixed=[]
        for i,x in enumerate(ranked):
            if i<len(rare) and rare[i] not in mixed:mixed.append(rare[i])
            if x not in mixed:mixed.append(x)
        ranked=mixed
    with ThreadPoolExecutor(max_workers=5) as pool: verified=list(pool.map(verify,[x for x in ranked if x['project_id']!=anchor_id][:17 if anchor else 18]))
    mods=([anchor] if anchor else [])+[x for x in verified if x]
    if not mods: raise ValueError('Có mod gameplay liên quan nhưng không tìm được file đúng phiên bản/loader.')
    for m in mods:
        m['gameplay']=True
        m['topic']=label
        m['less_known']=0<m.get('downloads',0)<=250000
    return {'mods':mods,'theme':label,'queries':[q for q,_,_ in plans],'mode':mode,'anchor':anchor_id}
