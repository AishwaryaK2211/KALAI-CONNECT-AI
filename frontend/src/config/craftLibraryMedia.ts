/**
 * Craft Library photos from the supplied ZIPs ("kalai saree.zip", "LUCKY BLOGS WEBSITE.zip").
 * Each photo was visually inspected and captioned only with what it shows. Two saree photos carrying other
 * sellers' watermarks were excluded; the four "handmade bag" photos already live in assets/dataset/embroidery.
 */
import img0 from "../assets/craft-library/sarees/pink_silk_purple_zari_border.webp";
import img1 from "../assets/craft-library/sarees/orange_checked_silk.webp";
import img2 from "../assets/craft-library/sarees/green_korvai_border.webp";
import img3 from "../assets/craft-library/sarees/pink_dark_korvai_border.webp";
import img4 from "../assets/craft-library/sarees/mustard_silk_magenta_border.webp";
import img5 from "../assets/craft-library/sarees/mango_silk_dark_zari_border.webp";
import img6 from "../assets/craft-library/sarees/purple_checked_silk.webp";
import img7 from "../assets/craft-library/sarees/sage_checked_orange_border.webp";
import img8 from "../assets/craft-library/bags/jute_tote_embroidered_panel.webp";
import img9 from "../assets/craft-library/bags/red_floral_quilted_tote.webp";
import img10 from "../assets/craft-library/bags/paisley_shoulder_bag.webp";
import img11 from "../assets/craft-library/woodcraft/carving_printing_block.webp";
import img12 from "../assets/craft-library/woodcraft/printing_block_chisels.webp";
import img13 from "../assets/craft-library/woodcraft/floral_relief_carving.webp";
import img14 from "../assets/craft-library/woodcraft/elder_carving_panel.webp";
import img15 from "../assets/craft-library/woodcraft/deep_relief_carving.webp";
import img16 from "../assets/craft-library/woodcraft/carving_workshop.webp";
import img17 from "../assets/craft-library/woodcraft/carved_pillars.webp";
import img18 from "../assets/craft-library/woodcraft/peacock_brackets.webp";
import img19 from "../assets/craft-library/woodcraft/wooden_lantern.webp";
import img20 from "../assets/craft-library/basketry/weaving_cane.webp";
import img21 from "../assets/craft-library/basketry/bamboo_baskets_stack.webp";
import img22 from "../assets/craft-library/basketry/cane_baskets_bags.webp";
import img23 from "../assets/craft-library/basketry/woven_baskets_embroidered.webp";
import img24 from "../assets/craft-library/pottery/wheel_throwing.webp";
import img25 from "../assets/craft-library/pottery/blue_painted_vase.webp";
import img26 from "../assets/craft-library/pottery/carving_clay_vessel.webp";
import img27 from "../assets/craft-library/pottery/sculpting_clay_relief.webp";

export type CraftPhoto = { category: string; caption: string; image: string };

export const CRAFT_LIBRARY_CATEGORIES: { key: string; title: string }[] = [
  { key: "sarees", title: "Handloom Sarees" },
  { key: "bags", title: "Handmade Bags" },
  { key: "woodcraft", title: "Wood Carving & Printing Blocks" },
  { key: "basketry", title: "Bamboo & Basketry" },
  { key: "pottery", title: "Pottery" },
];

export const CRAFT_LIBRARY_PHOTOS: CraftPhoto[] = [
  { category: "sarees", caption: "Pink silk saree with purple zari border", image: img0 },
  { category: "sarees", caption: "Orange checked silk saree with zari border", image: img1 },
  { category: "sarees", caption: "Green saree with contrasting korvai border", image: img2 },
  { category: "sarees", caption: "Rose-pink saree with dark woven border", image: img3 },
  { category: "sarees", caption: "Mustard silk saree with magenta zari border", image: img4 },
  { category: "sarees", caption: "Mango-yellow silk saree with dark zari border", image: img5 },
  { category: "sarees", caption: "Purple checked silk saree with gold border", image: img6 },
  { category: "sarees", caption: "Sage-green checked saree with orange border", image: img7 },
  { category: "bags", caption: "Cream woven tote with hand-embroidered floral lattice panel", image: img8 },
  { category: "bags", caption: "Red floral-print quilted cotton tote", image: img9 },
  { category: "bags", caption: "Shoulder bag with paisley motif", image: img10 },
  { category: "woodcraft", caption: "Carving a wooden printing block with mallet and chisel", image: img11 },
  { category: "woodcraft", caption: "Hand-cutting a wooden block with chisels", image: img12 },
  { category: "woodcraft", caption: "Floral relief carving in progress", image: img13 },
  { category: "woodcraft", caption: "Master carver detailing a relief panel", image: img14 },
  { category: "woodcraft", caption: "Deep relief wood carving by hand", image: img15 },
  { category: "woodcraft", caption: "Carvers at work on a large panel", image: img16 },
  { category: "woodcraft", caption: "Carving wooden pillars", image: img17 },
  { category: "woodcraft", caption: "Carved peacock wall brackets", image: img18 },
  { category: "woodcraft", caption: "Building a wooden lantern frame", image: img19 },
  { category: "basketry", caption: "Hand-weaving cane", image: img20 },
  { category: "basketry", caption: "Stacked bamboo baskets and trays", image: img21 },
  { category: "basketry", caption: "Cane baskets and bags", image: img22 },
  { category: "basketry", caption: "Woven baskets with embroidered flowers", image: img23 },
  { category: "pottery", caption: "Throwing a pot on the wheel", image: img24 },
  { category: "pottery", caption: "Hand-painted blue pottery vase", image: img25 },
  { category: "pottery", caption: "Carving patterns into a clay vessel", image: img26 },
  { category: "pottery", caption: "Sculpting floral relief on a clay pot", image: img27 },
];
