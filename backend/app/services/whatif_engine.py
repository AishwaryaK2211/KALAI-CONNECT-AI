"""Deterministic What-If Simulator: all numbers are computed here; AI only explains them."""

from __future__ import annotations

import math
from typing import Any


class SimulationInputError(ValueError):
    pass


# Plain-language names for the form fields, so validation messages make sense to an artisan.
FIELD_LABELS = {
    "quantity": "Quantity",
    "unit_price": "Offered price per unit",
    "deadline_days": "Deadline (days)",
    "material_cost_per_unit": "Material cost per unit",
    "labour_hours_per_unit": "Labour hours per unit",
    "labour_rate": "Labour rate per hour",
    "other_cost_per_unit": "Other cost per unit",
    "hours_per_day": "Your work hours per day",
    "existing_committed_hours": "Hours already committed",
    "negotiated_price": "Negotiated price",
    "material_cost_change_pct": "Material cost change %",
    "changed_quantity": "Different quantity",
    "collaborators": "Collaborating artisans",
    "collaborator_hours_per_day": "Collaborators' hours per day (needed when you add collaborating artisans)",
}


def _label(key: str) -> str:
    return FIELD_LABELS.get(key, key.replace("_", " "))


def _num(d: dict, key: str, default: Any = None, minimum: float = 0.0) -> float:
    v = d.get(key, default)
    if v is None or v == "":
        raise SimulationInputError(f"{_label(key)} is required.")
    try:
        f = float(v)
    except (TypeError, ValueError):
        raise SimulationInputError(f"{_label(key)} must be a number.")
    if f < minimum:
        raise SimulationInputError(f"{_label(key)} must be at least {minimum:g}.")
    return f


def _risk(completion_days: float, deadline_days: float) -> str:
    if completion_days == math.inf:
        return "IMPOSSIBLE"
    if completion_days > deadline_days:
        return "HIGH"
    if completion_days > deadline_days * 0.85:
        return "MEDIUM"
    return "LOW"


def _evaluate(label: str, *, qty: int, price: float, mat_unit: float, hours_unit: float, rate: float,
              other_unit: float, daily_hours: float, deadline_days: float, committed_hours: float,
              materials: list[dict], note: str = "") -> dict:
    revenue = round(qty * price, 2)
    material = round(qty * mat_unit, 2)
    workload = round(qty * hours_unit, 2)
    labour = round(workload * rate, 2)
    other = round(qty * other_unit, 2)
    total = round(material + labour + other, 2)
    profit = round(revenue - total, 2)
    margin = round(profit / revenue * 100, 2) if revenue > 0 else None
    capacity_hours = round(max(0.0, daily_hours * deadline_days - committed_hours), 2)
    total_hours = workload + committed_hours
    completion = math.inf if daily_hours <= 0 else round(total_hours / daily_hours, 1)
    return {
        "scenario": label,
        "note": note,
        "quantity": qty,
        "unit_price": round(price, 2),
        "revenue": revenue,
        "material_cost": material,
        "labour_cost": labour,
        "other_cost": other,
        "total_production_cost": total,
        "profit": profit,
        "margin_pct": margin,
        "workload_hours": workload,
        "available_capacity_hours": capacity_hours,
        "capacity_utilisation_pct": round(workload / capacity_hours * 100, 1) if capacity_hours > 0 else None,
        "estimated_completion_days": None if completion == math.inf else completion,
        "deadline_days": deadline_days,
        "deadline_risk": _risk(completion, deadline_days),
        "required_materials": [
            {"name": m.get("name", "material"), "unit": m.get("unit", "unit"), "total_quantity": round(float(m.get("quantity_per_unit", 0)) * qty, 2)}
            for m in materials
        ],
    }


def simulate(raw: dict) -> dict:
    qty = int(_num(raw, "quantity", minimum=1))
    price = _num(raw, "unit_price", minimum=0.01)
    deadline = _num(raw, "deadline_days", minimum=1)
    mat_unit = _num(raw, "material_cost_per_unit", 0)
    hours_unit = _num(raw, "labour_hours_per_unit", minimum=0.01)
    rate = _num(raw, "labour_rate", minimum=0)
    other_unit = _num(raw, "other_cost_per_unit", 0)
    daily_hours = _num(raw, "hours_per_day", 8, minimum=0.5)
    committed = _num(raw, "existing_committed_hours", 0)
    materials = raw.get("materials_per_unit") or []
    s = raw.get("scenarios") or {}
    base = dict(mat_unit=mat_unit, hours_unit=hours_unit, rate=rate, other_unit=other_unit,
                daily_hours=daily_hours, deadline_days=deadline, committed_hours=committed, materials=materials)

    out = [_evaluate("Accept as offered", qty=qty, price=price, **base)]

    if s.get("negotiated_price"):
        np_ = _num(s, "negotiated_price", minimum=0.01)
        out.append(_evaluate("Negotiate price", qty=qty, price=np_, note=f"At ₹{np_:g}/unit instead of ₹{price:g}", **base))
    if s.get("material_cost_change_pct") not in (None, ""):
        pct = float(s["material_cost_change_pct"])
        b = dict(base, mat_unit=round(mat_unit * (1 + pct / 100), 2))
        out.append(_evaluate("Material cost change", qty=qty, price=price, note=f"Materials {pct:+g}%", **b))
    if s.get("changed_quantity"):
        cq = int(_num(s, "changed_quantity", minimum=1))
        out.append(_evaluate("Change quantity", qty=cq, price=price, note=f"{cq} units instead of {qty}", **base))
    if s.get("collaborators"):
        n = int(_num(s, "collaborators", minimum=1))
        their_hours = _num(s, "collaborator_hours_per_day", daily_hours, minimum=0.5)
        b = dict(base, daily_hours=daily_hours + n * their_hours)
        r = _evaluate("Collaborate", qty=qty, price=price,
                      note=f"With {n} collaborator(s) at {their_hours:g} h/day; labour cost is shared by hours worked", **b)
        share = daily_hours / (daily_hours + n * their_hours)
        r["your_share_of_workload_hours"] = round(r["workload_hours"] * share, 2)
        r["your_labour_earnings"] = round(r["labour_cost"] * share, 2)
        out.append(r)
    out.append({
        "scenario": "Reject order", "note": "No revenue, no cost, capacity stays free",
        "quantity": 0, "unit_price": 0, "revenue": 0, "material_cost": 0, "labour_cost": 0, "other_cost": 0,
        "total_production_cost": 0, "profit": 0, "margin_pct": None, "workload_hours": 0,
        "available_capacity_hours": round(max(0.0, daily_hours * deadline - committed), 2),
        "capacity_utilisation_pct": 0, "estimated_completion_days": 0, "deadline_days": deadline,
        "deadline_risk": "NONE", "required_materials": [],
    })

    feasible = [r for r in out[:-1] if r["deadline_risk"] in ("LOW", "MEDIUM") and r["profit"] > 0]
    best = max(feasible, key=lambda r: r["profit"]) if feasible else None
    return {
        "scenarios": out,
        "best_feasible_scenario": best["scenario"] if best else "Reject order",
        "summary": (
            f"Best feasible option: {best['scenario']} — profit ₹{best['profit']:,.0f}, finishes in "
            f"~{best['estimated_completion_days']} of {deadline:g} days." if best else
            "No option is both profitable and on time with the current inputs; rejecting or renegotiating is safer."
        ),
        "note": "Labour cost is your own time valued at your labour rate; profit is what remains above that.",
    }
