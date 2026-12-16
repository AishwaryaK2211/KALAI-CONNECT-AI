import React, { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ChevronDown, Globe, LogOut, Menu, Shield, Sparkles, X } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { AppLanguage, SUPPORTED_LANGUAGES } from "../../i18n/translations";
import { apiFetch } from "../../lib/api";
import kalaiLogo from "../../assets/kalai-logo.jpg";

export const Navbar: React.FC = () => {
  const { user, lang, setLang, logout, tk } = useAuth();
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [langMenuOpen, setLangMenuOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const location = useLocation();
  const navigate = useNavigate();

  const isHome = location.pathname === "/";
  const currentLangObj = SUPPORTED_LANGUAGES.find((l) => l.code === lang) || SUPPORTED_LANGUAGES[0];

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
    { to: "/", label: tk("nav.home") },
    { to: "/marketplace", label: tk("nav.crafts") },
    { to: "/artisans", label: tk("nav.artisans") },
    { to: "/#how-it-works", label: tk("nav.howItWorks") },
    { to: "/heritage", label: tk("nav.heritage") },
    { to: "/#about", label: tk("nav.about") },
  ];

  return (
    <header
      className={`fixed top-0 inset-x-0 z-50 transition-all duration-300 ${
        transparentHero
          ? "bg-gradient-to-b from-espresso/80 via-espresso/45 to-transparent text-ivory"
          : "bg-ivory/95 backdrop-blur-md text-espresso border-b border-sand shadow-sm"
      }`}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="h-20 flex items-center justify-between gap-4">
          {/* Brand */}
          <Link to="/" className="flex items-center gap-3 group shrink-0">
            <img
              src={kalaiLogo}
              alt="KALAI logo"
              className="w-11 h-11 object-contain rounded-xl bg-[#FCF9F2] p-0.5 border border-gold/40 shadow-sm shrink-0"
            />
            <div className="flex flex-col justify-center">
              <div className="font-serif font-bold tracking-[0.14em] text-xl leading-none">
                KALAI
              </div>
              <div className={`text-[10px] tracking-[0.16em] uppercase mt-1 leading-none ${transparentHero ? "text-ivory/80" : "text-walnut"}`}>
                Artisan Commerce &amp; Heritage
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
                className={`transition-colors whitespace-nowrap ${
                  transparentHero ? "text-ivory/90 hover:text-gold" : "text-espresso/90 hover:text-terracotta"
                }`}
              >
                {lnk.label}
              </a>
            ))}
          </nav>

          {/* Actions */}
          <div className="hidden lg:flex items-center gap-3 shrink-0">
            {/* 12-Language Selector Dropdown */}
            <div className="relative">
              <button
                onClick={() => setLangMenuOpen(!langMenuOpen)}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold border transition-colors ${
                  transparentHero
                    ? "border-ivory/35 text-ivory hover:bg-ivory/15"
                    : "border-sand bg-cream text-espresso hover:border-terracotta"
                }`}
                aria-label="Select Language"
              >
                <Globe className="w-3.5 h-3.5 text-gold" />
                <span>{currentLangObj.nativeName}</span>
                <ChevronDown className="w-3.5 h-3.5 opacity-70" />
              </button>

              {langMenuOpen && (
                <div
                  onMouseLeave={() => setLangMenuOpen(false)}
                  className="absolute right-0 mt-2 w-60 bg-white rounded-2xl border border-sand shadow-2xl p-2 grid grid-cols-1 max-h-80 overflow-y-auto z-50 text-espresso"
                >
                  <div className="px-3 py-1.5 text-[10px] font-bold uppercase tracking-wider text-walnut border-b border-sand/60 mb-1">
                    Regional Languages
                  </div>
                  {SUPPORTED_LANGUAGES.map((opt) => (
                    <button
                      key={opt.code}
                      onClick={() => {
                        setLang(opt.code as AppLanguage);
                        setLangMenuOpen(false);
                      }}
                      className={`px-3 py-2 rounded-xl text-left text-xs flex items-center justify-between transition-colors ${
                        lang === opt.code ? "bg-terracotta text-white font-bold" : "hover:bg-ivory"
                      }`}
                    >
                      <span>{opt.nativeName}</span>
                      <span className={`text-[11px] ${lang === opt.code ? "text-white/85" : "text-walnut"}`}>
                        {opt.englishName}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>

            {user ? (
              <>
                <Link
                  to={dashboardPath}
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-terracotta text-white text-sm font-semibold hover:bg-walnut transition-colors shadow-loom"
                >
                  {user.role === "admin" ? <Shield className="w-4 h-4" /> : <Sparkles className="w-4 h-4" />}
                  {user.role === "admin" ? tk("nav.admin") : tk("nav.studio")}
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
                  title={tk("nav.logout")}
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
                  {tk("nav.login")}
                </Link>
                <Link
                  to="/auth?mode=register"
                  className="px-4 py-2 rounded-full bg-terracotta text-white text-sm font-semibold hover:bg-walnut transition-colors shadow-loom"
                >
                  {tk("nav.join")}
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
          <div className="lg:hidden pb-5 pt-2 border-t border-sand/40 space-y-3 bg-ivory text-espresso rounded-b-2xl px-3 shadow-xl">
            <div className="flex flex-col gap-1">
              {navLinks.map((lnk) => (
                <Link
                  key={lnk.to}
                  to={lnk.to}
                  onClick={() => setMobileOpen(false)}
                  className="px-3 py-2 rounded-lg hover:bg-cream font-medium text-sm"
                >
                  {lnk.label}
                </Link>
              ))}
            </div>
            <div className="pt-2 border-t border-sand space-y-2">
              <select
                value={lang}
                onChange={(e) => setLang(e.target.value as AppLanguage)}
                className="w-full px-3 py-2 rounded-xl bg-white border border-sand text-xs font-semibold"
                aria-label="Select Language"
              >
                {SUPPORTED_LANGUAGES.map((opt) => (
                  <option key={opt.code} value={opt.code}>
                    {opt.nativeName} ({opt.englishName})
                  </option>
                ))}
              </select>
              <div className="flex items-center gap-2">
                {user ? (
                  <>
                    <Link
                      to={dashboardPath}
                      onClick={() => setMobileOpen(false)}
                      className="flex-1 text-center px-4 py-2 rounded-full bg-terracotta text-white font-semibold text-sm"
                    >
                      {tk("nav.studio")}
                    </Link>
                    <button
                      onClick={() => {
                        logout();
                        setMobileOpen(false);
                        navigate("/");
                      }}
                      className="px-4 py-2 rounded-full border border-sand text-sm"
                    >
                      {tk("nav.logout")}
                    </button>
                  </>
                ) : (
                  <>
                    <Link
                      to="/auth"
                      onClick={() => setMobileOpen(false)}
                      className="flex-1 text-center px-3 py-2 rounded-full border border-sand text-sm font-semibold"
                    >
                      {tk("nav.login")}
                    </Link>
                    <Link
                      to="/auth?mode=register"
                      onClick={() => setMobileOpen(false)}
                      className="flex-1 text-center px-3 py-2 rounded-full bg-terracotta text-white text-sm font-semibold"
                    >
                      {tk("nav.join")}
                    </Link>
                  </>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </header>
  );
};
