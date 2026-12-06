# Laser Weapon Science Explorer
# Educational Space: public laser science, standard physics, no weapon-building guidance.
# 激光武器科学研究（科普向）：公开的激光科学原理与标准物理公式。

import math
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import gradio as gr

# ---------------- Laser basics ----------------

BASICS_MD = """
## How a laser works

A laser produces a narrow, coherent beam of light by **stimulated emission**:
pumping energy into a gain medium makes excited atoms release photons in step,
and mirrors bounce them back and forth until a focused beam escapes.

| Laser type | Gain medium | Typical wavelength | Notes |
|---|---|---|---|
| Solid-state (Nd:YAG) | Nd:YAG crystal | 1064 nm | Common in rangefinders and early weapon demonstrators |
| Fiber laser | Yb-doped fiber | 1070 nm | Compact, efficient, used in modern HEL systems |
| Chemical laser | HF / DF gas | 2700–3800 nm | High power, bulky, used in early ABL experiments |
| Free-electron laser | Electron beam + undulator | Tunable | Large facility-scale systems |
| Diode laser | Semiconductor | 800–980 nm | Pump source for other lasers |

### Key concepts
- **Wavelength (λ)**: shorter wavelengths focus to a smaller spot.
- **Beam quality (M²)**: how close the beam is to the diffraction limit (M² = 1 is ideal).
- **Power (P)**: continuous power in watts; weapon-class systems are in the tens to hundreds of kW.
- **Atmospheric attenuation**: air absorbs and scatters the beam; clear air is best, fog and rain are worst.
"""

TIMELINE_MD = """
## Publicly known directed-energy programs (open sources only)

| Year | System | Country | What is publicly known |
|---|---|---|---|
| 2014 | LaWS (Laser Weapon System) | USA | 30 kW fiber laser deployed on USS Ponce for tests |
| 2020 | HELIOS | USA | 60 kW system for Navy destroyers, dazzler + destroy modes |
| 2022 | Iron Beam | Israel | 100 kW-class system for rockets, mortars and drones |
| 2023 | DragonFire | UK | 50 kW demonstrator, first high-power test firings |
| 2024 | HELWS / DE M-SHORAD | USA | 50 kW truck-mounted system for short-range air defence |

All entries are from public news and official announcements. No classified or
operational details are included here.
"""

# ---------------- Beam calculator ----------------

def beam_calc(power_kw, wavelength_nm, aperture_cm, range_km, atten_per_km, m2):
    """Standard textbook formulas (diffraction limit + Beer-Lambert)."""
    P = power_kw * 1000.0            # W
    lam = wavelength_nm * 1e-9       # m
    D = aperture_cm / 100.0          # m
    R = range_km * 1000.0            # m
    if D <= 0 or R <= 0 or lam <= 0:
        return "Please enter positive values.", "", ""
    # Diffraction-limited spot diameter (Airy disk), scaled by beam quality M^2
    d = 2.44 * lam * R / D * m2      # m
    area_m2 = math.pi * (d / 2.0) ** 2
    area_cm2 = area_m2 * 1e4
    intensity = P / area_cm2 if area_cm2 > 0 else 0.0  # W/cm^2 at target, no atmosphere
    transmission = math.exp(-atten_per_km * range_km)
    power_on_target = P * transmission
    intensity_atten = intensity * transmission
    spot_txt = (
        f"Spot diameter at target: **{d * 100:.1f} cm**\n\n"
        f"Spot area: **{area_cm2:.1f} cm²**\n\n"
        f"Beam quality M² = {m2} (1.0 = diffraction-limited)"
    )
    power_txt = (
        f"Average intensity on target (no atmosphere): **{intensity:,.0f} W/cm²**\n\n"
        f"Atmospheric transmission over {range_km} km: **{transmission * 100:.1f}%**\n\n"
        f"Power reaching target: **{power_on_target / 1000:.1f} kW**\n\n"
        f"Intensity after attenuation: **{intensity_atten:,.0f} W/cm²**"
    )
    note = (
        "Formulas: spot d = 2.44·λ·R/D (Airy disk), "
        "transmission = e^(−αR) (Beer–Lambert). "
        "This is an idealised textbook estimate — real beams suffer turbulence, "
        "thermal blooming and tracking error."
    )
    return spot_txt, power_txt, note

# ---------------- arXiv paper search ----------------

