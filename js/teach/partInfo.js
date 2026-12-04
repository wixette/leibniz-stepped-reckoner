// What a label says about a part (M3): its name and, for parts that hold a value, the
// current value. A part's position is named by its decimal place in words ("Result wheel ·
// tens"), never by an index, so the only number in a label is the value, shown apart from
// the name (A3-10). Names come from the message files (js/l10n), in every language (A3-1).
// Pure logic: the page renders it, the tests check it.

/** @import * as THREE from "three" */
import { gltfName } from "../scene/rig.js";
import { locale, t, tn } from "../l10n/l10n.js";
/** @import { Locale } from "../l10n/l10n.js" */
/** @import { Machine } from "../sim/machine.js" */

/**
 * @typedef {object} PartInfo
 * @property {string} name
 * @property {string | null} value
 * @property {boolean} [red]
 */

const SUP = "⁰¹²³⁴⁵⁶⁷⁸⁹";
/** @param {number} n */
const sup = (n) => String(n).split("").map((d) => SUP[Number(d)]).join("");

/**
 * A decimal place in words; from 10⁴ on as a power of ten ("10⁴ place").
 * @param {number} k
 * @param {Locale} [loc]
 * @returns {string}
 */
export function placeWord(k, loc = locale()) {
  return k < 4 ? t(`place.${k}`, {}, loc) : t("place.pow", { pow: `10${sup(k)}` }, loc);
}

/**
 * Parts named by their place (index = decimal place, or the input digit for the carriage's
 * parts), and parts with one name. Live parts (wheels, knobs, drums...) are in partInfo().
 */
const PLACED = /** @type {const} */ ([
  ["pm.drum_shaft.", "part.drumShaft"],
  ["pm.lever.", "part.lever"],
  ["pm.zweihorn_r.", "part.zweihornRipple"],
  ["pm.zweihorn.", "part.zweihorn"],
  ["pi.five_horn_s.", "part.store"],
  ["pi.five_horn_sr.", "part.rippleStar"],
  ["pm.setting_stop.", "part.settingStop"],
]);
const SINGLE = /** @type {const} */ ([
  ["frame.base", "part.base"],
  ["frame.lead_screw", "part.leadScrew"],
  ["frame.static", "part.frame"],
  ["pi.window", "part.windows"],
  ["pm.carriage_cover", "part.carriageCover"],
  ["pm.carriage_panel", "part.carriagePanel"],
  ["pm.main_crank", "part.mainCrank"],
  ["pm.large_gear_a", "part.largeGear"],
  ["pm.large_gear_b", "part.largeGear"],
  ["pm.large_gear_c", "part.largeGear"],
  ["pm.counter_shaft", "part.counterShaft"],
  ["pm.counter_k", "part.counterStarWheel"],
  ["pm.counter_l", "part.counterCrownWheel"],
  ["pm.counter_n", "part.counterGearN"],
  ["pm.counter_frame", "part.counterFrame"],
  ["pm.counter_leaf", "part.counterLeaf"],
  ["frame.springs", "part.detentSprings"],
  ["frame.spring_bars", "part.springBar"],
  ["pm.magna_rota_detent", "part.magnaDetent"],
  ["pm.carriage_catch", "part.detentCatch"],
]);

/** The named parts within a part's node (the build's zones, glTF extras), by message key. */
export const ZONE_KEYS = /** @type {const} */ ([
  "part.counterStop",
  "part.pentagon",
  "part.fiveHornP",
  "part.detentWheel",
  "part.einzahn",
  "part.tenWheel",
  "part.receivingGear",
  "part.fingerLever",
  "part.digitDisc",
  "part.settingPinion",
  "part.drumGear",
  "part.longGear",
  "part.bearingBar",
  "part.leadNut",
  "part.slideShoe",
  "part.detentCatch",
  "part.rearBearings",
  "part.beamFront",
  "part.beamMiddle",
  "part.beamBack",
  "part.registerBar",
  "part.rearBeam",
  "part.registerFrameBar",
]);

/**
 * The message key of the named part of a node at a world point (the first of its zones that
 * holds the point), or null: one node can hold several parts that move together, such as a
 * carry store's shaft, five-horn, detent wheel and pentagon.
 * @param {THREE.Object3D} node
 * @param {THREE.Vector3} point world
 * @returns {string | null}
 */
