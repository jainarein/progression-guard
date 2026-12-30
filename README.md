# Progression Guard

Most scam detectors ask whether a message is a scam. This project asks **how close a conversation is to causing harm**, and recommends the least restrictive step that fits.

It scores each turn of a conversation, shows which stage it has reached (contact, trust-building, platform migration, request, coercion, loss) and maps that to one of five interventions.

**Live demo:** https://progression-guard.onrender.com

It addresses Track 1 (Project Doomsday) as an AI-based threat detection and response system for **social engineering**, where attackers target people instead of software:

- **Detect:** score each chat for escalation towards money or credential theft.
- **Identify:** mark the device as likely compromised when the text shows money or details were given.
- **Respond:** recommend and simulate actions, from an alert to holding links and payments.

It protects one user's device at a time. It does not inspect network traffic.

## Run it (Windows)

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000
```

Open http://localhost:8000. This works before training, using text signals only.

## Train on the real data

```
python scripts/download_data.py --calls
python train.py
python scripts/false_alarms.py data/calls
python scripts/real_messages.py
```

`train.py` writes `RESULTS.md`, the model and the demo cases. `false_alarms.py` writes `FALSE_ALARMS.md`. Restart the server afterwards.

## Results

**Risk model**, on 646 held-out successful scams from PreScam:

| Model | AUC (95% interval) | AUPR |
|---|---|---|
| Turn position only | 75.6 (73.6 to 77.8) | 49.9 |
| TF-IDF + logistic regression | 78.9 (77.0 to 81.2) | 56.0 |
| **XGBoost (deployed)** | **81.3 (79.5 to 83.2)** | **61.2** |

**Intervention policy**, on the same scams. "Warned in time" means the warning came before the final stage:

| Policy | Warned in time | Rounds of notice | Turns interrupted |
|---|---|---|---|
| Risk score only | 42.9% | 1.69 | 23.0% |
| Signals only | 63.0% | 2.61 | 54.8% |
| **Combined (verify or stronger)** | **68.6%** | **2.52** | **57.5%** |
| Combined (payment hold) | 46.3% | 2.21 | 33.9% |

**False alarms on real messages**: of 4,518 real, normal text messages (UCI SMS Spam Collection), 17 (0.4%) triggered a verification prompt and none a payment hold. Messages were scored one at a time with text signals only, which is easier than a long chat.

**False alarms on full conversations**, using 1,600 AI-generated calls:

| Calls | Told to verify, or stronger | Payment hold |
|---|---|---|
| Normal (800) | 12.6% | 4.2% |
| Scam (800) | 88.0% | 69.2% |

Signals do most of the work. Adding the risk model warns 5.6 points more scams in time, for 2.7 points more interrupted turns. The combined policy still misses 31.4% of scams. Rounds of notice are averaged over warned conversations only. Full output: `RESULTS.md`, `REAL_MESSAGES.md` and `FALSE_ALARMS.md`.

## How it works

| Part | File | What it does |
|---|---|---|
| Signals | `guard/signals.py` | Readable patterns that identify stages and show the matching words |
| Risk model | `guard/models.py` | Predicts whether the next step is the final stage. Compares turn position, TF-IDF + logistic regression, and XGBoost |
| Tactic model | `guard/models.py` | Names the psychological techniques in the latest message |
| Policy | `guard/policy.py` | Combines risk and signals into an intervention level |
| Demo and API | `app/` | Replays conversations, accepts typed chats, exports an evidence file |

The risk model learns from scams only, so its score means "if this is a scam, how close is the end?". The policy therefore never restricts anything on the score alone. It also needs a harm signal in the text.

## Data

- **PreScam** (Sun et al., COLM 2026): 11,573 conversations that LLMs structured from real BBB Scam Tracker reports. Licence CC BY-NC 4.0, for research and defensive use only. https://huggingface.co/datasets/Sweson/PreScam
- **SMS Spam Collection** (Almeida and Hidalgo, UCI): real text messages, used only to check false alarms. Licence CC BY 4.0. https://doi.org/10.24432/C5CC84
- **BothBosu/multi-agent-scam-conversation**: AI-generated calls, used only to check false alarms. Check its licence on Hugging Face before redistributing it.

The model and `artifacts/demo_cases.json` derive from PreScam, so keep the credit and the non-commercial limit. Demo cases have emails, links and long numbers removed; read them for names before publishing.

## Evaluation

- Split 8:1:1 by conversation. The model and thresholds are chosen on validation data only.
- Inputs exclude the outcome, the success label, technique labels, scam type and the total number of turns.
- The task matches PreScam's termination task (last turn positive, every turn tested). Published AUCs: position 77.6, TF-IDF 81.1, LSTM 79.5, BERT 83.4. Splits and inputs differ, so compare loosely.

## Limitations

- Training text is mostly third-person summaries of reports, not raw chat logs. Live-chat accuracy may be lower; AUC was 81.4 using victims' quoted words, but turns without a quote fell back to the summary.
- The dataset is mainly North American and in English. The signals have not been validated on Indian or Hinglish chats.
- Stage signals are hand-written patterns and will miss unusual wording.
- False alarms were checked on real single messages and synthetic full calls, not on real full conversations.
- Interventions are simulated. Nothing here blocks a real payment, and no user study has tested whether people follow the advice.
- There are no timestamps or account ages in the data, so neither is used.

## Privacy

The app keeps conversations in memory only while scoring them and writes nothing to disk. Run locally, text stays on your device. On a hosted demo, text goes to that server, so don't paste real private chats there.

## Deploy

Train first, commit `artifacts/`, then deploy the `Dockerfile` on any Docker host. It listens on `$PORT`, or 7860 by default.

## Tests

```
python -m pytest -q
```
