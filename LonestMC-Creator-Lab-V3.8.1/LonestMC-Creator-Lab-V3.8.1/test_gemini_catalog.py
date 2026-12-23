import unittest
from unittest.mock import patch
import gemini_catalog, server

def section(name, input_price='Free of charge', output_price='Free of charge', tier='Standard'):
    return f'''
## Gemini {{{'#'+name}}}

{tier}

<table><thead><tr><th>Feature</th><th>Free Tier</th><th>Paid Tier</th></tr></thead>
<tbody><tr><th>Input price</th><th>{input_price}</th><th>$0.50</th></tr>
<tr><td>Output price (including thinking tokens)</td><td>{output_price}</td><td>$2</td></tr></tbody></table>
'''

class Catalog(unittest.TestCase):
    def test_dynamic_new_names(self):
        page=section('gemini-8.2-flash-lite')+section('gemini-new-family')+section('gemini-8.2-pro','Not available','Not available')+section('gemini-8.2-flash-image')+section('gemini-8.3-flash','Free of charge','Not available')
        free=gemini_catalog.parse_free_models(page)
        self.assertEqual(free,{'gemini-8.2-flash-lite','gemini-new-family','gemini-8.2-flash-image'})
        self.assertEqual(gemini_catalog.intersect(['gemini-8.2-flash-lite','gemini-new-family','gemini-8.2-pro','gemini-8.2-flash-image','gemini-8.4-flash'],free,server.text_model,server.model_order),['gemini-8.2-flash-lite','gemini-new-family'])
    def test_not_batch_or_paid(self):
        self.assertEqual(gemini_catalog.parse_free_models(section('gemini-new',tier='Batch')),set())
        self.assertEqual(gemini_catalog.parse_free_models(section('gemini-new',output_price='Not available')),set())
        self.assertEqual(gemini_catalog.parse_free_models('broken page'),set())
    def test_markdown_variant(self):
        doc='''
## Gemini test {#gemini-9-flash}

Standard

| Feature | Free Tier | Paid Tier |
| --- | --- | --- |
| Input price | Free of charge | $1 |
| Output price | Free of charge | $2 |
'''
        self.assertEqual(gemini_catalog.parse_free_models(doc),{'gemini-9-flash'})
    @patch('server.models',return_value=['gemini-9-flash','gemini-paid','gemini-9-flash-image'])
    @patch('server.gemini_catalog.fetch_pricing',return_value={'gemini-9-flash','gemini-9-flash-image','gemini-not-live'})
    def test_catalog_intersection(self,pricing,models):
        self.assertEqual(server.free_models({'key':'fake'})['models'],['gemini-9-flash'])
    def payload(self, confirmed=True):
        return {'provider':'gemini','key':'fake','auto_fallback':True,'auto_catalog':True,'free_project_confirmed':confirmed,'version':'21','model':'gemini-paid'}
    @patch('server.concept_mod_search',return_value={'mods':[{'id':'ABC'}]})
    @patch('server.free_models',return_value={'models':['gemini-9-flash','gemini-8-flash']})
    @patch('server.generate_once')
    def test_auto_rotates_live_catalog(self,gen,catalog,search):
        gen.side_effect=[server.ServiceError('Gemini',503,'Gemini HTTP 503'),{'provider':'gemini'}]
        r=server.ai_generate(self.payload())
        self.assertEqual(r['model'],'gemini-8-flash')
        self.assertEqual([x.args[0]['model'] for x in gen.call_args_list],['gemini-9-flash','gemini-8-flash'])
        search.assert_called_once()
    @patch('server.concept_mod_search',return_value={'mods':[{'id':'ABC'}]})
    @patch('server.free_models',side_effect=ValueError('Pricing unavailable'))
    @patch('server.models',return_value=['qwen3.5:2b'])
    @patch('server.generate_once',return_value={'provider':'ollama'})
    def test_unverified_prices_fail_closed(self,gen,models,cat,search):
        r=server.ai_generate(self.payload())
        self.assertEqual(r['provider'],'ollama')
        gen.assert_called_once()
        self.assertEqual(gen.call_args.args[0]['key'],'')
        self.assertIn('Pricing unavailable',r['fallback_attempts'][0]['message'])
    @patch('server.concept_mod_search',return_value={'mods':[{'id':'ABC'}]})
    @patch('server.free_models')
    @patch('server.models',return_value=['qwen3.5:2b'])
    @patch('server.generate_once',return_value={'provider':'ollama'})
    def test_no_billing_confirmation(self,gen,models,cat,search):
        r=server.ai_generate(self.payload(False))
        cat.assert_not_called()
        gen.assert_called_once()
        self.assertEqual(r['model'],'qwen3.5:2b')
    @patch('server.concept_mod_search',return_value={'mods':[{'id':'ABC'}]})
    @patch('server.free_models',return_value={'models':['gemini-9-flash']})
    @patch('server.models',return_value=['qwen3.5:2b'])
    @patch('server.generate_once')
    def test_live_models_exhausted_local(self,gen,models,cat,search):
        gen.side_effect=[server.ServiceError('Gemini',429,'Gemini HTTP 429'),{'provider':'ollama'}]
        r=server.ai_generate(self.payload())
        self.assertEqual(r['provider'],'ollama')
        self.assertEqual([a['status'] for a in r['fallback_attempts']],['error','ok'])
