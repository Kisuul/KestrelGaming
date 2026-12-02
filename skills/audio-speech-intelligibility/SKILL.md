---
name: audio-speech-intelligibility
description: Measure recoverable speech in a declared condition. Use for listening tests, recognizer word error rate, speech transmission index, and matched clean and degraded speech.
---

# Speech intelligibility

1. **Define the decision.** Name
   the speech, language, condition,
   and recovery task. Choose evidence
   from listener responses, recognizer
   errors, or a qualified predictor.
   [Evidence and conditions](references/SPEECH_INTELLIGIBILITY_CONTRACT.md#evidence-and-conditions)
2. **Match the support.** Match
   utterance IDs, taps, and clocks.
   Check delay and drift. Keep the
   target transcript, observed support,
   and exclusion reasons.
   [Paired support](references/SPEECH_INTELLIGIBILITY_CONTRACT.md#paired-support)
3. **Score the responses.** Use the
   declared listener rubric or recognizer
   policy. For word error rate, align
   each transcript pair and pool its
   counts within the condition.
   [Word error rate](references/SPEECH_INTELLIGIBILITY_CONTRACT.md#word-error-rate)
4. **Check predictor eligibility.**
   Use the named STI method or
   STOI implementation. Check path
   conditions, preprocessing, and
   support before interpreting the score.
   [Prediction methods](references/SPEECH_INTELLIGIBILITY_CONTRACT.md#prediction-methods)
5. **Report the evidence.** Give the
   metric, support, counts, and
   uncertainty by condition. Use the
   fixtures to check the arithmetic.
   [Validation cases](references/VALIDATION_CASES.md)

Use [loopback latency](../audio-loopback-latency/SKILL.md)
for measured cross-tap delay.
Use [voice activity](../audio-voice-activity/SKILL.md)
to qualify speech coverage.
[Offline reference](references/SPEECH_INTELLIGIBILITY_CONTRACT.md#offline-reference)
