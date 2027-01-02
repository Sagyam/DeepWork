// What's on at the picture house (S10, blender/real/s10_cinema.py): the bills
// painted on canvas for its marquee and poster cases. The films are made up.

interface Film {
  title: string;
  line: string;
  /** Sky at the top and the horizon, the ground, the figure, the lettering. */
  ink: [string, string, string, string, string];
  art: (g: CanvasRenderingContext2D, ink: Film["ink"]) => void;
}

/** One poster, in pixels. */
const PW = 320;
const PH = 474;

const disc = (g: CanvasRenderingContext2D, x: number, y: number, r: number) => {
  g.beginPath();
  g.arc(x, y, r, 0, Math.PI * 2);
  g.fill();
};
const poly = (g: CanvasRenderingContext2D, ...pts: [number, number][]) => {
  g.beginPath();
  for (const [x, y] of pts) g.lineTo(x, y);
  g.fill();
};

export const FILMS: Film[] = [
  {
    title: "TEN MILES OF FOG",
    line: "the light went out at midnight",
    ink: ["#16323c", "#7fa39a", "#0d1d24", "#e9dcb8", "#f0c84a"],
    art(g, [, , ground, pale, gold]) {
      // A lighthouse on its rock, two beams, bands of fog.
      g.globalAlpha = 0.5;
      g.fillStyle = gold;
      poly(g, [206, 150], [0, 70], [0, 190]);
      poly(g, [206, 150], [PW, 110], [PW, 170]);
      g.globalAlpha = 1;
      g.fillStyle = pale;
      poly(g, [190, 168], [222, 168], [234, 330], [178, 330]);
      g.fillStyle = "#a8362a";
      poly(g, [187, 205], [225, 205], [228, 245], [184, 245]);
      poly(g, [181, 288], [231, 288], [234, 330], [178, 330]);
      g.fillStyle = ground;
      g.fillRect(184, 160, 44, 9);
      poly(g, [188, 134], [206, 112], [224, 134]);
      g.fillStyle = gold;
      g.fillRect(192, 134, 28, 27);
      g.fillStyle = ground;
      poly(g, [90, 350], [150, 322], [260, 318], [PW, 346], [PW, 380], [60, 380]);
      g.fillStyle = pale;
      for (const [y, a, h] of [[262, 0.22, 16], [300, 0.34, 22], [336, 0.5, 26]]) {
        g.globalAlpha = a;
        g.fillRect(0, y, PW, h);
      }
      g.globalAlpha = 1;
    },
  },
  {
    title: "THE NIGHT TRAM",
    line: "last stop, Harbour Street",
    ink: ["#1a1838", "#c2527a", "#120f26", "#f2e6cc", "#ffd75e"],
    art(g, [, , ground, pale, gold]) {
      // A tram coming out of the city under a big moon.
      g.fillStyle = pale;
      disc(g, 98, 120, 58);
      g.fillStyle = ground;
      for (const [x, w, h] of [[0, 46, 150], [40, 40, 210], [84, 30, 130], [206, 34, 180], [236, 50, 240], [282, 40, 160]]) g.fillRect(x, 340 - h, w, h);
      g.fillStyle = gold;
      for (let i = 0; i < 22; i++) g.fillRect(6 + ((i * 53) % 90) + (i % 2 ? 204 : 0), 170 + ((i * 37) % 150), 6, 9);
      g.fillStyle = "#b8322c";
      g.fillRect(112, 196, 100, 150);
      g.fillStyle = pale;
      g.fillRect(112, 258, 100, 14);
      g.fillStyle = gold;
      g.fillRect(122, 210, 80, 44);
      g.fillStyle = ground;
      g.fillRect(146, 210, 4, 44);
      g.fillRect(174, 210, 4, 44);
      g.fillRect(104, 346, 116, 12);
      g.fillStyle = "#fff6d8";
      disc(g, 162, 306, 15);
      g.globalAlpha = 0.28;
      poly(g, [150, 306], [174, 306], [290, 384], [34, 384]);
      g.globalAlpha = 1;
    },
  },
  {
    title: "MR. PEMBERTON'S COMET",
    line: "he saw it first. nobody believed him",
    ink: ["#0f2a5a", "#f0a24a", "#1c2f2a", "#fff4d6", "#fff4d6"],
    art(g, [, , ground, pale]) {
      // A comet over the hills, a small man with a big telescope.
      g.fillStyle = pale;
      for (let i = 0; i < 34; i++) disc(g, (i * 97) % PW, (i * 61) % 230, 1 + (i % 3) * 0.7);
      for (const [a, w] of [[0.22, 74], [0.4, 46], [0.8, 20]]) {
        g.globalAlpha = a;
        poly(g, [232, 196], [0 - w * 0.2, 20 + w], [w, 20 - w * 0.4]);
      }
      g.globalAlpha = 1;
      disc(g, 232, 196, 20);
      g.fillStyle = "#3e6a4e";
      g.beginPath();
      g.ellipse(70, 400, 200, 92, 0, 0, Math.PI * 2);
      g.fill();
      g.fillStyle = ground;
      g.beginPath();
      g.ellipse(260, 410, 210, 84, 0, 0, Math.PI * 2);
      g.fill();
      disc(g, 88, 276, 8);
      g.fillRect(81, 262, 14, 7);
      g.fillRect(76, 269, 24, 3);
      poly(g, [80, 284], [96, 284], [100, 326], [76, 326]);
      g.lineWidth = 9;
      g.strokeStyle = ground;
      g.beginPath();
      g.moveTo(98, 288);
      g.lineTo(138, 258);
      g.stroke();
      g.lineWidth = 3;
      for (const x of [106, 130]) {
        g.beginPath();
        g.moveTo(118, 274);
        g.lineTo(x, 330);
        g.stroke();
      }
    },
  },
  {
    title: "ORCHARDS IN WINTER",
    line: "a love story, in Colour",
    ink: ["#f2ddc0", "#e8a07a", "#f6efe4", "#2a1c1e", "#8e1f24"],
    art(g, [, , ground, dark, red]) {
      // A bare tree across a low red sun, snow to the horizon.
      g.fillStyle = red;
      disc(g, 176, 214, 84);
      g.fillStyle = ground;
      g.beginPath();
      g.ellipse(150, 420, 280, 100, 0, 0, Math.PI * 2);
      g.fill();
      g.strokeStyle = dark;
      g.lineCap = "round";
      const limb = (x: number, y: number, a: number, l: number, w: number) => {
        const [x1, y1] = [x + Math.cos(a) * l, y + Math.sin(a) * l];
        g.lineWidth = w;
        g.beginPath();
        g.moveTo(x, y);
        g.lineTo(x1, y1);
        g.stroke();
        if (w < 1.6) return;
        limb(x1, y1, a - 0.42 - (w % 1) * 0.3, l * 0.76, w * 0.64);
        limb(x1, y1, a + 0.36 + (w % 0.7) * 0.4, l * 0.72, w * 0.62);
      };
      limb(128, 348, -Math.PI / 2 + 0.08, 70, 13);
      g.fillStyle = dark;
      poly(g, [226, 346], [230, 318], [238, 318], [244, 346]);
      disc(g, 234, 312, 6);
      g.fillStyle = red;
      poly(g, [246, 348], [250, 320], [258, 320], [266, 348]);
      disc(g, 254, 314, 6);
    },
  },
];

