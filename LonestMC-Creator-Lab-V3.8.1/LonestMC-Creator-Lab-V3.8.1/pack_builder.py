"""Resolve Modrinth roots and required dependency metadata. No JAR execution or download."""
import base64, io, json, re, unicodedata, zipfile
from urllib.parse import urlencode, quote, urlsplit

MR='https://api.modrinth.com/v2'
ID=re.compile(r'[A-Za-z0-9]{1,64}')
REF=re.compile(r'[A-Za-z0-9_.-]{1,120}')
PERF={'forge':['embeddium','ferrite-core','entityculling'],'neoforge':['sodium','ferrite-core','entityculling']}
def norm(s):
    return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',str(s)).lower())
def safe_file(f):
    filename=f.get('filename',''); url=f.get('url',''); hashes=f.get('hashes',{})
    if not isinstance(filename,str) or not re.fullmatch(r'[^/\\:*?"<>|\x00-\x1f]{1,180}\.jar',filename,re.I):return None
    if '..' in filename or filename.startswith('.') or re.search(r'[-.](sources|javadoc|dev)\.jar$',filename,re.I):return None
    if not isinstance(url,str) or urlsplit(url).scheme!='https' or urlsplit(url).hostname not in ('cdn.modrinth.com',):return None
    if not isinstance(hashes,dict) or not re.fullmatch(r'[a-fA-F0-9]{40}',hashes.get('sha1','')) or not re.fullmatch(r'[a-fA-F0-9]{128}',hashes.get('sha512','')):return None
    if not isinstance(f.get('size'),int) or f['size']<=0:return None
    return {'filename':filename,'url':url,'hashes':{k:hashes[k] for k in ('sha1','sha512')},'size':f['size']}
def choose_file(v):
    candidates=[(f,safe_file(f)) for f in v.get('files',[]) if isinstance(f,dict) and f.get('file_type') not in ('sources-jar','dev-jar','javadoc-jar')]
    good=[(f,s) for f,s in candidates if s]
    primary=[s for f,s in good if f.get('primary')]
    return primary[0] if len(primary)==1 else good[0][1] if len(good)==1 else None

