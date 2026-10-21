# tokyo-gcans: Grok Imagine still prompts (3 prompts × 2 variants; NOT generated)

Site scenes use real imagery: GSI aerial and Sentinel-2 draped on the DEM, with a tilted Google-Earth-style fly-in. These cover the football-field hook/loop, the Kasukabe map, the tank footprint outline with "177 m" on the satellite, the pump station → Edogawa discharge arrow, "200 m³/s" and the school-pool comparison. See `../samples/tokyo_tilt_sample.jpg`.
Grok is used only where the view has to go underground.

**Style suffix (append to every prompt):**
> Soft realistic 3D render (A1 style): smooth matte concrete, true-to-life scale, cinematic soft lighting, light haze in the air, subtle depth of field. Absolutely no people, no faces, no readable text, letters, numbers or logos. Vertical 9:16 full-bleed. Keep the top 15% simple. Keep the band from 55% to 72% height calm and low-contrast (captions). Leave empty space above or beside the main structure for overlay labels and dimension lines.

---

**T1: cutaway, football field on the roof of a giant underground tank (L03–L04 "concrete tank, 22 m underground… 177 m long," 4.3–9.5 s)**
> A cutaway cross-section through flat Japanese farmland and a small suburban sports ground. On the surface, a green grass football pitch with white lines and small goals. The ground is sliced open in front to reveal, directly beneath the pitch, an enormous rectangular concrete chamber about 25 m deep: a flat ceiling slab, a smooth floor, and dozens of massive square pillars in rows receding into darkness, lit by cool light from a distant opening. Brown and grey soil strata surround the chamber. Seen from a three-quarter elevated angle, the pitch sits at 15–25% height and the chamber spans 30–55%, with plain soil below.
- Edit: start matched to the satellite view of the pitch, dissolve into T1, then push down into the chamber. Overlays: "−22 m" depth gauge, "177 m" dimension line, pillar counter.

**T2: inside the tank, pillar hall (L05 "59 pillars, about 500 tons each, keep it from floating up," 9.7–14.6 s)**
> Inside a vast underground concrete flood tank like a cathedral: rows of gigantic square concrete pillars, each about 18 m tall, standing on a damp, slightly reflective floor. Shafts of pale daylight fall from a high opening at the far end, with mist and soft volumetric light. Seen from a low, wide angle at floor level looking down the long axis, with symmetrical rows vanishing into haze. The floor in the lower third is calm and dark.
- Edit: slow dolly-forward parallax (pillars split into near and far layers). Overlays: "59 pillars" counter, "≈500 t" tags on two pillars, upward groundwater arrows pushing on the floor and downward arrows on the pillars.

**T3: vertical shaft dropping into the deep tunnel (L07–L09 "end of a flood tunnel, 50 m below… water drops down giant shafts, races through the tunnel, and lands here," 14.8–23.8 s)**
> A cutaway cross-section of the ground showing a huge cylindrical concrete shaft, about 30 m wide, plunging straight down from a river bank at the surface into a horizontal circular tunnel about 10 m across, deep below. Floodwater pours over the shaft rim as a white waterfall and rushes along the tunnel toward the right edge of the frame. Layered soil and rock strata surround them, with the surface and river at 10–20% height, the shaft running down the left third and the tunnel at 75–85% height. Cool blue-green underground light, with spray and mist inside the shaft.
- Edit: tilt down the shaft, then pan right along the tunnel (parallax on the water layer), then dissolve back to the satellite tank site for "lands here". Overlays: "−50 m" gauge, "FLOOD TUNNEL" pill, flow arrows.

---
Variants: generate 2 of each; pick for no text, a calm caption band and clear overlay space.
Status: **prompts only. Nothing was sent to Grok.**
