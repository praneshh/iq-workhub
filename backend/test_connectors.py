import os
import unittest
from unittest.mock import patch
from backend import connectors


class ConnectorTests(unittest.TestCase):
    @patch.dict(os.environ, {"JIRA_PROJECTS": "TEST", "JIRA_SEARCH_PATH": "/rest/api/2/search", "JIRA_BASE_URL": "https://jira.example"}, clear=False)
    @patch("backend.connectors.get_json")
    def test_jira_scope_and_mapping(self, request):
        request.return_value = {"issues": [{"key": "TEST-12", "fields": {"summary": "Example", "status": {"name": "In Dev"}, "assignee": None, "project": {"key": "TEST"}}}]}
        result = connectors.jira("Status of TEST-12")
        self.assertIn("project in (TEST)", request.call_args.args[2]["jql"])
        self.assertEqual(result[0]["owner"], "Unassigned")
        self.assertEqual(result[0]["url"], "https://jira.example/browse/TEST-12")

    @patch.dict(os.environ, {"CSM_QUERY_FILTER": "", "CSM_TABLE": "sn_customerservice_case"}, clear=False)
    def test_csm_requires_scope(self):
        with self.assertRaises(ValueError):
            connectors.csm("CSM-12")

    @patch("backend.connectors.request_json")
    @patch.dict(os.environ, {"GITLAB_TOKEN": "test", "GITLAB_REPOS": "123"}, clear=False)
    def test_gitlab_mapping(self, request):
        request.return_value = [{"iid": 12, "title": "Fix portal", "source_branch": "fix", "target_branch": "master", "author": {"username": "dev"}, "web_url": "https://gitlab.example/mr/12"}]
        self.assertEqual(connectors.gitlab("Review !12")[0]["id"], "123!12")
        request.assert_called_once()

    @patch.dict(os.environ, {"WORKHUB_DATA_MODE": "live", "WORKHUB_ALLOW_LIVE_MODEL": "false"}, clear=False)
    @patch("backend.connectors.retrieve_live", return_value=([dict(id="TEST-12", title="Example", status="Open", owner="Dev", stage="Dev")], []))
    @patch("backend.assistant.model_configured", return_value=True)
    @patch("backend.assistant.summarize")
    def test_live_model_requires_opt_in(self, summarize, configured, retrieve):
        from backend.assistant import ask, Question
        self.assertEqual(ask(Question(question="TEST-12"))["mode"], "live")
        summarize.assert_not_called()
