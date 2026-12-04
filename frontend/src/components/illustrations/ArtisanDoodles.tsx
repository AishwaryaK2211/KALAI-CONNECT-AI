/**
 * Hand-drawn Sepia Ink & Terracotta-Gold Artisan Doodle Library (All 12 Craft Scenes).
 * Aesthetic matches the attached workshop & handloom editorial reference artwork.
 */
import React from "react";
import { motion } from "framer-motion";

interface DoodleProps {
  className?: string;
  animated?: boolean;
}

const STROKE = "#35241D";
const WALNUT = "#5A3D2B";
const TERRACOTTA = "#B85C38";
const GOLD = "#C49A56";
const CREAM = "#EFE4D2";

export const HandloomWeaverDoodle: React.FC<DoodleProps> = ({ className = "w-36 h-36", animated = true }) => (
  <svg viewBox="0 0 220 200" fill="none" className={className} aria-label="Traditional Indian handloom weaver">
    {/* Wooden loom frame */}
    <path d="M35 170V35M185 170V35M25 45H195M35 120H185M55 45V120M165 45V120" stroke={WALNUT} strokeWidth="3.2" strokeLinecap="round" />
    {/* Warp threads */}
    {[70, 82, 94, 106, 118, 130, 142, 154].map((x) => (
      <line key={x} x1={x} y1="45" x2={x} y2="120" stroke={GOLD} strokeWidth="1.2" strokeDasharray="3 2" />
    ))}
    {/* Woven fabric band */}
    <rect x="65" y="102" width="94" height="22" rx="2" fill={CREAM} stroke={STROKE} strokeWidth="1.8" />
    <path d="M65 113H159" stroke={TERRACOTTA} strokeWidth="4" />
    {/* Weaver silhouette & hands */}
    <circle cx="110" cy="68" r="13" fill={CREAM} stroke={STROKE} strokeWidth="2.2" />
    <path d="M98 63C102 53 118 53 122 63" stroke={STROKE} strokeWidth="2.2" />
    <circle cx="110" cy="65" r="1.6" fill={TERRACOTTA} />
    <path d="M88 100C92 84 128 84 132 100" stroke={STROKE} strokeWidth="2.2" fill={CREAM} />
    {/* Animated wooden shuttle */}
    <motion.g
      animate={animated ? { x: [-12, 14, -12] } : undefined}
      transition={{ duration: 3.6, repeat: Infinity, ease: "easeInOut" }}
    >
      <path d="M84 96C95 90 116 90 126 96C116 102 95 102 84 96Z" fill={GOLD} stroke={STROKE} strokeWidth="1.8" />
      <line x1="96" y1="96" x2="114" y2="96" stroke={CREAM} strokeWidth="2" />
    </motion.g>
    {/* Yarn basket */}
    <path d="M22 158H54L48 175H28L22 158Z" fill={CREAM} stroke={WALNUT} strokeWidth="2" />
    <ellipse cx="32" cy="154" rx="5" ry="7" fill={TERRACOTTA} stroke={STROKE} strokeWidth="1.4" />
    <ellipse cx="43" cy="154" rx="5" ry="7" fill={GOLD} stroke={STROKE} strokeWidth="1.4" />
  </svg>
);

export const WomanSareeWeaverDoodle: React.FC<DoodleProps> = ({ className = "w-36 h-36", animated = true }) => (
  <svg viewBox="0 0 220 200" fill="none" className={className} aria-label="Woman artisan weaving colourful saree">
    <path d="M30 165H190" stroke={WALNUT} strokeWidth="2.4" strokeLinecap="round" />
    <circle cx="88" cy="64" r="13" fill={CREAM} stroke={STROKE} strokeWidth="2.2" />
    <circle cx="74" cy="66" r="6" fill={STROKE} />
    <circle cx="88" cy="61" r="1.8" fill={TERRACOTTA} />
    <path d="M68 150C70 105 78 85 95 85C110 85 116 108 118 150Z" fill={CREAM} stroke={STROKE} strokeWidth="2" />
    {/* Saree drape flowing onto loom */}
    <motion.path
      d="M108 115C132 108 160 112 184 128L178 158C152 146 128 145 106 150Z"
      fill={TERRACOTTA}
      fillOpacity="0.22"
      stroke={TERRACOTTA}
      strokeWidth="2.2"
      animate={animated ? { y: [0, -2, 0] } : undefined}
      transition={{ duration: 3.2, repeat: Infinity, ease: "easeInOut" }}
    />
    <path d="M122 122H172M120 134H174" stroke={GOLD} strokeWidth="1.8" strokeDasharray="4 3" />
    <path d="M98 96L128 116M96 105L122 124" stroke={STROKE} strokeWidth="2" strokeLinecap="round" />
  </svg>
);

