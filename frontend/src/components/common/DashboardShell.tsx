import React, { useEffect, useState } from "react";
import { Bell, Check, Globe, Menu, X } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { AppLanguage, SUPPORTED_LANGUAGES } from "../../i18n/translations";
import { apiFetch } from "../../lib/api";
import kalaiLogo from "../../assets/kalai-logo.jpg";

export interface NavTab {
  id: string;
  label: string;
  icon: React.ReactNode;
}

interface DashboardShellProps {
  roleTitle: string;
  welcomeHeading: string;
  welcomeSubtext: string;
  tabs: NavTab[];
  activeTab: string;
  onTabChange: (id: string) => void;
  children: React.ReactNode;
}

export const DashboardShell: React.FC<DashboardShellProps> = ({
  roleTitle,
  welcomeHeading,
  welcomeSubtext,
  tabs,
  activeTab,
  onTabChange,
  children,
}) => {
  const { user, lang, setLang, tk } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<any[]>([]);

  const loadNotifs = () => {
    apiFetch<any[]>("/api/notifications").then(setNotifications).catch(() => {});
  };

  useEffect(() => {
    loadNotifs();
  }, [activeTab]);

  const unread = notifications.filter((n) => !n.is_read).length;

  const markAllRead = async () => {
    await apiFetch("/api/notifications/mark-all-read", { method: "POST" });
    loadNotifs();
  };

  return (
    <div className="min-h-screen bg-ivory pt-20 flex">
      {/* Sidebar */}
      <aside
        className={`fixed lg:sticky top-20 left-0 z-30 h-[calc(100vh-5rem)] w-72 shrink-0 bg-cream border-r border-sand flex flex-col justify-between transition-transform duration-200 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
      >
        <div className="p-4 overflow-y-auto space-y-1.5">
          <div className="px-3.5 py-3 mb-3 rounded-2xl bg-espresso text-ivory flex items-center gap-3">
            <img
              src={kalaiLogo}
              alt="KALAI logo"
              className="w-10 h-10 object-contain rounded-xl bg-[#FCF9F2] p-0.5 border border-gold/40 shrink-0"
            />
            <div className="min-w-0">
              <div className="font-serif font-bold tracking-[0.14em] text-sm text-ivory leading-none">KALAI</div>
              <div className="text-[10px] font-bold uppercase tracking-widest text-gold mt-1 truncate">{roleTitle}</div>
              <div className="text-xs text-ivory/85 truncate mt-0.5">{user?.full_name}</div>
            </div>
          </div>
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => {
                onTabChange(tab.id);
                setSidebarOpen(false);
              }}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-left ${
                activeTab === tab.id
                  ? "bg-terracotta text-white shadow-sm"
                  : "text-espresso hover:bg-ivory"
              }`}
            >
              <span className="shrink-0">{tab.icon}</span>
              <span className="truncate">{tab.label}</span>
            </button>
          ))}
        </div>

        <div className="p-4 border-t border-sand space-y-2">
          <label className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-walnut">
            <Globe className="w-3.5 h-3.5 text-terracotta" /> Language
          </label>
          <select
            value={lang}
            onChange={(e) => setLang(e.target.value as AppLanguage)}
            className="w-full py-2 px-3 rounded-xl bg-ivory border border-sand text-xs font-semibold text-espresso focus:outline-none focus:border-terracotta"
            aria-label="Workspace Language"
          >
            {SUPPORTED_LANGUAGES.map((opt) => (
              <option key={opt.code} value={opt.code}>
                {opt.nativeName} · {opt.englishName}
              </option>
            ))}
          </select>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 min-w-0 px-4 sm:px-8 py-6 pb-16">
        <div className="max-w-6xl mx-auto space-y-6">
          {/* Header Banner */}
          <div className="bg-white rounded-3xl border border-sand p-6 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-start gap-3">
              <button
                onClick={() => setSidebarOpen(!sidebarOpen)}
                className="lg:hidden p-2 rounded-xl border border-sand bg-ivory"
                aria-label="Toggle studio menu"
              >
                {sidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>
              <div>
                <h1 className="font-serif text-2xl sm:text-3xl font-bold text-espresso">{welcomeHeading}</h1>
                <p className="text-sm text-walnut mt-1">{welcomeSubtext}</p>
              </div>
            </div>

            <div className="relative flex items-center gap-2">
              <button
                onClick={() => setNotifOpen(!notifOpen)}
                className="relative px-4 py-2 rounded-full bg-cream border border-sand text-sm font-semibold text-espresso hover:border-terracotta inline-flex items-center gap-2"
              >
                <Bell className="w-4 h-4 text-terracotta" />
                {tk("common.alerts")}
                {unread > 0 && (
                  <span className="px-1.5 py-0.5 rounded-full bg-terracotta text-white text-[11px] font-bold">
                    {unread}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 top-12 w-80 sm:w-96 bg-white rounded-2xl border border-sand shadow-2xl z-40 p-4 space-y-3">
                  <div className="flex items-center justify-between border-b border-sand pb-2">
                    <span className="font-serif font-bold text-espresso">{tk("common.alerts")}</span>
                    <button onClick={markAllRead} className="text-xs font-semibold text-terracotta inline-flex items-center gap-1">
                      <Check className="w-3.5 h-3.5" /> Mark all read
                    </button>
                  </div>
                  <div className="max-h-72 overflow-y-auto space-y-2">
                    {notifications.length === 0 ? (
                      <p className="text-xs text-walnut py-4 text-center">No notifications yet.</p>
                    ) : (
                      notifications.map((n) => (
                        <div key={n.id} className={`p-3 rounded-xl border text-xs ${n.is_read ? "bg-ivory/50 border-sand/60" : "bg-cream border-gold"}`}>
                          <div className="font-bold text-espresso">{lang === "ta" && n.title_ta ? n.title_ta : n.title_en}</div>
                          <div className="text-walnut mt-1">{lang === "ta" && n.body_ta ? n.body_ta : n.body_en}</div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>

          {children}
        </div>
      </main>
    </div>
  );
};
