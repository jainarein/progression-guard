# Results

Data: `prescam_full.json`, 11,573 records. Test set: 646 successful scams. Split 8:1:1 by `scam_id`, seed 42.

## Predicting that the next step is the final stage

| Model | AUC (95% interval) | AUPR | Early flags | Missed escalations | Rounds of notice |
|---|---|---|---|---|---|
| position | 75.6 (73.6 to 77.8) | 49.9 | 12.1% | 76.5% | 2.03 |
| tfidf_lr | 78.9 (77.0 to 81.2) | 56.0 | 12.4% | 61.8% | 1.66 |
| xgboost (deployed) | 81.3 (79.5 to 83.2) | 61.2 | 13.9% | 57.1% | 1.69 |

The model and thresholds were chosen on validation data. "Early flags" are turns flagged before the last one, not false alarms on normal chats. Rounds of notice counts warned conversations only.

Using victims' quoted words where available, instead of summaries, the deployed model's AUC is **81.4**. This is the closer guide to live chat.

## Intervention policies

| Policy | Scams warned in time | Missed | Rounds of notice | Turns interrupted |
|---|---|---|---|---|
| Risk score only | 42.9% | 57.1% | 1.69 | 23.0% |
| Signals only | 63.0% | 37.0% | 2.61 | 54.8% |
| Combined policy | 68.6% | 31.4% | 2.52 | 57.5% |
| Combined, payment hold (level 3+) | 46.3% | 53.7% | 2.21 | 33.9% |

"Warned in time" means shown before the final stage. It does not show that a person would have acted on it.

Tactic classifier macro-F1: 0.54 on test actions.
