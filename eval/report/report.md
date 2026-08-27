# Setu Eval Report

Clean vs. simulated-PSTN (8kHz, 300-3400Hz bandpass, G.711 mu-law) audio, segmented by Hindi-English code-switch density.

## Results

| Density | Condition | N | WER | Task Completion | Latency p50 | Latency p95 |
|---|---|---|---|---|---|---|
| low | clean | 16 | 80.8% | N/A | 5035ms | 50663ms |
| low | degraded | 16 | 39.6% | N/A | 4515ms | 10697ms |
| med | clean | 16 | 84.0% | N/A | 5530ms | 25945ms |
| med | degraded | 16 | 77.7% | N/A | 5581ms | 10570ms |
| high | clean | 16 | 112.5% | N/A | 10736ms | 35579ms |
| high | degraded | 16 | 91.4% | N/A | 11076ms | 69122ms |

## Interpretation

WER did not increase under simulated telephony degradation at any density level in this run — see eval/README.md for why clean-audio WER can still come out higher (short-utterance sensitivity, ASR hallucination on individual clips). The single worst-performing condition is **high density / clean** audio, at 112.5% WER and N/A task completion.

## Notes

96/96 agent calls errored (first error: `"Could not resolve authentication method. Expected one of api_key, auth_token, or credentials to be set. Or for one of the `X-Api-Key` or `Authorization` headers to be explicitly omitted"`). WER above is real ASR output regardless; task-completion and full-pipeline latency for those rows are excluded, not zeroed.