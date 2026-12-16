"""Comprehensive Unit, Orchestrator, RBAC, Guardrail & End-to-End Tests for KALAI Agentic AI."""

import os
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["DATABASE_URL"] = "sqlite:///./test_agentic_kalai.db"

from fastapi.testclient import TestClient  # noqa: E402
from app.agents.contracts import OrchestratorRequest  # noqa: E402
from app.agents.orchestrator import orchestrator  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.models import (  # noqa: E402
    AgentExecutionLog,
    ArtisanProfile,
    BuyerEnquiry,
    BuyerProfile,
    Product,
    User,
)


class KalaiAgenticAITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db_file = Path("test_agentic_kalai.db")
        if db_file.exists():
            db_file.unlink()
        cls.client_cm = TestClient(app)
        cls.client = cls.client_cm.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_cm.__exit__(None, None, None)
        engine.dispose()
        db_file = Path("test_agentic_kalai.db")
        if db_file.exists():
            try:
                db_file.unlink()
            except OSError:
                pass

    def _login(self, email: str, password: str = "KalaiDemo2026!") -> str:
        res = self.client.post("/api/auth/login", json={"email": email, "password": password})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()["access_token"]

    def test_01_registry_exposes_all_nine_agents(self):
        token = self._login("lakshmi@demo.kalaiconnect.in")
        res = self.client.get("/api/agents/registry", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(res.status_code, 200)
        names = {a["agent_name"] for a in res.json()["agents"]}
        expected = {
            "voice_agent",
            "product_agent",
            "passport_agent",
            "pricing_agent",
            "matching_agent",
            "collaboration_agent",
            "negotiation_agent",
            "demand_agent",
            "growth_coach",
        }
        self.assertEqual(names, expected)

    def test_02_voice_and_product_agents_and_clarification(self):
        token = self._login("lakshmi@demo.kalaiconnect.in")
        headers = {"Authorization": f"Bearer {token}"}

        # Missing transcript -> needs_clarification
        empty_res = self.client.post(
            "/api/agents/voice_agent/run",
            headers=headers,
            json={"structured_input": {"transcript": ""}, "language_preference": "ta"},
        )
        self.assertEqual(empty_res.status_code, 200)
        self.assertEqual(empty_res.json()["execution_status"], "needs_clarification")

        # Valid Tamil/English craft transcript
        ok_res = self.client.post(
            "/api/agents/voice_agent/run",
            headers=headers,
            json={
                "structured_input": {
                    "transcript": "I wove 20 organic cotton handloom bags using natural indigo dye in 5 hours."
                },
                "language_preference": "ta",
            },
        )
        self.assertEqual(ok_res.status_code, 200)
        vout = ok_res.json()["structured_output"]
        self.assertIn("transcript", vout)

        # Product agent missing input -> needs_clarification
        p_empty = self.client.post(
            "/api/agents/product_agent/run",
            headers=headers,
            json={"structured_input": {}},
        )
        self.assertEqual(p_empty.json()["execution_status"], "needs_clarification")

        # Product agent moodboard translation + human approval gate
        mood_res = self.client.post(
            "/api/agents/product_agent/run",
            headers=headers,
            json={"structured_input": {"mood_notes": "Earth-tone terracotta block-printed cotton totes"}},
        )
        self.assertEqual(mood_res.status_code, 200)
        self.assertTrue(mood_res.json()["human_approval_required"])
        self.assertIn("ai_draft_brief", mood_res.json()["structured_output"])

        # Multipart audio upload endpoint with fallback text
        audio_res = self.client.post(
            "/api/agents/voice/transcribe",
            headers=headers,
            data={"language": "ta", "transcript": "கையால் நெய்த பருத்தி பை"},
            files={"audio": ("sample.webm", b"RIFF0000WEBMDATA", "audio/webm")},
        )
        self.assertEqual(audio_res.status_code, 200)
        self.assertIn("stt_adapter", audio_res.json()["structured_output"])

    def test_03_passport_pricing_and_matching_agents(self):
        lak_token = self._login("lakshmi@demo.kalaiconnect.in")
        sel_token = self._login("selvi@demo.kalaiconnect.in")
        buyer_token = self._login("chennaiboutique@demo.kalaiconnect.in")
        lak_h = {"Authorization": f"Bearer {lak_token}"}
        sel_h = {"Authorization": f"Bearer {sel_token}"}
        buyer_h = {"Authorization": f"Bearer {buyer_token}"}

        with SessionLocal() as db:
            lak_art = db.query(ArtisanProfile).join(User).filter(User.email == "lakshmi@demo.kalaiconnect.in").one()
            lak_prod = db.query(Product).filter(Product.artisan_id == lak_art.id).first()
            self.assertIsNotNone(lak_prod)
            lak_prod_id = lak_prod.id

        # PassportAgent: owner can retrieve/generate
        pp_ok = self.client.post(
            "/api/agents/passport_agent/run",
            headers=lak_h,
            json={"structured_input": {"product_id": lak_prod_id}},
        )
        self.assertEqual(pp_ok.status_code, 200)
        self.assertTrue(pp_ok.json()["structured_output"]["passport_code"].startswith("KP-"))

        # PassportAgent RBAC: another artisan cannot mint/manage Lakshmi's product passport
        pp_deny = self.client.post(
            "/api/agents/passport_agent/run",
            headers=sel_h,
            json={"structured_input": {"product_id": lak_prod_id}},
        )
        self.assertEqual(pp_deny.status_code, 403)

        # PricingAgent: deterministic below-cost warning
        pr_loss = self.client.post(
            "/api/agents/pricing_agent/run",
            headers=lak_h,
            json={
                "structured_input": {
                    "material_cost": 400,
                    "labour_cost": 450,
                    "other_cost": 50,
                    "offered_price": 750,
                    "quantity": 10,
                    "estimated_hours": 5,
                }
            },
        )
        self.assertEqual(pr_loss.status_code, 200)
        self.assertEqual(pr_loss.json()["structured_output"]["status"], "BELOW_COST")
        self.assertTrue(pr_loss.json()["structured_output"]["warning_flag"])

        # MatchingAgent via both /api/agents/matching_agent/run & /api/matching/recommendations
        m_res = self.client.post(
            "/api/agents/matching_agent/run",
            headers=buyer_h,
            json={"structured_input": {"craft_category": "Silk", "quantity": 40, "budget_per_unit": 2500}},
        )
        self.assertEqual(m_res.status_code, 200)
        self.assertGreaterEqual(len(m_res.json()["structured_output"]["matched_artisans"]), 1)

        rec_res = self.client.get("/api/matching/recommendations?craft_category=Handloom&quantity=50")
        self.assertEqual(rec_res.status_code, 200)
        self.assertGreaterEqual(len(rec_res.json()), 1)
        self.assertIn("match_score", rec_res.json()[0])

    def test_04_collaboration_negotiation_and_demand_agents(self):
        buyer_token = self._login("chennaiboutique@demo.kalaiconnect.in")
        lak_token = self._login("lakshmi@demo.kalaiconnect.in")
        sel_token = self._login("selvi@demo.kalaiconnect.in")
        coop_token = self._login("collective@demo.kalaiconnect.in")

        b_h = {"Authorization": f"Bearer {buyer_token}"}
        l_h = {"Authorization": f"Bearer {lak_token}"}
        s_h = {"Authorization": f"Bearer {sel_token}"}
        c_h = {"Authorization": f"Bearer {coop_token}"}

        # E2E Scenario 4: Pooled demand aggregation (50 + 100 + 200 = 350 potential demand, NOT confirmed orders)
        with SessionLocal() as db:
            lak_art = db.query(ArtisanProfile).join(User).filter(User.email == "lakshmi@demo.kalaiconnect.in").one()
            prod = db.query(Product).filter(Product.artisan_id == lak_art.id).first()
            buyer = db.query(BuyerProfile).join(User).filter(User.email == "chennaiboutique@demo.kalaiconnect.in").one()
            # Add 3 enquiries for deterministic 50 + 100 + 200 test on a clean product
            test_prod = Product(
                artisan_id=lak_art.id,
                title_en="Pool Test Cotton Stole",
                description_en="Test woven cotton stole",
                category="Handloom Stoles",
                craft_technique="Pit Loom",
                materials_declared=["Organic Cotton"],
                material_cost=250.0,
                labour_cost=350.0,
                other_cost=50.0,
                estimated_hours=4.0,
                selling_price=900.0,
                status="published",
                artisan_approved=True,
            )
            db.add(test_prod)
            db.flush()
            for q in (50, 100, 200):
                db.add(
                    BuyerEnquiry(
                        product_id=test_prod.id,
                        buyer_id=buyer.id,
                        artisan_id=lak_art.id,
                        requested_quantity=q,
                        offered_unit_price=880.0,
                        target_deadline=date.today() + timedelta(days=25),
                        message_en=f"Need {q} cotton stoles",
                        status="pending",
                    )
                )
            # Also add one below-cost enquiry to test NegotiationAgent counter-proposal
            low_enq = BuyerEnquiry(
                product_id=test_prod.id,
                buyer_id=buyer.id,
                artisan_id=lak_art.id,
                requested_quantity=30,
                offered_unit_price=400.0,
                target_deadline=date.today() + timedelta(days=20),
                message_en="Can you supply at Rs 400?",
                status="pending",
            )
            db.add(low_enq)
            db.commit()
            test_prod_id = test_prod.id
            low_enq_id = low_enq.id

        # DemandAgent summary checks exact sum 50+100+200+30 = 380 potential demand, separate from confirmed orders
        dem_res = self.client.post(
            "/api/agents/demand_agent/run",
            headers=l_h,
            json={"structured_input": {"product_id": test_prod_id, "moq_threshold": 300}},
        )
        self.assertEqual(dem_res.status_code, 200)
        pd = dem_res.json()["structured_output"]["potential_demand"]
        co = dem_res.json()["structured_output"]["confirmed_orders"]
        self.assertFalse(pd["is_confirmed_order"])
        self.assertTrue(co["is_confirmed_order"])
        self.assertEqual(pd["total_potential_qty"], 380)
        self.assertTrue(pd["threshold_met"])
        self.assertTrue(dem_res.json()["human_approval_required"])

        # NegotiationAgent: evaluates below-cost enquiry & prepares counter-offer WITHOUT locking deal
        neg_res = self.client.get(f"/api/enquiries/{low_enq_id}/negotiation-assist", headers=l_h)
        self.assertEqual(neg_res.status_code, 200)
        nout = neg_res.json()["structured_output"]
        self.assertEqual(nout["profit_assessment"]["status"], "BELOW_COST")
        self.assertGreater(nout["recommended_counter_unit_price"], 400.0)
        self.assertFalse(nout["final_deal_locked"])
        self.assertTrue(neg_res.json()["human_approval_required"])

        # NegotiationAgent RBAC: Selvi cannot inspect Lakshmi's enquiry
        neg_deny = self.client.get(f"/api/enquiries/{low_enq_id}/negotiation-assist", headers=s_h)
        self.assertEqual(neg_deny.status_code, 403)

        # CollaborationAgent inline & shortfall warning
        col_res = self.client.post(
            "/api/agents/collaboration_agent/run",
            headers=c_h,
            json={"structured_input": {"craft_category": "Handloom", "quantity": 100000}},
        )
        self.assertEqual(col_res.status_code, 200)
        self.assertEqual(col_res.json()["execution_status"], "partial")
        self.assertFalse(col_res.json()["structured_output"]["feasible"])
        self.assertTrue(col_res.json()["human_approval_required"])

    def test_05_growth_coach_rbac_and_grounding(self):
        lak_token = self._login("lakshmi@demo.kalaiconnect.in")
        buyer_token = self._login("chennaiboutique@demo.kalaiconnect.in")
        l_h = {"Authorization": f"Bearer {lak_token}"}
        b_h = {"Authorization": f"Bearer {buyer_token}"}

        # Buyer denied access to artisan Growth Coach
        b_deny = self.client.post(
            "/api/agents/growth_coach/run",
            headers=b_h,
            json={"structured_input": {"question": "Show artisan earnings"}},
        )
        self.assertEqual(b_deny.status_code, 403)

        # Artisan querying another artisan ID is denied
        with SessionLocal() as db:
            sel_art = db.query(ArtisanProfile).join(User).filter(User.email == "selvi@demo.kalaiconnect.in").one()
            sel_id = sel_art.id

        cross_deny = self.client.post(
            "/api/agents/growth_coach/run",
            headers=l_h,
            json={"structured_input": {"artisan_id": sel_id, "question": "What are her earnings?"}},
        )
        self.assertEqual(cross_deny.status_code, 403)

        # Owner artisan gets grounded metrics snapshot
        gc_ok = self.client.post(
            "/api/agents/growth_coach/run",
            headers=l_h,
            json={"structured_input": {"question": "How can I grow my handloom business?"}},
        )
        self.assertEqual(gc_ok.status_code, 200)
        snap = gc_ok.json()["structured_output"]["context_snapshot"]
        self.assertIn("published_products", snap)
        self.assertIn("received_net_earnings_inr", snap)

    def test_06_orchestrator_e2e_workflows_guards_and_fallback(self):
        lak_token = self._login("lakshmi@demo.kalaiconnect.in")
        coop_token = self._login("collective@demo.kalaiconnect.in")
        l_h = {"Authorization": f"Bearer {lak_token}"}
        c_h = {"Authorization": f"Bearer {coop_token}"}

        # E2E Scenario 1: Voice -> Product -> Pricing -> Passport workflow under Orchestrator
        idem_key = "test-idem-prod-001"
        p_res = self.client.post(
            "/api/agents/orchestrate",
            headers=l_h,
            json={
                "workflow": "PRODUCT_CREATION",
                "intent_text": "Create product listing draft from voice",
                "language_preference": "ta",
                "idempotency_key": idem_key,
                "payload": {
                    "transcript": "நான் 6 மணி நேரத்தில் இயற்கை சாய பருத்தி கைப்பை நெய்தேன்.",
                    "material_cost": 280,
                    "labour_cost": 420,
                    "other_cost": 40,
                    "estimated_hours": 6,
                },
            },
        )
        self.assertEqual(p_res.status_code, 200, p_res.text)
        body = p_res.json()
        self.assertEqual(body["workflow"], "PRODUCT_CREATION")
        executed_names = [s["agent_name"] for s in body["steps_executed"]]
        self.assertEqual(executed_names, ["voice_agent", "product_agent", "pricing_agent", "passport_agent"])
        self.assertTrue(body["human_approval_required"])

        # Idempotency guard returns identical request_id cleanly without duplicating
        p_dup = self.client.post(
            "/api/agents/orchestrate",
            headers=l_h,
            json={
                "workflow": "PRODUCT_CREATION",
                "idempotency_key": idem_key,
                "payload": {"transcript": "duplicate call"},
            },
        )
        self.assertEqual(p_dup.status_code, 200)
        self.assertEqual(p_dup.json()["request_id"], body["request_id"])

        # E2E Scenario 2: Bulk Collaboration multi-agent workflow (Demand -> Matching -> Collaboration -> Pricing)
        b_res = self.client.post(
            "/api/agents/orchestrate",
            headers=c_h,
            json={
                "workflow": "BULK_COLLABORATION",
                "language_preference": "ta",
                "payload": {
                    "requirement_text": "Need 150 terracotta planters at Rs 650 per piece to Chennai in 25 days",
                    "quantity": 150,
                    "budget_per_unit": 650,
                },
            },
        )
        self.assertEqual(b_res.status_code, 200)
        b_steps = [s["agent_name"] for s in b_res.json()["steps_executed"]]
        # Master upgrade: without artisan-provided costs, pricing is skipped (no costs fabricated from the budget)
        self.assertEqual(b_steps, ["negotiation_agent", "demand_agent", "matching_agent", "collaboration_agent"])
        self.assertTrue(any("material_cost" in m for m in b_res.json()["missing_info"]))
        self.assertTrue(b_res.json()["human_approval_required"])

        # With real artisan costs supplied, the pricing step runs
        b2 = self.client.post(
            "/api/agents/orchestrate",
            headers=c_h,
            json={"workflow": "BULK_COLLABORATION", "payload": {
                "requirement_text": "Need 150 terracotta planters at Rs 650 per piece to Chennai in 25 days",
                "quantity": 150, "budget_per_unit": 650, "material_cost": 180, "labour_cost": 250}},
        )
        self.assertEqual(b2.json()["steps_executed"][-1]["agent_name"], "pricing_agent")

        # Execution logs written to DB and readable via /api/agents/logs
        logs_res = self.client.get("/api/agents/logs", headers=l_h)
        self.assertEqual(logs_res.status_code, 200)
        self.assertGreaterEqual(len(logs_res.json()), 4)

        # Gemini outage / failure fallback resilience test
        with SessionLocal() as db:
            lak_user = db.query(User).filter(User.email == "lakshmi@demo.kalaiconnect.in").one()
            with patch("app.services.gemini_service.gemini_adapter.generate_structured", return_value=(None, {"provider": "fallback_rule_engine", "error": "simulated_outage"})):
                fb_res = orchestrator.orchestrate(
                    db,
                    lak_user,
                    OrchestratorRequest(
                        workflow="PRODUCT_CREATION",
                        payload={"transcript": "Wove a cotton saree in 8 hours", "material_cost": 500, "labour_cost": 600},
                    ),
                )
            self.assertIn(fb_res.execution_status, ("success", "partial"))
            self.assertIn("listing", fb_res.final_result)
            db_logs = db.query(AgentExecutionLog).filter(AgentExecutionLog.request_id == fb_res.request_id).count()
            self.assertEqual(db_logs, 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
