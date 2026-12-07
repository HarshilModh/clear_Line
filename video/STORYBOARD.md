# Demo video storyboard

1920x1080, 30 fps, about 67 seconds, no sound. White mode: off-white canvas, soft mint
glow, faint grid, floating white panels. App screens look as they do in the product. Every number and memo comes from
`src/data.json`, which a real run of the project writes.

| # | Scene file | Seconds | What happens |
| --- | --- | --- | --- |
| 1 | `Problem` | 7 | Three statements, one at a time: which invoice, messy memos, a wrong match is worse |
| 2 | `Launch` | 4 | Mac desktop. Pointer runs along the dock, clicks clear_Line, the window grows |
| 3 | `Reveal` | 4 | Real bank memos gather, become the two halves of the logo, which close on one line |
| 4 | `RunLines` | 5 | Overview screen. Click Run. Counts fill: 24 written, 10 held |
| 5 | `ModelReads` | 5.5 | A memo in words. Three fields go to the model. Its claim streams back |
| 6 | `CodeChecks` | 5 | The nine checks tick off, then the ledger write |
| 7 | `Injection` | 4.5 | A memo that gives orders. The model claims nothing. Nothing is written |
| 8 | `Caught` | 5 | The model quotes words that are not in the memo. Code refuses |
| 9 | `Results` | 5.5 | 0 wrong auto-matches, 9 of 9 traps, 80% rules alone, 96% with the model |
| 10 | `Queue` | 3.5 | Held payments, each with a reason code |
| 11 | `Learns` | 5.5 | A person resolves one. Next run it matches by rule |
| 12 | `Rerun` | 3.5 | Run again: 0 new ledger writes |
| 13 | `Audit` | 4.5 | Hash chain. Change one record and the check names it |
| 14 | `EndCard` | 5 | Logo, "The model reads. Code decides.", commands to run it |

Only built features are shown.