def build(d,request,version_map):
    mc,loader=version_map.get(d.get('version'),(None,None))
    if not mc: raise ValueError('Chọn đúng phiên bản Minecraft.')
    roots=d.get('roots',[])
    if not isinstance(roots,list) or not 1<=len(roots)<=30: raise ValueError('Nhập 1–30 mod chính/bổ trợ.')
    if not all(isinstance(r,dict) and isinstance(r.get('name'),str) and r['name'].strip() and len(r['name'])<=160 for r in roots):
        raise ValueError('Danh sách mod không hợp lệ.')
    projects={};versions={};selected={};issues=[];optional=[];conflicts=[];skipped=[]
    def issue(message):
        if message not in issues:issues.append(message)
    def get(path,params=None):return request(MR+path+('?' +urlencode(params) if params else ''))
    def project(ref):
        if not isinstance(ref,str) or not REF.fullmatch(ref) or '..' in ref:raise ValueError('ID/slug không hợp lệ.')
        if ref in projects:return projects[ref]
        p=get('/project/'+quote(ref,safe=''))
        if not isinstance(p,dict) or not ID.fullmatch(p.get('id','')) or p.get('project_type')!='mod':
            raise ValueError('Không phải dự án mod Modrinth.')
        projects[ref]=p;projects[p['id']]=p
        return p
    def resolve_root(name,ref):
        if ref and REF.fullmatch(ref):return project(ref)
        slug=re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-')
        if slug:
            try:
                p=project(slug)
                if norm(p.get('title',''))==norm(name) or norm(p.get('slug',''))==norm(name):return p
            except ValueError:pass
        hits=get('/search',{'query':name,'facets':json.dumps([['project_type:mod']]),'limit':20}).get('hits',[])
        matches=[h for h in hits if norm(h.get('title',''))==norm(name) or norm(h.get('slug',''))==norm(name)]
        ids=list(dict.fromkeys(h.get('project_id') for h in matches if ID.fullmatch(h.get('project_id',''))))
        if len(ids)!=1:raise ValueError('Không xác định được mod chính xác; nhập slug/ID Modrinth hoặc kiểm tra CurseForge.')
        return project(ids[0])
    def compatible(v,pid):
        return isinstance(v,dict) and v.get('project_id')==pid and ID.fullmatch(v.get('id','')) and mc in v.get('game_versions',[]) and loader in v.get('loaders',[])
    def version_by_id(vid):
        if not isinstance(vid,str) or not ID.fullmatch(vid):raise ValueError('Version ID không hợp lệ.')
        if vid not in versions:versions[vid]=get('/version/'+vid)
        return versions[vid]
    def pick(p,pin):
        if pin:
            v=version_by_id(pin)
            if not compatible(v,p['id']):raise ValueError('File được yêu cầu không đúng Minecraft/loader.')
            return v
        vs=get('/project/'+p['id']+'/version',{'loaders':json.dumps([loader]),'game_versions':json.dumps([mc]),'include_changelog':'false'})
        vs=[x for x in vs if compatible(x,p['id']) and choose_file(x)]
        vs.sort(key=lambda x:(x.get('version_type')=='release',x.get('date_published','')),reverse=True)
        if not vs:raise ValueError('Không có JAR xác minh được cho phiên bản/loader này.')
        return vs[0]
    def visit(p,pin='',role='dependency',parent=''):
        pid=p['id']; title=str(p.get('title',pid))[:160]
        if pid in selected:
            old=selected[pid]
            if pin and old['versionId']!=pin:issue(title+': yêu cầu hai version khác nhau ('+old['versionId']+' / '+pin+').')
            if parent and parent not in old['requiredBy']:old['requiredBy'].append(parent)
            if role=='core':old['role']='core'
            elif role=='extra' and old['role']!='core':old['role']='extra'
            return
        if len(selected)>=80:issue('Vượt giới hạn 80 mod/phụ thuộc; hãy chia nhỏ pack.');return
        try:v=pick(p,pin)
        except ValueError as e:issue(title+': '+str(e));return
        f=choose_file(v)
        if not f:issue(title+': không xác định được JAR chính hoặc thiếu hash/URL hợp lệ.');return
        row={'id':pid,'name':title,'slug':str(p.get('slug',''))[:120],'versionId':v['id'],'release':str(v.get('version_number',''))[:100],
             'type':v.get('version_type',''),'role':role,'requiredBy':[parent] if parent else [],'file':f,
             'client':p.get('client_side','unknown'),'server':p.get('server_side','unknown')}
        if row['client']=='unsupported':
            issue(title+': metadata báo không hỗ trợ client; chưa thể xuất pack chơi đơn.')
        selected[pid]=row
        if any(x.get('file_type')=='required-resource-pack' for x in v.get('files',[]) if isinstance(x,dict)):issue(title+': có resource pack bắt buộc; cần kiểm tra và thêm thủ công.')
        for dep in v.get('dependencies',[]):
            if not isinstance(dep,dict):continue
            kind=dep.get('dependency_type');did=dep.get('project_id');vid=dep.get('version_id');label=dep.get('file_name') or did or vid or 'không rõ'
            if kind=='embedded':continue
            if kind=='optional':
                optional.append({'parent':title,'ref':str(label)[:160]});continue
            if kind=='incompatible':
                if vid and not did:
                    try:did=version_by_id(vid).get('project_id')
                    except ValueError:issue(title+': không xác minh được khai báo xung đột '+str(label))
                if did:conflicts.append((pid,did,vid))
                else:issue(title+': khai báo xung đột không xác định được dự án.')
                continue
            if kind!='required':continue
            try:
                if vid:
                    exact_project=version_by_id(vid).get('project_id')
                    if did and did!=exact_project:raise ValueError('Project ID không khớp version phụ thuộc.')
                    did=did or exact_project
                if not did:raise ValueError('phụ thuộc ngoài Modrinth hoặc thiếu ID: '+str(label)[:160])
                pp=project(did)
                visit(pp,vid or '',parent=title)
            except ValueError as e:issue(title+': '+str(e))
    # Explicit roots are selected in order; exact dependency conflicts are blocked rather than guessed.
    for root in roots:
        name=root['name'].strip();ref=str(root.get('id',''));pin=str(root.get('versionId',''))
        try:
            p=resolve_root(name,ref)
            visit(p,pin,role='core' if root.get('role')=='core' else 'extra')
        except ValueError as e:
            issue(name+': '+str(e))
            skipped.append(name)
    # Suggested FPS mods are opt-in. A project missing a compatible file is a suggestion, not a replacement.
    if d.get('performance') is True:
        for ref in PERF[loader]:
            # Never add competing rendering replacements to a chosen renderer.
            if ref in ('sodium','embeddium') and any(norm(x['name']) in ('sodium','embeddium','rubidium','optifine') for x in selected.values()):continue
            try:
                p=project(ref);v=pick(p,'')
            except ValueError:
                skipped.append('FPS: '+ref+' (không xác minh được file)');continue
            visit(p,v['id'],role='performance')
    for src,dst,pin in conflicts:
        if dst in selected and (not pin or selected[dst]['versionId']==pin):
            issue(selected[src]['name']+' khai báo không tương thích với '+selected[dst]['name']+'.')
    filenames={}
    for row in selected.values():
        filename=row['file']['filename'].casefold()
        if filename in filenames and filenames[filename]!=row['id']:issue('Hai mod có cùng tên JAR: '+row['file']['filename'])
        filenames[filename]=row['id']
    return {'minecraft':mc,'loader':loader,'mods':list(selected.values()),'issues':issues,'optional':optional,
            'skipped':skipped,'ready':bool(selected) and not issues,'title':str(d.get('title','LonestMC Modpack'))[:120]}

def pack_bytes(result,loader_version):
    if not result.get('ready') or not result.get('mods'):raise ValueError('Chưa đủ điều kiện xuất .mrpack; xử lý cảnh báo bắt buộc trước.')
    loader=result['loader'];mc=result['minecraft']
    # User picks their own installed launcher version; this only validates expected branch.
    pattern=r'47\.\d+\.\d+' if loader=='forge' else r'21\.1\.\d+'
    if not isinstance(loader_version,str) or not re.fullmatch(pattern,loader_version):raise ValueError('Nhập đúng bản loader (Forge 47.x.x / NeoForge 21.1.x).')
    files=[]
    for row in result['mods']:
        f=row['file']
        files.append({'path':'mods/'+f['filename'],'hashes':f['hashes'],'downloads':[f['url']],'fileSize':f['size'],
                      'env':{'client':'required','server':'unsupported' if row['server']=='unsupported' else 'required'}})
    manifest={'formatVersion':1,'game':'minecraft','versionId':'1.0.0','name':result['title'] or 'LonestMC Modpack',
              'summary':'LonestMC Creator Lab - client modpack candidate','files':files,'dependencies':{'minecraft':mc,loader:loader_version}}
    bio=io.BytesIO()
    with zipfile.ZipFile(bio,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('modrinth.index.json',json.dumps(manifest,ensure_ascii=False,indent=2))
    return base64.b64encode(bio.getvalue()).decode('ascii')
