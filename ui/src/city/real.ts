// City theme: the models (ui/blender/real, docs/APP.md), the only thing the
// city is drawn with. `bun run models` writes public/models/: <id>.glb
// (pieces as nodes, materials named by role), <id>_ao.png (AO baked on the
// lightmap UVs) and tex/, the shared texture library. Release builds
// download them instead (models.ts), so the base is set at startup.
//
// This module loads the models and owns their materials: PBR from the
// library with baked AO and world-space weathering, and window glass that
// shows a room behind it (interior.ts). models.ts stacks the pieces.
import { bills, FILMS, posters, programmes } from "./cinema";
import * as THREE from "three";
import { GLTFLoader, type GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { KTXLoader } from "three/examples/jsm/loaders/KTXLoader.js";
import { glass, interiorUniforms, type RoomKind } from "./interior";
import type { Kind } from "./plan";
import { signal, walkLeft } from "./roads";

export { interiorUniforms };

let BASE = `${import.meta.env.BASE_URL}models/`;
/** Whether PNGs sit beside the BC7 files; the downloaded pack has none. */
let hasPng = true;

/** Where the models load from (models.ts); call before loadReal. */
export function useModels(base: string, png: boolean) {
  BASE = base;
  hasPng = png;
}

export interface RealPart {
  role: string;
  geo: THREE.BufferGeometry;
}

interface Loaded {
  pieces: Map<string, RealPart[]>;
  ao: THREE.Texture;
}

const loaded = new Map<string, Loaded>();

/** How a model sits in the city: its size, how it stacks, where its chimney smokes. */
export interface RealDef {
  id: string;
  /** The plan's kind and style it draws (STYLES, DESIGNS in plan.ts). */
  kind: Kind;
  style: string;
  /** Footprint (x, z) in metres, eaves, porch and steps included; front faces +z. */
  w: number;
  d: number;
  /** Stand-back from the street to the front of the footprint. */
  front: number;
  /** Storeys for the plan's floor count. */
  floors(plan: number): number;
  /**
   * Pieces bottom to top for `floors` storeys, without the roof if not `roof`;
   * `total` is the finished building's storeys, for models whose stack
   * depends on it (a setback) while it is being built or is damaged.
   */
  stack(floors: number, roof: boolean, r: () => number, total: number): { piece: string; y: number; ry?: number }[];
  /** Height of the body (top of the last storey, or the eaves). */
  top(floors: number): number;
  /** Height with the roof. */
  height(floors: number): number;
  /** Chimney smoke, building-local. */
  smoke?: (floors: number) => THREE.Vector3;
  /** The colour debris takes when it collapses. */
  debris: number;
  /**
   * The main walls' box [w, d, x, z], building-local, where it is smaller than
   * the footprint (a portico, steps or a canopy in front): the ruin's
   * stumps of wall stand on it.
   */
  walls?: [number, number, number, number];
  /** The box [w, d, x, z] the highest part stands on, where it is only part of the building (a tower): loose chunks, smoke and fire at the top keep to it. */
  crown?: [number, number, number, number];
  /** A piece for the broken top at damage 2 and 3, in place of loose chunks and stumps. */
  ruin?: { piece: string; y: number; ry?: number };
  /** A piece that turns (a windmill's sails) round `axis` at `at`, building-local. It stands still once damaged, and is gone at damage 2. */
  rotor?: { piece: string; at: [number, number, number]; axis: [number, number, number] };
  /** Stand-back on a landmark's site, bigger than a lot (a forecourt). */
  siteFront?: number;
}

const A1_G = 4.5;
const A1_FL = 3.1;
const A2_G = 5.6;
const A2_FL = 3.3;
const A2_TF = 3.1;
const A7_G = 4.5;
const A7_FL = 3.2;
const C1_PLATE = 6.1;
const C2_PLATE = 4.0;
const C3_G = 3.3;
const C3_TOP = 6.3;
const C4_TOP = 3.35;
const C4_RIDGE = 7.8;
const C5_PLATE = 3.6;
const C6_PLATE = 3.45;
const C6_RIDGE = 5.55;
const C8_E = 3.0;
const C8_RIDGE = 6.78;
/** C9's storeys, and the finial on its turret. */
const C9_G = 4.0;
const C9_E = 7.0;
const C9_HAT = 13.7;
const C7_G = 3.0;
const C7_TOP = 5.6;
const C7_RIDGE = 9.34;
const S1_G = 4.45;
const S1_FL = 3.3;
const S2_G = 4.5;
const S2_F1 = 3.3;
const S2_F2 = 3.2;
/** S2's frieze, cornice and roof above its top storey: the slates start 1.04 m up, the stacks top out 4.8 m up. */
const S2_EAVES = 1.04;
const S3_TOP = 3.36;
/** S10's wall head: the roof piece (parapets, crown, blade sign, bow roof) stands on it. */
const S10_E = 7.6;
/** S11's granary eaves: the roof piece (the granary's tiles, the mill's cap) stands on it. */
const S11_E = 4.6;
/** S9's eaves line: the roof piece (gables, slates, lantern) stands on it. */
const S9_E = 7.0;
/** S8's wall head: the roof piece (parapet, fin tower) stands on it. */
const S8_TOP = 3.8;
const S4_TOP = 5.3;
const S7_G = 4.25;
const S7_FL = 3.15;
const P1_EAVES = 3.0;
const F1_G = 5.0;
const F1_FL = 3.4;
const E1_G = 4.6;
const E1_FL = 3.9;
const H1_H = 3.6;
const L5_G = 1.4 + 4.8;
const L5_FL = 4.4;
// The monument's piece bases (l7_monument.py): the shaft's foot, its middle, the capital.
const L7_SHAFT = 6.1;
const L7_MID = 15.05;
const L7_CAP = 24.0;
/** The bus station's hall parapet (l14_bus.py): the tower piece stands on it. */
const L14_HALL = 7.6;
/** The museum's pieces (l8_museum.py): the upper storey's base, the capitals' tops. */
const L8_G = 7.0;
const L8_TOP = 12.0;
/** The theatre's pieces (l9_theatre.py): the loggia's floor, the columns' tops. */
const L9_G = 6.0;
const L9_UP = 14.0;
/** The cathedral's pieces (l10_cathedral.py): the towers' first string, the nave's cornice, the belfries' cornice. */
const L10_G = 8.6;
const L10_UP = 18.4;
const L10_BEL = 29.6;
const E2_G = 4.4;
const E2_FL = 3.7;
const E3_TOP = 1.3 + 6.0;
const P2_HT = 10.5;
const W2_EAV = 7.4;
const H2_PH = 4.8;
const H2_FL = 3.5;
const A3_G = 3.2;
const A3_FL = 2.9;
const A4_G = 3.6;
const A4_FL = 3.0;
/** A4's stair tower over the roof: the glass blocks to 3.3 m, the steps to 5.2, the flagpole to 10.3. */
const A4_TOWER = 5.2;
const A6_G = 3.8;
const A6_FL = 3.1;
/** A6's penthouse over the roof slab: its oversailing roof at 3.45 m, the solar panels to 4.2. */
const A6_PENT = 3.45;
const A5_G = 4.6;
const A5_NOBLE = 3.5;
const A5_FL = 3.2;
const A5_LAST = 3.0;
/** A5's walls: the ground storey, the étage noble, typical storeys, the fifth floor. */
const a5Top = (floors: number) => A5_G + A5_NOBLE + Math.max(0, floors - 3) * A5_FL + A5_LAST;
/** A5's mansard over the cornice: the brisis and terrasson to 4.5 m, the pots to 6.0 m. */
const A5_MANSARD = 4.5;
const O1_G = 5.4;
const O1_FL = 3.6;
/** Where O1 steps back: after about two thirds of its storeys, never at the top. */
const o1Lower = (total: number) => Math.min(total - 1, Math.max(2, Math.round(total * 0.68)));
const O2_G = 6.0;
const O2_FL = 3.7;
/** O2's crown ring above its roof slab; the mast reaches 11.6 m. */
const O2_CROWN = 5.0;
const O3_G = 5.0;
const O3_FL = 3.7;
/** O3's service towers above its roof slab: the lids, then the warning light to 6.0 m. */
const O3_TOWERS = 4.4;
const O4_G = 6.0;
const O4_FL = 3.7;
/** O4's attic, entablature and parapet above its last storey; the water tank reaches 12 m. */
const O4_TOP = 5.25;
const O5_G = 4.6;
const O5_FL = 3.5;
/** O5's roof edge and the end walls' caps above its last storey; the butterfly roof reaches 4.6 m, the flagpole 10. */
const O5_TOP = 0.85;
const L1_G = 6.0;
const L1_FL = 3.5;
/** L1's crown above its top storey: the lit stages to 12.8 m, the spire to 29.6 m. */
const L1_CROWN = 12.8;
const S5_G = 5.2;
const S5_FL = 4.0;
const L3_G = 7.0;
const L3_FL = 3.6;
/** L3's crown above its top storey: the lancet arcade to 7.9 m, the spire and finial to 23.5 m. */
const L3_CROWN = 7.9;
const L2_G = 7.0;
const L2_FL = 3.8;
/** L2's crown above its top storey: the parapet and the lantern to 17.4 m, the spire to 42 m. */
const L2_CROWN = 17.4;
const L4_G = 6.0;
const L4_FL = 3.8;
const L4_CROWN = 12.2;
/** Each L4 storey turns six degrees beyond the one below. */
const L4_TWIST = Math.PI / 30;

export const DEFS: Record<string, RealDef> = {
  a1: {
    id: "a1",
    kind: "apartment",
    style: "classic",
    w: 14,
    d: 12,
    front: 1.0,
    floors: (plan) => Math.max(3, plan),
    stack(floors, roof, r) {
      // Ground storey, then the first, typical storeys (balconies; two kinds,
      // alternating from a random start) and the top storey, then the roof.
      const upper = Math.max(2, floors - 1);
      const out = [{ piece: "ground", y: 0 }];
      const flip = r() < 0.5 ? 1 : 0;
      for (let f = 0; f < upper; f++) {
        const last = f === upper - 1 && roof;
        const piece = f === 0 ? "first" : last ? "last" : (f + flip) % 2 ? "floor_a" : "floor_b";
        out.push({ piece, y: A1_G + f * A1_FL });
      }
      if (roof) out.push({ piece: "roof", y: A1_G + upper * A1_FL });
      return out;
    },
    top: (floors) => A1_G + Math.max(2, floors - 1) * A1_FL,
    height: (floors) => A1_G + Math.max(2, floors - 1) * A1_FL + 2.3,
    debris: 0x8a4e3c,
  },
  a2: {
    id: "a2",
    kind: "apartment",
    style: "townhouse",
    // Three houses wall to wall, the stoops in front.
    w: 15.6,
    d: 13.63,
    front: 0.8,
    // Storeys over the garden storey: the parlour, typical storeys, the top storey.
    floors: (plan) => Math.min(4, Math.max(3, plan)),
    stack(floors, roof) {
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      let y = A2_G;
      for (let f = 2; f < floors; f++, y += A2_FL) out.push({ piece: "floor", y });
      if (floors > 1) out.push({ piece: "top", y });
      if (floors > 1 && roof) out.push({ piece: "roof", y: y + A2_TF });
      return out;
    },
    top: (floors) => (floors > 1 ? A2_G + (floors - 2) * A2_FL + A2_TF : A2_G),
    height: (floors) => A2_G + (floors - 2) * A2_FL + A2_TF + 1.45,
    // The front stack on the first party wall.
    smoke: (floors) => new THREE.Vector3(-2.6, A2_G + (floors - 2) * A2_FL + A2_TF + 3.5, 1.08),
    debris: 0x6e4a3a,
  },
  a7: {
    id: "a7",
    kind: "apartment",
    style: "townhouse",
    // Three canal houses wall to wall, the stoops in front.
    w: 15.0,
    d: 12.5,
    front: 0.6,
    floors: (plan) => Math.min(4, Math.max(3, plan)),
    stack(floors, roof) {
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      for (let f = 1; f < floors; f++) out.push({ piece: "floor", y: A7_G + (f - 1) * A7_FL });
      if (roof) out.push({ piece: "roof", y: A7_G + (floors - 1) * A7_FL });
      return out;
    },
    top: (floors) => A7_G + (floors - 1) * A7_FL,
    // The neck gable's pediment.
    height: (floors) => A7_G + (floors - 1) * A7_FL + 6.1,
    // The front stack on the first party wall.
    smoke: (floors) => new THREE.Vector3(-2.5, A7_G + (floors - 1) * A7_FL + 5.3, 0.55),
    debris: 0x6a3a2e,
  },
  a3: {
    id: "a3",
    kind: "apartment",
    // A1's sibling: the classic apartment with balconies.
    style: "classic",
    // The roof slab oversails the walls and the balconies in front.
    w: 15.6,
    d: 13.0,
    // A strip of lawn and the path to the entrance.
    front: 2.4,
    floors: (plan) => Math.min(8, Math.max(3, plan)),
    stack(floors, roof, r) {
      // The ground storey, typical storeys (two kinds, alternating from a random start), the roof.
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      const flip = r() < 0.5 ? 1 : 0;
      for (let f = 1; f < floors; f++) out.push({ piece: (f + flip) % 2 ? "floor_a" : "floor_b", y: A3_G + (f - 1) * A3_FL });
      if (roof) out.push({ piece: "roof", y: A3_G + (floors - 1) * A3_FL });
      return out;
    },
    top: (floors) => A3_G + (floors - 1) * A3_FL,
    // The roof slab; the bulkhead and the aerials stand higher.
    height: (floors) => A3_G + (floors - 1) * A3_FL + 0.47,
    debris: 0xd8d4c8,
  },
  a4: {
    id: "a4",
    kind: "apartment",
    // The classic apartment, the moderne way.
    style: "classic",
    // The corner balconies reach 1.2 m round the walls, the tower and its canopy 1.65 m out in front.
    w: 15.6,
    d: 14.3,
    front: 0.4,
    floors: (plan) => Math.min(7, Math.max(3, plan)),
    stack(floors, roof, r) {
      // The ground storey, typical storeys (two kinds, alternating from a random start), the roof.
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      const flip = r() < 0.5 ? 1 : 0;
      for (let f = 1; f < floors; f++) out.push({ piece: (f + flip) % 2 ? "floor_a" : "floor_b", y: A4_G + (f - 1) * A4_FL });
      if (roof) out.push({ piece: "roof", y: A4_G + (floors - 1) * A4_FL });
      return out;
    },
    top: (floors) => A4_G + (floors - 1) * A4_FL,
    height: (floors) => A4_G + (floors - 1) * A4_FL + A4_TOWER,
    debris: 0xeee0cc,
    walls: [13.2, 11, 0, 0],
  },
  a6: {
    id: "a6",
    kind: "apartment",
    // The classic apartment as it is built now.
    style: "classic",
    // The lobby canopy and the planter stand 1.4 m out in front.
    w: 14.2,
    d: 14.4,
    front: 0.6,
    floors: (plan) => Math.min(8, Math.max(3, plan)),
    stack(floors, roof, r) {
      // The ground storey, typical storeys (the loggias' checkerboard: two kinds, alternating from a random start), the roof.
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      const flip = r() < 0.5 ? 1 : 0;
      for (let f = 1; f < floors; f++) out.push({ piece: (f + flip) % 2 ? "floor_a" : "floor_b", y: A6_G + (f - 1) * A6_FL });
      if (roof) out.push({ piece: "roof", y: A6_G + (floors - 1) * A6_FL });
      return out;
    },
    top: (floors) => A6_G + (floors - 1) * A6_FL,
    height: (floors) => A6_G + (floors - 1) * A6_FL + A6_PENT,
    debris: 0x9a6a54,
    walls: [14, 11.5, 0, 0],
  },
  a5: {
    id: "a5",
    kind: "apartment",
    // The classic apartment, Paris's way.
    style: "classic",
    // The balconies stand 0.85 m out in front; the cornice and stacks within it behind.
    w: 15.6,
    d: 13.7,
    // Right on the pavement, as on a boulevard.
    front: 0.4,
    floors: (plan) => Math.min(7, Math.max(4, plan)),
    stack(floors, roof, r) {
      // The ground storey, the étage noble, typical storeys (two kinds,
      // alternating from a random start), the fifth floor under the roof.
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      if (floors > 1) out.push({ piece: "noble", y: A5_G });
      const flip = r() < 0.5 ? 1 : 0;
      let y = A5_G + A5_NOBLE;
      for (let f = 2; f < floors; f++) {
        const last = f === floors - 1 && roof;
        out.push({ piece: last ? "last" : (f + flip) % 2 ? "floor_a" : "floor_b", y });
        y += last ? A5_LAST : A5_FL;
      }
      if (roof) out.push({ piece: "roof", y });
      return out;
    },
    top: a5Top,
    height: (floors) => a5Top(floors) + A5_MANSARD,
    smoke: (floors) => new THREE.Vector3(6.95, a5Top(floors) + 6.3, 1.0),
    debris: 0xd8ccb4,
  },
  c1: {
    id: "c1",
    kind: "cottage",
    style: "classic",
    w: 10,
    d: 11.8,
    front: 2.0,
    floors: () => 2,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: C1_PLATE }] : [])],
    top: () => C1_PLATE,
    height: () => 8.8,
    smoke: () => new THREE.Vector3(-4.6, 9.9, 0.2),
    debris: 0xd8d2c4,
  },
  c2: {
    id: "c2",
    kind: "cottage",
    style: "classic",
    w: 12.4,
    d: 9.7,
    front: 3.0,
    floors: () => 2,
    // One storey and the loft under the hip: the body to the wall plate, then the roof.
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: C2_PLATE }] : [])],
    top: () => C2_PLATE,
    height: () => 7.9,
    smoke: () => new THREE.Vector3(0.45, 9.4, -0.125),
    debris: 0x8a4e3c,
  },
  c3: {
    id: "c3",
    kind: "cottage",
    style: "modern",
    w: 12.2,
    d: 10.3,
    // Room for the car in front of the garage.
    front: 4.0,
    floors: () => 2,
    stack: (floors, roof) => [
      ...(floors > 0 ? [{ piece: "ground", y: 0 }] : []),
      ...(floors > 1 ? [{ piece: "upper", y: C3_G }] : []),
      ...(floors > 1 && roof ? [{ piece: "roof", y: C3_TOP }] : []),
    ],
    top: (floors) => (floors > 1 ? C3_TOP : C3_G),
    height: () => C3_TOP + 0.45,
    smoke: () => new THREE.Vector3(-4.6, C3_TOP + 1.6, -2.2),
    debris: 0xe4e0d6,
  },
  c8: {
    id: "c8",
    kind: "cottage",
    style: "modern",
    // The barn, gable to the street, and the carport on its right; the step in front, the deck behind.
    w: 10.7,
    d: 12.0,
    front: 2.4,
    floors: () => 2,
    // The walls to the eaves; the roof carries the gables and the loft.
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: C8_E }] : [])],
    top: () => C8_E,
    height: () => C8_RIDGE + 0.05,
    smoke: () => new THREE.Vector3(-0.2, C8_RIDGE + 1.1, -3.1),
    debris: 0x3a3a3a,
  },
  c4: {
    id: "c4",
    kind: "cottage",
    style: "aframe",
    w: 8.6,
    d: 12,
    front: 1.5,
    floors: () => 2,
    // The body stops at the loft floor; the roof is the rest of the A.
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: C4_TOP }] : [])],
    top: () => C4_TOP,
    height: () => C4_RIDGE + 0.2,
    smoke: () => new THREE.Vector3(-1.0, C4_RIDGE + 0.8, -3.38),
    debris: 0x8a6a4c,
  },
  c5: {
    id: "c5",
    kind: "cottage",
    style: "classic",
    // The porch stands out in front; the water butt behind.
    w: 10,
    d: 8.4,
    front: 2.4,
    floors: () => 2,
    // One storey and the rooms in the roof, lit by the dormers: the walls to the plate, then the roof.
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: C5_PLATE }] : [])],
    top: () => C5_PLATE,
    height: () => 7.6,
    smoke: () => new THREE.Vector3(-4.59, 9.3, -0.35),
    debris: 0xb8aa8c,
  },
  c6: {
    id: "c6",
    kind: "cottage",
    style: "classic",
    // The porch and its steps in front, the back stoop behind; the eaves stand 0.75 m out.
    w: 10.6,
    d: 12.6,
    front: 1.0,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: C6_PLATE }] : [])],
    top: () => C6_PLATE,
    height: () => C6_RIDGE + 0.2,
    smoke: () => new THREE.Vector3(4.75, C6_RIDGE + 0.8, -1.6),
    debris: 0xa89478,
  },
  c7: {
    id: "c7",
    kind: "cottage",
    style: "classic",
    // The cross gable jetties out in front; the stack stands out on the left.
    w: 10,
    d: 7.4,
    front: 2.5,
    floors: () => 2,
    stack: (floors, roof) => [
      ...(floors > 0 ? [{ piece: "ground", y: 0 }] : []),
      ...(floors > 1 ? [{ piece: "upper", y: C7_G }] : []),
      ...(floors > 1 && roof ? [{ piece: "roof", y: C7_TOP }] : []),
    ],
    top: (floors) => (floors > 1 ? C7_TOP : C7_G),
    height: () => C7_RIDGE + 0.1,
    smoke: () => new THREE.Vector3(-4.37, C7_RIDGE + 2.3, -0.22),
    debris: 0xd8cfc0,
  },
  c9: {
    id: "c9",
    kind: "cottage",
    style: "classic",
    // The porch round the turret and its steps in front, the stack on the left.
    w: 12.0,
    d: 12.6,
    front: 1.5,
    floors: () => 2,
    stack: (floors, roof) => [
      ...(floors > 0 ? [{ piece: "ground", y: 0 }] : []),
      ...(floors > 1 ? [{ piece: "upper", y: C9_G }] : []),
      ...(floors > 1 && roof ? [{ piece: "roof", y: C9_E }] : []),
    ],
    top: (floors) => (floors > 1 ? C9_E : C9_G),
    height: () => C9_HAT,
    smoke: () => new THREE.Vector3(-5.12, 12.2, -2.55),
    debris: 0xd8d0c0,
    walls: [7.8, 7.6, -1.1, -1.8],
  },
  s1: {
    id: "s1",
    kind: "shop",
    style: "classic",
    w: 9.3,
    d: 11,
    front: 1.0,
    floors: (plan) => Math.min(3, Math.max(2, plan)),
    stack(floors, roof, r) {
      // The shop, one or two storeys of flats, the roof; most shops have an awning.
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      if (floors > 0 && r() < 0.75) out.push({ piece: "awning", y: 0 });
      for (let f = 1; f < floors; f++) out.push({ piece: "floor", y: S1_G + (f - 1) * S1_FL });
      if (roof) out.push({ piece: "roof", y: S1_G + (floors - 1) * S1_FL });
      return out;
    },
    top: (floors) => S1_G + (floors - 1) * S1_FL,
    height: (floors) => S1_G + (floors - 1) * S1_FL + 2.2,
    smoke: (floors) => new THREE.Vector3(-4.1, S1_G + (floors - 1) * S1_FL + 2.9, -1.6),
    debris: 0x8a4e3c,
  },
  s2: {
    id: "s2",
    kind: "shop",
    style: "classic",
    // The block with its cornice all round; the oriel and balconettes stay inside it.
    w: 11.1,
    d: 12.6,
    // A terrace of umbrella tables between the café and the pavement.
    front: 3.2,
    floors: (plan) => Math.min(3, Math.max(2, plan)),
    stack(floors, roof) {
      // The café, the piano nobile, the top storey if there is one, the roof.
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      if (floors > 1) out.push({ piece: "first", y: S2_G });
      if (floors > 2) out.push({ piece: "second", y: S2_G + S2_F1 });
      if (roof) out.push({ piece: "roof", y: DEFS.s2.top(floors) });
      return out;
    },
    top: (floors) => S2_G + (floors > 1 ? S2_F1 : 0) + (floors > 2 ? S2_F2 : 0),
    height: (floors) => DEFS.s2.top(floors) + 4.8,
    // The front stack on the party wall.
    smoke: (floors) => new THREE.Vector3(-4.55, DEFS.s2.top(floors) + S2_EAVES + 3.75, 2.4),
    debris: 0xd8c8a8,
  },
  s3: {
    id: "s3",
    kind: "shop",
    style: "diner",
    // The body and the kitchen behind, eaves to eaves; the pylon stands in front, on the forecourt.
    w: 14.2,
    d: 10.4,
    front: 3.4,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: S3_TOP }] : [])],
    top: () => S3_TOP,
    height: () => 5.45,
    // The kitchen's exhaust fan.
    smoke: () => new THREE.Vector3(-1.2, 4.05, -3.4),
    debris: 0xb4b8bc,
  },
  s8: {
    id: "s8",
    kind: "shop",
    style: "diner",
    // The canopy's fascia to the back wall, the air post to the pylon sign.
    w: 14.2,
    d: 12.8,
    front: 1.2,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: S8_TOP }] : [])],
    top: () => S8_TOP,
    // The fin tower's cap.
    height: () => S8_TOP + 5.5,
    debris: 0xe8e2d4,
  },
  s9: {
    id: "s9",
    kind: "shop",
    style: "classic",
    // The eaves and gutters, the quoins and copings; the steps are inside it.
    w: 14.8,
    d: 13.4,
    front: 2.2,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: S9_E }] : [])],
    top: () => S9_E,
    // The ridge; the lantern's finials reach 13.6 m.
    height: () => S9_E + 4.2,
    debris: 0x8a4e3c,
    walls: [13.6, 13.0, 0, 0],
  },
  s10: {
    id: "s10",
    kind: "shop",
    style: "classic",
    // The front's corners to the screen wall; the marquee hangs 2.7 m out over the set-back.
    w: 13.6,
    d: 10.8,
    front: 3.0,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: S10_E }] : [])],
    top: () => S10_E,
    // The tower's crown; the blade's globe is at 14.4 m.
    height: () => 12.2,
    debris: 0xd8ccb8,
  },
  s11: {
    id: "s11",
    kind: "shop",
    style: "factory",
    // The stage round the tower, the granary beside it; the sails sweep wider, above the roofs.
    w: 14.2,
    d: 10.0,
    front: 2.4,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: S11_E }] : [])],
    // The tower's curb; the granary's eaves are at S11_E.
    top: () => 11.6,
    // The cap's finial; the top sail reaches 19 m.
    height: () => 15.4,
    debris: 0x8a4e3c,
    walls: [4.0, 4.0, -1.9, 0],
    crown: [3.6, 3.6, -1.9, 0],
    rotor: { piece: "sails", at: [-1.9, 12.75, 3.55], axis: [0, 0.139, 0.99] },
  },
  s7: {
    id: "s7",
    kind: "shop",
    style: "classic",
    // The cornice and finial; the awnings stand into the set-back.
    w: 11.8,
    d: 11.6,
    front: 1.6,
    floors: (plan) => Math.min(3, Math.max(2, plan)),
    stack(floors, roof, r) {
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      if (floors > 0 && r() < 0.85) out.push({ piece: "awning", y: 0 });
      for (let f = 1; f < floors; f++) out.push({ piece: "floor", y: S7_G + (f - 1) * S7_FL });
      if (roof) out.push({ piece: "roof", y: S7_G + (floors - 1) * S7_FL });
      return out;
    },
    top: (floors) => S7_G + (floors - 1) * S7_FL,
    // The chimney's pots; the date panel is lower.
    height: (floors) => S7_G + (floors - 1) * S7_FL + 2.33,
    smoke: (floors) => new THREE.Vector3(-5.12, S7_G + (floors - 1) * S7_FL + 2.4, -2.25),
    debris: 0x8a4e3c,
  },
  s4: {
    id: "s4",
    kind: "shop",
    style: "factory",
    // The shed and its loading dock, the boiler house and the stack beside it.
    w: 13.5,
    d: 10.4,
    // A concrete apron in front of the dock.
    front: 3.0,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: S4_TOP }] : [])],
    top: () => S4_TOP,
    // The sawtooth's gables; the stack rises to 17.3 m.
    height: () => 7.85,
    smoke: () => new THREE.Vector3(5.4, 17.6, 1.2),
    debris: 0x8a4e3c,
  },
  s6: {
    id: "s6",
    kind: "shop",
    style: "factory",
    // The brewhouse tower and the store range; the casks stand in front of it.
    w: 13.2,
    d: 8.4,
    front: 3.0,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: 7.4 }] : [])],
    top: () => 7.4,
    // The tower's ridge; the vane rises 3.7 m more.
    height: () => 19.0,
    smoke: () => new THREE.Vector3(4.4, 13.8, -2.3),
    debris: 0x8a4e3c,
  },
  s5: {
    id: "s5",
    kind: "shop",
    style: "classic",
    // The store; its canopy stands 2 m out in front of the footprint, over the set-back.
    w: 14,
    d: 12,
    front: 2.2,
    floors: (plan) => Math.min(4, Math.max(2, plan)),
    stack(floors, roof) {
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      for (let f = 1; f < floors; f++) out.push({ piece: "floor", y: S5_G + (f - 1) * S5_FL });
      if (roof) out.push({ piece: "roof", y: S5_G + (floors - 1) * S5_FL });
      return out;
    },
    top: (floors) => S5_G + (floors - 1) * S5_FL,
    // The attic, cornice and parapet; the clock's centre rises 2.2 m more.
    height: (floors) => S5_G + (floors - 1) * S5_FL + 2.9,
    debris: 0xc8bca4,
  },
  p1: {
    id: "p1",
    kind: "shop",
    style: "substation",
    // The fenced compound (p1_substation.py); the gate on the street side.
    w: 14,
    d: 12,
    front: 1.2,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: P1_EAVES }] : [])],
    // The switch house's eaves; the gantry and poles stand to 8.6 m.
    top: () => P1_EAVES,
    height: () => 8.6,
    debris: 0x9a9890,
  },
  f1: {
    id: "f1",
    kind: "shop",
    style: "firestation",
    // The engine house with the hose tower proud of its back right corner.
    w: 11.4,
    d: 13.3,
    // A concrete apron before the bays.
    front: 3.4,
    floors: () => 2,
    stack: (floors, roof) => [
      ...(floors > 0 ? [{ piece: "ground", y: 0 }] : []),
      ...(floors > 1 ? [{ piece: "floor", y: F1_G }] : []),
      ...(roof ? [{ piece: "roof", y: F1_G + F1_FL }] : []),
    ],
    top: (floors) => (floors > 1 ? F1_G + F1_FL : F1_G),
    // The parapet; the hose tower's finial is at 20.5 m.
    height: () => F1_G + F1_FL + 1.3,
    smoke: () => new THREE.Vector3(-5.12, F1_G + F1_FL + 3.0, -1.0),
    debris: 0x8a4e3c,
  },
  e1: {
    id: "e1",
    kind: "apartment",
    style: "school",
    // The schoolhouse with its eaves; the entrance steps reach 1.8 m out in front.
    w: 15.1,
    d: 13.6,
    front: 1.0,
    floors: () => 2,
    stack: (floors, roof) => [
      ...(floors > 0 ? [{ piece: "ground", y: 0 }] : []),
      ...(floors > 1 ? [{ piece: "floor", y: E1_G }] : []),
      ...(roof ? [{ piece: "roof", y: E1_G + E1_FL }] : []),
    ],
    top: (floors) => (floors > 1 ? E1_G + E1_FL : E1_G),
    // The ridge; the cupola's weathervane is at 16 m.
    height: () => E1_G + E1_FL + 3.9,
    smoke: () => new THREE.Vector3(2.4, E1_G + E1_FL + 5.55, 0),
    debris: 0x8a4e3c,
  },
  h1: {
    id: "h1",
    kind: "shop",
    style: "clinic",
    // The storey with its oversailing roof, the ambulance bay on the right
    // and the entrance canopy, ramp and steps reaching 2.8 m out in front.
    w: 17.4,
    d: 15.2,
    front: 0.6,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: H1_H }] : [])],
    top: () => H1_H,
    // The fascia; the plant screen and flue stand to 5.5 m.
    height: () => H1_H + 0.5,
    debris: 0xd8d4c8,
  },
  l5: {
    id: "l5",
    kind: "landmark",
    style: "cityhall",
    // The block with its cornice, the portico and its steps (l5_cityhall.py
    // moves itself back so this is centred).
    w: 15.3,
    d: 14.3,
    front: 0.6,
    floors: () => 2,
    stack: (floors, roof) => [
      ...(floors > 0 ? [{ piece: "ground", y: 0 }] : []),
      ...(floors > 1 ? [{ piece: "floor", y: L5_G }] : []),
      ...(roof ? [{ piece: "roof", y: L5_G + L5_FL }] : []),
    ],
    top: (floors) => (floors > 1 ? L5_G + L5_FL : L5_G),
    // The balustrade; the clock tower's dome and flagpole reach 25 m.
    height: () => L5_G + L5_FL + 2.0,
    debris: 0xc8bca4,
    walls: [14.4, 10, 0, -1.675],
    // On its half block, a forecourt in front and a garden behind.
    siteFront: 9.5,
  },
  l7: {
    id: "l7",
    kind: "landmark",
    style: "monument",
    // The bottom step; the column stands in the middle of it.
    w: 8.8,
    d: 8.8,
    front: 4,
    floors: () => 3,
    stack: (floors, roof) => [
      ...(floors > 0 ? [{ piece: "base", y: 0 }] : []),
      ...(floors > 1 ? [{ piece: "lower", y: L7_SHAFT }] : []),
      ...(floors > 2 ? [{ piece: "upper", y: L7_MID }] : []),
      ...(roof ? [{ piece: "top", y: L7_CAP }] : []),
    ],
    top: (floors) => [0, L7_SHAFT, L7_MID, L7_CAP][floors] ?? L7_CAP,
    // The tip of the flame.
    height: () => L7_CAP + 7.5,
    debris: 0xd8d0c0,
    walls: [4.4, 4.4, 0, 0],
    // In the middle of its half block, a plaza all round.
    siteFront: 11.6,
  },
  l8: {
    id: "l8",
    kind: "landmark",
    style: "museum",
    // The bottom step to the back cornice, pavilion to pavilion
    // (l8_museum.py moves itself so this is centred).
    w: 54.3,
    d: 24.2,
    front: 0.6,
    floors: () => 2,
    stack: (floors, roof) => [
      ...(floors > 0 ? [{ piece: "ground", y: 0 }] : []),
      ...(floors > 1 ? [{ piece: "upper", y: L8_G }] : []),
      ...(roof ? [{ piece: "roof", y: L8_TOP }] : []),
    ],
    top: (floors) => (floors > 1 ? L8_TOP : L8_G),
    // The ridge of the court's glass roof.
    height: () => 20.3,
    debris: 0xd8d0c0,
    // The galleries, pavilion to pavilion; the portico and steps stand before them.
    walls: [53.2, 16.6, 0, -3.47],
    // On its whole block: a forecourt and lawns in front, a hedge behind.
    siteFront: 4.4,
  },
  l9: {
    id: "l9",
    kind: "landmark",
    style: "theatre",
    // Turned a quarter round: its front (the canopy) to the site's +x, which
    // on its block is west, to Founders' Square; the dock to -x. Sizes are
    // the site's: canopy to dock along x, the foyer's cornice across z.
    w: 51.2,
    d: 27.1,
    front: 0.6,
    floors: () => 2,
    stack: (floors, roof) => [
      ...(floors > 0 ? [{ piece: "ground", y: 0, ry: Math.PI / 2 }] : []),
      ...(floors > 1 ? [{ piece: "upper", y: L9_G, ry: Math.PI / 2 }] : []),
      ...(roof ? [{ piece: "roof", y: L9_UP, ry: Math.PI / 2 }] : []),
    ],
    top: (floors) => (floors > 1 ? L9_UP : L9_G),
    // The gilt figure on the fly tower's gable.
    height: () => 35,
    debris: 0xd4ccbc,
    // The foyer, drum and fly tower, the site's way round.
    walls: [44, 24, 0.2, 0],
    // In the middle of its block, sides to the two avenues.
    siteFront: 2.45,
  },
  l10: {
    id: "l10",
    kind: "landmark",
    style: "cathedral",
    // Turned a quarter round like the theatre: its west front to the site's
    // +x, across the street from the Green, the apse to -x. The site's sizes:
    // steps to apse along x, transept to transept across z.
    w: 57.6,
    d: 30.4,
    front: 0.6,
    floors: () => 3,
    stack: (floors, roof) => [
      ...(floors > 0 ? [{ piece: "ground", y: 0, ry: Math.PI / 2 }] : []),
      ...(floors > 1 ? [{ piece: "upper", y: L10_G, ry: Math.PI / 2 }] : []),
      ...(floors > 2 ? [{ piece: "crown", y: L10_UP, ry: Math.PI / 2 }] : []),
      ...(roof ? [{ piece: "roof", y: L10_BEL, ry: Math.PI / 2 }] : []),
    ],
    top: (floors) => [0, L10_G, L10_UP, L10_BEL][floors] ?? L10_BEL,
    // The crosses on the spires.
    height: () => 53.3,
    debris: 0xd8ccb4,
    walls: [44, 9.8, -4.5, 0],
    // Jagged towers, two gables and charred trusses in the crown's place.
    ruin: { piece: "ruin", y: L10_UP, ry: Math.PI / 2 },
    // In the middle of its block, its sides to Mill Lane and the back street.
    siteFront: 0.8,
  },
  l14: {
    id: "l14",
    kind: "landmark",
    style: "busstation",
    // The marquee's front to the back of the platform canopy, wing to wing
    // (l14_bus.py moves itself so this is centred).
    w: 26,
    d: 23.8,
    front: 1.2,
    floors: () => 2,
    stack: (floors, roof) => [
      ...(floors > 0 ? [{ piece: "body", y: 0 }] : []),
      ...(floors > 1 ? [{ piece: "shed", y: 0 }] : []),
      ...(roof ? [{ piece: "tower", y: L14_HALL }] : []),
    ],
    top: () => L14_HALL,
    // The tower's mast.
    height: () => 18.4,
    debris: 0xb88c6c,
    // The hall: the wings are lower than its parapet, where the stumps stand.
    walls: [12, 9.4, 0, 4.8],
    // At the front of its half block, the bus lanes and the platform behind.
    siteFront: 1.2,
  },
  e2: {
    id: "e2",
    kind: "apartment",
    style: "police",
    // The station with its cornice; the doorcase steps and the lamp reach 1.4 m out.
    w: 12.9,
    d: 11.4,
    front: 1.0,
    floors: () => 2,
    stack: (floors, roof) => [
      ...(floors > 0 ? [{ piece: "ground", y: 0 }] : []),
      ...(floors > 1 ? [{ piece: "floor", y: E2_G }] : []),
      ...(roof ? [{ piece: "roof", y: E2_G + E2_FL }] : []),
    ],
    top: (floors) => (floors > 1 ? E2_G + E2_FL : E2_G),
    // The parapet; the hip's ridge and chimneys reach 5.6 m above it, the flagpole 8 m.
    height: () => E2_G + E2_FL + 1.5,
    smoke: () => new THREE.Vector3(3.2, E2_G + E2_FL + 0.78 + 2.6 + 1.8, 2.2),
    debris: 0xc8c0b0,
    walls: [12, 10, 0, 0],
  },
  e3: {
    id: "e3",
    kind: "apartment",
    style: "library",
    // The library with its portico, steps and lions (e3_library.py moves
    // itself back so this is centred).
    w: 14.2,
    d: 14.3,
    front: 0.6,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "ground", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: E3_TOP }] : [])],
    top: () => E3_TOP,
    // The parapet; the dome's lantern reaches 14.6 m.
    height: () => E3_TOP + 1.9,
    debris: 0x8a4e3c,
    walls: [14, 10, 0, -2.05],
  },
  h2: {
    id: "h2",
    kind: "office",
    style: "hospital",
    // The podium with the stair tower and the emergency canopy (h2_hospital.py
    // moves itself so this is centred); wards stacked on it.
    w: 15.5,
    d: 15.0,
    front: 0.4,
    floors: (plan) => Math.max(4, Math.min(6, plan - 6)),
    stack(floors, roof) {
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      for (let f = 1; f < floors; f++) out.push({ piece: "ward", y: H2_PH + (f - 1) * H2_FL });
      if (roof) out.push({ piece: "roof", y: H2_PH + Math.max(0, floors - 1) * H2_FL });
      return out;
    },
    top: (floors) => H2_PH + Math.max(0, floors - 1) * H2_FL,
    // The parapet; the helipad's net and the H sign reach 3.5 m above it.
    height: (floors) => H2_PH + Math.max(0, floors - 1) * H2_FL + 1.0,
    debris: 0xd0ccc0,
    walls: [14, 12, 0.35, -1.5],
  },
  p2: {
    id: "p2",
    kind: "shop",
    style: "powerstation",
    // The turbine hall in front, the boiler house and the conveyor behind.
    w: 15.8,
    d: 15.6,
    front: 0.3,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: P2_HT }] : [])],
    top: () => P2_HT,
    // The boiler house's parapet; the chimneys reach 34 m.
    height: () => 16.2,
    smoke: () => new THREE.Vector3(3.0, 34.2, -4.0),
    debris: 0x8a4e3c,
    walls: [14, 14, 0, 0],
  },
  w2: {
    id: "w2",
    kind: "shop",
    style: "pumping",
    // The engine house and boiler house, the railed yard in front
    // (w2_pumping.py moves itself so this is centred).
    w: 14.0,
    d: 14.4,
    front: 0.5,
    floors: () => 1,
    stack: (floors, roof) => [...(floors > 0 ? [{ piece: "body", y: 0 }] : []), ...(roof ? [{ piece: "roof", y: W2_EAV }] : [])],
    top: () => W2_EAV,
    // The ridge; the lantern reaches 12.7 m, the chimney 24 m.
    height: () => W2_EAV + 3.6,
    smoke: () => new THREE.Vector3(4.6, 24.2, -5.4),
    debris: 0x8a4e3c,
    walls: [9, 11, -1.9, -1.3],
  },
  o1: {
    id: "o1",
    kind: "office",
    style: "classic",
    // The lower block; the colonnade is inside it, the plaza in front.
    w: 14.4,
    d: 11.2,
    front: 3.0,
    floors: (plan) => Math.max(6, plan),
    stack(floors, roof, _r, total) {
      // The lobby, the lower block's storeys, the terrace where it steps
      // back, the upper block's storeys, the roof.
      const lower = o1Lower(Math.max(total, floors));
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      for (let f = 1; f < floors; f++) {
        const y = O1_G + (f - 1) * O1_FL;
        if (f === lower) out.push({ piece: "setback", y });
        out.push({ piece: f < lower ? "floor" : "upper", y });
      }
      if (roof) out.push({ piece: "roof", y: O1_G + (floors - 1) * O1_FL });
      return out;
    },
    top: (floors) => O1_G + (floors - 1) * O1_FL,
    // The parapet, the lift overrun and plant; the mast goes 8 m higher.
    height: (floors) => O1_G + (floors - 1) * O1_FL + 4.4,
    debris: 0x5a6a70,
  },
  o2: {
    id: "o2",
    kind: "office",
    style: "classic",
    // The podium's 12.8 m drum; the canopy in front is inside the footprint
    // (o2_round.py sets the tower 0.4 m back to centre it).
    w: 12.8,
    d: 12.8,
    front: 2.0,
    floors: (plan) => Math.max(8, plan),
    stack(floors, roof, _r, total) {
      // The lobby, the storeys with a plant storey a little over halfway up
      // a tall tower, the crown.
      const n = Math.max(total, floors);
      const plant = n >= 12 ? Math.round(n * 0.55) : -1;
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      for (let f = 1; f < floors; f++) out.push({ piece: f === plant ? "plant" : "floor", y: O2_G + (f - 1) * O2_FL });
      if (roof) out.push({ piece: "crown", y: O2_G + (floors - 1) * O2_FL });
      return out;
    },
    top: (floors) => O2_G + (floors - 1) * O2_FL,
    height: (floors) => O2_G + (floors - 1) * O2_FL + O2_CROWN,
    debris: 0x5a6a70,
    walls: [12, 12, 0, -0.4],
  },
  o3: {
    id: "o3",
    kind: "office",
    style: "classic",
    // The body and its fins, the service towers out of the sides; the
    // undercroft is inside it, the plaza in front.
    w: 13.8,
    d: 11.4,
    front: 2.6,
    floors: (plan) => Math.max(5, plan),
    stack(floors, roof) {
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      for (let f = 1; f < floors; f++) out.push({ piece: "floor", y: O3_G + (f - 1) * O3_FL });
      if (roof) out.push({ piece: "roof", y: O3_G + (floors - 1) * O3_FL });
      return out;
    },
    top: (floors) => O3_G + (floors - 1) * O3_FL,
    height: (floors) => O3_G + (floors - 1) * O3_FL + O3_TOWERS,
    debris: 0x9a968e,
    walls: [11.4, 11.4, 0, 0],
  },
  o4: {
    id: "o4",
    kind: "office",
    style: "classic",
    // The corner piers and the plinth; the steps and cornice are inside it.
    w: 15.2,
    d: 12.8,
    front: 1.4,
    floors: (plan) => Math.max(5, plan),
    stack(floors, roof) {
      // The base, a first storey with pedimented windows, the typical storeys, the attic and cornice.
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      for (let f = 1; f < floors; f++) out.push({ piece: f === 1 ? "first" : "floor", y: O4_G + (f - 1) * O4_FL });
      if (roof) out.push({ piece: "roof", y: O4_G + (floors - 1) * O4_FL });
      return out;
    },
    top: (floors) => O4_G + (floors - 1) * O4_FL,
    height: (floors) => O4_G + (floors - 1) * O4_FL + O4_TOP,
    debris: 0xd8ccb4,
    walls: [14.4, 12.0, 0, 0],
  },
  o5: {
    id: "o5",
    kind: "office",
    style: "classic",
    // The end walls and the roof edge; the canopy reaches into the forecourt.
    w: 15.0,
    d: 11.2,
    front: 2.4,
    floors: (plan) => Math.max(6, plan),
    stack(floors, roof) {
      // The pilotis and lobby, the storeys (their blinds alternating), the roof.
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      for (let f = 1; f < floors; f++) out.push({ piece: f % 2 ? "floor_a" : "floor_b", y: O5_G + (f - 1) * O5_FL });
      if (roof) out.push({ piece: "roof", y: O5_G + (floors - 1) * O5_FL });
      return out;
    },
    top: (floors) => O5_G + (floors - 1) * O5_FL,
    height: (floors) => O5_G + (floors - 1) * O5_FL + O5_TOP,
    debris: 0xc8ccc8,
    walls: [15.0, 10.4, 0, 0],
  },
  l1: {
    id: "l1",
    kind: "landmark",
    style: "deco",
    // 14.4 m square on a 1.8 m bay; the portal's step is inside the footprint.
    w: 14.4,
    d: 14.4,
    front: 0.8,
    floors: (plan) => Math.max(12, plan),
    stack(floors, roof, _r, total) {
      // Three tiers, stepping back at about half and four fifths of the
      // finished height, a ledge piece where
      // each tier ends; the crown on top.
      const n = Math.max(total, floors);
      const e1 = Math.round(n * 0.5);
      const e2 = Math.round(n * 0.8);
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      let tier = 1;
      for (let f = 1; f < floors; f++) {
        const y = L1_G + (f - 1) * L1_FL;
        const t = f < e1 ? 1 : f < e2 ? 2 : 3;
        if (t !== tier) out.push({ piece: `ledge${tier}`, y });
        tier = t;
        out.push({ piece: `floor${t}`, y });
      }
      if (roof) out.push({ piece: "crown", y: L1_G + (floors - 1) * L1_FL });
      return out;
    },
    top: (floors) => L1_G + (floors - 1) * L1_FL,
    height: (floors) => L1_G + (floors - 1) * L1_FL + L1_CROWN,
    debris: 0xc8bca4,
  },
  l3: {
    id: "l3",
    kind: "landmark",
    style: "deco",
    // 13.2 m square on a 1.65 m bay; the portal's step is inside the footprint.
    w: 13.4,
    d: 13.4,
    front: 1.0,
    floors: (plan) => Math.max(12, plan),
    stack(floors, roof, _r, total) {
      // Two tiers, stepping in at about 60 percent of the finished height
      // behind the ledge; the crown on top.
      const n = Math.max(total, floors);
      const e1 = Math.round(n * 0.6);
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      for (let f = 1; f < floors; f++) {
        const y = L3_G + (f - 1) * L3_FL;
        if (f === e1) out.push({ piece: "ledge1", y });
        out.push({ piece: f < e1 ? "floor1" : "floor2", y });
      }
      if (roof) out.push({ piece: "crown", y: L3_G + (floors - 1) * L3_FL });
      return out;
    },
    top: (floors) => L3_G + (floors - 1) * L3_FL,
    height: (floors) => L3_G + (floors - 1) * L3_FL + L3_CROWN,
    debris: 0xd8d0bc,
  },
  l2: {
    id: "l2",
    kind: "landmark",
    style: "supertall",
    // 14.4 m square with the corners cut; the canopy is inside the footprint.
    w: 14.4,
    d: 14.4,
    front: 1.6,
    floors: (plan) => Math.max(16, plan),
    stack(floors, roof, _r, total) {
      // Three tiers, stepping in at about 45 and 75 percent of the finished
      // height; the first storey of a tier is a sky storey of louvres with
      // the terrace round it. The crown on top.
      const n = Math.max(total, floors);
      const e1 = Math.round(n * 0.45);
      const e2 = Math.round(n * 0.75);
      const out = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      let tier = 1;
      for (let f = 1; f < floors; f++) {
        const y = L2_G + (f - 1) * L2_FL;
        const t = f < e1 ? 1 : f < e2 ? 2 : 3;
        out.push({ piece: t !== tier ? `sky${t}` : `floor${t}`, y });
        tier = t;
      }
      if (roof) out.push({ piece: "crown", y: L2_G + (floors - 1) * L2_FL });
      return out;
    },
    top: (floors) => L2_G + (floors - 1) * L2_FL,
    height: (floors) => L2_G + (floors - 1) * L2_FL + L2_CROWN,
    debris: 0x5a6a70,
  },
  l4: {
    id: "l4",
    kind: "landmark",
    style: "supertall",
    // The chamfered square stays inside its footprint as it turns.
    w: 12.8,
    d: 12.8,
    front: 1.4,
    floors: (plan) => Math.max(16, plan),
    stack(floors, roof) {
      const plant = Math.max(4, Math.round(floors * 0.55));
      const out: { piece: string; y: number; ry?: number }[] = floors > 0 ? [{ piece: "ground", y: 0 }] : [];
      for (let f = 1; f < floors; f++) out.push({ piece: f === plant ? "plant" : "floor", y: L4_G + (f - 1) * L4_FL, ry: (f - 1) * L4_TWIST });
      if (roof) out.push({ piece: "crown", y: L4_G + (floors - 1) * L4_FL, ry: (floors - 1) * L4_TWIST });
      return out;
    },
    top: (floors) => L4_G + (floors - 1) * L4_FL,
    height: (floors) => L4_G + (floors - 1) * L4_FL + L4_CROWN,
    debris: 0x5a6a70,
    walls: [12.8, 12.8, 0, 0],
  },
};

