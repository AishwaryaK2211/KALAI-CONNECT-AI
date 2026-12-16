"""Coherent Part 16 Demonstration Seeder (clearly labelled is_demo=True).

Demo Personas:
- Lakshmi (Kanchipuram handloom & embroidery artisan)
- Meena (Madurai embroidery artisan)
- Revathi (Manamadurai terracotta artisan)
- Selvi & Kavitha (Co-operative craft makers for 1,000-bag collective split)
- Chennai Boutique (Buyer)
- Tamil Nadu Craft Collective (Cooperative)
- Platform Verification Officer (Admin)
"""

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import shutil
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.models import (
    ArtisanCapacity,
    ArtisanProfile,
    AuditLog,
    BulkRequirement,
    BuyerEnquiry,
    BuyerProfile,
    CommitmentRecord,
    CooperativeMember,
    CooperativeProfile,
    CraftPassport,
    DemandGroup,
    EarningsLedger,
    HeritagePublication,
    HeritageRecord,
    Notification,
    Order,
    OrderAllocation,
    OrderVersion,
    Product,
    ProductEvidence,
    ProductImage,
    ProductionMilestone,
    Quotation,
    User,
    VerificationRequest,
)
from app.services.pdf_service import generate_heritage_magazine_pdf
from app.services.qr_service import compute_tamper_hash, generate_qr_svg

settings = get_settings()

DEMO_ACCOUNTS = {
    "lakshmi": "lakshmi@demo.kalaiconnect.in",
    "meena": "meena@demo.kalaiconnect.in",
    "revathi": "revathi@demo.kalaiconnect.in",
    "buyer": "chennaiboutique@demo.kalaiconnect.in",
    "coop": "collective@demo.kalaiconnect.in",
    "admin": settings.ADMIN_BOOTSTRAP_EMAIL,
}


def _stage_demo_images() -> dict[str, str]:
    """Copy the 3 heritage artwork images into uploads/demo/ for seeded listings."""
    demo_dir = settings.upload_path / "demo"
    demo_dir.mkdir(parents=True, exist_ok=True)
    mapping = {}
    # Preferred source: backend/media_seed/demo (inside the backend Docker build context).
    seed_demo = Path(__file__).resolve().parents[1] / "media_seed" / "demo"
    for key, name in (("weaver", "weaver_loom.jpg"), ("collective", "collective_embroidery.jpg"), ("patron", "heritage_patron.jpg")):
        if (seed_demo / name).exists():
            shutil.copyfile(seed_demo / name, demo_dir / name)
            mapping[key] = f"/uploads/demo/{name}"
    if len(mapping) == 3:
        return mapping
    # Fallback: the original artwork files in the repository root (local development).
    root = Path(__file__).resolve().parents[2]
    for jpg in sorted(root.glob("*.jpg")):
        if jpg.name.startswith("FvsX"):
            dest = demo_dir / "weaver_loom.jpg"
            shutil.copyfile(jpg, dest)
            mapping["weaver"] = "/uploads/demo/weaver_loom.jpg"
        elif jpg.name.startswith("CttO"):
            dest = demo_dir / "collective_embroidery.jpg"
            shutil.copyfile(jpg, dest)
            mapping["collective"] = "/uploads/demo/collective_embroidery.jpg"
        elif jpg.name.startswith("aZ2L"):
            dest = demo_dir / "heritage_patron.jpg"
            shutil.copyfile(jpg, dest)
            mapping["patron"] = "/uploads/demo/heritage_patron.jpg"
    return mapping


def ensure_admin(db: Session) -> None:
    """Create the platform admin from ADMIN_BOOTSTRAP_* if no admin exists (used when demo data is disabled)."""
    if db.query(User).filter(User.role == "admin").first():
        return
    db.add(User(email=settings.ADMIN_BOOTSTRAP_EMAIL, password_hash=hash_password(settings.ADMIN_BOOTSTRAP_PASSWORD),
                full_name="Platform Verification Officer", role="admin", preferred_language="en", is_demo=False))
    db.commit()


