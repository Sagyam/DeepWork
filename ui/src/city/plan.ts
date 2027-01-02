// City theme, step 1: lays the theme-agnostic world out as a 3D city plan.
// Pure and deterministic (seeded per plot) so it is unit tested; the
// three.js side only builds meshes from what this returns.
//
// Each block holds 8 lots (4 x 2) ringed by road. Where the blocks go, and
// which lot is where, is the daemon's master plan (`World.layout`): a block
// shows once land in it is bought, a park once its level opens. A world
// with no layout (tests, an older daemon) fills blocks outward from the
// centre in rings, every fourth one a park. Lots are roomy, with yards,
// drives and parking.
import { DISTRICT_SIZE, type Construction, type Layout, type LotInfo, type Plot, type SiteInfo, type World } from "../proto";

export const LOT = 16;
/** Kerb to kerb plus the pavements either side. */
export const ROAD = 12;
export const PAVEMENT = 2;
export const BLOCK_X = 4 * LOT;
export const BLOCK_Z = 2 * LOT;
export const PITCH_X = BLOCK_X + ROAD;
export const PITCH_Z = BLOCK_Z + ROAD;

export type Kind = "cottage" | "shop" | "apartment" | "office" | "landmark";
export const KINDS: Kind[] = ["cottage", "shop", "apartment", "office", "landmark"];

/**
 * Building types per kind, from the seed, for a lot with no blueprint (the
 * plan gives every designed lot one). Each is drawn by a model in DEFS
 * (real.ts); plan.test.ts checks that.
 */
export const STYLES: Record<Kind, [string, number][]> = {
  cottage: [["classic", 0.55], ["modern", 0.25], ["aframe", 0.2]],
  shop: [["classic", 0.5], ["diner", 0.25], ["factory", 0.25]],
  apartment: [["classic", 0.6], ["townhouse", 0.4]],
  office: [["classic", 1]],
  landmark: [["deco", 0.6], ["supertall", 0.4]],
};

/**
 * What a blueprint is drawn as: its model's kind and style (DEFS in
 * real.ts), and the model itself. Kept here so the plan stays pure.
 */
export const DESIGNS: Record<string, { kind: Kind; style: string }> = {
  c1: { kind: "cottage", style: "classic" },
  c2: { kind: "cottage", style: "classic" },
  c3: { kind: "cottage", style: "modern" },
  c8: { kind: "cottage", style: "modern" },
  c4: { kind: "cottage", style: "aframe" },
  c5: { kind: "cottage", style: "classic" },
  c6: { kind: "cottage", style: "classic" },
  c7: { kind: "cottage", style: "classic" },
  c9: { kind: "cottage", style: "classic" },
  s1: { kind: "shop", style: "classic" },
  s2: { kind: "shop", style: "classic" },
  s3: { kind: "shop", style: "diner" },
  s4: { kind: "shop", style: "factory" },
  s5: { kind: "shop", style: "classic" },
  s6: { kind: "shop", style: "factory" },
  s7: { kind: "shop", style: "classic" },
  s8: { kind: "shop", style: "diner" },
  s9: { kind: "shop", style: "classic" },
  s10: { kind: "shop", style: "classic" },
  s11: { kind: "shop", style: "factory" },
  a1: { kind: "apartment", style: "classic" },
  a2: { kind: "apartment", style: "townhouse" },
  a3: { kind: "apartment", style: "classic" },
  a4: { kind: "apartment", style: "classic" },
  a5: { kind: "apartment", style: "classic" },
  a6: { kind: "apartment", style: "classic" },
  a7: { kind: "apartment", style: "townhouse" },
  o1: { kind: "office", style: "classic" },
  o2: { kind: "office", style: "classic" },
  o3: { kind: "office", style: "classic" },
  o4: { kind: "office", style: "classic" },
  o5: { kind: "office", style: "classic" },
  l1: { kind: "landmark", style: "deco" },
  l2: { kind: "landmark", style: "supertall" },
  l3: { kind: "landmark", style: "deco" },
  l4: { kind: "landmark", style: "supertall" },
};

/**
 * How the town's buildings (docs/GAME.md) are drawn: by their model, or,
 * for `water`, `square` and `park`, laid out by models.ts itself.
 */
