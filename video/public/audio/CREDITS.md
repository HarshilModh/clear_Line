# Audio credits

All music and sound effects in this folder are original. `scripts/make_audio.py` synthesises
them from sine waves and filtered noise with a fixed seed. No samples, loops or third-party
recordings are used, so there is nothing to license from anyone else. They are released with
the rest of the project under the MIT licence.

| File | What it is |
| --- | --- |
| `music.wav` | Ambient pad and soft plucked pulse in F major, 100 BPM, 60 s, levelled to -19 LUFS |
| `click.wav` | Mouse click |
| `tick1-3.wav` | Key ticks for typing |
| `bit1-3.wav` | Small data blips for streaming text and counters |
| `whoosh.wav`, `whoosh2.wav` | Scene transitions |
| `pop.wav` | Something appears |
| `chime.wav` | Success |
| `thud.wav`, `blip.wav` | Refused or broken |
| `swell.wav` | The app opening |
| `sting.wav` | The end card |

The WAV files are not committed. Make them with `npm run audio` (needs Python with numpy
and scipy). The output is the same on every run.