def seed_demo_data(db: Session) -> None:
    if not settings.SEED_DEMO_DATA:
        ensure_admin(db)
        return
    if db.query(User).filter(User.email == DEMO_ACCOUNTS["lakshmi"]).first():
        return

    imgs = _stage_demo_images()
    demo_pw = hash_password(settings.DEMO_ACCOUNT_PASSWORD)
    admin_pw = hash_password(settings.ADMIN_BOOTSTRAP_PASSWORD)
    today = date.today()

    # 1. Admin Officer (never publicly registerable)
    admin_user = User(
        email=DEMO_ACCOUNTS["admin"],
        password_hash=admin_pw,
        full_name="Platform Verification Officer",
        role="admin",
        preferred_language="en",
        is_demo=True,
    )
    db.add(admin_user)

    # 2. Five Artisans
    artisan_specs = [
        {
            "email": DEMO_ACCOUNTS["lakshmi"],
            "name": "Lakshmi",
            "name_ta": "லட்சுமி",
            "village": "Kanchipuram",
            "district": "Kanchipuram",
            "craft": "Handloom & Embroidered Textiles",
            "skills": ["Handloom Weaving", "Cotton Embroidery", "Natural Dyeing"],
            "cap": 70,
            "exp": 18,
            "bio_en": "Third-generation Kanchipuram weaver & hand-embroidery craftsperson blending pit-loom cotton with botanical dyes.",
            "bio_ta": "மூன்றாம் தலைமுறை காஞ்சிபுரம் கைத்தறி மற்றும் பூத்தையல் கலைஞர்.",
            "avatar": imgs.get("weaver", ""),
        },
        {
            "email": DEMO_ACCOUNTS["meena"],
            "name": "Meena",
            "name_ta": "மீனா",
            "village": "Madurai",
            "district": "Madurai",
            "craft": "Hand Embroidery & Cotton Bags",
            "skills": ["Chain Stitch Embroidery", "Embroidered Bags", "Cotton Applique"],
            "cap": 65,
            "exp": 12,
            "bio_en": "Leads a rural women's embroidery circle crafting structured cotton totes with heritage Tamil motifs.",
            "bio_ta": "மதுரை கிராமப்புற பெண்கள் பூத்தையல் குழுவின் முன்னணி கலைஞர்.",
            "avatar": imgs.get("collective", ""),
        },
        {
            "email": DEMO_ACCOUNTS["revathi"],
            "name": "Revathi",
            "name_ta": "ரேவதி",
            "village": "Manamadurai",
            "district": "Sivaganga",
            "craft": "Terracotta Pottery",
            "skills": ["Wheel-Thrown Terracotta", "Natural Slip Painting", "Kiln Firing"],
            "cap": 55,
            "exp": 14,
            "bio_en": "Shapes river-clay water vessels and architectural terracotta lamps on a traditional wooden wheel.",
            "bio_ta": "மானாமதுரை பாரம்பரிய மண்பாண்டக் கலைஞர்.",
            "avatar": imgs.get("patron", ""),
        },
        {
            "email": "selvi@demo.kalaiconnect.in",
            "name": "Selvi",
            "name_ta": "செல்வி",
            "village": "Erode",
            "district": "Erode",
            "craft": "Embroidered Bags & Handloom",
            "skills": ["Embroidered Bags", "Natural Dye Cotton", "Loom Finishing"],
            "cap": 75,
            "exp": 11,
            "bio_en": "Specializes in heavy-gauge handloom canvas stitching and indigo motif borders.",
            "bio_ta": "ஈரோடு இயற்கை சாய கைத்தறி பை தயாரிப்புக் கலைஞர்.",
            "avatar": imgs.get("collective", ""),
        },
        {
            "email": "kavitha@demo.kalaiconnect.in",
            "name": "Kavitha",
            "name_ta": "கவிதா",
            "village": "Salem",
            "district": "Salem",
            "craft": "Embroidered Bags & Textiles",
            "skills": ["Embroidered Bags", "Kantha & Mirror Stitch", "Tailoring"],
            "cap": 60,
            "exp": 9,
            "bio_en": "Creates reinforced embroidered cotton totes with traditional kolams stitched in madder thread.",
            "bio_ta": "சேலம் கோல வடிவ பூத்தையல் கலைஞர்.",
            "avatar": imgs.get("weaver", ""),
        },
    ]

    artisans: list[ArtisanProfile] = []
    for idx, sp in enumerate(artisan_specs):
        u = User(
            email=sp["email"],
            password_hash=demo_pw,
            full_name=sp["name"],
            role="artisan",
            phone=f"+91-98400-1000{idx}",
            preferred_language="ta" if idx < 3 else "en",
            is_demo=True,
        )
        db.add(u)
        db.flush()
        prof = ArtisanProfile(
            user_id=u.id,
            display_name=sp["name"],
            display_name_ta=sp["name_ta"],
            village=sp["village"],
            district=sp["district"],
            state="Tamil Nadu",
            primary_craft=sp["craft"],
            craft_skills=sp["skills"],
            years_experience=sp["exp"],
            bio_en=sp["bio_en"],
            bio_ta=sp["bio_ta"],
            weekly_capacity_units=sp["cap"],
            declared_min_hourly_wage=160.0,
            on_time_completion_rate=0.92 if idx != 1 else 0.84,
            completed_orders_count=6 + idx,
            verification_status="verified",
            avatar_url=sp["avatar"],
            is_demo=True,
        )
        db.add(prof)
        db.flush()
        artisans.append(prof)

        # Weekly capacity calendar entries
        for wk in range(4):
            db.add(
                ArtisanCapacity(
                    artisan_id=prof.id,
                    week_start_date=today + timedelta(days=wk * 7),
                    craft_category=prof.primary_craft,
                    total_capacity_units=prof.weekly_capacity_units,
                    reserved_units=15 if wk == 0 else 0,
                    materials_ready=True,
                    updated_via="manual",
                )
            )

    lakshmi, meena, revathi, selvi, kavitha = artisans

    # 3. Buyer: Chennai Boutique
    buyer_user = User(
        email=DEMO_ACCOUNTS["buyer"],
        password_hash=demo_pw,
        full_name="Ananya · Chennai Boutique",
        role="buyer",
        phone="+91-98401-22000",
        preferred_language="en",
        is_demo=True,
    )
    db.add(buyer_user)
    db.flush()
    buyer = BuyerProfile(
        user_id=buyer_user.id,
        organization_name="Chennai Boutique",
        buyer_type="boutique",
        city="Chennai",
        state="Tamil Nadu",
        gst_verified=True,
        website_url="https://chennaiboutique.example.in",
        repeat_orders_count=3,
        bio="Curated South Indian handloom & sustainable craft boutique partnering directly with Tamil Nadu clusters.",
        is_demo=True,
    )
    db.add(buyer)

    # 4. Cooperative: Tamil Nadu Craft Collective
    coop_user = User(
        email=DEMO_ACCOUNTS["coop"],
        password_hash=demo_pw,
        full_name="Tamil Nadu Craft Collective",
        role="cooperative",
        phone="+91-98402-33000",
        preferred_language="ta",
        is_demo=True,
    )
    db.add(coop_user)
    db.flush()
    coop = CooperativeProfile(
        user_id=coop_user.id,
        name="Tamil Nadu Craft Collective",
        name_ta="தமிழ்நாடு கைவினைக் கூட்டமைப்பு",
        cluster_region="Kanchipuram · Madurai · Erode · Sivaganga",
        focus_crafts=["Handloom Textiles", "Embroidered Bags", "Terracotta Pottery"],
        registration_code="TN-COOP-2024-71",
        description="Coordinates multi-artisan capacity, collective bulk fulfillment, and heritage archiving across Tamil Nadu.",
        verification_status="verified",
        is_demo=True,
    )
    db.add(coop)
    db.flush()
    for art in artisans:
        db.add(CooperativeMember(cooperative_id=coop.id, artisan_id=art.id, status="active", role_in_coop="craft_partner"))

    # 5. Seeded Verification Request (already reviewed + 1 pending for Admin Queue demo)
    db.add(
        VerificationRequest(
            artisan_id=lakshmi.id,
            document_type="loom_photo",
            document_url=imgs.get("weaver", "/uploads/demo/weaver_loom.jpg"),
            notes="Kanchipuram pit-loom workshop verification",
            status="approved",
            reviewer_notes="Verified wooden shuttle loom and yarn preparation setup.",
            reviewed_at=datetime.now(timezone.utc),
        )
    )
    db.add(
        VerificationRequest(
            artisan_id=meena.id,
            document_type="coop_endorsement",
            document_url=imgs.get("collective", "/uploads/demo/collective_embroidery.jpg"),
            notes="Madurai women's embroidery collective endorsement letter",
            status="pending",
        )
    )

    # 6. Seeded Products + Evidence + Craft Passports + QR SVGs
    product_specs = [
        {
            "artisan": lakshmi,
            "title_en": "Kanchipuram Hand-Embroidered Organic Cotton Tote Bag",
            "title_ta": "காஞ்சிபுரம் கைத்தறி பூத்தையல் பருத்திப் பை",
            "desc_en": "Woven on a wooden pit loom in Kanchipuram and finished with hand-stitched terracotta & gold temple-border embroidery using natural vegetable dyes.",
            "desc_ta": "காஞ்சிபுரத்தில் மரத்தறியில் நெய்யப்பட்டு இயற்கை சாய நூல்களால் பூத்தையல் செய்யப்பட்ட பாரம்பரிய பருத்திப் பை.",
            "category": "Embroidered Bags",
            "tech": "Pit-Loom Cotton Weaving & Hand Embroidery",
            "materials": ["Unbleached Handloom Cotton", "Madder Root Thread", "Indigo Cotton Trim"],
            "mat_cost": 300.0,
            "lab_cost": 500.0,
            "oth_cost": 50.0,
            "price": 1200.0,
            "sample": True,
            "img": imgs.get("collective", ""),
            "observed": "Visible hand-stitched geometric motifs and woven selvedge border (AI visual observation; physical material uncertified).",
        },
        {
            "artisan": lakshmi,
            "title_en": "Kanchipuram Heritage Korvai Cotton-Silk Saree",
            "title_ta": "காஞ்சிபுரம் பாரம்பரிய கோர்வை பட்டு-பருத்தி சேலை",
            "desc_en": "Handwoven with traditional korvai border interlocking in warm ivory, antique gold zari accent, and burnt terracotta pallu.",
            "desc_ta": "பழமையான கோர்வை முறையில் நெய்யப்பட்ட கைத்தறி சேலை.",
            "category": "Handloom Sarees",
            "tech": "Three-Shuttle Korvai Pit-Loom Weaving",
            "materials": ["Combed Cotton", "Mulberry Silk Border", "Tested Zari"],
            "mat_cost": 1800.0,
            "lab_cost": 2600.0,
            "oth_cost": 250.0,
            "price": 6200.0,
            "sample": False,
            "img": imgs.get("weaver", ""),
            "observed": "Visible wooden shuttle handloom weaving process and natural yarn spools.",
        },
        {
            "artisan": revathi,
            "title_en": "Manamadurai River-Clay Terracotta Water Carafe Set",
            "title_ta": "மானாமதுரை ஆற்றுமண் குடிநீர் கூஜா தொகுப்பு",
            "desc_en": "Wheel-thrown mineral-rich Vaigai river clay carafe fired in a traditional wood kiln with hand-etched kolams.",
            "desc_ta": "வைகை ஆற்றுமண்ணில் சக்கரத்தில் வனையப்பட்டு சூளையில் சுடப்பட்ட கூஜா.",
            "category": "Terracotta Pottery",
            "tech": "Wheel-Thrown & Open-Kiln Fired Clay",
            "materials": ["Vaigai River Clay", "Natural Red Ochre Slip"],
            "mat_cost": 140.0,
            "lab_cost": 360.0,
            "oth_cost": 60.0,
            "price": 850.0,
            "sample": True,
            "img": imgs.get("patron", ""),
            "observed": "Warm earthy terracotta finish with hand-incised surface patterns.",
        },
        {
            "artisan": meena,
            "title_en": "Madurai Sungudi & Chain-Stitch Cotton Market Bag",
            "title_ta": "மதுரை சுங்குடி மற்றும் சங்கிலித் தையல் பருத்திப் பை",
            "desc_en": "Durable double-layered handloom cotton bag featuring Madurai chain-stitch florals and reinforced woven handles.",
            "desc_ta": "மதுரை பாரம்பரிய சங்கிலித் தையல் வேலைப்பாடு கொண்ட உறுதியான பருத்திப் பை.",
            "category": "Embroidered Bags",
            "tech": "Hand Chain-Stitch & Reinforced Loom Strap",
            "materials": ["Handloom Cotton Canvas", "Natural Dyed Cotton Thread"],
            "mat_cost": 280.0,
            "lab_cost": 480.0,
            "oth_cost": 40.0,
            "price": 1150.0,
            "sample": True,
            "img": imgs.get("collective", ""),
            "observed": "Dense chain-stitch embroidery pattern visible across central panel.",
        },
    ]

    seeded_products: list[Product] = []
    for idx, ps in enumerate(product_specs, start=1):
        p = Product(
            artisan_id=ps["artisan"].id,
            title_en=ps["title_en"],
            title_ta=ps["title_ta"],
            description_en=ps["desc_en"],
            description_ta=ps["desc_ta"],
            category=ps["category"],
            craft_technique=ps["tech"],
            materials_declared=ps["materials"],
            specifications={"origin": ps["artisan"].village, "handmade": "100% Artisan Crafted"},
            tags=[ps["category"].lower().replace(" ", "-"), "tamil-nadu-heritage"],
            keywords=[ps["category"], ps["artisan"].village, "Craft Passport"],
            material_cost=ps["mat_cost"],
            labour_cost=ps["lab_cost"],
            other_cost=ps["oth_cost"],
            estimated_hours=6.0,
            selling_price=ps["price"],
            suggested_min_price=round((ps["mat_cost"] + ps["lab_cost"] + ps["oth_cost"]) * 1.26, 2),
            suggested_max_price=round((ps["mat_cost"] + ps["lab_cost"] + ps["oth_cost"]) * 1.52, 2),
            min_order_qty=5 if ps["sample"] else 1,
            lead_time_days=10,
            is_sample_for_demand=ps["sample"],
            declared_summary={"materials": ps["materials"], "craft_technique": ps["tech"]},
            ai_observed_summary={"notes": [ps["observed"]]},
            artisan_approved=True,
            status="published",
            is_demo=True,
        )
        db.add(p)
        db.flush()
        seeded_products.append(p)

        if ps["img"]:
            db.add(ProductImage(product_id=p.id, image_url=ps["img"], caption=ps["title_en"], is_primary=True))

        db.add_all([
            ProductEvidence(
                product_id=p.id,
                claim_key="craft_technique",
                claim_statement=f"{ps['tech']} by {ps['artisan'].display_name} in {ps['artisan'].village}",
                evidence_status="HUMAN_VERIFIED" if ps["artisan"].id == lakshmi.id else "DOCUMENT_SUPPORTED",
                source_role="admin" if ps["artisan"].id == lakshmi.id else "cooperative",
                confidence_note="Workshop photo & cooperative cluster verification recorded.",
                verified_at=datetime.now(timezone.utc),
            ),
            ProductEvidence(
                product_id=p.id,
                claim_key="material_declaration",
                claim_statement=f"Declared materials: {', '.join(ps['materials'])}",
                evidence_status="DECLARED",
                source_role="artisan",
                confidence_note="Artisan declaration; lab fiber test not attached.",
            ),
            ProductEvidence(
                product_id=p.id,
                claim_key="visual_inspection",
                claim_statement=ps["observed"],
                evidence_status="AI_OBSERVED",
                source_role="gemini_vision",
                confidence_note="AI visual observation from uploaded photo; kept separate from verification.",
            ),
        ])

        pcode = f"KP-{p.id:04d}-{ps['artisan'].village[:3].upper()}"
        qr_svg = generate_qr_svg(f"{settings.PUBLIC_BASE_URL}/passport/{pcode}", pcode)
        thash = compute_tamper_hash({"code": pcode, "product_id": p.id, "artisan": ps["artisan"].display_name})
        db.add(
            CraftPassport(
                passport_code=pcode,
                product_id=p.id,
                artisan_id=ps["artisan"].id,
                public_story_en=ps["desc_en"],
                public_story_ta=ps["desc_ta"],
                process_timeline=[
                    {"step": 1, "stage": "Material Prep", "detail": ", ".join(ps["materials"])},
                    {"step": 2, "stage": "Traditional Crafting", "detail": ps["tech"]},
                    {"step": 3, "stage": "Artisan Inspection", "detail": f"Signed off in {ps['artisan'].village}"},
                ],
                tamper_hash=thash,
                qr_svg_path=qr_svg,
            )
        )

    # 7. Seeded Buyer Enquiry + Profit Guardian Below-Cost Demo + Demand Group
    bag_product = seeded_products[0]
    db.add(
        BuyerEnquiry(
            product_id=bag_product.id,
            buyer_id=buyer.id,
            artisan_id=lakshmi.id,
            requested_quantity=40,
            offered_unit_price=700.0,  # Intentionally below ₹850 cost to demonstrate Profit Guardian warning!
            target_deadline=today + timedelta(days=20),
            message_en="We love this embroidered cotton tote! Can you do 40 units at ₹700/bag?",
            message_ta="40 பூத்தையல் பைகள் ஒரு பை ₹700க்கு செய்ய முடியுமா?",
            status="pending",
            profit_assessment={
                "unit_production_cost": 885.0,
                "offered_unit_price": 700.0,
                "net_profit_per_unit": -185.0,
                "status": "BELOW_COST",
                "warning_flag": True,
                "explanation_en": "Below-cost warning: Offered ₹700/unit is ₹185 below your ₹850 cost + ₹35 platform fee.",
            },
        )
    )
    db.add(
        DemandGroup(
            product_id=bag_product.id,
            artisan_id=lakshmi.id,
            title="Potential Sample Demand: Embroidered Cotton Tote Bag",
            interested_buyers_count=4,
            total_requested_qty=185,
            average_target_price=1120.0,
            earliest_deadline=today + timedelta(days=25),
            is_confirmed_order=False,
            status="aggregating",
            ai_summary="4 boutiques expressed sample interest (185 total units). Clearly labelled as Potential Demand — not confirmed orders.",
        )
    )

    # 8. Seeded 1,000-Bag Bulk Requirement + 5-Artisan Collective Split (with 1 pending approval for Lakshmi!)
    bulk = BulkRequirement(
        buyer_id=buyer.id,
        cooperative_id=coop.id,
        title="1,000 Hand-Embroidered Cotton Heritage Bags (30 Days)",
        raw_prompt="Need 1,000 hand-embroidered natural-dyed cotton tote bags with terracotta border within 30 days for Chennai Boutique festive collection.",
        translated_summary_ta="• பொருள்: கைத்தறி பூத்தையல் பருத்திப் பைகள்\n• எண்ணிக்கை: 1,000 பைகள்\n• கால அவகாசம்: 30 நாட்களுக்குள்\n• நிறம்: இயற்கை சாயம் & டெரகோட்டா கரை",
        craft_category="Embroidered Bags",
        materials=["Handloom Cotton", "Natural Dye Thread"],
        customization_level="moderate",
        quantity=1000,
        budget_per_unit=1200.0,
        target_deadline=today + timedelta(days=30),
        delivery_location="Chennai",
        packaging_requirement="standard_eco",
        status="allocating",
        is_demo=True,
    )
    db.add(bulk)
    db.flush()

    split_plan = [
        (lakshmi, 250, "proposed", 0),
        (meena, 200, "accepted", 200),
        (selvi, 250, "accepted", 250),
        (kavitha, 150, "accepted", 150),
        (revathi, 150, "proposed", 0),
    ]
    for art, qty, dec, acc_qty in split_plan:
        db.add(
            OrderAllocation(
                bulk_requirement_id=bulk.id,
                artisan_id=art.id,
                proposed_quantity=qty,
                accepted_quantity=acc_qty,
                unit_payout=1100.0,
                assigned_deadline=today + timedelta(days=28),
                match_score=91.5,
                match_reasons=[f"Skill match: {art.primary_craft}", f"Open capacity: {art.weekly_capacity_units}/wk", f"Cluster: {art.district}"],
                promise_confidence_level="MEDIUM" if qty > 200 else "HIGH",
                promise_confidence_reason=f"Uses ~80% of 4-week open capacity for {art.display_name} with 2–4 buffer days.",
                artisan_decision=dec,
            )
        )

    # 9. Seeded Active Collective Order (for Production Tracker, Change Impact Analyzer, Delay Early Warning & Earnings)
    active_bulk = BulkRequirement(
        buyer_id=buyer.id,
        cooperative_id=coop.id,
        title="200 Natural-Dyed Cotton Stoles & Bags Batch",
        raw_prompt="200 natural-dyed embroidered cotton bags for flagship boutique launch.",
        translated_summary_ta="• 200 இயற்கை சாய பூத்தையல் பருத்திப் பைகள்",
        craft_category="Embroidered Bags",
        materials=["Cotton", "Natural Indigo"],
        customization_level="standard",
        quantity=200,
        budget_per_unit=1150.0,
        target_deadline=today + timedelta(days=22),
        delivery_location="Chennai",
        status="confirmed",
        is_demo=True,
    )
    db.add(active_bulk)
    db.flush()

    qt = Quotation(
        bulk_requirement_id=active_bulk.id,
        cooperative_id=coop.id,
        version=1,
        total_quantity=200,
        unit_price=1150.0,
        total_amount=230000.0,
        estimated_delivery_date=today + timedelta(days=22),
        promise_confidence_level="HIGH",
        promise_confidence_explanation="All 2 artisans confirmed capacity with 6 buffer days.",
        status="accepted",
    )
    db.add(qt)
    db.flush()

    order = Order(
        order_code="KLC-DEMO-0200",
        buyer_id=buyer.id,
        bulk_requirement_id=active_bulk.id,
        quotation_id=qt.id,
        cooperative_id=coop.id,
        title="200 Natural-Dyed Embroidered Cotton Bags",
        quantity=200,
        unit_price=1150.0,
        total_amount=230000.0,
        delivery_deadline=today + timedelta(days=22),
        color_spec="Natural Ivory & Indigo",
        customization_notes="Standard motif",
        current_version=1,
        promise_confidence_level="HIGH",
        status="in_production",
        is_demo=True,
    )
    db.add(order)
    db.flush()

    db.add(
        OrderVersion(
            order_id=order.id,
            version_number=1,
            quantity=200,
            unit_price=1150.0,
            total_amount=230000.0,
            delivery_deadline=order.delivery_deadline,
            change_summary="Initial confirmed collective order",
            buyer_approved=True,
            artisans_reconfirmed=True,
            created_by_user_id=buyer_user.id,
        )
    )

    alloc_lak = OrderAllocation(
        bulk_requirement_id=active_bulk.id,
        order_id=order.id,
        artisan_id=lakshmi.id,
        proposed_quantity=120,
        accepted_quantity=120,
        unit_payout=1050.0,
        assigned_deadline=today + timedelta(days=20),
        match_score=95.0,
        match_reasons=["Verified Kanchipuram loom + embroidery lead"],
        promise_confidence_level="HIGH",
        promise_confidence_reason="Healthy capacity buffer.",
        artisan_decision="accepted",
    )
    alloc_meena = OrderAllocation(
        bulk_requirement_id=active_bulk.id,
        order_id=order.id,
        artisan_id=meena.id,
        proposed_quantity=80,
        accepted_quantity=80,
        unit_payout=1050.0,
        assigned_deadline=today + timedelta(days=20),
        match_score=92.0,
        match_reasons=["Madurai embroidery specialist"],
        promise_confidence_level="MEDIUM",
        promise_confidence_reason="Tight 3-day buffer.",
        artisan_decision="accepted",
    )
    db.add_all([alloc_lak, alloc_meena])
    db.flush()

    # Milestones including 1 overdue milestone for Meena -> triggers Delay Early Warning!
    ms_stages = [
        (1, "order_confirmed", "Order Confirmed", today - timedelta(days=8), "completed", lakshmi.id),
        (2, "materials_prepared", "Materials Prepared", today - timedelta(days=5), "completed", lakshmi.id),
        (3, "production_started", "Production Started", today - timedelta(days=3), "completed", lakshmi.id),
        (4, "production_progress", "Mid-Production Check (Meena Batch)", today - timedelta(days=2), "in_progress", meena.id),
        (5, "quality_check", "Quality Check", today + timedelta(days=6), "pending", lakshmi.id),
        (6, "ready_for_dispatch", "Ready for Dispatch", today + timedelta(days=12), "pending", lakshmi.id),
        (7, "dispatched", "Dispatched", today + timedelta(days=16), "pending", lakshmi.id),
        (8, "delivered", "Delivered", today + timedelta(days=22), "pending", lakshmi.id),
    ]
    for s_ord, s_code, s_lbl, exp_d, st, art_id in ms_stages:
        db.add(
            ProductionMilestone(
                order_id=order.id,
                allocation_id=alloc_lak.id if art_id == lakshmi.id else alloc_meena.id,
                artisan_id=art_id,
                stage_order=s_ord,
                stage_code=s_code,
                stage_label=s_lbl,
                expected_date=exp_d,
                status=st,
                completed_at=datetime.now(timezone.utc) if st == "completed" else None,
            )
        )

    # Voice-Bound Commitment record for Lakshmi
    vbc_code = "VBC-DEMO2026"
    vbc_terms = {"quantity": 120, "unit_price": 1050.0, "total_value": 126000.0, "deadline": (today + timedelta(days=20)).isoformat()}
    db.add(
        CommitmentRecord(
            commitment_code=vbc_code,
            order_id=order.id,
            allocation_id=alloc_lak.id,
            artisan_id=lakshmi.id,
            user_id=lakshmi.user_id,
            language="ta",
            spoken_transcript="120 பருத்திப் பைகள் ஒரு பை ₹1,050 விலையில் 20 நாட்களில் முடித்துக் கொடுப்பேன்.",
            extracted_terms=vbc_terms,
            readback_text_en="I, Lakshmi, confirm commitment to craft 120 units at ₹1,050/unit for delivery within 20 days.",
            readback_text_ta="நான் லட்சுமி, 120 பருத்திப் பைகளை ₹1,050 விலையில் 20 நாட்களுக்குள் தயாரித்து வழங்க உறுதி அளிக்கிறேன்.",
            confirmation_method="otp_pin",
            confirmed=True,
            terms_version=1,
            record_hash=compute_tamper_hash(vbc_terms),
            confirmed_at=datetime.now(timezone.utc),
        )
    )

    # Transparent Earnings Ledger entries
    db.add_all([
        EarningsLedger(
            artisan_id=lakshmi.id,
            order_id=order.id,
            allocation_id=alloc_lak.id,
            description="200 Bags Collective — Lakshmi Share (120 units)",
            gross_order_value=126000.0,
            material_expense=36000.0,
            labour_value=60000.0,
            packaging_cost=3600.0,
            shipping_cost=2400.0,
            platform_fee=6300.0,
            net_earnings=119700.0,
            payment_status="confirmed",
        ),
        EarningsLedger(
            artisan_id=lakshmi.id,
            description="Previous Boutique Sample Order (25 Sarees)",
            gross_order_value=155000.0,
            material_expense=45000.0,
            labour_value=65000.0,
            packaging_cost=2500.0,
            shipping_cost=3000.0,
            platform_fee=7750.0,
            net_earnings=147250.0,
            payment_status="received",
        ),
    ])

    # 10. Living Heritage Archive Record + Tamil Unicode PDF Magazine for Lakshmi
    hr = HeritageRecord(
        artisan_id=lakshmi.id,
        title_en="Lakshmi of Kanchipuram: Three Generations at the Wooden Pit Loom",
        title_ta="காஞ்சிபுரம் லட்சுமி: மரத்தறியில் மூன்று தலைமுறைகளின் கலைப் பயணம்",
        craft_category="Kanchipuram Handloom & Embroidery",
        personal_journey="I learned to wind silk and cotton bobbins beside my grandmother at age nine in Kanchipuram. Every warp thread carries our family rhythm.",
        family_lineage="Three generations of Kanchipuram weavers preserving natural madder and indigo vat dyeing.",
        traditional_techniques="Three-shuttle korvai interlocking combined with hand-stitched cotton temple motifs using unbleached yarn.",
        tools_and_materials=["Wooden Pit Loom", "Teakwood Shuttle", "Madder Root", "Natural Indigo", "Handspun Cotton"],
        cultural_significance="Temple-border motifs symbolize prosperity, seasonal rains, and community storytelling across South India.",
        advice_for_youth="When young makers see fair costing and direct buyer respect, our looms will never fall silent.",
        craft_dna_recipe={"loom": "Wooden Pit Loom", "dye": "Madder & Indigo Vat", "stitch": "Temple-border hand embroidery"},
        source_classification="ORAL_TESTIMONY",
        visibility="public",
        public_sections=["personal_journey", "family_lineage", "traditional_techniques", "cultural_significance", "advice_for_youth"],
        artisan_approved=True,
        moderation_status="approved",
    )
    db.add(hr)
    db.flush()

    pub_code = "HMAG-001-KANCHI"
    pdf_url = generate_heritage_magazine_pdf(
        publication_code=pub_code,
        title=hr.title_en,
        title_ta=hr.title_ta,
        artisan_name=lakshmi.display_name,
        village=f"{lakshmi.village}, {lakshmi.district}",
        craft_category=hr.craft_category,
        personal_journey=hr.personal_journey or "",
        family_lineage=hr.family_lineage or "",
        traditional_techniques=hr.traditional_techniques or "",
        cultural_significance=hr.cultural_significance or "",
        advice_for_youth=hr.advice_for_youth or "",
        tools_and_materials=hr.tools_and_materials or [],
    )
    pub_qr = generate_qr_svg(f"{settings.PUBLIC_BASE_URL}/heritage/{pub_code}", pub_code)
    db.add(
        HeritagePublication(
            publication_code=pub_code,
            heritage_record_id=hr.id,
            cooperative_id=coop.id,
            title=hr.title_en,
            edition_label="Living Heritage Issue #1 · Kanchipuram",
            pdf_url=pdf_url,
            qr_svg_path=pub_qr,
            is_public=True,
        )
    )

    # Seeded Notifications
    db.add_all([
        Notification(
            user_id=lakshmi.user_id,
            title_en="New Collective Allocation: 250 Embroidered Bags",
            title_ta="புதிய கூட்டு ஆர்டர்: 250 பூத்தையல் பைகள்",
            body_en="Chennai Boutique needs 1,000 bags in 30 days. Your proposed share is 250 units @ ₹1,100. Tap to review.",
            body_ta="சென்னை பூட்டிக் 1,000 பைகள் கேட்டுள்ளது. உங்கள் பங்கு 250 யூனிட்கள் @ ₹1,100.",
            category="collaboration",
            link_path="/artisan/bulk",
        ),
        Notification(
            user_id=lakshmi.user_id,
            title_en="Profit Guardian Alert: ₹700 Offer Below Cost",
            title_ta="லாபக் காவலன் எச்சரிக்கை: ₹700 சலுகை செலவை விட குறைவு",
            body_en="A buyer offered ₹700/unit against your ₹850 production cost. Review suggested counter-price.",
            category="pricing",
            link_path="/artisan/enquiries",
        ),
    ])

    db.add(
        AuditLog(
            actor_role="system",
            action="demo_seed_completed",
            entity_type="system",
            entity_id="demo_v1",
            details={"note": "Seeded Part 16 demonstration personas and workflows (is_demo=True)."},
        )
    )
    db.commit()
