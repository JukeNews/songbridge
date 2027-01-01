import copy
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

S = importlib.util.spec_from_file_location('songbridge_update',Path(__file__).resolve().parents[1]/'update_check.py')
u = importlib.util.module_from_spec(S)
S.loader.exec_module(u)

CURRENT = u.version(u.VERSION)
def numbered_tag(v):
    return 'v' + '.'.join(map(str,v))
CURRENT_TAG = numbered_tag(CURRENT)
NEXT_TAG = numbered_tag((*CURRENT[:2], CURRENT[2]+1))
LATER_TAG = numbered_tag((*CURRENT[:2], CURRENT[2]+10))
PRE_TAG = numbered_tag((CURRENT[0]+2,0,0))
DRAFT_TAG = numbered_tag((CURRENT[0]+1,0,0))

def fixture(tag=NEXT_TAG, release_id=123):
    v = tag.removeprefix('v')
    numbers = ', '.join(v.split('.'))
    payload = {'index.html':f'<!doctype html><script>const current = [{numbers}];</script><p>synthetic only</p>'.encode(), 'update_check.py':f'VERSION = "{v}"\n# synthetic not executed\n'.encode(), 'LICENSE':b'synthetic license\n'}
    payload['SHA256SUMS.txt'] = ''.join(hashlib.sha256(payload[n]).hexdigest()+'  '+n+'\n' for n in u.DATA_FILES).encode()
    row = {'id':release_id,'tag_name':tag,'draft':False,'prerelease':False,'html_url':u.URL+'/releases/tag/'+tag,'assets':[]}
    for i,(n,b) in enumerate(payload.items()):
        row['assets'].append({'id':1000+i,'name':n,'size':len(b),'digest':'sha256:'+hashlib.sha256(b).hexdigest(),'state':'uploaded','browser_download_url':u.asset_url(tag,n)})
    return row,payload

