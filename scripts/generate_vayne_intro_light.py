import xml.etree.ElementTree as ET
import re
import json
import numpy as np

def parse_svg_path(d_str):
    tokens = re.findall(r'([A-Za-z]|[-+]?[0-9]*\.?[0-9]+)', d_str)
    i = 0
    cmd = ''
    curves = []
    curr = np.array([0.0, 0.0])
    start = np.array([0.0, 0.0])
    while i < len(tokens):
        t = tokens[i]
        if t.isalpha():
            cmd = t
            i += 1
        if cmd == 'M':
            curr = np.array([float(tokens[i]), float(tokens[i+1])])
            start = curr.copy()
            i += 2
        elif cmd == 'C':
            p1 = np.array([float(tokens[i]), float(tokens[i+1])])
            p2 = np.array([float(tokens[i+2]), float(tokens[i+3])])
            p3 = np.array([float(tokens[i+4]), float(tokens[i+5])])
            curves.append((curr.copy(), p1, p2, p3))
            curr = p3.copy()
            i += 6
        elif cmd == 'Z':
            curves.append((curr.copy(), curr.copy(), start.copy(), start.copy()))
            curr = start.copy()
        else:
            i += 1
    return curves

def resample_equidistant(curves, step_size=2.0):
    dense_pts = []
    for p0, p1, p2, p3 in curves:
        ts = np.linspace(0, 1, 50, endpoint=False)
        for t in ts:
            pt = (1-t)**3 * p0 + 3*(1-t)**2*t * p1 + 3*(1-t)*t**2 * p2 + t**3 * p3
            dense_pts.append(pt)
    dense_pts.append(curves[0][0])
    dense_pts = np.array(dense_pts)
    
    diffs = np.diff(dense_pts, axis=0)
    seg_lens = np.hypot(diffs[:, 0], diffs[:, 1])
    cum_lens = np.insert(np.cumsum(seg_lens), 0, 0)
    total_len = cum_lens[-1]
    
    num_pts = int(np.round(total_len / step_size))
    target_dists = np.linspace(0, total_len, num_pts, endpoint=True)
    
    resampled = []
    for td in target_dists:
        idx = np.searchsorted(cum_lens, td)
        if idx == 0:
            resampled.append(dense_pts[0])
        elif idx >= len(cum_lens):
            resampled.append(dense_pts[-1])
        else:
            f = (td - cum_lens[idx-1]) / (cum_lens[idx] - cum_lens[idx-1] + 1e-12)
            pt = dense_pts[idx-1] + f * (dense_pts[idx] - dense_pts[idx-1])
            resampled.append(pt)
    return np.array(resampled)

def make_track(pts, center=np.array([256.0, 256.0])):
    dists = np.hypot(pts[:, 0] - center[0], pts[:, 1] - center[1])
    min_idx = np.argmin(dists)
    ordered_contour = np.concatenate([pts[min_idx:], pts[:min_idx], [pts[min_idx]]], axis=0)
    full_track = np.concatenate([[center], ordered_contour], axis=0)
    return full_track

tree = ET.parse('src/assets/brand/vayne-logo.svg')
pill_el = tree.getroot().find('.//*[@id="vayne-left-pill"]')
wedge_el = tree.getroot().find('.//*[@id="vayne-right-wedge"]')

pill_path = pill_el.attrib.get('d')
wedge_path = wedge_el.attrib.get('d')

pill_curves = parse_svg_path(pill_path)
wedge_curves = parse_svg_path(wedge_path)

# Resample smoothly with step size ~2.5
pill_pts = resample_equidistant(pill_curves, 2.5)
wedge_pts = resample_equidistant(wedge_curves, 2.5)

p_tr = make_track(pill_pts)
w_tr = make_track(wedge_pts)

def to_flat(track):
    return [round(float(x), 1) for pt in track for x in pt]

p_flat = to_flat(p_tr)
w_flat = to_flat(w_tr)

