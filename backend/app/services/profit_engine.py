"""Deterministic Profit Guardian 2.0 calculation engine.

Financial calculations are strictly deterministic; AI may explain them,
but never invent or alter numbers.
"""

from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class ProfitAssessment:
    unit_material_cost: float
    unit_labour_cost: float
    unit_other_cost: float
    unit_packaging_cost: float
    unit_shipping_cost: float
    platform_fee_per_unit: float
    unit_production_cost: float
    total_cost: float
    offered_unit_price: float
    quantity: int
    total_revenue: float
    net_profit_per_unit: float
    total_net_profit: float
    profit_margin_pct: float
    break_even_selling_price: float
    break_even_quantity: Optional[int]
    effective_hourly_earning: float
    declared_min_hourly_wage: float
    suggested_min_price: float
    suggested_max_price: float
    status: str  # PROFITABLE | MARGINAL | BELOW_COST | BELOW_MIN_WAGE
    warning_flag: bool
    explanation_en: str
    explanation_ta: str

    def to_dict(self) -> dict:
        return asdict(self)


def calculate_profit_guardian(
    *,
    material_cost: float,
    labour_cost: float,
    other_cost: float = 0.0,
    packaging_cost: float = 0.0,
    shipping_cost: float = 0.0,
    platform_fee_pct: float = 0.05,
    offered_price: Optional[float] = None,
    quantity: int = 1,
    estimated_hours: float = 5.0,
    declared_min_hourly_wage: float = 150.0,
    target_margin_pct: float = 15.0,
) -> ProfitAssessment:
    qty = max(1, int(quantity))
    hours = max(0.5, float(estimated_hours))
    mat = max(0.0, float(material_cost))
    lab = max(0.0, float(labour_cost))
    oth = max(0.0, float(other_cost))
    pkg = max(0.0, float(packaging_cost))
    shp = max(0.0, float(shipping_cost))

    direct_unit_cost = round(mat + lab + oth + pkg + shp, 2)
    # Fixed (master upgrade): the minimum is the real sustainable floor (all costs incl. the
    # artisan's own labour + platform fee). The previous band stacked a hidden 20-45% margin on
    # top of that, which inflated every suggested price. The upper bound is now a transparent
    # target margin on selling price (default 15%), and the artisan keeps final authority.
    fee_factor = max(0.0, min(0.25, float(platform_fee_pct)))
    margin_factor = max(0.0, min(0.6, float(target_margin_pct) / 100.0))
    break_even_selling_price = round(direct_unit_cost / (1.0 - fee_factor), 2)
    suggested_min_price = break_even_selling_price
    suggested_max_price = round(direct_unit_cost / (1.0 - fee_factor - margin_factor), 2)

    offer = float(offered_price) if offered_price is not None else suggested_min_price
    platform_fee_unit = round(offer * fee_factor, 2)
    unit_production_cost = round(direct_unit_cost + platform_fee_unit, 2)
    net_profit_unit = round(offer - unit_production_cost, 2)
    total_cost = round(unit_production_cost * qty, 2)
    total_revenue = round(offer * qty, 2)
    total_net_profit = round(net_profit_unit * qty, 2)
    margin_pct = round((net_profit_unit / offer) * 100.0, 2) if offer > 0 else -100.0

    # Labour + net profit represents effective earnings for artisan's hours
    effective_hourly = round((lab + net_profit_unit) / hours, 2)

    # Break-even quantity if fixed overhead exists; at unit level if offer <= unit_production_cost, None
    fixed_setup = round(oth * qty * 0.25, 2) if oth > 0 else 0.0
    contribution = offer - (mat + lab + pkg + shp + platform_fee_unit)
    break_even_qty = int(-(-fixed_setup // contribution)) if contribution > 0 and fixed_setup > 0 else (1 if net_profit_unit >= 0 else None)

    if net_profit_unit < 0:
        status = "BELOW_COST"
        warning_flag = True
        loss_unit = abs(net_profit_unit)
        explanation_en = (
            f"Below-cost warning: Offered ₹{offer:.0f}/unit is ₹{loss_unit:.0f} below your real unit cost "
            f"(₹{unit_production_cost:.0f}). Minimum break-even price is ₹{break_even_selling_price:.0f}."
        )
        explanation_ta = (
            f"நஷ்ட எச்சரிக்கை: வழங்கப்பட்ட விலை ₹{offer:.0f} உங்கள் உண்மையான உற்பத்திச் செலவை விட "
            f"(₹{unit_production_cost:.0f}) ₹{loss_unit:.0f} குறைவாக உள்ளது. குறைந்தபட்ச விலை ₹{break_even_selling_price:.0f}."
        )
    elif effective_hourly < declared_min_hourly_wage:
        status = "BELOW_MIN_WAGE"
        warning_flag = True
        explanation_en = (
            f"Low-wage alert: Net profit is ₹{net_profit_unit:.0f}/unit, yielding ₹{effective_hourly:.0f}/hr, "
            f"below your declared minimum ₹{declared_min_hourly_wage:.0f}/hr."
        )
        explanation_ta = (
            f"குறைந்த கூலி எச்சரிக்கை: ஒரு யூனிட்டுக்கு நிகர லாபம் ₹{net_profit_unit:.0f}, ஆனால் மணிநேர வருமானம் "
            f"₹{effective_hourly:.0f} உங்கள் குறைந்தபட்ச ₹{declared_min_hourly_wage:.0f}/மணிநேரத்தை விட குறைவு."
        )
    elif margin_pct < 12.0:
        status = "MARGINAL"
        warning_flag = False
        explanation_en = (
            f"Thin margin ({margin_pct:.1f}%): Covers costs with ₹{net_profit_unit:.0f}/unit profit, "
            f"but fair suggested range is ₹{suggested_min_price:.0f}–₹{suggested_max_price:.0f}."
        )
        explanation_ta = (
            f"குறைந்த லாப வரம்பு ({margin_pct:.1f}%): ஒரு யூனிட்டுக்கு ₹{net_profit_unit:.0f} லாபம் கிடைக்கும். "
            f"நியாயமான விலை வரம்பு ₹{suggested_min_price:.0f}–₹{suggested_max_price:.0f}."
        )
    else:
        status = "PROFITABLE"
        warning_flag = False
        explanation_en = (
            f"Healthy offer: Net profit ₹{net_profit_unit:.0f}/unit ({margin_pct:.1f}% margin), "
            f"total ₹{total_net_profit:.0f} across {qty} units (₹{effective_hourly:.0f}/hr)."
        )
        explanation_ta = (
            f"நல்ல லாபம்: ஒரு யூனிட்டுக்கு நிகர லாபம் ₹{net_profit_unit:.0f} ({margin_pct:.1f}%), "
            f"{qty} யூனிட்டுகளுக்கு மொத்த லாபம் ₹{total_net_profit:.0f}."
        )

    return ProfitAssessment(
        unit_material_cost=round(mat, 2),
        unit_labour_cost=round(lab, 2),
        unit_other_cost=round(oth, 2),
        unit_packaging_cost=round(pkg, 2),
        unit_shipping_cost=round(shp, 2),
        platform_fee_per_unit=platform_fee_unit,
        unit_production_cost=unit_production_cost,
        total_cost=total_cost,
        offered_unit_price=round(offer, 2),
        quantity=qty,
        total_revenue=total_revenue,
        net_profit_per_unit=net_profit_unit,
        total_net_profit=total_net_profit,
        profit_margin_pct=margin_pct,
        break_even_selling_price=break_even_selling_price,
        break_even_quantity=break_even_qty,
        effective_hourly_earning=effective_hourly,
        declared_min_hourly_wage=round(declared_min_hourly_wage, 2),
        suggested_min_price=suggested_min_price,
        suggested_max_price=suggested_max_price,
        status=status,
        warning_flag=warning_flag,
        explanation_en=explanation_en,
        explanation_ta=explanation_ta,
    )
