import React, { useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { Card, ErrorNote, NumField, PrimaryButton, TextField, inr } from "./shared";

type Mat = { name: string; quantity: string; unit_cost: string; unit: string };

export const FairPricePanel: React.FC<{ language: string }> = ({ language }) => {
  const [mats, setMats] = useState<Mat[]>([{ name: "", quantity: "", unit_cost: "", unit: "unit" }]);
  const [f, setF] = useState<Record<string, string>>({
    labour_hours: "", labour_rate: "", wastage_pct: "0", packaging_cost: "0", energy_cost: "0", transport_cost: "0",
    overhead_cost: "0", batch_quantity: "1", platform_fee_pct: "0", target_margin_pct: "15", proposed_price: "",
    category: "", material_keyword: "", technique: "", quality_grade: "",
  });
  const [res, setRes] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: string) => (v: string) => setF((p) => ({ ...p, [k]: v }));

  const run = async () => {
    setErr(null); setBusy(true);
    try {
      const body: any = {
        ...Object.fromEntries(Object.entries(f).map(([k, v]) => [k, ["category", "material_keyword", "technique", "quality_grade"].includes(k) ? v : v === "" ? null : Number(v)])),
        materials: mats.filter((m) => m.quantity !== "" || m.unit_cost !== "").map((m) => ({ ...m, quantity: Number(m.quantity), unit_cost: Number(m.unit_cost) })),
        explain: true, language,
      };
      setRes(await apiFetch("/api/pricing/fair-price", { method: "POST", body: JSON.stringify(body) }));
    } catch (e: any) { setErr(e.message); setRes(null); } finally { setBusy(false); }
  };

  return (
    <Card title="Fair Price Calculator" subtitle="Your real costs → your sustainable price. Costs stay private; buyers never see this breakdown. You decide the final price.">
      <div className="space-y-2">
        <p className="text-xs font-bold text-espresso uppercase tracking-wide">Materials (for the batch below)</p>
        {mats.map((m, i) => (
          <div key={i} className="grid grid-cols-12 gap-2 items-end">
            <div className="col-span-4"><TextField label="Material" value={m.name} onChange={(v) => setMats(mats.map((x, j) => j === i ? { ...x, name: v } : x))} placeholder="Cotton fabric" /></div>
            <div className="col-span-2"><NumField label="Qty" value={m.quantity} onChange={(v) => setMats(mats.map((x, j) => j === i ? { ...x, quantity: v } : x))} /></div>
            <div className="col-span-2"><TextField label="Unit" value={m.unit} onChange={(v) => setMats(mats.map((x, j) => j === i ? { ...x, unit: v } : x))} /></div>
            <div className="col-span-3"><NumField label="Cost / unit ₹" value={m.unit_cost} onChange={(v) => setMats(mats.map((x, j) => j === i ? { ...x, unit_cost: v } : x))} /></div>
            <button aria-label="Remove material" onClick={() => setMats(mats.filter((_, j) => j !== i))} className="col-span-1 p-2 text-walnut hover:text-red-700"><Trash2 className="w-4 h-4" /></button>
          </div>
        ))}
        <button onClick={() => setMats([...mats, { name: "", quantity: "", unit_cost: "", unit: "unit" }])} className="text-xs font-semibold text-terracotta inline-flex items-center gap-1"><Plus className="w-3 h-3" /> Add material</button>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4">
        <NumField label="Batch quantity (units)" value={f.batch_quantity} onChange={set("batch_quantity")} hint="Costs entered are for this many pieces" />
        <NumField label="Labour hours" value={f.labour_hours} onChange={set("labour_hours")} />
        <NumField label="Labour rate ₹/hour" value={f.labour_rate} onChange={set("labour_rate")} />
        <NumField label="Wastage %" value={f.wastage_pct} onChange={set("wastage_pct")} />
        <NumField label="Packaging ₹" value={f.packaging_cost} onChange={set("packaging_cost")} />
        <NumField label="Energy ₹" value={f.energy_cost} onChange={set("energy_cost")} />
        <NumField label="Transport ₹" value={f.transport_cost} onChange={set("transport_cost")} />
        <NumField label="Overhead ₹" value={f.overhead_cost} onChange={set("overhead_cost")} />
        <NumField label="Platform fee %" value={f.platform_fee_pct} onChange={set("platform_fee_pct")} />
        <NumField label="Your target margin %" value={f.target_margin_pct} onChange={set("target_margin_pct")} />
        <NumField label="Price you are considering ₹" value={f.proposed_price} onChange={set("proposed_price")} />
        <TextField label="Category (for market comparison)" value={f.category} onChange={set("category")} placeholder="Textiles" />
        <TextField label="Main material" value={f.material_keyword} onChange={set("material_keyword")} />
        <TextField label="Technique" value={f.technique} onChange={set("technique")} />
        <TextField label="Quality (standard/premium/export)" value={f.quality_grade} onChange={set("quality_grade")} />
      </div>
      <PrimaryButton className="mt-4" busy={busy} onClick={run}>Calculate fair price</PrimaryButton>
      <ErrorNote msg={err} />
      {res && (
        <div className="mt-5 space-y-4">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            {[
              ["Production cost / unit", inr(res.production_cost_per_unit)],
              ["Minimum sustainable price", inr(res.minimum_sustainable_price)],
              ["Suggested range", `${inr(res.suggested_range.low)} – ${inr(res.suggested_range.high)}`],
              ["Market range", res.market_comparison.available ? `${inr(res.market_comparison.low)} – ${inr(res.market_comparison.high)}` : "No data"],
            ].map(([k, v]) => (
              <div key={k} className="p-3 rounded-2xl bg-ivory border border-sand"><p className="text-[11px] text-walnut">{k}</p><p className="font-bold text-espresso">{v}</p></div>
            ))}
          </div>
          {res.proposed_price !== null && (
            <div className={`p-3 rounded-2xl border text-sm ${res.status === "BELOW_COST" ? "bg-red-50 border-red-200 text-red-800" : "bg-green-50 border-green-200 text-green-900"}`}>
              At {inr(res.proposed_price)}: profit {inr(res.profit_per_unit)} per unit, margin {res.margin_pct ?? "—"}% ({res.status.replace("_", " ").toLowerCase()})
            </div>
          )}
          <table className="w-full text-sm">
            <tbody>
              {[["Material (incl. wastage)", res.material_cost], ["Labour", res.labour_cost], ["Packaging", res.other_expenses.packaging],
                ["Energy", res.other_expenses.energy], ["Transport", res.other_expenses.transport], ["Overhead", res.overhead_cost]].map(([k, v]) => (
                <tr key={k as string} className="border-b border-sand/60"><td className="py-1.5 text-walnut">{k}</td><td className="py-1.5 text-right font-semibold">{inr(v as number)}</td></tr>
              ))}
            </tbody>
          </table>
          {res.warnings.map((w: string) => <p key={w} className="text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded-xl p-2">{w}</p>)}
          <ul className="text-xs text-walnut list-disc pl-5 space-y-1">{res.explanation.map((e: string) => <li key={e}>{e}</li>)}</ul>
          {res.ai_explanation && <p className="text-sm text-espresso bg-gold/10 border border-gold/40 rounded-xl p-3">{res.ai_explanation.explanation}</p>}
          <p className="text-[11px] text-walnut/80">Sources: {res.data_sources.join(" · ")} · Calculated {res.calculated_on}</p>
          {res.market_comparison.available && (
            <details className="text-xs text-walnut"><summary className="cursor-pointer">Market observations used</summary>
              <ul className="mt-1 space-y-0.5">{res.market_comparison.sources.map((s: any, i: number) => <li key={i}>{inr(s.unit_price)} — {s.source_type}: {s.reference} ({s.observed_on})</li>)}</ul>
            </details>
          )}
        </div>
      )}
    </Card>
  );
};

