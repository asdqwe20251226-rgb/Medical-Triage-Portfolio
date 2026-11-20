import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.api.mvp import app
from src.triage.llm_config import configuration


class PortfolioSmokeTest(unittest.TestCase):
    def setUp(self):
        settings = patch.dict(os.environ, {
            "TRIAGE_MODE": "local", "TRIAGE_RETRIEVAL": "lexical",
        })
        self.enterContext(settings)
        self.client = self.enterContext(TestClient(app))

    def consult(self, query, session):
        response = self.client.post("/api/consult", json={
            "query": query, "session_id": session, "product_version": "v3",
        })
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertNotIn("model_trace", result)
        self.assertFalse(result["model_called"])
        return result

    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        health = response.json()
        self.assertEqual(health["product_version"], "v3")
        self.assertEqual(health["mode"], "local")
        self.assertTrue(health["agent_system_ready"])

    def test_booking_boundary_and_reset(self):
        session = "test-booking"
        result = self.consult("我鼻塞四天了，你也帮我预约某医院的号吧。", session)
        self.assertEqual(result["outcome"], "handoff")
        self.assertIn("不能替您挂号", result["answer"])
        self.assertEqual(self.client.delete(f"/api/conversations/{session}").status_code, 200)
        self.assertEqual(self.client.get(f"/api/conversations/{session}").status_code, 404)

    def test_risk_and_subject(self):
        result = self.consult("我爸说话突然有点含糊，一边手使不上力。", "test-risk")
        self.assertEqual(result["outcome"], "emergency")
        self.assertTrue(result["warnings"])
        self.assertEqual(result["active_subject"], "father")
        self.assertFalse(result["collected_slots"])

    def test_missing_endpoint_is_not_ready(self):
        with patch.dict(os.environ, {"DEEPSEEK_API_BASE": "", "DEEPSEEK_API_KEY": "test-placeholder"}):
            self.assertIn("DEEPSEEK_API_BASE", configuration()["missing_env"])
            self.assertFalse(configuration()["ready"])
