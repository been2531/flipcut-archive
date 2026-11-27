# Pilot checklist

Caption and marker wording is settled **before** the full encode. Do not render an mp4 to try caption copy.

## Before the first full render

1. Write each on-screen caption as a complete key phrase from `script.md` / `sources.json` (one or two lines, ref4 white, fs 72–88 at y=1288). Two-line splits should still read as one thought when joined (`Europe–` / `Asia capacity` → `Europe–Asia capacity`).
2. Run the pre-render caption review (`modules.caption_review`):
   - each caption is a complete phrase (joined lines do not dangle on *of* / *the* / *a*, and a percentage names what it is a percent of);
   - every figure and measure noun stays inside a locked claim (capacity, not “data”, unless a claim actually covers data traffic; no invented kilometre figures);
   - each caption matches its shot and the narration line it restates.
3. Inspect `out/caption_sheet.jpg`: every caption next to its shot frame and the matching narration line.
4. Fix wording and re-run the review until it is clean. Do **not** start the mp4 encode to iterate captions.
5. Render once (1080×1920 mp4 + contact stills + QC).

`render.py` for a pilot must call this review and write the caption sheet before ffmpeg starts. A failed review aborts the encode.

## Headless builder

Produce the episode with `python -m ggt_template.make_episode <episode_dir> --review` first. Approve the caption sheet, shot list and REFERENCE_APPLIED sheet (applied / applicable must be 100%, and read the not-applicable reasons). Then run the same command without `--review` to encode once.
