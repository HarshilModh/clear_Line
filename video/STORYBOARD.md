# Demo video storyboard

1920x1080, 30 fps, 89.3 seconds, with music and sound. White mode: off-white canvas, soft
mint glow, faint grid, floating white panels. App screens look as they do in the product.
Every number and memo comes from `src/data.json`, which a real run of the project writes. The
one exception is the search timings in `Search`, which come from the README benchmark table
(`make bench`).

| # | Scene file | Starts | What happens | Sound |
| --- | --- | --- | --- | --- |
| 1 | `Problem` | 0.0 s | Hook. Three statements: which invoice, messy memos, a wrong match is worse | Pad only. Whoosh between lines, pops on the memos, a low thud on "wrong match" |
| 2 | `Reveal` | 6.4 s | Real bank memos gather into the logo, which closes on one line | Whoosh, pop, chime |
| 3 | `Launch` | 11.1 s | Mac desktop. Pointer runs along the dock, clicks clear_Line, the window pours out of the icon with a Genie effect and lands where the next scene starts (a clean cut) | Click, then the app-launch swell peaking as the window lands. The pulse comes in |
| 4 | `RunLines` | 15.4 s | Overview. Click Run. Counts fill: 24 written, 10 held | Click, a bit for each stage that lights, chime on the toast |
| 5 | `Rules` | 22.0 s | Tier 0: invoice numbers in the memo, exact amount. Tier 1: no number, the only group of open invoices that adds up. 20 of 25 by rules alone | Bits as the references are marked, ticks per invoice, chime when the group is found |
| 6 | `ModelReads` | 28.2 s | Tier 2. A memo in words. Three fields go to the model. Its claim streams back | Pops for the fields, data bits while the reply streams |
| 7 | `CodeChecks` | 35.1 s | The nine checks tick off, then the ledger write | A tick per check, chime on the write |
| 8 | `Injection` | 41.0 s | A memo that gives orders. The model claims nothing. Nothing is written | Key ticks as it types, thud on the reason code. Music turns minor |
| 9 | `Caught` | 46.9 s | The model quotes words that are not in the memo. Code refuses | Pop for the real quote, blip for the false one, thud on the refusal |
| 10 | `Results` | 53.1 s | Count-ups: 0 wrong auto-matches, 80% rules alone, 96% with the model | Music lifts with a soft kick. Bits during the count, chime at the end |
| 11 | `Learns` | 59.5 s | A person resolves one. Next run it matches by rule | Clicks, chime on apply, pop on "Auto · tier 1" |
| 12 | `Rerun` | 66.5 s | Run again: 0 new ledger writes | Two clicks, pop |
| 13 | `Audit` | 71.3 s | Hash chain. Change one record and the check names it | Pops per record, blip on the edit, key ticks, thud on BROKEN |
| 14 | `Search` | 77.3 s | 100 open invoices: 10.1 s trying every group, 0.3 ms pruned | Bits while the slow timer counts, chime when pruned search finishes |
| 15 | `EndCard` | 82.3 s | Logo, "The model reads. Code decides.", Try the live demo, URL, GitHub | Final sting. Music resolves on Fmaj9 and fades over 2 s |

Scenes cross over for 12 frames with a soft blur and scale. Each scene's own clock runs 1.1x
slower than the film (`SLOW` in `src/motion.ts`), and a finished scene holds still for 1.5 s
(`HOLD` in `src/Root.tsx`, or the scene's own `HOLD`) so there is time to read it.

## Sound

- `scripts/make_audio.py` makes every sound from scratch. See `public/audio/CREDITS.md`.
- Music is levelled to -19 LUFS. In `Root.tsx` it fades in over 1 s, out over the last 2 s,
  and steps back about 7 dB over each scene's `DUCK` ranges.
- No effect peaks above the music's own peak, and scenes only turn effects down from there.
- Each effect sits on the same frame constant as the animation it belongs to, inside the scene
  file. `make_audio.py` reads the scene lengths and holds, so rerun it after retiming. A scene stays mounted (hidden) for 45 frames after it leaves, so its sounds ring out.

## Commands

```bash
npm run studio   # preview
npm run render   # out/demo.mp4, H.264 with AAC audio
npm run sheet -- 40 100 160   # stills at these frames, tiled into out/sheet-*.png
npm run window   # public/images/window.png, the opened window the Genie effect bends
```

The Genie effect (`src/parts/Genie.tsx`) draws that picture on a canvas one screen row at a
time, so its sides curve smoothly. `prestudio`, `prerender` and `prestill` make the picture
first.
