# Submission text and pitch

## Abstract

Online financial scams rarely succeed in one message. They progress through contact, trust-building, platform migration, requests for money or information, and coercion. This project presents a progression-aware prevention system that estimates, from only the messages seen so far, whether a scam's next step is its final stage. Turn-position, TF-IDF with logistic regression, and XGBoost models are compared on PreScam, a dataset of 11,573 conversations structured from real victim reports. An intervention policy combines the risk score with explainable text signals and recommends the least restrictive suitable action: staying alert, verification, a cooling-off period, or a payment hold with evidence-preserving reporting. On 646 held-out scams, XGBoost reaches an AUC of 81.3, against 75.6 for turn position alone. The combined policy warns in 68.6% of scams before the final stage, with 2.5 rounds of notice on average when it warns. On 4,518 real, normal text messages, 0.4% trigger a verification prompt and none a payment hold. On 800 longer AI-generated normal calls, 12.6% trigger a verification prompt and 4.2% a payment hold. Interventions are simulated, and conversation text is not stored.

## Two-minute demo

1. **Problem (15 s):** "Scams don't happen in one message. They build up. Most detectors ask whether a message is a scam. Ours asks how close this chat is to causing harm, and steps in before it does."
2. **Investment scam, using Next message (45 s):** at "Telegram", the advice becomes "Stay alert". At "deposit ₹5000", it becomes "Verify first". Say: "The victim hasn't paid yet. This is where we step in." At the end, read out the result box. This is an example we wrote.
3. **Normal chat with a landlord (10 s):** "An ordinary chat, and it stays quiet."
4. **Real victim reports: Investment (20 s):** "This comes from a real report the model never saw in training. The warning comes just before the victim invests everything."
5. **Real victim reports: Phishing (10 s):** "Here is one we miss."
6. **Results (20 s):** "We warn in about 7 of 10 scams before the final stage. On 4,518 real, normal text messages, 0.4% triggered a warning. On longer AI-generated normal calls, it was 12.6%."

## Likely questions

**Is this new?** Predicting the final stage isn't; the PreScam authors did that. Our addition is the intervention policy and its trade-off between warning in time and interrupting people.

**Is the data real?** It comes from real victim reports that LLMs turned into structured conversations. These are not raw chat logs. False alarms were checked on 4,518 real text messages and, for full conversations, on AI-generated calls.

**Why no deep learning?** In the PreScam paper, TF-IDF with logistic regression scored a higher AUC than the LSTM (81.1 against 79.5). Ours is small, quick to run and needs no GPU.

**Can a normal chat score high?** Yes, because the model saw only scams. That's why the policy also needs a harm signal in the text.

**How much does the machine learning add?** The combined policy warns in 68.6% of scams in time, against 63.0% for text signals alone. The signals do most of the work, and we report that openly.

**What about the scams you miss?** The combined policy misses 31.4%. Unusual wording is a likely cause, because the signals are hand-written patterns.

**Is a 4.2% false payment hold acceptable?** For a prototype, yes. For a real payment app, no, because almost all conversations there are normal. The test calls are also AI-generated, so the real rate is unknown.

**How is it private?** It can run entirely on the user's device and saves no conversation text.
