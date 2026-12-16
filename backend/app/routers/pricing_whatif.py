"""Fair Pricing v2, recorded market prices, and the What-If Simulator."""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.db.session import get_db
from app.models.models import AuditLog, Product, ArtisanProfile, User
from app.models.upgrade_models import MarketPriceObservation, PricingCalculation, WhatIfSimulation
from app.services.ai_run_log import log_ai_run
from app.services.gemini_service import gemini_adapter
from app.services.pricing_engine import PricingInputError, calculate_fair_price, parse_inputs
from app.services.whatif_engine import SimulationInputError, simulate

router = APIRouter(tags=["Fair Pricing & What-If"])


class _Explain(BaseModel):
    explanation: str
    key_points: list[str] = Field(default_factory=list)


def _ai_explain(kind: str, numbers: dict, language: str) -> tuple[Optional[dict], dict]:
    validated, tel = gemini_adapter.generate_validated(
        schema=_Explain,
        system_instruction=(
            f"You explain ALREADY COMPUTED {kind} results to an Indian artisan in simple, respectful language. "
            "Never change, round differently, or invent any number, buyer, market price or fact. "
            "Return JSON with keys: explanation (one short paragraph), key_points (max 4 short strings)."
        ),
        user_prompt=f"Language code for the answer: {language}\nComputed results: {numbers}",
    )
    return (validated.model_dump() if validated else None), tel


@router.post("/api/pricing/fair-price")
def fair_price(
    body: dict,
    current_user: User = Depends(require_roles("artisan", "cooperative", "admin")),
    db: Session = Depends(get_db),
):
    try:
        inp = parse_inputs(body)
    except PricingInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    obs = []
    if inp.category:
        obs = db.query(MarketPriceObservation).filter(MarketPriceObservation.category.ilike(inp.category)).all()
    result = calculate_fair_price(inp, obs).to_dict()
    if body.get("explain"):
        result["ai_explanation"], result["ai_telemetry"] = _ai_explain("pricing", result, body.get("language", "en"))
        log_ai_run(db, current_user, "pricing_agent", result["ai_telemetry"], output_summary={"status": result["status"]})
    product_id = body.get("product_id")
    if product_id:
        prod = db.query(Product).filter(Product.id == int(product_id)).first()
        art = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
        if not prod or (current_user.role != "admin" and (not art or prod.artisan_id != art.id)):
            raise HTTPException(status_code=404, detail="Product not found.")
    calc = PricingCalculation(user_id=current_user.id, product_id=product_id, inputs=body, result=result)
    db.add(calc)
    db.commit()
    result["calculation_id"] = calc.id
    result["artisan_has_final_pricing_authority"] = True
    return result


@router.get("/api/pricing/history")
def pricing_history(current_user: User = Depends(require_roles("artisan", "cooperative", "admin")), db: Session = Depends(get_db)):
    rows = (
        db.query(PricingCalculation).filter(PricingCalculation.user_id == current_user.id)
        .order_by(PricingCalculation.created_at.desc()).limit(20).all()
    )
    return [{"id": r.id, "product_id": r.product_id, "created_at": r.created_at.isoformat(), "result": r.result} for r in rows]


class MarketObservationIn(BaseModel):
    category: str = Field(min_length=2, max_length=100)
    material: Optional[str] = None
    technique: Optional[str] = None
    dimensions: Optional[str] = None
    quality_grade: Optional[str] = None
    unit_price: float = Field(gt=0)
    source_type: str = Field(pattern="^(quotation|field_observation|authorised_api|platform_sale)$")
    source_reference: str = Field(min_length=3, max_length=300)
    observed_on: date


@router.post("/api/market-prices", status_code=201)
def record_market_price(
    body: MarketObservationIn,
    current_user: User = Depends(require_roles("admin", "artisan")),
    db: Session = Depends(get_db),
):
    if body.observed_on > date.today():
        raise HTTPException(status_code=422, detail="observed_on cannot be in the future.")
    o = MarketPriceObservation(**body.model_dump(), recorded_by_user_id=current_user.id)
    db.add(o)
    db.add(AuditLog(actor_user_id=current_user.id, actor_role=current_user.role, action="market_price_recorded",
                    entity_type="market_price_observation", details=body.model_dump(mode="json")))
    db.commit()
    return {"id": o.id}


@router.get("/api/market-prices")
def list_market_prices(category: Optional[str] = None, current_user: User = Depends(require_roles("admin", "artisan", "cooperative")),
                       db: Session = Depends(get_db)):
    q = db.query(MarketPriceObservation)
    if category:
        q = q.filter(MarketPriceObservation.category.ilike(category))
    return [
        {"id": o.id, "category": o.category, "material": o.material, "technique": o.technique, "dimensions": o.dimensions,
         "quality_grade": o.quality_grade, "unit_price": o.unit_price, "source_type": o.source_type,
         "source_reference": o.source_reference, "observed_on": o.observed_on.isoformat()}
        for o in q.order_by(MarketPriceObservation.observed_on.desc()).limit(200).all()
    ]


@router.post("/api/whatif/simulate")
def whatif(
    body: dict,
    current_user: User = Depends(require_roles("artisan", "cooperative")),
    db: Session = Depends(get_db),
):
    try:
        result = simulate(body)
    except SimulationInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    if body.get("explain"):
        result["ai_explanation"], result["ai_telemetry"] = _ai_explain(
            "what-if order simulation", {"question": body.get("question"), **result}, body.get("language", "en"))
        log_ai_run(db, current_user, "whatif_simulator", result["ai_telemetry"], output_summary={"best": result["best_feasible_scenario"]})
    sim = WhatIfSimulation(user_id=current_user.id, question=body.get("question"), inputs=body,
                           scenarios=result["scenarios"], explanation=(result.get("ai_explanation") or {}).get("explanation"))
    db.add(sim)
    db.commit()
    result["simulation_id"] = sim.id
    return result
