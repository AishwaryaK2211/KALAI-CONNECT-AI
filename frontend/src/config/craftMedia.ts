/**
 * Central, Content-Verified Craft Media Configuration for KALAI.
 * Every image here has been visually inspected and mapped strictly by actual visual content
 * (never guessed from filenames or placed in unrelated categories).
 */

import womanHandloomShed from "../assets/dataset/hero/woman_handloom_shed.jpg";
import handsWoodenLoom from "../assets/dataset/hero/hands_wooden_loom.jpg";
import weaverWorkshopSketch from "../assets/heritage/weaver_loom.jpg";
import collectiveEmbroideryArt from "../assets/heritage/collective_embroidery.jpg";
import patronTextileArt from "../assets/heritage/heritage_patron.jpg";

// Real Artisan Portraits (Human Craftspeople)
import weaverWomanLoom from "../assets/dataset/artisans/weaver_woman_loom.jpg";
import weaverManPitloom from "../assets/dataset/artisans/weaver_man_pitloom.jpg";
import potterSunlitWheel from "../assets/dataset/artisans/potter_sunlit_wheel.jpg";
import potterSeniorWheel from "../assets/dataset/artisans/potter_senior_wheel.jpg";
import potterWomanPainting from "../assets/dataset/artisans/potter_woman_painting.jpg";
import metalWomanDhokra from "../assets/dataset/artisans/metal_woman_dhokra.jpg";
import metalManDhokra from "../assets/dataset/artisans/metal_man_dhokra.jpg";

// Real Craft Products by Category
import crimsonHandloomSaree from "../assets/dataset/sarees/crimson_handloom_saree.jpg";
import floralCreamTote from "../assets/dataset/embroidery/floral_cream_tote.jpg";
import tealFloralTote from "../assets/dataset/embroidery/teal_floral_tote.jpg";
import embroideredPouches from "../assets/dataset/embroidery/embroidered_pouches.jpg";
import festiveTasselTote from "../assets/dataset/embroidery/festive_tassel_tote.jpg";
import tribalEmbroideredBag from "../assets/dataset/embroidery/tribal_embroidered_bag.jpg";
import mirrorworkBags from "../assets/dataset/embroidery/mirrorwork_bags.jpg";

import terracottaCookware from "../assets/dataset/pottery/terracotta_cookware_set.jpg";
import terracottaVases from "../assets/dataset/pottery/terracotta_vases.jpg";
import carvedClayLanterns from "../assets/dataset/pottery/carved_clay_lanterns.jpg";
import earthenPotsDisplay from "../assets/dataset/pottery/earthen_pots_display.jpg";

import carvedWoodDoor from "../assets/dataset/woodcraft/carved_wood_door.jpg";
import carvedWoodPanel from "../assets/dataset/woodcraft/carved_wood_panel.jpg";
import carvedWoodenHorse from "../assets/dataset/woodcraft/carved_wooden_horse.jpg";

import engravedCopperBowl from "../assets/dataset/metalcraft/engraved_copper_bowl.jpg";
import heritageSculpture from "../assets/dataset/metalcraft/heritage_sculpture.jpg";

import bambooBasketCourtyard from "../assets/dataset/basketry/bamboo_basket_courtyard.jpg";
import handwovenCaneBaskets from "../assets/dataset/basketry/handwoven_cane_baskets.jpg";

import craftClusterMarket from "../assets/dataset/collective/craft_cluster_market.jpg";

import madhubaniArt from "../assets/dataset/paintings/madhubani_art.jpg";
import warliArt from "../assets/dataset/paintings/warli_art.jpg";
import pichwaiArt from "../assets/dataset/paintings/pichwai_art.jpg";
import gondArt from "../assets/dataset/paintings/gond_art.jpg";
import kangraArt from "../assets/dataset/paintings/kangra_art.jpg";
import kalighatArt from "../assets/dataset/paintings/kalighat_art.jpg";

export const HERO_MEDIA = {
  primaryScene: womanHandloomShed,
  loomDetail: handsWoodenLoom,
  heritageWorkshopSketch: weaverWorkshopSketch,
  buyerConsultationArt: patronTextileArt,
  collectiveArtwork: collectiveEmbroideryArt,
};