/** Models that are not buildings: the props the city is dressed with (vehicles, ...), each one glb of named pieces. */
export const PROPS = ["cars", "trees", "street", "bridge", "civic"];

// ---- compressed textures ------------------------------------------------------------
//
// Textures listed in models/bc7.json (scripts/textures.ts) load as BC7, which
// the GPU keeps compressed: a quarter of the memory of a decoded PNG. They are
// transcoded at build time, so loading one is a fetch, a gunzip (the
// browser's own DecompressionStream) and an upload: no worker, no WebAssembly.
// GPUs without BC7, and anything not listed, load PNG.

const packed = new Set<string>();
let bc7Ready: Promise<void> | null = null;

/** Reads the BC7 list once, if this GPU has BC7 (`renderer` tells). Any failure leaves everything PNG. */
function initBc7(renderer?: THREE.WebGLRenderer): Promise<void> {
  // ?png (dev): the PNGs, for comparing.
  if (!renderer || new URLSearchParams(location.search).has("png")) return Promise.resolve();
  if (!renderer.extensions.has("EXT_texture_compression_bptc") || typeof DecompressionStream === "undefined") return Promise.resolve();
  return (bc7Ready ??= (async () => {
    try {
      const r = await fetch(`${BASE}bc7.json`);
      if (r.ok) for (const n of (await r.json()) as string[]) packed.add(n);
    } catch {
      packed.clear();
    }
  })());
}

