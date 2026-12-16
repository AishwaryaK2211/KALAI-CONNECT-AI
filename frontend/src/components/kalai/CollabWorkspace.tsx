import React, { useEffect, useState } from "react";
import { Download, FileText, Users } from "lucide-react";
import { apiFetch, getStoredToken } from "../../lib/api";
import { Card, ErrorNote, NumField, PrimaryButton, TextField, inr } from "./shared";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function downloadPdf(path: string, filename: string) {
  const res = await fetch(`${API_BASE}${path}`, { headers: { Authorization: `Bearer ${getStoredToken()}` } });
  if (!res.ok) throw new Error(`Download failed (${res.status})`);
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url; a.download = filename; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

/* ---------------- Digital Order Acknowledgements list ---------------- */
export const AckList: React.FC = () => {
  const [rows, setRows] = useState<any[]>([]);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { apiFetch<any[]>("/api/acknowledgements/mine").then(setRows).catch((e) => setErr(e.message)); }, []);
  return (
    <Card title="Digital Order Acknowledgements" subtitle="Generated automatically when an artisan accepts an order. Not a legally qualified digital signature.">
      {rows.length === 0 && !err && <p className="text-sm text-walnut">No acknowledgements yet.</p>}
      <ul className="divide-y divide-sand">{rows.map((r) => (
        <li key={r.ack_code} className="py-2 flex flex-wrap items-center justify-between gap-2 text-sm">
          <span className="flex items-center gap-2"><FileText className="w-4 h-4 text-terracotta" />
            <span><b>{r.ack_code}</b> · {r.product} · {r.quantity} pcs · {inr(r.total)}<span className="block text-[11px] text-walnut">{r.order_reference} · accepted {r.accepted_at} UTC</span></span></span>
          <span className="flex gap-3">
            <a href={`/verify-ack/${r.ack_code}`} target="_blank" rel="noreferrer" className="text-xs underline text-walnut">Verify</a>
            <button onClick={() => downloadPdf(r.download_path, `${r.ack_code}.pdf`).catch((e) => setErr(e.message))}
              className="inline-flex items-center gap-1 text-xs font-semibold text-terracotta"><Download className="w-3 h-3" /> PDF</button>
          </span>
        </li>
      ))}</ul>
      <ErrorNote msg={err} />
    </Card>
  );
};

/* ---------------- Buyer: cancel an order ---------------- */
export const BuyerCancelPanel: React.FC<{ onChanged?: () => void }> = ({ onChanged }) => {
  const [orders, setOrders] = useState<any[]>([]);
  const [reason, setReason] = useState<Record<number, string>>({});
  const [err, setErr] = useState<string | null>(null);
  const load = () => apiFetch<any>("/api/orders").then((r) => setOrders(Array.isArray(r) ? r : r.orders || [])).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const active = orders.filter((o) => !["cancelled", "completed", "delivered"].includes(o.status));
  const cancel = async (id: number) => {
    if (!window.confirm("Cancel this order? Artisans who already started production will be notified.")) return;
    try {
      await apiFetch(`/api/orders/${id}/cancel`, { method: "POST", body: JSON.stringify({ reason: reason[id] }) });
      load(); onChanged?.();
    } catch (e: any) { setErr(e.message); }
  };
  if (active.length === 0) return null;
  return (
    <Card title="Cancel an order" subtitle="Please give a reason. If production has started, the artisan is offered Cancelled Order Rescue.">
      <ul className="space-y-2">{active.map((o) => (
        <li key={o.id} className="flex flex-wrap items-center gap-2 text-sm">
          <span className="font-semibold min-w-[200px]">{o.order_code} · {o.title} <span className="text-xs text-walnut">({o.status})</span></span>
          <input value={reason[o.id] || ""} onChange={(e) => setReason({ ...reason, [o.id]: e.target.value })} placeholder="Reason"
            aria-label={`Cancellation reason for ${o.order_code}`} className="flex-1 min-w-[160px] px-3 py-1.5 rounded-xl border border-sand bg-ivory text-xs" />
          <button disabled={(reason[o.id] || "").trim().length < 3} onClick={() => cancel(o.id)}
            className="px-3 py-1.5 rounded-xl bg-red-700 text-white text-xs disabled:opacity-40">Cancel order</button>
        </li>
      ))}</ul>
      <ErrorNote msg={err} />
    </Card>
  );
};

