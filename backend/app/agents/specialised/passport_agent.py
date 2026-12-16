"""Agent 3: PassportAgent — Generates and manages digital Craft Passports & QR provenance records."""

from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.agents.contracts import AgentRequest, AgentResponse
from app.core.config import get_settings
from app.models.models import ArtisanProfile, CraftPassport, Product, ProductEvidence, User
from app.services.qr_service import compute_tamper_hash, generate_qr_svg


class PassportAgent(BaseAgent):
    name = "passport_agent"
    description = "Generates unique Craft Passport IDs, QR SVG codes via qr_service, and claim-level evidence structures without fake certifications."
    allowed_roles = ("artisan", "cooperative", "admin", "buyer")

    def _run(self, db: Session, user: User, request: AgentRequest) -> AgentResponse:
        inp = request.structured_input
        product_id = inp.get("product_id")
        passport_code = inp.get("passport_code")
        settings = get_settings()

        # Public lookup mode if passport_code supplied
        if passport_code and not product_id:
            pp = db.query(CraftPassport).filter(CraftPassport.passport_code == passport_code, CraftPassport.is_public.is_(True)).first()
            if not pp:
                return AgentResponse(
                    request_id=request.request_id,
                    agent_name=self.name,
                    execution_status="failed",
                    errors=[f"Public Craft Passport '{passport_code}' not found."],
                )
            ev_rows = db.query(ProductEvidence).filter(ProductEvidence.product_id == pp.product_id).all()
            return AgentResponse(
                request_id=request.request_id,
                agent_name=self.name,
                execution_status="success",
                structured_output={
                    "passport_code": pp.passport_code,
                    "qr_svg_path": pp.qr_svg_path,
                    "tamper_hash": pp.tamper_hash,
                    "process_timeline": pp.process_timeline,
                    "evidence_count": len(ev_rows),
                },
            )

        # Product-linked passport generation or preview
        if product_id:
            product = db.query(Product).filter(Product.id == int(product_id)).first()
            if not product:
                return AgentResponse(
                    request_id=request.request_id,
                    agent_name=self.name,
                    execution_status="failed",
                    errors=[f"Product #{product_id} not found."],
                )
            artisan = db.query(ArtisanProfile).filter(ArtisanProfile.id == product.artisan_id).first()
            if user.role == "artisan" and artisan and artisan.user_id != user.id:
                return AgentResponse(
                    request_id=request.request_id,
                    agent_name=self.name,
                    execution_status="permission_denied",
                    errors=["You may only generate a Craft Passport for your own product."],
                )

            existing = db.query(CraftPassport).filter(CraftPassport.product_id == product.id).first()
            if existing:
                ev_rows = db.query(ProductEvidence).filter(ProductEvidence.product_id == product.id).all()
                return AgentResponse(
                    request_id=request.request_id,
                    agent_name=self.name,
                    execution_status="success",
                    structured_output={
                        "passport_code": existing.passport_code,
                        "qr_svg_path": existing.qr_svg_path,
                        "public_url": f"{settings.PUBLIC_BASE_URL}/passport/{existing.passport_code}",
                        "tamper_hash": existing.tamper_hash,
                        "verification_status": artisan.verification_status if artisan else "pending",
                        "evidence_items": [{"claim": e.claim_statement, "status": e.evidence_status} for e in ev_rows],
                    },
                )

            pcode = f"KP-{product.id:04d}-{(artisan.village[:3].upper() if artisan else 'IND')}"
            public_url = f"{settings.PUBLIC_BASE_URL}/passport/{pcode}"
            qr_path = generate_qr_svg(public_url, pcode)
            thash = compute_tamper_hash({
                "passport_code": pcode,
                "product_id": product.id,
                "artisan_id": product.artisan_id,
                "craft_technique": product.craft_technique,
                "materials": product.materials_declared,
            })
            pp = CraftPassport(
                passport_code=pcode,
                product_id=product.id,
                artisan_id=product.artisan_id,
                public_story_en=product.description_en,
                public_story_ta=product.description_ta,
                process_timeline=[
                    {"step": 1, "stage": "Raw Material Prep", "detail": ", ".join(product.materials_declared or ["Natural raw materials"])},
                    {"step": 2, "stage": "Traditional Craftsmanship", "detail": product.craft_technique},
                    {"step": 3, "stage": "Artisan Inspection", "detail": f"Reviewed in {artisan.village if artisan else 'Workshop'}"},
                ],
                tamper_hash=thash,
                qr_svg_path=qr_path,
            )
            db.add(pp)
            db.commit()
            return AgentResponse(
                request_id=request.request_id,
                agent_name=self.name,
                execution_status="success",
                structured_output={
                    "passport_code": pcode,
                    "qr_svg_path": qr_path,
                    "public_url": public_url,
                    "tamper_hash": thash,
                    "verification_status": artisan.verification_status if artisan else "pending",
                },
            )

        # Draft preview mode (before product DB commit)
        craft = inp.get("craft_technique", "Handcrafted Heritage")
        materials = inp.get("materials_declared") or []
        return AgentResponse(
            request_id=request.request_id,
            agent_name=self.name,
            execution_status="success",
            structured_output={
                "preview_ready": True,
                "claims_to_record": [
                    {"claim_key": "craft_technique", "claim_statement": f"Crafted via {craft}", "evidence_status": "DECLARED"},
                    *[{"claim_key": f"material_{m.lower().replace(' ', '_')}", "claim_statement": f"Material declared: {m}", "evidence_status": "DECLARED"} for m in materials],
                ],
                "note": "Passport QR is minted automatically once the artisan approves & saves the product.",
            },
            human_approval_required=True,
        )