export const PotterWheelDoodle: React.FC<DoodleProps> = ({ className = "w-36 h-36", animated = true }) => (
  <svg viewBox="0 0 220 200" fill="none" className={className} aria-label="Potter shaping clay on wheel">
    <circle cx="72" cy="62" r="12" fill={CREAM} stroke={STROKE} strokeWidth="2.2" />
    <path d="M55 148C56 102 64 82 76 82C90 82 95 104 98 148Z" fill={CREAM} stroke={STROKE} strokeWidth="2" />
    <path d="M84 95L122 115M82 108L118 122" stroke={STROKE} strokeWidth="2.2" strokeLinecap="round" />
    {/* Spinning wheel base */}
    <motion.ellipse
      cx="142"
      cy="146"
      rx="38"
      ry="10"
      fill={WALNUT}
      fillOpacity="0.2"
      stroke={WALNUT}
      strokeWidth="2.4"
      animate={animated ? { scaleX: [1, 0.96, 1] } : undefined}
      transition={{ duration: 1.6, repeat: Infinity }}
    />
    <line x1="142" y1="156" x2="142" y2="174" stroke={WALNUT} strokeWidth="4" />
    {/* Clay pot */}
    <path d="M126 142C122 125 128 112 132 106H152C156 112 162 125 158 142Z" fill={TERRACOTTA} fillOpacity="0.32" stroke={TERRACOTTA} strokeWidth="2.2" />
    <ellipse cx="142" cy="106" rx="11" ry="3.5" fill={CREAM} stroke={TERRACOTTA} strokeWidth="1.8" />
  </svg>
);

export const EmbroideryArtisanDoodle: React.FC<DoodleProps> = ({ className = "w-36 h-36", animated = true }) => (
  <svg viewBox="0 0 220 200" fill="none" className={className} aria-label="Embroidery artisan stitching patterns">
    <circle cx="76" cy="62" r="12" fill={CREAM} stroke={STROKE} strokeWidth="2.2" />
    <path d="M56 156C58 106 66 84 82 84C98 84 104 110 106 156Z" fill={CREAM} stroke={STROKE} strokeWidth="2" />
    {/* Embroidery hoop */}
    <circle cx="140" cy="122" r="28" fill={CREAM} stroke={WALNUT} strokeWidth="3.5" />
    <circle cx="140" cy="122" r="23" stroke={GOLD} strokeWidth="1.4" strokeDasharray="3 3" />
    <path d="M128 122L140 110L152 122L140 134Z" stroke={TERRACOTTA} strokeWidth="2" fill={TERRACOTTA} fillOpacity="0.2" />
    {/* Animated needle */}
    <motion.g
      animate={animated ? { y: [-5, 4, -5], x: [3, -2, 3] } : undefined}
      transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
    >
      <line x1="145" y1="88" x2="137" y2="115" stroke={STROKE} strokeWidth="2" strokeLinecap="round" />
      <path d="M145 88C162 94 166 112 152 122" stroke={TERRACOTTA} strokeWidth="1.5" strokeDasharray="2 2" />
    </motion.g>
    <path d="M90 96L120 116" stroke={STROKE} strokeWidth="2" strokeLinecap="round" />
  </svg>
);

export const WoodCarverDoodle: React.FC<DoodleProps> = ({ className = "w-36 h-36" }) => (
  <svg viewBox="0 0 220 200" fill="none" className={className} aria-label="Woodworker carving traditional design">
    <circle cx="78" cy="64" r="12" fill={CREAM} stroke={STROKE} strokeWidth="2.2" />
    <path d="M58 148C60 100 68 84 82 84C96 84 104 104 106 148Z" fill={CREAM} stroke={STROKE} strokeWidth="2" />
    {/* Carved wood panel */}
    <rect x="112" y="114" width="76" height="44" rx="4" fill={GOLD} fillOpacity="0.2" stroke={WALNUT} strokeWidth="2.4" />
    <path d="M126 136C136 122 164 122 174 136C164 150 136 150 126 136Z" stroke={TERRACOTTA} strokeWidth="2" />
    {/* Chisel & mallet */}
    <line x1="94" y1="98" x2="132" y2="124" stroke={STROKE} strokeWidth="2.6" strokeLinecap="round" />
    <rect x="148" y="88" width="18" height="11" rx="2" transform="rotate(-25 148 88)" fill={WALNUT} />
  </svg>
);