/* ---------------- Workspace (shared by buyer and artisan) ---------------- */
const Workspace: React.FC<{ bulkId: number; role: "buyer" | "artisan"; onBack: () => void }> = ({ bulkId, role, onBack }) => {
  const [ws, setWs] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [counter, setCounter] = useState<Record<string, string>>({ quantity: "", unit_payout: "", deadline: "", responsibilities: "", notes: "" });
  const load = () => apiFetch(`/api/bulk/${bulkId}/workspace`).then(setWs).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, [bulkId]);
  const act = async (fn: () => Promise<any>) => {
    setErr(null); setBusy(true);
    try { await fn(); await load(); } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  if (!ws) return <Card><p className="text-sm text-walnut">Loading workspace…</p><ErrorNote msg={err} /></Card>;
  const me = ws.participants.find((p: any) => p.is_you);
  const pct = Math.min(100, Math.round((ws.coverage.committed / Math.max(1, ws.coverage.required)) * 100));

  return (
    <div className="space-y-4">
      <button onClick={onBack} className="text-xs text-terracotta">← All collaborations</button>
      <Card title={ws.bulk.title} subtitle={`${ws.bulk.craft_category} · ${ws.bulk.quantity} units by ${ws.bulk.deadline} · status ${ws.bulk.status}`}>
        <div className="h-3 rounded-full bg-sand overflow-hidden" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
          <div className="h-full bg-terracotta" style={{ width: `${pct}%` }} />
        </div>
        <p className="text-xs text-walnut mt-1">{ws.coverage.committed} of {ws.coverage.required} units committed · {ws.coverage.remaining} remaining</p>
        {ws.order && <p className="text-sm mt-2">Order <b>{ws.order.order_code}</b> — {ws.order.status}</p>}
        {role === "buyer" && !ws.order && ws.coverage.committed > 0 && (
          <div className="mt-3 flex flex-wrap gap-2">
            <PrimaryButton busy={busy} onClick={() => act(() => apiFetch(`/api/bulk-requirements/${bulkId}/consolidated-quote`, { method: "POST" }))}>Generate quote from accepted artisans</PrimaryButton>
            {ws.quotations.filter((q: any) => q.status !== "accepted").map((q: any) => (
              <PrimaryButton key={q.id} busy={busy} onClick={() => act(() => apiFetch(`/api/quotations/${q.id}/confirm-order`, { method: "POST" }))}>
                Confirm order at {inr(q.unit_price)}/unit ({inr(q.total_amount)})</PrimaryButton>
            ))}
          </div>
        )}
      </Card>

      {role === "artisan" && me && ["proposed", "negotiating"].includes(me.decision) && (
        <Card title="Your invitation" subtitle={`${me.proposed_quantity} units at ${inr(me.unit_payout)}/unit by ${me.deadline}. Nothing is committed until you accept.`}>
          <div className="flex flex-wrap gap-2">
            <PrimaryButton busy={busy} onClick={() => act(() => apiFetch(`/api/allocations/${me.allocation_id}/decide`, { method: "POST", body: JSON.stringify({ decision: "accepted", accepted_quantity: me.proposed_quantity }) }))}>Accept these terms</PrimaryButton>
            <button disabled={busy} onClick={() => act(() => apiFetch(`/api/allocations/${me.allocation_id}/decide`, { method: "POST", body: JSON.stringify({ decision: "declined" }) }))}
              className="px-4 py-2 rounded-2xl border border-sand text-sm">Decline</button>
          </div>
          <p className="text-xs font-bold text-espresso mt-4">…or propose different terms</p>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mt-2">
            <NumField label="Quantity" value={counter.quantity} onChange={(v) => setCounter({ ...counter, quantity: v })} />
            <NumField label="Payout ₹/unit" value={counter.unit_payout} onChange={(v) => setCounter({ ...counter, unit_payout: v })} />
            <label className="text-xs font-semibold text-walnut">Deadline<input type="date" value={counter.deadline} onChange={(e) => setCounter({ ...counter, deadline: e.target.value })}
              className="w-full mt-1 px-3 py-2 rounded-xl border border-sand bg-ivory" /></label>
          </div>
          <div className="grid sm:grid-cols-2 gap-3 mt-2">
            <TextField label="Your responsibilities" value={counter.responsibilities} onChange={(v) => setCounter({ ...counter, responsibilities: v })} placeholder="Embroidery and finishing" />
            <TextField label="Note to buyer" value={counter.notes} onChange={(v) => setCounter({ ...counter, notes: v })} />
          </div>
          <PrimaryButton className="mt-3" busy={busy} disabled={!counter.quantity || !counter.unit_payout || !counter.deadline}
            onClick={() => act(() => apiFetch(`/api/allocations/${me.allocation_id}/counter`, { method: "POST", body: JSON.stringify({
              quantity: Number(counter.quantity), unit_payout: Number(counter.unit_payout), deadline: counter.deadline,
              responsibilities: counter.responsibilities || null, notes: counter.notes || null }) }))}>Send counter-proposal</PrimaryButton>
        </Card>
      )}

      <Card title={role === "buyer" ? "Invited artisans" : "Collaborating artisans"} subtitle={role === "artisan" ? "You see co-artisans' quantities and progress, never their payouts." : undefined}>
        <div className="space-y-3">{ws.participants.map((p: any) => (
          <div key={p.allocation_id} className={`p-3 rounded-2xl border ${p.is_you ? "border-terracotta bg-terracotta/5" : "border-sand"}`}>
            <div className="flex flex-wrap justify-between gap-2 text-sm">
              <span className="font-semibold">{p.artisan_name}{p.is_you ? " (you)" : ""} <span className="text-xs text-walnut font-normal">{p.craft} · {p.district}</span></span>
              <span className={`text-xs font-bold ${p.decision === "accepted" ? "text-green-700" : p.decision === "declined" ? "text-red-700" : "text-amber-700"}`}>{p.decision}</span>
            </div>
            <p className="text-xs text-walnut">{p.accepted_quantity || p.proposed_quantity} units by {p.deadline}{p.unit_payout !== undefined ? ` · ${inr(p.unit_payout)}/unit` : ""}{p.responsibilities ? ` · ${p.responsibilities}` : ""}</p>
            {p.progress.total > 0 && <p className="text-xs mt-1">Progress: {p.progress.completed}/{p.progress.total} stages</p>}
            {p.earnings && (
              <p className="text-xs mt-1 p-2 rounded-lg bg-ivory border border-sand">Earnings: {p.earnings.formula} → net <b>{inr(p.earnings.net_payout)}</b>
                {p.earnings.your_profit_after_materials !== undefined && <> · after your declared materials {inr(p.earnings.your_profit_after_materials)}</>}
                <span className="block text-[10px] text-walnut">{p.earnings.note}</span></p>
            )}
            {(p.negotiations || []).filter((n: any) => n.status === "pending" && n.by === "artisan").map((n: any) => (
              <div key={n.id} className="mt-2 p-2 rounded-lg bg-gold/10 border border-gold/40 text-xs">
                Counter-proposal: {n.quantity} units at {inr(n.unit_payout)}/unit by {n.deadline}{n.responsibilities ? ` · ${n.responsibilities}` : ""}{n.notes ? ` — “${n.notes}”` : ""}
                {role === "buyer" && (
                  <span className="ml-2 inline-flex gap-2">
                    <button disabled={busy} onClick={() => act(() => apiFetch(`/api/negotiations/${n.id}/respond`, { method: "POST", body: JSON.stringify({ action: "accept" }) }))} className="px-2 py-0.5 rounded bg-green-700 text-white">Accept</button>
                    <button disabled={busy} onClick={() => act(() => apiFetch(`/api/negotiations/${n.id}/respond`, { method: "POST", body: JSON.stringify({ action: "decline" }) }))} className="px-2 py-0.5 rounded bg-red-700 text-white">Decline</button>
                  </span>
                )}
                {role === "artisan" && <span className="ml-2 text-walnut">Waiting for the buyer.</span>}
              </div>
            ))}
          </div>
        ))}</div>
      </Card>
      <ErrorNote msg={err} />
    </div>
  );
};