def get_track_stats(flat):
    xy = flat
    c = [0.0]
    for i in range(1, len(xy) // 2):
        d = np.hypot(xy[2*i] - xy[2*i-2], xy[2*i+1] - xy[2*i-1])
        c.append(c[-1] + d)
    return round(c[1]), round(c[-1])

l0_pill, len_pill = get_track_stats(p_flat)
l0_wedge, len_wedge = get_track_stats(w_flat)

print(f"Pill track: l0={l0_pill}, len={len_pill}")
print(f"Wedge track: l0={l0_wedge}, len={len_wedge}")

mark_obj = {
    "cen": [256.0, 256.0],
    "mh": 310.0,
    "px": 1.1,
    "z": 1.6,
    "cssPerUnit": 0.1875,
    "pieces": [pill_path, wedge_path],
    "tracks": [p_flat, w_flat]
}

mark_json = json.dumps(mark_obj, separators=(',', ':'))

js_content = f'''/*
 * VAYNE launch intro: the mark drawn in light on index.html's .intro-light canvas, in a worker so the app
 * starting up on the page's main thread can't stall it (public/intro.js starts it).
 * Two comets trace the VAYNE left pill and upper-right wedge from the center outward, leaving a glowing lit rim;
 * light floods both pieces with a brilliant flash and ring, then holds the finished pure white VAYNE mark.
 */
"use strict";

const MARK = {mark_json};

const T0 = 0.15; // the mark's clock starts 0.15s into the intro
const END = 2.0; // the light is out (the flash's end); the finished mark holds from here

const prog = (t, a, b) => Math.min(1, Math.max(0, (t - a) / (b - a)));
const easeOut = (t) => 1 - (1 - t) ** 3;
const easeInOut = (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);
const easeOutBack = (t, c = 1.70158) => 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2;

/** trace_state: the heads' progress, the flood, the mark's scale (a slow push, then the kick), the rim's
 *  fade, the spark's size, the ring's progress (null before the kick) and the flash, at t on the mark's clock. */
function state(t) {{
  const u = t - 1.18;
  const kick = u > 0 ? 1 + 0.045 * (1 - Math.exp(-u / 0.03)) * Math.exp(-u / 0.2) : 1;
  return {{
    p: easeInOut(prog(t, 0.08, 1.05)),
    fill: easeOut(prog(t, 1.0, 1.26)),
    scale: kick * (0.94 + 0.06 * easeOut(prog(t, 0, 1.2))),
    fade: 1 - easeOut(prog(t, 1.25, 1.8)),
    spark: easeOutBack(prog(t, 0, 0.1)) * (1 + 1.6 * Math.exp(-Math.max(t - 0.06, 0) / 0.09)),
    ring: u > 0 ? easeOut(prog(t, 1.18, 1.85)) : null,
    flash: 0.9 * easeOut(prog(t, 1.0, 1.2)) * (1 - easeOut(prog(t, 1.2, 2.0))),
  }};
}}

// Each track with its running length; l0 is where its piece's outline begins.
const TRACKS = MARK.tracks.map((xy) => {{
  const c = new Float64Array(xy.length / 2);
  for (let i = 1; i < c.length; i++) c[i] = c[i - 1] + Math.hypot(xy[2 * i] - xy[2 * i - 2], xy[2 * i + 1] - xy[2 * i - 1]);
  return {{ xy, c, l0: c[1], length: c[c.length - 1] }};
}});

/** The point at length s along a track. */
function at(tr, s) {{
  const {{ xy, c }} = tr;
  let lo = 0, hi = c.length - 1;
  if (s <= 0) return [xy[0], xy[1]];
  if (s >= c[hi]) return [xy[2 * hi], xy[2 * hi + 1]];
  while (hi - lo > 1) {{
    const mid = (lo + hi) >> 1;
    if (c[mid] <= s) lo = mid;
    else hi = mid;
  }}
  const f = (s - c[lo]) / (c[hi] - c[lo]);
  return [xy[2 * lo] + f * (xy[2 * hi] - xy[2 * lo]), xy[2 * lo + 1] + f * (xy[2 * hi + 1] - xy[2 * lo + 1])];
}}

/** The stretch of a track between lengths a and b. */
function stretch(tr, a, b) {{
  const path = new Path2D();
  path.moveTo(...at(tr, a));
  for (let i = 0; i < tr.c.length; i++) if (tr.c[i] > a && tr.c[i] < b) path.lineTo(tr.xy[2 * i], tr.xy[2 * i + 1]);
  path.lineTo(...at(tr, b));
  return path;
}}

let PIECES = null;
let ctx = null, light = null, lctx = null, base = 1, start = 0, first = true;

/** The pieces as far as the light has flooded them from their edges in */
function flood(c, fill) {{
  if (fill >= 1) return c.fill(PIECES);
  c.save();
  c.clip(PIECES);
  c.lineWidth = 2 * 60 * fill;
  c.lineJoin = "round";
  c.stroke(PIECES);
  c.restore();
}}

/** trace_layers at t */
function frame(t) {{
  const T = state(t);
  const k = base * T.scale;
  const px = MARK.px * MARK.z * base;
  const unit = px / k;
  const ox = ctx.canvas.width / 2 - MARK.cen[0] * k, oy = ctx.canvas.height / 2 - MARK.cen[1] * k;

  lctx.setTransform(1, 0, 0, 1, 0, 0);
  lctx.globalCompositeOperation = "source-over";
  lctx.globalAlpha = 1;
  lctx.clearRect(0, 0, light.width, light.height);
  lctx.setTransform(k, 0, 0, k, ox, oy);
  lctx.lineCap = lctx.lineJoin = "round";
  for (const tr of TRACKS) {{
    const s = T.p * tr.length, tail = 0.38 * tr.length;
    if (s > tr.l0 && T.fade > 0) {{
      lctx.globalAlpha = 0.7 * T.fade;
      lctx.lineWidth = 2 * unit;
      lctx.stroke(stretch(tr, tr.l0, s));
    }}
    if (T.p >= 1) continue;
    for (let j = 0; j < 16; j++) {{
      const a = s - (tail * (j + 1)) / 16, b = s - (tail * j) / 16;
      if (b <= 0) break;
      lctx.globalAlpha = (1 - j / 16) ** 1.5;
      lctx.lineWidth = (4.2 - (3 * j) / 16) * unit;
      lctx.stroke(stretch(tr, Math.max(a, 0), b));
    }}
    lctx.globalAlpha = 1;
    lctx.beginPath();
    lctx.arc(...at(tr, s), 5.5 * unit * T.spark, 0, 2 * Math.PI);
    lctx.fill();
  }}
  if (T.ring !== null) {{
    lctx.globalAlpha = 0.55 * (1 - T.ring);
    lctx.lineWidth = (5 - 4.4 * T.ring) * unit;
    lctx.beginPath();
    lctx.arc(MARK.cen[0], MARK.cen[1], (0.38 + 0.9 * T.ring) * MARK.mh, 0, 2 * Math.PI);
    lctx.stroke();
  }}
  lctx.globalCompositeOperation = "lighter";
  if (T.p < 1)
    for (const tr of TRACKS) {{
      lctx.globalAlpha = 0.22;
      lctx.beginPath();
      lctx.arc(...at(tr, T.p * tr.length), 16 * unit * T.spark, 0, 2 * Math.PI);
      lctx.fill();
    }}
  if (T.flash > 0 && T.fill > 0) {{
    lctx.globalAlpha = T.flash;
    flood(lctx, T.fill);
  }}

  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalCompositeOperation = "source-over";
  ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  ctx.globalCompositeOperation = "lighter";
  ctx.globalAlpha = 1;
  ctx.filter = "none";
  ctx.drawImage(light, 0, 0);
  for (const [sigma, weight] of [[2.5, 1.1], [10, 0.85], [36, 0.55]]) {{
    ctx.filter = `blur(${{sigma * px}}px)`;
    for (let w = weight; w > 0; w -= 1) {{
      ctx.globalAlpha = Math.min(w, 1);
      ctx.drawImage(light, 0, 0);
    }}
  }}
  ctx.filter = "none";
  ctx.globalCompositeOperation = "source-over";
  ctx.globalAlpha = 1;
  if (T.fill > 0) {{
    ctx.setTransform(k, 0, 0, k, ox, oy);
    flood(ctx, T.fill);
  }}
}}

/** The finished VAYNE mark, as the SVG one draws it. */
function finished() {{
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  ctx.setTransform(base, 0, 0, base, ctx.canvas.width / 2 - MARK.cen[0] * base, ctx.canvas.height / 2 - MARK.cen[1] * base);
  ctx.fill(PIECES);
}}

function tick(now) {{
  const t = (performance.timeOrigin + now - start) / 1000 - T0;
  if (t >= END) return finished();
  frame(Math.max(t, 0));
  if (first) {{
    first = false;
    postMessage("lit");
  }}
  requestAnimationFrame(tick);
}}

self.onmessage = ({{ data }}) => {{
  if (Number.isFinite(data.start)) start = data.start;
  if (!data.canvas) return;
  ctx = data.canvas.getContext("2d");
  ctx.fillStyle = ctx.strokeStyle = "#ffffff";
  light = new OffscreenCanvas(data.canvas.width, data.canvas.height);
  lctx = light.getContext("2d");
  lctx.fillStyle = lctx.strokeStyle = "#ffffff";
  PIECES = new Path2D(MARK.pieces.join(" "));
  base = MARK.cssPerUnit * data.ratio;
  requestAnimationFrame(tick);
}};

if (typeof module === "object") module.exports = {{ state, TRACKS, MARK, T0, END }};
'''

with open('public/intro-light.js', 'w', encoding='utf-8') as f:
    f.write(js_content)

print("Successfully generated public/intro-light.js for VAYNE!")
