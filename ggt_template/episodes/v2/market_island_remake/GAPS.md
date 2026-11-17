# Märket remake — gaps

Measured against ffmpeg frames of the 98.3 s reference. `compare.jpg` is 12 pairs at the same timestamp.

## Close

- 0–6 s: flag fill, then flat green / blue with white coasts and the two names. The grammar matches.
- 36 s: `1809`, Sweden green, the empire red.
- 48 s: year, lighthouse, both flags between the countries.
- 60 s: the lamp and the ships are on the water, not on the rock.
- 84 s: the rock is split green / blue by a white stepped line, and the lighthouse is still there (it does not re-pop).

## Still wrong

- **The dashed sea line at 6 s is a dot, not a line through the gulf.** The stations light; the stroke between them is lost at that zoom. The reference’s line is a clear yellow dash with an arrow on it.
- **Leaders point at the wrong coast.** Sweden’s leader lands in the south of the country; Finland’s lands in the sea. The reference’s leaders drop from the labels onto the north of each country.
- **14 s island is a grey token on a blocky sea.** The reference rock fills the frame and is a real aerial texture. Our plate at that field of view (`aland_z10`) is a few dozen pixels stretched to 1080×1920. The white step and the red step are there, and they are far too small.
- **No magnifying glass (8 s), no car-park card (16 s), no film-strip “19th century” (22 s), no thumbs (60 s).** Those are graphics we did not build. The car-park line is a caption instead.
- **96 s aerial is not attempted.** We hold the drawn split. The reference cuts to a photograph.
- **Europe flag scatter (26 s) is a few props, not the field of flags.**
- Narration is paraphrased and there is no voice on this machine (hand timeline, `alignment.method = hand`).