const ktx = new KTXLoader();

/**
 * Fills `t` (a CompressedTexture not yet uploaded: version 0) from a gzipped
 * BC7 KTX file. Its GPU storage is made once, at the right size, when it is.
 */
async function fillBc7(t: THREE.CompressedTexture, url: string) {
  const r = await fetch(url);
  if (!r.ok || !r.body) throw new Error(`${url}: ${r.status}`);
  const k = ktx.parse(await new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer(), true);
  t.mipmaps = k.mipmaps;
  t.image = { width: k.width, height: k.height } as unknown as typeof t.image;
  // The files hold BC7 UNORM; the texture's colour space picks the sRGB variant.
  t.format = THREE.RGBA_BPTC_Format;
  t.minFilter = k.mipmaps.length > 1 && t.minFilter !== THREE.LinearFilter ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter;
  t.needsUpdate = true;
}

/**
 * A model's glb. The pack ships them gzipped (scripts/pack.ts: a third of
 * the size); a local build leaves them plain. The first two bytes tell.
 */
async function loadGlb(url: string): Promise<GLTF> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  let bytes = await r.arrayBuffer();
  const head = new Uint8Array(bytes, 0, 2);
  if (head[0] === 0x1f && head[1] === 0x8b) bytes = await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  return new GLTFLoader().parseAsync(bytes, "");
}

/** A texture to load: BC7 if it is listed (and this GPU has it), else the PNG. */
const isBc7 = (url: string) => packed.has(url.slice(BASE.length, -4));

/**
 * Loads the models, all of them or throws: the city draws nothing else.
 * `lenient` (the viewers) skips missing ones instead. `renderer` lets textures load compressed.
 */
export async function loadReal(ids = [...Object.keys(DEFS), ...PROPS], renderer?: THREE.WebGLRenderer, lenient = false): Promise<void> {
  await initBc7(renderer);
  // The pack ships BC7 textures only.
  if (!hasPng && packed.size === 0) throw new Error("the city's textures need BC7 compression, which this GPU lacks");
  const missing: string[] = [];
  const png = new THREE.TextureLoader();
  const tex = {
    loadAsync: async (url: string): Promise<THREE.Texture> => {
      if (!isBc7(url)) return png.loadAsync(url);
      const t = new THREE.CompressedTexture([], 1, 1);
      try {
        await fillBc7(t, url.replace(/\.png$/, ".bc7"));
        return t;
      } catch (e) {
        console.warn("texture", url, e);
        return png.loadAsync(url);
      }
    },
  };
  await Promise.all(
    ids.map(async (id) => {
      if (loaded.has(id)) return;
      try {
        const [gltf, ao] = await Promise.all([loadGlb(`${BASE}${id}.glb`), tex.loadAsync(`${BASE}${id}_ao.png`)]);
        ao.flipY = false;
        ao.channel = 1;
        // Props are small on screen: mipmaps would blend each island of the
        // atlas with its neighbours (tyres, underbodies) into blotches.
        if (PROPS.includes(id)) {
          ao.generateMipmaps = false;
          ao.minFilter = THREE.LinearFilter;
        }
        ao.colorSpace = THREE.NoColorSpace;
        const pieces = new Map<string, RealPart[]>();
        for (const node of gltf.scene.children) {
          node.updateMatrixWorld(true);
          const name = node.name.replace(new RegExp(`^${id}_`), "").replace(/_(cut|decal)$/, "");
          const parts = pieces.get(name) ?? [];
          node.traverse((o) => {
            const mesh = o as THREE.Mesh;
            if (mesh.isMesh) parts.push({ role: (mesh.material as THREE.Material).name, geo: mesh.geometry.clone().applyMatrix4(mesh.matrixWorld) });
          });
          pieces.set(name, parts);
        }
        if (id === "trees") for (const parts of pieces.values()) bendLeaves(parts);
        loaded.set(id, { pieces, ao });
      } catch (e) {
        console.warn("model", id, e);
        missing.push(id);
      }
    }),
  );
  if (missing.length && !lenient) throw new Error(`models missing: ${missing.join(", ")}`);
}

export const hasReal = (id: string) => loaded.has(id);

/** Leaf-card roles: alpha-tested, two-sided, normals bent out from the crown. */
const LEAVES = ["leaf", "smallleaf", "needles", "blossom", "bloom", "woods", "firs"];

/**
 * Points each leaf card's normals away from the middle of its crown (the
 * cards' bounding box), mostly: a crown then shades as one soft mass, lit
 * on the sun's side and dark underneath, instead of a heap of flat cards.
 */
function bendLeaves(parts: RealPart[]) {
  const leaves = parts.filter((p) => LEAVES.includes(p.role));
  if (!leaves.length) return;
  const box = new THREE.Box3();
  for (const { geo } of leaves) {
    geo.computeBoundingBox();
    box.union(geo.boundingBox!);
  }
  const c = box.getCenter(new THREE.Vector3());
  const half = box.getSize(new THREE.Vector3()).multiplyScalar(0.5).max(new THREE.Vector3(0.3, 0.3, 0.3));
  // Bend toward a point a little below the middle, so tops face the sky.
  c.y -= half.y * 0.25;
  const v = new THREE.Vector3();
  const n = new THREE.Vector3();
  for (const { geo } of leaves) {
    const pos = geo.getAttribute("position") as THREE.BufferAttribute;
    const nrm = geo.getAttribute("normal") as THREE.BufferAttribute;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).sub(c).divide(half).normalize();
      n.fromBufferAttribute(nrm, i);
      if (n.dot(v) < 0) n.negate();
      n.lerp(v, 0.8).normalize();
      nrm.setXYZ(i, n.x, n.y, n.z);
    }
    nrm.needsUpdate = true;
  }
}

/** A loaded model's baked AO (for the viewer's debug view). */
export const realAo = (id: string) => loaded.get(id)?.ao;

/** The pieces a loaded model has, in file order. */
export const realPieces = (id: string): string[] => [...(loaded.get(id)?.pieces.keys() ?? [])];

export function realPiece(id: string, name: string): RealPart[] {
  const p = loaded.get(id)?.pieces.get(name);
  if (!p) throw new Error(`realistic model ${id}: no piece "${name}"`);
  return p;
}

// ---- materials ------------------------------------------------------------------

const texLoader = new THREE.TextureLoader();
const library = new Map<string, THREE.Texture>();
/** Library textures still on their way: what uses them draws black until they land. */
const coming = new Set<Promise<unknown>>();

function track(p: Promise<unknown>) {
  const q: Promise<unknown> = p.catch((e) => console.warn("texture", e)).finally(() => coming.delete(q));
  coming.add(q);
}

export const texturesComing = () => coming.size > 0;
/** Resolves once every texture asked for so far has loaded (or failed). */
export const texturesSettled = async () => void (await Promise.all(coming));

/** A library texture; `tile` is its size in metres (UV0 is in metres). */
export function tex(name: string, tile: [number, number] = [1, 1], color = true): THREE.Texture {
  const key = `${name}:${tile}`;
  let t = library.get(key);
  if (!t) {
    t = isBc7(`${BASE}tex/${name}.png`) ? compressed(`${BASE}tex/${name}`) : loadPng(`${BASE}tex/${name}.png`);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.flipY = false;
    t.repeat.set(1 / tile[0], 1 / tile[1]);
    t.colorSpace = color ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.anisotropy = 8;
    library.set(key, t);
  }
  return t;
}

