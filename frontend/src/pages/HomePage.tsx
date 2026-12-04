import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowRight,
  Award,
  BookOpen,
  Calendar,
  CheckCircle2,
  ChevronDown,
  Layers,
  Mic,
  QrCode,
  ShieldCheck,
  Sliders,
  Sparkles,
  TrendingUp,
  Users,
} from "lucide-react";
import weaverHero from "../assets/heritage/weaver_loom.jpg";
import collectiveImg from "../assets/heritage/collective_embroidery.jpg";
import patronImg from "../assets/heritage/heritage_patron.jpg";
import {
  CollectiveOrderDoodle,
  EmbroideryArtisanDoodle,
  HandloomWeaverDoodle,
  HeritageNarratorDoodle,
  MetalCraftDoodle,
  PotterWheelDoodle,
  ProductInspectionDoodle,
  RuralWomenCollabDoodle,
  VoiceListingDoodle,
  WomanSareeWeaverDoodle,
  WoodCarverDoodle,
} from "../components/illustrations/ArtisanDoodles";
import { DemoBadge, EvidenceBadge } from "../components/common/Badges";
import { Footer } from "../components/common/Footer";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";

export const HomePage: React.FC = () => {
  const { t } = useAuth();
  const navigate = useNavigate();
  const [products, setProducts] = useState<any[]>([]);
  const [artisans, setArtisans] = useState<any[]>([]);

  useEffect(() => {
    apiFetch<any[]>("/api/marketplace/products").then((d) => setProducts(d.slice(0, 4))).catch(() => {});
    apiFetch<any[]>("/api/marketplace/artisans").then((d) => setArtisans(d.slice(0, 4))).catch(() => {});
  }, []);

  return (
    <div className="min-h-screen bg-ivory text-espresso overflow-x-hidden">
      {/* 1. CINEMATIC HERO SECTION */}
      <section className="relative min-h-[92vh] flex items-center pt-20 pb-16 bg-espresso text-ivory overflow-hidden">
        {/* Background heritage workshop illustration with slow editorial zoom */}
        <motion.div
          initial={{ scale: 1.08, opacity: 0.7 }}
          animate={{ scale: 1.0, opacity: 1 }}
          transition={{ duration: 1.8, ease: "easeOut" }}
          className="absolute inset-0"
        >
          <img
            src={weaverHero}
            alt="Traditional Indian handloom weaver operating a wooden loom"
            className="w-full h-full object-cover object-center opacity-40 sepia-[.25]"
          />
          <div className="absolute inset-0 bg-gradient-to-r from-espresso via-espresso/85 to-espresso/45" />
          <div className="absolute inset-0 bg-gradient-to-t from-espresso via-transparent to-espresso/60" />
        </motion.div>

        {/* Subtle golden workshop dust motes */}
        <div className="absolute inset-0 pointer-events-none overflow-hidden">
          {[15, 32, 54, 72, 86].map((left, i) => (
            <motion.span
              key={i}
              className="absolute w-1.5 h-1.5 rounded-full bg-gold/45"
              style={{ left: `${left}%`, top: `${20 + i * 13}%` }}
              animate={{ y: [-12, 16, -12], opacity: [0.2, 0.75, 0.2] }}
              transition={{ duration: 5 + i, repeat: Infinity, ease: "easeInOut" }}
            />
          ))}
        </div>

        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            <div className="lg:col-span-7 space-y-6">
              <motion.div
                initial={{ opacity: 0, y: 18 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7 }}
                className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-gold/20 border border-gold/45 text-gold text-xs font-semibold tracking-[0.18em] uppercase"
              >
                <Sparkles className="w-3.5 h-3.5" />
                {t("CELEBRATING INDIA'S LIVING CRAFT HERITAGE", "இந்தியாவின் வாழும் கைவினைப் பாரம்பரியம்")}
              </motion.div>

              <motion.h1
                initial={{ opacity: 0, y: 22 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.85, delay: 0.1 }}
                className="font-serif text-4xl sm:text-5xl lg:text-6xl font-bold leading-[1.12] text-ivory"
              >
                {t("Every Thread Has a Story.", "ஒவ்வொரு நூலிலும் ஒரு கதை.")}
                <br />
                <span className="text-gold italic font-semibold">
                  {t("Every Artisan Has a Legacy.", "ஒவ்வொரு கலைஞருக்கும் ஒரு பாரம்பரியம்.")}
                </span>
              </motion.h1>

              <motion.p
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.85, delay: 0.2 }}
                className="text-base sm:text-lg text-ivory/85 max-w-2xl leading-relaxed"
              >
                {t(
                  "Connecting India's skilled artisans to a world of opportunity through intelligent technology, transparent commerce, and collective craftsmanship. We don't just help artisans list products — we help them make promises they can keep.",
                  "குரல் வழி தொழில்நுட்பம், வெளிப்படையான விலை நிர்ணயம் மற்றும் கூட்டு உற்பத்தி மூலம் இந்தியக் கலைஞர்களை உலக சந்தையுடன் இணைக்கும் தளம்."
                )}
              </motion.p>

              <motion.div
                initial={{ opacity: 0, y: 18 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.8, delay: 0.3 }}
                className="flex flex-wrap items-center gap-4 pt-2"
              >
                <Link
                  to="/artisans"
                  className="inline-flex items-center gap-2 px-7 py-3.5 rounded-full bg-terracotta text-white font-semibold text-base hover:bg-gold hover:text-espresso transition-all shadow-loom"
                >
                  {t("Explore Artisans", "கலைஞர்களைக் காண்க")}
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <Link
                  to="/auth?mode=register&role=artisan"
                  className="inline-flex items-center gap-2 px-7 py-3.5 rounded-full border-2 border-gold/60 text-ivory font-semibold text-base hover:bg-gold/15 transition-all"
                >
                  {t("Join as an Artisan", "கலைஞராக இணைய")}
                </Link>
              </motion.div>

              <div className="pt-4 flex flex-wrap gap-6 text-xs text-ivory/75 border-t border-ivory/15">
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-gold" /> GAVS Tech4Bharat · Problem Statement 7.1
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Mic className="w-4 h-4 text-gold" /> Tamil &amp; English Voice-First
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-gold" /> Artisan in Control Gate
                </span>
              </div>
            </div>

            {/* Layered Editorial Framed Artwork */}
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 1.0, delay: 0.25 }}
              className="lg:col-span-5 hidden lg:block"
            >
              <div className="relative rounded-3xl overflow-hidden border-2 border-gold/40 shadow-2xl bg-cream/10 p-3 backdrop-blur-sm">
                <img
                  src={weaverHero}
                  alt="Tamil handloom weaver with wooden shuttle and yarn spools"
                  className="w-full h-[460px] object-cover rounded-2xl"
                />
                <div className="absolute bottom-6 left-6 right-6 bg-espresso/90 border border-gold/40 rounded-2xl p-4 text-ivory">
                  <div className="text-[11px] uppercase tracking-widest text-gold font-semibold">
                    KALAI (கலை) · PRODUCTION &amp; TRUST LAYER
                  </div>
                  <div className="text-sm font-medium mt-1">
                    “A buyer requirement becomes a cost-safe, capacity-aware, multi-artisan commitment.”
                  </div>
                </div>
              </div>
            </motion.div>
          </div>
        </div>

        <a
          href="#roles"
          className="absolute bottom-5 left-1/2 -translate-x-1/2 text-gold/80 hover:text-gold flex flex-col items-center text-xs tracking-widest uppercase"
        >
          <span>Scroll</span>
          <ChevronDown className="w-5 h-5 animate-bounce mt-0.5" />
        </a>
      </section>

      {/* 2. THREE ROLE ENTRY CARDS */}
      <section id="roles" className="py-20 bg-ivory heritage-paper-texture">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-14">
            <span className="text-xs font-bold tracking-[0.2em] uppercase text-terracotta">
              {t("THREE WORKSPACES · ONE TRUSTED RECORD", "மூன்று தளங்கள் · ஒரே நம்பகமான பதிவு")}
            </span>
            <h2 className="font-serif text-3xl sm:text-4xl font-bold text-espresso mt-2">
              {t("One Heritage. Three Ways to Connect.", "ஒரே பாரம்பரியம். இணைய மூன்று வழிகள்.")}
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {/* ARTISAN CARD */}
            <motion.div
              whileHover={{ y: -6 }}
              className="bg-white rounded-3xl border border-sand p-7 shadow-heritage flex flex-col justify-between group"
            >
              <div>
                <div className="flex items-center justify-between mb-4">
                  <span className="px-3 py-1 rounded-full bg-cream text-terracotta text-xs font-bold uppercase tracking-wider">
                    Artisan / Weaver
                  </span>
                  <span className="text-xs text-walnut font-tamil">கலைஞர்</span>
                </div>
                <div className="bg-ivory rounded-2xl p-4 mb-5 flex items-center justify-center border border-sand/60">
                  <HandloomWeaverDoodle className="w-40 h-36" />
                </div>
                <h3 className="font-serif text-2xl font-bold text-espresso">Create &amp; Grow</h3>
                <p className="text-sm text-walnut mt-2 leading-relaxed">
                  Bring your craftsmanship online in Tamil or English, protect your margins with Profit Guardian,
                  manage your Capacity Calendar, and preserve your legacy.
                </p>
              </div>
              <button
                onClick={() => navigate("/auth?role=artisan")}
                className="mt-6 w-full inline-flex items-center justify-center gap-2 px-5 py-3 rounded-full bg-terracotta text-white font-semibold hover:bg-walnut transition-colors"
              >
                Enter Artisan Studio <ArrowRight className="w-4 h-4" />
              </button>
            </motion.div>

            {/* BUYER CARD */}
            <motion.div
              whileHover={{ y: -6 }}
              className="bg-white rounded-3xl border border-sand p-7 shadow-heritage flex flex-col justify-between group"
            >
              <div>
                <div className="flex items-center justify-between mb-4">
                  <span className="px-3 py-1 rounded-full bg-cream text-espresso text-xs font-bold uppercase tracking-wider">
                    Buyer / Designer
                  </span>
                  <span className="text-xs text-walnut font-tamil">வாங்குபவர்</span>
                </div>
                <div className="bg-ivory rounded-2xl overflow-hidden mb-5 h-44 border border-sand/60 relative">
                  <img
                    src={patronImg}
                    alt="Buyer inspecting handcrafted heritage textile with artisan"
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                  />
                </div>
                <h3 className="font-serif text-2xl font-bold text-espresso">Discover &amp; Source</h3>
                <p className="text-sm text-walnut mt-2 leading-relaxed">
                  Explore authentic crafts with Claim-Level Craft Passports, simulate orders in the What-If Order
                  Studio, and source custom or bulk requirements directly.
                </p>
              </div>
              <button
                onClick={() => navigate("/auth?role=buyer")}
                className="mt-6 w-full inline-flex items-center justify-center gap-2 px-5 py-3 rounded-full bg-espresso text-ivory font-semibold hover:bg-terracotta transition-colors"
              >
                Explore Marketplace <ArrowRight className="w-4 h-4" />
              </button>
            </motion.div>

            {/* COOPERATIVE CARD */}
            <motion.div
              whileHover={{ y: -6 }}
              className="bg-white rounded-3xl border border-sand p-7 shadow-heritage flex flex-col justify-between group"
            >
              <div>
                <div className="flex items-center justify-between mb-4">
                  <span className="px-3 py-1 rounded-full bg-sage text-espresso text-xs font-bold uppercase tracking-wider">
                    Cooperative / Collective
                  </span>
                  <span className="text-xs text-walnut font-tamil">கூட்டமைப்பு</span>
                </div>
                <div className="bg-ivory rounded-2xl overflow-hidden mb-5 h-44 border border-sand/60 relative">
                  <img
                    src={collectiveImg}
                    alt="Rural women artisans collaborating on collective embroidery"
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                  />
                </div>
                <h3 className="font-serif text-2xl font-bold text-espresso">Collaborate &amp; Create</h3>
                <p className="text-sm text-walnut mt-2 leading-relaxed">
                  Pool verified artisans across villages, allocate 1,000+ unit bulk orders based on open capacity,
                  track milestones, and issue consolidated quotations.
                </p>
              </div>
              <button
                onClick={() => navigate("/auth?role=cooperative")}
                className="mt-6 w-full inline-flex items-center justify-center gap-2 px-5 py-3 rounded-full bg-walnut text-ivory font-semibold hover:bg-terracotta transition-colors"
              >
                Enter Collective Studio <ArrowRight className="w-4 h-4" />
              </button>
            </motion.div>
          </div>
        </div>
      </section>

      {/* 3. CRAFT CATEGORY SHOWCASE (with Hand-Drawn Artisan Doodles) */}
      <section className="py-16 bg-cream border-y border-sand">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-10">
            <div>
              <span className="text-xs font-bold tracking-[0.2em] uppercase text-terracotta">Living Craft Clusters</span>
              <h2 className="font-serif text-3xl font-bold text-espresso mt-1">
                Hands That Shape India’s Heritage
              </h2>
            </div>
            <Link to="/marketplace" className="text-sm font-semibold text-terracotta hover:underline inline-flex items-center gap-1">
              Browse Full Catalog <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
            {[
              { name: "Handloom Sarees", ta: "கைத்தறி", Doodle: WomanSareeWeaverDoodle },
              { name: "Embroidered Bags", ta: "பூத்தையல்", Doodle: EmbroideryArtisanDoodle },
              { name: "Terracotta Pottery", ta: "மண்பாண்டம்", Doodle: PotterWheelDoodle },
              { name: "Wood Carving", ta: "மரச்சிற்பம்", Doodle: WoodCarverDoodle },
              { name: "Metal & Brass", ta: "உலோகக் கலை", Doodle: MetalCraftDoodle },
              { name: "Women Collectives", ta: "பெண்கள் குழு", Doodle: RuralWomenCollabDoodle },
            ].map((cat) => (
              <Link
                key={cat.name}
                to={`/marketplace?category=${encodeURIComponent(cat.name)}`}
                className="bg-ivory rounded-2xl border border-sand p-4 flex flex-col items-center text-center hover:border-terracotta hover:shadow-heritage transition-all"
              >
                <cat.Doodle className="w-24 h-24" />
                <div className="font-serif font-bold text-sm text-espresso mt-2">{cat.name}</div>
                <div className="text-xs text-walnut font-tamil">{cat.ta}</div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* 4. SIGNATURE DIFFERENTIATORS (Production & Trust Layer) */}
      <section id="how-it-works" className="py-20 bg-ivory">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="max-w-3xl mb-14">
            <span className="text-xs font-bold tracking-[0.2em] uppercase text-terracotta">
              BEYOND GENERIC MARKETPLACES
            </span>
            <h2 className="font-serif text-3xl sm:text-4xl font-bold text-espresso mt-2">
              The Production &amp; Trust Layer for Indian Craft Commerce
            </h2>
            <p className="text-walnut mt-3">
              Voice listing and storefronts are only the entry point. KALAI CONNECT AI differentiates where
              craft commerce actually breaks: capacity-aware allocation, offer-level profit protection,
              voice-bound commitments, and post-order change impact costing.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              {
                icon: <Mic className="w-5 h-5 text-terracotta" />,
                title: "Voice-Bound Commitment",
                badge: "Research Priority #1",
                desc: "Terms are read aloud in Tamil, extracted structurally, read back, and confirmed with OTP/Voice PIN into a bilingual auditable record.",
                Doodle: VoiceListingDoodle,
              },
              {
                icon: <Users className="w-5 h-5 text-terracotta" />,
                title: "Collective Intelligence (1,000-Unit Splits)",
                badge: "Core Differentiator",
                desc: "Splits a 1,000-bag order across 4–5 artisans using real Capacity Calendar data. Every artisan independently accepts or negotiates.",
                Doodle: CollectiveOrderDoodle,
              },
              {
                icon: <TrendingUp className="w-5 h-5 text-terracotta" />,
                title: "Profit Guardian 2.0",
                badge: "Deterministic Math",
                desc: "Evaluates actual buyer offers against material, labour, packaging, shipping, fees, and declared minimum hourly wage (flags ₹700 vs ₹850 cost).",
                Doodle: ProductInspectionDoodle,
              },
              {
                icon: <Calendar className="w-5 h-5 text-terracotta" />,
                title: "Capacity Calendar + Promise Confidence",
                badge: "Explainable Engine",
                desc: "Treats artisan production hours as bookable capacity and computes HIGH / MEDIUM / LOW delivery confidence before commitment.",
                Doodle: HandloomWeaverDoodle,
              },
              {
                icon: <Sliders className="w-5 h-5 text-terracotta" />,
                title: "What-If Studio & Change Impact",
                badge: "Pre & Post Order",
                desc: "Simulate 1,000 → 1,200 units before ordering, or calculate extra material, committed labour, and timeline delta after confirmation.",
                Doodle: RuralWomenCollabDoodle,
              },
              {
                icon: <QrCode className="w-5 h-5 text-terracotta" />,
                title: "Craft Passport + Claim-Level Evidence",
                badge: "Declared vs Observed",
                desc: "QR-linked product passport separating Artisan Declared, AI Observed, Document Supported, and Human Verified claims.",
                Doodle: HeritageNarratorDoodle,
              },
            ].map((feat) => (
              <div
                key={feat.title}
                className="bg-white rounded-3xl border border-sand p-6 shadow-sm hover:shadow-heritage transition-all flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <span className="p-2.5 rounded-xl bg-cream">{feat.icon}</span>
                    <span className="text-[11px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full bg-ivory border border-sand text-walnut">
                      {feat.badge}
                    </span>
                  </div>
                  <h3 className="font-serif text-xl font-bold text-espresso">{feat.title}</h3>
                  <p className="text-sm text-walnut mt-2 leading-relaxed">{feat.desc}</p>
                </div>
                <div className="mt-4 pt-3 border-t border-sand/50 flex justify-end">
                  <feat.Doodle className="w-24 h-20 opacity-90" animated={false} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 5. FEATURED HANDCRAFTED PRODUCTS & CRAFT PASSPORT PREVIEW */}
      <section className="py-16 bg-cream border-t border-sand">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold tracking-[0.2em] uppercase text-terracotta">Curated Marketplace</span>
                <DemoBadge />
              </div>
              <h2 className="font-serif text-3xl font-bold text-espresso mt-1">
                Featured Creations with Live Craft Passports
              </h2>
            </div>
            <Link
              to="/marketplace"
              className="px-5 py-2.5 rounded-full bg-espresso text-ivory text-sm font-semibold hover:bg-terracotta transition-colors inline-flex items-center gap-2"
            >
              Explore All Crafts <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {products.map((p) => (
              <div key={p.id} className="bg-white rounded-3xl border border-sand overflow-hidden shadow-sm hover:shadow-heritage transition-all flex flex-col">
                <div className="h-48 bg-cream overflow-hidden relative">
                  {p.images?.[0]?.image_url ? (
                    <img src={p.images[0].image_url} alt={p.title_en} className="w-full h-full object-cover" />
                  ) : (
                    <div className="w-full h-full flex items-center justify-center"><HandloomWeaverDoodle className="w-28 h-28" /></div>
                  )}
                  <span className="absolute top-3 left-3 px-2.5 py-1 rounded-full bg-espresso/85 text-ivory text-[11px] font-semibold">
                    {p.category}
                  </span>
                </div>
                <div className="p-5 flex-1 flex flex-col justify-between">
                  <div>
                    <div className="text-xs text-walnut font-medium">
                      {p.artisan?.display_name} · {p.artisan?.village}
                    </div>
                    <h3 className="font-serif text-lg font-bold text-espresso mt-1 line-clamp-2">{p.title_en}</h3>
                    <div className="mt-2">
                      <EvidenceBadge status={p.evidence_items?.[0]?.evidence_status || "DECLARED"} />
                    </div>
                  </div>
                  <div className="mt-4 pt-3 border-t border-sand flex items-center justify-between">
                    <span className="font-bold text-lg text-espresso">₹{p.selling_price?.toLocaleString()}</span>
                    {p.passport_code && (
                      <Link
                        to={`/passport/${p.passport_code}`}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-terracotta hover:underline"
                      >
                        <QrCode className="w-3.5 h-3.5" /> Craft Passport
                      </Link>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 6. LIVING HERITAGE ARCHIVE BANNER */}
      <section id="about" className="py-20 bg-espresso text-ivory">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-7 space-y-5">
              <span className="text-xs font-bold tracking-[0.2em] uppercase text-gold">
                LIVING HERITAGE ARCHIVE · AI CRAFT DNA
              </span>
              <h2 className="font-serif text-3xl sm:text-4xl font-bold leading-tight">
                “Preserving the Hands, Voices and Knowledge Behind Every Craft.”
              </h2>
              <p className="text-ivory/80 leading-relaxed">
                Artisans record oral histories, family lineages, loom recipes, and advice for future generations
                one question at a time in Tamil or English. Granular Heritage Consent lets makers choose what stays
                private, cooperative-only, buyer-only, or published in a downloadable Tamil-Unicode digital magazine.
              </p>
              <div className="flex flex-wrap gap-4 pt-2">
                <Link
                  to="/heritage"
                  className="inline-flex items-center gap-2 px-6 py-3 rounded-full bg-gold text-espresso font-bold hover:bg-ivory transition-colors"
                >
                  <BookOpen className="w-4 h-4" /> Read Living Heritage Library
                </Link>
                <Link
                  to="/artisans"
                  className="inline-flex items-center gap-2 px-6 py-3 rounded-full border border-ivory/35 text-ivory font-semibold hover:bg-ivory/10 transition-colors"
                >
                  Meet Featured Artisans ({artisans.length})
                </Link>
              </div>
            </div>
            <div className="lg:col-span-5 bg-ivory/10 border border-gold/30 rounded-3xl p-6 flex items-center justify-center">
              <div className="text-center space-y-3">
                <HeritageNarratorDoodle className="w-48 h-40 mx-auto" />
                <div className="font-serif text-lg text-gold">Granular Cultural Ownership</div>
                <p className="text-xs text-ivory/75 max-w-xs mx-auto">
                  Oral testimony is always distinguished from independently verified history — never fabricated.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
};
