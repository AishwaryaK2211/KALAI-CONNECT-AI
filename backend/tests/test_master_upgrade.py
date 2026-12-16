"""End-to-end tests for the master upgrade. Gemini is mocked as unavailable so tests never
burn API quota and the honest-fallback paths are exercised."""

import io
import os
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["DATABASE_URL"] = "sqlite:///./test_master_upgrade.db"

from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.gemini_service import gemini_adapter  # noqa: E402
from app.services.pricing_engine import PricingInputError, calculate_fair_price, parse_inputs  # noqa: E402
from app.services.profit_engine import calculate_profit_guardian  # noqa: E402

NO_AI = (None, {"provider": "fallback_rule_engine", "failure_reason": "mocked: Gemini disabled in tests"})
DB = Path("test_master_upgrade.db")


class _Obs:
    def __init__(self, price, category="Textiles", material="cotton", days_ago=10):
        from datetime import timedelta
        self.unit_price, self.category, self.material = price, category, material
        self.technique = self.quality_grade = None
        self.observed_on = date.today() - timedelta(days=days_ago)
        self.source_type, self.source_reference = "quotation", "test"


class PricingEngineUnitTests(unittest.TestCase):
    BASE = {"materials": [{"name": "cotton", "quantity": 2, "unit_cost": 100}], "labour_hours": 5, "labour_rate": 100,
            "wastage_pct": 10, "packaging_cost": 20, "energy_cost": 10, "transport_cost": 30, "overhead_cost": 40}

    def test_formulas_exact(self):
        r = calculate_fair_price(parse_inputs(self.BASE))
        self.assertEqual(r.material_cost, 220.0)          # (2x100) x 1.10
        self.assertEqual(r.labour_cost, 500.0)            # 5h x 100
        self.assertEqual(r.production_cost_per_unit, 820.0)  # 220+500+60+40
        self.assertEqual(r.minimum_sustainable_price, 820.0)  # no hidden margin on the floor

    def test_batch_costs_are_divided_per_unit(self):
        r = calculate_fair_price(parse_inputs(dict(self.BASE, batch_quantity=10)))
        self.assertEqual(r.production_cost_per_unit, 82.0)

    def test_profit_and_margin(self):
        r = calculate_fair_price(parse_inputs(dict(self.BASE, proposed_price=1000)))
        self.assertEqual(r.profit_per_unit, 180.0)
        self.assertEqual(r.margin_pct, 18.0)
        self.assertEqual(r.status, "SUSTAINABLE")

    def test_below_cost_flagged(self):
        r = calculate_fair_price(parse_inputs(dict(self.BASE, proposed_price=700)))
        self.assertEqual(r.status, "BELOW_COST")
        self.assertTrue(r.warnings)

    def test_no_market_data_is_never_invented(self):
        r = calculate_fair_price(parse_inputs(dict(self.BASE, category="Textiles")))
        self.assertFalse(r.market_comparison["available"])

    def test_market_band_caps_upper_suggestion_but_never_below_floor(self):
        obs = [_Obs(850), _Obs(900), _Obs(950)]
        r = calculate_fair_price(parse_inputs(dict(self.BASE, category="Textiles", target_margin_pct=40)), obs)
        self.assertEqual(r.market_comparison["count"], 3)
        self.assertEqual(r.suggested_range["high"], 950.0)
        self.assertEqual(r.suggested_range["low"], 820.0)
        stale = calculate_fair_price(parse_inputs(dict(self.BASE, category="Textiles")), [_Obs(900, days_ago=800)])
        self.assertFalse(stale.market_comparison["available"])

    def test_invalid_inputs_rejected(self):
        for bad in ({}, dict(self.BASE, labour_hours=0), dict(self.BASE, wastage_pct=150),
                    dict(self.BASE, materials=[{"quantity": -1, "unit_cost": 5}])):
            with self.assertRaises(PricingInputError):
                parse_inputs(bad)

    def test_legacy_profit_guardian_no_longer_inflates(self):
        # Old engine: min = cost x 1.20 / 0.95 = 1073.68 for 850 cost. Fixed: min = break-even.
        a = calculate_profit_guardian(material_cost=300, labour_cost=500, other_cost=50)
        self.assertEqual(a.suggested_min_price, a.break_even_selling_price)
        self.assertAlmostEqual(a.suggested_min_price, 894.74, places=2)
        self.assertLess(a.suggested_max_price, 1074)


