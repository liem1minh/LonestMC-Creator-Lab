import unittest
from unittest.mock import Mock
from urllib.parse import urlsplit,parse_qs
import competitors
CID='UC'+'a'*22
class Competitors(unittest.TestCase):
    def test_ref_resolution(self):
        self.assertEqual(competitors.channel_ref('https://www.youtube.com/@LonestMC/videos'),{'forHandle':'@LonestMC'})
        self.assertEqual(competitors.channel_ref('https://youtube.com/channel/'+CID),{'id':CID})
        self.assertEqual(competitors.channel_ref('https://youtube.com/user/test'),{'forUsername':'test'})
        for s in ['https://evil.com/@test','https://youtube.com.evil.com/@test','https://youtube.com/watch?v=123','https://youtu.be/test']:
            with self.assertRaises(ValueError): competitors.channel_ref(s)
    def test_public_data(self):
        req=Mock(side_effect=[
            {'items':[{'id':CID,'snippet':{'title':'Minecraft test'},'statistics':{'hiddenSubscriberCount':True,'subscriberCount':'123','viewCount':'1000','videoCount':'2'},'contentDetails':{'relatedPlaylists':{'uploads':'UUtest'}}}]},
            {'items':[{'contentDetails':{'videoId':'abcdefghijk'}}]},
            {'items':[{'id':'abcdefghijk','snippet':{'channelId':CID,'title':'Survival','publishedAt':'2026-12-21T00:00:00Z'},'statistics':{'viewCount':'1234','likeCount':'50'},'contentDetails':{'duration':'PT33M15S'}}]}
        ])
        r=competitors.channel_data({'key':'fake-key-123','channel':'@test','limit':15},req)
        self.assertIsNone(r['channel']['subscribers'])
        self.assertEqual(r['items'][0]['duration'],1995)
        self.assertEqual(r['items'][0]['views'],'1234')
        self.assertIsNone(r['items'][0]['comments'])
        self.assertEqual(req.call_count,3)
        self.assertEqual(parse_qs(urlsplit(req.call_args_list[0].args[0]).query)['forHandle'],['@test'])
        self.assertEqual(parse_qs(urlsplit(req.call_args_list[1].args[0]).query)['maxResults'],['15'])
        self.assertNotIn('fake-key-123',str(r))
    def test_duration(self):
        self.assertEqual(competitors.duration_seconds('PT1H2M3S'),3723)
        self.assertIsNone(competitors.duration_seconds('unknown'))
    def test_no_channel(self):
        with self.assertRaisesRegex(ValueError,'Không tìm thấy'):
            competitors.channel_data({'key':'fake-key-123','channel':'@test'},Mock(return_value={'items':[]}))