export const CollabWorkspaceList: React.FC<{ role: "buyer" | "artisan" }> = ({ role }) => {
  const [rows, setRows] = useState<any[]>([]);
  const [open, setOpen] = useState<number | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    apiFetch<any[]>(role === "buyer" ? "/api/buyer/bulk-requirements" : "/api/artisan/collaborations").then(setRows).catch((e) => setErr(e.message));
  }, [role, open]);
  if (open) return <Workspace bulkId={open} role={role} onBack={() => setOpen(null)} />;
  return (
    <Card title={role === "buyer" ? "Bulk order collaboration" : "My bulk collaborations"}
      subtitle={role === "buyer" ? "Artisans are matched and invited automatically when you post a bulk requirement. Track responses, negotiate, and confirm here." : "Invitations to join multi-artisan orders. Open one to accept, decline or propose terms."}>
      {rows.length === 0 && <p className="text-sm text-walnut">Nothing here yet.</p>}
      <ul className="space-y-2">{rows.map((r) => (
        <li key={r.bulk_id ?? r.id}>
          <button onClick={() => setOpen(r.bulk_id ?? r.id)} className="w-full text-left p-3 rounded-2xl border border-sand hover:border-terracotta text-sm flex justify-between gap-2">
            <span className="flex items-center gap-2"><Users className="w-4 h-4 text-terracotta" /><b>{r.title}</b></span>
            <span className="text-xs text-walnut">{role === "buyer"
              ? `${r.accepted}/${r.invited} accepted · ${r.negotiating} negotiating · ${r.committed_units}/${r.quantity} units`
              : `${r.quantity} units · ${r.decision}`}</span>
          </button>
        </li>
      ))}</ul>
      <ErrorNote msg={err} />
    </Card>
  );
};