function loadPng(url: string): THREE.Texture {
  let t!: THREE.Texture;
  track(new Promise<void>((done, fail) => (t = texLoader.load(url, () => done(), undefined, () => fail(new Error(url))))));
  return t;
}

/**
 * A BC7 texture as tex() hands out textures: at once, filled in when it has
 * loaded (materials share it before then; it is not drawn until then). If
 * the BC7 file fails, the PNG is decoded into it instead.
 */
function compressed(base: string): THREE.Texture {
  const t = new THREE.CompressedTexture([], 1, 1);
  track(fillBc7(t, `${base}.bc7`).catch(async (e) => {
    console.warn("texture", base, e);
    const img = await texLoader.loadAsync(`${base}.png`);
    const c = new OffscreenCanvas(img.image.width, img.image.height);
    const g = c.getContext("2d")!;
    g.drawImage(img.image, 0, 0);
    t.mipmaps = [{ data: new Uint8Array(g.getImageData(0, 0, c.width, c.height).data.buffer), width: c.width, height: c.height }] as unknown as typeof t.mipmaps;
    t.image = { width: c.width, height: c.height } as unknown as typeof t.image;
    t.format = THREE.RGBAFormat as unknown as THREE.CompressedPixelFormat;
    t.minFilter = THREE.LinearFilter;
    t.needsUpdate = true;
  }));
  return t;
}

const GRIME = /* glsl */ `
  vec3 gn = abs(normalize(vGN));
  vec2 gp = gn.y > 0.7 ? vGW.xz : gn.x > gn.z ? vGW.zy : vGW.xy;
  float macro = texture2D(grimeMap, gp / 11.0).r;
  float streak = texture2D(grimeMap, vec2(gp.x / 0.9, gp.y / 16.0)).r;
  float splash = smoothstep(1.4, 0.0, vGW.y - uFloor);
  float occ = texture2D(aoMap, vAoMapUv).r;
  float dirt = uGrime * (0.22 * smoothstep(0.45, 0.85, streak) + 0.2 * (macro - 0.5) + 0.22 * splash + 0.3 * (1.0 - occ));
  diffuseColor.rgb *= clamp(1.0 - dirt, 0.55, 1.15);
`;

/**
 * Baked occlusion darkens direct light a little too, for contact shadows
 * under ledges; `weather` adds world-space grime: blotches, rain streaks,
 * splash at the foot and dirt in the corners.
 */
function weathered<T extends THREE.MeshStandardMaterial>(m: T, ao: THREE.Texture, weather = 0): T {
  m.aoMap = ao;
  m.aoMapIntensity = 1;
  const grime = tex("grime", [1, 1], false);
  m.onBeforeCompile = (sh) => {
    sh.uniforms.grimeMap = { value: grime };
    sh.uniforms.uGrime = { value: weather };
    sh.uniforms.uFloor = { value: 0.2 };
    sh.vertexShader = sh.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vGW;\nvarying vec3 vGN;")
      .replace(
        "#include <worldpos_vertex>",
        "#include <worldpos_vertex>\nmat4 gm = modelMatrix;\n#ifdef USE_INSTANCING\ngm = modelMatrix * instanceMatrix;\n#endif\nvGW = (gm * vec4(transformed, 1.0)).xyz;\nvGN = mat3(gm) * objectNormal;",
      );
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <common>", "#include <common>\nuniform sampler2D grimeMap;\nuniform float uGrime;\nuniform float uFloor;\nvarying vec3 vGW;\nvarying vec3 vGN;")
      .replace("#include <map_fragment>", `#include <map_fragment>\n${GRIME}`)
      .replace(
        "#include <aomap_fragment>",
        "#include <aomap_fragment>\nreflectedLight.directDiffuse *= mix(1.0, occ, 0.55);\nreflectedLight.directSpecular *= mix(1.0, occ, 0.55);",
      );
  };
  m.customProgramCacheKey = () => "weathered";
  return m;
}

type Std = THREE.MeshStandardMaterialParameters;

function pbr(name: string, tile: [number, number], opts: Std & { rough?: boolean; normal?: number } = {}): THREE.MeshStandardMaterial {
  const { rough, normal = 1, ...rest } = opts;
  const m = new THREE.MeshStandardMaterial({ map: tex(`${name}_col`, tile), normalMap: tex(`${name}_nrm`, tile, false), roughness: 0.85, ...rest });
  m.normalScale.set(normal, -normal);
  if (rough) {
    m.roughnessMap = tex(`${name}_rgh`, tile, false);
    m.roughness = 1;
  }
  return m;
}

/**
 * Falling water (the fountain's curtains): clear, catching light in streaks
 * that run down it, both sides drawn; the streaks move on the water clock.
 */
function spray(): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ color: 0xeaf4f8, roughness: 0.15, metalness: 0.1, transparent: true, side: THREE.DoubleSide, depthWrite: false });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uSprayT = waterUniforms.uTime;
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec2 vSprayUv;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvSprayUv = uv;");
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <common>", "#include <common>\nuniform float uSprayT;\nvarying vec2 vSprayUv;\nfloat sprayH(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }\nfloat sprayN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(sprayH(i), sprayH(i + vec2(1.0, 0.0)), f.x), mix(sprayH(i + vec2(0.0, 1.0)), sprayH(i + vec2(1.0)), f.x), f.y); }")
      .replace(
        "#include <color_fragment>",
        `#include <color_fragment>
        // UVs in metres: u round the curtain, v up it. Soft uneven strands,
        // long and thin, that slide down; thicker where the sheet breaks up.
        vec2 su = vSprayUv;
        float n1 = sprayN(vec2(su.x * 22.0, su.y * 1.2 + uSprayT * 2.5));
        float n2 = sprayN(vec2(su.x * 57.0 + 13.0, su.y * 3.0 + uSprayT * 4.0));
        float n3 = sprayN(vec2(su.x * 4.0, su.y * 0.6 + uSprayT * 0.8));
        float streak = smoothstep(0.45, 0.95, n1 * 0.55 + n2 * 0.45);
        diffuseColor.a = 0.06 + 0.3 * streak * (0.6 + 0.6 * n3);`,
      );
  };
  m.customProgramCacheKey = () => "spray";
  // Clear water casts no solid shadow.
  m.userData.noShadow = true;
  return m;
}

const plain = (color: number, roughness = 0.6, metalness = 0, extra: Std = {}) => new THREE.MeshStandardMaterial({ color, roughness, metalness, ...extra });

const SHOPS: [string, string, string, string][] = [
  ["#1d3a2c", "#e3c27a", "ROSSI & SONS", "bakery · est. 1931"],
  ["#22303f", "#f0e6cf", "HARBOUR BOOKS", "new & secondhand"],
  ["#4a1c1c", "#f2dfb4", "MARLOWE'S", "delicatessen"],
  ["#1f2a24", "#d9e4d0", "GREEN & CO.", "florist"],
  ["#2b2b2b", "#e8c66a", "KOVAC HARDWARE", "tools · paint · keys"],
  ["#30264a", "#efe2c8", "LUNA CAFÉ", "espresso bar"],
  ["#14324a", "#f4ecd8", "PIER PHARMACY", "dispensing chemist"],
  ["#5a3a1a", "#f6e6c2", "OLD MILL TAILORS", "bespoke since 1924"],
];

const sheets = new Map<HTMLCanvasElement, THREE.Texture>();

/**
 * A texture of a shared sheet of signs. Each building gets its own (for its
 * offset and repeat), but they are clones of one, so they share one upload:
 * a new CanvasTexture each would upload the sheet again per building (60
 * copies of the shop signs, 640 MB, in the metropolis mock).
 */
function sheet(c: HTMLCanvasElement): THREE.Texture {
  let base = sheets.get(c);
  if (!base) sheets.set(c, (base = new THREE.CanvasTexture(c)));
  return base.clone();
}

let signCanvas: HTMLCanvasElement | null = null;

/** Stock shop signs, two columns by four rows of 1024 x 256; a building shows one row (A1's two shops). */
function signs(row: number): THREE.Texture {
  if (!signCanvas) {
    const c = (signCanvas = document.createElement("canvas"));
    c.width = 2048;
    c.height = 1024;
    const g = c.getContext("2d")!;
    SHOPS.forEach(([bg, fg, text, sub], i) => {
      const x = (i % 2) * 1024;
      const y = Math.floor(i / 2) * 256;
      g.fillStyle = bg;
      g.fillRect(x, y, 1024, 256);
      g.strokeStyle = fg;
      g.lineWidth = 5;
      g.strokeRect(x + 14, y + 14, 996, 228);
      g.fillStyle = fg;
      g.textAlign = "center";
      g.font = "600 104px Georgia, 'Times New Roman', serif";
      g.fillText(text, x + 512, y + 148, 960);
      g.font = "italic 40px Georgia, serif";
      g.fillText(sub, x + 512, y + 212);
    });
  }
  const t = sheet(signCanvas);
  t.flipY = false;
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = THREE.RepeatWrapping;
  t.repeat.set(0.5, 0.25);
  t.offset.set(0, row * 0.25);
  t.anisotropy = 8;
  return t;
}

const ADS: [string, string, string, string][] = [
  ["#3a1f1a", "#efe4cc", "HARRISON'S FLOUR", "the best bread begins here"],
  ["#1c2433", "#ece6d6", "STAR LAUNDRY", "collars & cuffs · shirts 10¢"],
  ["#20261e", "#e9dfc2", "OLD MILL TOBACCO", "mild and mellow"],
  ["#2a1d2c", "#f0e2c8", "BAKER BROS.", "furniture · stoves · carpets"],
];

let ghostCanvas: HTMLCanvasElement | null = null;

/** Faded advertisements painted on party walls, four rows of 1024 x 320; a wall shows one. */
function ghosts(row: number): THREE.Texture {
  if (!ghostCanvas) {
    const c = (ghostCanvas = document.createElement("canvas"));
    c.width = 1024;
    c.height = 1280;
    const g = c.getContext("2d")!;
    ADS.forEach(([bg, fg, text, sub], i) => {
      const y = i * 320;
      g.globalAlpha = 0.7;
      g.fillStyle = bg;
      g.fillRect(16, y + 16, 992, 288);
      g.globalAlpha = 0.85;
      g.strokeStyle = fg;
      g.lineWidth = 8;
      g.strokeRect(34, y + 34, 956, 252);
      g.fillStyle = fg;
      g.textAlign = "center";
      g.font = "800 112px Impact, 'Arial Black', sans-serif";
      g.fillText(text, 512, y + 170, 900);
      g.font = "italic 600 52px Georgia, serif";
      g.fillText(sub, 512, y + 248, 860);
    });
    // Weathered away: flakes and streaks where the paint has gone.
    g.globalAlpha = 1;
    g.globalCompositeOperation = "destination-out";
    let seed = 7;
    const rand = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < 9000; i++) {
      g.globalAlpha = 0.3 + rand() * 0.7;
      g.fillRect(rand() * 1024, rand() * 1280, 2 + rand() * 9, 2 + rand() * 6);
    }
    for (let i = 0; i < 140; i++) {
      g.globalAlpha = 0.15 + rand() * 0.3;
      g.fillRect(rand() * 1024, rand() * 1280, 3 + rand() * 10, 40 + rand() * 200);
    }
    g.globalCompositeOperation = "source-over";
  }
  const t = sheet(ghostCanvas);
  t.flipY = false;
  t.colorSpace = THREE.SRGBColorSpace;
  t.repeat.set(1, 0.25);
  t.offset.set(0, row * 0.25);
  t.anisotropy = 8;
  return t;
}

/** A small stable hash of a name, for picks that must not change between frames. */
function nameHash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

/** Spreads letters apart with hair spaces. */
const spaced = (text: string, n: number) => text.split("").join(String.fromCharCode(...Array(n).fill(8202)));

/**
 * A sheet of names painted for signs: `cols` by `rows` cells of `cw` x `ch`.
 * A name gets a cell the first time a building asks for it and keeps it,
 * so a building's sign shows its own name (`docs/APP.md`). A building with
 * no name shows one of `stock`, by its paint. When every cell is taken,
 * names share them. Each building's texture is a clone of one base, so the
 * sheet is uploaded once, and again only when a new name is painted in.
 */
class NameSheet {
  private canvas: HTMLCanvasElement | null = null;
  private base: THREE.CanvasTexture | null = null;
  private names: string[] = [];

  constructor(
    private readonly cols: number,
    private readonly rows: number,
    private readonly cw: number,
    private readonly ch: number,
    private readonly stock: string[],
    private readonly draw: (g: CanvasRenderingContext2D, x: number, y: number, name: string, cell: number) => void,
  ) {}

  /** The cell that shows `name`, or one of the stock names by `fallback`. */
  cell(name: string | undefined, fallback: number): number {
    const text = name?.trim() || this.stock[((fallback % this.stock.length) + this.stock.length) % this.stock.length];
    const key = text.toUpperCase();
    const at = this.names.findIndex((n) => n.toUpperCase() === key);
    if (at >= 0) return at;
    const size = this.cols * this.rows;
    if (this.names.length >= size) return nameHash(key) % size;
    this.names.push(text);
    if (this.canvas) {
      this.paint(this.names.length - 1);
      this.base!.needsUpdate = true;
    }
    return this.names.length - 1;
  }

  /** A texture showing cell `cell` (for a quad whose u runs 0-1 over one cell, or further over the next ones). */
  texture(cell: number): THREE.Texture {
    if (!this.canvas) {
      const c = (this.canvas = document.createElement("canvas"));
      c.width = this.cols * this.cw;
      c.height = this.rows * this.ch;
      this.base = new THREE.CanvasTexture(c);
      this.names.forEach((_, i) => this.paint(i));
    }
    const t = this.base!.clone();
    t.flipY = false;
    t.colorSpace = THREE.SRGBColorSpace;
    t.wrapS = THREE.RepeatWrapping;
    t.repeat.set(1 / this.cols, 1 / this.rows);
    t.offset.set((cell % this.cols) / this.cols, Math.floor(cell / this.cols) / this.rows);
    t.anisotropy = 8;
    return t;
  }

  private paint(i: number) {
    const g = this.canvas!.getContext("2d")!;
    const x = (i % this.cols) * this.cw;
    const y = Math.floor(i / this.cols) * this.ch;
    g.save();
    g.clearRect(x, y, this.cw, this.ch);
    g.beginPath();
    g.rect(x, y, this.cw, this.ch);
    g.clip();
    this.draw(g, x, y, this.names[i], i);
    g.restore();
  }
}

/** Shopfront signs, 1024 x 256 a cell: a painted board, the name and a line under it. */
function paintShopName(g: CanvasRenderingContext2D, x: number, y: number, name: string, catalogue: [string, string, string, string][]) {
  const stock = catalogue.find((s) => s[2] === name.toUpperCase());
  const h = nameHash(name.toUpperCase());
  const [bg, fg] = stock ?? catalogue[h % catalogue.length];
  const sub = stock?.[3] ?? `est. ${1890 + (h >>> 8) % 70}`;
  g.fillStyle = bg;
  g.fillRect(x, y, 1024, 256);
  g.strokeStyle = fg;
  g.lineWidth = 5;
  g.strokeRect(x + 14, y + 14, 996, 228);
  g.fillStyle = fg;
  g.textAlign = "center";
  g.font = "600 104px Georgia, 'Times New Roman', serif";
  g.fillText(name.toUpperCase(), x + 512, y + 148, 960);
  g.font = "italic 40px Georgia, serif";
  g.fillText(sub, x + 512, y + 212);
}

const shopNames = new NameSheet(2, 8, 1024, 256, SHOPS.map((s) => s[2]), (g, x, y, name) => paintShopName(g, x, y, name, SHOPS));
const CORNER_SHOPS: [string, string, string, string][] = [
  ["#1d3a2c", "#e3c27a", "MARTIN & SONS", "groceries & provisions"],
  ["#22303f", "#f0e6cf", "CORNER GROCERY", "fresh · local · daily"],
  ["#4a1c1c", "#f2dfb4", "MARLOWE'S", "delicatessen"],
  ["#1f2a24", "#d9e4d0", "GREEN GROCER", "fruit & vegetables"],
  ["#2b2b2b", "#e8c66a", "DAILY PROVISIONS", "the neighbourhood store"],
  ["#30264a", "#efe2c8", "PARK DELI", "fine foods & pantry"],
  ["#14324a", "#f4ecd8", "FRESH MARKET", "open seven days"],
  ["#5a3a1a", "#f6e6c2", "HILLSIDE GENERAL", "grocery · hardware · post"],
];
const cornerNames = new NameSheet(2, 8, 1024, 256, CORNER_SHOPS.map((s) => s[2]), (g, x, y, name) => paintShopName(g, x, y, name, CORNER_SHOPS));

/** Office buildings' names for the fascia, 2048 x 128 a row: spaced brushed-steel capitals on clear. */
const towerNames = new NameSheet(1, 16, 2048, 128, ["MERIDIAN HOUSE", "ONE HARBOUR PLACE", "CARLTON TOWER", "NORTHBRIDGE CENTRE", "THE EXCHANGE", "ATLAS BUILDING", "200 PARK ROW", "SOVEREIGN HOUSE"], (g, _x, y0, name) => {
  const y = y0 + 66;
  const text = spaced(name.toUpperCase(), 3);
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.font = "500 64px 'Helvetica Neue', Helvetica, Arial, sans-serif";
  g.fillStyle = "rgba(10,10,12,0.9)";
  g.fillText(text, 1026, y + 3, 1400);
  const grad = g.createLinearGradient(0, y - 30, 0, y + 30);
  grad.addColorStop(0, "#f4f6f8");
  grad.addColorStop(0.5, "#b8bec4");
  grad.addColorStop(1, "#e2e6ea");
  g.fillStyle = grad;
  g.fillText(text, 1024, y, 1400);
});

/** Diners' names for the frieze, 2048 x 128 a row: polished letters on clear. */
const dinerNames = new NameSheet(1, 8, 2048, 128, ["STARLITE DINER", "MOONBEAM DINER", "SILVER SPOON", "PARKWAY DINER", "NIGHT OWL DINER", "LUCKY 7 DINER", "COMET DINER", "SUNRISE DINER"], (g, _x, y0, name) => {
  const y = y0 + 66;
  const text = spaced(name.toUpperCase(), 1);
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.font = "italic 900 100px 'Arial Black', Impact, 'Helvetica Neue', sans-serif";
  // A dark edge under the letters, then the polished face, lit from above.
  g.fillStyle = "rgba(20,20,22,1)";
  g.fillText(text, 1028, y + 5, 1900);
  const grad = g.createLinearGradient(0, y - 46, 0, y + 46);
  grad.addColorStop(0, "#ffffff");
  grad.addColorStop(0.48, "#d8dce0");
  grad.addColorStop(0.52, "#9aa0a8");
  grad.addColorStop(1, "#e8ecf0");
  g.fillStyle = grad;
  g.fillText(text, 1024, y, 1900);
});

/** Stone offices' names cut in the frieze, 2048 x 128 a row: incised Roman capitals, shadowed inside, on clear. */
function stoneDraw(g: CanvasRenderingContext2D, _x: number, y0: number, name: string) {
  const y = y0 + 68;
  const text = spaced(name.toUpperCase(), 2);
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.font = "600 108px 'Trajan Pro', 'Cinzel', 'Times New Roman', Georgia, serif";
  // A V-cut letter: the lit lower edge, then the shadowed upper face over it.
  g.fillStyle = "rgba(255,250,236,0.55)";
  g.fillText(text, 1024, y + 3, 1900);
  g.fillStyle = "rgba(38,32,24,0.82)";
  g.fillText(text, 1024, y, 1900);
}
const stoneNames = new NameSheet(1, 16, 2048, 128, ["THE FIDELITY BUILDING", "COMMERCIAL TRUST", "THE GUARANTY BUILDING", "MERCHANTS NATIONAL BANK", "PROVIDENT LIFE", "THE EXCHANGE BUILDING", "MUTUAL ASSURANCE", "CENTRAL TRUST COMPANY"], stoneDraw);
/** Market halls' names, cut the same way in the stone panel over the arch. */
const marketNames = new NameSheet(1, 16, 2048, 128, ["CORN EXCHANGE", "BUTTER MARKET", "VICTORIA MARKET", "COVERED MARKET", "HIGH STREET MARKET", "MARKET HOUSE", "WOOL EXCHANGE", "THE SHAMBLES"], stoneDraw);