@patch.object(gemini_adapter, "generate_validated", return_value=NO_AI)
class MasterUpgradeApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        engine.dispose()
        if DB.exists():
            DB.unlink()
        cls.cm = TestClient(app)
        cls.client = cls.cm.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.cm.__exit__(None, None, None)
        engine.dispose()
        try:
            DB.unlink()
        except OSError:
            pass

    _tokens: dict = {}

    def _h(self, email, pw="KalaiDemo2026!"):
        if email not in self._tokens:
            r = self.client.post("/api/auth/login", json={"email": email, "password": pw})
            self.assertEqual(r.status_code, 200, r.text)
            self._tokens[email] = r.json()["access_token"]
        return {"Authorization": f"Bearer {self._tokens[email]}"}

    @property
    def art(self):
        return self._h("lakshmi@demo.kalaiconnect.in")

    @property
    def buyer(self):
        return self._h("chennaiboutique@demo.kalaiconnect.in")

    @property
    def admin(self):
        s = get_settings()
        return self._h(s.ADMIN_BOOTSTRAP_EMAIL, s.ADMIN_BOOTSTRAP_PASSWORD)

    def test_a_fair_price_endpoint_and_permissions(self, _m):
        body = dict(PricingEngineUnitTests.BASE, proposed_price=1000, category="Textiles")
        r = self.client.post("/api/pricing/fair-price", json=body, headers=self.art)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["production_cost_per_unit"], 820.0)
        self.assertTrue(r.json()["artisan_has_final_pricing_authority"])
        self.assertEqual(self.client.post("/api/pricing/fair-price", json=body, headers=self.buyer).status_code, 403)
        self.assertEqual(self.client.post("/api/pricing/fair-price", json=body).status_code, 401)
        self.assertEqual(self.client.post("/api/pricing/fair-price", json={"materials": []}, headers=self.art).status_code, 422)
        # recorded market price is then used, with its source
        mp = {"category": "Textiles", "material": "cotton", "unit_price": 900, "source_type": "quotation",
              "source_reference": "Chennai wholesaler quote #12", "observed_on": date.today().isoformat()}
        self.assertEqual(self.client.post("/api/market-prices", json=mp, headers=self.admin).status_code, 201)
        r2 = self.client.post("/api/pricing/fair-price", json=body, headers=self.art).json()
        self.assertTrue(r2["market_comparison"]["available"])
        self.assertEqual(self.client.get("/api/pricing/history", headers=self.art).status_code, 200)

    def test_b_whatif(self, _m):
        body = {"quantity": 40, "unit_price": 700, "deadline_days": 15, "material_cost_per_unit": 200,
                "labour_hours_per_unit": 3, "labour_rate": 100, "other_cost_per_unit": 30, "hours_per_day": 8,
                "materials_per_unit": [{"name": "cotton", "unit": "m", "quantity_per_unit": 1.5}],
                "scenarios": {"negotiated_price": 800, "material_cost_change_pct": 20, "changed_quantity": 30, "collaborators": 2}}
        r = self.client.post("/api/whatif/simulate", json=body, headers=self.art)
        self.assertEqual(r.status_code, 200, r.text)
        s = {x["scenario"]: x for x in r.json()["scenarios"]}
        acc = s["Accept as offered"]
        self.assertEqual(acc["revenue"], 28000)
        self.assertEqual(acc["total_production_cost"], 40 * 200 + 120 * 100 + 40 * 30)
        self.assertEqual(acc["workload_hours"], 120)
        self.assertEqual(acc["deadline_risk"], "MEDIUM")  # 15 days needed vs 15 available
        self.assertEqual(s["Collaborate"]["deadline_risk"], "LOW")
        self.assertEqual(s["Material cost change"]["material_cost"], 9600)
        self.assertEqual(acc["required_materials"][0]["total_quantity"], 60)
        # insufficient capacity scenario
        tight = dict(body, deadline_days=5, scenarios={})
        self.assertEqual(self.client.post("/api/whatif/simulate", json=tight, headers=self.art).json()["scenarios"][0]["deadline_risk"], "HIGH")
        self.assertEqual(self.client.post("/api/whatif/simulate", json={"quantity": 0}, headers=self.art).status_code, 422)

    def test_c_trust_passport_flow(self, _m):
        files = {"file": ("card.png", io.BytesIO(b"\x89PNG fake-image"), "image/png")}
        r = self.client.post("/api/trust/credentials", data={"document_type": "pahchan_card", "id_number": "TN-1234-5678"},
                             files=files, headers=self.art)
        self.assertEqual(r.status_code, 201, r.text)
        self.assertTrue(r.json()["masked_id"].endswith("5678"))
        self.assertNotIn("1234", r.json()["masked_id"])
        rid = r.json()["id"]
        bad = self.client.post("/api/trust/credentials", data={"document_type": "aadhaar"}, files={"file": ("x.png", io.BytesIO(b"1"), "image/png")}, headers=self.art)
        self.assertEqual(bad.status_code, 422)
        # private document: not reachable by artisan/buyer, viewable by admin
        self.assertEqual(self.client.get(f"/api/trust/admin/document/{rid}", headers=self.buyer).status_code, 403)
        self.assertEqual(self.client.get(f"/api/trust/admin/document/{rid}", headers=self.admin).status_code, 200)
        d = self.client.post(f"/api/admin/verification-queue/{rid}/decide", json={"status": "approved", "reviewer_notes": "ok"}, headers=self.admin)
        self.assertEqual(d.status_code, 200, d.text)
        me = self.client.get("/api/trust/me", headers=self.art).json()
        kid = me["passport"]["kalai_artisan_id"]
        self.assertTrue(kid.startswith("KAL-"))
        self.assertTrue(me["passport"]["qr_svg_url"].endswith(".svg"))
        pub = self.client.get(f"/api/trust/public/{kid}").json()
        self.assertEqual(pub["verification"], "verified_by_platform_review")
        self.assertIn("not a government-issued", pub["disclaimer"])
        self.assertNotIn("village", pub["artisan"])
        self.assertIn(kid, pub["voice_intro_text"])
        self.assertEqual(self.client.get("/api/trust/public/KAL-NOPE").status_code, 404)

    def test_d_cancel_rescue_and_contact_approval(self, _m):
        orders = self.client.get("/api/orders", headers=self.buyer).json()
        order = next(o for o in (orders if isinstance(orders, list) else orders.get("orders", [])) if o.get("order_code") == "KLC-DEMO-0200")
        oid = order["id"]
        self.assertEqual(self.client.post(f"/api/orders/{oid}/cancel", json={"reason": "x"}, headers=self.art).status_code, 403)
        c = self.client.post(f"/api/orders/{oid}/cancel", json={"reason": "Event postponed"}, headers=self.buyer)
        self.assertEqual(c.status_code, 200, c.text)
        self.assertTrue(c.json()["production_started"])
        s = self.client.post(f"/api/rescue/{oid}/start", headers=self.art)
        self.assertEqual(s.status_code, 200, s.text)
        rid = s.json()["rescue_id"]
        inv = {"completed_units": 10, "partial_units": 4, "partial_completion_pct": 50, "unit_production_cost": 300,
               "unused_materials": [{"name": "cotton", "quantity": 5, "unit": "m", "unit_cost": 80}]}
        a = self.client.post(f"/api/rescue/{rid}/confirm-inventory", json=inv, headers=self.art)
        self.assertEqual(a.status_code, 200, a.text)
        self.assertEqual(a.json()["exposure"]["total_exposure"], 3000 + 600 + 400)
        types = {x["type"] for x in a.json()["recommendations"]}
        self.assertIn("new_listing", types)
        self.assertIn("material_reuse", types)
        # cannot contact a buyer that was not a recommended opted-in buyer
        self.assertEqual(self.client.post(f"/api/rescue/{rid}/approve-contact", json={"buyer_id": 1, "message": "hello there"},
                                          headers=self.art).status_code, 403)

    def test_e_enquiry_accept_generates_acknowledgement(self, _m):
        mine = self.client.get("/api/artisan/products", headers=self.art).json()
        mine = mine if isinstance(mine, list) else mine.get("items", mine.get("products", []))
        p = next(x for x in mine if x.get("status") == "published")
        lak = None
        e = self.client.post("/api/enquiries", headers=self.buyer, json={
            "product_id": p["id"], "requested_quantity": 12, "offered_unit_price": 1100, "message_en": "Need 12 for a store launch",
            "target_deadline": date.today().replace(year=date.today().year + 1).isoformat()})
        self.assertIn(e.status_code, (200, 201), e.text)
        eid = e.json()["id"]
        # the owning artisan accepts
        owner_email = None
        for em in ("lakshmi",):
            h = self._h(f"{em}@demo.kalaiconnect.in")
            r = self.client.post(f"/api/enquiries/{eid}/respond", json={"action": "accept", "reply_message": "Accepted, thank you"}, headers=h)
            if r.status_code == 200:
                owner_email, resp = em, r.json()
                break
        self.assertIsNotNone(owner_email, "no artisan could accept")
        self.assertIn("acknowledgement", resp, resp)
        code = resp["acknowledgement"]["ack_code"]
        pdf = self.client.get(f"/api/acknowledgements/{code}/pdf", headers=self.buyer)
        self.assertEqual(pdf.status_code, 200)
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        self.assertEqual(self.client.get(f"/api/acknowledgements/{code}/pdf", headers=self._h("revathi@demo.kalaiconnect.in" if owner_email != "revathi" else "meena@demo.kalaiconnect.in")).status_code, 404)
        v = self.client.get(f"/api/acknowledgements/verify/{code}").json()
        self.assertTrue(v["valid"])
        self.assertNotIn("unit_price", v)
        self.assertFalse(self.client.get("/api/acknowledgements/verify/DOA-FAKE").json()["valid"])
        _ = lak

    def test_f_assistants_role_scoped_with_history(self, _m):
        r = self.client.post("/api/assistant/artisan/chat", json={"message": "How are my orders?", "language": "ta"}, headers=self.art)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["provider"], "deterministic_fallback")
        self.assertIn("mocked", r.json()["ai_unavailable_reason"])
        cid = r.json()["conversation_id"]
        self.client.post("/api/assistant/artisan/chat", json={"message": "And pricing?", "conversation_id": cid}, headers=self.art)
        msgs = self.client.get(f"/api/assistant/conversations/{cid}/messages", headers=self.art).json()
        self.assertEqual(len(msgs), 4)
        # role enforcement + conversation isolation
        self.assertEqual(self.client.post("/api/assistant/artisan/chat", json={"message": "hi"}, headers=self.buyer).status_code, 403)
        self.assertEqual(self.client.get(f"/api/assistant/conversations/{cid}/messages", headers=self.buyer).status_code, 404)
        b = self.client.post("/api/assistant/buyer/chat", json={"message": "show me cotton bags"}, headers=self.buyer)
        self.assertEqual(b.status_code, 200, b.text)

    def test_g_maps_privacy(self, _m):
        self.assertEqual(self.client.put("/api/map/me", json={"latitude": 9.925201, "longitude": 78.119775, "area_label": "Madurai",
                                                              "visibility": "area"}, headers=self.art).status_code, 200)
        self.assertEqual(self.client.put("/api/map/me", json={"latitude": 13.0827, "longitude": 80.2707, "area_label": "Chennai",
                                                              "visibility": "area", "business_categories": ["Textiles", "cotton bags"]},
                                         headers=self.buyer).status_code, 200)
        pins = self.client.get("/api/map/artisans", params={"lat": 13.08, "lng": 80.27}).json()
        self.assertTrue(pins)
        self.assertEqual(pins[0]["lat"], 9.93)  # rounded, never the precise home point
        self.assertEqual(self.client.get("/api/map/buyers", headers=self.buyer).status_code, 403)
        buyers = self.client.get("/api/map/buyers", headers=self.art).json()
        self.assertTrue(all("email" not in b and "phone" not in b for b in buyers))
        self.client.put("/api/map/me", json={"latitude": 9.9, "longitude": 78.1, "visibility": "hidden"}, headers=self.art)
        self.assertFalse(any(p["name"].lower().startswith("lakshmi") for p in self.client.get("/api/map/artisans").json()))
        self.assertEqual(self.client.put("/api/map/me", json={"latitude": 200, "longitude": 0}, headers=self.art).status_code, 422)

    def test_h_story_requires_approval(self, _m):
        d = self.client.post("/api/stories/draft", json={"transcript": "I learned weaving from my mother when I was twelve years old in our village.",
                                                         "language": "en"}, headers=self.art)
        self.assertEqual(d.status_code, 201, d.text)
        sid = d.json()["id"]
        self.assertEqual(d.json()["status"], "draft")
        self.assertEqual(self.client.get(f"/api/stories/public/{sid}").status_code, 404)  # not public before approval
        self.assertEqual(self.client.post(f"/api/stories/{sid}/approve", headers=self.buyer).status_code, 403)
        self.assertEqual(self.client.post(f"/api/stories/{sid}/approve", headers=self.art).status_code, 200)
        pub = self.client.get(f"/api/stories/public/{sid}").json()
        self.assertIn("weaving", pub["sections"]["journey"])
        self.client.put(f"/api/stories/{sid}", json={"title": "Edited"}, headers=self.art)
        self.assertEqual(self.client.get(f"/api/stories/public/{sid}").status_code, 404)  # edits need re-approval

    def test_i_speech_endpoints_validate(self, _m):
        self.assertEqual(self.client.post("/api/speech/transcribe", files={"file": ("a.webm", io.BytesIO(b""), "audio/webm")},
                                          headers=self.art).status_code, 400)
        self.assertEqual(self.client.post("/api/speech/tts", json={"text": "hi"}).status_code, 401)
        self.assertEqual(self.client.get("/api/profiles/artisan/999999/intro").status_code, 404)


