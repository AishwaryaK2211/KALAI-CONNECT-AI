import React, { useEffect, useState } from "react";
import { apiFetch, getStoredToken } from "../../lib/api";
import { Card, ErrorNote, NumField, PrimaryButton, TextField, inr } from "./shared";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

/** Opens a private credential document with the admin's bearer token (never a public URL). */
export async function openPrivateDocument(path: string) {
  if (!path.startsWith("/api/")) { window.open(path, "_blank", "noopener"); return; }
  const res = await fetch(`${API_BASE}${path}`, { headers: { Authorization: `Bearer ${getStoredToken()}` } });
  if (!res.ok) throw new Error(`Could not open document (${res.status})`);
  window.open(URL.createObjectURL(await res.blob()), "_blank", "noopener");
}

export const MarketPricePanel: React.FC = () => {
  const today = new Date().toISOString().slice(0, 10);
  const [f, setF] = useState<Record<string, string>>({ category: "", material: "", technique: "", dimensions: "", quality_grade: "", unit_price: "",
    source_type: "quotation", source_reference: "", observed_on: today });
  const [rows, setRows] = useState<any[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const load = () => apiFetch<any[]>("/api/market-prices").then(setRows).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const set = (k: string) => (v: string) => setF((p) => ({ ...p, [k]: v }));
  const save = async () => {
    setErr(null); setBusy(true);
    try {
      await apiFetch("/api/market-prices", { method: "POST", body: JSON.stringify({ ...f, unit_price: Number(f.unit_price),
        material: f.material || null, technique: f.technique || null, dimensions: f.dimensions || null, quality_grade: f.quality_grade || null }) });
      setF({ ...f, unit_price: "", source_reference: "" }); load();
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <Card title="Market price observations" subtitle="Only recorded, sourced prices are used for pricing comparisons. KALAI never invents market rates.">
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <TextField label="Category *" value={f.category} onChange={set("category")} placeholder="Textiles" />
        <TextField label="Material" value={f.material} onChange={set("material")} />
        <TextField label="Technique" value={f.technique} onChange={set("technique")} />
        <TextField label="Dimensions" value={f.dimensions} onChange={set("dimensions")} />
        <TextField label="Quality grade" value={f.quality_grade} onChange={set("quality_grade")} placeholder="standard / premium / export" />
        <NumField label="Unit price ₹ *" value={f.unit_price} onChange={set("unit_price")} />
        <label className="text-xs font-semibold text-walnut">Source type *
          <select value={f.source_type} onChange={(e) => set("source_type")(e.target.value)} className="w-full mt-1 px-3 py-2 rounded-xl border border-sand bg-ivory">
            <option value="quotation">Verified quotation</option><option value="field_observation">Field observation</option>
            <option value="authorised_api">Authorised API</option><option value="platform_sale">Platform sale</option>
          </select></label>
        <label className="text-xs font-semibold text-walnut">Observed on *
          <input type="date" max={today} value={f.observed_on} onChange={(e) => set("observed_on")(e.target.value)} className="w-full mt-1 px-3 py-2 rounded-xl border border-sand bg-ivory" /></label>
      </div>
      <div className="mt-3"><TextField label="Source reference * (who/where/document)" value={f.source_reference} onChange={set("source_reference")} /></div>
      <PrimaryButton className="mt-3" busy={busy} onClick={save}>Record observation</PrimaryButton>
      <ErrorNote msg={err} />
      <div className="overflow-x-auto mt-4"><table className="w-full text-xs min-w-[600px]"><thead><tr className="text-left text-walnut border-b border-sand">
        {["Date", "Category", "Material", "Quality", "Price", "Source"].map((h) => <th key={h} className="py-1.5">{h}</th>)}</tr></thead>
        <tbody>{rows.map((r) => <tr key={r.id} className="border-b border-sand/50"><td className="py-1.5">{r.observed_on}</td><td>{r.category}</td><td>{r.material || "—"}</td>
          <td>{r.quality_grade || "—"}</td><td>{inr(r.unit_price)}</td><td>{r.source_type}: {r.source_reference}</td></tr>)}</tbody></table>
        {rows.length === 0 && <p className="text-xs text-walnut mt-2">No observations recorded yet.</p>}
      </div>
    </Card>
  );
};

export const AchievementReviewPanel: React.FC = () => {
  const [rows, setRows] = useState<any[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const load = () => apiFetch<any[]>("/api/admin/achievements").then(setRows).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const decide = async (id: number, status: "approved" | "rejected") => {
    const notes = status === "rejected" ? window.prompt("Reason (shared with the artisan):") : "";
    if (status === "rejected" && !notes) return;
    try { await apiFetch(`/api/admin/achievements/${id}/decide`, { method: "POST", body: JSON.stringify({ status, reviewer_notes: notes || "" }) }); load(); }
    catch (e: any) { setErr(e.message); }
  };
  return (
    <Card title="Achievement review" subtitle="Approved achievements appear on the public Trust Passport and in the voice introduction.">
      {rows.length === 0 && <p className="text-sm text-walnut">No pending achievements.</p>}
      <ul className="space-y-2">{rows.map((a) => (
        <li key={a.id} className="p-3 rounded-2xl border border-sand text-sm flex flex-wrap justify-between gap-2">
          <span><b>{a.title}</b>{a.year ? ` (${a.year})` : ""} — {a.artisan_name}<span className="block text-xs text-walnut">{a.description}</span></span>
          <span className="flex gap-2 items-center">
            {a.evidence_path && <button onClick={() => openPrivateDocument(a.evidence_path).catch((e) => setErr(e.message))} className="text-xs underline text-terracotta">Evidence</button>}
            <button onClick={() => decide(a.id, "approved")} className="px-3 py-1 rounded-full bg-olive text-white text-xs">Approve</button>
            <button onClick={() => decide(a.id, "rejected")} className="px-3 py-1 rounded-full bg-terracotta text-white text-xs">Reject</button>
          </span>
        </li>
      ))}</ul>
      <ErrorNote msg={err} />
    </Card>
  );
};
