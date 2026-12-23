import unittest
from unittest.mock import Mock
from urllib.parse import urlsplit,parse_qs
from datetime import timedelta
import competitors, trends

class DiscoverVideos(unittest.TestCase):
    def test_no_channel_filter_and_dedup(self):
        recent=(trends.now()-timedelta(days=1)).isoformat()
        def item(id,views,title='Tôi sinh tồn Minecraft',duration='PT32M',audio='vi',published=recent):
            return {'id':id,'snippet':{'title':title,'channelTitle':'Kênh '+id,'publishedAt':published,'defaultAudioLanguage':audio},
                    'statistics':{'viewCount':str(views)},'contentDetails':{'duration':duration}}
        def search(ids):return {'items':[{'id':{'videoId':id}} for id in ids]}
        a,b,c,d,e,f=[x*11 for x in 'abcdef']
        req=Mock(side_effect=[search([a,b,c]),search([a,d,e,f]),
             {'items':[item(a,1000),item(b,200000),item(c,400000,audio='en'),item(d,900000,duration='PT30S'),
                       item(e,600000,published=(trends.now()-timedelta(days=100)).isoformat()),item(f,350000)]}])
        r=competitors.discover_videos({'key':'fake-key-123','queries':['Minecraft thử thách','Minecraft nhưng'],'days':30},req)
        self.assertEqual([x['id'] for x in r['items']],[f,b,a])
        self.assertEqual(r['candidates'],6)
        self.assertEqual(r['scanned'],6)
        self.assertEqual(r['matched'],3)
        self.assertEqual(req.call_count,3)
        params=parse_qs(urlsplit(req.call_args_list[0].args[0]).query)
        self.assertEqual(params['order'],['viewCount']);self.assertEqual(params['regionCode'],['VN'])
        self.assertNotIn('channelId',params)
        self.assertTrue(all('/channels?' not in x.args[0] for x in req.call_args_list))
        self.assertNotIn('fake-key-123',str(r))
    def test_pages_and_empty(self):
        req=Mock(side_effect=[{'items':[],'nextPageToken':'next'},{'items':[]}])
        r=competitors.discover_videos({'key':'fake-key-123','queries':['Minecraft','Minecraft'],'pages':2},req)
        self.assertEqual(r['searched'],2)
        self.assertIn('pageToken=next',req.call_args.args[0])
        self.assertEqual(r['items'],[])
    def test_limits(self):
        for d in [{'queries':[]},{'days':365},{'pages':3},{'min_views':-1}]:
            with self.assertRaises(ValueError):competitors.discover_videos({'key':'fake-key-123',**d},Mock())
    def test_view_threshold_and_unknown(self):
        recent=trends.now().isoformat()
        def item(id,stats):return {'id':id,'snippet':{'title':'Minecraft sinh tồn','defaultAudioLanguage':'vi','publishedAt':recent},'statistics':stats,'contentDetails':{'duration':'PT25M'}}
        a,b,c=[x*11 for x in 'abc']
        req=Mock(side_effect=[{'items':[{'id':{'videoId':id}} for id in [a,b,c]]},{'items':[item(a,{'viewCount':'9999'}),item(b,{'viewCount':'10000'}),item(c,{})]}])
        r=competitors.discover_videos({'key':'fake-key-123','queries':['Minecraft'],'min_views':10000},req)
        self.assertEqual([x['id'] for x in r['items']],[b])