export const MetalCraftDoodle: React.FC<DoodleProps> = ({ className = "w-36 h-36" }) => (
  <svg viewBox="0 0 220 200" fill="none" className={className} aria-label="Metal craft artisan">
    <circle cx="74" cy="64" r="12" fill={CREAM} stroke={STROKE} strokeWidth="2.2" />
    <path d="M56 150C58 104 66 84 80 84C94 84 100 106 102 150Z" fill={CREAM} stroke={STROKE} strokeWidth="2" />
    {/* Brass lamp / vessel */}
    <path d="M132 146H168L160 116H140L132 146Z" fill={GOLD} fillOpacity="0.35" stroke={STROKE} strokeWidth="2.2" />
    <ellipse cx="150" cy="116" rx="14" ry="4" fill={GOLD} stroke={STROKE} strokeWidth="1.8" />
    <path d="M90 98L136 112" stroke={STROKE} strokeWidth="2.2" strokeLinecap="round" />
    {/* Sparks */}
    <path d="M148 92L152 84M162 96L170 92M136 96L128 90" stroke={TERRACOTTA} strokeWidth="1.8" strokeLinecap="round" />
  </svg>
);

export const RuralWomenCollabDoodle: React.FC<DoodleProps> = ({ className = "w-44 h-36" }) => (
  <svg viewBox="0 0 240 190" fill="none" className={className} aria-label="Rural women artisans collaborating">
    {/* Shared textile cloth */}
    <rect x="52" y="96" width="136" height="58" rx="6" fill={CREAM} stroke={WALNUT} strokeWidth="2.2" />
    <path d="M62 112H178M62 126H178M62 140H178" stroke={GOLD} strokeWidth="1.6" strokeDasharray="5 4" />
    <circle cx="120" cy="125" r="10" stroke={TERRACOTTA} strokeWidth="2" fill={TERRACOTTA} fillOpacity="0.18" />
    {/* 3 Women artisans around the textile */}
    {[
      { cx: 56, cy: 62 },
      { cx: 120, cy: 54 },
      { cx: 184, cy: 62 },
    ].map((p, i) => (
      <g key={i}>
        <circle cx={p.cx} cy={p.cy} r="11" fill={CREAM} stroke={STROKE} strokeWidth="2" />
        <path d={`M${p.cx - 14} ${p.cy + 34}C${p.cx - 12} ${p.cy + 14} ${p.cx + 12} ${p.cy + 14} ${p.cx + 14} ${p.cy + 34}`} stroke={STROKE} strokeWidth="2" fill={CREAM} />
        <circle cx={p.cx} cy={p.cy - 2} r="1.5" fill={TERRACOTTA} />
      </g>
    ))}
  </svg>
);

export const ProductInspectionDoodle: React.FC<DoodleProps> = ({ className = "w-36 h-36" }) => (
  <svg viewBox="0 0 220 200" fill="none" className={className} aria-label="Artisan inspecting finished product">
    <circle cx="82" cy="60" r="13" fill={CREAM} stroke={STROKE} strokeWidth="2.2" />
    <path d="M60 156C62 104 70 84 86 84C102 84 108 106 110 156Z" fill={CREAM} stroke={STROKE} strokeWidth="2" />
    {/* Held embroidered tote */}
    <rect x="122" y="88" width="54" height="58" rx="6" fill={CREAM} stroke={TERRACOTTA} strokeWidth="2.4" />
    <path d="M136 88C136 74 162 74 162 88" stroke={WALNUT} strokeWidth="2.4" />
    <path d="M136 116L149 104L162 116L149 128Z" fill={GOLD} fillOpacity="0.45" stroke={TERRACOTTA} strokeWidth="1.8" />
    <path d="M98 98L124 106M98 110L122 118" stroke={STROKE} strokeWidth="2" strokeLinecap="round" />
  </svg>
);

