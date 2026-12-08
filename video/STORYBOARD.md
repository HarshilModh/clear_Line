# Demo video storyboard

1920x1080, 30 fps, 60.0 seconds, with music and sound. White mode: off-white canvas, soft
mint glow, faint grid, floating white panels. App screens look as they do in the product.
Every number and memo comes from `src/data.json`, which a real run of the project writes. The
one exception is the search timings in `Search`, which come from the README benchmark table
(`make bench`).

| # | Scene file | Starts | What happens | Sound |
| --- | --- | --- | --- | --- |
| 1 | `Problem` | 0.0 s | Hook. Three statements: which invoice, messy memos, a wrong match is worse | Pad only. Whoosh between lines, pops on the memos, a low thud on "wrong match" |
| 2 | `Launch` | 5.6 s | Mac desktop. Pointer runs along the dock, clicks clear_Line, the window grows | Click, then the app-launch swell peaking as the window lands |
| 3 | `Reveal` | 9.4 s | Real bank memos gather into the logo, which closes on one line | Whoosh, pop, chime. The pulse comes in |
| 4 | `RunLines` | 12.6 s | Overview. Click Run. Counts fill: 24 written, 10 held | Click, a bit for each stage that lights, chime on the toast |
| 5 | `ModelReads` | 17.2 s | A memo in words. Three fields go to the model. Its claim streams back | Pops for the fields, data bits while the reply streams |
| 6 | `CodeChecks` | 22.0 s | The nine checks tick off, then the ledger write | A tick per check, chime on the write |
| 7 | `Injection` | 26.0 s | A memo that gives orders. The model claims nothing. Nothing is written | Key ticks as it types, thud on the reason code. Music turns minor |
| 8 | `Caught` | 30.0 s | The model quotes words that are not in the memo. Code refuses | Pop for the real quote, blip for the false one, thud on the refusal |
| 9 | `Results` | 34.2 s | Count-ups: 0 wrong auto-matches, 80% rules alone, 96% with the model | Music lifts with a soft kick. Bits during the count, chime at the end |
| 10 | `Learns` | 38.8 s | A person resolves one. Next run it matches by rule | Clicks, chime on apply, pop on "Auto · tier 1" |
| 11 | `Rerun` | 43.8 s | Run again: 0 new ledger writes | Two clicks, pop |
| 12 | `Audit` | 47.0 s | Hash chain. Change one record and the check names it | Pops per record, blip on the edit, key ticks, thud on BROKEN |
| 13 | `Search` | 51.0 s | 100 open invoices: 10.1 s trying every group, 0.3 ms pruned | Bits while the slow timer counts, chime when pruned search finishes |
| 14 | `EndCard` | 54.2 s | Logo, "The model reads. Code decides.", Try the live demo, URL, GitHub | Final sting. Music resolves on Fmaj9 and fades over 2 s |

Scenes cross over for 12 frames with a soft blur and scale.

## Sound

- `scripts/make_audio.py` makes every sound from scratch. See `public/audio/CREDITS.md`.
- Music is levelled to -19 LUFS. In `Root.tsx` it fades in over 1 s, out over the last 2 s,
  and steps back about 7 dB over each scene's `DUCK` ranges.
- No effect peaks above the music's own peak, and scenes only turn effects down from there.
- Each effect sits on the same frame constant as the animation it belongs to, inside the scene
  file. A scene stays mounted (hidden) for 45 frames after it leaves, so its sounds ring out.

## Commands

```bash
npm run studio   # preview
npm run render   # out/demo.mp4, H.264 with AAC audio
npm run sheet -- 40 100 160   # stills at these frames, tiled into out/sheet-*.png
```
