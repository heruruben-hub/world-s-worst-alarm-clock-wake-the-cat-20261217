# World's Worst Alarm Clock: Wake the Cat

[![make.fun](https://img.shields.io/badge/make.fun-competition-orange)](https://make.fun/c/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![entry](https://img.shields.io/badge/entry-1024x1024%20PNG-blue)](https://make.fun/c/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![python](https://img.shields.io/badge/python-stdlib%20only-green)](https://make.fun/c/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

A caption-free, text-free funny image: the world's most useless alarm clock
trying everything it has — ringing twin bells, a megaphone blasted at the
cat's ear, a feather tickling the belly, and a crashed cymbal — to wake an
impossibly sleepy orange cat, who sprawls belly-up on a rug with a snore
bubble swelling at its nose, utterly unbothered.

## How it works

`main.py` uses only the Python standard library. The original flat
illustration is rasterised with hand-written shape primitives (ellipses,
polygons, thick curves and arcs) on a 2x supersampled canvas, box-downsampled
for smooth edges, and encoded as a 1024x1024 PNG by hand with `zlib` and
`struct` — no image libraries involved.

## Run

```sh
python3 -P -s main.py
```

Writes `/output/entry.png` (1024x1024 PNG, well under 1 MiB), falling back to
`./entry.png` when `/output` does not exist.

## License

MIT — see [LICENSE](LICENSE).

Built for make.fun — referral: https://make.fun/r/kh6903y0