export const MentorshipLineageDoodle: React.FC<DoodleProps> = ({ className = "w-44 h-36" }) => (
  <svg viewBox="0 0 240 190" fill="none" className={className} aria-label="Senior artisan teaching younger generation">
    {/* Senior mentor */}
    <circle cx="72" cy="58" r="13" fill={CREAM} stroke={STROKE} strokeWidth="2.2" />
    <path d="M50 154C52 102 60 82 76 82C92 82 98 104 100 154Z" fill={CREAM} stroke={STROKE} strokeWidth="2" />
    {/* Apprentice */}
    <circle cx="158" cy="70" r="11" fill={CREAM} stroke={STROKE} strokeWidth="2.2" />
    <path d="M140 154C142 112 148 92 160 92C172 92 178 112 180 154Z" fill={CREAM} stroke={STROKE} strokeWidth="2" />
    {/* Shared loom motif */}
    <rect x="96" y="106" width="48" height="32" rx="3" fill={GOLD} fillOpacity="0.25" stroke={TERRACOTTA} strokeWidth="2" />
    <path d="M84 96L108 112M148 102L130 114" stroke={STROKE} strokeWidth="2" strokeLinecap="round" />
  </svg>
);

export const CollectiveOrderDoodle: React.FC<DoodleProps> = ({ className = "w-44 h-36" }) => (
  <svg viewBox="0 0 240 190" fill="none" className={className} aria-label="Group of artisans fulfilling collective order">
    {/* 4 artisans connected by a golden thread */}
    <path d="M40 135C75 95 165 95 200 135" stroke={GOLD} strokeWidth="2.5" strokeDasharray="5 3" />
    {[45, 95, 145, 195].map((x, idx) => (
      <g key={x}>
        <circle cx={x} cy={68 + (idx % 2) * 6} r="10" fill={CREAM} stroke={STROKE} strokeWidth="2" />
        <path d={`M${x - 13} 148C${x - 11} 102 ${x + 11} 102 ${x + 13} 148`} fill={CREAM} stroke={STROKE} strokeWidth="2" />
        <rect x={x - 9} y="122" width="18" height="16" rx="2" fill={idx % 2 === 0 ? TERRACOTTA : GOLD} fillOpacity="0.35" stroke={STROKE} strokeWidth="1.5" />
      </g>
    ))}
  </svg>
);

export const VoiceListingDoodle: React.FC<DoodleProps> = ({ className = "w-36 h-36", animated = true }) => (
  <svg viewBox="0 0 220 200" fill="none" className={className} aria-label="Artisan speaking into phone to create listing">
    <circle cx="80" cy="64" r="13" fill={CREAM} stroke={STROKE} strokeWidth="2.2" />
    <path d="M58 156C60 104 68 84 84 84C100 84 106 106 108 156Z" fill={CREAM} stroke={STROKE} strokeWidth="2" />
    {/* Smartphone */}
    <rect x="120" y="76" width="24" height="42" rx="4" fill={CREAM} stroke={STROKE} strokeWidth="2.2" />
    <circle cx="132" cy="96" r="5" fill={TERRACOTTA} />
    <path d="M98 102L120 98" stroke={STROKE} strokeWidth="2" strokeLinecap="round" />
    {/* Soundwaves */}
    <motion.g
      animate={animated ? { opacity: [0.35, 1, 0.35] } : undefined}
      transition={{ duration: 2, repeat: Infinity }}
    >
      <path d="M154 84C162 91 162 103 154 110" stroke={TERRACOTTA} strokeWidth="2" strokeLinecap="round" />
      <path d="M164 78C176 89 176 105 164 116" stroke={GOLD} strokeWidth="2" strokeLinecap="round" />
    </motion.g>
  </svg>
);

export const HeritageNarratorDoodle: React.FC<DoodleProps> = ({ className = "w-36 h-36" }) => (
  <svg viewBox="0 0 220 200" fill="none" className={className} aria-label="Artisan narrating traditional craft history">
    <circle cx="76" cy="62" r="13" fill={CREAM} stroke={STROKE} strokeWidth="2.2" />
    <path d="M54 156C56 104 64 84 80 84C96 84 102 106 104 156Z" fill={CREAM} stroke={STROKE} strokeWidth="2" />
    {/* Palm-leaf / heritage scroll */}
    <rect x="118" y="82" width="58" height="46" rx="4" fill={CREAM} stroke={GOLD} strokeWidth="2.4" />
    <path d="M128 96H166M128 106H160M128 116H152" stroke={WALNUT} strokeWidth="2" strokeLinecap="round" />
    <circle cx="158" cy="118" r="5" fill={TERRACOTTA} fillOpacity="0.4" stroke={TERRACOTTA} strokeWidth="1.5" />
    <path d="M96 98L118 102" stroke={STROKE} strokeWidth="2" strokeLinecap="round" />
  </svg>
);
