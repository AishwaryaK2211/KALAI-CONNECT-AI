import React, { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Bell, Globe, LogOut, Menu, Shield, Sparkles, X } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { apiFetch } from "../../lib/api";

export const Navbar: React.FC = () => {
  const { user, lang, setLang, logout, t } = useAuth();
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const location = useLocation();
  const navigate = useNavigate();

  const isHome = location.pathname === "/";

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 36);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (!user) {
      setUnreadCount(0);
      return;
    }
    apiFetch<any[]>("/api/notifications")
      .then((rows) => setUnreadCount(rows.filter((r) => !r.is_read).length))
      .catch(() => {});
  }, [user, location.pathname]);

  const dashboardPath = user
    ? user.role === "artisan"
      ? "/artisan"
      : user.role === "buyer"
      ? "/buyer"
      : user.role === "cooperative"
      ? "/cooperative"
      : "/admin"
    : "/auth";

  const transparentHero = isHome && !scrolled && !mobileOpen;

  const navLinks = [
    { to: "/", label: t("Home", "முகப்பு") },
    { to: "/marketplace", label: t("Explore Crafts", "கைவினைப் பொருட்கள்") },
    { to: "/artisans", label: t("Discover Artisans", "கலைஞர்கள்") },
    { to: "/#how-it-works", label: t("How It Works", "செயல்முறை") },
    { to: "/heritage", label: t("Heritage Stories", "பாரம்பரியக் கதைகள்") },
    { to: "/#about", label: t("About", "எங்களைப் பற்றி") },
  ];

  return (
    <header
      className={`fixed top-0 inset-x-0 z-50 transition-all duration-300 ${
        transparentHero
          ? "bg-gradient-to-b from-espresso/75 via-espresso/40 to-transparent text-ivory"
          : "bg-ivory/95 backdrop-blur-md text-espresso border-b border-sand shadow-sm"
      }`}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="h-18 py-3 flex items-center justify-between gap-4">
          {/* Brand */}
          <Link to="/" className="flex items-center gap-3 group">
            <div className="w-10 h-10 rounded-xl bg-terracotta text-white flex items-center justify-center shadow-loom font-serif font-bold text-lg">
              கலை
            </div>
            <div>
              <div className="font-serif font-bold tracking-wide text-lg leading-none">
                KALAI CONNECT <span className={transparentHero ? "text-gold" : "text-terracotta"}>AI</span>
              </div>
              <div className={`text-[11px] tracking-wider uppercase mt-0.5 ${transparentHero ? "text-ivory/80" : "text-walnut"}`}>
                {t("Production & Trust Layer", "உற்பத்தி மற்றும் நம்பிக்கை தளம்")}
              </div>
            </div>
          </Link>

          {/* Desktop Navigation */}
          <nav className="hidden lg:flex items-center gap-6 text-sm font-medium">
            {navLinks.map((lnk) => (
              <a
                key={lnk.to}
                href={lnk.to}
                onClick={(e) => {
                  if (!lnk.to.includes("#")) {
                    e.preventDefault();
                    navigate(lnk.to);
                  }
                }}
                className={`transition-colors hover:text-terracotta ${
                  transparentHero ? "text-ivory/90 hover:text-gold" : "text-espresso/90"
                }`}
              >
                {lnk.label}
              </a>
            ))}
          </nav>

          {/* Actions */}
          <div className="hidden lg:flex items-center gap-3">
            <button
              onClick={() => setLang(lang === "en" ? "ta" : "en")}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold border transition-colors ${
                transparentHero
                  ? "border-ivory/35 text-ivory hover:bg-ivory/15"
                  : "border-sand bg-cream text-espresso hover:border-terracotta"
              }`}
              title="Switch Language / மொழி மாற்றம்"
            >
              <Globe className="w-3.5 h-3.5 text-gold" />
              {lang === "en" ? "தமிழ் / EN" : "EN / தமிழ்"}
            </button>

            {user ? (
              <>
                <Link
                  to={dashboardPath}
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-terracotta text-white text-sm font-semibold hover:bg-walnut transition-colors shadow-loom"
                >
                  {user.role === "admin" ? <Shield className="w-4 h-4" /> : <Sparkles className="w-4 h-4" />}
                  {user.role === "admin"
                    ? t("Admin Console", "நிர்வாகம்")
                    : t("Open Studio", "ஸ்டுடியோ")}
                  {unreadCount > 0 && (
                    <span className="ml-1 px-1.5 py-0.5 text-[10px] rounded-full bg-gold text-espresso font-bold">
                      {unreadCount}
                    </span>
                  )}
                </Link>
                <button
                  onClick={() => {
                    logout();
                    navigate("/");
                  }}
                  className={`p-2 rounded-full border transition-colors ${
                    transparentHero ? "border-ivory/30 text-ivory hover:bg-ivory/10" : "border-sand text-walnut hover:bg-cream"
                  }`}
                  title="Logout"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/auth"
                  className={`px-4 py-2 rounded-full text-sm font-semibold border transition-colors ${
                    transparentHero
                      ? "border-ivory/40 text-ivory hover:bg-ivory/15"
                      : "border-espresso/20 text-espresso hover:bg-cream"
                  }`}
                >
                  {t("Login", "உள்நுழைக")}
                </Link>
                <Link
                  to="/auth?mode=register"
                  className="px-4 py-2 rounded-full bg-terracotta text-white text-sm font-semibold hover:bg-walnut transition-colors shadow-loom"
                >
                  {t("Join Community", "இணையுங்கள்")}
                </Link>
              </>
            )}
          </div>

          {/* Mobile Toggle */}
          <button
            className="lg:hidden p-2 rounded-lg border border-sand/40"
            onClick={() => setMobileOpen(!mobileOpen)}
            aria-label="Toggle Menu"
          >
            {mobileOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>

        {/* Mobile Drawer */}
        {mobileOpen && (
          <div className="lg:hidden pb-5 pt-2 border-t border-sand/40 space-y-3 bg-ivory text-espresso rounded-b-2xl px-2">
            <div className="flex flex-col gap-2">
              {navLinks.map((lnk) => (
                <Link
                  key={lnk.to}
                  to={lnk.to}
                  onClick={() => setMobileOpen(false)}
                  className="px-3 py-2 rounded-lg hover:bg-cream font-medium"
                >
                  {lnk.label}
                </Link>
              ))}
            </div>
            <div className="flex items-center gap-2 pt-2 border-t border-sand">
              <button
                onClick={() => setLang(lang === "en" ? "ta" : "en")}
                className="px-3 py-2 rounded-lg bg-cream text-xs font-semibold border border-sand"
              >
                {lang === "en" ? "தமிழ்" : "English"}
              </button>
              {user ? (
                <>
                  <Link
                    to={dashboardPath}
                    onClick={() => setMobileOpen(false)}
                    className="flex-1 text-center px-4 py-2 rounded-lg bg-terracotta text-white font-semibold text-sm"
                  >
                    {t("Open Studio", "ஸ்டுடியோ")}
                  </Link>
                  <button
                    onClick={() => {
                      logout();
                      setMobileOpen(false);
                      navigate("/");
                    }}
                    className="px-3 py-2 rounded-lg border border-sand text-sm"
                  >
                    {t("Logout", "வெளியேறு")}
                  </button>
                </>
              ) : (
                <>
                  <Link
                    to="/auth"
                    onClick={() => setMobileOpen(false)}
                    className="flex-1 text-center px-3 py-2 rounded-lg border border-sand text-sm font-semibold"
                  >
                    {t("Login", "உள்நுழைக")}
                  </Link>
                  <Link
                    to="/auth?mode=register"
                    onClick={() => setMobileOpen(false)}
                    className="flex-1 text-center px-3 py-2 rounded-lg bg-terracotta text-white text-sm font-semibold"
                  >
                    {t("Join", "இணைய")}
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </header>
  );
};
