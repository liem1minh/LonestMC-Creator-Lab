import base64,io,json,unittest,zipfile
from urllib.parse import urlsplit,parse_qs
import pack_builder
V={'20':('1.20.1','forge'),'21':('1.21.1','neoforge')}
def jar(name):
    return {'filename':name+'.jar','url':'https://cdn.modrinth.com/data/'+name+'.jar','hashes':{'sha1':'a'*40,'sha512':'b'*128},'size':123,'primary':True}
def version(p,id,dependencies=(),loader='forge',mc='1.20.1',type='release'):
    return {'id':id,'project_id':p,'loaders':[loader],'game_versions':[mc],'version_number':id,'version_type':type,'date_published':'2026-12-01','files':[jar(id)],'dependencies':list(dependencies)}
def dep(p=None,v=None,kind='required',name=None):
    return {'project_id':p,'version_id':v,'dependency_type':kind,'file_name':name}
class Builder(unittest.TestCase):
    def setup_api(self,versions,extra=None):
        projects={p:{'project_type':'mod','id':p,'slug':p.lower(),'title':p,'client_side':'required','server_side':'optional'} for p in versions}
        refs={x['id']:x for vv in versions.values() for x in vv}
        def req(url):
            u=urlsplit(url); path=u.path.removeprefix('/v2')
            if path.startswith('/project/'):
                parts=path.split('/'); ref=parts[2]; p=next((p for p in projects if p.lower()==ref.lower()),None)
                if p is None:raise ValueError('404')
                if len(parts)==4:return versions[p]
                return projects[p]
            if path.startswith('/version/'):return refs[path.split('/')[-1]]
            if path=='/search':return {'hits':[]}
            raise AssertionError(path)
        return req
    def test_nested_required_and_exact(self):
        api=self.setup_api({'Root':[version('Root','RootV',[dep('Lib','LibOld'),dep('Other',kind='optional')])],
                          'Lib':[version('Lib','LibNew'),version('Lib','LibOld',[dep('Nested')])],
                          'Nested':[version('Nested','NestedV')]})
        r=pack_builder.build({'version':'20','roots':[{'name':'Root','role':'core'}]},api,V)
        self.assertTrue(r['ready'],r['issues'])
        self.assertEqual([x['id'] for x in r['mods']],['Root','Lib','Nested'])
        self.assertEqual(r['mods'][1]['versionId'],'LibOld')
        self.assertEqual(r['optional'][0]['ref'],'Other')
        self.assertEqual(r['mods'][2]['requiredBy'],['Lib'])
    def test_wrong_loader_and_external(self):
        api=self.setup_api({'Root':[version('Root','RootV',[dep('Wrong'),dep(name='external.jar')])],'Wrong':[version('Wrong','WrongV',loader='neoforge',mc='1.21.1')]})
        r=pack_builder.build({'version':'20','roots':[{'name':'Root'}]},api,V)
        self.assertFalse(r['ready']);self.assertEqual(len(r['issues']),2)
        with self.assertRaises(ValueError):pack_builder.pack_bytes(r,'47.4.0')
    def test_conflicting_exact_and_incompatible(self):
        api=self.setup_api({'Root':[version('Root','RootV',[dep('Lib','LibOne'),dep('Lib','LibTwo'),dep('Other',kind='incompatible')])],
                            'Lib':[version('Lib','LibOne'),version('Lib','LibTwo')],'Other':[version('Other','OtherV')]})
        r=pack_builder.build({'version':'20','roots':[{'name':'Root'},{'name':'Other'}]},api,V)
        self.assertFalse(r['ready'])
        self.assertTrue(any('hai version' in x for x in r['issues']))
        self.assertTrue(any('không tương thích' in x for x in r['issues']))
    def test_cycle_and_manifest(self):
        api=self.setup_api({'Root':[version('Root','RootV',[dep('Lib')])],'Lib':[version('Lib','LibV',[dep('Root')])]})
        r=pack_builder.build({'version':'20','title':'Test','roots':[{'name':'Root'}]},api,V)
        self.assertTrue(r['ready']);self.assertEqual(len(r['mods']),2)
        b=base64.b64decode(pack_builder.pack_bytes(r,'47.4.0'))
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            m=json.loads(z.read('modrinth.index.json'))
            self.assertEqual(m['dependencies'],{'minecraft':'1.20.1','forge':'47.4.0'})
            self.assertEqual(len(m['files']),2)
            self.assertEqual(m['files'][0]['path'],'mods/RootV.jar')
        with self.assertRaises(ValueError):pack_builder.pack_bytes(r,'21.1.10')
    def test_invalid_files(self):
        for filename in ['../evil.jar','..test.jar','x-sources.jar','x.exe']:
            self.assertIsNone(pack_builder.safe_file({**jar('x'),'filename':filename}))
        self.assertIsNone(pack_builder.safe_file({**jar('x'),'url':'https://evil.example/x.jar'}))
    def test_no_fuzzy_replacement(self):
        r=pack_builder.build({'version':'20','roots':[{'name':'Missing mod'}]},self.setup_api({}),V)
        self.assertFalse(r['ready']);self.assertEqual(r['mods'],[])
