"""Generate packaging/vein.ico (16,32,48,64,128,256) matching blood-lang.org pixel-art droplet."""

import io
import math
import os
import struct
import zlib

OUT_ICO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "packaging", "vein.ico")
SIZES = [16, 32, 48, 64, 128, 256]

BAYER4 = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
]

PALETTE = [
    (0, 0, 0, 0),
    (66, 8, 19, 255),
    (145, 16, 38, 255),
    (220, 31, 58, 255),
    (255, 72, 98, 255),
    (255, 224, 230, 255),
]


def c01(x):
  return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def smin(a, b, k):
  h = c01(0.5 + 0.5 * (b - a) / k)
  return b * (1.0 - h) + a * h - k * h * (1.0 - h)


def len3(x, y, z):
  return math.sqrt(x * x + y * y + z * z)


def droplet_sdf(px, py, pz):
  d_bulb = len3(px * 0.86, py + 0.24, pz) - 0.56
  d_mid = len3(px * 0.90, py - 0.14, pz) - 0.36
  d_tip = len3(px * 0.95, py - 0.52, pz) - 0.18
  d_cap = len3(px, py - 0.76, pz) - 0.085
  return smin(smin(smin(d_bulb, d_mid, 0.28), d_tip, 0.25), d_cap, 0.15)


def render_grid(grid_n=24):
  """Render crisp retro Bayer-dithered crimson droplet onto logical grid."""
  grid = [[None for _ in range(grid_n)] for _ in range(grid_n)]
  inv = 2.0 / grid_n
  cam_z = 2.20
  l1 = (-0.38, 0.52, 0.76)
  l2 = (0.68, 0.22, -0.70)
  h1 = (-0.30, 0.44, 0.85)
  for gy in range(grid_n):
    ny = 1.0 - (gy + 0.5) * inv
    for gx in range(grid_n):
      nx = (gx + 0.5) * inv - 1.0
      bayer = (BAYER4[gy & 3][gx & 3] + 0.5) / 16.0
      rdx, rdy, rdz = nx * 1.02, ny * 1.02, -1.65
      rl = len3(rdx, rdy, rdz)
      rdx, rdy, rdz = rdx / rl, rdy / rl, rdz / rl
      hit = False
      depth = 0.85
      min_d = 10.0
      for _ in range(28):
        d = droplet_sdf(rdx * depth, rdy * depth, cam_z + rdz * depth)
        if d < min_d:
          min_d = d
        if d < 0.008:
          hit = True
          break
        depth += d
        if depth > 4.0:
          break
      if hit:
        hx, hy, hz = rdx * depth, rdy * depth, cam_z + rdz * depth
        eps = 0.02
        nx_s = droplet_sdf(hx + eps, hy, hz) - droplet_sdf(hx - eps, hy, hz)
        ny_s = droplet_sdf(hx, hy + eps, hz) - droplet_sdf(hx, hy - eps, hz)
        nz_s = droplet_sdf(hx, hy, hz + eps) - droplet_sdf(hx, hy, hz - eps)
        nl = len3(nx_s, ny_s, nz_s) or 1.0
        nx_s, ny_s, nz_s = nx_s / nl, ny_s / nl, nz_s / nl
        ndv = c01(-(nx_s * rdx + ny_s * rdy + nz_s * rdz))
        fresnel = ((1.0 - ndv) ** 2) * 0.35
        dot1 = nx_s * l1[0] + ny_s * l1[1] + nz_s * l1[2]
        ndl1 = c01(dot1)
        wrap = c01((dot1 + 0.35) / 1.35)
        sss = c01(-(nx_s * l2[0] + ny_s * l2[1] + nz_s * l2[2])) * 0.24
        ndh = c01(nx_s * h1[0] + ny_s * h1[1] + nz_s * h1[2])
        spec = (ndh**22) * 1.45
        lum = c01(0.12 + wrap * 0.38 + ndl1 * 0.22 + sss + fresnel + spec)
        if spec > 0.72:
          lvl = 5
        else:
          scaled = lum * 3.8 + (bayer - 0.5) * 0.78
          if scaled >= 2.85:
            lvl = 4
          elif scaled >= 1.95:
            lvl = 3
          elif scaled >= 1.05:
            lvl = 2
          else:
            lvl = 1
        grid[gy][gx] = PALETTE[lvl]
      elif min_d < 0.16:
        halo = c01(1.0 - min_d / 0.16)
        if halo * halo > bayer:
          grid[gy][gx] = PALETTE[1]
  return grid


def make_png_bytes(size, grid):
  """Write RGBA PNG using stdlib zlib (zero external deps)."""
  grid_n = len(grid)
  rr = size * 0.22
  border_w = max(1.0, size * 0.03)
  raw_rows = bytearray()
  for y in range(size):
    raw_rows.append(0)  # filter type 0
    for x in range(size):
      # Rounded square SDF centered at (size/2, size/2)
      half = size * 0.5 - 0.5
      qx = abs(x - (size - 1) * 0.5) - (half - rr)
      qy = abs(y - (size - 1) * 0.5) - (half - rr)
      sd = math.sqrt(max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2) + min(max(qx, qy), 0.0) - rr
      if sd > 0.7:
        raw_rows.extend((0, 0, 0, 0))
        continue
      cov = c01(0.7 - sd)
      # Base obsidian #0d0c0c with thin dark-crimson rim border
      if sd > -border_w - 0.5:
        r, g, b = 96, 20, 32
      else:
        r, g, b = 13, 12, 12
      # Inner pixel-art droplet region (86% of square)
      pad = size * 0.07
      inner = size - pad * 2.0
      if pad <= x < pad + inner and pad <= y < pad + inner:
        gx = min(grid_n - 1, int(((x - pad) / inner) * grid_n))
        gy = min(grid_n - 1, int(((y - pad) / inner) * grid_n))
        px = grid[gy][gx]
        if px is not None:
          # Subtle dot-matrix separator on larger icons
          if size >= 64:
            cell = inner / grid_n
            fx = ((x - pad) / cell) % 1.0
            fy = ((y - pad) / cell) % 1.0
            if fx > 0.84 or fy > 0.84:
              r, g, b = px[0] // 3, px[1] // 3, px[2] // 3
            else:
              r, g, b = px[0], px[1], px[2]
          else:
            r, g, b = px[0], px[1], px[2]
      raw_rows.extend((r, g, b, int(cov * 255)))

  def chunk(ctype, data):
    return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)

  ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
  return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw_rows), 9)) + chunk(b"IEND", b"")


def main():
  grid = render_grid(24)
  images = [(s, make_png_bytes(s, grid)) for s in SIZES]
  header = struct.pack("<HHH", 0, 1, len(images))
  offset = 6 + 16 * len(images)
  entries = bytearray()
  blobs = bytearray()
  for s, png in images:
    bw = 0 if s >= 256 else s
    bh = 0 if s >= 256 else s
    entries.extend(struct.pack("<BBBBHHII", bw, bh, 0, 0, 1, 32, len(png), offset))
    blobs.extend(png)
    offset += len(png)
  os.makedirs(os.path.dirname(OUT_ICO), exist_ok=True)
  with open(OUT_ICO, "wb") as f:
    f.write(header + bytes(entries) + bytes(blobs))
  print("Wrote", OUT_ICO, os.path.getsize(OUT_ICO), "bytes,", len(images), "sizes")


if __name__ == "__main__":
  main()
