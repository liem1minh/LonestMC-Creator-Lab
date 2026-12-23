import io,json,unittest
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
    def setUp(self):
        server.PACK_CACHE.clear();server.CF_LAST_END=None
    def test_dependencies_preview(self):
        p={1:project(1,'Boss'),2:project(2,'Lib')}
        f={1:[file(1,11,[{'modId':2,'relationType':3}])],2:[file(2,22)]}
        r=cf.build({'version':'20','curseforge_key':'test-key','roots':[{'name':'Boss','role':'core'}]},self.api(p,f),V)
        self.assertTrue(r['ready'],r['issues'])
        self.assertEqual([x['id'] for x in r['mods']],[1,2])
        self.assertFalse(hasattr(cf,'pack_bytes'))
        self.assertNotIn('test-key',str(r))
    def test_wrong_loader(self):
        r=cf.build({'version':'20','curseforge_key':'test-key','roots':[{'name':'cf:1@11'}]},self.api({1:project(1,'Boss')},{1:[file(1,11,tags=['1.20.1','Fabric'])]}),V)
        self.assertFalse(r['ready'])
    def test_distribution_restricted(self):
        p=project(1,'Boss');p['allowModDistribution']=False
        r=cf.build({'version':'20','curseforge_key':'test-key','roots':[{'name':'cf:1'}]},self.api({1:p},{}),V)
        self.assertFalse(r['ready']);self.assertIn('hạn chế',r['issues'][0])
    def test_service_error_stops_all_requests(self):
        calls=[]
        def get(url,headers=None):
            calls.append(url);raise server.ServiceError('CurseForge',429,'quota')
        with self.assertRaises(cf.LookupStopped):
            cf.build({'version':'20','curseforge_key':'test-key','roots':[{'name':'Boss'},{'name':'Lib'}]},get,V)
        self.assertEqual(len(calls),1)
    def test_budget(self):
        with patch.object(cf,'MAX_REQUESTS',1):
            with self.assertRaises(cf.LookupStopped):
                cf.build({'version':'20','curseforge_key':'test-key','roots':[{'name':'Boss'}]},self.api({1:project(1,'Boss')},{1:[]}),V)
    @patch('server.curseforge_builder.build')
    def test_gate_before_api(self,cfbuild):
        with self.assertRaises(ValueError):
            server.build_pack({'export_mode':'curseforge','curseforge_key':'test-key'})
        cfbuild.assert_not_called();self.assertFalse(server.PACK_CACHE)
    @patch('server.pack_builder.build')
    @patch('server.curseforge_builder.build')
    def test_auto_prefers_cf_no_token_no_cache(self,cfbuild,mr):
        cfbuild.return_value={'ready':True,'source':'curseforge','mods':[{'name':'private API metadata'}]}
        r=server.build_pack({'export_mode':'auto','curseforge_key':'test-key','curseforge_authorized':True})
        self.assertEqual(r['source'],'curseforge');mr.assert_not_called()
        self.assertNotIn('token',r);self.assertFalse(r['export_allowed']);self.assertFalse(server.PACK_CACHE)
        with self.assertRaises(ValueError):server.export_pack({'token':'','loader_version':'47.4.0'})
    @patch('server.pack_builder.build')
    @patch('server.curseforge_builder.build')
    def test_fallback_only_complete(self,cfbuild,mr):
        cfbuild.return_value={'ready':False,'source':'curseforge','mods':[1],'issues':['CF PRIVATE DATA']}
        mr.return_value={'ready':True,'mods':[2],'issues':[]}
        d={'export_mode':'auto','curseforge_key':'test-key','curseforge_authorized':True,'roots':[{'name':'user-input'}]}
        r=server.build_pack(d)
        self.assertEqual(r['source'],'modrinth');self.assertNotIn('CF PRIVATE DATA',str(server.PACK_CACHE))
        self.assertEqual(mr.call_args.args[0],{'roots':[{'name':'user-input'}]})
        self.assertIn('token',r);self.assertTrue(r['export_allowed'])
        mr.return_value={'ready':False,'mods':[],'issues':['also missing']}
        server.CF_LAST_END=None;server.PACK_CACHE.clear()
        r=server.build_pack(d)
        self.assertEqual(r['source'],'curseforge');self.assertFalse(r['ready']);self.assertNotIn('token',r);self.assertFalse(server.PACK_CACHE)
    @patch('server.pack_builder.build')
    @patch('server.curseforge_builder.build')
    def test_no_key_auto_mr(self,cfbuild,mr):
        mr.return_value={'ready':True,'mods':[]}
        r=server.build_pack({'export_mode':'auto'})
        cfbuild.assert_not_called();self.assertEqual(r['source'],'modrinth')
    @patch('server.pack_builder.build')
    @patch('server.curseforge_builder.build')
    def test_no_fallback_on_api_error(self,cfbuild,mr):
        cfbuild.side_effect=cf.LookupStopped('quota')
        with self.assertRaisesRegex(ValueError,'quota'):
            server.build_pack({'export_mode':'auto','curseforge_key':'test-key','curseforge_authorized':True})
        mr.assert_not_called();self.assertFalse(server.PACK_CACHE)
    @patch('server.curseforge_builder.build')
    def test_local_cooldown(self,cfbuild):
        cfbuild.return_value={'ready':True,'source':'curseforge'}
        d={'export_mode':'curseforge','curseforge_authorized':True,'curseforge_key':'test-key'}
        server.build_pack(d)
        with self.assertRaisesRegex(ValueError,'10 giây'):server.build_pack(d)
        self.assertEqual(cfbuild.call_count,1)
    @patch('server.urllib.request.urlopen')
    @patch('server.urllib.request.build_opener')
    def test_direct_transport(self,opener,urlopen):
        opener.return_value.open.return_value.__enter__.return_value=io.BytesIO(b'{"data":[]}')
        server.request(cf.CF+'/mods/search',headers={'x-api-key':'test-key'})
        proxy,redirect=opener.call_args.args
        self.assertEqual(proxy.proxies,{})
        self.assertIsNone(redirect.redirect_request(None,None,302,'',{},'https://example.com'))
        urlopen.assert_not_called()
        req=opener.return_value.open.call_args.args[0]
        self.assertEqual(req.full_url,cf.CF+'/mods/search')
        self.assertEqual(req.get_header('X-api-key'),'test-key')
    def test_export_defense(self):
        server.PACK_CACHE['bad']=(server.time.monotonic(),{'source':'curseforge'})
        with self.assertRaisesRegex(ValueError,'Không xuất dữ liệu CurseForge'):
            server.export_pack({'token':'bad','loader_version':'47.4.0'})
