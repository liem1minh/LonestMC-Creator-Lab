import json, unittest, trends, mod_discovery
from urllib.parse import urlparse,parse_qs
from unittest.mock import patch
from server import mod_search, ai_generate, models, Handler, HOST, PORT, error_message, text_model, parse_concept, concept_schema, ServiceError
class Tests(unittest.TestCase):
    @patch('server.request')
    def test_mod_filter(self, req):
        req.side_effect=[{'hits':[{'project_id':'ABC','title':'Example','description':'Boss'}]},[
            {'id':'NO','loaders':['fabric'],'game_versions':['1.21.1']},
            {'id':'OLD','loaders':['neoforge'],'game_versions':['1.20.1']},
            {'id':'YES','loaders':['neoforge'],'game_versions':['1.21.1'],'version_type':'release','version_number':'1.0','dependencies':[{'dependency_type':'required'}]}]]
        result=mod_search({'version':'21','query':'boss','sort':'updated'})
        self.assertEqual(result[0]['versionId'],'YES')
        self.assertEqual(result[0]['deps'],1)
        self.assertIn('index=updated',req.call_args_list[0].args[0])
    @patch('server.request')
    def test_models(self,req):
        req.return_value={'models':[{'name':'qwen3.5:2b'}]}
        self.assertEqual(models({'provider':'ollama'}),['qwen3.5:2b'])
        with self.assertRaises(ValueError): models({'provider':'openai'})
    @patch('server.concept_mod_search')
    @patch('server.request')
    def test_two_providers(self, req, search):
        search.return_value={'mods':[{'id':'ABC','name':'Example','description':'Boss'}],'theme':'Boss','queries':['boss'],'mode':'balanced'}
        data={'title':'Đánh boss khổng lồ','goal':'Thắng boss','hook':'Hé lộ boss','obstacle':'Tăng độ khó','beats':['a','b','c'],'thumb':'BOSS KHỦNG','composition':'Boss phía sau','core':['ABC'],'extra':[]}
        for service in ['ollama','gemini']:
            raw=json.dumps(data,ensure_ascii=False)
            req.return_value={'message':{'content':raw}} if service=='ollama' else {'candidates':[{'content':{'parts':[{'text':raw}]}}]} if service=='gemini' else {'choices':[{'message':{'content':raw}}]}
            result=ai_generate({'provider':service,'key':'fake-key','model':('gemini-2.5-flash' if service=='gemini' else 'qwen3.5:2b'),'version':'20'})
            self.assertEqual(result['core'],['Example'])
            self.assertEqual(result['provider'],service)
        data['core']=['INVENTED']
        req.return_value={'message':{'content':json.dumps(data)}}
        with self.assertRaises(ValueError): ai_generate({'provider':'ollama','model':('gemini-2.5-flash' if service=='gemini' else 'qwen3.5:2b'),'version':'20'})
    @patch('server.request')
    def test_gemini_text_only(self,req):
        req.side_effect=[{'models':[{'name':'models/'+n,'supportedGenerationMethods':['generateContent']} for n in ['gemini-2.5-flash-preview-tts','gemini-2.5-flash','gemini-2.5-flash-image']],'nextPageToken':'next'},
                         {'models':[{'name':'models/gemini-2.5-flash-lite','supportedGenerationMethods':['generateContent']}]}]
        self.assertEqual(models({'provider':'gemini','key':'fake'}),['gemini-2.5-flash','gemini-2.5-flash-lite'])
        self.assertIn('pageToken=next',req.call_args.args[0])
    @patch('server.request')
    def test_youtube_filters_and_details(self,req):
        req.side_effect=[{'items':[{'id':{'videoId':'abc12345678'}}]},
                         {'items':[{'id':'abc12345678','snippet':{'title':'Minecraft test','channelTitle':'Kênh test','publishedAt':'2026-12-20T00:00:00Z'},'statistics':{'viewCount':'12000'},'contentDetails':{'duration':'PT33M'}}]}]
        r=trends.youtube({'key':'test-key-123','query':'Minecraft zombie','days':7,'mode':'all'},req)
        q=parse_qs(urlparse(req.call_args_list[0].args[0]).query)
        self.assertEqual(q['regionCode'],['VN'])
        self.assertEqual(q['relevanceLanguage'],['vi'])
        self.assertEqual(q['videoDuration'],['long'])
        self.assertEqual(r['items'][0]['views'],'12000')
    def test_trends_csv_series(self):
        x=trends.trends_csv({'csv':'Category: All categories\n\nWeek,Minecraft: (Vietnam),Minecraft zombie: (Vietnam)\n2026-12-01,55,10\n2026-12-08,100,20'})
        self.assertEqual(x['kind'],'series')
        self.assertEqual(x['rows'][-1][1: ],['100','20'])
    def test_trends_csv_related(self):
        x=trends.trends_csv({'csv':'Category: All categories\n\nTOP\nminecraft zombie,100\n\nRISING\nminecraft horror,+500%\nminecraft boss,Breakout'})
        self.assertEqual(x['items'][1]['section'],'RISING')
        self.assertEqual(x['items'][2]['value'],'Breakout')
    def test_trends_rss(self):
        import io
        xml=b'<rss xmlns:ht="https://trends.google.com/trending/rss"><channel><item><title>Test trend</title><ht:approx_traffic>1000+</ht:approx_traffic><pubDate>Wed, 23 Dec 2026 12:00:00 +0000</pubDate></item></channel></rss>'
        with patch('trends.urllib.request.urlopen',return_value=io.BytesIO(xml)):
            self.assertEqual(trends.rss()['items'][0]['traffic'],'1000+')
    def test_no_openai(self):
        with self.assertRaises(ValueError): models({'provider':'openai','key':'fake'})
        self.assertNotIn('SECRET',error_message('Gemini',400,'bad','SECRET'))
    def sample(self):
        return {'title':'Thoát khỏi hầm ngục','goal':'Tìm lối thoát','hook':'Hé lộ quái vật','obstacle':'Cửa đóng','beats':['a','b','c'],'thumb':'HẦM NGỤC','composition':'Cửa hang','core':['M1'],'extra':[]}
    @patch('server.concept_mod_search')
    @patch('server.request')
    def test_ollama_schema_and_retry(self,req,search):
        search.return_value={'mods':[{'id':'ABC','name':'Example','description':'Boss'}],'theme':'Boss','queries':['boss'],'mode':'balanced'}
        good=self.sample()
        req.side_effect=[{'message':{'content':'Not JSON'}},{'message':{'content':json.dumps(good)}}]
        result=ai_generate({'provider':'ollama','model':'qwen3.5:2b','version':'20'})
        self.assertEqual(result['core'],['Example'])
        self.assertEqual(req.call_count,2)
        self.assertEqual(req.call_args_list[0].args[1]['format']['properties']['core']['items']['enum'],['M1'])
        self.assertIn('tự tạo lại',result['validation_note'])
    def test_exact_name_and_optional_rejection(self):
        d=self.sample();d['core']=['example'];d['extra']=['FAKE']
        res=parse_concept(json.dumps(d),[{'id':'ABC','name':'Example'}],{'M1':'ABC'},'','ollama')
        self.assertEqual(res['core'],['Example']);self.assertEqual(res['extra'],[])
        self.assertIn('Bỏ mod',res['validation_note'])
        d['core']=['FAKE']
        with self.assertRaisesRegex(ValueError,'ngoài danh sách'):
            parse_concept(json.dumps(d),[{'id':'ABC','name':'Example'}],{'M1':'ABC'},'','ollama')
    def test_vietnamese_signals(self):
        self.assertTrue(trends.vietnamese_signal({'title':'Tôi Sinh Tồn Trong Minecraft'}))
        self.assertTrue(trends.vietnamese_signal({'title':'Minecraft Challenge','defaultAudioLanguage':'vi-VN'}))
        self.assertFalse(trends.vietnamese_signal({'title':'Minecraft Vietnam Challenge','defaultAudioLanguage':'en'}))
        self.assertFalse(trends.vietnamese_signal({'title':'I Survived in Minecraft'}))
    @patch('server.request')
    def test_vietnamese_mode(self,req):
        ids=['aaaaaaaaaaa','bbbbbbbbbbb']
        req.side_effect=[{'items':[{'id':{'videoId':x}} for x in ids]},
            {'items':[{'id':ids[0],'snippet':{'title':'Tôi Sinh Tồn Trong Minecraft'}},{'id':ids[1],'snippet':{'title':'I Survived Minecraft','defaultAudioLanguage':'en'}}]}]
        result=trends.youtube({'key':'test-key-123','mode':'vi'},req)
        self.assertEqual([x['id'] for x in result['items']],[ids[0]])
        self.assertEqual(result['scanned'],2)
    @patch('server.request')
    def test_vn_channel_mode(self,req):
        ids=['aaaaaaaaaaa','bbbbbbbbbbb']
        req.side_effect=[{'items':[{'id':{'videoId':x}} for x in ids]},
            {'items':[{'id':ids[0],'snippet':{'title':'Minecraft','channelId':'UC123'}},{'id':ids[1],'snippet':{'title':'Minecraft','channelId':'UC456'}}]},
            {'items':[{'id':'UC123','snippet':{'country':'VN'}},{'id':'UC456','snippet':{'country':'US'}}]}]
        result=trends.youtube({'key':'test-key-123','mode':'vn'},req)
        self.assertEqual([x['id'] for x in result['items']],[ids[0]])
        self.assertEqual(result['items'][0]['country'],'VN')
    def test_gameplay_filter(self):
        for name,cats in [("Xaero's Minimap",['adventure','utility']),('Sodium',['optimization','technology']),('VeinMiner',['equipment','utility']),('My API',['magic','library'])]:
            self.assertFalse(mod_discovery.gameplay_hit({'title':name,'categories':cats}))
        self.assertTrue(mod_discovery.gameplay_hit({'title':'Ocean Dungeons','categories':['adventure','worldgen'],'description':'Exploring ocean temples.'}))
    def test_seed_theme(self):
        theme,q=mod_discovery.choose_theme({'seed':'Săn đảo kho báu tối thượng','query':''})
        self.assertEqual(theme[0],'Đảo & đại dương')
    def test_discovery_excludes_utility_and_prefers_novel(self):
        hits=[{'project_id':'A','title':'Xaero Minimap','categories':['adventure'],'description':'ocean map','downloads':1000},
              {'project_id':'B','title':'Ocean Dungeons','categories':['worldgen'],'description':'Ocean structures','downloads':3500000},
              {'project_id':'C','title':'Pirate Island','categories':['adventure'],'description':'ocean adventure','downloads':15000},
              {'project_id':'D','title':'Unrelated Factory','categories':['technology'],'description':'automatic machine','downloads':1000}]
        def req(url):
            if 'downloads%3C%3D250000' in url: return {'hits':[hits[0],hits[2],hits[3]]}
            return {'hits':hits}
        def verify(h): return {'id':h['project_id'],'name':h['title'],'downloads':h['downloads']}
        result=mod_discovery.discover({'version':'21','query':'ocean','discovery':'novel'},req,verify,'https://example.invalid',{'21':('1.21.1','neoforge')})
        self.assertEqual([x['id'] for x in result['mods']],['C','B'])
        self.assertTrue(result['mods'][0]['less_known'])
    def test_no_gameplay_does_not_fallback(self):
        hits=[{'project_id':'A','title':'Xaero Minimap','categories':['adventure'],'description':'ocean map','downloads':1000}]
        with self.assertRaisesRegex(ValueError,'Không tìm thấy mod gameplay'):
            mod_discovery.discover({'version':'21','query':'ocean'},lambda url:{'hits':hits},lambda x:x,'https://example.invalid',{'21':('1.21.1','neoforge')})
    def test_anchor_must_be_core(self):
        d=self.sample();d['core']=['M1']
        with self.assertRaisesRegex(ValueError,'mod trung tâm'):
            parse_concept(json.dumps(d),[{'id':'ABC','name':'Example'},{'id':'DEF','name':'Anchor'}],{'M1':'ABC','M2':'DEF'},'','ollama','DEF')
    def fallback_request(self, **overrides):
        return dict({'provider':'gemini','model':'gemini-3.5-flash-lite','key':'test-secret','version':'20','auto_fallback':True,'fallback_models':['gemini-3.5-flash-lite','gemini-3.1-flash-lite']},**overrides)

    def unavailable(self): return ServiceError('Gemini',503,'Gemini HTTP 503')
    @patch('server.models')
    @patch('server.concept_mod_search')
    @patch('server.request')
    def test_fallback_gemini_second(self,req,search,models):
        search.return_value={'mods':[{'id':'ABC','name':'Example','description':'Boss'}],'theme':'Boss','queries':['boss'],'mode':'balanced'}
        good=self.sample();good['core']=['ABC']
        req.side_effect=[self.unavailable(),{'candidates':[{'content':{'parts':[{'text':json.dumps(good)}]}}]}]
        result=ai_generate(self.fallback_request())
        self.assertEqual(result['model'],'gemini-3.1-flash-lite')
        self.assertEqual(result['provider'],'gemini')
        self.assertEqual([a['status'] for a in result['fallback_attempts']],['error','ok'])
        self.assertEqual(req.call_count,2)
        search.assert_called_once()
        models.assert_not_called()
    @patch('server.models',return_value=['qwen3.5:2b','qwen2.5:1.5b'])
    @patch('server.concept_mod_search')
    @patch('server.request')
    def test_fallback_to_ollama(self,req,search,models):
        search.return_value={'mods':[{'id':'ABC','name':'Example','description':'Boss'}],'theme':'Boss','queries':['boss'],'mode':'balanced'}
        req.side_effect=[self.unavailable(),self.unavailable(),{'message':{'content':json.dumps(self.sample())}}]
        result=ai_generate(self.fallback_request())
        self.assertEqual(result['provider'],'ollama')
        self.assertEqual(result['model'],'qwen3.5:2b')
        self.assertEqual([a['status'] for a in result['fallback_attempts']],['error','error','ok'])
        self.assertNotIn('test-secret',str(req.call_args))
        models.assert_called_once_with({'provider':'ollama'})
        search.assert_called_once()
    @patch('server.models',return_value=['qwen2.5:1.5b'])
    @patch('server.concept_mod_search',return_value={'mods':[{'id':'ABC'}]})
    @patch('server.generate_once')
    def test_installed_only_and_error_report(self,gen,search,models):
        gen.side_effect=[self.unavailable(),self.unavailable(),ValueError('Ollama không kết nối')]
        with self.assertRaisesRegex(ValueError,'qwen2.5:1.5b: Ollama không kết nối'):
            ai_generate(self.fallback_request())
        self.assertEqual([c.args[0]['model'] for c in gen.call_args_list],['gemini-3.5-flash-lite','gemini-3.1-flash-lite','qwen2.5:1.5b'])
        self.assertEqual(gen.call_args.args[0]['key'],'')
    @patch('server.models')
    @patch('server.generate_once')
    def test_fallback_off(self,gen,models):
        gen.side_effect=self.unavailable()
        with self.assertRaises(ServiceError): ai_generate(self.fallback_request(auto_fallback=False))
        gen.assert_called_once()
        models.assert_not_called()
    @patch('server.generate_once')
    @patch('server.concept_mod_search',side_effect=ValueError('Modrinth unavailable'))
    def test_modrinth_error_not_ai_fallback(self,search,gen):
        with self.assertRaisesRegex(ValueError,'Modrinth unavailable'): ai_generate(self.fallback_request())
        gen.assert_not_called()

if __name__=='__main__': unittest.main()



