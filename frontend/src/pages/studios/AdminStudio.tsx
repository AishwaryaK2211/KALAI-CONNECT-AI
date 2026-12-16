import React, { useEffect, useState } from "react";
import { Activity, AlertCircle, BarChart3, CheckCircle2, FileSearch, Users } from "lucide-react";
import { DashboardShell, NavTab } from "../../components/common/DashboardShell";
import { apiFetch } from "../../lib/api";
import { AchievementReviewPanel, MarketPricePanel, openPrivateDocument } from "../../components/kalai/AdminPanels";
import { Coins } from "lucide-react";

export const AdminStudio: React.FC = () => {
  const [tab, setTab] = useState("overview");
  const [analytics, setAnalytics] = useState<any | null>(null);
  const [verifQueue, setVerifQueue] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [disputes, setDisputes] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [toast, setToast] = useState("");

  const notify = (m: string) => {
    setToast(m);
    setTimeout(() => setToast(""), 4000);
  };

  const loadAll = async () => {
    try {
      const [an, vq, us, dp, al] = await Promise.all([
        apiFetch<any>("/api/admin/analytics"),
        apiFetch<any[]>("/api/admin/verification-queue"),
        apiFetch<any[]>("/api/admin/users"),
        apiFetch<any[]>("/api/admin/disputes"),
        apiFetch<any[]>("/api/admin/audit-logs"),
      ]);
      setAnalytics(an);
      setVerifQueue(vq);
      setUsers(us);
      setDisputes(dp);
      setLogs(al);
    } catch {
      // handled
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const tabs: NavTab[] = [
    { id: "overview", label: "Platform Analytics", icon: <BarChart3 className="w-4 h-4" /> },
    { id: "verification", label: "Verification Queue", icon: <CheckCircle2 className="w-4 h-4" /> },
    { id: "users", label: "User Directory", icon: <Users className="w-4 h-4" /> },
    { id: "disputes", label: "Disputes & Moderation", icon: <AlertCircle className="w-4 h-4" /> },
    { id: "audit", label: "Audit Logs & Config", icon: <Activity className="w-4 h-4" /> },
    { id: "market", label: "Market Prices", icon: <Coins className="w-4 h-4" /> },
  ];

  const metrics = analytics?.metrics || {};

  return (
    <DashboardShell
      roleTitle="Governance Workspace"
      welcomeHeading="Platform Governance & Verification Officer"
      welcomeSubtext="Live database metrics, artisan verification review, claim-level evidence oversight, and tamper-evident audit logs."
      tabs={tabs}
      activeTab={tab}
      onTabChange={setTab}
    >
      {toast && <div className="p-4 rounded-2xl bg-espresso text-gold text-sm font-medium">{toast}</div>}

      {tab === "overview" && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-4">
            {[
              { k: "Registered Artisans", v: metrics.registered_artisans },
              { k: "Verified Artisans", v: metrics.verified_artisans },
              { k: "Buyers", v: metrics.buyers },
              { k: "Cooperatives", v: metrics.cooperatives },
              { k: "Products", v: metrics.products },
              { k: "Enquiries", v: metrics.enquiries },
              { k: "Confirmed Orders", v: metrics.confirmed_orders },
              { k: "Completed Orders", v: metrics.completed_orders },
              { k: "Bulk Collabs", v: metrics.collaborations },
              { k: "Open Disputes", v: metrics.open_disputes },
            ].map((m) => (
              <div key={m.k} className="bg-white rounded-2xl border border-sand p-4">
                <div className="text-xs text-walnut">{m.k}</div>
                <div className="font-serif text-2xl font-bold text-espresso mt-1">{m.v ?? 0}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-white rounded-3xl border border-sand p-6 space-y-3">
              <h3 className="font-serif text-xl font-bold text-espresso">Craft Category Distribution</h3>
              {(analytics?.charts?.craft_distribution || []).map((c: any) => (
                <div key={c.category} className="space-y-1 text-xs">
                  <div className="flex justify-between font-semibold"><span>{c.category}</span><span>{c.count}</span></div>
                  <div className="h-2.5 bg-ivory rounded-full overflow-hidden">
                    <div className="h-full bg-terracotta" style={{ width: `${Math.min(100, c.count * 25)}%` }} />
                  </div>
                </div>
              ))}
            </div>
            <div className="bg-white rounded-3xl border border-sand p-6 space-y-3">
              <h3 className="font-serif text-xl font-bold text-espresso">System Integration Status</h3>
              {Object.entries(analytics?.integrations || {}).map(([name, info]: [string, any]) => (
                <div key={name} className="flex justify-between items-center text-xs p-2.5 rounded-xl bg-ivory border border-sand">
                  <span className="font-bold uppercase text-espresso">{name.replace("_", " ")}</span>
                  <span className={`px-2.5 py-0.5 rounded-full font-semibold ${info.status === "configured" || info.status === "browser_ready" ? "bg-sage text-espresso" : "bg-amber-100 text-walnut"}`}>
                    {info.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === "verification" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
          <h2 className="font-serif text-2xl font-bold text-espresso">Artisan Verification Queue</h2>
          {verifQueue.map((v) => (
            <div key={v.id} className="p-4 rounded-2xl bg-ivory border border-sand flex flex-wrap justify-between items-center gap-4">
              <div className="space-y-1 text-xs">
                <div className="font-bold text-sm text-espresso">{v.artisan_name} ({v.village}) — {v.primary_craft}</div>
                <div className="text-walnut">Document: <strong>{v.document_type}</strong> · {v.notes}</div>
                <button
                  type="button"
                  onClick={() => openPrivateDocument(v.document_view_path || v.document_url).catch((e) => notify(e.message))}
                  className="text-terracotta font-semibold underline inline-flex items-center gap-1"
                >
                  <FileSearch className="w-3.5 h-3.5" /> Inspect Evidence File
                </button>
              </div>
              <div className="flex items-center gap-2">
                <span className="px-3 py-1 rounded-full bg-white border border-sand text-xs font-bold uppercase">{v.status}</span>
                {(v.status === "pending" || v.status === "needs_info") && (
                  <>
                    <button
                      onClick={async () => {
                        await apiFetch(`/api/admin/verification-queue/${v.id}/decide`, {
                          method: "POST",
                          body: JSON.stringify({ status: "approved", reviewer_notes: "Approved by Officer" }),
                        });
                        loadAll();
                        notify("Artisan verified!");
                      }}
                      className="px-4 py-1.5 rounded-full bg-olive text-white text-xs font-semibold"
                    >
                      Approve
                    </button>
                    <button
                      onClick={async () => {
                        const note = window.prompt("What additional information is needed from the artisan?");
                        if (!note) return;
                        await apiFetch(`/api/admin/verification-queue/${v.id}/decide`, {
                          method: "POST",
                          body: JSON.stringify({ status: "needs_info", reviewer_notes: note }),
                        });
                        loadAll();
                      }}
                      className="px-4 py-1.5 rounded-full bg-gold text-espresso text-xs font-semibold"
                    >
                      Need more info
                    </button>
                    <button
                      onClick={async () => {
                        const note = window.prompt("Reason for rejection (shared with the artisan):", "Clearer workshop evidence needed");
                        if (!note) return;
                        await apiFetch(`/api/admin/verification-queue/${v.id}/decide`, {
                          method: "POST",
                          body: JSON.stringify({ status: "rejected", reviewer_notes: note }),
                        });
                        loadAll();
                      }}
                      className="px-4 py-1.5 rounded-full bg-terracotta text-white text-xs font-semibold"
                    >
                      Reject
                    </button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "users" && (
        <div className="bg-white rounded-3xl border border-sand p-6 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-sand text-walnut uppercase">
                <th className="py-2">Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Language</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sand/60">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5 font-semibold text-espresso">{u.full_name}</td>
                  <td>{u.email}</td>
                  <td className="uppercase font-bold text-terracotta">{u.role}</td>
                  <td>{u.preferred_language}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "disputes" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-3">
          <h2 className="font-serif text-2xl font-bold text-espresso">Disputes &amp; Reports</h2>
          {disputes.length === 0 ? (
            <p className="text-sm text-walnut">No open disputes at the moment.</p>
          ) : (
            disputes.map((d) => (
              <div key={d.id} className="p-4 rounded-2xl bg-ivory border border-sand text-xs flex justify-between items-center">
                <div>
                  <div className="font-bold text-sm">{d.reason}</div>
                  <div className="text-walnut">{d.details}</div>
                </div>
                <button
                  onClick={async () => {
                    await apiFetch(`/api/admin/disputes/${d.id}/resolve`, {
                      method: "POST",
                      body: JSON.stringify({ status: "resolved", resolution_notes: "Resolved by officer" }),
                    });
                    loadAll();
                  }}
                  className="px-4 py-1.5 rounded-full bg-espresso text-ivory font-semibold"
                >
                  Resolve
                </button>
              </div>
            ))
          )}
        </div>
      )}

      {tab === "market" && <MarketPricePanel />}
      {tab === "verification" && <AchievementReviewPanel />}

      {tab === "audit" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-2">
          <h2 className="font-serif text-2xl font-bold text-espresso mb-3">Tamper-Evident Audit Log</h2>
          {logs.map((l) => (
            <div key={l.id} className="p-3 rounded-xl bg-ivory border border-sand text-xs flex flex-wrap justify-between gap-2">
              <div>
                <span className="font-bold text-terracotta uppercase">{l.actor_role}</span> ·{" "}
                <span className="font-semibold text-espresso">{l.action}</span> ({l.entity_type} #{l.entity_id})
              </div>
              <div className="text-walnut">{new Date(l.created_at).toLocaleString()}</div>
            </div>
          ))}
        </div>
      )}
    </DashboardShell>
  );
};
