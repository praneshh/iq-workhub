import os
import unittest
from unittest.mock import patch
from backend.assistant import ask, Question, retrieve


class AssistantTests(unittest.TestCase):
    def test_linked_ticket(self):
        self.assertEqual({r["id"] for r in retrieve("What is happening with PROJ-1842?")}, {"PROJ-1842", "!934", "CSM-8910"})

    def test_status_filter(self):
        self.assertEqual([r["id"] for r in retrieve("Show blocked Jira tickets")], ["PROJ-1842"])

    @patch.dict(os.environ, {"WORKHUB_LLM_URL": "", "WORKHUB_LLM_KEY": "", "WORKHUB_LLM_MODEL": ""})
    def test_local_and_unknown(self):
        result = ask(Question(question="Status of CSM-8910"))
        self.assertEqual(result["mode"], "local")
        self.assertIn("CSM-8910", result["answer"])
        self.assertEqual(ask(Question(question="unknown xyz"))["sources"], [])