/**
 * Bus stations' names on the marquee's cream fascia, 2048 x 128 a row for an
 * 8 x 0.56 m panel: oxblood deco capitals, drawn 1.12 times wide so they
 * come out in proportion on it.
 */
const busNames = new NameSheet(1, 8, 2048, 128, ["UNION BUS STATION", "CENTRAL BUS TERMINAL", "COUNTY COACH STATION", "WESTGATE BUS STATION", "MAIN STREET DEPOT", "INTERCITY TERMINAL", "UNION COACH DEPOT", "TRI-COUNTY BUS STATION"], (g, _x, y0, name) => {
  const y = y0 + 66;
  const text = spaced(name.toUpperCase(), 2);
  const sx = 1.12;
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.font = "700 92px Futura, 'Century Gothic', 'Avenir Next', 'DejaVu Sans', sans-serif";
  g.scale(sx, 1);
  g.fillStyle = "#8e1c18";
  g.fillText(text, 1024 / sx, y, 1900 / sx);
});

/**
 * Theatres' names, 2048 x 128 a row for a 16:1 strip: gilt serif capitals,
 * on the canopy's fascia and the attic's black panel (l9_theatre.py).
 */
const theatreNames = new NameSheet(1, 8, 2048, 128, ["GRAND THEATRE", "THEATRE ROYAL", "OPERA HOUSE", "PALACE THEATRE", "THE LYCEUM", "EMPIRE THEATRE", "THE ALHAMBRA", "CIVIC THEATRE"], (g, _x, y0, name) => {
  const y = y0 + 68;
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.font = "600 88px Didot, 'Bodoni 72', 'Playfair Display', Georgia, 'DejaVu Serif', serif";
  g.fillStyle = "#e6c066";
  g.fillText(spaced(name.toUpperCase(), 3), 1024, y, 1880);
});

/** Filling stations' names for the canopy's fascia, 2048 x 128 a row: white sans capitals with a dark edge, on clear. */
const stationNames = new NameSheet(1, 8, 2048, 128, ["CROSSROADS SERVICE", "BLUE STAR GASOLINE", "HIGHWAY GARAGE", "PIONEER GAS & OIL", "SUMMIT SERVICE", "MILESTONE GARAGE", "OAK LANE SERVICE", "GOLDEN MILE MOTORS"], (g, _x, y0, name) => {
  const y = y0 + 66;
  const text = spaced(name.toUpperCase(), 2);
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.font = "800 88px 'Helvetica Neue', Helvetica, Arial, sans-serif";
  g.fillStyle = "rgba(10,10,12,0.55)";
  g.fillText(text, 1028, y + 4, 1880);
  g.fillStyle = "#fbf8f0";
  g.fillText(text, 1024, y, 1880);
});

/** Picture houses' names on the marquee's enamel, 2048 x 178 a row: cream letters with a gilt edge, lit at night, on clear. */
const pictureNames = new NameSheet(1, 8, 2048, 178, ["THE BIJOU", "THE ELECTRIC", "THE STARLIGHT", "THE LUMEN", "THE ASTRA", "THE TIVOLI", "THE CORONET", "THE MAJESTIC"], (g, _x, y0, name) => {
  const y = y0 + 92;
  const text = spaced(name.toUpperCase(), 5);
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.font = "800 138px Futura, 'Century Gothic', 'Avenir Next', 'DejaVu Sans', sans-serif";
  g.lineJoin = "round";
  g.lineWidth = 12;
  g.strokeStyle = "#c8963a";
  g.strokeText(text, 1024, y, 1900);
  g.fillStyle = "#fff4d8";
  g.fillText(text, 1024, y, 1900);
});

/** One film's bill out of a canvas that holds them all, in columns or in rows. */
function bill(c: HTMLCanvasElement, film: number, columns = false): THREE.Texture {
  const t = sheet(c);
  const n = FILMS.length;
  t.flipY = false;
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = columns ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
  t.repeat.set(columns ? 1 / n : 1, columns ? 1 : 1 / n);
  t.offset.set(columns ? film / n : 0, columns ? 0 : film / n);
  t.anisotropy = 8;
  return t;
}

/** Firms' names painted on a factory's frieze, 2048 x 128 a row: cream letters, weathered, on clear. */
function worksDraw(g: CanvasRenderingContext2D, y0: number, name: string, width = 2048) {
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.font = "800 96px Impact, 'Arial Black', 'Helvetica Neue', sans-serif";
  g.fillStyle = "rgba(236,228,206,0.92)";
  g.fillText(spaced(name.toUpperCase(), 1), width / 2, y0 + 66, width - 88);
  // Weathered: the paint has flaked and washed out of the brick.
  g.globalCompositeOperation = "destination-out";
  let seed = 11 + nameHash(name.toUpperCase()) % 1000;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 1750; i++) {
    g.globalAlpha = 0.25 + rand() * 0.75;
    g.fillRect(rand() * 2048, y0 + rand() * 128, 2 + rand() * 7, 2 + rand() * 4);
  }
  for (let i = 0; i < 15; i++) {
    g.globalAlpha = 0.1 + rand() * 0.3;
    g.fillRect(rand() * 2048, y0 + rand() * 128, 4 + rand() * 12, 30 + rand() * 90);
  }
}
const worksNames = new NameSheet(1, 8, 2048, 128, ["HOLLIS & WARD · ENGINEERS", "BRANDT MACHINE WORKS", "NORTHGATE FOUNDRY CO.", "EAGLE SPRING & AXLE CO.", "MERCER BROS. · BOILERMAKERS", "UNION BOX & PAPER CO.", "CALDER WORSTED MILLS", "PARAGON CASTINGS LTD."], (g, _x, y0, name) => worksDraw(g, y0, name));
/** Millers' names, painted the same way across S11's granary, half as long for the height. */
const millNames = new NameSheet(1, 8, 1024, 128, ["FOUR WINDS MILL", "SKYLARK MILL", "THE TALL MILL", "WESTWIND FLOUR CO.", "BARLEY HILL MILL", "TUCKER & DAUGHTERS · MILLERS", "GREAT SAIL MILL", "HARVEST MOON FLOUR"], (g, _x, y0, name) => worksDraw(g, y0, name, 1024));

/** Cafés' names in gilt serif capitals for a frieze, 2048 x 128 a row: gold with a dark edge, on clear. */
const cafeNames = new NameSheet(1, 16, 2048, 128, ["CAFÉ DES ARTS", "CAFFÈ BELLAVISTA", "KAFFEEHAUS ROSE", "CAFÉ DU COIN", "CAFÉ AMADEUS", "CAFÉ LUMIÈRE", "CAFFÈ DEL CORSO", "CAFÉ NOVA"], (g, _x, y0, name) => {
  const y = y0 + 68;
  const text = spaced(name.toUpperCase(), 2);
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.font = "700 98px Didot, 'Bodoni 72', Georgia, 'DejaVu Serif', 'Times New Roman', serif";
  g.fillStyle = "rgba(40,28,10,0.9)";
  g.fillText(text, 1027, y + 4, 1960);
  const grad = g.createLinearGradient(0, y - 44, 0, y + 44);
  grad.addColorStop(0, "#fff2b0");
  grad.addColorStop(0.45, "#d8a83c");
  grad.addColorStop(0.55, "#a8761e");
  grad.addColorStop(1, "#e8c060");
  g.fillStyle = grad;
  g.fillText(text, 1024, y, 1960);
});

/**
 * Art deco towers' names in gilt geometric capitals over the portal, 2048 x
 * 128 a row for a 3.9 x 0.62 m panel: the letters are drawn stretched 2.5
 * times across, so they come out in proportion on it.
 */
const decoNames = new NameSheet(1, 8, 2048, 128, ["THE ORION BUILDING", "HALCYON TOWER", "CONTINENTAL LIFE", "THE ZENITH BUILDING", "STERLING TRUST", "AURORA TOWER", "MONARCH BUILDING", "THE BEACON BUILDING"], (g, _x, y0, name) => {
  const y = y0 + 66;
  const text = spaced(name.toUpperCase(), 2);
  const sx = 2.5;
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.font = "600 80px Futura, 'Century Gothic', 'Avenir Next', 'DejaVu Sans', sans-serif";
  g.scale(sx, 1);
  g.fillStyle = "rgba(30,20,8,0.9)";
  g.fillText(text, 1026 / sx, y + 3, 1940 / sx);
  const grad = g.createLinearGradient(0, y - 40, 0, y + 40);
  grad.addColorStop(0, "#fff0b8");
  grad.addColorStop(0.5, "#c8963a");
  grad.addColorStop(1, "#ecc66a");
  g.fillStyle = grad;
  g.fillText(text, 1024 / sx, y, 1940 / sx);
});

/** Which sheet a material role paints a building's name on, if any. */
function namesFor(id: string, role: string): NameSheet | null {
  switch (role) {
    case "sign": return id === "s1" ? shopNames : id === "s7" ? cornerNames : null;
    case "towername": return towerNames;
    case "dinername": return dinerNames;
    case "works": return worksNames;
    case "millname": return millNames;
    case "cafename": return cafeNames;
    case "deconame": return decoNames;
    case "stationname": return stationNames;
    case "busname": return busNames;
    case "theatrename": return theatreNames;
    case "picturename": return pictureNames;
    case "stonename": return id === "s9" ? marketNames : stoneNames;
    default: return null;
  }
}

/** Per-building choices: paint colours and the like. Indexes wrap. */
export interface Paint {
  /** Main walls: brick tint or siding paint. */
  wall: number;
  /** Shopfronts, doors and shutters. */
  accent: number;
  roof: number;
  /** Which stock sign, 0-7, where a building has no name of its own to show. */
  signs: number;
  /** The building's name, for the signs that carry it. */
  name?: string;
}

/**
 * C9's paint, as the period's colour cards paired it: clapboard, shingles,
 * trim, accent, sashes, front door.
 */
const LADIES = [
  [0x8fa68c, 0xc8b46a, 0xf2ead2, 0x7a2a26, 0x3a2420, 0x6a2420], // sage, ochre, cream, oxblood
  [0x7e9ab4, 0xdde4e8, 0xf6f4ee, 0x2c4468, 0xf4f0e6, 0xb07a2a], // grey-blue, white, navy
  [0xe2b25a, 0xb8602e, 0xf6ecd4, 0x2e5a4c, 0x4a2a1e, 0x2e5a4c], // gold, russet, cream, bottle green
  [0xc4848a, 0xe8c8c0, 0xf8f0e8, 0x6a2c48, 0x4a2034, 0x3e2638], // rose, shell, white, plum
  [0x9a8cb4, 0xd4cce0, 0xf6f2f0, 0x4a3a78, 0x3a2e54, 0xa07828], // lilac, lavender, white, violet
  [0x5e8a86, 0xe4d8b0, 0xf4eede, 0xb8582e, 0x24403e, 0xa84a26], // teal, buff, cream, terracotta
  [0xf0e6cc, 0x8a9a78, 0xfaf6ea, 0x5a6e50, 0x3e4a38, 0x5a1e1c], // cream, moss, white, green
];
const BRICK_TINTS = [0xffffff, 0xe8d8cc, 0xc8b8b0, 0xf4e0c0];
const SHOPFRONTS = [0x1f3a2e, 0x4a1c1c, 0x1c2a44, 0x222222, 0x3a2a4a, 0x2e4a52];
const SIDING = [0xf2efe6, 0xf0e2b8, 0xc9d3bf, 0xb8c6cf, 0xe8ddd0, 0x9a3c30, 0xd9cdb4, 0xf4f1ea];
const SHUTTERS = [0x1d2a22, 0x1f2d44, 0x222222, 0x6a2a24, 0x3e5a48, 0x4a5a6a];
const SHINGLES = [0x5a5a5c, 0x6e5a48, 0x4e5660, 0x5c6252, 0x7a6e64, 0x3e3e40];
/** Pressed-metal cornices: cream, stone, bottle green, oxblood, slate. */
const CORNICES = [0xe6dcc4, 0xc8beac, 0x2e4434, 0x5a2420, 0x4a5058];
/** Slates: Welsh blue-grey, purple, Westmorland green, dark, silver-grey. */
/** Rubble walling (C5, C6's river rock): honey limestone, grey, buff, red sandstone, pale. */
const FIELDSTONES = [0xf2e6cc, 0xdcdcd8, 0xeee6d8, 0xe8ccbc, 0xf6f2ea];
/** Stone slates: lichened grey-buff, darker. */
/** Limewash on C7's infill: white, cream, Suffolk pink, ochre, pale grey. */
const LIMEWASH = [0xf6f2e8, 0xf2e6c8, 0xeec8b8, 0xead29a, 0xe4e4de];
/** Oak framing: tarred black, weathered brown, silvered. */
const OAKS = [0x2a2624, 0x5a4232, 0x8a7c6c, 0x3a2e26];
/** Plain tiles: red, brindled brown, old orange. */
const PLAINTILES = [0xffffff, 0xd8c4bc, 0xf4d8c0, 0xc8b8b0];
const STONESLATES = [0xd8d0bc, 0xc8c4b8, 0xb8b0a0, 0xe0d4bc];
/** A4's render: cream, mint, shell pink, powder blue, white, sand. */
const PASTELS = [0xf4ead2, 0xd6ecdc, 0xf4d6cc, 0xd4e2ee, 0xf6f4ee, 0xefdcb8];
/** A4's speed lines: teal, terracotta, navy, jade, flamingo, charcoal. */
const DECO_BANDS = [0x2e7a78, 0xb45a3c, 0x2a3a5c, 0x3e8a64, 0xd8707a, 0x3a3a3c];
/** A6's brick: buff, pale grey, charcoal, soft red, near-white, brown-grey. */
const MODBRICKS = [0xffffff, 0xd4d0cc, 0x6e6660, 0xe8b49c, 0xf6f2ec, 0xb0a090];
/** A6's anodised frames and rails: bronze, dark grey, champagne, black. */
const ANODISED = [0x6a5440, 0x3a3836, 0x9a8466, 0x262626];
const ZINCS = [0xd8dce0, 0xb4bcc4, 0xc4ccd0, 0x8a9098];
const SLATES = [0xd8dce4, 0xd4c8d4, 0xc8d4c8, 0x9c9ea4, 0xeceae6];
/** Ridge rolls: red clay, blue-black, buff. */
const RIDGES = [0x9a4a32, 0x2e3034, 0x9a4a32, 0xb08a60];
/** Brownstone: chocolate, pinkish, dark, warm, umber. */
/** A7's darker bricks over the shared texture: brown, plum, oxblood, umber. */
const DUTCH_BRICKS = [0xc09a90, 0xb09098, 0xd0a090, 0xa08c86];
const BROWNSTONES = [0xffffff, 0xf4dcd0, 0xd4c8c0, 0xf0dcc4, 0xc0b4ac];
/** A2's cornices: brown, black, brownstone, dark green, cream. */
const ROW_CORNICES = [0x3a2c24, 0x1e2022, 0x6a5040, 0x26342a, 0xd8ccb4];
/** A2's sashes: cream, dark brown, black-green, white. */
const SASHES = [0xe9e4d8, 0x2e2520, 0x1e2a24, 0xf0eee8];
/** Front doors in heritage paint: black, Brunswick green, oxblood, navy, plum, ochre, teal. */
const HERITAGE = [0x1c1d1f, 0x1f3a2c, 0x5a1e1c, 0x1e2a44, 0x3e2638, 0xb07a2a, 0x2a5458];
/** S2's stucco: Schönbrunn yellow, ochre, salmon, sage, cream, terracotta, pale blue-grey, white. */
const STUCCO = [0xf6dc96, 0xeccb94, 0xf0c0a6, 0xd2dcc0, 0xf4e8d0, 0xdca07e, 0xd4dce2, 0xf6f2ea];
/** S2's shutters: green, grey-green, grey-blue, oxblood, dove grey, brown. */
const S2_SHUTTERS = [0x2e4a36, 0x6a7a68, 0x5a6a7a, 0x6a2a24, 0xa8aaa4, 0x5a4232];
/** Café parasols: cream, bordeaux, bottle green, navy, terracotta, white. */
const PARASOLS = [0xeee4cc, 0x7a1e26, 0x234a34, 0x23304e, 0xb8583a, 0xf4f2ec];
/** Render: white, warm white, pale grey, sand, anthracite, chalk. */
const RENDERS = [0xf6f4ee, 0xeee8da, 0xd8d6d0, 0xe8dcc6, 0x55585a, 0xf2f0ea];
/** A3's render: white, cream, pale primrose, pale sage, light ochre, pale pink-beige. */
const MID_RENDERS = [0xf4f2ec, 0xeee4cc, 0xf0e6b4, 0xd8dcc8, 0xe4cc9e, 0xeed6c8];
/** A3's panels, the 1960s' colours: tomato red, ochre, teal, sky blue, olive, charcoal. */
const INFILLS = [0xb4402e, 0xd2a03a, 0x2e7a78, 0x6a9cc4, 0x7a8a46, 0x3a3e42];
/** Timber cladding: larch, silver-weathered, charred, cedar, honey. */
const TIMBER = [0xe6b488, 0xc4c2bc, 0x4a4644, 0xd2905e, 0xf0cc96];
/** C8's battens: black, charcoal, falu red, tarred brown, silvered larch. */
const BARNS = [0x2a2a2c, 0x46484a, 0x8a3428, 0x4a3a30, 0xb4aea4];
/** C8's roof: anthracite, black, graphite, pale zinc. */
const DARK_ZINCS = [0x5a5e64, 0x404448, 0x6e747a, 0xb4bcc4];
/** Window frames, copings and doors: anthracite (most), black, bronze. */
const FRAMES = [0x33373b, 0x1e1f21, 0x33373b, 0x6e5e4a, 0x40454a];
/** C4's boards: natural cedar, honey pine, walnut, barn red, weathered grey, forest green, whitewash. */
const STAINS = [0xd8a070, 0xeec890, 0x8a5c40, 0xb04c3a, 0xc0bab0, 0x7a9670, 0xf2ece0];
/** Cedar shakes: natural, silvered, dark-stained, red cedar, charcoal. */
const SHAKES = [0xd8b090, 0xc4c0b8, 0x8a7060, 0xc89078, 0x84807a];
/** C4's trim: dark brown, white, black, cream, barn red, forest green. */
const TRIMS = [0x3a2a20, 0xeeeae2, 0x1e1e1e, 0xe4d8bc, 0x7a2a22, 0x2e4234];
/** Front doors and deck chairs: red, mustard, teal, navy, orange, oiled wood. */
const BRIGHTS = [0xa02a22, 0xd09a2a, 0x2a6a6a, 0x24344e, 0xc8642a, 0x8a5a36];
/** S3's porcelain enamel: red, turquoise, royal blue, maroon, green, black. */
const ENAMELS = [0xa3202a, 0x1d8a88, 0x234f9c, 0x6a1c2a, 0x2a6e48, 0x1e1e20];
/** Neon: red, pink, blue, green, amber, white. */
const NEONS = [0xff2a1e, 0xff3c9a, 0x2a8cff, 0x30ff7a, 0xffa21e, 0xfff0e0];
/** S4's steelwork (windows, beams, canopy): black, works green, grey, oxide red, cream, blue-grey. */
const STEELS = [0x1e2022, 0x2c4436, 0x5a5e62, 0x6a2a20, 0xd8d2c0, 0x34465a];
/** S4's timber doors: green, oxblood, brown, blue, grey. */
const WORKS_DOORS = [0x3a5a40, 0x6a2620, 0x5a3e2a, 0x2e4a66, 0x7a7c78];
/** Corrugated sheet: weathered galvanising (most), grey paint, oxide red, green, dark grey. */
const SHEETS = [0xe4e4e0, 0xd4d4d0, 0xc4c6c4, 0xc87860, 0x9ab49a, 0x8a8e92];
/** O1 and O2's glass (O3 has its own): blue-green, blue, bronze, neutral grey, green, silver-blue. */
const OFFICE_GLASS = [0x7fb2aa, 0x7f9cc4, 0xb89a74, 0x949aa0, 0x86b48e, 0xb4c4d0];
/** O1 and O2's metalwork: silver, dark bronze, black, champagne, white, mid grey. */
const MULLIONS = [0xb8bcc0, 0x4a3e34, 0x1e2022, 0xc8b894, 0xe8e8e4, 0x7a8086];
/** O3's concrete: warm grey, pale, cool grey, buff, dark grey, pinkish aggregate. */
const CONCRETES = [0xe4e0d8, 0xf4f2ec, 0xd4d8dc, 0xece0c8, 0xb4b2ae, 0xecdcd4];
/** O3's glass: bronze, grey, dark bronze, green, neutral. */
const O3_GLASS = [0xb89a74, 0x949aa0, 0x8a7458, 0x86b48e, 0xa8aaa8];
/** O3's frames: dark bronze, black, anthracite, light bronze, mid grey. */
const O3_METALS = [0x4a3e34, 0x1e2022, 0x33373b, 0x8a6a48, 0x7a8086];
/** L1's limestone: Indiana buff, pale grey, cream, warm pink, silver-grey, ivory. */
const LIMESTONES = [0xf4ead8, 0xdcdcd8, 0xfff4dc, 0xf0d4c4, 0xc8ccd0, 0xfffaf0];
/** L1's metalwork, frames to spandrels: statuary bronze, aluminium, verdigris, nickel, black, light bronze. */
const DECO_METALS = [0x8a6440, 0xc4c8cc, 0x6a8a76, 0xdcd8cc, 0x2e2e30, 0xb08a5a];
/** O5's mosaic: turquoise, sky blue, pale grey, sea green, sand. */
const MOSAICS = [0x5ab4b4, 0x8cb4dc, 0xd4d8d8, 0x7cbca0, 0xe4d4b0];
/** O5's enamel spandrels: teal, cobalt, mustard, coral, slate, mint. */
const PANELS50 = [0x1f6f78, 0x2a4a8a, 0xd8a838, 0xd8604a, 0x46525e, 0x8ccab0];
/** L10's carved stone, near its walls' own colour (minster_tex): Caen stone, pale and warm. */
const CARVED = 0xe4d6ba;
/** Foliage tints over the leaf textures: mid greens, a dark one, a yellow-green, a blue-green. */
const FOLIAGE = [0xd6e2c4, 0xbcd0a8, 0xe8ecc0, 0xa8bc98, 0xc8dcc8, 0xdce8b0];
/** Car paint, as on real roads: white, black, silvers and greys most; then blue, red, green, beige, burgundy. */
export const CAR_PAINTS = [0xeceae6, 0x16181b, 0xa9adb1, 0x5c6066, 0xeceae6, 0x1f3550, 0x9c1f22, 0x2e4a3c, 0xb8ab90, 0x5a1c26, 0x7e8a94, 0x16181b];

