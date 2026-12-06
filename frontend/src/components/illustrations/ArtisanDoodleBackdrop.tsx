import React from "react";
import { motion, useScroll, useTransform } from "framer-motion";
import weaverLoomDoodle from "../../assets/doodles/weaver_loom_doodle.jpg";
import potterWheelDoodle from "../../assets/doodles/potter_wheel_doodle.jpg";
import embroideryArtisanDoodle from "../../assets/doodles/embroidery_artisan_doodle.jpg";
import woodcarverDoodle from "../../assets/doodles/woodcarver_doodle.jpg";

const RADIAL_MASK: React.CSSProperties = {
  WebkitMaskImage: "radial-gradient(ellipse at center, rgba(0,0,0,0.95) 28%, rgba(0,0,0,0.45) 56%, transparent 76%)",
  maskImage: "radial-gradient(ellipse at center, rgba(0,0,0,0.95) 28%, rgba(0,0,0,0.45) 56%, transparent 76%)",
};

/**
 * Immersive 4-corner hand-drawn artisan doodle layer for the Heritage Ivory landing page.
 * Positioned beyond edges with radial fade, soft blur, sepia/warm-brown toning, and subtle scroll parallax.
 */
export const ArtisanDoodleBackdrop: React.FC = () => {
  const { scrollYProgress } = useScroll();
  const ySlowUp = useTransform(scrollYProgress, [0, 1], [0, -45]);
  const ySlowDown = useTransform(scrollYProgress, [0, 1], [0, 45]);

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-[5] overflow-hidden select-none"
    >
      {/* Top-Left: Traditional handloom weaver working on a wooden loom */}
      <motion.div
        style={{ y: ySlowDown }}
        animate={{ x: [0, 6, 0] }}
        transition={{ duration: 14, repeat: Infinity, ease: "easeInOut" }}
        className="absolute -top-10 -left-24 sm:-left-20 lg:-left-16 w-60 sm:w-80 lg:w-[430px] opacity-[0.09] sm:opacity-[0.14] lg:opacity-[0.17] blur-[1px]"
      >
        <img
          src={weaverLoomDoodle}
          alt=""
          style={RADIAL_MASK}
          className="w-full h-auto mix-blend-multiply sepia-[0.68] contrast-[0.92] brightness-[1.04]"
        />
      </motion.div>

      {/* Top-Right: Artisan shaping pottery on a traditional pottery wheel */}
      <motion.div
        style={{ y: ySlowUp }}
        animate={{ x: [0, -6, 0] }}
        transition={{ duration: 16, repeat: Infinity, ease: "easeInOut" }}
        className="absolute -top-6 -right-24 sm:-right-20 lg:-right-16 w-56 sm:w-80 lg:w-[420px] opacity-[0.08] sm:opacity-[0.13] lg:opacity-[0.16] blur-[1.2px]"
      >
        <img
          src={potterWheelDoodle}
          alt=""
          style={RADIAL_MASK}
          className="w-full h-auto mix-blend-multiply sepia-[0.82] hue-rotate-[-8deg] contrast-[0.9] brightness-[1.06]"
        />
      </motion.div>

      {/* Bottom-Left: Woman artisan doing traditional embroidery */}
      <motion.div
        style={{ y: ySlowUp }}
        animate={{ y: [0, -6, 0] }}
        transition={{ duration: 15, repeat: Infinity, ease: "easeInOut" }}
        className="absolute -bottom-16 -left-24 sm:-left-20 lg:-left-14 w-56 sm:w-76 lg:w-[390px] opacity-[0.08] sm:opacity-[0.12] lg:opacity-[0.15] blur-[1.4px]"
      >
        <img
          src={embroideryArtisanDoodle}
          alt=""
          style={RADIAL_MASK}
          className="w-full h-auto mix-blend-multiply sepia-[0.65] contrast-[0.88] brightness-[1.06]"
        />
      </motion.div>

      {/* Bottom-Right: Woodcraft artisan carving a wooden object */}
      <motion.div
        style={{ y: ySlowDown }}
        animate={{ y: [0, 6, 0] }}
        transition={{ duration: 17, repeat: Infinity, ease: "easeInOut" }}
        className="absolute -bottom-14 -right-24 sm:-right-20 lg:-right-14 w-56 sm:w-76 lg:w-[400px] opacity-[0.08] sm:opacity-[0.12] lg:opacity-[0.16] blur-[1.2px]"
      >
        <img
          src={woodcarverDoodle}
          alt=""
          style={RADIAL_MASK}
          className="w-full h-auto mix-blend-multiply sepia-[0.78] hue-rotate-[-6deg] contrast-[0.9] brightness-[1.05]"
        />
      </motion.div>
    </div>
  );
};