export const PUBLIC: Record<string, { kind: Kind; style: string; model?: string }> = {
  water: { kind: "shop", style: "water" },
  power: { kind: "shop", style: "substation", model: "p1" },
  school: { kind: "apartment", style: "school", model: "e1" },
  clinic: { kind: "shop", style: "clinic", model: "h1" },
  fire_station: { kind: "shop", style: "firestation", model: "f1" },
  square: { kind: "shop", style: "square" },
  park: { kind: "shop", style: "park" },
  police: { kind: "apartment", style: "police", model: "e2" },
  library: { kind: "apartment", style: "library", model: "e3" },
  hospital: { kind: "office", style: "hospital", model: "h2" },
  city_hall: { kind: "landmark", style: "cityhall", model: "l5" },
  monument: { kind: "landmark", style: "monument", model: "l7" },
  bus_station: { kind: "landmark", style: "busstation", model: "l14" },
  museum: { kind: "landmark", style: "museum", model: "l8" },
  theatre: { kind: "landmark", style: "theatre", model: "l9" },
  cathedral: { kind: "landmark", style: "cathedral", model: "l10" },
};

/**
 * Needs whose building outgrows its kind's model: the City's power station
 * and pumping station, where the Hamlet and Town make do with a substation
 * and the water tower.
 */
export const NEED_LOOKS: Record<string, { kind: Kind; style: string; model: string }> = {
  "city-power": { kind: "shop", style: "powerstation", model: "p2" },
  "city-water": { kind: "shop", style: "pumping", model: "w2" },
};

/** The look a lot gets from its blueprint, its need or its kind; none from an older daemon. */
export function lookOf(design: string | null | undefined, kind: string | undefined, need?: string): { kind: Kind; style: string; model?: string } | undefined {
  if (design && DESIGNS[design]) return { ...DESIGNS[design], model: design };
  if (need && NEED_LOOKS[need]) return NEED_LOOKS[need];
  return kind ? PUBLIC[kind] : undefined;
}

/** How far each type stands back from the street, front wall to lot edge. */
const FRONT: Record<string, number> = { cottage: 3.4, shop: 1.2, diner: 1.4, factory: 1.0, substation: 1.2, firestation: 3.4, school: 1.0, clinic: 0.6, cityhall: 0.6, police: 1.0, library: 0.6, hospital: 0.4, powerstation: 0.3, pumping: 1.0, apartment: 2.2, townhouse: 2.6, office: 2.6 };

export type ParkKind = "plaza" | "park" | "sports";
const PARKS: ParkKind[] = ["plaza", "park", "sports", "park"];

export interface Spec {
  index: number;
  kind: Kind;
  /** One of STYLES[kind]. */
  style: string;
  grade: number;
  /** Centre of the building's footprint on the ground plane. */
  x: number;
  z: number;
  /** Rotation about Y so the front (local +z) faces its road. */
  rot: number;
  /** The lot's centre is this far behind the building (local -z). */
  yard: number;
  /** The ground it stands on: one lot, or a landmark's site. Absent: one lot. */
  lotW?: number;
  lotD?: number;
  w: number;
  d: number;
  floors: number;
  floorH: number;
  /** Body height, without roof furniture. */
  height: number;
  /** Indexes into the renderer's palettes. */
  wall: number;
  accent: number;
  /** Per-building randomness for details (window pattern, roof gear). */
  seed: number;
  damage: number;
  rubble: boolean;
  /** A realistic model to draw it with (its blueprint); otherwise one of its style's, from the seed. */
  model?: string;
  /** Came out rare: drawn with a gilded finial. */
  shiny?: boolean;
  /** The plan's lot id and the building's name, for picking. */
  lot?: string;
  name?: string;
}

export interface SiteSpec extends Spec {
  /** 0 to 1; a stopwatch pulses near the top of its current grade. */
  progress: number;
  surrendering: boolean;
  stopwatch: boolean;
}

export interface ParkSpec {
  x: number;
  z: number;
  kind: ParkKind;
  seed: number;
  /** From the master plan: the block's index, and what stands on each of its spots. */
  block?: number;
  decorations?: (string | null)[];
}