export function zoneKey(node, point) {
  const ex = /** @type {{ zone_keys?: string; zone_boxes?: number[] }} */ (node.userData);
  if (!ex.zone_keys || !ex.zone_boxes) return null;
  const p = node.worldToLocal(point.clone());
  const keys = ex.zone_keys.split(",");
  const b = ex.zone_boxes;
  for (let i = 0; i < keys.length; i++) {
    const o = i * 6;
    if (p.x >= b[o] && p.y >= b[o + 1] && p.z >= b[o + 2] && p.x <= b[o + 3] && p.y <= b[o + 4] && p.z <= b[o + 5]) return keys[i];
  }
  return null;
}

/**
 * A part's label renamed for the named part at a point: its place, if any, kept.
 * @param {string} name the part's label name ("Carry store · tens")
 * @param {string} key the named part's message key
 * @param {Locale} [loc]
 * @returns {string}
 */
export function zoneName(name, key, loc = locale()) {
  const at = name.indexOf(" · ");
  return t(key, {}, loc) + (at >= 0 ? name.slice(at) : "");
}

/** Every message key a part name can use (A3-1). */
export const PART_KEYS = [
  ...ZONE_KEYS,
  ...PLACED.map(([, k]) => k),
  ...SINGLE.map(([, k]) => k),
  "part.wheel",
  "part.store",
  "part.dial",
  "part.plate",
  "part.drum",
  "part.rack",
  "part.magna",
  "part.pin",
  "part.counter",
  "part.carriage",
];

/**
 * @param {string} node glTF node name (dots stripped)
 * @param {string} base node name with a trailing dot ("pi.sum_wheel.")
 * @returns {number | null}
 */
function index(node, base) {
  const r = new RegExp(`^${gltfName(base)}(\\d+)$`).exec(node);
  return r ? Number(r[1]) : null;
}

/**
 * Name and live value of a part, by its glTF node name (dots stripped, e.g. "pisum_wheel3"),
 * or null for parts without a live value (partName() names those).
 * Carriage parts are named by the place of the input they set (knob j = 10^j of the input).
 * @param {string} node
 * @param {Machine} m
 * @param {Locale} [loc]
 * @returns {PartInfo | null}
 */
export function partInfo(node, m, loc = locale()) {
  /**
   * @param {string} key
   * @param {number} k
   */
  const named = (key, k) => `${t(key, {}, loc)} · ${placeWord(k, loc)}`;
  /** @type {number | null} */
  let k;
  if ((k = index(node, "pi.sum_wheel.")) !== null) return { name: named("part.wheel", k), value: String(m.shownDigits()[k]) };
  if ((k = index(node, "pi.carry_store.")) !== null) return { name: named("part.store", k), value: t(`value.store.${m.carryStates()[k]}`, {}, loc) };
  if ((k = index(node, "pm.setting_dial.")) !== null) return { name: named("part.dial", k), value: String(m.settings[k]) };
  if ((k = index(node, "pm.setting_disc.")) !== null) return { name: named("part.dial", k), value: String(m.settings[k]) };
  if ((k = index(node, "pm.setting_plate.")) !== null) return { name: named("part.plate", k), value: String(m.settings[k]) };
  if ((k = index(node, "pm.drum.")) !== null) return { name: named("part.drum", k), value: String(m.settings[k]) };
  if ((k = index(node, "pm.setting_rack.")) !== null) return { name: named("part.rack", k), value: String(m.settings[k]) };
  if (node === gltfName("pm.magna_rota")) return { name: t("part.magna", {}, loc), value: null };
  if (node === gltfName("pm.counter_ring") || node === gltfName("pm.counter_plate")) {
    const turns = m.countedTurns();
    const n = Math.abs(turns);
    return { name: t("part.counter", {}, loc), value: turns < 0 ? tn("value.back", n, {}, loc) : tn("value.turns", n, {}, loc), red: turns < 0 };
  }
  if (node === gltfName("pm.counter_pin") || node === gltfName("pm.counter_pin_park")) {
    return { name: t("part.pin", {}, loc), value: m.pin === null ? null : t("value.hole", { n: m.pin }, loc) };
  }
  if (node === gltfName("pm.carriage")) {
    const o = m.offset;
    return { name: t("part.carriage", {}, loc), value: o === 0 ? t("value.home", {}, loc) : tn("value.placesLeft", o, {}, loc) };
  }
  return null;
}

/**
 * The name of a part without a live value, by its glTF node name, or null.
 * @param {string} node
 * @param {Locale} [loc]
 * @returns {string | null}
 */
export function partName(node, loc = locale()) {
  for (const [base, key] of PLACED) {
    const k = index(node, base);
    if (k !== null) return `${t(key, {}, loc)} · ${placeWord(k, loc)}`;
  }
  for (const [name, key] of SINGLE) if (node === gltfName(name)) return t(key, {}, loc);
  return null;
}
