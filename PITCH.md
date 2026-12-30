# Submission text and pitch

## Abstract

Online financial scams rarely succeed in one message. They progress through contact, trust-building, platform migration, requests for money or information, and coercion. This project presents a progression-aware prevention system that estimates, from only the messages seen so far, whether a scam's next step is its final stage. Turn-position, TF-IDF with logistic regression, and XGBoost models are compared on PreScam, a dataset of 11,573 conversations structured from real victim reports. An intervention policy combines the risk score with explainable text signals and recommends the least restrictive suitable action: staying alert, verification, a cooling-off period, or a payment hold with evidence-preserving reporting. Evaluation covers ranking quality, missed-escalation rate, rounds of notice, and false alarms on normal conversations. Interventions are simulated, and conversation text is not stored.

## Two-minute demo

1. **Problem (20 s):** "Most scam detectors ask whether a message is a scam. Ours asks how close this conversation is to causing harm, and steps in before it does."
2. **Play a PreScam case (40 s):** point to the stage list, the risk line and the moment the action changes.
3. **Play a normal chat (15 s):** nothing fires.
4. **Show a missed case (15 s):** say what the system gets wrong.
5. **Results (20 s):** our model against the turn-position baseline, then the policy table.
6. **Close (10 s):** download the evidence file.

## Likely questions

**Is this new?** Predicting the final stage isn't; the PreScam authors did that. Our addition is the intervention policy and its trade-off between warning in time and interrupting people.

**Is the data real?** It comes from real victim reports that LLMs turned into structured conversations. These are not raw chat logs.

**Why no deep learning?** In the PreScam paper, TF-IDF with logistic regression scored a higher AUC than the LSTM (81.1 against 79.5). Ours is small, quick to run and needs no GPU.

**Can a normal chat score high?** Yes, because the model saw only scams. That's why the policy also needs a harm signal in the text.

**How is it private?** It can run entirely on the user's device and saves no conversation text.