ARXIV_NS = {"a": "http://www.w3.org/2005/Atom"}

TOPICS = {
    "High-energy lasers": 'all:"high energy laser"',
    "Directed energy weapons": 'all:"directed energy"',
    "Laser beam propagation": 'all:"laser beam propagation"',
    "Free-electron lasers": 'all:"free electron laser"',
    "Laser atmospheric effects": 'all:"laser atmospheric propagation"',
}

def arxiv_search(topic, custom_query, max_results):
    query = (custom_query or "").strip() or TOPICS.get(topic, TOPICS["High-energy lasers"])
    params = urllib.parse.urlencode({
        "search_query": query,
        "start": 0,
        "max_results": int(max_results),
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    })
    url = f"http://export.arxiv.org/api/query?{params}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "laser-science-explorer/0.1"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
    except Exception as e:
        return f"arXiv request failed: {e}"
    root = ET.fromstring(data)
    out = []
    for entry in root.findall("a:entry", ARXIV_NS):
        title = " ".join((entry.findtext("a:title", "", ARXIV_NS) or "").split())
        authors = ", ".join(
            (a.findtext("a:name", "", ARXIV_NS) or "")
            for a in entry.findall("a:author", ARXIV_NS)
        )
        published = (entry.findtext("a:published", "", ARXIV_NS) or "")[:10]
        summary = " ".join((entry.findtext("a:summary", "", ARXIV_NS) or "").split())
        link = entry.findtext("a:id", "", ARXIV_NS) or ""
        out.append(
            f"### {title}\n"
            f"{authors} · {published}\n\n"
            f"{summary[:600]}{'...' if len(summary) > 600 else ''}\n\n"
            f"[Read on arXiv]({link})"
        )
    if not out:
        return "No papers found for this query."
    return "\n\n---\n\n".join(out)

# ---------------- UI ----------------

with gr.Blocks(title="Laser Weapon Science Explorer") as demo:
    gr.Markdown(
        "# Laser Weapon Science Explorer\n"
        "Public laser science for education: how lasers work, what the physics says "
        "about beam propagation, and what is openly known about directed-energy programs. "
        "No weapon construction guidance is provided here."
    )

    with gr.Tab("Laser basics"):
        gr.Markdown(BASICS_MD)

    with gr.Tab("Beam calculator"):
        gr.Markdown(
            "Estimate the spot size and intensity of an ideal laser beam at range, "
            "using standard diffraction and atmospheric-attenuation formulas."
        )
        with gr.Row():
            power = gr.Slider(1, 500, value=60, step=1, label="Laser power (kW)")
            wavelength = gr.Slider(300, 11000, value=1070, step=10, label="Wavelength (nm)")
            aperture = gr.Slider(5, 200, value=30, step=1, label="Aperture diameter (cm)")
        with gr.Row():
            rng = gr.Slider(0.1, 20, value=3, step=0.1, label="Range to target (km)")
            atten = gr.Slider(0, 1.0, value=0.1, step=0.01, label="Atmospheric attenuation α (/km)")
            m2 = gr.Slider(1.0, 3.0, value=1.2, step=0.1, label="Beam quality M²")
        calc_btn = gr.Button("Calculate", variant="primary")
        spot_out = gr.Markdown()
        power_out = gr.Markdown()
        note_out = gr.Markdown()
        calc_btn.click(
            beam_calc,
            inputs=[power, wavelength, aperture, rng, atten, m2],
            outputs=[spot_out, power_out, note_out],
        )

    with gr.Tab("Public programs"):
        gr.Markdown(TIMELINE_MD)

    with gr.Tab("Research papers"):
        gr.Markdown("Search arXiv for recent open papers on laser and directed-energy science.")
        with gr.Row():
            topic = gr.Dropdown(list(TOPICS.keys()), value="High-energy lasers", label="Topic")
            max_n = gr.Slider(3, 10, value=5, step=1, label="Max papers")
        custom = gr.Textbox(label="Custom arXiv query (optional, overrides topic)", placeholder='e.g. all:"laser weapon"')
        search_btn = gr.Button("Search arXiv", variant="primary")
        papers_out = gr.Markdown()
        search_btn.click(arxiv_search, inputs=[topic, custom, max_n], outputs=papers_out)

    gr.Markdown(
        "_Educational use only. All program information is from public sources; "
        "formulas are standard textbook physics._"
    )

if __name__ == "__main__":
    demo.launch()