const canvases = new Map<string, HTMLCanvasElement>();

function canvas(key: string, w: number, h: number, draw: (g: CanvasRenderingContext2D) => void): HTMLCanvasElement {
  let c = canvases.get(key);
  if (!c) {
    canvases.set(key, (c = document.createElement("canvas")));
    c.width = w;
    c.height = h;
    draw(c.getContext("2d")!);
  }
  return c;
}

/** The posters side by side, one column a film. */
export const posters = () =>
  canvas("posters", PW * FILMS.length, PH, (g) => {
    FILMS.forEach((f, i) => {
      g.save();
      g.translate(i * PW, 0);
      g.beginPath();
      g.rect(0, 0, PW, PH);
      g.clip();
      const sky = g.createLinearGradient(0, 0, 0, 350);
      sky.addColorStop(0, f.ink[0]);
      sky.addColorStop(1, f.ink[1]);
      g.fillStyle = sky;
      g.fillRect(0, 0, PW, PH);
      f.art(g, f.ink);
      // The title block.
      const dark = i === 3 ? "#f6efe4" : f.ink[2];
      g.fillStyle = dark;
      g.fillRect(0, 372, PW, PH - 372);
      g.textAlign = "center";
      g.textBaseline = "middle";
      g.fillStyle = f.ink[4];
      g.font = "900 62px Impact, 'Arial Narrow', 'Oswald', sans-serif";
      g.fillText(f.title, PW / 2, 412, PW - 28);
      g.fillStyle = i === 3 ? f.ink[3] : "#f2ead6";
      g.font = "italic 19px Georgia, 'DejaVu Serif', serif";
      g.fillText(f.line, PW / 2, 452, PW - 30);
      g.strokeStyle = "#f2ead6";
      g.lineWidth = 10;
      g.strokeRect(5, 5, PW - 10, PH - 10);
      g.restore();
    });
  });

/** Black letters hung on a white lightbox between their rails. */
function board(g: CanvasRenderingContext2D, y: number, w: number, h: number, rows: [string, string][]) {
  g.fillStyle = "#fbf6e6";
  g.fillRect(0, y, w, h);
  const step = h / rows.length;
  g.textAlign = "center";
  g.textBaseline = "middle";
  rows.forEach(([text, ink], i) => {
    const mid = y + (i + 0.5) * step;
    g.fillStyle = "rgba(60,54,40,0.35)";
    g.fillRect(0, mid + step * 0.42, w, 3);
    g.fillStyle = ink;
    g.font = `900 ${Math.round(step * 0.8)}px Impact, 'Arial Narrow', 'Oswald', sans-serif`;
    g.fillText(text.split("").join("\u200a"), w / 2, mid + step * 0.02, w - 70);
  });
}

/** The marquee's sloping ends: 1024 x 312 a film, one under the other. */
export const bills = () =>
  canvas("bills", 1024, 312 * FILMS.length, (g) => FILMS.forEach((f, i) => board(g, i * 312, 1024, 312, [["NOW SHOWING", "#a81e1a"], [f.title, "#17150f"], ["DAILY 2.30 · 6 · 8.45", "#17150f"]])));

/** The line under the house's name on the marquee's front: 2048 x 128 a film. */
export const programmes = () => canvas("programmes", 2048, 128 * FILMS.length, (g) => FILMS.forEach((f, i) => board(g, i * 128, 2048, 128, [[`${f.title}  ·  TONIGHT AT 8.45`, "#17150f"]])));
