"""Tests for the dataset import, catalogue images, production QR URLs and the grounded Artisan Assistant.
Gemini is mocked, so no API quota is used and both the AI and the offline paths are exercised."""

import csv
import io
import os
import sys
import tempfile
import unittest
import uuid
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_data_integration.db")

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from app.core.config import Settings, get_settings, validate_production_settings  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models.models import ArtisanProfile, BuyerEnquiry, BuyerProfile, CraftPassport, Product, ProductImage  # noqa: E402
from app.models.upgrade_models import FolkArtImage  # noqa: E402
from app.services import qr_service  # noqa: E402
from app.services.gemini_service import gemini_adapter  # noqa: E402

NO_AI = (None, {"provider": "fallback_rule_engine", "failure_reason": "mocked: Gemini disabled in tests"})
PW = "Secret123!"


def _register(c: TestClient, role: str, **extra) -> tuple[str, str]:
    email = f"di.{role}.{uuid.uuid4().hex[:8]}@test.in"
    r = c.post("/api/auth/register", json={"email": email, "password": PW, "full_name": f"DI {role}", "role": role,
                                          "preferred_language": "en", **extra})
    assert r.status_code in (200, 201), r.text
    return email, r.json()["access_token"]


class DataIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cm = TestClient(app)
        cls.c = cls.cm.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.cm.__exit__(None, None, None)

    # ---------- Artisan Assistant grounded in real records ----------
    def _artisan_with_data(self):
        a_email, a_tok = _register(self.c, "artisan", primary_craft="Embroidery", village="Kanchipuram", district="Kanchipuram")
        b_email, _ = _register(self.c, "buyer", organization_name="DI Boutique")
        db = SessionLocal()
        try:
            from app.models.models import User
            uid = db.query(User).filter(User.email == a_email).first().id
            buid = db.query(User).filter(User.email == b_email).first().id
            art = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == uid).first()
            buyer = db.query(BuyerProfile).filter(BuyerProfile.user_id == buid).first()
            hi = Product(artisan_id=art.id, title_en="DI Wide Margin Tote", description_en="Test tote", category="Bags", craft_technique="Embroidery",
                         material_cost=500, labour_cost=300, other_cost=0, selling_price=1000, status="published")
            lo = Product(artisan_id=art.id, title_en="DI Thin Margin Pouch", description_en="Test pouch", category="Bags", craft_technique="Embroidery",
                         material_cost=300, labour_cost=150, other_cost=0, selling_price=500, status="published")
            db.add_all([hi, lo])
            db.flush()
            enq = BuyerEnquiry(product_id=hi.id, buyer_id=buyer.id, artisan_id=art.id, requested_quantity=40,
                               offered_unit_price=700, message_en="Need 40 totes for a festival stall", status="pending")
            db.add(enq)
            db.commit()
            return a_tok, hi.id, lo.id, enq.id
        finally:
            db.close()

    def test_assistant_context_computes_real_margins_and_offer_check(self):
        tok, hi_id, lo_id, enq_id = self._artisan_with_data()
        captured = {}

        def fake(schema, system_instruction, user_prompt, **kw):
            captured["prompt"], captured["system"] = user_prompt, system_instruction
            return schema(reply="ok", suggested_actions=[]), {"provider": "google_gemini"}

        with patch.object(gemini_adapter, "generate_validated", side_effect=fake):
            r = self.c.post("/api/assistant/artisan/chat", json={"message": "Which product has the lowest margin?"},
                            headers={"Authorization": f"Bearer {tok}"})
        self.assertEqual(r.status_code, 200, r.text)
        p = captured["prompt"]
        self.assertIn("'margin_pct': 10.0", p)        # 500 - 450 = 50 -> 10%
        self.assertIn("'margin_pct': 20.0", p)        # 1000 - 800 = 200 -> 20%
        self.assertIn("BELOW your cost", p)            # offer 700 < cost 800
        self.assertIn("Need 40 totes for a festival stall", p)
        self.assertIn("DI Boutique", p)
        self.assertIn("already calculated by KALAI", captured["system"])

    def test_assistant_offline_fallback_answers_the_question_en_and_ta(self):
        tok, *_ , enq_id = self._artisan_with_data()
        h = {"Authorization": f"Bearer {tok}"}
        with patch.object(gemini_adapter, "generate_validated", return_value=NO_AI):
            r = self.c.post("/api/assistant/artisan/chat", json={"message": "Which product has the lowest margin?"}, headers=h).json()
            self.assertEqual(r["provider"], "deterministic_fallback")
            self.assertIn("DI Thin Margin Pouch (10.0%)", r["reply"])
            r = self.c.post("/api/assistant/artisan/chat", json={"message": "any pending enquiries?"}, headers=h).json()
            self.assertIn(f"#{enq_id}", r["reply"])
            self.assertIn("BELOW your cost", r["reply"])
            r = self.c.post("/api/assistant/artisan/chat", json={"message": "எந்த பொருளில் லாபம் குறைவு?", "language": "ta"}, headers=h).json()
            self.assertIn("குறைந்த லாப விகிதம்", r["reply"])
            self.assertIn("DI Thin Margin Pouch", r["reply"])

    def test_buyer_cannot_use_artisan_assistant(self):
        _, btok = _register(self.c, "buyer", organization_name="DI Other")
        r = self.c.post("/api/assistant/artisan/chat", json={"message": "hi"}, headers={"Authorization": f"Bearer {btok}"})
        self.assertEqual(r.status_code, 403)

    # ---------- Product images: primary first ----------
    def test_primary_image_is_listed_first(self):
        tok, hi_id, *_ = self._artisan_with_data()
        db = SessionLocal()
        try:
            db.add(ProductImage(product_id=hi_id, image_url="/uploads/demo/old.jpg", is_primary=False))
            db.add(ProductImage(product_id=hi_id, image_url="/uploads/catalog/new.webp", is_primary=True))
            db.commit()
        finally:
            db.close()
        prods = self.c.get("/api/artisan/products", headers={"Authorization": f"Bearer {tok}"}).json()
        mine = next(p for p in prods if p["id"] == hi_id)
        self.assertEqual(mine["images"][0]["image_url"], "/uploads/catalog/new.webp")
        self.assertEqual(len(mine["images"]), 2)  # the old image is kept, not deleted

    # ---------- QR codes follow PUBLIC_BASE_URL ----------
    def test_qr_sync_rerenders_existing_codes_for_new_domain(self):
        s = get_settings()
        db = SessionLocal()
        try:
            codes = [cp.passport_code for cp in db.query(CraftPassport).all()]
        finally:
            db.close()
        self.assertTrue(codes, "seed data should contain craft passports")
        seen = []
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(s, "PUBLIC_BASE_URL", "https://kalai.example"), patch.object(s, "LOCAL_UPLOAD_DIR", tmp), \
                patch.object(qr_service, "generate_qr_svg", side_effect=lambda url, stem: seen.append((url, stem)) or f"/uploads/qr/{stem}.svg"):
            db = SessionLocal()
            try:
                res = qr_service.sync_qr_codes(db, force=True)
                again = qr_service.sync_qr_codes(db)  # unchanged base URL -> skipped
            finally:
                db.close()
        self.assertFalse(res["skipped"])
        self.assertTrue(again["skipped"])
        urls = [u for u, _ in seen]
        for code in codes:
            self.assertIn(f"https://kalai.example/passport/{code}", urls)
        self.assertFalse(any("localhost" in u for u in urls))

    def test_production_requires_public_https_base_url(self):
        ok = dict(SECRET_KEY="x" * 64, ADMIN_BOOTSTRAP_PASSWORD="Unique-Admin-Pass-123!", DEMO_ACCOUNT_PASSWORD="Unique-Demo-Pass-456!")
        with self.assertRaises(RuntimeError):
            validate_production_settings(Settings(APP_ENV="production", PUBLIC_BASE_URL="http://localhost:5173", **ok))
        with self.assertRaises(RuntimeError):
            validate_production_settings(Settings(APP_ENV="production", PUBLIC_BASE_URL="http://kalai.example", **ok))
        validate_production_settings(Settings(APP_ENV="production", PUBLIC_BASE_URL="https://kalai.example", **ok))

    # ---------- Folk-art dataset import + public library ----------
    def test_dataset_import_validates_dedupes_and_is_idempotent(self):
        from scripts import import_folk_art_dataset as imp

        def jpg(color, size=(300, 200)):
            b = io.BytesIO()
            Image.new("RGB", size, color).save(b, "JPEG")
            return b.getvalue()

        def pattern():
            im = Image.new("RGB", (300, 200), "white")
            for x in range(0, 300, 20):
                for y in range(0, 200, 20):
                    if (x + y) // 20 % 2:
                        im.paste((120, 40, 20), (x, y, x + 20, y + 20))
            b = io.BytesIO()
            im.save(b, "JPEG")
            return b.getvalue()

        name = f"unit-test-{uuid.uuid4().hex[:6]}"
        s = get_settings()
        with tempfile.TemporaryDirectory() as tmp:
            zp = Path(tmp) / "ds.zip"
            with zipfile.ZipFile(zp, "w") as z:
                rows = io.StringIO()
                w = csv.writer(rows)
                w.writerows([["image", "width", "height", "class"], ["w1.jpg", 300, 200, "warli"], ["w2.jpg", 300, 200, "warli"]])
                z.writestr("classes.csv", rows.getvalue())
                z.writestr("warli painting/w1.jpg", pattern())
                z.writestr("warli painting/w2.jpg", pattern())       # same picture -> duplicate
                z.writestr("warli painting/extra.jpg", jpg((10, 90, 30)))  # not in CSV -> kept, flagged
                z.writestr("warli painting/broken.jpg", b"not an image")   # corrupt -> rejected
            with patch.object(imp, "DATASET_NAME", name), patch.object(s, "LOCAL_UPLOAD_DIR", str(Path(tmp) / "up")):
                imp.main([str(zp)])
                imp.main([str(zp)])  # second run must not add anything
                db = SessionLocal()
                try:
                    rows = db.query(FolkArtImage).filter(FolkArtImage.dataset_name == name).all()
                    files = {r.source_filename for r in rows}
                    self.assertEqual(files, {"w1.jpg", "extra.jpg"})
                    self.assertFalse(next(r for r in rows if r.source_filename == "extra.jpg").in_manifest)
                    self.assertTrue(all((Path(tmp) / "up" / r.image_url.replace("/uploads/", "")).exists() for r in rows))
                    for r in rows:
                        db.delete(r)
                    db.commit()
                finally:
                    db.close()

    def test_craft_library_api(self):
        key = f"ut{uuid.uuid4().hex[:6]}"
        db = SessionLocal()
        try:
            for i in range(3):
                db.add(FolkArtImage(dataset_name="unit-test-api", source_filename=f"{key}-{i}.jpg", style_key=key, style_name="UT Style",
                                    region="Test Region", image_url=f"/uploads/x/{i}.webp", thumb_url=f"/uploads/x/t{i}.webp", width=10, height=10))
            db.commit()
            styles = self.c.get("/api/craft-library/folk-art/styles").json()
            mine = next(s for s in styles["styles"] if s["key"] == key)
            self.assertEqual(mine["count"], 3)
            page = self.c.get(f"/api/craft-library/folk-art?style={key}&limit=2").json()
            self.assertEqual((page["total"], len(page["items"])), (3, 2))
            self.assertEqual(self.c.get("/api/craft-library/folk-art?style=no-such-style").status_code, 404)
        finally:
            db.query(FolkArtImage).filter(FolkArtImage.style_key == key).delete()
            db.commit()
            db.close()


if __name__ == "__main__":
    unittest.main()
