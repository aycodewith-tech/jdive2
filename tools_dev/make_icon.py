"""Render the Jdive v2 app icon (SVG -> PNG via headless Chromium) then .icns."""
import os, subprocess, sys
from playwright.sync_api import sync_playwright

SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#1b1e27"/>
      <stop offset="1" stop-color="#0b0c10"/>
    </linearGradient>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#8ea2ff"/>
      <stop offset=".55" stop-color="#c4b5fd"/>
      <stop offset="1" stop-color="#7dd3fc"/>
    </linearGradient>
    <radialGradient id="glow" cx=".5" cy=".1" r=".9">
      <stop offset="0" stop-color="#5b8cff" stop-opacity=".55"/>
      <stop offset="1" stop-color="#5b8cff" stop-opacity="0"/>
    </radialGradient>
    <filter id="soft" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="18"/>
    </filter>
  </defs>

  <rect x="0" y="0" width="1024" height="1024" rx="228" fill="url(#bg)"/>
  <rect x="0" y="0" width="1024" height="1024" rx="228" fill="url(#glow)"/>

  <!-- the notch: the shape the app actually lives in -->
  <path d="M312 0h400a68 68 0 0 1-68 68H380a68 68 0 0 1-68-68z" fill="#0a0b0e" opacity=".9"/>
  <rect x="404" y="26" width="216" height="16" rx="8" fill="#ffffff" opacity=".14"/>

  <!-- prism mark: a J built from one chamfered ribbon -->
  <g filter="url(#soft)" opacity=".55">
    <path d="M642 252h96v300c0 96-62 160-166 160-70 0-124-28-158-80l70-54c18 27 44 41 76 41 52 0 82-30 82-84z"
          fill="#8ea2ff"/>
  </g>
  <path d="M642 252h96v300c0 96-62 160-166 160-70 0-124-28-158-80l70-54c18 27 44 41 76 41 52 0 82-30 82-84z"
        fill="url(#g)"/>
  <circle cx="742" cy="180" r="30" fill="#7dd3fc"/>
</svg>"""

html = "<html><body style='margin:0;background:transparent'>" + SVG + "</body></html>"
out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
png = os.path.abspath(os.path.join(out_dir, "jdive2_icon.png"))

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1024, "height": 1024}, device_scale_factor=1)
    pg.set_content(html)
    pg.wait_for_timeout(200)
    pg.screenshot(path=png, omit_background=True)
    b.close()
print("png:", png, os.path.getsize(png), "bytes")

iconset = os.path.abspath(os.path.join(out_dir, "jdive2_icon.iconset"))
os.makedirs(iconset, exist_ok=True)
for size in (16, 32, 128, 256, 512):
    for scale, suffix in ((1, ""), (2, "@2x")):
        px = size * scale
        dst = os.path.join(iconset, "icon_%dx%d%s.png" % (size, size, suffix))
        subprocess.run(["sips", "-z", str(px), str(px), png, "--out", dst],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
icns = os.path.abspath(os.path.join(out_dir, "jdive2_icon.icns"))
subprocess.run(["iconutil", "-c", "icns", iconset, "-o", icns], check=True)
print("icns:", icns, os.path.getsize(icns), "bytes")