/** A block centre and the road class (0 lane to 3 avenue) of its north, south, west and east streets. */
export interface BlockSpec {
  x: number;
  z: number;
  roads: [number, number, number, number];
}

/** Without a master plan, every street looks like a boulevard. */
const BOULEVARDS: BlockSpec["roads"] = [2, 2, 2, 2];

export interface CityPlan {
  /** Block centres in use (including the one the site is on, and parks), growth order. */
  blocks: BlockSpec[];
  parks: ParkSpec[];
  buildings: Spec[];
  site: SiteSpec | null;
  /** Sites standing half built while another is worked on. */
  paused: SiteSpec[];
  /** Empty lots in used blocks: grass, maybe a tree. */
  /** `forSale`: its land is not bought yet. */
  emptyLots: { x: number; z: number; rot?: number; w?: number; d?: number; seed: number; forSale?: boolean }[];
  /** Street names painted on the road, mid-way along each street's built stretch. */
  labels: { name: string; x: number; z: number; alongX: boolean }[];
  /** Per shown block (its centre): the streets meeting at its north-east corner, for a sign post there. */
  signs: { x: number; z: number; ew: string; ns: string }[];
  /** Neighbourhood names over the middle of their shown blocks, read when zoomed out. */
  hoods: { name: string; x: number; z: number }[];
  /** Trees outside the city, more with the tier. */
  trees: { x: number; z: number; s: number; seed: number }[];
  bounds: { minX: number; maxX: number; minZ: number; maxZ: number };
  tier: number;
}

