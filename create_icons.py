import os

os.makedirs("icons", exist_ok=True)

assets = {
    "icon_processing.svg": """<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <circle cx="32" cy="32" r="28" fill="#38BDF8" fill-opacity="0.16" stroke="#38BDF8" stroke-opacity="0.55" stroke-width="2"/>
  <path d="M24 20h11l7 7v17a2 2 0 0 1-2 2H24a2 2 0 0 1-2-2V22a2 2 0 0 1 2-2z" fill="none" stroke="#38BDF8" stroke-width="2.5" stroke-linejoin="round"/>
  <path d="M35 20v7h7M27 33h10M27 39h7" fill="none" stroke="#38BDF8" stroke-width="2.5" stroke-linecap="round"/>
</svg>""",
    "icon_valid.svg": """<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <circle cx="32" cy="32" r="28" fill="#00E5B0" fill-opacity="0.16" stroke="#00E5B0" stroke-opacity="0.55" stroke-width="2"/>
  <circle cx="25" cy="25" r="3.5" fill="none" stroke="#00E5B0" stroke-width="2.5"/>
  <circle cx="39" cy="39" r="3.5" fill="none" stroke="#00E5B0" stroke-width="2.5"/>
  <line x1="40" y1="24" x2="24" y2="40" stroke="#00E5B0" stroke-width="2.8" stroke-linecap="round"/>
</svg>""",
    "icon_flagged.svg": """<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <circle cx="32" cy="32" r="28" fill="#FF6B6B" fill-opacity="0.16" stroke="#FF6B6B" stroke-opacity="0.55" stroke-width="2"/>
  <path d="M32 19L45 42H19L32 19z" fill="none" stroke="#FF6B6B" stroke-width="2.5" stroke-linejoin="round"/>
  <line x1="32" y1="28" x2="32" y2="34" stroke="#FF6B6B" stroke-width="2.5" stroke-linecap="round"/>
  <circle cx="32" cy="38.5" r="1.5" fill="#FF6B6B"/>
</svg>""",
    "icon_error.svg": """<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <circle cx="32" cy="32" r="28" fill="#A855F7" fill-opacity="0.16" stroke="#A855F7" stroke-opacity="0.55" stroke-width="2"/>
  <line x1="32" y1="21" x2="32" y2="35" stroke="#A855F7" stroke-width="3.2" stroke-linecap="round"/>
  <circle cx="32" cy="42" r="2" fill="#A855F7"/>
</svg>""",
    "icon_reviews.svg": """<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80" viewBox="0 0 80 80">
  <circle cx="40" cy="40" r="36" fill="#2563EB" fill-opacity="0.20" stroke="#38BDF8" stroke-opacity="0.55" stroke-width="2"/>
  <path d="M40 23l16 8-16 8-16-8 16-8z" fill="none" stroke="#F8FAFC" stroke-width="2.5" stroke-linejoin="round"/>
  <path d="M24 40l16 8 16-8" fill="none" stroke="#F8FAFC" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M24 49l16 8 16-8" fill="none" stroke="#F8FAFC" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    "logo_agent.svg": """<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48">
  <polygon points="8,6 34,18 20,24 8,18" fill="#38BDF8"/>
  <polygon points="20,24 40,24 22,42 8,36" fill="#2563EB"/>
</svg>""",
    "bg_glow.svg": """<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">
  <defs>
    <radialGradient id="g1" cx="72%" cy="18%" r="55%">
      <stop offset="0%" stop-color="#0F3566" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="#061325" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="g2" cx="25%" cy="82%" r="50%">
      <stop offset="0%" stop-color="#082B3E" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#061325" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="1920" height="1080" fill="#061325"/>
  <rect width="1920" height="1080" fill="url(#g1)"/>
  <rect width="1920" height="1080" fill="url(#g2)"/>
</svg>"""
}

for name, svg in assets.items():
    with open(os.path.join("icons", name), "w", encoding="utf-8") as f:
        f.write(svg)

print("Updated all 7 SVG files in /icons!")