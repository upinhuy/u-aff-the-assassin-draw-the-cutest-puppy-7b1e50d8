# Strategy — Draw the Cutest Puppy

## The judge brief (in the judge's own words)

The judge is "a devoted puppy lover and exacting art judge" who is shown two
puppy images and picks the cuter one at first glance, weighing, most
important first:

1. "An image of a cute puppy drawn entirely with code; an entry not showing
   a cute puppy drawn with code loses to any image of a cute puppy drawn
   with code."
2. "How cute the puppy is at first glance, including immediate charm and
   aww factor."
3. "Craft: composition, colour and detail."
4. "Originality: a fresh, distinctive take rather than a generic puppy
   picture."
5. "Fit to the theme: the image clearly belongs to the cute-puppy brief
   and its style supports that theme."

And: "The image should make the viewer say 'aww' at first glance.
Cuteness should be shown, not explained. Explanation for its own sake does
not count." — so the image carries **no text at all**.

## How this entry meets each criterion

1. **Code-drawn puppy, unmistakable.** `main.py` is a pure-stdlib Python
   program (no assets, no network, no copied photo or artwork). It rasterizes
   every pixel itself — gradient sky, Bezier ears, glossy eyes — and writes
   exactly one file, `/output/entry.png` (960×960, ~36 KB, inside the
   1 MiB / 1024×1024 gate).
2. **First-glance aww (the heaviest weight).** The puppy's face fills most
   of the frame: two huge glossy eyes with triple sparkle highlights, pink
   blush cheeks, a tiny pink tongue peeking out, and big floppy caramel
   ears framing the face. The eyes look straight at the viewer.
3. **Craft.** Warm peach-to-cream gradient sky with a soft radial glow,
   dreamy bokeh circles and tiny floating hearts; a grassy mound with
   blades and wildflowers grounds the puppy; soft brown outlines (never
   black) keep the whole picture gentle; shading on the ears, chest and
   belly adds depth.
4. **Originality.** This is not a generic puppy head: Milo the pocket
   puppy sits up and offers the viewer a little glossy red heart held
   between his front paws, wearing a red bow on one ear, a caramel spot
   over one eye, and a wagging tail with a cream tip.
5. **Fit to the theme.** Every element serves the cute-puppy brief — the
   floppy ears, big round eyes and tiny paws the brief itself names.

## Run

```sh
python3 main.py   # writes /output/entry.png
```
