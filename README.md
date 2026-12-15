# Deny Everything — The Golden Retriever and the Sofa

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/iosai2035/deny-everything-retriever-20261215/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/iosai2035/deny-everything-retriever-20261215/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

A zero-dependency Python program whose output is one picture: an editorial
cartoon of a golden retriever planted proudly in the middle of a sofa
cushion that has well and truly exploded. White stuffing is everywhere —
drifting mid-air, heaped on the rug, stuck to the sofa arms, perched on
the dog's head like a hat — and he sits in the crater like a king on a
throne, chin raised, half-lidded eyes glancing sideways, one paw raised
in a dismissive "not me" wave. The picture carries the whole joke by
itself; there is no text in the image.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1200×1200), falling back to `./entry.png` if
`/output` is not writable. Python 3 standard library only — no PIL, no
numpy, nothing to install. The output is deterministic: same bytes on
every run.

## How it draws

`main.py` contains its own small rasterizer and PNG encoder:

- A supersampled (2×) frame buffer with scanline polygon fill, rotated
  ellipses, thick capsules for strokes, and flattened cubic beziers for
  the dog's skull, ears, chest and tail — box-downsampled for clean
  anti-aliased cartoon edges.
- Bold dark outlines and flat shapes with soft cel shading, in the
  editorial-cartoon manner: teal sofa against a warm cream wall so the
  gold dog and white fluff pop.
- Every puff of stuffing is jittered from its own seed (puff layout,
  shadow pools, stray fibres) so no two tufts match.
- A hand-written PNG encoder (`zlib` + `struct`, filter-0 scanlines).

## Design notes

The gag is an aftermath panel — the chaos is over, only the reaction
remains — so every element is evidence the dog is ignoring:

- **The seat choice:** dead centre of the exploded cushion, upright and
  regal, while the two side cushions sit intact for contrast.
- **The burst:** jagged torn flaps curling outward with the pale fabric
  underside showing, flaps draped over the seat front, a torn seam with
  snapped stitching, and a volcano of stuffing heaped around him.
- **The face:** broad skull, long drop ears past the cheeks, cream
  muzzle, broad dark nose, a smug closed-mouth smirk with one corner
  lifted — and half-lidded almond eyes glancing hard sideways. He saw
  nothing.
- **The gesture:** one front paw raised in a dismissive wave (pads to
  camera, motion arcs), the other planted firmly in the fluff.
- **The room:** a picture frame knocked askew, a leaning floor lamp,
  fluff on the arms, the tail, an ear — and a tuft on his head like a
  hat, which he wears with complete dignity.