class StageTests(unittest.TestCase):
    def test_metadata_and_manifest(self):
        r,b=fixture(); p=u.stable_plan([r]); seen=[]
        def f(url,size):
            seen.append(url.rsplit('/',1)[1]);return b[seen[-1]]
        self.assertEqual(u.collect_verified(p,f),b)
        self.assertEqual(seen,['SHA256SUMS.txt',*u.DATA_FILES])
        self.assertIsNone(u.stable_plan([fixture(CURRENT_TAG)[0]]))
        self.assertEqual(u.stable_plan([r,fixture(LATER_TAG)[0]])['tag'],LATER_TAG)
        pre,_=fixture(PRE_TAG);pre['prerelease']=True
        draft,_=fixture(DRAFT_TAG);draft['draft']=True
        self.assertEqual(u.stable_plan([draft,pre,r])['tag'],NEXT_TAG)
    def test_reject_invalid_release_identity(self):
        for change in ('url','digest','sizebool','duplicate','missing','extra','state','flags','page','idbool'):
            r,b=fixture(); a=r['assets'][0]
            if change=='url': a['browser_download_url']=a['browser_download_url'].replace('JukeNews','wrong-owner')
            elif change=='digest': a['digest']=None
            elif change=='sizebool': a['size']=True
            elif change=='duplicate': r['assets'][1]['name']=a['name']
            elif change=='missing': r['assets'].pop()
            elif change=='extra': r['assets'].append(copy.deepcopy(a))
            elif change=='state': a['state']='new'
            elif change=='flags': r['draft']=0
            elif change=='page': r['html_url']='https://example.invalid/'
            else: r['id']=True
            with self.subTest(change=change),self.assertRaises(RuntimeError):
                u.stable_plan([r])
        r,_=fixture(); q=copy.deepcopy(r);q['id']+=1
        with self.assertRaises(RuntimeError):u.stable_plan([r,q])
    def test_no_downgrade_if_newest_malformed(self):
        r,_=fixture();q,_=fixture(LATER_TAG);q['assets']=[]
        with self.assertRaises(RuntimeError):u.stable_plan([r,q])
    def test_manifest_rejects_duplicate_paths_and_api_disagreement(self):
        r,b=fixture();p=u.stable_plan([r]); m=b['SHA256SUMS.txt']
        for raw in (m.replace(b'index.html',b'../index.html'),m+m.splitlines()[0]+b'\n',m.replace(b'LICENSE',b'other')):
            with self.assertRaises(RuntimeError):u.parse_sums(raw)
        with self.assertRaises(RuntimeError):
            u.collect_verified(p,lambda url,size: (b['index.html'][:-1]+b'x') if url.endswith('index.html') else b[url.rsplit('/',1)[1]])
        q=copy.deepcopy(p);q['assets']['LICENSE']['sha256']='0'*64
        with self.assertRaises(RuntimeError):
            u.collect_verified(q,lambda url,size:b[url.rsplit('/',1)[1]])
    def test_package_identity_matches_version(self):
        r,b=fixture()
        p=u.stable_plan([r])
        for name in ('index.html','update_check.py'):
            changed=dict(b)
            changed[name]=b'not a matching version'
            with self.subTest(name=name),self.assertRaises(RuntimeError):
                u.validate_package_version(p,changed)
        u.validate_package_version(p,b)
    def test_redirect_policy(self):
        a=u.asset_url(NEXT_TAG,'index.html'); c='https://release-assets.githubusercontent.com/example?sig=synthetic'
        self.assertTrue(u.allowed_download_url(a,a,True))
        self.assertTrue(u.allowed_download_url(c,a,True))
        self.assertFalse(u.allowed_download_url(c,u.RELEASES_API,False))
        for bad in ('http://release-assets.githubusercontent.com/a','https://release-assets.githubusercontent.com.evil.invalid/a','https://release-assets.githubusercontent.com@evil.invalid/a','https://release-assets.githubusercontent.com:444/a','https://evil.invalid/a'):
            self.assertFalse(u.allowed_download_url(bad,a,True))
        self.assertFalse(u.allowed_download_url(c,'https://example.invalid/',True))
    def test_stage_exact_and_no_overwrite(self):
        r,b=fixture();seen=[]
        def f(url,size):
            seen.append(url);return b[url.rsplit('/',1)[1]]
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp).resolve(); old=parent/'original';old.mkdir();(old/'index.html').write_bytes(b'old copy')
            d=u.stage_update(False,parent=parent,get_feed=lambda:[r],fetch=f,ask=lambda *_:True)
            self.assertEqual(d,parent/('SongBridge-'+NEXT_TAG))
            self.assertEqual((old/'index.html').read_bytes(),b'old copy')
            self.assertEqual(set(p.name for p in d.iterdir()),set(b)|{'UPDATE-RECEIPT.json'})
            self.assertEqual([(d/n).read_bytes() for n in b],list(b.values()))
            self.assertEqual(json.loads((d/'UPDATE-RECEIPT.json').read_text())['tag'],NEXT_TAG)
            seen.clear()
            self.assertIsNone(u.stage_update(False,parent=parent,get_feed=lambda:[r],fetch=f,ask=lambda *_:True))
            self.assertFalse(seen)
            self.assertEqual((d/'index.html').read_bytes(),b['index.html'])
    def test_check_decline_races_and_tamper_never_write(self):
        r,b=fixture();q=copy.deepcopy(r);q['id']+=1
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); forbidden=lambda *_:self.fail('unexpected download/prompt')
            self.assertIsNone(u.stage_update(True,parent=p,get_feed=lambda:[r],fetch=forbidden,ask=forbidden))
            self.assertIsNone(u.stage_update(False,parent=p,get_feed=lambda:[r],fetch=forbidden,ask=lambda *_:False))
            self.assertFalse(list(p.iterdir()))
            seq=iter([[r],[q]])
            with self.assertRaises(RuntimeError):
                u.stage_update(False,parent=p,get_feed=lambda:next(seq),fetch=forbidden,ask=lambda *_:True)
            seq=iter([[r],[r],[q]])
            with self.assertRaises(RuntimeError):
                u.stage_update(False,parent=p,get_feed=lambda:next(seq),fetch=lambda url,size:b[url.rsplit('/',1)[1]],ask=lambda *_:True)
            with self.assertRaises(RuntimeError):
                u.stage_update(False,parent=p,get_feed=lambda:[r],fetch=lambda _url,_size:b'wrong',ask=lambda *_:True)
            self.assertFalse(list(p.iterdir()))
    def test_incomplete_stage_has_no_success_receipt(self):
        r,b=fixture();plan=u.stable_plan([r])
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp).resolve();dest=u.stage_destination(parent,plan['tag'])
            original=parent/'old.html';original.write_bytes(b'unchanged')
            with patch.object(u.os,'fsync',side_effect=OSError('synthetic write failure')):
                with self.assertRaisesRegex(RuntimeError,'Incomplete new stage'):
                    u.write_verified_stage(dest,plan,b)
            self.assertTrue(dest.exists())
            self.assertFalse((dest/'UPDATE-RECEIPT.json').exists())
            self.assertEqual(original.read_bytes(),b'unchanged')
    def test_offline_failure_preserves_old_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp);original=parent/'old.html';original.write_bytes(b'old')
            def offline():raise OSError('synthetic offline')
            with self.assertRaises(OSError):
                u.stage_update(False,parent=parent,get_feed=offline,ask=lambda *_:self.fail('prompted offline'))
            self.assertEqual(list(parent.iterdir()),[original])
            self.assertEqual(original.read_bytes(),b'old')
if __name__=='__main__':
    unittest.main()
