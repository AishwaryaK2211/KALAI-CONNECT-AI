import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  BarChart3,
  Briefcase,
  ClipboardList,
  Factory,
  LayoutDashboard,
  Settings,
  Users,
} from "lucide-react";
import { DashboardShell, NavTab } from "../../components/common/DashboardShell";
import { PromiseConfidenceBadge } from "../../components/common/Badges";
import { resolveArtisanPortrait } from "../../config/craftMedia";
import { useAuth } from "../../context/AuthContext";
import { AppLanguage, SUPPORTED_LANGUAGES } from "../../i18n/translations";
import { apiFetch } from "../../lib/api";

export const CooperativeStudio: React.FC = () => {
  const { user, lang, setLang, tk } = useAuth();
  const [tab, setTab] = useState("overview");
  const [overview, setOverview] = useState<any>({ members: [], delay_alerts: [], total_weekly_capacity: 0 });
  const [bulkReqs, setBulkReqs] = useState<any[]>([]);
  const [orders, setOrders] = useState<any[]>([]);
  const [toast, setToast] = useState("");

  const notify = (m: string) => {
    setToast(m);
    setTimeout(() => setToast(""), 4000);
  };

  const loadAll = async () => {
    try {
      const [ov, br, ord] = await Promise.all([
        apiFetch<any>("/api/cooperative/overview"),
        apiFetch<any[]>("/api/bulk-requirements"),
        apiFetch<any[]>("/api/orders"),
      ]);
      setOverview(ov);
      setBulkReqs(br);
      setOrders(ord);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  // Clean 7-section Cooperative Navigation
  const tabs: NavTab[] = [
    { id: "overview", label: tk("studio.overview"), icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: "members", label: tk("coop.members"), icon: <Users className="w-4 h-4" /> },
    { id: "opportunities", label: tk("coop.opportunities"), icon: <Briefcase className="w-4 h-4" /> },
    { id: "production", label: tk("coop.production"), icon: <Factory className="w-4 h-4" /> },
    { id: "orders", label: tk("studio.orders"), icon: <ClipboardList className="w-4 h-4" /> },
    { id: "reports", label: tk("coop.reports"), icon: <BarChart3 className="w-4 h-4" /> },
    { id: "settings", label: tk("studio.settings"), icon: <Settings className="w-4 h-4" /> },
  ];

  return (
    <DashboardShell
      roleTitle="Collective Studio"
      welcomeHeading={tk("coop.welcome")}
      welcomeSubtext={overview.cooperative?.name || tk("coop.sub")}
      tabs={tabs}
      activeTab={tab}
      onTabChange={setTab}
    >
      {toast && <div className="p-4 rounded-2xl bg-espresso text-gold text-sm font-medium">{toast}</div>}

      {/* 1. OVERVIEW */}
      {tab === "overview" && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-white rounded-2xl border border-sand p-4">
              <div className="text-xs text-walnut">Active Members</div>
              <div className="font-serif text-2xl font-bold text-espresso">{(overview.members || []).length}</div>
            </div>
            <div className="bg-white rounded-2xl border border-sand p-4">
              <div className="text-xs text-walnut">Pooled Weekly Capacity</div>
              <div className="font-serif text-2xl font-bold text-espresso">{overview.total_weekly_capacity} units</div>
            </div>
            <div className="bg-white rounded-2xl border border-sand p-4">
              <div className="text-xs text-walnut">Bulk Opportunities</div>
              <div className="font-serif text-2xl font-bold text-espresso">{bulkReqs.length}</div>
            </div>
            <div className="bg-white rounded-2xl border border-sand p-4">
              <div className="text-xs text-walnut">Schedule Alerts</div>
              <div className="font-serif text-2xl font-bold text-terracotta">{(overview.delay_alerts || []).length}</div>
            </div>
          </div>

          {(overview.delay_alerts || []).length > 0 && (
            <div className="bg-red-50 rounded-3xl border border-terracotta p-6 space-y-2">
              <h2 className="font-serif text-xl font-bold text-red-900 flex items-center gap-2">
                <AlertTriangle className="w-5 h-5" /> Deadline Monitoring Alerts
              </h2>
              {overview.delay_alerts.map((d: any, i: number) => (
                <div key={i} className="text-xs text-red-900 bg-white/80 p-3 rounded-xl border border-terracotta/40">
                  <strong>{d.order_code} · {d.artisan_name}:</strong> {d.reason} → <em>{d.recovery_options[0]}</em>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* 2. MEMBERS */}
      {tab === "members" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {(overview.members || []).map((m: any) => (
            <div key={m.artisan_id} className="bg-white rounded-2xl border border-sand p-5 flex justify-between items-center gap-4">
              <div className="flex items-center gap-3">
                <img
                  src={resolveArtisanPortrait(m)}
                  alt={m.display_name}
                  className="w-14 h-14 rounded-full object-cover object-top border border-gold shrink-0"
                />
                <div>
                  <div className="font-serif text-lg font-bold text-espresso">{m.display_name}</div>
                  <div className="text-xs text-walnut">{m.village}, {m.district} · {m.primary_craft}</div>
                  <div className="mt-1 text-xs font-semibold text-olive">{m.weekly_capacity_units} units/week</div>
                </div>
              </div>
              <span className="px-3 py-1 rounded-full bg-sage text-espresso text-xs font-bold uppercase">{m.verification_status}</span>
            </div>
          ))}
        </div>
      )}

      {/* 3. OPPORTUNITIES (Bulk Requirements & Capacity Allocation Board) */}
      {tab === "opportunities" && (
        <div className="space-y-6">
          {bulkReqs.map((b) => {
            const acceptedSum = (b.allocations || [])
              .filter((a: any) => a.artisan_decision === "accepted")
              .reduce((acc: number, a: any) => acc + a.accepted_quantity, 0);
            return (
              <div key={b.id} className="bg-white rounded-3xl border border-sand p-6 space-y-4">
                <div className="flex flex-wrap justify-between items-center gap-3">
                  <div>
                    <h3 className="font-serif text-2xl font-bold text-espresso">{b.title}</h3>
                    <div className="text-xs text-walnut">
                      Buyer: {b.buyer_name} · Target: <strong>{b.quantity} units</strong> · Artisan Approved: <strong>{acceptedSum} units</strong>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={async () => {
                        await apiFetch(`/api/bulk-requirements/${b.id}/propose-allocations`, { method: "POST" });
                        loadAll();
                        notify("Capacity-aware allocations refreshed.");
                      }}
                      className="px-4 py-2 rounded-full border border-sand bg-ivory text-xs font-semibold"
                    >
                      Re-Compute Split
                    </button>
                    <button
                      onClick={async () => {
                        try {
                          const q = await apiFetch(`/api/bulk-requirements/${b.id}/consolidated-quote`, { method: "POST" });
                          loadAll();
                          notify(`Consolidated Quote v${q.version} generated for ₹${q.total_amount.toLocaleString()}!`);
                        } catch (e: any) {
                          notify(e.message);
                        }
                      }}
                      className="px-4 py-2 rounded-full bg-terracotta text-white text-xs font-semibold"
                    >
                      Generate Consolidated Quotation
                    </button>
                  </div>
                </div>

                <div className="w-full h-3 bg-ivory rounded-full overflow-hidden flex border border-sand">
                  {(b.allocations || []).map((a: any, idx: number) => (
                    <div
                      key={a.id}
                      style={{ width: `${Math.min(100, (a.proposed_quantity / Math.max(1, b.quantity)) * 100)}%` }}
                      className={idx % 2 === 0 ? "bg-terracotta" : "bg-gold"}
                      title={`${a.artisan_name}: ${a.proposed_quantity}`}
                    />
                  ))}
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                  {(b.allocations || []).map((a: any) => (
                    <div key={a.id} className="p-3 rounded-2xl bg-ivory border border-sand text-xs space-y-1">
                      <div className="flex justify-between font-bold text-espresso">
                        <span>{a.artisan_name}</span>
                        <span className={a.artisan_decision === "accepted" ? "text-olive" : "text-terracotta"}>
                          {a.artisan_decision.toUpperCase()}
                        </span>
                      </div>
                      <div>Proposed: {a.proposed_quantity} u · Accepted: {a.accepted_quantity} u</div>
                      <PromiseConfidenceBadge level={a.promise_confidence_level} />
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* 4. PRODUCTION */}
      {tab === "production" && (
        <div className="space-y-4">
          {orders.map((o) => (
            <div key={o.id} className="bg-white rounded-3xl border border-sand p-6 space-y-3">
              <div className="flex justify-between items-center">
                <h3 className="font-serif text-xl font-bold text-espresso">{o.order_code} — {o.title}</h3>
                <span className="font-bold text-olive">{o.progress_pct}% Complete</span>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
                {(o.milestones || []).map((m: any) => (
                  <div key={m.id} className="p-2.5 rounded-xl bg-ivory border border-sand">
                    <div className="font-bold">{m.stage_label}</div>
                    <div className="text-walnut">{m.expected_date} · <strong className="uppercase">{m.status}</strong></div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* 5. ORDERS */}
      {tab === "orders" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-3">
          <h2 className="font-serif text-2xl font-bold text-espresso">Collective Orders</h2>
          {orders.map((o) => (
            <div key={o.id} className="p-4 rounded-2xl bg-ivory border border-sand flex flex-wrap justify-between items-center gap-3 text-sm">
              <div>
                <div className="font-bold text-espresso">{o.order_code} · {o.title}</div>
                <div className="text-xs text-walnut">Qty {o.quantity} · ₹{o.total_amount?.toLocaleString()} · Due {o.delivery_deadline}</div>
              </div>
              <span className="px-3 py-1 rounded-full bg-white border border-sand text-xs font-bold uppercase text-terracotta">{o.status}</span>
            </div>
          ))}
        </div>
      )}

      {/* 6. REPORTS */}
      {tab === "reports" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
          <h2 className="font-serif text-2xl font-bold text-espresso">Cluster Capacity &amp; Fulfillment Summary</h2>
          <div className="space-y-3">
            {(overview.members || []).map((m: any) => (
              <div key={m.artisan_id} className="space-y-1 text-xs">
                <div className="flex justify-between font-semibold">
                  <span>{m.display_name} ({m.village})</span>
                  <span>{m.weekly_capacity_units} units/wk</span>
                </div>
                <div className="h-2.5 bg-ivory rounded-full overflow-hidden border border-sand/60">
                  <div className="h-full bg-terracotta" style={{ width: `${Math.min(100, m.weekly_capacity_units)}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 7. SETTINGS */}
      {tab === "settings" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-4 max-w-xl">
          <h2 className="font-serif text-2xl font-bold text-espresso">Cooperative Settings</h2>
          <div className="text-sm text-walnut space-y-1">
            <div><strong>Collective:</strong> {overview.cooperative?.name || user?.full_name}</div>
            <div><strong>Cluster Region:</strong> {overview.cooperative?.cluster_region}</div>
            <div><strong>Registration Code:</strong> {overview.cooperative?.registration_code}</div>
          </div>
          <div>
            <label className="block text-xs font-bold uppercase text-walnut mb-1">Interface Language</label>
            <select
              value={lang}
              onChange={(e) => setLang(e.target.value as AppLanguage)}
              className="w-full px-3 py-2.5 rounded-xl border border-sand bg-ivory text-sm font-semibold"
            >
              {SUPPORTED_LANGUAGES.map((opt) => (
                <option key={opt.code} value={opt.code}>{opt.nativeName} ({opt.englishName})</option>
              ))}
            </select>
          </div>
        </div>
      )}
    </DashboardShell>
  );
};
