import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from app import history

class DashboardDataTests(unittest.TestCase):
    def test_history_stores_hostname_only_and_counts_models(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(history,'DB',Path(temp)/'history.sqlite3'):
            history.record({'status':'ok','url':'https://user:secret@example.com/private?token=hidden','source':'qr','A':{'score':.8,'prediction':1},'B':None,'html_status':{'status':'fetch_timeout'}})
            snapshot=history.snapshot()
            self.assertEqual((snapshot['total'],snapshot['b_ready'],snapshot['a_flags'],snapshot['b_flags']),(1,0,1,0))
            self.assertEqual(snapshot['recent'][0]['host'],'example.com')
            self.assertNotIn('secret',str(snapshot))
            self.assertNotIn('hidden',str(snapshot))
            history.clear()
            self.assertEqual(history.snapshot()['total'],0)

    def test_glossary_matches_model_columns(self):
        catalog=json.loads((ROOT/'src/app/static/features.json').read_text(encoding='utf-8'))
        manifest=json.loads((ROOT/'models/app_compphish_v2/manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(len(catalog),70)
        self.assertEqual([f['name'] for f in catalog],manifest['columns_B'])
        self.assertEqual([f['name'] for f in catalog[:47]],manifest['columns_A'])
        self.assertTrue(all(f['label_vi'] and f['definition_en'] for f in catalog))

if __name__=='__main__':unittest.main()
