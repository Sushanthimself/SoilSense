// Crops grown around Bengaluru (Karnataka Eastern Dry Zone), used by the dashboard's
// "Suggested crops" card. Edit this file to add crops or change values.
//
// Fields
//   name, local       crop name and its common Kannada / local name ("" if the same)
//   best: [lo, hi]    soil pH range for good yields
//   ok:   [lo, hi]    pH range the crop tolerates (wider); outside it the crop is not suggested
//   N, P, K           how much of each nutrient the crop needs: "H" high, "M" medium, "L" low
//   legume            true if it fixes its own nitrogen (low soil N matters less)
//   seasons           seasons it is grown in with irrigation: "kharif" (Jun-Oct), "rabi" (Oct-Feb),
//                     "summer" (Feb-May); perennial crops list all three
//   rainfed           seasons in which it can be grown without irrigation ([] = needs irrigation)
//   note              one short line shown under the crop
//
// pH sources (where a source gave no range, the value is a common general figure, marked "general"):
//   TNAU Agritech Portal crop pages (agritech.tnau.ac.in): ragi 4.5-7.5, groundnut 6.0-6.5,
//     pulses limed below pH 6.0, potato 4.8-5.4, chilli 6.5-7.5, carrot 6.0-7.0, mango 6.5-8.0
//   University of Hawaii CTAHR, GHGS-18 "pH preference of plants": rice, maize, sorghum, tomato,
//     cabbage, onion, banana, sugarcane (suggested and tolerated ranges)
//   CSRTI / FAO sericulture guide (fao.org/3/x9895e): mulberry 6.2-6.8
//   Horse gram 6.0-7.5 (ICAR lecture notes, eagri). French bean, field bean, coconut: general.
// Nutrient needs and seasons are summarised from TNAU / UAS Bangalore crop production guides
// and are indicative.
window.SOIL_CROPS = [
  // ---- field crops
  { name: "Ragi (finger millet)", local: "", best: [5.0, 7.5], ok: [4.5, 8.0], N: "M", P: "M", K: "L", legume: false,
    seasons: ["kharif", "rabi", "summer"], rainfed: ["kharif"], note: "Staple of the region; hardy on red soils" },
  { name: "Paddy (rice)", local: "Bhatta", best: [5.0, 6.5], ok: [4.5, 8.0], N: "H", P: "M", K: "M", legume: false,
    seasons: ["kharif", "rabi", "summer"], rainfed: [], note: "Needs assured water" },
  { name: "Maize", local: "Musukina jola", best: [5.5, 7.0], ok: [5.0, 7.5], N: "H", P: "M", K: "M", legume: false,
    seasons: ["kharif", "rabi", "summer"], rainfed: ["kharif"], note: "Heavy nitrogen feeder" },
  { name: "Jowar (sorghum)", local: "Jola", best: [5.5, 7.0], ok: [5.0, 8.5], N: "M", P: "M", K: "L", legume: false,
    seasons: ["kharif", "rabi"], rainfed: ["kharif", "rabi"], note: "Tolerates dry and slightly alkaline soil" },
  { name: "Groundnut", local: "Kadalekayi", best: [6.0, 6.5], ok: [5.5, 7.5], N: "L", P: "H", K: "M", legume: true,
    seasons: ["kharif", "summer"], rainfed: ["kharif"], note: "Legume; likes light, well-drained soil" },
  { name: "Red gram (tur)", local: "Togari", best: [6.0, 7.5], ok: [5.0, 8.0], N: "L", P: "M", K: "L", legume: true,
    seasons: ["kharif"], rainfed: ["kharif"], note: "Legume; deep roots, drought hardy" },
  { name: "Horse gram", local: "Hurali", best: [6.0, 7.5], ok: [5.5, 8.0], N: "L", P: "L", K: "L", legume: true,
    seasons: ["kharif", "rabi"], rainfed: ["kharif", "rabi"], note: "Legume for poor soils; late kharif" },
  { name: "Field bean", local: "Avare", best: [6.0, 7.5], ok: [5.5, 8.0], N: "L", P: "M", K: "L", legume: true,
    seasons: ["kharif", "rabi"], rainfed: ["kharif"], note: "Legume; common in Bengaluru Rural" },
  // ---- vegetables
  { name: "Tomato", local: "", best: [5.5, 6.8], ok: [5.0, 7.5], N: "H", P: "H", K: "H", legume: false,
    seasons: ["kharif", "rabi", "summer"], rainfed: [], note: "High-value; needs rich, well-fed soil" },
  { name: "Potato", local: "Alugadde", best: [4.8, 5.4], ok: [4.5, 6.5], N: "H", P: "H", K: "H", legume: false,
    seasons: ["kharif", "rabi"], rainfed: ["kharif"], note: "Prefers acidic soil; scab is worse above pH 6" },
  { name: "French bean", local: "", best: [6.0, 7.0], ok: [5.5, 7.5], N: "M", P: "M", K: "M", legume: false,
    seasons: ["kharif", "rabi", "summer"], rainfed: [], note: "Short crop; needs some nitrogen" },
  { name: "Cabbage", local: "Kosu", best: [6.0, 7.0], ok: [5.5, 7.0], N: "H", P: "M", K: "H", legume: false,
    seasons: ["kharif", "rabi"], rainfed: [], note: "Best in the cool rabi season" },
  { name: "Chilli", local: "Menasinakayi", best: [6.5, 7.5], ok: [6.0, 8.0], N: "H", P: "M", K: "M", legume: false,
    seasons: ["kharif", "rabi"], rainfed: ["kharif"], note: "Needs well-drained soil" },
  { name: "Onion", local: "Eerulli", best: [6.0, 6.5], ok: [5.5, 7.0], N: "M", P: "M", K: "H", legume: false,
    seasons: ["kharif", "rabi", "summer"], rainfed: ["kharif"], note: "Potassium improves bulb quality" },
  { name: "Carrot", local: "", best: [6.0, 7.0], ok: [5.5, 7.5], N: "M", P: "M", K: "H", legume: false,
    seasons: ["kharif", "rabi"], rainfed: [], note: "Needs deep, loose soil" },
  // ---- perennial and plantation crops (planted at the start of the monsoon)
  { name: "Banana", local: "Bale", best: [6.0, 7.5], ok: [5.5, 8.0], N: "H", P: "M", K: "H", legume: false,
    seasons: ["kharif", "rabi", "summer"], rainfed: [], note: "Perennial; heavy potassium feeder" },
  { name: "Mango", local: "Mavu", best: [6.5, 8.0], ok: [5.5, 8.5], N: "M", P: "M", K: "M", legume: false,
    seasons: ["kharif", "rabi", "summer"], rainfed: ["kharif", "rabi", "summer"], note: "Orchard; rain-fed once established" },
  { name: "Coconut", local: "Tengu", best: [5.5, 7.5], ok: [5.0, 8.0], N: "M", P: "M", K: "H", legume: false,
    seasons: ["kharif", "rabi", "summer"], rainfed: ["kharif", "rabi", "summer"], note: "Plantation; needs potassium" },
  { name: "Mulberry", local: "Hippunerale", best: [6.2, 6.8], ok: [5.5, 7.5], N: "H", P: "M", K: "M", legume: false,
    seasons: ["kharif", "rabi", "summer"], rainfed: ["kharif", "rabi", "summer"], note: "For silkworm rearing (sericulture)" },
  { name: "Sugarcane", local: "Kabbu", best: [6.0, 7.0], ok: [4.5, 8.0], N: "H", P: "M", K: "H", legume: false,
    seasons: ["kharif", "rabi", "summer"], rainfed: [], note: "Long crop; needs plenty of water" },
];
