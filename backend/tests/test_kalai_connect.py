"""Comprehensive end-to-end backend tests covering all 4 roles & system edge cases."""

import os
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["DATABASE_URL"] = "sqlite:///./test_kalai_connect.db"

from fastapi.testclient import TestClient  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402


class KalaiConnectEndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db_file = Path("test_kalai_connect.db")
        if db_file.exists():
            db_file.unlink()
        cls.client_cm = TestClient(app)
        cls.client = cls.client_cm.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_cm.__exit__(None, None, None)
        engine.dispose()
        db_file = Path("test_kalai_connect.db")
        if db_file.exists():
            try:
                db_file.unlink()
            except OSError:
                pass

    def _login(self, email: str, password: str = "KalaiDemo2026!") -> str:
        res = self.client.post("/api/auth/login", json={"email": email, "password": password})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()["access_token"]

    def test_01_health_and_seeded_marketplace(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

        mp = self.client.get("/api/marketplace/products")
        self.assertEqual(mp.status_code, 200)
        products = mp.json()
        self.assertGreaterEqual(len(products), 4)
        pcode = products[0]["passport_code"]
        self.assertTrue(pcode.startswith("KP-"))

        # Public Craft Passport must exist and NOT expose private verification document_url
        pp = self.client.get(f"/api/passports/public/{pcode}")
        self.assertEqual(pp.status_code, 200)
        body = pp.json()
        self.assertIn("evidence_graph", body)
        self.assertNotIn("document_url", str(body))

    def test_02_artisan_register_voice_product_profit_guardian(self):
        reg = self.client.post("/api/auth/register", json={
            "email": "test.weaver@example.com",
            "password": "StrongPassword1!",
            "full_name": "Kaveri Weaver",
            "role": "artisan",
            "village": "Arni",
            "district": "Tiruvannamalai",
            "primary_craft": "Handloom Silk",
            "weekly_capacity_units": 30,
        })
        self.assertEqual(reg.status_code, 201, reg.text)
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Profit Guardian below-cost test: ₹850 cost vs ₹700 offer
        pg = self.client.post("/api/profit-guardian/calculate", json={
            "material_cost": 300,
            "labour_cost": 500,
            "other_cost": 50,
            "offered_price": 700,
            "quantity": 10,
            "estimated_hours": 5,
        })
        self.assertEqual(pg.status_code, 200)
        self.assertEqual(pg.json()["status"], "BELOW_COST")
        self.assertTrue(pg.json()["warning_flag"])

        # Voice-to-Business draft
        draft_res = self.client.post("/api/ai/voice-to-product", headers=headers, json={
            "transcript": "I wove a natural dyed cotton embroidered bag in 6 hours using handloom cloth.",
            "language": "en",
            "material_cost": 300,
            "labour_cost": 500,
            "other_cost": 50,
        })
        self.assertEqual(draft_res.status_code, 200)
        self.assertTrue(draft_res.json()["human_approval_required"])

        # Create product as pending_approval then explicitly approve (Artisan in Control)
        prod_res = self.client.post("/api/products", headers=headers, json={
            "title_en": "Arni Handloom Cotton Bag",
            "description_en": "Handwoven cotton bag from Arni cluster.",
            "category": "Embroidered Bags",
            "craft_technique": "Pit-Loom Weaving",
            "materials_declared": ["Cotton"],
            "material_cost": 300,
            "labour_cost": 500,
            "other_cost": 50,
            "selling_price": 1200,
            "artisan_approved": False,
        })
        self.assertEqual(prod_res.status_code, 201, prod_res.text)
        pid = prod_res.json()["id"]
        self.assertEqual(prod_res.json()["status"], "pending_approval")

        pub = self.client.post(f"/api/products/{pid}/approve-publish", headers=headers)
        self.assertEqual(pub.status_code, 200)
        self.assertEqual(pub.json()["status"], "published")

    def test_03_rbac_forbids_public_admin_and_non_admin(self):
        # Cannot register as admin
        bad_reg = self.client.post("/api/auth/register", json={
            "email": "hacker@example.com",
            "password": "Password123!",
            "full_name": "Bad Actor",
            "role": "admin",
        })
        self.assertEqual(bad_reg.status_code, 422)

        # Artisan cannot access admin analytics
        lak_token = self._login("lakshmi@demo.kalaiconnect.in")
        adm = self.client.get("/api/admin/analytics", headers={"Authorization": f"Bearer {lak_token}"})
        self.assertEqual(adm.status_code, 403)

    def test_04_bulk_allocation_over_allocation_guard_and_commitment(self):
        buyer_token = self._login("chennaiboutique@demo.kalaiconnect.in")
        lak_token = self._login("lakshmi@demo.kalaiconnect.in")
        coop_token = self._login("collective@demo.kalaiconnect.in")
        b_headers = {"Authorization": f"Bearer {buyer_token}"}
        l_headers = {"Authorization": f"Bearer {lak_token}"}
        c_headers = {"Authorization": f"Bearer {coop_token}"}

        # What-If Order Studio pre-commitment simulation
        sim = self.client.post("/api/simulations/what-if", json={
            "craft_category": "Embroidered Bags",
            "quantity": 1200,
            "target_deadline": (date.today() + timedelta(days=30)).isoformat(),
            "customization_level": "bespoke",
            "material_tier": "organic_cotton",
            "packaging_type": "gift_box",
        })
        self.assertEqual(sim.status_code, 200)
        self.assertTrue(sim.json()["simulation_only"])
        self.assertIn("promise_confidence", sim.json())

        # Buyer creates new bulk requirement
        bulk_res = self.client.post("/api/bulk-requirements", headers=b_headers, json={
            "title": "300 Festive Cotton Bags",
            "raw_prompt": "Need 300 embroidered cotton bags within 35 days",
            "craft_category": "Embroidered Bags",
            "materials": ["Cotton"],
            "quantity": 300,
            "budget_per_unit": 1150,
            "target_deadline": (date.today() + timedelta(days=35)).isoformat(),
        })
        self.assertEqual(bulk_res.status_code, 201, bulk_res.text)
        proposals = bulk_res.json()["allocation_plan"]["proposals"]
        self.assertGreater(len(proposals), 0)

        # Test Voice-Bound Commitment workflow
        init_vbc = self.client.post("/api/commitments/initiate", headers=l_headers, json={
            "language": "ta",
            "spoken_transcript": "100 பைகள் ₹1100 விலையில் 30 நாளில் தருவேன்",
            "quantity": 100,
            "unit_price": 1100,
            "deadline": (date.today() + timedelta(days=30)).isoformat(),
        })
        self.assertEqual(init_vbc.status_code, 201)
        cid = init_vbc.json()["id"]
        self.assertFalse(init_vbc.json()["confirmed"])

        conf_vbc = self.client.post(f"/api/commitments/{cid}/confirm", headers=l_headers, json={
            "confirmation_pin": "4321",
            "confirmation_method": "otp_pin",
        })
        self.assertEqual(conf_vbc.status_code, 200)
        self.assertTrue(conf_vbc.json()["confirmed"])
        self.assertTrue(conf_vbc.json()["pdf_url"].endswith(".pdf"))

        # Cooperative checks overview
        coop_ov = self.client.get("/api/cooperative/overview", headers=c_headers)
        self.assertEqual(coop_ov.status_code, 200)
        self.assertGreaterEqual(len(coop_ov.json()["members"]), 5)

    def test_05_order_change_impact_delay_warning_heritage_and_admin(self):
        buyer_token = self._login("chennaiboutique@demo.kalaiconnect.in")
        lak_token = self._login("lakshmi@demo.kalaiconnect.in")
        admin_token = self._login("officer@kalaiconnect.in", "KalaiAdmin!2026#Secure")
        b_headers = {"Authorization": f"Bearer {buyer_token}"}
        l_headers = {"Authorization": f"Bearer {lak_token}"}
        a_headers = {"Authorization": f"Bearer {admin_token}"}

        # Orders list includes seeded KLC-DEMO-0200 with Delay Early Warning
        orders = self.client.get("/api/orders", headers=b_headers).json()
        self.assertGreaterEqual(len(orders), 1)
        demo_order = orders[0]
        self.assertGreaterEqual(len(demo_order["delay_warnings"]), 1)

        # Change Impact Analyzer (without applying version yet)
        impact = self.client.post(f"/api/orders/{demo_order['id']}/change-impact", headers=b_headers, json={
            "new_quantity": 260,
            "new_color_spec": "Deep Terracotta & Gold",
            "apply_as_pending_version": False,
        })
        self.assertEqual(impact.status_code, 200)
        self.assertGreater(impact.json()["extra_material_cost"], 0)
        self.assertGreater(impact.json()["timeline_delta_days"], 0)

        # Heritage interview -> private record -> consent -> magazine PDF
        iv = self.client.post("/api/heritage/interviews/start", headers=l_headers, json={
            "craft_name": "Kanchipuram Korvai",
            "language": "ta",
        })
        self.assertEqual(iv.status_code, 201)
        iv_id = iv.json()["interview_id"]
        for i in range(6):
            ans = self.client.post(f"/api/heritage/interviews/{iv_id}/answer", headers=l_headers, json={
                "answer_text": f"Heritage step {i+1}: Traditional wooden loom & natural dye knowledge."
            })
            self.assertEqual(ans.status_code, 200)
        self.assertTrue(ans.json()["completed"])
        rec_id = ans.json()["heritage_record_id"]

        # Unapproved private record should NOT appear in public heritage listing
        pub_recs = self.client.get("/api/heritage/records").json()
        self.assertFalse(any(r["id"] == rec_id for r in pub_recs))

        # Admin analytics & verification queue
        an = self.client.get("/api/admin/analytics", headers=a_headers)
        self.assertEqual(an.status_code, 200)
        self.assertGreaterEqual(an.json()["metrics"]["registered_artisans"], 5)

        vq = self.client.get("/api/admin/verification-queue", headers=a_headers)
        self.assertEqual(vq.status_code, 200)
        pending = [x for x in vq.json() if x["status"] == "pending"]
        self.assertGreaterEqual(len(pending), 1)
        dec = self.client.post(f"/api/admin/verification-queue/{pending[0]['id']}/decide", headers=a_headers, json={
            "status": "approved",
            "reviewer_notes": "Verified cooperative endorsement",
        })
        self.assertEqual(dec.status_code, 200)

    def test_06_over_allocation_duplicate_confirm_and_invalid_input_guards(self):
        lak_token = self._login("lakshmi@demo.kalaiconnect.in")
        buyer_token = self._login("chennaiboutique@demo.kalaiconnect.in")
        l_headers = {"Authorization": f"Bearer {lak_token}"}
        b_headers = {"Authorization": f"Bearer {buyer_token}"}

        # 1. Cannot accept allocation exceeding available capacity (e.g. 99999 units)
        allocs = self.client.get("/api/artisan/allocations", headers=l_headers).json()
        pending_alloc = next((a for a in allocs if a["artisan_decision"] == "proposed"), None)
        self.assertIsNotNone(pending_alloc)
        over = self.client.post(f"/api/allocations/{pending_alloc['id']}/decide", headers=l_headers, json={
            "decision": "accepted",
            "accepted_quantity": 99999,
        })
        self.assertEqual(over.status_code, 409)

        # 2. Accept valid quantity, then verify duplicate acceptance is blocked
        ok = self.client.post(f"/api/allocations/{pending_alloc['id']}/decide", headers=l_headers, json={
            "decision": "accepted",
            "accepted_quantity": pending_alloc["proposed_quantity"],
        })
        self.assertEqual(ok.status_code, 200)
        dup = self.client.post(f"/api/allocations/{pending_alloc['id']}/decide", headers=l_headers, json={
            "decision": "accepted",
            "accepted_quantity": 10,
        })
        self.assertEqual(dup.status_code, 409)

        # 3. Duplicate quotation -> order confirmation blocked
        bulks = self.client.get("/api/bulk-requirements", headers=b_headers).json()
        confirmed_bulk = next((b for b in bulks if b["quotations"] and b["quotations"][0]["status"] == "accepted"), None)
        if confirmed_bulk:
            dup_ord = self.client.post(f"/api/quotations/{confirmed_bulk['quotations'][0]['id']}/confirm-order", headers=b_headers)
            self.assertEqual(dup_ord.status_code, 409)

        # 4. Invalid auth rejected
        bad_auth = self.client.get("/api/artisan/products", headers={"Authorization": "Bearer invalid.token.here"})
        self.assertEqual(bad_auth.status_code, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)