/** mulberry32, seeded from a u64 that JSON may have rounded to a double. */
export function rng(seed: number): () => number {
  let s = (Math.floor(seed / 2 ** 32) ^ Math.imul(seed >>> 0, 0x9e3779b1)) | 0;
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Square spiral: (0,0), (1,0), (1,1), (0,1), (-1,1), (-1,0), ... */
export function spiral(n: number): [number, number][] {
  const out: [number, number][] = [];
  let x = 0;
  let y = 0;
  let dx = 1;
  let dy = 0;
  let leg = 1;
  let walked = 0;
  let turns = 0;
  while (out.length < n) {
    out.push([x, y]);
    x += dx;
    y += dy;
    if (++walked === leg) {
      walked = 0;
      [dx, dy] = [-dy, dx];
      if (++turns % 2 === 0) leg++;
    }
  }
  return out;
}

let order: [number, number][] = [];

/**
 * Grid cells by distance from the centre in metres (then by angle), so the
 * city grows as a disc even though blocks are wider than deep. Fixed: a
 * cell's place in the order never changes as the city grows.
 */
export function cells(n: number): [number, number][] {
  if (order.length < n) {
    const R = Math.max(12, Math.ceil(Math.sqrt(n)) + 4);
    const all: [number, number][] = [];
    for (let x = -R; x <= R; x++) for (let y = -R; y <= R; y++) all.push([x, y]);
    const key = ([x, y]: [number, number]) => Math.round(Math.hypot(x * PITCH_X, y * PITCH_Z) * 1000);
    const ang = ([x, y]: [number, number]) => (Math.atan2(y, x) + 2 * Math.PI) % (2 * Math.PI);
    all.sort((a, b) => key(a) - key(b) || ang(a) - ang(b));
    order = all;
  }
  return order.slice(0, n);
}

/** Every fourth cell from the third is a park. */
export const isPark = (cell: number) => cell >= 2 && (cell - 2) % 4 === 0;

/** The cell a district's block takes: the district-th cell that is not a park. */
export function districtCell(district: number): number {
  const before = district < 2 ? 0 : 1 + Math.floor((district - 2) / 3);
  return district + before;
}

function cellCentre(cell: number): { x: number; z: number } {
  const [bx, bz] = cells(cell + 1)[cell];
  return { x: bx * PITCH_X, z: bz * PITCH_Z };
}

export function blockCentre(district: number): { x: number; z: number } {
  return cellCentre(districtCell(district));
}

/** The master plan of the world last laid out by `plan()`. */
let layout: Layout | null = null;

/**
 * Lot centre, facing and size for a plot index. Front row faces -z, back row
 * +z. A landmark's site spans `cols` slots and both rows, facing its slot's street.
 */
export function lot(index: number): { x: number; z: number; rot: number; w: number; d: number } {
  const planned = layout?.lots[index];
  const block = planned && layout!.blocks[planned.block];
  if (!block) return { ...slotPlace(blockCentre(Math.floor(index / DISTRICT_SIZE)), index % DISTRICT_SIZE), w: LOT, d: LOT };
  const c = { x: block.x * PITCH_X, z: block.y * PITCH_Z };
  const cols = planned.cols ?? 1;
  if ((planned.rows ?? 1) < 2) return { ...slotPlace(c, planned.slot), w: LOT * cols, d: LOT };
  const col = planned.slot % 4;
  return { x: c.x - BLOCK_X / 2 + (col + cols / 2) * LOT, z: c.z, rot: planned.slot >= 4 ? 0 : Math.PI, w: LOT * cols, d: 2 * LOT };
}

/** The slots a planned lot covers: its own, or a landmark site's. */
function covered(l: LotInfo): number[] {
  const cols = l.cols ?? 1;
  const col = l.slot % 4;
  const rows = (l.rows ?? 1) > 1 ? [0, 1] : [Math.floor(l.slot / 4)];
  return rows.flatMap((r) => Array.from({ length: cols }, (_, i) => r * 4 + col + i));
}

/** A slot of the block centred on `c`: 0-3 west to east facing -z, 4-7 facing +z. */
function slotPlace(c: { x: number; z: number }, k: number): { x: number; z: number; rot: number } {
  const col = k % 4;
  const back = k >= 4;
  return {
    x: c.x - BLOCK_X / 2 + LOT / 2 + col * LOT,
    z: c.z + (back ? LOT / 2 : -LOT / 2),
    rot: back ? 0 : Math.PI,
  };
}

const between = (r: () => number, a: number, b: number) => a + (b - a) * r();
const pick = (r: () => number, n: number) => Math.floor(r() * n);

/** Shape of a building of a grade, from its seed; `look` forces its kind and style. */
export function shape(grade: number, seed: number, look?: { kind: Kind; style: string }) {
  const r = rng(seed);
  const g = Math.min(4, Math.max(0, grade));
  const kind = look?.kind ?? KINDS[g];
  let w: number, d: number, floors: number, floorH: number;
  switch (kind) {
    case "cottage":
      [w, d, floors, floorH] = [between(r, 6, 7.5), between(r, 5.5, 7), 1, 3.2];
      break;
    case "shop":
      [w, d, floors, floorH] = [between(r, 8, 9.5), between(r, 7, 9), 2 + pick(r, 2), 3.4];
      break;
    case "apartment":
      [w, d, floors, floorH] = [between(r, 8.5, 9.8), between(r, 8.5, 9.8), 4 + pick(r, 4), 3.1];
      break;
    case "office":
      [w, d, floors, floorH] = [between(r, 9, 10.2), between(r, 9, 10.2), 9 + pick(r, 6), 3.5];
      break;
    case "landmark":
      [w, d, floors, floorH] = [10.4, 10.4, 18 + pick(r, 8), 3.5];
      break;
  }
  const [wall, accent, own] = [pick(r, 8), pick(r, 6), Math.floor(r() * 2 ** 31)];
  // Drawn after the rest, so adding styles left the older buildings' sizes alone.
  let u = r();
  const style = look?.style ?? STYLES[kind].find(([, p]) => (u -= p) < 0)?.[0] ?? STYLES[kind][0][0];
  if (style === "diner") floors = 1;
  if (style === "factory" || style === "substation" || style === "powerstation" || style === "pumping") [floors, floorH] = [1, 5];
  if (style === "townhouse") floors = Math.min(floors, 3 + pick(r, 2));
  if (style === "school") floors = 2;
  if (style === "clinic") floors = 1;
  if (style === "police") floors = 2;
  if (style === "library") floors = 1;
  if (style === "cityhall") [w, d, floors] = [10.4, 10.4, 4];
  if (style === "monument") [w, d, floors] = [8.8, 8.8, 3];
  if (style === "busstation") [w, d, floors] = [26, 23.8, 2];
  if (style === "museum") [w, d, floors] = [54.3, 24.2, 2];
  if (style === "theatre") [w, d, floors] = [51.2, 27.1, 2];
  if (style === "cathedral") [w, d, floors] = [57.6, 30.4, 3];
  return { kind, style, grade: g, w, d, floors, floorH, height: floors * floorH, wall, accent, seed: own };
}

/** Where a building stands on its lot: set back from the street, yard behind. */
function placed(index: number, s: ReturnType<typeof shape>) {
  const l = lot(index);
  const front = FRONT[s.style] ?? FRONT[s.kind];
  const yard = front === undefined ? 0 : l.d / 2 - s.d / 2 - front;
  return { x: l.x + Math.sin(l.rot) * yard, z: l.z + Math.cos(l.rot) * yard, rot: l.rot, yard, lotW: l.w, lotD: l.d };
}

function spec(p: Plot): Spec {
  const look = lookOf(p.design, p.kind, p.need);
  const s = shape(p.grade, p.seed, look);
  return {
    index: p.index,
    ...s,
    ...placed(p.index, s),
    damage: Math.min(2, p.damage),
    rubble: p.rubble,
    ...(look?.model ? { model: look.model } : {}),
    ...(p.shiny ? { shiny: true } : {}),
    ...(p.lot ? { lot: p.lot, name: p.name } : {}),
  };
}

function siteSpec(c: Construction, elapsedSecs: number): SiteSpec {
  const look = lookOf(c.design, c.kind, c.need);
  const s = shape(c.grade, c.seed, look);
  const progress = c.progress_permille === null ? 0.8 + 0.2 * ((elapsedSecs % 900) / 900) : c.progress_permille / 1000;
  return {
    index: c.index,
    ...s,
    ...placed(c.index, s),
    ...(look?.model ? { model: look.model } : {}),
    ...(c.lot ? { lot: c.lot, name: c.name } : {}),
    damage: 0,
    rubble: false,
    progress: Math.min(1, Math.max(0, progress)),
    surrendering: c.surrendering,
    stopwatch: c.progress_permille === null,
  };
}

function pausedSpec(site: SiteInfo): SiteSpec {
  const look = lookOf(site.design, site.kind, site.need);
  const s = shape(KINDS.indexOf(look?.kind ?? "cottage"), site.seed, look);
  return {
    index: site.index,
    ...s,
    ...placed(site.index, s),
    ...(look?.model ? { model: look.model } : {}),
    lot: site.lot,
    name: site.name,
    damage: 0,
    rubble: false,
    progress: Math.min(1, site.done_secs / Math.max(1, site.build_secs)),
    surrendering: false,
    stopwatch: false,
  };
}

/** How the plan's park kinds are drawn. */
const PARK_LOOKS: Record<string, ParkKind> = { green: "park", plaza: "plaza", park: "park", sports: "sports" };

export function plan(w: World, elapsedSecs = 0): CityPlan {
  layout = w.layout?.lots.length ? w.layout : null;
  const siteIndex = w.construction?.index ?? -1;
  // Sites standing between sessions; the session's own one is drawn live.
  const standing = (w.sites ?? []).filter((s) => s.index !== siteIndex);
  const buildings = w.plots.filter((p) => p.index !== siteIndex).map(spec);
  const site = w.construction ? siteSpec(w.construction, elapsedSecs) : null;
  const paused = standing.map(pausedSpec);
  const taken = new Set([...buildings.map((b) => b.index), ...paused.map((s) => s.index), siteIndex]);

  let blocks: BlockSpec[];
  /** Blocks of lots, without parks. */
  let districts: number;
  const parks: ParkSpec[] = [];
  const emptyLots: CityPlan["emptyLots"] = [];
  const labels: CityPlan["labels"] = [];
  const signs: CityPlan["signs"] = [];
  const hoods: CityPlan["hoods"] = [];
  if (layout) {
    const L = layout;
    // A block shows once land in it is bought (or something stands on it).
    const shown = new Set(L.lots.flatMap((l, i) => (l.owned || taken.has(i) ? [l.block] : [])));
    L.blocks.forEach((b, i) => {
      if (b.park && b.open) parks.push({ x: b.x * PITCH_X, z: b.y * PITCH_Z, kind: PARK_LOOKS[b.park] ?? "park", seed: i * 7919 + 17, block: i, decorations: b.spots.map((s) => s.decoration) });
    });
    if (shown.size === 0) shown.add(L.lots[0]?.block ?? 0);
    districts = shown.size;
    const roadClass = (axis: "ew" | "ns", line: number, along: number) => L.streets.find((s) => s.axis === axis && s.line === line && along >= s.from && along <= s.to)?.class ?? 0;
    const spec = (bx: number, by: number): BlockSpec => ({
      x: bx * PITCH_X,
      z: by * PITCH_Z,
      roads: [roadClass("ew", by, bx), roadClass("ew", by + 1, bx), roadClass("ns", bx, by), roadClass("ns", bx + 1, by)],
    });
    blocks = [...[...shown].sort((a, b) => a - b).map((i) => spec(L.blocks[i].x, L.blocks[i].y)), ...L.blocks.filter((b) => b.park && b.open).map((b) => spec(b.x, b.y))];
    L.lots.forEach((l, i) => {
      if (shown.has(l.block) && !taken.has(i)) emptyLots.push({ ...lot(i), seed: i * 2654435761, ...(l.owned ? {} : { forSale: true }) });
    });
    // Each street's name, on the middle block along it of those shown.
    const cellsShown = blocks.map((b) => [Math.round(b.x / PITCH_X), Math.round(b.z / PITCH_Z)]);
    for (const st of L.streets) {
      const along = cellsShown
        .filter(([bx, by]) => (st.axis === "ew" ? (by === st.line || by + 1 === st.line) && bx >= st.from && bx <= st.to : (bx === st.line || bx + 1 === st.line) && by >= st.from && by <= st.to))
        .map(([bx, by]) => (st.axis === "ew" ? bx : by));
      if (!along.length) continue;
      const sorted = [...new Set(along)].sort((a, b) => a - b);
      const mid = sorted[Math.floor((sorted.length - 1) / 2)];
      labels.push(st.axis === "ew" ? { name: st.name, x: mid * PITCH_X, z: (st.line - 0.5) * PITCH_Z + 2, alongX: true } : { name: st.name, x: (st.line - 0.5) * PITCH_X + 2, z: mid * PITCH_Z, alongX: false });
    }
    // Street signs where the north and east streets of a block meet.
    const streetOn = (axis: "ew" | "ns", line: number, along: number) => L.streets.find((s) => s.axis === axis && s.line === line && along >= s.from && along <= s.to)?.name;
    for (const [bx, by] of cellsShown) {
      const ew = streetOn("ew", by, bx);
      const ns = streetOn("ns", bx + 1, by);
      if (ew && ns) signs.push({ x: bx * PITCH_X, z: by * PITCH_Z, ew, ns });
    }
    // Each neighbourhood's name over the middle of its blocks shown.
    for (const h of L.neighbourhoods ?? []) {
      const on = h.blocks.filter((i) => shown.has(i)).map((i) => L.blocks[i]);
      if (!on.length) continue;
      hoods.push({ name: h.name, x: (on.reduce((a, b) => a + b.x, 0) / on.length) * PITCH_X, z: (on.reduce((a, b) => a + b.y, 0) / on.length) * PITCH_Z });
    }
    // Slots the plan has no lot for yet are grass, not for sale.
    for (const bi of shown) {
      const b = L.blocks[bi];
      for (let k = 0; k < DISTRICT_SIZE; k++) {
        if (!L.lots.some((l) => l.block === bi && covered(l).includes(k))) emptyLots.push({ ...slotPlace({ x: b.x * PITCH_X, z: b.y * PITCH_Z }, k), seed: (bi * 8 + k) * 40503 + 7 });
      }
    }
  } else {
    const lots = Math.max(0, siteIndex + 1, ...w.plots.map((p) => p.index + 1), ...standing.map((s) => s.index + 1));
    districts = Math.max(1, Math.ceil(lots / DISTRICT_SIZE));
    const last = districtCell(districts - 1);
    for (let c = 0, n = 0; c < last; c++) if (isPark(c)) parks.push({ ...cellCentre(c), kind: PARKS[n++ % PARKS.length], seed: c * 7919 + 17 });
    blocks = [...Array.from({ length: districts }, (_, d) => blockCentre(d)), ...parks.map(({ x, z }) => ({ x, z }))].map((b) => ({ ...b, roads: BOULEVARDS }));
    for (let i = 0; i < districts * DISTRICT_SIZE; i++) if (!taken.has(i)) emptyLots.push({ ...lot(i), seed: i * 2654435761 });
  }

  const half = { x: PITCH_X / 2, z: PITCH_Z / 2 };
  const bounds = {
    minX: Math.min(...blocks.map((b) => b.x)) - half.x,
    maxX: Math.max(...blocks.map((b) => b.x)) + half.x,
    minZ: Math.min(...blocks.map((b) => b.z)) - half.z,
    maxZ: Math.max(...blocks.map((b) => b.z)) + half.z,
  };

  // A ring of countryside around the city; denser parkland at higher tiers.
  const r = rng(0x7ee5 + districts);
  const trees: CityPlan["trees"] = [];
  const count = 40 + w.tier * 30 + districts * 6;
  const pad = 70;
  for (let i = 0; i < count * 4 && trees.length < count; i++) {
    const x = between(r, bounds.minX - pad, bounds.maxX + pad);
    const z = between(r, bounds.minZ - pad, bounds.maxZ + pad);
    const inside = x > bounds.minX - 3 && x < bounds.maxX + 3 && z > bounds.minZ - 3 && z < bounds.maxZ + 3;
    if (!inside) trees.push({ x, z, s: between(r, 0.7, 1.4), seed: Math.floor(r() * 2 ** 31) });
  }

  return { blocks, parks, buildings, site, paused, emptyLots, labels, signs, hoods, trees, bounds, tier: w.tier };
}

/**
 * True on the town's streets: each block's asphalt slab (scene.ts) is its
 * whole pitch, so the roads ringing it, centre line and outer streets
 * included. `margin` widens it, for props whose crowns spread.
 */
export function onStreets(blocks: { x: number; z: number }[], x: number, z: number, margin = 0): boolean {
  return blocks.some((b) => Math.abs(x - b.x) <= PITCH_X / 2 + margin && Math.abs(z - b.z) <= PITCH_Z / 2 + margin);
}

/** A closed path that can be sampled by distance travelled. */
export interface Loop {
  length: number;
  /** Position and heading (rotation about y that turns +z to the direction of travel) at distance d. */
  at(d: number): { x: number; z: number; heading: number };
}

/**
 * A loop around a block centre, `hx` / `hz` out from it, with rounded
 * corners. Travel keeps the block on the right (right-hand traffic: a car
 * in the lane next to its block drives with the kerb on its right).
 */
export function blockLoop(cx: number, cz: number, hx: number, hz: number, r: number): Loop {
  const pts: [number, number][] = [];
  const arc = (ox: number, oz: number, a0: number) => {
    for (let i = 0; i <= 6; i++) {
      const a = a0 + (Math.PI / 2) * (i / 6);
      pts.push([ox + r * Math.cos(a), oz + r * Math.sin(a)]);
    }
  };
  arc(cx + hx - r, cz - hz + r, -Math.PI / 2);
  arc(cx + hx - r, cz + hz - r, 0);
  arc(cx - hx + r, cz + hz - r, Math.PI / 2);
  arc(cx - hx + r, cz - hz + r, Math.PI);
  pts.push(pts[0]);
  const cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const length = cum[cum.length - 1];
  return {
    length,
    at(d: number) {
      const t = ((d % length) + length) % length;
      let i = 1;
      while (i < cum.length - 1 && cum[i] < t) i++;
      const seg = cum[i] - cum[i - 1] || 1;
      const k = (t - cum[i - 1]) / seg;
      const [x0, z0] = pts[i - 1];
      const [x1, z1] = pts[i];
      return { x: x0 + (x1 - x0) * k, z: z0 + (z1 - z0) * k, heading: Math.atan2(x1 - x0, z1 - z0) };
    },
  };
}
