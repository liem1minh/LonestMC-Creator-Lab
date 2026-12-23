import base64,io,json,unittest,zipfile
from unittest.mock import patch
from urllib.parse import urlsplit,parse_qs
import curseforge_builder as cf,server
V={'20':('1.20.1','forge'),'21':('1.21.1','neoforge')}
def project(pid,name):return {'id':pid,'name':name,'slug':name.lower(),'gameId':432,'classId':6}
def file(pid,fid,dependencies=(),tags=None):return {'id':fid,'modId':pid,'fileName':f'{fid}.jar','displayName':'Release','releaseType':1,'fileDate':'2026-12-01','isAvailable':True,'gameVersions':tags or ['1.20.1','Forge'],'fileLength':1000,'dependencies':list(dependencies)}
class CurseForge(unittest.TestCase):
    def api(self,projects,files):
        def get(url,headers=None):
            self.assertEqual(headers,{'x-api-key':'test-key'})
            u=urlsplit(url);path=u.path.removeprefix('/v1')
            if path=='/mods/search':
                q=parse_qs(u.query);self.assertEqual(q['modLoaderType'],['1'])
                return {'data':[p for p in projects.values() if p['name']==q['searchFilter'][0]]}
            parts=path.split('/');pid=int(parts[2])
            if len(parts)==3:return {'data':projects[pid]}
            if len(parts)==5:return {'data':next(x for x in files[pid] if x['id']==int(parts[4]))}
            return {'data':files[pid]}
        return get
    def test_dependencies_and_manifest(self):
        p={1:project(1,'Boss'),2:project(2,'Lib')}
        f={1:[file(1,11,[{'modId':2,'relationType':3}])],2:[file(2,22)]}
        r=cf.build({'version':'20','curseforge_key':'test-key','roots':[{'name':'Boss','role':'core'}]},self.api(p,f),V)
        self.assertTrue(r['ready'],r['issues'])
        self.assertEqual([x['id'] for x in r['mods']],[1,2])
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(cf.pack_bytes(r,'47.4.0')))) as z:
            m=json.loads(z.read('manifest.json'));self.assertIn('overrides/',z.namelist())
            self.assertEqual(m['files'],[{'projectID':1,'fileID':11,'required':True},{'projectID':2,'fileID':22,'required':True}])
            self.assertEqual(m['minecraft']['modLoaders'][0]['id'],'forge-47.4.0')
        self.assertNotIn('test-key',str(r))
    def test_wrong_loader(self):
        r=cf.build({'version':'20','curseforge_key':'test-key','roots':[{'name':'cf:1@11'}]},self.api({1:project(1,'Boss')},{1:[file(1,11,tags=['1.20.1','Fabric'])]}),V)
        self.assertFalse(r['ready'])
    @patch('server.pack_builder.build')
    @patch('server.curseforge_builder.build')
    def test_auto_prefers_cf(self,cfbuild,mr):
        cfbuild.return_value={'ready':True,'source':'curseforge','mods':[]}
        r=server.build_pack({'export_mode':'auto'})
        self.assertEqual(r['source'],'curseforge');mr.assert_not_called()
    @patch('server.pack_builder.build')
    @patch('server.curseforge_builder.build')
    def test_fallback_only_complete(self,cfbuild,mr):
        cfbuild.return_value={'ready':False,'source':'curseforge','mods':[1],'issues':['missing']}
        mr.return_value={'ready':True,'mods':[2],'issues':[]}
        r=server.build_pack({'export_mode':'auto'})
        self.assertEqual(r['source'],'modrinth');self.assertEqual(r['fallback_issues'],['missing'])
        mr.return_value={'ready':False,'mods':[],'issues':['also missing']}
        r=server.build_pack({'export_mode':'auto'})
        self.assertEqual(r['source'],'curseforge');self.assertFalse(r['ready'])
