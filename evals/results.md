# Evaluation results

Model: `gemini-3.5-flash-lite`. Synthetic data only.

| Cases | Mode | Wrong auto | Traps caught | Automation | Right reason | Model lines | API calls | Cache hits | Tokens/answer |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Labeled | Rules only | 0 | 9/9 | 80% (20/25) | 8/9 | 0 | 0 | 0 | 0 |
| Labeled | Rules + model | 0 | 9/9 | 96% (24/25) | 9/9 | 12 | 12 | 0 | 421 |
