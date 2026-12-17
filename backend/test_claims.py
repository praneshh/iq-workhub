import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from backend import main


class ClaimTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = patch.object(main, "DATABASE", Path(self.temp.name) / "test.sqlite")
        self.db.start()

    def tearDown(self):
        self.db.stop()
        self.temp.cleanup()

    def test_claim_check_release(self):
        claim = main.create_claim(main.ClaimInput(resource=" UAT: Reports ", owner="Alex"))
        self.assertEqual(main.check_claim(main.Resource(resource="uat: reports"))["claim"]["id"], claim["id"])
        with self.assertRaises(HTTPException) as error:
            main.create_claim(main.ClaimInput(resource="uat: reports", owner="Sam"))
        self.assertEqual(error.exception.status_code, 409)
        main.renew_claim(claim["id"])
        main.release_claim(claim["id"])
        self.assertIsNone(main.check_claim(main.Resource(resource="uat: reports"))["claim"])

    def test_expired_claim_is_removed(self):
        with patch.object(main, "now", return_value=1000):
            main.create_claim(main.ClaimInput(resource="uat:test", owner="Alex"))
        with patch.object(main, "now", return_value=1000 + main.TTL_MS + 1):
            self.assertEqual(main.list_claims(), [])

    def test_concurrent_claims(self):
        def attempt(owner):
            try:
                main.create_claim(main.ClaimInput(resource="uat:shared", owner=owner))
                return True
            except HTTPException as error:
                self.assertEqual(error.status_code, 409)
                return False
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(attempt, ["A", "B", "C", "D"])), 1)