const cache = new Map<string, THREE.Material>();
/** Glass and lamps, which follow the time of day (see City.light). */
const glassMats = new Set<THREE.MeshStandardMaterial>();
let skyEnv: THREE.Texture | null = null;

/** The sky the realistic glass reflects; set by the scene when the light changes. */
export function setRealEnv(env: THREE.Texture) {
  skyEnv = env;
  for (const m of glassMats) {
    m.envMap = env;
    m.needsUpdate = true;
  }
}

// ---- water ------------------------------------------------------------------------

/** The clock every water surface and fountain spray runs on; see setWaterTime. */
export const waterUniforms = { uTime: { value: 0 } };
/** Moves the water on: call every frame with the time in seconds. */
export function setWaterTime(t: number) {
  waterUniforms.uTime.value = t;
}

const WATER_NOISE = /* glsl */ `
  float wHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float wNoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(wHash(i), wHash(i + vec2(1, 0)), f.x), mix(wHash(i + vec2(0, 1)), wHash(i + vec2(1, 1)), f.x), f.y);
  }
  // Slope (d/dx, d/dz) of a wave of direction d, wavenumber k, amplitude a, speed w.
  vec2 wWave(vec2 p, vec2 d, float k, float a, float w) { return d * (a * k * cos(dot(d, p) * k + uTime * w)); }
`;

const waterCache = new Map<string, THREE.MeshStandardMaterial>();
/**
 * Moving water, all in the shader: level surfaces ripple (waves summed in
 * world space, flowing toward +z, small ones fading with distance so they do
 * not shimmer; `ring` adds rings spreading from a point, where a fountain's
 * water lands), steep ones (a fountain's jet and falling streams) run with
 * white streaks. The sky is in it at grazing angles (fresnel, from the
 * environment map). `amp` scales the waves, `scale` their size (2 is half
 * as big). `userData.water` marks it for day and night tints.
 */
export function waterMat(o: { amp?: number; scale?: number; ring?: [number, number]; color?: number } = {}): THREE.MeshStandardMaterial {
  const { amp = 1, scale = 1, ring, color = 0x173238 } = o;
  const key = `${amp}:${scale}:${ring}:${color}`;
  let m = waterCache.get(key);
  if (m) return m;
  m = new THREE.MeshStandardMaterial({ color, roughness: 0.2, metalness: 0, envMapIntensity: 0.3 });
  if (skyEnv) m.envMap = skyEnv;
  glassMats.add(m);
  m.userData.water = true;
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = waterUniforms.uTime;
    sh.uniforms.uAmp = { value: amp };
    sh.uniforms.uScale = { value: scale };
    sh.uniforms.uRing = { value: new THREE.Vector3(ring?.[0] ?? 0, ring?.[1] ?? 0, ring ? 1 : 0) };
    sh.vertexShader = sh.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vWW;\nvarying vec3 vWN;")
      .replace("#include <worldpos_vertex>", "#include <worldpos_vertex>\nvWW = (modelMatrix * vec4(transformed, 1.0)).xyz;\nvWN = normalize(mat3(modelMatrix) * objectNormal);");
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <common>", `#include <common>\nuniform float uTime;\nuniform float uAmp;\nuniform float uScale;\nuniform vec3 uRing;\nvarying vec3 vWW;\nvarying vec3 vWN;\n${WATER_NOISE}`)
      .replace(
        "#include <map_fragment>",
        `#include <map_fragment>
        float wSteep = 1.0 - smoothstep(0.55, 0.8, abs(vWN.y));
        if (wSteep > 0.0) {
          // Falling water: white streaks running down, broken up round the stream.
          vec2 sp = vec2(dot(vWW.xz, vec2(7.0, 5.0)), vWW.y * 3.0 + uTime * 5.0);
          float streak = wNoise(sp) * 0.65 + wNoise(sp * 2.7) * 0.35;
          // Broken into falling sheets, not a solid rod.
          if (wSteep > 0.5 && streak < 0.47) discard;
          diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(0.55, 0.68, 0.72), vec3(0.95), smoothstep(0.35, 0.8, streak)), wSteep);
        }`,
      )
      .replace(
        "#include <normal_fragment_maps>",
        `#include <normal_fragment_maps>
        if (wSteep < 1.0) {
          vec2 p = vWW.xz * uScale;
          float far = smoothstep(260.0 / uScale, 30.0 / uScale, distance(cameraPosition, vWW));
          vec2 g = wWave(p, normalize(vec2(0.15, 1.0)), 0.31, 0.06, 0.8)
                 + wWave(p, normalize(vec2(0.15, 1.0)), 0.47, 0.05, 1.1)
                 + wWave(p, normalize(vec2(-0.45, 1.0)), 0.83, 0.03, 1.7)
                 + wWave(p, normalize(vec2(0.75, 0.66)), 1.37, 0.018, 2.3) * (0.4 + 0.6 * far)
                 + wWave(p, normalize(vec2(-0.9, 0.43)), 2.29, 0.011, 3.1) * far
                 + wWave(p, normalize(vec2(0.31, -0.95)), 3.71, 0.007, 3.9) * far
                 + wWave(p, normalize(vec2(0.98, 0.2)), 5.93, 0.004, 4.8) * far
                 + wWave(p, normalize(vec2(-0.2, -0.98)), 8.77, 0.003, 6.1) * far;
          g *= uAmp;
          if (uRing.z > 0.0) {
            // Rings spreading from where the water lands, fading outward.
            vec2 d = vWW.xz - uRing.xy;
            float r = max(length(d), 0.001);
            vec2 dir = d / r;
            g += dir * (0.09 * 7.0 * cos(r * 7.0 - uTime * 6.0) + 0.05 * 11.0 * cos(r * 11.0 - uTime * 8.5 + 1.3)) * exp(-r * 0.35);
          }
          vec3 wn = normalize(vec3(-g.x, 1.0, -g.y));
          normal = normalize(mix(normal, (viewMatrix * vec4(wn, 0.0)).xyz, 1.0 - wSteep));
        }`,
      );
  };
  m.customProgramCacheKey = () => "water";
  waterCache.set(key, m);
  return m;
}

/**
 * A fountain's spray, drawn by the GPU alone (no per-frame work): the jet
 * from the top falls back into the upper basin, and eight streams arc from
 * the upper basin's rim into the lower one.
 * `x, y, z` is the fountain's foot, `s` its scale.
 */
/** The spray's brightness, dimmed at night by setSignals. */
const sprayBright = { value: 1 };
/** Render pixels per CSS pixel, so the drops keep their size at any render scale. */
const sprayScale = { value: 1 };
export function setSprayScale(px: number) {
  sprayScale.value = px;
}

export function fountainSpray(x: number, y: number, z: number, s: number): THREE.Points {
  const N = 1400;
  const p0 = new Float32Array(N * 3);
  const v = new Float32Array(N * 3);
  const life = new Float32Array(N * 2);
  const r = (k: number) => {
    const t = Math.sin(k * 12.9898) * 43758.5453;
    return t - Math.floor(t);
  };
  const g = 9.8;
  for (let i = 0; i < N; i++) {
    let px: number, py: number, pz: number, vx: number, vy: number, vz: number, T: number;
    if (i < N * 0.45) {
      // The jet: up from the top, falling back on the upper basin.
      const a = r(i + 1) * Math.PI * 2;
      const spread = 0.25 + r(i + 2) * 0.5;
      [px, py, pz] = [0, 4.35 * s, 0];
      [vx, vy, vz] = [Math.cos(a) * spread, 3.6 + r(i + 3) * 1.2, Math.sin(a) * spread];
      const h = py - 2.25 * s;
      T = (vy + Math.sqrt(vy * vy + 2 * g * h)) / g;
    } else {
      // The streams: from the upper basin's rim, out and down into the lower basin.
      const k = Math.floor(r(i + 4) * 8);
      const a = (k / 8) * Math.PI * 2 + (r(i + 5) - 0.5) * 0.12;
      const [ra, rb] = [1.12 * s, (1.45 + r(i + 6) * 0.3) * s];
      [px, py, pz] = [Math.cos(a) * ra, 2.24 * s, Math.sin(a) * ra];
      T = 0.42 + r(i + 7) * 0.12;
      const drop = 2.24 * s - 0.62 * s;
      [vx, vy, vz] = [(Math.cos(a) * (rb - ra)) / T, (-drop + 0.5 * g * T * T) / T, (Math.sin(a) * (rb - ra)) / T];
    }
    p0.set([px, py, pz], i * 3);
    v.set([vx, vy, vz], i * 3);
    life.set([T, r(i + 8)], i * 2);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(p0, 3));
  geo.setAttribute("aVel", new THREE.BufferAttribute(v, 3));
  geo.setAttribute("aLife", new THREE.BufferAttribute(life, 2));
  const mat = new THREE.ShaderMaterial({
    uniforms: { uTime: waterUniforms.uTime, uSize: { value: 0.09 }, uBright: sprayBright, uPx: sprayScale },
    transparent: true,
    depthWrite: false,
    vertexShader: /* glsl */ `
      uniform float uTime;
      uniform float uSize;
      uniform float uPx;
      attribute vec3 aVel;
      attribute vec2 aLife;
      varying float vFade;
      void main() {
        float t = mod(uTime + aLife.y * aLife.x * 7.0, aLife.x);
        vec3 p = position + aVel * t + vec3(0.0, -4.9 * t * t, 0.0);
        vFade = smoothstep(0.0, 0.08, t) * (1.0 - smoothstep(0.8, 1.0, t / aLife.x));
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * mv;
        gl_PointSize = uSize * uPx * 900.0 / -mv.z;
      }`,
    fragmentShader: /* glsl */ `
      uniform float uBright;
      varying float vFade;
      void main() {
        float d = length(gl_PointCoord - 0.5);
        if (d > 0.5) discard;
        gl_FragColor = vec4(vec3(0.9, 0.95, 1.0) * uBright, (1.0 - d * 2.0) * 0.55 * vFade);
        #include <colorspace_fragment>
      }`,
  });
  const pts = new THREE.Points(geo, mat);
  pts.position.set(x, y, z);
  pts.frustumCulled = false;
  pts.userData.spray = true;
  return pts;
}

/** Signal lenses, by role and phase ("a" or "b": the two roads at a crossing); see setSignals. */
const signals: { m: THREE.MeshStandardMaterial; role: string; phase: string }[] = [];
const LENS: Record<string, number> = { sig_red: 0xff2a1a, sig_amber: 0xffa21a, sig_green: 0x3aff8a, ped_red: 0xff3a1a, ped_white: 0xf4f0e6 };

/**
 * Lights the traffic signals by the cycle the cars obey (signal() in
 * roads.ts); the walk signal shows white in the walk phase, when every road
 * has red (walkLeft()). `night` (0-1) brightens the lit lenses.
 */
export function setSignals(t: number, night = 0) {
  sprayBright.value = 1 - 0.78 * night;
  const walk = walkLeft(t) > 0;
  for (const { m, role, phase } of signals) {
    const state = signal(t, phase);
    const on = role === "ped_white" ? walk : role === "ped_red" ? !walk : role === `sig_${state}`;
    m.emissiveIntensity = on ? 2.2 + 3 * night : 0;
  }
}

/** leaves: false with `&leaves=0`, for comparing the leaf shading and depth pre-pass with what came before. */
export const LEAF_OPT = new URLSearchParams(location.search).get("leaves") !== "0";

/**
 * A card seen edge-on smears its leaves into streaks and gives the crown away
 * as flat sheets: thin it out as it turns edge-on (its true face, from the
 * screen-space derivatives; the normals are bent). Shared by the leaves and
 * their depth pre-pass, which must cut out exactly the same pixels.
 */
const THIN = "vec3 cardN = normalize(cross(dFdx(vViewPosition), dFdy(vViewPosition)));\ndiffuseColor.a *= smoothstep(0.05, 0.25, abs(dot(cardN, normalize(vViewPosition))));\n#include <alphatest_fragment>";

/**
 * backlight: a leaf lets light through. Each light's (shadowed) light adds
 * some of the leaf's colour on the side away from it, most when the eye
 * looks towards the light through the crown, so trees glow against a low sun.
 */
const BACKLIGHT = `RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
		reflectedLight.directDiffuse += directLight.color * diffuseColor.rgb * vec3( 1.0, 1.05, 0.7 ) * ( 0.18 * max( 0.0, - dot( geometryNormal, directLight.direction ) ) + 0.55 * pow( max( 0.0, dot( - geometryViewDir, directLight.direction ) ), 5.0 ) );`;

/**
 * Leaf cards: the cluster texture alpha-tested, both sides lit as the front
 * (the normals are bent out from the crown, see bendLeaves), baked AO,
 * backlit. `userData.foliage` marks them for the depth pre-pass (leafDepth()).
 */
function foliage(name: string, color: number, ao: THREE.Texture): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ map: tex(`${name}_col`), color, alphaTest: 0.45, side: THREE.DoubleSide, roughness: 0.78, aoMap: ao, aoMapIntensity: 0.55 });
  m.userData.foliage = true;
  m.userData.snow = 0.5;
  m.onBeforeCompile = (sh) => {
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <normal_fragment_begin>", THREE.ShaderChunk.normal_fragment_begin.replace("normal *= faceDirection;", ""))
      .replace("#include <alphatest_fragment>", THIN);
    if (LEAF_OPT) sh.fragmentShader = sh.fragmentShader.replace("#include <lights_fragment_begin>", THREE.ShaderChunk.lights_fragment_begin.replaceAll("RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );", BACKLIGHT));
  };
  m.customProgramCacheKey = () => (LEAF_OPT ? "foliage+" : "foliage");
  return m;
}

const leafDepths = new WeakMap<THREE.Material, THREE.MeshBasicMaterial>();

/**
 * leaves: the depth pre-pass for a leaf material (scene.ts, leafPass()):
 * no colour, no light, only its cut-out (and any vertex step it carries in
 * `userData.vertex`, see nearOnly()), so the lit pass after it shades
 * each pixel once instead of once for every leaf layer behind it.
 */
export function leafDepth(m: THREE.MeshStandardMaterial): THREE.MeshBasicMaterial {
  let d = leafDepths.get(m);
  if (!d) {
    d = new THREE.MeshBasicMaterial({ map: m.map, alphaTest: m.alphaTest, side: m.side, colorWrite: false, alphaToCoverage: true, fog: false });
    // The two shaders round a vertex's depth a hair apart, so far crowns
    // failed the lit pass and showed the sky through: push the pre-pass back.
    d.polygonOffset = true;
    d.polygonOffsetFactor = 1;
    d.polygonOffsetUnits = 2;
    d.onBeforeCompile = (sh) => {
      sh.vertexShader = "varying vec3 vViewPosition;\n" + sh.vertexShader.replace("#include <project_vertex>", `#include <project_vertex>\nvViewPosition = - mvPosition.xyz;\n${m.userData.vertex ?? ""}`);
      sh.fragmentShader = "varying vec3 vViewPosition;\n" + sh.fragmentShader.replace("#include <alphatest_fragment>", THIN);
    };
    d.customProgramCacheKey = () => (m.userData.vertex ? "leafdepth:near-only" : "leafdepth");
    leafDepths.set(m, d);
  }
  return d;
}

/**
 * A tiling ground material (grass, paving, asphalt) mapped by world x / z,
 * so boxes of any size share it without UVs of their own; `tile` in metres.
 */
export function groundMat(name: string, tile: number, opts: Std & { normal?: number } = {}): THREE.MeshStandardMaterial {
  const key = `ground:${name}:${tile}:${JSON.stringify(opts)}`;
  let m = cache.get(key) as THREE.MeshStandardMaterial | undefined;
  if (m) return m;
  const { normal = 1, ...rest } = opts;
  m = new THREE.MeshStandardMaterial({ map: tex(`${name}_col`), normalMap: tex(`${name}_nrm`, [1, 1], false), roughness: 0.9, ...rest });
  m.normalScale.set(normal, -normal);
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uTile = { value: 1 / tile };
    sh.vertexShader = sh.vertexShader
      .replace("#include <common>", "#include <common>\nuniform float uTile;")
      .replace("#include <uv_vertex>", "#include <uv_vertex>\nvec2 gUv = (modelMatrix * vec4(position, 1.0)).xz * uTile;\nvMapUv = gUv;\nvNormalMapUv = gUv;");
  };
  m.customProgramCacheKey = () => "ground";
  m.userData.real = true;
  // Traffic keeps the roads to slush under snow (weatherfx.ts).
  if (name === "asphalt") m.userData.snow = 0.4;
  cache.set(key, m);
  return m;
}