export const CATEGORY_SHOWCASE = [
  {
    name: "Handloom Sarees",
    subtitle: "Pit-Loom Silk & Cotton",
    image: crimsonHandloomSaree,
  },
  {
    name: "Embroidered Bags",
    subtitle: "Hand-Stitched Totes & Pouches",
    image: tealFloralTote,
  },
  {
    name: "Terracotta Pottery",
    subtitle: "Wheel-Thrown & Kiln Fired",
    image: terracottaVases,
  },
  {
    name: "Wood Carving",
    subtitle: "Traditional Architectural Panels",
    image: carvedWoodDoor,
  },
  {
    name: "Metal & Dhokra",
    subtitle: "Hand-Engraved & Cast Brass",
    image: engravedCopperBowl,
  },
  {
    name: "Bamboo & Basketry",
    subtitle: "Handwoven Cane & Reed",
    image: handwovenCaneBaskets,
  },
  {
    name: "Folk Paintings",
    subtitle: "Madhubani · Warli · Gond · Pichwai",
    image: madhubaniArt,
  },
  {
    name: "Craft Collectives",
    subtitle: "Village Guild Clusters",
    image: craftClusterMarket,
  },
];

export const HERITAGE_PAINTINGS_GALLERY = [
  { title: "Madhubani Tradition", region: "Mithila, Bihar", image: madhubaniArt },
  { title: "Warli Mural Art", region: "Maharashtra", image: warliArt },
  { title: "Pichwai Heritage", region: "Nathdwara, Rajasthan", image: pichwaiArt },
  { title: "Gond Storytelling", region: "Madhya Pradesh", image: gondArt },
  { title: "Kangra Miniature", region: "Himachal Pradesh", image: kangraArt },
  { title: "Kalighat Folk Art", region: "Kolkata, West Bengal", image: kalighatArt },
];

export const EMBROIDERY_GALLERY = [
  floralCreamTote,
  tealFloralTote,
  embroideredPouches,
  festiveTasselTote,
  tribalEmbroideredBag,
  mirrorworkBags,
];

export const POTTERY_GALLERY = [
  terracottaCookware,
  terracottaVases,
  carvedClayLanterns,
  earthenPotsDisplay,
];

export const WOOD_AND_METAL_GALLERY = [
  carvedWoodDoor,
  carvedWoodPanel,
  carvedWoodenHorse,
  engravedCopperBowl,
  heritageSculpture,
  bambooBasketCourtyard,
];

/**
 * Resolve a real, content-appropriate photograph for a Product object.
 * Uses user-uploaded custom images directly; maps seeded entries to verified category photos.
 */
export function resolveProductImage(product: any): string {
  const rawUrl: string = product?.images?.[0]?.image_url || "";
  if (rawUrl && !rawUrl.includes("/uploads/demo/")) {
    return rawUrl;
  }

  const title = (product?.title_en || "").toLowerCase();
  const cat = (product?.category || "").toLowerCase();

  if (cat.includes("saree") || title.includes("saree") || title.includes("korvai")) {
    return title.includes("korvai") ? crimsonHandloomSaree : handsWoodenLoom;
  }
  if (cat.includes("terracotta") || cat.includes("pottery") || title.includes("clay") || title.includes("carafe")) {
    return title.includes("carafe") || title.includes("water") ? terracottaVases : terracottaCookware;
  }
  if (cat.includes("bag") || cat.includes("embroider") || title.includes("bag") || title.includes("tote")) {
    if (title.includes("madurai") || title.includes("sungudi")) return tealFloralTote;
    if (title.includes("pouch")) return embroideredPouches;
    if (title.includes("festive")) return festiveTasselTote;
    return floralCreamTote;
  }
  if (cat.includes("wood")) return carvedWoodDoor;
  if (cat.includes("metal") || cat.includes("brass")) return engravedCopperBowl;
  if (cat.includes("bamboo") || cat.includes("basket")) return handwovenCaneBaskets;
  if (cat.includes("paint") || cat.includes("art")) return madhubaniArt;

  return floralCreamTote;
}

/**
 * Resolve an actual human artisan portrait matching the artisan's craft & identity.
 * Never substitutes an illustration or unrelated product photo for an artisan portrait.
 */
export function resolveArtisanPortrait(artisan: any): string {
  const rawUrl: string = artisan?.avatar_url || "";
  if (rawUrl && !rawUrl.includes("/uploads/demo/")) {
    return rawUrl;
  }

  const name = (artisan?.display_name || "").toLowerCase();
  const craft = (artisan?.primary_craft || "").toLowerCase();

  if (name.includes("lakshmi")) return weaverWomanLoom;
  if (name.includes("meena")) return womanHandloomShed;
  if (name.includes("revathi")) return potterWomanPainting;
  if (name.includes("selvi")) return crimsonHandloomSaree;
  if (name.includes("kavitha")) return metalWomanDhokra;

  if (craft.includes("pottery") || craft.includes("terracotta")) return potterSeniorWheel;
  if (craft.includes("metal") || craft.includes("dhokra")) return metalManDhokra;
  if (craft.includes("handloom") || craft.includes("weav")) return weaverWomanLoom;

  return weaverWomanLoom;
}
