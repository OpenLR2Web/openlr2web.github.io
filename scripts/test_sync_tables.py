import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sync_tables

class MetadataTests(unittest.TestCase):
    def test_persistent_source_supplement_is_idempotent_and_preserves_runtime_state(self):
        catalog={'tables':[{'id':'5keys-aery','name':'Old label','mode':'mirror','status':'available','dataSha256':'keep-me'}]}
        catalog['tables'].append({'id':'aery','name':'Aery','mode':'mirror','status':'available','dataSha256':'legacy-kept'})
        supplement={'schemaVersion':1,'aliases':[{'id':'aery','supersededBy':'5keys-aery'}],'tables':[
            {'id':'5keys-aery','name':'5KEYS AERY','mode':'mirror','sourceUrl':'https://asumatoki.kr/','sourceHeaderUrl':'https://asumatoki.kr/table/aery/header.json','sourceDataUrl':'https://5aery.com/table/aery/data.json','category':'SP','classification':'Personal','symbol':'⑤'},
            {'id':'stella-uploader-full','name':'Stella Uploader (Full)','mode':'mirror','sourceUrl':'https://stellabms.xyz/upload_full.html','sourceHeaderUrl':'https://stellabms.xyz/header_upload_full.json','sourceDataUrl':'https://stellabms.xyz/score_upload_full.json','category':'etc','classification':'Uploader','symbol':'sU'}]}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'source-supplement.json'; path.write_text(json.dumps(supplement),encoding='utf-8')
            self.assertTrue(sync_tables.merge_source_supplement(catalog,path))
            self.assertEqual(sync_tables.merge_source_supplement(catalog,path),False)
        self.assertEqual([t['id'] for t in catalog['tables']],['5keys-aery','aery','stella-uploader-full'])
        self.assertEqual(catalog['tables'][0]['dataSha256'],'keep-me')
        self.assertEqual(catalog['tables'][1]['supersededBy'],'5keys-aery')
        self.assertEqual(catalog['tables'][1]['status'],'link-only')
        self.assertEqual(catalog['tables'][1]['dataSha256'],'legacy-kept')
        self.assertEqual(catalog['tables'][2]['useUrl'],'/tables/stella-uploader-full/')

    def test_url_and_media_guards(self):
        self.assertTrue(sync_tables.valid_url('https://example.org/table.html'))
        for value in ('javascript:alert(1)','https://user:pass@example.org/table','ftp://example.org/table'):
            self.assertFalse(sync_tables.valid_url(value))
        with self.assertRaises(sync_tables.SourceError): sync_tables.safe_target('https://example.org/chart.bms')

    def test_bmstable_reference_and_data_url(self):
        p=sync_tables.PageParser(); p.feed('<meta name="bmstable" content="../header.json"><p>Difficulty</p>')
        self.assertEqual(p.header,'../header.json')
        self.assertEqual(sync_tables.header_data_url({'data_url':'../data.json'},'https://tables.example/a/header.json'),('data_url','https://tables.example/data.json'))

    def test_archive_references_remain_in_replay(self):
        base='https://web.archive.org/web/20200306160849/http://example.org/a/table.html'
        self.assertEqual(sync_tables.metadata_reference(base,'../header.json'),'https://web.archive.org/web/20200306160849/http://example.org/header.json')
        self.assertEqual(sync_tables.metadata_reference(base,'https://cdn.example/data.json'),'https://web.archive.org/web/20200306160849/https://cdn.example/data.json')
        self.assertEqual(sync_tables.metadata_reference(base,'/web/20200306160900/http://example.org/data.json'),'https://web.archive.org/web/20200306160900/http://example.org/data.json')

    def test_discover_direct_standard_json_header(self):
        url='https://example.org/header.json'
        raw=b'{"name":"Fixture","data_url":"data.json"}'
        with patch.object(sync_tables,'safe_target',side_effect=lambda x:x), patch.object(sync_tables,'request',return_value=(raw,200,{'Content-Type':'application/json'},url)):
            self.assertEqual(sync_tables.discover({'sourceUrl':url})[0],url)

    def test_direct_data_only_requires_real_hash_and_level(self):
        url='https://example.org/data.json'
        raw=json.dumps([{'md5':'1'*32,'level':'7','title':'Synthetic'}]).encode()
        row={'id':'direct','name':'Synthetic','symbol':'S','mode':'archive','status':'unavailable','sourceUrl':url}
        with tempfile.TemporaryDirectory() as tmp, patch.object(sync_tables,'ROOT',Path(tmp)), patch.object(sync_tables,'safe_target',side_effect=lambda x:x), patch.object(sync_tables,'request',return_value=(raw,200,{'Content-Type':'application/json'},url)):
            self.assertEqual(sync_tables.process(row,'now'),('direct','available',True))
            self.assertTrue(row['generatedHeader']); self.assertIsNone(row['sourceHeaderUrl']); self.assertEqual(row['sourceDataUrl'],url)
            header=json.loads((Path(tmp)/'tables/direct/header.json').read_text()); self.assertTrue(header['data_url'].startswith('data-'))
            self.assertTrue(row['archived'])
        for invalid in ([{'title':'not identifiable','level':'1'}],[{'md5':'1'*32}],{'message':'not metadata'}):
            with self.assertRaises(sync_tables.NoStandardHeader): sync_tables.verified_chart_data(invalid)

    def test_sheet_only_explicit_verified_columns(self):
        good=('MD5,難易度,曲名,アーティスト,url\n'+'2'*32+',7,Synthetic,Fixture,https://example.org/never-follow.zip\n').encode()
        self.assertEqual(sync_tables.sheet_chart_data(good),[{'md5':'2'*32,'level':'7','title':'Synthetic','artist':'Fixture'}])
        for raw in (b'Title,Level\nDummy,1\n',b'MD5,Level\nunknown,1\n'):
            with self.assertRaises(sync_tables.NoStandardHeader): sync_tables.sheet_chart_data(raw)

    def test_restriction_and_data_shape(self):
        self.assertTrue(sync_tables.explicit_restriction('無断転載禁止'))
        self.assertTrue(sync_tables.explicit_restriction('Redistribution is prohibited'))
        self.assertIsNone(sync_tables.explicit_restriction('Please enjoy this table.'))
        self.assertTrue(sync_tables.data_shape_ok([{'title':'synthetic','level':'1'}]))
        self.assertTrue(sync_tables.data_shape_ok({'courses':[{'title':'course'}]}))
        self.assertFalse(sync_tables.data_shape_ok({'message':'no rows'}))

    def test_local_header_preserves_metadata(self):
        result=sync_tables.localize_header({'name':'Synthetic','symbol':'S','data_url':'https://source.test/data.json'},'data_url','data-deadbeef.json')
        self.assertEqual(result,{'name':'Synthetic','symbol':'S','data_url':'data-deadbeef.json'})

    def test_success_etag_noop_and_last_good_preservation(self):
        raw_header=json.dumps({'name':'Fixture','symbol':'F','data_url':'data.json'}).encode()
        raw_data=json.dumps([{'title':'Synthetic','md5':'0'*32,'level':'1'}]).encode()
        table={'id':'fixture','name':'Fixture','mode':'mirror','status':'link-only','sourceUrl':'https://tables.example/','sourceHeaderUrl':'https://tables.example/header.json','classification':'Personal'}
        def first_request(url,kind,max_bytes,etag=None,last_modified=None):
            if url.endswith('header.json'): return raw_header,200,{'ETag':'"h1"','Last-Modified':'Mon, 01 Jan 2024 00:00:00 GMT','Content-Type':'application/json'},url
            return raw_data,200,{'ETag':'"d1"','Last-Modified':'Mon, 01 Jan 2024 00:00:00 GMT','Content-Type':'application/json'},url
        with tempfile.TemporaryDirectory() as tmp, patch.object(sync_tables,'ROOT',Path(tmp)), patch.object(sync_tables,'safe_target',side_effect=lambda x:x), patch.object(sync_tables,'request',side_effect=first_request):
            self.assertEqual(sync_tables.process(table,'2026-01-01T00:00:00Z'),('fixture','available',True))
            self.assertTrue(table['archived'] is False)
            self.assertEqual(table['classification'],'Personal')
            header_path=Path(tmp)/'tables/fixture/header.json'
            data_path=Path(tmp)/'tables/fixture'/Path(table['dataLocalUrl']).name
            self.assertEqual(json.loads(header_path.read_text())['data_url'],data_path.name)
            self.assertEqual(json.loads(data_path.read_text())[0]['title'],'Synthetic')
            good_success=table['lastSuccessAt']; good_data=data_path.read_bytes(); snap=table['snapshotId']
            def not_modified(url,kind,max_bytes,etag=None,last_modified=None):
                self.assertIn(etag,('"h1"','"d1"'))
                return None,304,{'ETag':etag},url
            with patch.object(sync_tables,'request',side_effect=not_modified):
                self.assertEqual(sync_tables.process(table,'2026-01-02T00:00:00Z'),('fixture','available',False))
            self.assertEqual(table['lastSuccessAt'],good_success)
            with patch.object(sync_tables,'request',side_effect=sync_tables.SourceError('fixture outage')):
                ident,status,changed=sync_tables.process(table,'2026-01-03T00:00:00Z')
            self.assertEqual((ident,status,changed),('fixture','unavailable',True))
            self.assertEqual(table['status'],'available')
            self.assertEqual(table['sourceStatus'],'unavailable')
            self.assertEqual(table['lastSuccessAt'],good_success)
            self.assertEqual(table['useUrl'],'/tables/fixture/')
            self.assertEqual(data_path.read_bytes(),good_data)

    def test_mirror_retention_keeps_current_and_previous_pair(self):
        table={'id':'fixture','name':'Fixture','mode':'mirror','status':'available','sourceUrl':'https://tables.example/','sourceHeaderUrl':'https://tables.example/header.json'}
        data_versions=[json.dumps([{'title':f'Synthetic {i}','md5':str(i)*32,'level':str(i)}]).encode() for i in range(3)]
        def response_for(version):
            raw_header=json.dumps({'name':'Fixture','data_url':'data.json'}).encode()
            def request(url,kind,max_bytes,etag=None,last_modified=None):
                if url.endswith('header.json'): return raw_header,200,{'Content-Type':'application/json'},url
                return data_versions[version],200,{'Content-Type':'application/json'},url
            return request
        with tempfile.TemporaryDirectory() as tmp, patch.object(sync_tables,'ROOT',Path(tmp)), patch.object(sync_tables,'safe_target',side_effect=lambda x:x):
            for i in range(3):
                with patch.object(sync_tables,'request',side_effect=response_for(i)):
                    sync_tables.process(table,f'2026-01-0{i+1}T00:00:00Z')
            folder=Path(tmp)/'tables/fixture'
            data_files=sorted(p.name for p in folder.glob('data-*.json'))
            header_files=sorted(p.name for p in folder.glob('header-source-*.json'))
            self.assertEqual(len(data_files),2)
            self.assertEqual(len(header_files),2)
            self.assertEqual(Path(table['dataLocalUrl']).name, data_files[-1])
            self.assertEqual(Path(table['previousDataLocalUrl']).name, next(n for n in data_files if n != Path(table['dataLocalUrl']).name))

    def test_archive_is_immutable(self):
        table={'id':'archive','mode':'archive','archived':True}
        self.assertEqual(sync_tables.process(table,'now'),('archive','archived-immutable',False))

if __name__=='__main__': unittest.main()