/**
 * The material for a role of model `id`, for one building's paint and
 * damage (0-2). Shared between buildings with the same choices; `variant`
 * keeps a set apart (traffic's lamps light at night, parked cars' do not).
 * Car paint takes CAR_PAINTS[paint.wall], or white for paint.wall < 0 so
 * instance colours tint it.
 */
export function realMat(id: string, role: string, paint: Paint, damage: number, variant = ""): THREE.Material {
  const pick = (list: number[], i: number) => list[((i % list.length) + list.length) % list.length];
  const tinted = ["brick", "bluebrick", "rubbed", "steelframe", "doors", "corrugated", "works", "siding", "shutter", "shopframe", "door", "shingle", "sign", "cornice", "ghost", "render", "cladding", "alu", "shake", "boards", "timber", "chair", "enamel", "neon", "neon2", "dinername", "carpaint", "slate", "ridge", "rustic", "cafename", "parasol", "officeglass", "spandrel", "mullion", "blades", "towername", "cladstone", "boardform", "floodstone", "deco", "bronze", "deconame", "stationname", "stonename", "brownstone", "door2", "door3", "infill", "fieldstone", "stoneslate", "oak", "plaintile", "zincseam", "band", "fin", "modbrick", "mosaic", "o5panel", "brick2", "barnboard", "millcoat", "millname", "fanpaint", "picturename", "poster", "bill", "programme", "scallop", "ladytrim", "ladyaccent", "ladysash", ...LEAVES, "hedge"].includes(role) || (id === "a2" && role === "frame") || (id === "a5" && role === "stone");
  const names = namesFor(id, role);
  const cell = names?.cell(paint.name, paint.signs) ?? -1;
  const key = `${id}:${role}:${damage}:${variant}:${tinted ? `${paint.wall}:${paint.accent}:${paint.roof}:${paint.signs}:${cell}` : ""}`;
  let m = cache.get(key);
  if (m) return m;
  const ao = loaded.get(id)!.ao;
  const shade = [1, 0.72, 0.42, 0.36][Math.min(3, damage)];
  const w = (mat: THREE.MeshStandardMaterial, weather = 0) => weathered(mat, ao, weather + damage * 0.8);
  const room = (kind: RoomKind, tint?: number) => {
    const g = glass(kind, damage / 2, tint);
    if (skyEnv) g.envMap = skyEnv;
    glassMats.add(g);
    return g;
  };
  const accent = id === "c1" ? pick(SHUTTERS, paint.accent) : pick(SHOPFRONTS, paint.accent);
  const frame = pick(FRAMES, paint.roof);
  const lady = LADIES[(paint.wall + paint.accent) % LADIES.length];
  /** Glossy glass without a room behind: sky reflections only. */
  const sheen = (params: THREE.MeshPhysicalMaterialParameters) => {
    const g = new THREE.MeshPhysicalMaterial({ roughness: 0.08, ior: 1.5, ...params });
    if (skyEnv) g.envMap = skyEnv;
    glassMats.add(g);
    return g;
  };
  // A ruin's windows: burnt out, black and empty.
  if (damage >= 3 && (role.endsWith("glass") || role === "stained" || role === "rose")) role = "gutted";
  switch (role) {
    case "gutted": m = plain(0x0b0a09, 0.95); break;
    case "brick": m = w(pbr("brick", [1.72, 1.8], { rough: true, color: id === "c1" ? 0xffffff : pick(BRICK_TINTS, paint.wall) }), 1.6); break;
    // A7's third house: Dutch brick, darker, brown to plum.
    case "brick2": m = w(pbr("brick", [1.72, 1.8], { rough: true, color: pick(DUTCH_BRICKS, paint.wall + paint.accent) }), 1.6); break;
    // A5's mouldings are cut from the same limestone as its walls.
    case "stone": m = w(pbr("stone", [2, 2], { roughness: 0.82, color: id === "a5" ? new THREE.Color(pick(LIMESTONES, paint.wall)).multiply(new THREE.Color(0xfff6e6)).getHex() : 0xffffff }), 1.6); break;
    // The factory.
    case "bluebrick": m = w(pbr("brick", [1.72, 1.8], { rough: true, color: 0x50566e }), 1.2); break;
    case "rubbed": m = w(plain(new THREE.Color(0xa04a32).multiply(new THREE.Color(pick(BRICK_TINTS, paint.wall))).getHex(), 0.85), 1.6); break;
    case "steelframe": m = w(plain(pick(STEELS, paint.accent), 0.5, 0.3), 1); break;
    case "doors": m = w(pbr("boards", [1.4, 1.4], { roughness: 0.75, color: pick(WORKS_DOORS, paint.accent + 1) }), 1.2); break;
    case "copper": m = w(plain(0x5a8a74, 0.6, 0.4)); break;
    // Weathered sheet is dull: no sky in it, or it reads as glass from above.
    case "corrugated": m = w(pbr("corrugated", [1.52, 2.4], { rough: true, metalness: 0.15, color: pick(SHEETS, paint.roof) }), 1.4); break;
    case "northlight":
      // Wired glass up in the roof: the sky by day, the shop floor's lamps by night.
      m = sheen({ color: 0x2a3236, roughness: 0.18, emissive: 0xe8d8b4, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 0.22;
      break;
    case "works":
    case "millname":
      m = new THREE.MeshStandardMaterial({ map: names!.texture(cell), transparent: true, opacity: 0.85, roughness: 0.9, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      break;
    case "ashlar": m = w(pbr("ashlar", [2.4, 1.8], { roughness: 0.85 }), 1.4); break;
    case "granite": m = w(new THREE.MeshStandardMaterial({ map: tex("granite_col"), roughness: 0.5 }), 0.5); break;
    case "roof": m = w(pbr("roof", [4, 4], { roughness: 0.92 }), 1); break;
    case "wood": m = w(pbr("wood", [1.2, 1.2], { roughness: 0.9 }), 0.8); break;
    case "deck": m = w(pbr("wood", [1.2, 1.2], { roughness: 0.8, color: 0xb8c0c4 }), 0.6); break;
    case "concrete": m = w(pbr("stone", [2, 2], { color: 0xb8b8b4, roughness: 0.95 }), 1); break;
    case "siding": m = w(pbr("siding", [2.4, 1.2], { rough: true, color: id === "c9" ? lady[0] : pick(SIDING, paint.wall) }), 0.7); break;
    case "shingle": m = w(pbr("shingle", [2, 1.12], { roughness: 0.95, color: pick(SHINGLES, paint.roof) }), 0.8); break;
    case "shutter": m = w(pbr("louvre", [1, 1], { roughness: 0.55, color: id === "s2" ? pick(S2_SHUTTERS, paint.wall + paint.roof) : accent })); break;
    // C9's fish-scale shingles and joinery.
    case "scallop": m = w(pbr("scallop", [1.2, 1.2], { roughness: 0.8, color: lady[1] }), 0.5); break;
    case "ladytrim": m = w(plain(lady[2], 0.5), 0.4); break;
    case "ladyaccent": m = w(plain(lady[3], 0.45), 0.3); break;
    case "ladysash": m = w(plain(lady[4], 0.4)); break;
    case "trim": m = w(plain(0xeeebe2, 0.55), 0.5); break;
    case "cornice": m = w(plain(pick(id === "a2" ? ROW_CORNICES : CORNICES, paint.roof), 0.5, 0.2), 1.2); break;
    case "brownstone": m = w(pbr("brownstone", [2.4, 1.8], { rough: true, color: pick(BROWNSTONES, paint.wall) }), 1.5); break;
    case "paint": m = w(plain(0xf0ede4, 0.6), 0.6); break;
    case "ceiling": m = w(plain(0xb4d4d2, 0.6)); break;
    case "gutter": m = w(plain(0xe4e2dc, 0.4, 0.3)); break;
    case "frame": m = w(plain(id === "c1" ? 0xf2efe8 : id === "a2" ? pick(SASHES, paint.roof) : 0xe9e4d8, 0.42)); break;
    case "shopframe": m = w(plain(accent, 0.35)); break;
    case "door": m = w(plain(id === "c9" ? lady[5] : id === "c1" ? accent : id === "c3" || id === "c8" ? frame : id === "c4" ? pick(BRIGHTS, paint.accent + paint.wall) : id === "c2" || id === "c5" || id === "c6" || id === "c7" || id === "a2" || id === "a5" || id === "a7" ? pick(HERITAGE, paint.accent) : 0x3a2216, 0.38)); break;
    // A2's other two houses.
    case "door2": m = w(plain(pick(HERITAGE, paint.accent + 2), 0.38)); break;
    case "door3": m = w(plain(pick(HERITAGE, paint.accent + 5), 0.38)); break;
    case "render": m = w(pbr("render", [3, 3], { roughness: 0.9, normal: 0.6, color: id === "h1" || id === "o5" ? 0xf0eee8 : id === "s2" ? pick(STUCCO, paint.wall) : id === "a3" ? pick(MID_RENDERS, paint.wall) : id === "c7" ? pick(LIMEWASH, paint.wall) : id === "a4" || id === "s10" ? pick(PASTELS, paint.wall) : pick(RENDERS, paint.wall) }), id === "s2" ? 1.2 : id === "a3" ? 0.45 : 0.4);
      // A3's walls sit deep between balconies: the bake over-darkens them against the bounce they would get.
      if (id === "a3") (m as THREE.MeshStandardMaterial).aoMapIntensity = 0.55;
      break;
    // A3's coloured panels under the windows and up the stair band.
    case "infill": m = w(plain(pick(INFILLS, paint.accent), 0.45), 0.5); break;
    // Roller shutters let down in the windows: grey blades.
    case "roller": m = w(pbr("blades", [1, 1], { roughness: 0.6, metalness: 0.1, color: 0xd4d2cc }), 0.6); break;
    // Frosted glass in the balcony rails: sky in it, a little see-through.
    case "railglass": {
      const g = new THREE.MeshPhysicalMaterial({ color: 0xa8c4be, roughness: 0.2, ior: 1.5, transparent: true, opacity: 0.32, side: THREE.DoubleSide, depthWrite: false });
      if (skyEnv) g.envMap = skyEnv;
      g.userData.noShadow = true;
      glassMats.add(g);
      m = g;
      break;
    }
    // S2's banded rustication: the stucco a shade deeper.
    case "rustic": m = w(pbr("rustic", [3, 1.2], { roughness: 0.88, normal: 0.9, color: new THREE.Color(pick(id === "a5" ? LIMESTONES : STUCCO, paint.wall)).multiplyScalar(0.92).getHex() }), 1.4); break;
    // A6's machine-made brick: one even colour across the wall, as new brick is.
    case "modbrick": m = w(pbr("modbrick", [2.4, 1.8], { rough: true, normal: 0.8, color: pick(MODBRICKS, paint.wall) }), 0.5); break;
    // A4's speed lines and the canopy's edge, and the tower's fins.
    case "band": m = w(plain(pick(DECO_BANDS, paint.accent), 0.5), 0.6); break;
    case "fin": m = w(plain(new THREE.Color(pick(PASTELS, paint.wall + 2)).lerp(new THREE.Color(0xffffff), 0.4).getHex(), 0.6), 0.6); break;
    // Standing-seam zinc on A5's mansard: new, weathered blue-grey, darker, anthracite.
    case "zincseam": m = w(pbr("zincseam", [1, 1], { roughness: 0.55, metalness: 0.45, color: id === "c8" ? pick(DARK_ZINCS, paint.roof) : pick(ZINCS, paint.roof) }), 0.9); break;
    case "parasol": m = w(plain(pick(PARASOLS, paint.accent + paint.signs), 0.9)); break;
    case "cane": m = w(plain(0xc8a46a, 0.85)); break;
    case "cafename": {
      const t = cafeNames.texture(cell);
      m = new THREE.MeshStandardMaterial({ map: t, alphaTest: 0.5, roughness: 0.3, metalness: 0.7, emissive: 0xffe0a0, emissiveMap: t, emissiveIntensity: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      if (damage < 2) m.userData.night = 0.3;
      break;
    }
    // C8's boards behind their battens, in the battens' stain.
    case "barnboard": m = w(pbr("boards", [1.4, 1.4], { roughness: 0.86, color: pick(BARNS, paint.wall) }), 0.6); break;
    case "cladding": m = w(pbr("battens", [1.3, 1.3], { roughness: 0.8, color: id === "c8" ? pick(BARNS, paint.wall) : pick(TIMBER, paint.accent) }), 0.4); break;
    case "alu": m = w(plain(id === "a3" ? pick(MULLIONS, paint.roof) : id === "o5" ? 0xc2c6c8 : frame, 0.4, 0.5)); break;
    case "shake": m = w(pbr("shake", [1.5, 1.5], { roughness: 0.92, color: pick(SHAKES, paint.roof) }), 0.9); break;
    case "boards": m = w(pbr("boards", [1.4, 1.4], { roughness: 0.82, color: pick(STAINS, paint.wall) }), 0.6); break;
    case "timber": m = w(plain(pick(TRIMS, paint.accent), 0.6)); break;
    case "slate": m = w(pbr("slate", [2, 1.2], { rough: true, color: pick(SLATES, paint.roof) }), 0.7); break;
    case "stoneslate": m = w(pbr("slate", [2, 1.2], { rough: true, color: new THREE.Color(pick(STONESLATES, paint.roof)).multiply(new THREE.Color(0xe8d8c0)).getHex() }), 1.0); break;
    case "oak": m = w(pbr("wood", [1.2, 1.2], { roughness: 0.85, color: pick(OAKS, paint.accent) }), 0.8); break;
    case "plaintile": m = w(pbr("plaintile", [1.32, 1.2], { color: pick(PLAINTILES, paint.roof) }), 0.9); break;
    case "fieldstone": m = w(pbr("fieldstone", [2, 2], { roughness: 0.9, normal: 1.2, color: pick(FIELDSTONES, paint.wall) }), 1.4); break;
    case "ridge": m = w(plain(pick(RIDGES, paint.roof + 1), 0.7), 0.6); break;
    case "lead": m = w(plain(0x6e7276, 0.55, 0.3), 0.8); break;
    case "chair": m = w(plain(pick(BRIGHTS, paint.accent + paint.wall + 2), 0.55)); break;
    case "logend": m = w(plain(0xc8a478, 0.9)); break;
    case "stainless":
    case "fluted": {
      // Polished metal shows what it reflects: the sky, like the glass.
      const steel = role === "fluted" ? pbr("fluted", [1, 0.4], { rough: true, metalness: 1 }) : plain(0xd8dce0, 0.22, 1);
      if (skyEnv) steel.envMap = skyEnv;
      glassMats.add(steel);
      m = w(steel, 0.3);
      break;
    }
    case "enamel": m = w(plain(pick(ENAMELS, paint.accent), 0.25), 0.3); break;
    case "cream": m = w(plain(0xf0e9d8, 0.3), 0.3); break;
    case "glassblock": {
      const gb = pbr("glassblock", [0.8, 0.8], { roughness: 0.1 });
      gb.emissive.setHex(0xffe2b8);
      gb.emissiveMap = tex("glassblock_col", [0.8, 0.8]);
      gb.emissiveIntensity = 0;
      if (damage < 2) gb.userData.night = 0.7;
      m = w(gb);
      break;
    }
    case "neon":
    case "neon2": {
      // Glass tubes in their colour by day; lit at night (bloom does the glow).
      const c = pick(NEONS, paint.signs + (role === "neon2" ? 2 : 0));
      m = plain(new THREE.Color(c).multiplyScalar(0.55).getHex(), 0.2, 0, { emissive: c, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 3.5;
      break;
    }
    case "bulb":
      m = plain(0xfff2d8, 0.2, 0, { emissive: 0xffd890, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 3;
      break;
    case "dinername": {
      const t = dinerNames.texture(cell);
      m = new THREE.MeshStandardMaterial({ map: t, alphaTest: 0.5, roughness: 0.25, metalness: 0.6, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      if (damage < 2) m.userData.night = 0.45;
      break;
    }
    case "stonename": {
      const t = (id === "s9" ? marketNames : stoneNames).texture(cell);
      m = new THREE.MeshStandardMaterial({ map: t, alphaTest: 0.3, roughness: 0.85, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      break;
    }
    case "stationname": {
      const t = stationNames.texture(cell);
      m = new THREE.MeshStandardMaterial({ map: t, alphaTest: 0.5, roughness: 0.3, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      if (damage < 2) m.userData.night = 0.6;
      break;
    }
    // O5's skin: glass mosaic on the end walls, porcelain-enamel spandrels, the lobby's mural and floor.
    // The bus station's name on its marquee, lit by the marquee's lamps at night.
    // The theatre's name, gilt, lit by the canopy's bulbs and floodlights at night.
    case "theatrename": {
      const t = theatreNames.texture(cell);
      m = new THREE.MeshStandardMaterial({ map: t, alphaTest: 0.5, roughness: 0.35, metalness: 0.6, emissive: 0xffd890, emissiveMap: t, emissiveIntensity: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      if (damage < 2) m.userData.night = 0.6;
      break;
    }
    // The windmill: its tower tarred, limewashed or left in brick; white
    // joinery, the cap's painted boards, sailcloth and sacking.
    case "millcoat": {
      const coat = (paint.wall + paint.roof) % 3;
      m = w(coat === 1 ? pbr("render", [3, 3], { roughness: 0.92, normal: 1, color: 0xf4f0e4 }) : pbr("brick", [1.72, 1.8], { rough: coat === 2, roughness: 0.75, color: coat ? 0xffffff : 0x4a4444 }), 1.5);
      break;
    }
    case "tar": m = w(pbr("brick", [1.72, 1.8], { roughness: 0.7, color: 0x3a3636 }), 1); break;
    case "tarboard": m = w(pbr("battens", [1.3, 1.3], { roughness: 0.8, color: 0x3c3836 }), 0.8); break;
    case "millwhite": m = w(plain(0xf0ece0, 0.6), 0.8); break;
    case "capboard": m = w(pbr("boards", [1.4, 1.4], { roughness: 0.7, color: 0xf6f2e6 }), 0.9); break;
    case "fanpaint": m = w(plain(pick(BRIGHTS, paint.accent), 0.5), 0.5); break;
    case "canvas": m = w(plain(0xe6dcc4, 0.95), 0.6); break;
    case "sack": m = w(plain(0xc8b48c, 0.95), 0.6); break;
    // The picture house: its name, and the bills for what's on, lit from behind.
    case "picturename": {
      const t = pictureNames.texture(cell);
      m = new THREE.MeshStandardMaterial({ map: t, alphaTest: 0.5, roughness: 0.3, emissive: 0xffe2a8, emissiveMap: t, emissiveIntensity: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      if (damage < 2) m.userData.night = 1.1;
      break;
    }
    case "poster":
    case "bill":
    case "programme": {
      const t = role === "poster" ? bill(posters(), paint.signs % FILMS.length, true) : bill(role === "bill" ? bills() : programmes(), paint.signs % FILMS.length);
      m = w(plain(0xffffff, 0.3, 0, { map: t, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 0 }));
      if (damage < 2) m.userData.night = role === "poster" ? 0.45 : 0.8;
      break;
    }
    case "lightbox": m = w(plain(0xe8e0cc, 0.4)); break;
    case "busname": {
      const t = busNames.texture(cell);
      m = new THREE.MeshStandardMaterial({ map: t, alphaTest: 0.5, roughness: 0.5, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      if (damage < 2) m.userData.night = 0.5;
      break;
    }
    case "mosaic": m = w(pbr("mosaic", [1, 1], { roughness: 0.3, normal: 0.7, color: pick(MOSAICS, paint.wall) }), 0.4); break;
    case "o5panel": m = w(plain(pick(PANELS50, paint.accent), 0.3, 0.1), 0.8); break;
    case "mural": m = w(new THREE.MeshStandardMaterial({ map: tex("mural_col"), roughness: 0.4 }), 0.6); break;
    case "terrazzo": m = w(pbr("terrazzo", [1.5, 1.5], { roughness: 0.3 }), 0.8); break;
    case "blind": m = w(new THREE.MeshStandardMaterial({ map: tex("blind_col"), roughness: 0.7 }), 0.4); break;
    // S9's stalls: apples, oranges, greens heaped in their crates.
    case "produce0": m = w(pbr("hedge", [0.6, 0.6], { roughness: 0.6, color: 0xc8382a })); break;
    case "produce1": m = w(pbr("hedge", [0.6, 0.6], { roughness: 0.6, color: 0xf09028 })); break;
    case "produce2": m = w(pbr("hedge", [0.6, 0.6], { roughness: 0.8, color: 0x6aa040 })); break;
    case "gravel": m = w(pbr("gravel", [1.5, 1.5], { roughness: 0.95 }), 0.6); break;
    case "sedum": m = w(pbr("sedum", [1.2, 1.2], { roughness: 0.9 })); break;
    // A6's are black monocrystalline panels: the cells' grid stays, the blue goes.
    case "solar": m = sheen({ map: tex("solar_col"), roughness: 0.15, metalness: 0.1, color: id === "a6" ? 0x2c2e32 : 0xffffff }); break;
    case "skyglass": m = sheen({ color: 0x141a20 }); break;
    case "brass": m = w(plain(0xc9a24e, 0.3, 1)); break;
    case "dark": m = w(plain(0x161616, 0.7)); break;
    case "iron": m = w(plain(0x1b1c1e, 0.5, 0.35)); break;
    case "ac": m = w(plain(0xc4c4be, 0.45, 0.4)); break;
    case "steel": m = w(plain(0x4b423b, 0.75, 0.5)); break;
    // C8's window boxes: weathering steel, rusted to a dull orange-brown.
    case "corten": m = w(plain(0x8a4428, 0.85, 0.2)); break;
    case "terracotta": m = w(plain(0x9a5436, 0.8)); break;
    case "canopy": m = plain(0xa8bcc4, 0.08, 0, { transparent: true, opacity: 0.35 }); break;
    case "lamp":
      m = plain(0xfff2d8, 0.3, 0, { emissive: 0xffd9a0, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 6;
      break;
    case "sign": {
      const t = names ? names.texture(cell) : signs(paint.signs % 4);
      m = w(plain(0xffffff, 0.35, 0, { map: t, emissiveMap: t, emissive: 0xffffff, emissiveIntensity: 0 }));
      if (damage < 2) m.userData.night = 0.35;
      break;
    }
    case "ghost":
      m = new THREE.MeshStandardMaterial({ map: ghosts(paint.wall % 4), transparent: true, opacity: 0.6, roughness: 0.95, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      break;
    case "awning": m = w(new THREE.MeshStandardMaterial({ map: tex("awning_col"), roughness: 0.92 })); break;
    case "bars": m = new THREE.MeshStandardMaterial({ map: tex("bars", [1, 1]), alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.5, metalness: 0.35 }); break;
    case "grate": m = new THREE.MeshStandardMaterial({ map: tex("grate", [1, 1]), alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.5, metalness: 0.35 }); break;
    // Vehicles.
    case "carpaint": {
      const car = new THREE.MeshPhysicalMaterial({ color: paint.wall < 0 ? 0xffffff : pick(CAR_PAINTS, paint.wall), roughness: 0.45, metalness: 0.2, clearcoat: 1, clearcoatRoughness: 0.05 });
      if (skyEnv) car.envMap = skyEnv;
      glassMats.add(car);
      m = w(car);
      break;
    }
    case "carglass": m = sheen({ color: 0x0b0e12, roughness: 0.04, metalness: 0.1 }); break;
    case "rubber": m = w(plain(0x1a1b1d, 0.65)); break;
    case "chrome": m = w(plain(0xd8dce0, 0.12, 1)); break;
    case "rim": m = w(plain(0xd4d8dc, 0.3, 0.5)); break;
    case "tyre": m = w(plain(0x262628, 0.9)); break;
    case "plate": m = w(plain(0xe8e6dc, 0.4)); break;
    case "seam": m = plain(0x0a0a0b, 0.9); break;
    case "brake": m = w(plain(0x6a6c6e, 0.45, 0.8)); break;
    case "caliper": m = w(plain(0x2c2e30, 0.5, 0.3)); break;
    case "indicator":
      m = plain(0xd08a20, 0.25, 0, { emissive: 0xffa020, emissiveIntensity: 0 });
      break;
    case "cargo": m = w(plain(0xe6e6e2, 0.5, 0.2)); break;
    case "headlight":
      m = plain(0xf4f2ea, 0.1, 0.3, { emissive: 0xfff2d0, emissiveIntensity: 0 });
      if (variant === "traffic") m.userData.night = 3;
      break;
    case "taillight":
      m = plain(0x7a0e0c, 0.25, 0, { emissive: 0xff2010, emissiveIntensity: 0 });
      if (variant === "traffic") Object.assign(m.userData, { night: 2.2, day: 0.15 });
      break;
    case "taxisign":
      m = plain(0xffd040, 0.4, 0, { emissive: 0xffd040, emissiveIntensity: 0 });
      if (variant === "traffic") Object.assign(m.userData, { night: 1.6, day: 0.2 });
      break;
    case "led":
      m = plain(0x2a1400, 0.4, 0, { emissive: 0xffa020, emissiveIntensity: 0 });
      if (variant === "traffic") Object.assign(m.userData, { night: 1.8, day: 0.5 });
      break;
    // The bridge.
    case "girder": m = w(plain(0x4a625c, 0.55, 0.45), 1.4); break;
    case "road": m = w(pbr("asphalt", [6, 6], { roughness: 0.93, color: 0xb4b4b4 }), 0.4); break;
    case "pave": m = w(pbr("pave", [3.6, 3.6], { roughness: 0.88 }), 0.6); break;
    case "marking": m = w(plain(0xe8e4d8, 0.7)); break;
    // Street furniture.
    case "galv": m = w(plain(0x9a9ea2, 0.42, 0.7), 0.4); break;
    case "hydrant": m = w(plain(0xb02a1e, 0.45, 0.15), 0.4); break;
    case "panel": m = w(plain(0xf0f0ec, 0.5)); break;
    case "busflag": m = w(plain(0x1d6a3c, 0.4)); break;
    case "sig_red":
    case "sig_amber":
    case "sig_green":
    case "ped_red":
    case "ped_white": {
      const lens = new THREE.MeshStandardMaterial({ color: new THREE.Color(LENS[role]).multiplyScalar(0.18), roughness: 0.2, emissive: LENS[role], emissiveIntensity: 0 });
      signals.push({ m: lens, role, phase: variant || "a" });
      m = lens;
      break;
    }
    // Trees and shrubs.
    case "bark": m = w(pbr("bark", [1, 2], { roughness: 0.95, normal: 1.2 })); break;
    case "birch": m = w(new THREE.MeshStandardMaterial({ map: tex("birch_col", [1, 1]), roughness: 0.8 })); break;
    case "hedge": m = w(pbr("hedge", [1.5, 1.5], { roughness: 0.85, color: paint.wall < 0 ? 0xffffff : pick(FOLIAGE, paint.wall) })); break;
    case "leaf":
    case "smallleaf":
    case "needles":
    case "blossom":
    case "bloom":
    case "woods":
    case "firs":
      // paint.wall < 0: white, for instance colours to tint (the woods).
      m = foliage(role, role === "blossom" || role === "bloom" || paint.wall < 0 ? 0xffffff : pick(FOLIAGE, paint.wall), ao);
      break;
    // The office tower: tinted, coated glass with the floor behind it.
    case "officeglass": {
      const tint = pick(id === "o3" ? O3_GLASS : OFFICE_GLASS, paint.wall);
      // Tinted glass lets through about half the light, in its colour.
      const g = room("office", new THREE.Color(tint).lerp(new THREE.Color(0xffffff), 0.35).getHex());
      // A reflective coating: more of the sky, in the glass's colour.
      g.ior = 2.1;
      g.specularColor.setHex(tint).lerp(new THREE.Color(0xffffff), 0.35);
      m = g;
      break;
    }
    case "spandrel": {
      const tint = new THREE.Color(pick(OFFICE_GLASS, paint.wall));
      m = sheen({ color: tint.clone().multiplyScalar(0.07).getHex(), roughness: 0.05, ior: 2.1, specularColor: tint.lerp(new THREE.Color(0xffffff), 0.35) });
      break;
    }
    case "mullion": m = w(plain(pick(id === "o3" ? O3_METALS : MULLIONS, paint.accent), 0.35, 0.6), 0.3); break;
    // O3's board-marked concrete: streaked by the rain, as concrete is.
    case "boardform": m = w(pbr("boardform", [2.4, 2.4], { roughness: 0.92, normal: 0.9, color: pick(CONCRETES, paint.wall + paint.roof) }), 1.3); break;
    case "blades": m = w(pbr("blades", [1, 1], { roughness: 0.45, metalness: 0.5, color: new THREE.Color(pick(MULLIONS, paint.accent)).lerp(new THREE.Color(0xffffff), 0.3).getHex() }), 0.8); break;
    case "towername": {
      const t = towerNames.texture(cell);
      m = new THREE.MeshStandardMaterial({ map: t, alphaTest: 0.5, roughness: 0.3, metalness: 0.7, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      if (damage < 2) m.userData.night = 0.35;
      break;
    }
    // The art deco tower.
    case "cladstone":
    case "floodstone": {
      const stone = pbr("cladstone", [2.4, 1.2], { roughness: 0.82, normal: 0.8, color: pick(LIMESTONES, paint.wall) });
      if (role === "floodstone") {
        // The crown, floodlit from the terraces at night.
        stone.emissive.setHex(0xffd8a8);
        stone.emissiveMap = tex("cladstone_col", [2.4, 1.2]);
        stone.emissiveIntensity = 0;
        if (damage < 2) stone.userData.night = 0.55;
      }
      m = w(stone, 1.8);
      break;
    }
    case "deco": m = w(pbr("chevron", [1, 1], { roughness: 0.5, metalness: 0.35, normal: 1.2, color: pick(DECO_METALS, paint.accent) }), 1.2); break;
    case "bronze": m = w(plain(pick(id === "a6" ? ANODISED : DECO_METALS, paint.accent), 0.4, 0.55), 0.8); break;
    case "jet": {
      // Polished black granite: it shows the sky.
      const jet = new THREE.MeshStandardMaterial({ map: tex("granite_col", [1, 1]), color: 0x3a3a3c, roughness: 0.14 });
      if (skyEnv) jet.envMap = skyEnv;
      glassMats.add(jet);
      m = w(jet, 0.6);
      break;
    }
    case "deconame": {
      const t = decoNames.texture(cell);
      m = new THREE.MeshStandardMaterial({ map: t, alphaTest: 0.5, roughness: 0.3, metalness: 0.8, emissive: 0xffe0a0, emissiveMap: t, emissiveIntensity: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      if (damage < 2) m.userData.night = 0.3;
      break;
    }
    case "crownglass":
      // The crown's tall windows: dark glass by day, lit lanterns at night.
      m = sheen({ color: 0x1a2026, roughness: 0.1, emissive: 0xffd49a, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 1.6;
      break;
    // O2's crown ring: pale metal by day, a lit band at night.
    case "halo":
      m = plain(0xdfe4e8, 0.35, 0.3, { emissive: 0xd8eaff, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 1.4;
      break;
    case "beacon":
      m = plain(0x8a1010, 0.3, 0, { emissive: 0xff1a10, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 4;
      break;
    case "glass": m = room(id === "e1" || id === "h1" || id === "h2" || id === "e2" || id === "o4" ? "office" : "home"); break;
    case "shopglass": m = room("shop"); break;
    case "doorglass": m = room(id === "o1" || id === "o2" || id === "o3" || id === "o4" || id === "o5" || id === "l2" ? "atrium" : "lobby"); break;
    case "decoglass": m = room("office"); break;
    case "dinerglass": m = room("diner"); break;
    case "worksglass": m = room("works"); break;
    case "cafeglass": m = room("cafe"); break;
    // Civic props (civic.py): water tower, crane, scaffold, rubble, parks.
    // Years of sun and rain: a dulled silver-grey tank, its band faded and
    // streaked, and crane yellow gone ochre (clean paint read as a toy).
    case "tankpaint": m = w(pbr("paintsteel", [3, 3], { rough: true, metalness: 0.15, color: 0xc4c6c0 }), 1.6); break;
    case "tankband": m = w(pbr("paintsteel", [3, 3], { rough: true, metalness: 0.1, color: 0x5c7286 }), 1.6); break;
    // Larger tile on the crane: its struts are narrow, and the streaks read as grain up close.
    case "crane": m = w(pbr("paintsteel", [7, 7], { rough: true, metalness: 0.2, color: 0xeab838, normal: 0.4 }), 0.8); break;
    case "debris": m = w(pbr("stone", [1.4, 1.4], { roughness: 0.97, color: 0x8e8a84 }), 2.2); break;
    // The bandstand's columns, brackets and railing: cast iron in old green paint.
    case "castiron": m = w(pbr("paintsteel", [1.5, 1.5], { rough: true, metalness: 0.2, color: 0x3a4c40 }), 1.4); break;
    case "zinc": m = w(pbr("zinc", [2, 2], { roughness: 0.5, metalness: 0.4, color: 0xa4a8aa }), 1); break;
    // Falling water: white where it breaks up, mostly see-through.
    case "spray": m = spray(); break;
    // City hall's clock dials (l5_cityhall.py): white enamel, lit from behind at night.
    case "clock":
      m = plain(0xf2efe6, 0.35, 0, { emissive: 0xfff0c8, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 1.2;
      break;
    // The monument (l7_monument.py): statuary bronze gone brown-green, and
    // the gilt urn and flame, floodlit at night.
    case "statuary": m = w(plain(0x6a5e44, 0.55, 0.7), 1.2); break;
    case "gilt":
      m = plain(0xf0c060, 0.34, 1, { emissive: 0xffc870, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 0.5;
      break;
    // The cathedral (l10_cathedral.py): coursed limestone, the same stone cut
    // smooth for tracery and figures, spires floodlit at night, lead roofs,
    // oak louvres; stained glass, dark by day, lit from inside at night.
    case "minster": m = w(pbr("minster", [3, 2.56], { roughness: 0.86 }), 1.1); break;
    case "carved": m = w(pbr("render", [3, 3], { roughness: 0.85, normal: 0.7, color: CARVED }), 1.1); break;
    case "spirestone":
      m = pbr("render", [3, 3], { roughness: 0.85, normal: 0.7, color: CARVED, emissive: 0xffc890, emissiveMap: tex("render_col", [3, 3]), emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 0.16;
      m = w(m as THREE.MeshStandardMaterial, 1.1);
      break;
    case "leadroof": m = w(pbr("zincseam", [1.3, 1.3], { roughness: 0.6, metalness: 0.35, color: 0x9ea6ac }), 1); break;
    case "churchoak": m = w(pbr("wood", [1.2, 1.2], { roughness: 0.75, color: 0xc08a58 }), 0.6); break;
    case "louvreoak": m = w(plain(0x5a4a3c, 0.85), 0.8); break;
    case "stained":
    case "rose": {
      const t = tex(`${role}_col`);
      m = sheen({ map: t, color: 0x6a6a70, roughness: 0.38, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 1.5;
      break;
    }
    // The police station (e2_police.py): the blue lamp, lit at night; the flag.
    case "bluelamp":
      m = plain(0x1d3f8a, 0.2, 0, { emissive: 0x3a6cff, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 3;
      break;
    case "flag": m = w(plain(0x24406e, 0.85), 0.3); break;
    // The hospital (h2_hospital.py): white precast, blue-grey panels, red for
    // casualty, the helideck and its lights, the blue H sign lit at night.
    case "precast": m = w(pbr("render", [3, 3], { roughness: 0.88, normal: 0.8, color: 0xeeebe4 }), 0.9); break;
    case "hosppanel": m = w(plain(0x5d7d96, 0.45), 0.5); break;
    case "redpanel": m = w(plain(0xb0201c, 0.4), 0.4); break;
    case "hospname": m = w(plain(0x1e3c6e, 0.4, 0.3), 0.3); break;
    case "helideck": m = w(plain(0x3e4642, 0.85, 0.2), 1); break;
    case "windsock": m = w(plain(0xe8701e, 0.8), 0.3); break;
    case "stairglass": m = room("lobby"); break;
    case "helilight":
      m = plain(0x2a8a3a, 0.3, 0, { emissive: 0x40ff60, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 1.2;
      break;
    case "hospsign":
      m = plain(0x1d4f9a, 0.3, 0, { emissive: 0x2a6aff, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 1.5;
      break;
    // The library's banners (e3_library.py): deep red cloth.
    case "banner": m = w(plain(0x8a1f26, 0.9), 0.4); break;
    // The museum's second banner colour (l8_museum.py): deep blue cloth.
    case "banner2": m = w(plain(0x1f3566, 0.9), 0.4); break;
    // The clinic (h1_clinic.py): sea-green spandrels, frosted glass, the green cross lit at night.
    case "clinicpanel": m = w(plain(0x5f9c94, 0.5), 0.6); break;
    case "frosted": m = w(plain(0xdfe6e8, 0.3, 0.05), 0.2); break;
    case "clinicname": m = w(plain(0x2c3e50, 0.4, 0.3), 0.3); break;
    case "cross":
      m = plain(0x1c9a4a, 0.3, 0, { emissive: 0x2aff6a, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 3;
      break;
    // The school's cupola (e1_school.py): white louvres.
    case "cupola": m = w(pbr("louvre", [1, 1], { roughness: 0.6, color: 0xeeebe2 }), 0.8); break;
    // The fire station (f1_fire.py): engine-house red, gilt letters, red lamps lit at night.
    case "firedoor": m = w(plain(0x9c1c16, 0.42), 1.2); break;
    case "fireletter": m = w(plain(0xd8b45a, 0.3, 0.8), 0.4); break;
    case "redlamp":
      m = plain(0xa01810, 0.25, 0, { emissive: 0xff2a14, emissiveIntensity: 0 });
      if (damage < 2) m.userData.night = 3;
      break;
    // The substation (p1_substation.py): a transformer in dark green-grey
    // paint gone chalky, brown-glazed porcelain, bare aluminium line,
    // creosoted poles, louvred steel doors in green, enamel signs.
    case "trafo": m = w(pbr("paintsteel", [2, 2], { rough: true, metalness: 0.2, color: 0x6c7a6c }), 1.2); break;
    case "porcelain": m = w(plain(0x5a2e1c, 0.22, 0.05), 0.3); break;
    case "line": m = w(plain(0x8c9094, 0.4, 0.8)); break;
    case "pole": m = w(pbr("wood", [1.2, 1.2], { roughness: 0.9, color: 0x5a4636 }), 1); break;
    case "subdoor": m = w(pbr("louvre", [1, 1], { roughness: 0.6, color: 0x4e6a52 }), 1.2); break;
    case "subframe": m = w(plain(0x41584a, 0.55, 0.3), 1); break;
    case "danger": m = w(plain(0xe6c22a, 0.45), 0.5); break;
    case "plate": m = w(plain(0x2c4a7a, 0.4, 0.2), 0.3); break;
    case "rubble": m = w(pbr("rubble", [3, 3], { roughness: 0.97 }), 0.6); break;
    case "char": m = w(plain(0x1d1a18, 0.95), 0.4); break;
    // Scaffold boards: pale, sun-greyed softwood (the plank texture would cut
    // each narrow board into blocks).
    case "scaffboard": m = w(plain(0xa89878, 0.88), 2); break;
    case "net": m = new THREE.MeshStandardMaterial({ map: tex("net_col", [1, 1]), alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.8 }); break;
    case "water": m = sheen({ color: 0x4f7d93, roughness: 0.1, metalness: 0.2 }); break;
    case "skin": case "shirt": case "pants": case "hair": m = w(plain(0xffffff, 0.8)); break;
    default: m = plain(0xff00ff);
  }
  if (damage && !role.endsWith("glass")) (m as THREE.MeshStandardMaterial).color.multiplyScalar(shade);
  m.userData.real = true;
  cache.set(key, m);
  return m;
}
