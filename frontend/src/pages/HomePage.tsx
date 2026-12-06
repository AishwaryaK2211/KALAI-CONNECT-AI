import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BookOpen,
  Calendar,
  CheckCircle2,
  ChevronDown,
  Globe,
  Mic,
  QrCode,
  ShieldCheck,
  Sliders,
  Sparkles,
  TrendingUp,
  Users,
} from "lucide-react";
import {
  CATEGORY_SHOWCASE,
  HERITAGE_PAINTINGS_GALLERY,
  HERO_MEDIA,
  resolveArtisanPortrait,
  resolveProductImage,
} from "../config/craftMedia";
import {
  CollectiveOrderDoodle,
  HandloomWeaverDoodle,
  HeritageNarratorDoodle,
  ProductInspectionDoodle,
  RuralWomenCollabDoodle,
  VoiceListingDoodle,
} from "../components/illustrations/ArtisanDoodles";
import { ArtisanDoodleBackdrop } from "../components/illustrations/ArtisanDoodleBackdrop";
import { EvidenceBadge } from "../components/common/Badges";
import { Footer } from "../components/common/Footer";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";

export const HomePage: React.FC = () => {
  const { tk, lang } = useAuth();
  const navigate = useNavigate();
  const [products, setProducts] = useState<any[]>([]);
  const [artisans, setArtisans] = useState<any[]>([]);

  useEffect(() => {
    apiFetch<any[]>("/api/marketplace/products").then((d) => setProducts(d.slice(0, 4))).catch(() => {});
    apiFetch<any[]>("/api/marketplace/artisans").then((d) => setArtisans(d.slice(0, 4))).catch(() => {});
  }, []);

  return (
    <div className="min-h-screen bg-ivory text-espresso overflow-x-hidden relative">
      {/* Immersive 4-corner hand-drawn artisan doodle backdrop blending with Heritage Ivory */}
      <ArtisanDoodleBackdrop />

      {/* 1. CINEMATIC HERO SECTION */}
      <section className="relative z-20 min-h-[92vh] flex items-center pt-24 pb-16 bg-espresso text-ivory overflow-hidden">
        <motion.div
          initial={{ scale: 1.07, opacity: 0.72 }}
          animate={{ scale: 1.0, opacity: 1 }}
          transition={{ duration: 1.6, ease: "easeOut" }}
          className="absolute inset-0"
        >
          <img
            src={HERO_MEDIA.primaryScene}
            alt="Woman handloom weaver crafting colourful textiles on a traditional wooden loom"
            className="w-full h-full object-cover object-center opacity-45"
          />
          <div className="absolute inset-0 bg-gradient-to-r from-espresso via-espresso/85 to-espresso/45" />
          <div className="absolute inset-0 bg-gradient-to-t from-espresso via-transparent to-espresso/60" />
        </motion.div>

        {/* Subtle golden workshop dust motes */}
        <div className="absolute inset-0 pointer-events-none overflow-hidden">
          {[14, 30, 52, 70, 88].map((left, i) => (
            <motion.span
              key={i}
              className="absolute w-1.5 h-1.5 rounded-full bg-gold/45"
              style={{ left: `${left}%`, top: `${22 + i * 13}%` }}
              animate={{ y: [-12, 16, -12], opacity: [0.2, 0.7, 0.2] }}
              transition={{ duration: 5 + i, repeat: Infinity, ease: "easeInOut" }}
            />
          ))}
        </div>

        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            <div className="lg:col-span-7 space-y-6">
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7 }}
                className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-gold/20 border border-gold/45 text-gold text-xs font-semibold tracking-[0.18em] uppercase"
              >
                <Sparkles className="w-3.5 h-3.5" />
                {tk("hero.eyebrow")}
              </motion.div>

              <motion.h1
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.85, delay: 0.1 }}
                className="font-serif text-4xl sm:text-5xl lg:text-6xl font-bold leading-[1.12] text-ivory"
              >
                {tk("hero.title1")}
                <br />
                <span className="text-gold italic font-semibold">{tk("hero.title2")}</span>
              </motion.h1>

              <motion.p
                initial={{ opacity: 0, y: 18 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.85, delay: 0.2 }}
                className="text-base sm:text-lg text-ivory/85 max-w-2xl leading-relaxed"
              >
                {tk("hero.subtitle")}
              </motion.p>

              <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.8, delay: 0.3 }}
                className="flex flex-wrap items-center gap-4 pt-2"
              >
                <Link
                  to="/artisans"
                  className="inline-flex items-center gap-2 px-7 py-3.5 rounded-full bg-terracotta text-white font-semibold text-base hover:bg-gold hover:text-espresso transition-all shadow-loom"
                >
                  {tk("hero.ctaPrimary")}
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <Link
                  to="/auth?mode=register&role=artisan"
                  className="inline-flex items-center gap-2 px-7 py-3.5 rounded-full border-2 border-gold/60 text-ivory font-semibold text-base hover:bg-gold/15 transition-all"
                >
                  {tk("hero.ctaSecondary")}
                </Link>
              </motion.div>

              <div className="pt-4 flex flex-wrap gap-6 text-xs text-ivory/80 border-t border-ivory/15">
                <span className="inline-flex items-center gap-1.5">
                  <Globe className="w-4 h-4 text-gold" /> 12 Indian Languages Supported
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Mic className="w-4 h-4 text-gold" /> Voice-First Product &amp; Commitment Flow
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-gold" /> Artisan-Controlled Decisions
                </span>
              </div>
            </div>

            {/* Layered Editorial Framed Composition */}
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 1.0, delay: 0.2 }}
              className="lg:col-span-5 hidden lg:block"
            >
              <div className="relative rounded-3xl overflow-hidden border-2 border-gold/40 shadow-2xl bg-cream/10 p-3 backdrop-blur-sm">
                <img
                  src={HERO_MEDIA.loomDetail}
                  alt="Artisan hands weaving threads on a traditional wooden loom"
                  className="w-full h-[440px] object-cover rounded-2xl"
                />
                <div className="absolute bottom-6 left-6 right-6 bg-espresso/92 border border-gold/40 rounded-2xl p-4 text-ivory">
                  <div className="text-[11px] uppercase tracking-widest text-gold font-semibold">
                    KALAI (கலை) · DIRECT PROVENANCE &amp; PRODUCTION
                  </div>
                  <div className="text-sm font-medium mt-1">
                    “From voice-assisted fair costing to collective order fulfillment — makers stay in command of every commitment.”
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
          <span>Explore</span>
          <ChevronDown className="w-5 h-5 animate-bounce mt-0.5" />
        </a>
      </section>

      {/* 2. THREE ROLE ENTRY CARDS */}
      <section id="roles" className="py-20 bg-ivory heritage-paper-texture">
        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-14">
            <span className="text-xs font-bold tracking-[0.2em] uppercase text-terracotta">
              {tk("roles.eyebrow")}
            </span>
            <h2 className="font-serif text-3xl sm:text-4xl font-bold text-espresso mt-2">
              {tk("roles.heading")}
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {/* ARTISAN CARD — Actual Weaver Portrait + Doodle Accent */}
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
                <div className="rounded-2xl overflow-hidden mb-5 h-48 border border-sand/70 relative bg-cream">
                  <img
                    src={resolveArtisanPortrait({ display_name: "Lakshmi" })}
                    alt="Indian handloom weaver working at a wooden loom"
                    className="w-full h-full object-cover object-top group-hover:scale-105 transition-transform duration-500"
                  />
                </div>
                <h3 className="font-serif text-2xl font-bold text-espresso">Create &amp; Grow</h3>
                <p className="text-sm text-walnut mt-2 leading-relaxed">
                  List crafts in your own language, verify fair margins with Profit Guardian, manage your production
                  calendar, and preserve your craft lineage.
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
                <div className="rounded-2xl overflow-hidden mb-5 h-48 border border-sand/70 relative bg-cream">
                  <img
                    src={HERO_MEDIA.buyerConsultationArt}
                    alt="Heritage textile appreciation and artisan sourcing"
                    className="w-full h-full object-cover object-top group-hover:scale-105 transition-transform duration-500"
                  />
                </div>
                <h3 className="font-serif text-2xl font-bold text-espresso">Discover &amp; Source</h3>
                <p className="text-sm text-walnut mt-2 leading-relaxed">
                  Explore authentic handmade crafts with verifiable Craft Passports, simulate bulk production timelines,
                  and collaborate directly with makers.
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
                <div className="rounded-2xl overflow-hidden mb-5 h-48 border border-sand/70 relative bg-cream">
                  <img
                    src={HERO_MEDIA.collectiveArtwork}
                    alt="Women artisans collaborating together on embroidered textile work"
                    className="w-full h-full object-cover object-center group-hover:scale-105 transition-transform duration-500"
                  />
                </div>
                <h3 className="font-serif text-2xl font-bold text-espresso">Collaborate &amp; Fulfil</h3>
                <p className="text-sm text-walnut mt-2 leading-relaxed">
                  Bring cluster artisans together, distribute large orders based on verified weekly capacity, and
                  coordinate transparent milestone delivery.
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

      {/* 3. CRAFT CATEGORY SHOWCASE (Real Dataset Photos Mapped Strictly by Craft) */}
      <section className="py-16 bg-cream border-y border-sand">
        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-10">
            <div>
              <span className="text-xs font-bold tracking-[0.2em] uppercase text-terracotta">Living Craft Traditions</span>
              <h2 className="font-serif text-3xl font-bold text-espresso mt-1">
                Authentic Crafts Across India’s Clusters
              </h2>
            </div>
            <Link to="/marketplace" className="text-sm font-semibold text-terracotta hover:underline inline-flex items-center gap-1">
              Browse All Crafts <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-5">
            {CATEGORY_SHOWCASE.map((cat) => (
              <Link
                key={cat.name}
                to={`/marketplace?category=${encodeURIComponent(cat.name)}`}
                className="bg-white rounded-2xl border border-sand overflow-hidden hover:border-terracotta hover:shadow-heritage transition-all group flex flex-col"
              >
                <div className="aspect-[4/3] overflow-hidden bg-ivory">
                  <img
                    src={cat.image}
                    alt={cat.name}
                    loading="lazy"
                    className="w-full h-full object-cover object-center group-hover:scale-105 transition-transform duration-500"
                  />
                </div>
                <div className="p-4">
                  <div className="font-serif font-bold text-base text-espresso">{cat.name}</div>
                  <div className="text-xs text-walnut mt-0.5">{cat.subtitle}</div>
                </div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* 4. MEET THE ARTISANS (Real Human Portraits) */}
      <section className="py-16 bg-ivory">
        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
            <div>
              <span className="text-xs font-bold tracking-[0.2em] uppercase text-terracotta">Master Craftspeople</span>
              <h2 className="font-serif text-3xl font-bold text-espresso mt-1">
                Meet the Hands Behind Every Creation
              </h2>
            </div>
            <Link to="/artisans" className="text-sm font-semibold text-terracotta hover:underline inline-flex items-center gap-1">
              Explore All Artisans <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {artisans.map((a) => (
              <Link
                key={a.id}
                to="/artisans"
                className="bg-white rounded-3xl border border-sand overflow-hidden shadow-sm hover:shadow-heritage transition-all group"
              >
                <div className="aspect-[4/3] bg-cream overflow-hidden relative">
                  <img
                    src={resolveArtisanPortrait(a)}
                    alt={`${a.display_name} — ${a.primary_craft}`}
                    loading="lazy"
                    className="w-full h-full object-cover object-top group-hover:scale-105 transition-transform duration-500"
                  />
                  {a.verification_status === "verified" && (
                    <span className="absolute top-3 left-3 inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-sage/95 text-espresso text-[11px] font-bold border border-olive">
                      <CheckCircle2 className="w-3 h-3 text-olive" /> Verified
                    </span>
                  )}
                </div>
                <div className="p-5">
                  <div className="flex items-baseline justify-between gap-2">
                    <h3 className="font-serif text-xl font-bold text-espresso">{a.display_name}</h3>
                    {lang === "ta" && a.display_name_ta && (
                      <span className="text-xs font-tamil text-terracotta">{a.display_name_ta}</span>
                    )}
                  </div>
                  <div className="text-xs text-walnut mt-1">{a.village}, {a.district}</div>
                  <div className="mt-2 text-xs font-semibold text-terracotta">{a.primary_craft}</div>
                </div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* 5. HOW KALAI CONNECT WORKS (Artisan Doodles + Production & Trust Layer) */}
      <section id="how-it-works" className="py-20 bg-cream border-y border-sand">
        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="max-w-3xl mb-14">
            <span className="text-xs font-bold tracking-[0.2em] uppercase text-terracotta">
              PRODUCTION &amp; TRUST INFRASTRUCTURE
            </span>
            <h2 className="font-serif text-3xl sm:text-4xl font-bold text-espresso mt-2">
              Designed Around How Artisans Actually Work
            </h2>
            <p className="text-walnut mt-3">
              Every tool protects maker margins, verifies real workshop capacity before commitments are made,
              and preserves cultural provenance without taking decision power away from the artisan.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              {
                icon: <Mic className="w-5 h-5 text-terracotta" />,
                title: "Voice-Bound Commitments",
                desc: "Order terms are read aloud in the artisan’s language and confirmed via PIN/OTP to create an auditable bilingual agreement.",
                Doodle: VoiceListingDoodle,
              },
              {
                icon: <Users className="w-5 h-5 text-terracotta" />,
                title: "Collective Capacity Splitting",
                desc: "Large orders are intelligently split across verified artisans based on open weekly capacity, with individual approval from each maker.",
                Doodle: CollectiveOrderDoodle,
              },
              {
                icon: <TrendingUp className="w-5 h-5 text-terracotta" />,
                title: "Profit Guardian Protection",
                desc: "Evaluates every buyer offer against material, labour, packaging, shipping, and minimum hourly wage before an artisan accepts.",
                Doodle: ProductInspectionDoodle,
              },
              {
                icon: <Calendar className="w-5 h-5 text-terracotta" />,
                title: "Capacity & Delivery Confidence",
                desc: "Bookable weekly calendars calculate explainable HIGH, MEDIUM, or LOW delivery confidence before orders are confirmed.",
                Doodle: HandloomWeaverDoodle,
              },
              {
                icon: <Sliders className="w-5 h-5 text-terracotta" />,
                title: "What-If Order & Change Costing",
                desc: "Preview quantity, material, or deadline changes live — or compute exact material and timeline impacts after confirmation.",
                Doodle: RuralWomenCollabDoodle,
              },
              {
                icon: <QrCode className="w-5 h-5 text-terracotta" />,
                title: "QR Craft Passports & Evidence",
                desc: "Distinguishes Artisan Declared facts from AI Visual Observations and Human Verification for complete buyer trust.",
                Doodle: HeritageNarratorDoodle,
              },
            ].map((feat) => (
              <div
                key={feat.title}
                className="bg-white rounded-3xl border border-sand p-6 shadow-sm hover:shadow-heritage transition-all flex flex-col justify-between"
              >
                <div>
                  <div className="p-2.5 rounded-xl bg-cream w-fit mb-3">{feat.icon}</div>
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

      {/* 6. FEATURED HANDCRAFTED PRODUCTS */}
      <section className="py-16 bg-ivory">
        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
            <div>
              <span className="text-xs font-bold tracking-[0.2em] uppercase text-terracotta">Curated Marketplace</span>
              <h2 className="font-serif text-3xl font-bold text-espresso mt-1">
                Featured Handcrafted Creations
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
                <div className="aspect-[4/3] bg-cream overflow-hidden relative">
                  <img
                    src={resolveProductImage(p)}
                    alt={p.title_en}
                    loading="lazy"
                    className="w-full h-full object-cover object-center"
                  />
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

      {/* 7. LIVING HERITAGE PAINTINGS & ARCHIVE PREVIEW */}
      <section id="about" className="relative z-20 py-20 bg-espresso text-ivory">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-7 space-y-5">
              <span className="text-xs font-bold tracking-[0.2em] uppercase text-gold">
                LIVING HERITAGE ARCHIVE
              </span>
              <h2 className="font-serif text-3xl sm:text-4xl font-bold leading-tight">
                “Preserving the Hands, Voices and Knowledge Behind Every Craft.”
              </h2>
              <p className="text-ivory/80 leading-relaxed">
                Artisans document oral histories, family lineages, natural dye recipes, and traditional motifs in their
                own voice. Granular consent controls keep cultural knowledge protected — allowing makers to choose what
                remains private, shared with collectives, or published in downloadable heritage magazines.
              </p>
              <div className="flex flex-wrap gap-4 pt-2">
                <Link
                  to="/heritage"
                  className="inline-flex items-center gap-2 px-6 py-3 rounded-full bg-gold text-espresso font-bold hover:bg-ivory transition-colors"
                >
                  <BookOpen className="w-4 h-4" /> Explore Living Heritage Archive
                </Link>
                <Link
                  to="/marketplace"
                  className="inline-flex items-center gap-2 px-6 py-3 rounded-full border border-ivory/35 text-ivory font-semibold hover:bg-ivory/10 transition-colors"
                >
                  Discover Verified Crafts
                </Link>
              </div>
            </div>

            <div className="lg:col-span-5 grid grid-cols-3 gap-3">
              {HERITAGE_PAINTINGS_GALLERY.map((art) => (
                <div key={art.title} className="rounded-2xl overflow-hidden border border-gold/30 bg-ivory/5 group">
                  <div className="aspect-square overflow-hidden">
                    <img
                      src={art.image}
                      alt={art.title}
                      loading="lazy"
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                    />
                  </div>
                  <div className="p-2 text-[10px]">
                    <div className="font-bold text-gold truncate">{art.title}</div>
                    <div className="text-ivory/70 truncate">{art.region}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <div className="relative z-20"><Footer /></div>
    </div>
  );
};
