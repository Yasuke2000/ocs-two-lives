// The ray loop of render3d.py: node render3d.mjs <job.json>. Reads the raw volume (uint16 [y][z][x]) and the colour and
// solid tables of the job, writes raw RGB. One ray per pixel (3-D DDA), one shadow ray, corner darkening, haze.
import fs from "node:fs";
const J = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const [NY, NZ, NX] = J.shape, buf = fs.readFileSync(J.volume);
const V = new Uint16Array(buf.buffer, buf.byteOffset, buf.length / 2);
const solidId = Uint8Array.from(J.solid), col = J.colours;
const S = new Uint8Array(V.length);
for (let i = 0; i < V.length; i++) S[i] = solidId[V[i]];
const at = (x, y, z) => (x < 0 || y < 0 || z < 0 || x >= NX || y >= NY || z >= NZ ? 0 : S[(y * NZ + z) * NX + x]);
const N = [NX, NY, NZ];
const hit = { t: 0, ax: 0, c: [0, 0, 0] };
function march(o, d, tmax) {
  let t0 = 0, t1 = tmax, ax = 1;
  for (let k = 0; k < 3; k++) {
    const v = Math.abs(d[k]) < 1e-9 ? 1e-9 : d[k];
    let a = -o[k] / v, b = (N[k] - o[k]) / v;
    if (a > b) [a, b] = [b, a];
    if (a > t0) { t0 = a; ax = k; }
    if (b < t1) t1 = b;
  }
  if (t0 >= t1) return false;
  const c = [0, 0, 0], st = [0, 0, 0], tn = [0, 0, 0], dt = [0, 0, 0];
  for (let k = 0; k < 3; k++) {
    const v = Math.abs(d[k]) < 1e-9 ? 1e-9 : d[k];
    c[k] = Math.min(N[k] - 1, Math.max(0, Math.floor(o[k] + d[k] * (t0 + 1e-4))));
    st[k] = v > 0 ? 1 : -1;
    tn[k] = (c[k] + (v > 0 ? 1 : 0) - o[k]) / v;
    dt[k] = Math.abs(1 / v);
  }
  let t = t0, i = (c[1] * NZ + c[2]) * NX + c[0];
  const di = [st[0], st[1] * NZ * NX, st[2] * NX];
  for (;;) {
    if (S[i]) { hit.t = t; hit.ax = ax; hit.c[0] = c[0]; hit.c[1] = c[1]; hit.c[2] = c[2]; return true; }
    ax = tn[0] < tn[1] ? (tn[0] < tn[2] ? 0 : 2) : tn[1] < tn[2] ? 1 : 2;
    t = tn[ax];
    if (t >= t1) return false;
    c[ax] += st[ax];
    if (c[ax] < 0 || c[ax] >= N[ax]) return false;
    tn[ax] += dt[ax];
    i += di[ax];
  }
}
const { eye, f, r, u, w, h, tanHalf, ortho, sun, haze, ss } = J;
const out = Buffer.alloc(w * h * 3);
for (let py = 0; py < h; py++) for (let px = 0; px < w; px++) {
  let R = 0, G = 0, B = 0;
  for (let sy = 0; sy < ss; sy++) for (let sx = 0; sx < ss; sx++) {
    const a = ((px + (sx + 0.5) / ss) / w) * 2 - 1, b = ((1 - ((py + (sy + 0.5) / ss) / h) * 2) * h) / w;
    let o, d;
    if (ortho) {
      o = [0, 1, 2].map((k) => eye[k] + ((a * r[k] + b * u[k]) * ortho) / 2); d = f;
    } else {
      o = eye; d = [0, 1, 2].map((k) => f[k] + (a * r[k] + b * u[k]) * tanHalf);
      const l = Math.hypot(...d); d = d.map((v) => v / l);
    }
    const sk = 1 - 0.25 * Math.min(1, Math.max(0, b));
    let c0 = 168 * sk + 12, c1 = 196 * sk + 12, c2 = 226 * sk + 12;
    if (march(o, d, 6000)) {
      const { t, ax } = hit, [cx, cy, cz] = hit.c, sg = d[ax] > 0 ? -1 : 1, n = [0, 0, 0];
      n[ax] = sg;
      const id = V[(cy * NZ + cz) * NX + cx], lam = Math.max(0, n[ax] * sun[ax]);
      let direct = 0;
      if (lam > 0) {
        const p = [0, 1, 2].map((k) => o[k] + d[k] * t + n[k] * 0.02);
        if (!march(p, sun, 500)) direct = lam;
      }
      let occ = 0;
      const qx = cx + n[0], qy = cy + n[1], qz = cz + n[2];
      for (let y = -1; y < 2; y++) for (let z = -1; z < 2; z++) for (let x = -1; x < 2; x++) occ += at(qx + x, qy + y, qz + z);
      const ao = 1 - 0.55 * Math.min(1, Math.max(0, (occ - 9) / 12));
      const k = ((cx * 73856093) ^ (cy * 19349663) ^ (cz * 83492791)) & 255, v = 0.95 + (0.1 * k) / 255;
      const amb = (0.5 + 0.18 * n[1] + 0.05 * Math.abs(n[2])) * ao, di = 0.75 * direct;
      const fog = ortho ? 0 : 1 - Math.exp(-Math.pow(t / haze, 1.5)), cc = col[id];
      c0 = cc[0] * v * (amb + di) * (1 - fog) + 176 * fog;
      c1 = cc[1] * v * (amb + di * 0.96) * (1 - fog) + 200 * fog;
      c2 = cc[2] * v * (amb + di * 0.86) * (1 - fog) + 226 * fog;
    }
    R += c0; G += c1; B += c2;
  }
  const i = (py * w + px) * 3, q = ss * ss;
  out[i] = Math.min(255, R / q); out[i + 1] = Math.min(255, G / q); out[i + 2] = Math.min(255, B / q);
}
fs.writeFileSync(J.out, out);
