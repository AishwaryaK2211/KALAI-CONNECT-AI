"""KALAI Fair Pricing Engine v2 — deterministic, transparent, artisan-controlled.

Root causes fixed versus the earlier Profit Guardian price band:
  * the "minimum" price already carried a hidden 20 % margin and was then grossed up
    for the platform fee, so it was never the real sustainable floor;
  * labour was a single lump sum (no hours x rate) and material cost could not be
    entered per unit vs per batch, so batch costs were silently treated as unit costs;
  * the UI pre-filled placeholder costs that were saved as if the artisan entered them.

Formulas (per unit):
  Material Cost   = sum(quantity x unit cost) x (1 + wastage %)
  Labour Cost     = labour hours x labour rate
  Production Cost = Material + Labour + Other Expenses (packaging, energy, transport) + Overhead
  Profit          = Selling Price - Production Cost
  Margin %        = Profit / Selling Price x 100

No market price is ever invented: comparisons use only recorded observations.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from statistics import median
from typing import Any, Iterable, Optional


class PricingInputError(ValueError):
    pass


@dataclass
class MaterialLine:
    name: str
    quantity: float
    unit_cost: float
    unit: str = "unit"

    @property
    def cost(self) -> float:
        return round(self.quantity * self.unit_cost, 2)


@dataclass
class PricingInputs:
    materials: list[MaterialLine]
    labour_hours: float
    labour_rate: float
    wastage_pct: float = 0.0
    packaging_cost: float = 0.0
    energy_cost: float = 0.0
    transport_cost: float = 0.0
    overhead_cost: float = 0.0
    batch_quantity: int = 1  # material/labour/other figures are for this many units
    platform_fee_pct: float = 0.0
    target_margin_pct: float = 15.0  # artisan-chosen, shown openly
    proposed_price: Optional[float] = None
    category: str = ""
    material_keyword: str = ""
    technique: str = ""
    dimensions: str = ""
    quality_grade: str = ""


@dataclass
class PricingResult:
    batch_quantity: int
    material_lines: list[dict]
    material_cost_before_wastage: float
    wastage_cost: float
    material_cost: float
    labour_cost: float
    other_expenses: dict
    overhead_cost: float
    production_cost_per_unit: float
    minimum_sustainable_price: float
    target_margin_pct: float
    suggested_range: dict
    market_comparison: dict
    proposed_price: Optional[float]
    profit_per_unit: Optional[float]
    margin_pct: Optional[float]
    status: str
    warnings: list[str] = field(default_factory=list)
    explanation: list[str] = field(default_factory=list)
    data_sources: list[str] = field(default_factory=list)
    calculated_on: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _non_negative(name: str, value: Any) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise PricingInputError(f"{name} must be a number.")
    if v < 0:
        raise PricingInputError(f"{name} cannot be negative.")
    return v


def parse_inputs(raw: dict) -> PricingInputs:
    mats_raw = raw.get("materials") or []
    if not isinstance(mats_raw, list) or not mats_raw:
        raise PricingInputError("Add at least one material with quantity and unit cost.")
    materials = []
    for i, m in enumerate(mats_raw, 1):
        materials.append(
            MaterialLine(
                name=str(m.get("name") or f"Material {i}")[:80],
                quantity=_non_negative(f"materials[{i}].quantity", m.get("quantity")),
                unit_cost=_non_negative(f"materials[{i}].unit_cost", m.get("unit_cost")),
                unit=str(m.get("unit") or "unit")[:16],
            )
        )
    hours = _non_negative("labour_hours", raw.get("labour_hours"))
    rate = _non_negative("labour_rate", raw.get("labour_rate"))
    if hours == 0 or rate == 0:
        raise PricingInputError("Enter your real labour hours and hourly labour rate (both above zero).")
    wastage = _non_negative("wastage_pct", raw.get("wastage_pct", 0))
    if wastage > 100:
        raise PricingInputError("wastage_pct must be between 0 and 100.")
    batch = int(raw.get("batch_quantity") or 1)
    if batch < 1:
        raise PricingInputError("batch_quantity must be at least 1.")
    fee = _non_negative("platform_fee_pct", raw.get("platform_fee_pct", 0))
    if fee >= 50:
        raise PricingInputError("platform_fee_pct must be below 50.")
    margin = _non_negative("target_margin_pct", raw.get("target_margin_pct", 15))
    if margin >= 90:
        raise PricingInputError("target_margin_pct must be below 90.")
    proposed = raw.get("proposed_price")
    return PricingInputs(
        materials=materials,
        labour_hours=hours,
        labour_rate=rate,
        wastage_pct=wastage,
        packaging_cost=_non_negative("packaging_cost", raw.get("packaging_cost", 0)),
        energy_cost=_non_negative("energy_cost", raw.get("energy_cost", 0)),
        transport_cost=_non_negative("transport_cost", raw.get("transport_cost", 0)),
        overhead_cost=_non_negative("overhead_cost", raw.get("overhead_cost", 0)),
        batch_quantity=batch,
        platform_fee_pct=fee,
        target_margin_pct=margin,
        proposed_price=None if proposed in (None, "") else _non_negative("proposed_price", proposed),
        category=str(raw.get("category") or ""),
        material_keyword=str(raw.get("material_keyword") or ""),
        technique=str(raw.get("technique") or ""),
        dimensions=str(raw.get("dimensions") or ""),
        quality_grade=str(raw.get("quality_grade") or ""),
    )


def compare_market(observations: Iterable[Any], inp: PricingInputs, max_age_days: int = 365) -> dict:
    """Match recorded observations by category (+ material/technique/quality when given)."""
    cutoff = date.today() - timedelta(days=max_age_days)
    cat = inp.category.strip().lower()
    if not cat:
        return {"available": False, "reason": "No product category given, so no market comparison was made."}
    matched = []
    for o in observations:
        if (o.category or "").lower() != cat or o.observed_on < cutoff:
            continue
        if inp.material_keyword and o.material and inp.material_keyword.lower() not in o.material.lower():
            continue
        if inp.technique and o.technique and inp.technique.lower() not in o.technique.lower():
            continue
        if inp.quality_grade and o.quality_grade and inp.quality_grade.lower() != o.quality_grade.lower():
            continue
        matched.append(o)
    if not matched:
        return {
            "available": False,
            "reason": "No comparable market data recorded for this category in the last 12 months.",
        }
    prices = sorted(o.unit_price for o in matched)
    return {
        "available": True,
        "count": len(prices),
        "low": round(prices[0], 2),
        "median": round(median(prices), 2),
        "high": round(prices[-1], 2),
        "latest_observed_on": max(o.observed_on for o in matched).isoformat(),
        "sources": [
            {"source_type": o.source_type, "reference": o.source_reference, "observed_on": o.observed_on.isoformat(), "unit_price": o.unit_price}
            for o in matched[:10]
        ],
    }


def calculate_fair_price(inp: PricingInputs, observations: Iterable[Any] = ()) -> PricingResult:
    n = inp.batch_quantity
    lines = [{"name": m.name, "quantity": m.quantity, "unit": m.unit, "unit_cost": m.unit_cost, "cost": m.cost} for m in inp.materials]
    mat_before = round(sum(m.cost for m in inp.materials), 2)
    wastage_cost = round(mat_before * inp.wastage_pct / 100.0, 2)
    material_total = mat_before + wastage_cost
    labour_total = inp.labour_hours * inp.labour_rate
    other_total = inp.packaging_cost + inp.energy_cost + inp.transport_cost

    material = round(material_total / n, 2)
    labour = round(labour_total / n, 2)
    other = {
        "packaging": round(inp.packaging_cost / n, 2),
        "energy": round(inp.energy_cost / n, 2),
        "transport": round(inp.transport_cost / n, 2),
    }
    overhead = round(inp.overhead_cost / n, 2)
    production = round(material_total / n + labour_total / n + other_total / n + inp.overhead_cost / n, 2)

    fee = inp.platform_fee_pct / 100.0
    # Sustainable floor: covers every cost incl. labour paid at the artisan's own rate (+ platform fee if any).
    min_sustainable = round(production / (1.0 - fee), 2)
    target = round(production / (1.0 - fee - inp.target_margin_pct / 100.0), 2)

    market = compare_market(observations, inp)
    warnings: list[str] = []
    explanation = [
        f"Material: ₹{material_total:.2f} for {n} unit(s) incl. {inp.wastage_pct:g}% wastage → ₹{material:.2f}/unit.",
        f"Labour: {inp.labour_hours:g} h × ₹{inp.labour_rate:g}/h = ₹{labour_total:.2f} → ₹{labour:.2f}/unit.",
        f"Packaging + energy + transport + overhead → ₹{(other_total + inp.overhead_cost) / n:.2f}/unit.",
        f"Production cost ₹{production:.2f}/unit. Below ₹{min_sustainable:.2f} you would lose money or underpay your own labour.",
    ]
    sources = ["Artisan-entered cost inputs"]

    low, high = min_sustainable, max(min_sustainable, target)
    if market["available"]:
        sources.append(f"{market['count']} recorded market observation(s), latest {market['latest_observed_on']}")
        # Stay inside the comparable market band where it is sustainable; never go below the floor.
        high = max(min_sustainable, min(target, market["high"])) if market["high"] >= min_sustainable else min_sustainable
        low = min_sustainable
        if market["high"] < min_sustainable:
            warnings.append(
                f"Comparable market prices (up to ₹{market['high']:.0f}) are below your sustainable cost. "
                "Consider reducing cost, a premium positioning, or a different buyer segment — do not sell below cost."
            )
        explanation.append(f"Comparable recorded market range: ₹{market['low']:.0f}–₹{market['high']:.0f} (median ₹{market['median']:.0f}).")
    else:
        explanation.append(market["reason"] + f" Suggested upper bound uses your own {inp.target_margin_pct:g}% target margin.")

    profit = margin = None
    status = "NO_PRICE_PROPOSED"
    if inp.proposed_price is not None:
        p = inp.proposed_price
        net = p * (1.0 - fee)
        profit = round(net - production, 2)
        margin = round(profit / p * 100.0, 2) if p > 0 else None
        if profit < 0:
            status = "BELOW_COST"
            warnings.append(f"₹{p:.2f} is below your production cost — you lose ₹{abs(profit):.2f} per unit.")
        elif market["available"] and p > market["high"] * 1.25:
            status = "ABOVE_MARKET"
            warnings.append(f"₹{p:.2f} is well above recorded comparable prices (max ₹{market['high']:.0f}); buyers may resist.")
        elif margin is not None and margin < 5:
            status = "THIN_MARGIN"
        else:
            status = "SUSTAINABLE"

    return PricingResult(
        batch_quantity=n,
        material_lines=lines,
        material_cost_before_wastage=mat_before,
        wastage_cost=wastage_cost,
        material_cost=material,
        labour_cost=labour,
        other_expenses=other,
        overhead_cost=overhead,
        production_cost_per_unit=production,
        minimum_sustainable_price=min_sustainable,
        target_margin_pct=inp.target_margin_pct,
        suggested_range={"low": round(low, 2), "high": round(high, 2)},
        market_comparison=market,
        proposed_price=inp.proposed_price,
        profit_per_unit=profit,
        margin_pct=margin,
        status=status,
        warnings=warnings,
        explanation=explanation,
        data_sources=sources,
        calculated_on=date.today().isoformat(),
    )
