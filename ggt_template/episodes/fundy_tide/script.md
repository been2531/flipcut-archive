# Fundy · the ocean climbs a house

Narration script for the 80-second episode (one idea per line, in beat order).
Source of truth for the spoken lines is `story.json` `beats[].narration`; this
file holds the same lines under `## Narration` so the builder can synthesize
them and bind word timings.

## Narration

Twice a day, this bay lifts the Atlantic sixteen metres.
The moon pulls two high tides through here every day.
At Burntcoat Head the water rises the height of a four storey house.
One hundred billion tonnes of water moves in and out, twice a day.
The Minas Basin holds the highest tide ever recorded.
At Hopewell Rocks you can walk the sea floor, until the water comes back.
The incoming tide runs upriver as a standing wave.
Champlain charted this coast in sixteen oh four.
The bay gets narrower and shallower, and the tide piles up.
Six hours later it is gone, and six hours after that it is back.

## On-screen text

Captions and labels live in `story.json` (`beats[].caption`, module text), not
here. Claims behind the figures (16 m, 100 billion tonnes, 1604, Hopewell
Rocks, semidiurnal ~12 h 25 m) are locked in `sources.json`.
