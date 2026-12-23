"""CurseForge manifest resolver: use official API, no redistribution of JARs."""
import base64,io,json,re,zipfile
from urllib.parse import urlencode
from pack_builder import norm
CF='https://api.curseforge.com/v1'
PERF={'forge':['embeddium','ferritecore','entity-culling'],'neoforge':['sodium','ferritecore','entity-culling']}
def positive(x):return type(x) is int and x>0
def build(d,request,version_map):
    mc,loader=version_map.get(d.get('version'),(None,None))
    if not mc:raise ValueError('Chọn đúng phiên bản Minecraft.')
    key=d.get('curseforge_key','')
    if not isinstance(key,str) or not key.strip() or len(key)>1024 or '\r' in key or '\n' in key:raise ValueError('Chưa nhập API key CurseForge hợp lệ.')
    roots=d.get('roots',[])
    if not isinstance(roots,list) or not 1<=len(roots)<=30 or not all(isinstance(x,dict) and isinstance(x.get('name'),str) and 0<len(x['name'].strip())<=160 for x in roots):raise ValueError('Danh sách mod không hợp lệ (1–30 mod).')
    loader_id=1 if loader=='forge' else 6
    projects={};selected={};issues=[];optional=[];conflicts=[];skipped=[]
    def issue(s):
        if s not in issues:issues.append(s)
    def get(path,params=None):
        response=request(CF+path+('?' +urlencode(params) if params else ''),headers={'x-api-key':key.strip()})
        if not isinstance(response,dict) or 'data' not in response:raise ValueError('CurseForge trả dữ liệu không hợp lệ.')
        return response['data']
    def project(pid):
        if not positive(pid):raise ValueError('Project ID CurseForge không hợp lệ.')
        if pid not in projects:
            p=get('/mods/'+str(pid))
            if not isinstance(p,dict) or p.get('id')!=pid or p.get('gameId')!=432 or p.get('classId')!=6:raise ValueError('Không phải dự án Minecraft mod.')
            projects[pid]=p
        return projects[pid]
    def resolve(root):
        name=root['name'].strip()
        explicit=re.fullmatch(r'cf:(\d+)(?:@(\d+))?',name,re.I)
        if explicit:return project(int(explicit[1])),int(explicit[2]) if explicit[2] else None
        # A Modrinth ID is not a CurseForge ID. A Modrinth pin must be mapped manually.
        if root.get('versionId'):raise ValueError('Đang khóa file Modrinth; cần cf:projectID@fileID để khóa file CurseForge.')
        hits=get('/mods/search',{'gameId':432,'classId':6,'searchFilter':name,'pageSize':50,'gameVersion':mc,'modLoaderType':loader_id})
        matches=[p for p in hits if positive(p.get('id')) and (norm(p.get('name',''))==norm(name) or norm(p.get('slug',''))==norm(name))]
        ids=list(dict.fromkeys(x['id'] for x in matches))
        if len(ids)!=1:raise ValueError('Không tìm thấy đúng mod/file CurseForge hoặc tên không duy nhất; nhập cf:ProjectID.')
        return project(ids[0]),None
    def compatible(f,pid):
        tags=[str(x).casefold() for x in f.get('gameVersions',[])]
        filename=f.get('fileName','')
        return positive(f.get('id')) and f.get('modId')==pid and f.get('isAvailable') is not False and mc.casefold() in tags and loader in tags and isinstance(filename,str) and filename.lower().endswith('.jar') and not re.search(r'[/\\:*?"<>|\x00-\x1f]',filename) and '..' not in filename and not re.search(r'[-.](sources|javadoc|dev)\.jar$',filename,re.I)
    def pick(p,pin):
        pid=p['id']
        if pin:
            f=get('/mods/'+str(pid)+'/files/'+str(pin))
            if not compatible(f,pid):raise ValueError('File ID không khớp phiên bản/loader.')
            return f
        # Query filters plus validate returned gameVersion/loader labels.
        fs=get('/mods/'+str(pid)+'/files',{'gameVersion':mc,'modLoaderType':loader_id,'pageSize':50,'index':0})
        fs=[f for f in fs if compatible(f,pid)]
        fs.sort(key=lambda f:(f.get('releaseType')==1,f.get('fileDate','')),reverse=True)
        if not fs:raise ValueError('Không tìm thấy JAR tương thích trên CurseForge.')
        return fs[0]
    def visit(p,pin=None,role='dependency',parent=''):
        pid=p['id'];name=str(p.get('name',pid))[:160]
        if pid in selected:
            row=selected[pid]
            if pin and row['versionId']!=pin:issue(name+': xung đột file ID.')
            if parent and parent not in row['requiredBy']:row['requiredBy'].append(parent)
            if role=='core':row['role']='core'
            elif role=='extra' and row['role']!='core':row['role']='extra'
            return
        if len(selected)>=80:issue('Vượt giới hạn 80 mod/phụ thuộc.');return
        try:f=pick(p,pin)
        except ValueError as e:issue(name+': '+str(e));return
        slug=str(p.get('slug',''))
        link='https://www.curseforge.com/minecraft/mc-mods/'+slug+'/files/'+str(f['id']) if re.fullmatch(r'[a-zA-Z0-9_-]+',slug) else 'https://www.curseforge.com/minecraft/search?class=mc-mods&search='+urlencode({'q':name})[2:]
        row={'id':pid,'name':name,'versionId':f['id'],'release':str(f.get('displayName',f['id']))[:150],
             'type':{1:'release',2:'beta',3:'alpha'}.get(f.get('releaseType'),'unknown'),'role':role,'requiredBy':[parent] if parent else [],
             'file':{'filename':f['fileName'],'size':f.get('fileLength',0) if isinstance(f.get('fileLength'),int) else 0,'url':link}}
        selected[pid]=row
        for dep in f.get('dependencies',[]):
            typ=dep.get('relationType');did=dep.get('modId');vid=dep.get('fileId')
            if typ==2:optional.append({'parent':name,'ref':str(did)});continue
            if typ==5:
                if positive(did):conflicts.append((pid,did,vid if positive(vid) else None))
                else:issue(name+': khai báo xung đột thiếu ID.')
                continue
            if typ not in (3,6):continue
            try:visit(project(did),vid if positive(vid) else None,parent=name)
            except ValueError as e:issue(name+': '+str(e))
    for root in roots:
        try:
            p,pin=resolve(root);visit(p,pin,'core' if root.get('role')=='core' else 'extra')
        except ValueError as e:
            issue(root['name']+': '+str(e));skipped.append(root['name'])
    if d.get('performance') is True:
        for name in PERF[loader]:
            if name in ('sodium','embeddium') and any(norm(x['name']) in ('sodium','embeddium','rubidium','optifine') for x in selected.values()):continue
            try:
                p,_=resolve({'name':name});f=pick(p,None)
            except ValueError:skipped.append('FPS: '+name+' (không xác minh được file)');continue
            visit(p,f['id'],'performance')
    for src,dst,vid in conflicts:
        if dst in selected and (vid is None or selected[dst]['versionId']==vid):issue(selected[src]['name']+' khai báo không tương thích với '+selected[dst]['name']+'.')
    names={}
    for p in selected.values():
        fn=p['file']['filename'].casefold()
        if fn in names and names[fn]!=p['id']:issue('Trùng tên JAR: '+fn)
        names[fn]=p['id']
    return {'source':'curseforge','minecraft':mc,'loader':loader,'mods':list(selected.values()),'issues':issues,'optional':optional,'skipped':skipped,'ready':bool(selected) and not issues,'title':str(d.get('title','LonestMC Modpack'))[:120]}

def pack_bytes(r,loader_version):
    if not r.get('ready') or not r.get('mods'):raise ValueError('Chưa xác minh đủ mod, không xuất pack thiếu.')
    pattern=r'47\.\d+\.\d+' if r['loader']=='forge' else r'21\.1\.\d+'
    if not isinstance(loader_version,str) or not re.fullmatch(pattern,loader_version):raise ValueError('Nhập đúng bản loader Forge 47.x.x hoặc NeoForge 21.1.x.')
    manifest={'minecraft':{'version':r['minecraft'],'modLoaders':[{'id':r['loader']+'-'+loader_version,'primary':True}]},
              'manifestType':'minecraftModpack','manifestVersion':1,'name':r['title'] or 'LonestMC Modpack','version':'1.0.0','author':'LonestMC',
              'files':[{'projectID':m['id'],'fileID':m['versionId'],'required':True} for m in r['mods']],'overrides':'overrides'}
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2));z.writestr('overrides/','')
    return base64.b64encode(b.getvalue()).decode('ascii')