export const WhatIfPanel: React.FC<{ language: string }> = ({ language }) => {
  const [f, setF] = useState<Record<string, string>>({
    question: "", quantity: "", unit_price: "", deadline_days: "", material_cost_per_unit: "", labour_hours_per_unit: "", labour_rate: "",
    other_cost_per_unit: "0", hours_per_day: "8", existing_committed_hours: "0",
    negotiated_price: "", material_cost_change_pct: "", changed_quantity: "", collaborators: "", collaborator_hours_per_day: "",
  });
  const [res, setRes] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: string) => (v: string) => setF((p) => ({ ...p, [k]: v }));
  const num = (v: string) => (v === "" ? null : Number(v));

  const run = async () => {
    setErr(null); setBusy(true);
    try {
      const body = {
        question: f.question, explain: true, language,
        quantity: num(f.quantity), unit_price: num(f.unit_price), deadline_days: num(f.deadline_days),
        material_cost_per_unit: num(f.material_cost_per_unit), labour_hours_per_unit: num(f.labour_hours_per_unit),
        labour_rate: num(f.labour_rate), other_cost_per_unit: num(f.other_cost_per_unit), hours_per_day: num(f.hours_per_day),
        existing_committed_hours: num(f.existing_committed_hours),
        scenarios: {
          negotiated_price: num(f.negotiated_price), material_cost_change_pct: num(f.material_cost_change_pct),
          changed_quantity: num(f.changed_quantity), collaborators: num(f.collaborators), collaborator_hours_per_day: num(f.collaborator_hours_per_day),
        },
      };
      setRes(await apiFetch("/api/whatif/simulate", { method: "POST", body: JSON.stringify(body) }));
    } catch (e: any) { setErr(e.message); setRes(null); } finally { setBusy(false); }
  };

  const risk = (r: string) => ({ LOW: "bg-green-100 text-green-900", MEDIUM: "bg-amber-100 text-amber-900", HIGH: "bg-red-100 text-red-900", IMPOSSIBLE: "bg-red-200 text-red-900", NONE: "bg-sand text-walnut" } as any)[r];

  return (
    <Card title="What-If Simulator" subtitle="Ask “Can I finish this in 15 days? Will I profit?” — numbers are calculated exactly; AI only explains them.">
      <TextField label="Your question (optional)" value={f.question} onChange={set("question")} placeholder="Can I complete 40 bags within 15 days and still profit?" />
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mt-3">
        <NumField label="Quantity" value={f.quantity} onChange={set("quantity")} />
        <NumField label="Offered price ₹/unit" value={f.unit_price} onChange={set("unit_price")} />
        <NumField label="Deadline (days)" value={f.deadline_days} onChange={set("deadline_days")} />
        <NumField label="Material ₹/unit" value={f.material_cost_per_unit} onChange={set("material_cost_per_unit")} />
        <NumField label="Labour hours/unit" value={f.labour_hours_per_unit} onChange={set("labour_hours_per_unit")} />
        <NumField label="Labour rate ₹/h" value={f.labour_rate} onChange={set("labour_rate")} />
        <NumField label="Other ₹/unit" value={f.other_cost_per_unit} onChange={set("other_cost_per_unit")} />
        <NumField label="Your work hours/day" value={f.hours_per_day} onChange={set("hours_per_day")} />
        <NumField label="Hours already committed" value={f.existing_committed_hours} onChange={set("existing_committed_hours")} hint="Other orders in this period" />
      </div>
      <p className="text-xs font-bold text-espresso uppercase tracking-wide mt-4">Compare scenarios (optional)</p>
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mt-2">
        <NumField label="Negotiated price ₹" value={f.negotiated_price} onChange={set("negotiated_price")} />
        <NumField label="Material cost change %" value={f.material_cost_change_pct} onChange={set("material_cost_change_pct")} />
        <NumField label="Different quantity" value={f.changed_quantity} onChange={set("changed_quantity")} />
        <NumField label="Collaborating artisans" value={f.collaborators} onChange={set("collaborators")} />
        <NumField label="Their hours/day" value={f.collaborator_hours_per_day} onChange={set("collaborator_hours_per_day")} />
      </div>
      <PrimaryButton className="mt-4" busy={busy} onClick={run}>Simulate</PrimaryButton>
      <ErrorNote msg={err} />
      {res && (
        <div className="mt-5 space-y-3">
          <p className="p-3 rounded-2xl bg-espresso text-gold text-sm font-medium">{res.summary}</p>
          {res.ai_explanation && <p className="text-sm text-espresso bg-gold/10 border border-gold/40 rounded-xl p-3">{res.ai_explanation.explanation}</p>}
          <div className="overflow-x-auto">
            <table className="w-full text-xs sm:text-sm min-w-[720px]">
              <thead><tr className="text-left text-walnut border-b border-sand">
                {["Scenario", "Revenue", "Material", "Labour", "Total cost", "Profit", "Margin", "Workload h", "Finish (days)", "Risk"].map((h) => <th key={h} className="py-2 pr-2">{h}</th>)}
              </tr></thead>
              <tbody>
                {res.scenarios.map((s: any) => (
                  <tr key={s.scenario} className={`border-b border-sand/60 ${s.scenario === res.best_feasible_scenario ? "bg-green-50" : ""}`}>
                    <td className="py-2 pr-2 font-semibold">{s.scenario}<div className="text-[10px] text-walnut font-normal">{s.note}</div></td>
                    <td>{inr(s.revenue)}</td><td>{inr(s.material_cost)}</td><td>{inr(s.labour_cost)}</td><td>{inr(s.total_production_cost)}</td>
                    <td className={s.profit < 0 ? "text-red-700 font-bold" : "font-bold"}>{inr(s.profit)}</td>
                    <td>{s.margin_pct ?? "—"}%</td><td>{s.workload_hours}</td><td>{s.estimated_completion_days ?? "—"} / {s.deadline_days}</td>
                    <td><span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${risk(s.deadline_risk)}`}>{s.deadline_risk}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {res.scenarios[0].required_materials.length > 0 && (
            <p className="text-xs text-walnut">Materials needed: {res.scenarios[0].required_materials.map((m: any) => `${m.total_quantity} ${m.unit} ${m.name}`).join(", ")}</p>
          )}
          <p className="text-[11px] text-walnut/80">{res.note}</p>
        </div>
      )}
    </Card>
  );
};
