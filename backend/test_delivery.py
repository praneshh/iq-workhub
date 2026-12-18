import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException
from backend import delivery as d, main

class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patch = patch.object(d, 'DATABASE', Path(self.tmp.name)/'delivery.sqlite')
        self.patch.start()
        self.claims = patch.object(main, 'DATABASE', Path(self.tmp.name)/'claims.sqlite')
        self.claims.start()
        self.row = d.create(d.Draft(resource='Demo / SP', ticket='DEMO-1', owner='Taylor', repo='123', branch='change-a', commit='a'*40, package='demo-v1', files=['bin/Demo.dll']))
    def tearDown(self):
        self.patch.stop()
        self.claims.stop()
        self.tmp.cleanup()
    def action(self,name,**kw):
        self.row=d.act(self.row['id'],d.Action(version=self.row['version'],actor='Tester',evidence='Evidence-123',action=name,**kw))
    def test_approval_and_three_confirmations(self):
        with self.assertRaises(HTTPException): self.action('cab')
        for name in ['send-uat','qa','request-cab','cab','start-prod']: self.action(name)
        with self.assertRaises(HTTPException): self.action('confirm',commit='b'*40,package='demo-v1')
        for server in [1,2,3]: self.action('confirm',server=server,commit='a'*40,package='demo-v1')
        self.assertEqual(self.row['stage'],'Released to Prod')
        self.assertEqual(len(d.releases()[0]['confirmations']),3)
    def test_stale_update_rejected(self):
        self.action('send-uat')
        with self.assertRaises(HTTPException) as e:
            d.act(self.row['id'],d.Action(version=1,actor='Other',evidence='Ref',action='qa'))
        self.assertEqual(e.exception.status_code,409)
    def test_assistant_evidence(self):
        answer=d.answer_delivery('Show all release records')
        self.assertIn('DEMO-1',answer['answer'])
        self.assertEqual(answer['sources'][0]['id'],self.row['id'])
        self.assertIsNone(d.answer_delivery('Show Jira release tickets'))
    def test_overlap_renames_and_partial_warning(self):
        values=[{'commit':{'id':'a'*40}},{'commit':{'id':'b'*40}}, {'diffs':[{'old_path':'old.cs','new_path':'new.cs','too_large':True}]}, {'commit':{'id':'c'*40}}, {'diffs':[{'old_path':'old.cs','new_path':'old.cs'}]}]
        with patch.object(d,'config',return_value=('token',['123'],'https://example.test/api/v4')),patch.object(d,'request_json',side_effect=values):
            result=d.overlaps(d.Compare(repo='123',branches=['a','b']))
        self.assertEqual(result['overlaps'][0]['files'],['old.cs'])
        self.assertTrue(result['warnings'])
    def test_unconfigured_repo_rejected(self):
        with patch.object(d,'config',return_value=('token',['123'],'https://example.test/api/v4')):
            with self.assertRaises(HTTPException): d.overlaps(d.Compare(repo='456',branches=['a','b']))
