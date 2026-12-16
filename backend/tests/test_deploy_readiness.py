"""Deployment readiness: tracked media restore, demo-password guard, optional ElevenLabs."""
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_deploy_readiness.db")

from PIL import Image

from app.core import config as config_mod
from app.db.session import Base, SessionLocal, engine
import app.db.base  # noqa: F401
from app.models.models import ArtisanProfile, Product, ProductImage, User
from app.models.upgrade_models import FolkArtImage
from app.services import media_seed


class MediaSeedRestoreTests(unittest.TestCase):
    def setUp(self):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.tmp = Path(tempfile.mkdtemp())
        self.seed, self.uploads = self.tmp / "seed", self.tmp / "uploads"
        (self.seed / "folk_art" / "warli").mkdir(parents=True)
        (self.seed / "catalog").mkdir(parents=True)
        Image.new("RGB", (800, 600), (200, 120, 60)).save(self.seed / "folk_art" / "warli" / "a.webp", "WEBP")
        Image.new("RGB", (640, 640), (90, 140, 60)).save(self.seed / "catalog" / "product-x.webp", "WEBP")
        (self.seed / "folk_art_manifest.json").write_text(json.dumps([{
            "dataset_name": "DS", "source_filename": "a.jpg", "style_key": "warli", "style_name": "Warli",
            "region": "Maharashtra", "image_url": "/uploads/dataset/folk-art/warli/a.webp",
            "thumb_url": "/uploads/dataset/folk-art/warli/thumbs/a.webp", "seed_file": "folk_art/warli/a.webp",
            "width": 800, "height": 600, "original_width": 1600, "original_height": 1200, "original_format": "JPEG",
            "in_manifest": True, "perceptual_hash": "ff", "dataset_license": "MIT", "source_note": "note"}]))
        (self.seed / "catalog_manifest.json").write_text(json.dumps([
            {"product_title": "Demo Bag", "image_url": "/uploads/catalog/product-x.webp", "seed_file": "catalog/product-x.webp", "caption": "c"},
            {"product_title": "Own Photo Bag", "image_url": "/uploads/catalog/product-x.webp", "seed_file": "catalog/product-x.webp", "caption": "c"},
        ]))
        db = SessionLocal()
        u = User(email="a@x.in", password_hash="x", full_name="A", role="artisan")
        db.add(u); db.flush()
        art = ArtisanProfile(user_id=u.id, display_name="A", village="V", district="D", primary_craft="Embroidery")
        db.add(art); db.flush()
        for title, url in (("Demo Bag", "/uploads/demo/weaver_loom.jpg"), ("Own Photo Bag", "/uploads/products/mine.jpg")):
            p = Product(artisan_id=art.id, title_en=title, description_en="d", category="Bags", craft_technique="Embroidery",
                        material_cost=50, labour_cost=30, other_cost=0, selling_price=100, status="published")
            db.add(p); db.flush()
            db.add(ProductImage(product_id=p.id, image_url=url, is_primary=True))
        db.commit(); db.close()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_restore_is_complete_idempotent_and_respects_artisan_photos(self):
        with mock.patch.object(media_seed, "SEED_DIR", self.seed):
            db = SessionLocal()
            first = media_seed.sync_media_seed(db, self.uploads)
            second = media_seed.sync_media_seed(db, self.uploads)
            self.assertEqual(first["folk_rows_added"], 1)
            self.assertEqual(first["thumbs_made"], 1)
            self.assertEqual(first["catalog_attached"], 1)
            self.assertEqual(second, {"files_copied": 0, "thumbs_made": 0, "folk_rows_added": 0, "catalog_attached": 0})
            self.assertTrue((self.uploads / "dataset/folk-art/warli/thumbs/a.webp").exists())
            self.assertEqual(db.query(FolkArtImage).count(), 1)
            demo = db.query(Product).filter_by(title_en="Demo Bag").one()
            imgs = {i.image_url: i.is_primary for i in db.query(ProductImage).filter_by(product_id=demo.id)}
            self.assertEqual(imgs, {"/uploads/demo/weaver_loom.jpg": False, "/uploads/catalog/product-x.webp": True})
            own = db.query(Product).filter_by(title_en="Own Photo Bag").one()
            self.assertEqual([i.image_url for i in db.query(ProductImage).filter_by(product_id=own.id)], ["/uploads/products/mine.jpg"])
            db.close()

    def test_existing_upload_files_are_never_overwritten(self):
        dest = self.uploads / "dataset/folk-art/warli/a.webp"
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b"keep-me")
        with mock.patch.object(media_seed, "SEED_DIR", self.seed):
            db = SessionLocal()
            media_seed.sync_media_seed(db, self.uploads)
            db.close()
        self.assertEqual(dest.read_bytes(), b"keep-me")


class DemoArtworkTests(unittest.TestCase):
    def test_demo_artwork_ships_inside_backend_and_is_restored(self):
        real = Path(media_seed.__file__).resolve().parents[2] / "media_seed" / "demo"
        names = {"weaver_loom.jpg", "collective_embroidery.jpg", "heritage_patron.jpg"}
        self.assertEqual({p.name for p in real.glob("*.jpg")}, names)
        tmp = Path(tempfile.mkdtemp())
        try:
            seed = tmp / "seed"
            shutil.copytree(real, seed / "demo")
            with mock.patch.object(media_seed, "SEED_DIR", seed):
                db = SessionLocal()
                stats = media_seed.sync_media_seed(db, tmp / "uploads")
                db.close()
            self.assertEqual(stats["files_copied"], 3)
            self.assertEqual({p.name for p in (tmp / "uploads" / "demo").iterdir()}, names)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class ProductionGuardTests(unittest.TestCase):
    def _prod(self, **kw):
        base = dict(APP_ENV="production", PUBLIC_BASE_URL="https://kalai.example.org",
                    SECRET_KEY="x" * 64, ADMIN_BOOTSTRAP_PASSWORD="A-private-Passw0rd!", DEMO_ACCOUNT_PASSWORD="Another-Priv4te!")
        base.update(kw)
        return config_mod.Settings(_env_file=None, **base)

    def test_demo_accounts_with_published_password_block_production(self):
        with self.assertRaises(RuntimeError):
            config_mod.validate_production_settings(self._prod(DEMO_ACCOUNT_PASSWORD="KalaiDemo2026!"))
        config_mod.validate_production_settings(self._prod(SEED_DEMO_DATA=False, DEMO_ACCOUNT_PASSWORD="KalaiDemo2026!"))
        config_mod.validate_production_settings(self._prod())

    def test_published_admin_password_blocks_production(self):
        with self.assertRaises(RuntimeError):
            config_mod.validate_production_settings(self._prod(ADMIN_BOOTSTRAP_PASSWORD="KalaiAdmin!2026#Secure"))


class OptionalVoiceTests(unittest.TestCase):
    def test_elevenlabs_disabled_means_browser_fallback_without_network(self):
        from app.services import speech_service
        s = config_mod.Settings(_env_file=None, TTS_ENABLED=False, TTS_API_KEY="dummy")
        with mock.patch.object(speech_service, "get_settings", return_value=s), \
             mock.patch.object(speech_service.httpx, "Client", side_effect=AssertionError("network used")):
            audio, tel = speech_service.synthesize_speech("vanakkam")
        self.assertIsNone(audio)
        self.assertEqual(tel["status"], "disabled")


if __name__ == "__main__":
    unittest.main()
