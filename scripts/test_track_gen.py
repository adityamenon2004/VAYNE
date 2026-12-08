import xml.etree.ElementTree as ET
import re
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

def resample_equidistant(curves, step_size=2.5):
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
    
    # reorder contour starting from min_idx
    ordered_contour = np.concatenate([pts[min_idx:], pts[:min_idx], [pts[min_idx]]], axis=0)
    
    # Lead-in line from center to closest point
    # We interpolate a few points so the spark travels smoothly outward
    lead_in_d = dists[min_idx]
    num_lead = max(2, int(np.round(lead_in_d / 2.5)))
    lead_pts = np.array([center + (ordered_contour[0] - center) * (s / num_lead) for s in range(num_lead)])
    
    full_track = np.concatenate([lead_pts, ordered_contour], axis=0)
    return full_track

tree = ET.parse('src/assets/brand/vayne-logo.svg')
pill_path = tree.getroot().find('.//*[@id="vayne-left-pill"]').attrib.get('d')
wedge_path = tree.getroot().find('.//*[@id="vayne-right-wedge"]').attrib.get('d')

pill_curves = parse_svg_path(pill_path)
wedge_curves = parse_svg_path(wedge_path)

pill_pts = resample_equidistant(pill_curves, 2.5)
wedge_pts = resample_equidistant(wedge_curves, 2.5)

pill_track = make_track(pill_pts)
wedge_track = make_track(wedge_pts)

print(f"Pill track points: {len(pill_track)}, Wedge track points: {len(wedge_track)}")

# Format as flat float array
def to_flat(track):
    return [round(float(x), 1) for pt in track for x in pt]

pill_flat = to_flat(pill_track)
wedge_flat = to_flat(wedge_track)

# Calculate running lengths and l0
def track_info(flat):
    xy = flat
    c = [0.0]
    for i in range(1, len(xy) // 2):
        d = np.hypot(xy[2*i] - xy[2*i-2], xy[2*i+1] - xy[2*i-1])
        c.append(c[-1] + d)
    return c[1], c[-1]

l0_pill, len_pill = track_info(pill_flat)
l0_wedge, len_wedge = track_info(wedge_flat)

print(f"Pill: l0={l0_pill:.1f}, len={len_pill:.1f}")
print(f"Wedge: l0={l0_wedge:.1f}, len={len_wedge:.1f}")
