import copy, json, tempfile, unittest
from pathlib import Path
import sync_tables

class SyncTests(unittest.TestCase):
    def test_url_guard(self):
        self.assertTrue(sync_tables.valid_source_url('https://example.org/a.json'))
        for url in ('http://example.org/a','https://user:pass@example.org/a','javascript:alert(1)'):
            self.assertFalse(sync_tables.valid_source_url(url))
    def test_rewrites_only_verified_data_reference(self):
        result=sync_tables.header_with_local_data({'name':'T','data_url':'https://x.test/data.json'},'https://x.test/data.json')
        self.assertEqual(result['data_url'],'data.json')
        with self.assertRaises(ValueError): sync_tables.header_with_local_data({'data_url':'https://elsewhere.test/data.json'},'https://x.test/data.json')
    def test_mirror_success_and_archive_immutability(self):
        base={'schemaVersion':1,'tables':[{'id':'one','mode':'mirror','redistribution':'approved','status':'link-only','headerUrl':'https://x.test/h.json','dataUrl':'https://x.test/d.json','lastSuccessAt':None},{'id':'two','mode':'archive','redistribution':'approved','archived':True,'status':'available','headerUrl':'https://x.test/h.json','dataUrl':'https://x.test/d.json'}]}
        calls=[]
        def fixture(url):
            calls.append(url)
            if url.endswith('/h.json'): return {'name':'Fixture','data_url':'https://x.test/d.json'},b'{}'
            return [{'title':'Synthetic'}],b'[]'
        with tempfile.TemporaryDirectory() as tmp:
            old=sync_tables.ROOT; sync_tables.ROOT=Path(tmp)
            try:
                changed,failed=sync_tables.sync(copy.deepcopy(base),'2026-01-01T00:00:00Z',fixture)
                self.assertTrue(changed); self.assertFalse(failed); self.assertEqual(len(calls),2)
                out=json.loads((Path(tmp)/'tables/one/header.json').read_text())
                self.assertEqual(out['data_url'],'data.json')
            finally: sync_tables.ROOT=old
    def test_failure_preserves_last_good(self):
        table={'id':'one','mode':'mirror','redistribution':'approved','status':'available','headerUrl':'https://x.test/h.json','dataUrl':'https://x.test/d.json','lastSuccessAt':'prior'}
        with tempfile.TemporaryDirectory() as tmp:
            old=sync_tables.ROOT; sync_tables.ROOT=Path(tmp)
            try:
                _,failed=sync_tables.sync({'tables':[table]},'now',lambda u: (_ for _ in ()).throw(RuntimeError('fixture down')))
                self.assertEqual(failed,['one']); self.assertEqual(table['lastSuccessAt'],'prior'); self.assertEqual(table['status'],'available')
            finally: sync_tables.ROOT=old
if __name__=='__main__': unittest.main()