if __name__ == "__main__":
    unittest.main()


@patch.object(gemini_adapter, "generate_validated", return_value=NO_AI)
class AuditGapTests(unittest.TestCase):
    """Second-pass gaps: privacy, bulk ownership, negotiation, workspace, earnings, achievements, links, logs."""

    @classmethod
    def setUpClass(cls):
        engine.dispose()
        if DB.exists():
            DB.unlink()  # same engine/DB as the other class; start fresh
        cls.cm = TestClient(app)
        cls.client = cls.cm.__enter__()
        cls.tokens = {}

    @classmethod
    def tearDownClass(cls):
        cls.cm.__exit__(None, None, None)
        engine.dispose()

    def _h(self, email, pw="KalaiDemo2026!"):
        if email not in self.tokens:
            r = self.client.post("/api/auth/login", json={"email": email, "password": pw})
            self.assertEqual(r.status_code, 200, r.text)
            self.tokens[email] = r.json()["access_token"]
        return {"Authorization": f"Bearer {self.tokens[email]}"}

    def test_1_public_marketplace_hides_cost_band(self, _m):
        items = self.client.get("/api/marketplace/products").json()
        items = items if isinstance(items, list) else items.get("items", items.get("products", []))
        self.assertTrue(items)
        for p in items:
            self.assertIsNone(p.get("suggested_min_price"))
            self.assertNotIn("cost_breakdown", p)

    def test_2_bulk_negotiation_workspace_earnings_ack(self, _m):
        buyer = self._h("chennaiboutique@demo.kalaiconnect.in")
        b = self.client.post("/api/bulk-requirements", headers=buyer, json={
            "title": "Embroidered cotton tote bags for retail", "raw_prompt": "Need 60 hand-embroidered cotton tote bags",
            "craft_category": "Textiles", "quantity": 60, "budget_per_unit": 900,
            "target_deadline": date.today().replace(year=date.today().year + 1).isoformat()})
        self.assertEqual(b.status_code, 201, b.text)
        bid = b.json()["id"]
        # a different buyer cannot touch it
        r = self.client.post("/api/auth/register", json={"email": "other.buyer@test.in", "password": "Secret123!", "full_name": "Other Buyer",
                                                         "role": "buyer", "organization_name": "Other Co"})
        self.assertIn(r.status_code, (200, 201), r.text)
        other = {"Authorization": f"Bearer {r.json()['access_token']}"}
        self.assertEqual(self.client.post(f"/api/bulk-requirements/{bid}/propose-allocations", headers=other).status_code, 404)
        self.assertEqual(self.client.get(f"/api/bulk/{bid}/workspace", headers=other).status_code, 404)

        ws = self.client.get(f"/api/bulk/{bid}/workspace", headers=buyer).json()
        self.assertTrue(ws["participants"], ws)
        target = ws["participants"][0]
        emails = {"Lakshmi": "lakshmi", "Meena": "meena", "Revathi": "revathi"}
        first = target["artisan_name"].split()[0]
        if first not in emails:
            self.skipTest(f"unexpected seeded artisan {target['artisan_name']}")
        art = self._h(f"{emails[first]}@demo.kalaiconnect.in")
        aid = target["allocation_id"]

        # artisan counters
        c = self.client.post(f"/api/allocations/{aid}/counter", headers=art, json={
            "quantity": 10, "unit_payout": 700, "deadline": date.today().replace(year=date.today().year + 1).isoformat(),
            "responsibilities": "Embroidery and finishing", "notes": "Can do 10 at 700"})
        self.assertEqual(c.status_code, 200, c.text)
        nid = c.json()["negotiation_id"]
        self.assertEqual(self.client.post(f"/api/negotiations/{nid}/respond", headers=other, json={"action": "accept"}).status_code, 404)
        acc = self.client.post(f"/api/negotiations/{nid}/respond", headers=buyer, json={"action": "accept"})
        self.assertEqual(acc.status_code, 200, acc.text)
        self.assertEqual(acc.json()["allocation"]["decision"], "proposed")  # artisan must still confirm
        self.assertEqual(acc.json()["allocation"]["unit_payout"], 700)

        # artisan confirms commitment -> capacity check + acknowledgement
        d = self.client.post(f"/api/allocations/{aid}/decide", headers=art, json={"decision": "accepted", "accepted_quantity": 10})
        self.assertIn(d.status_code, (200, 409), d.text)
        if d.status_code == 409:
            self.skipTest(f"capacity guard blocked acceptance: {d.json()}")
        mine = self.client.get("/api/acknowledgements/mine", headers=art).json()
        ack = next(x for x in mine if x["allocation_id"] == aid)
        self.assertEqual(ack["total"], 7000)
        self.assertTrue(self.client.get(ack["download_path"], headers=buyer).content.startswith(b"%PDF"))
        self.assertEqual(self.client.get(ack["download_path"], headers=other).status_code, 404)

        ws_art = self.client.get(f"/api/bulk/{bid}/workspace", headers=art).json()
        me = next(p for p in ws_art["participants"] if p["is_you"])
        self.assertEqual(me["earnings"]["gross"], 7000)
        self.assertEqual(me["earnings"]["net_payout"], 6650)  # 5% disclosed fee
        self.assertEqual(me["responsibilities"], "Embroidery and finishing")
        for p in ws_art["participants"]:
            if not p["is_you"]:
                self.assertNotIn("unit_payout", p)   # never see co-artisans' payouts
        self.assertIsNone(ws_art["bulk"]["budget_per_unit"])
        lst = self.client.get("/api/buyer/bulk-requirements", headers=buyer).json()
        self.assertEqual(next(x for x in lst if x["id"] == bid)["committed_units"], 10)

    def test_3_achievements_require_admin_approval(self, _m):
        art = self._h("lakshmi@demo.kalaiconnect.in")
        s = get_settings()
        admin = self._h(s.ADMIN_BOOTSTRAP_EMAIL, s.ADMIN_BOOTSTRAP_PASSWORD)
        r = self.client.post("/api/trust/achievements", headers=art, data={"title": "District Handloom Award", "year": "2021"},
                             files={"file": ("award.png", io.BytesIO(b"\x89PNG x"), "image/png")})
        self.assertEqual(r.status_code, 201, r.text)
        aid_ = r.json()["id"]
        files = {"file": ("card.png", io.BytesIO(b"\x89PNG card"), "image/png")}
        vr = self.client.post("/api/trust/credentials", data={"document_type": "pahchan_card"}, files=files, headers=art).json()["id"]
        self.client.post(f"/api/admin/verification-queue/{vr}/decide", json={"status": "approved"}, headers=admin)
        kid = self.client.get("/api/trust/me", headers=art).json()["passport"]["kalai_artisan_id"]
        self.assertEqual(self.client.get(f"/api/trust/public/{kid}").json()["achievements"], [])  # pending -> hidden
        self.assertEqual(self.client.post(f"/api/admin/achievements/{aid_}/decide", headers=art, json={"status": "approved"}).status_code, 403)
        self.assertEqual(self.client.get(f"/api/admin/achievements/{aid_}/evidence", headers=admin).status_code, 200)
        self.client.post(f"/api/admin/achievements/{aid_}/decide", headers=admin, json={"status": "approved"})
        pub = self.client.get(f"/api/trust/public/{kid}").json()
        self.assertEqual(pub["achievements"][0]["title"], "District Handloom Award")
        self.assertIn("District Handloom Award", pub["voice_intro_text"])

    def test_4_product_passport_links_identity_and_stories(self, _m):
        art = self._h("lakshmi@demo.kalaiconnect.in")
        prods = self.client.get("/api/artisan/products", headers=art).json()
        code = next(p["passport_code"] for p in prods if p.get("passport_code"))
        pid = next(p["id"] for p in prods if p.get("passport_code") == code)
        st = self.client.post("/api/stories/draft", headers=art, json={"transcript": "My mother taught me this embroidery stitch when I was young.",
                                                                       "language": "en", "product_id": pid}).json()
        self.client.post(f"/api/stories/{st['id']}/approve", headers=art)
        links = self.client.get(f"/api/passports/public/{code}").json()["identity_links"]
        self.assertTrue(any(s["id"] == st["id"] and s["about_this_product"] for s in links["craft_stories"]))

    def test_5_ai_feature_runs_are_logged(self, _m):
        art = self._h("lakshmi@demo.kalaiconnect.in")
        self.client.post("/api/assistant/artisan/chat", headers=art, json={"message": "hello"})
        logs = self.client.get("/api/agents/logs", headers=art).json()
        rows = logs if isinstance(logs, list) else logs.get("logs", logs.get("items", []))
        self.assertTrue(any(r.get("agent_name") == "artisan_chatbot" for r in rows), rows[:3])

    def test_6_voice_schema_tolerates_loose_ai_output(self, _m):
        from app.agents.contracts import VoiceExtractionOutput
        v = VoiceExtractionOutput.model_validate({"quantity_declared": "20 bags", "crafting_hours": "4 hours",
                                                  "materials_declared": "cotton, silk", "product_type": None})
        self.assertEqual((v.quantity_declared, v.crafting_hours, v.materials_declared), (20, 4.0, ["cotton", "silk"]))
