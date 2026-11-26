# Validation evidence

Everything in this folder can be regenerated with the commands shown. Summary:

| Check | Result | Evidence |
|---|---|---|
| Unit and integration tests | 35 passed on Windows and in the Linux Docker image | [pytest_windows.log](pytest_windows.log), [docker_check.log](docker_check.log) |
| Benchmark replay (`gaugeforge validate benchmark/data`) | 300/300 tasks re-rendered pixel-identical; answers, questions and OpenCV checks recomputed and matched | [validate_benchmark_windows.log](validate_benchmark_windows.log), [docker_check.log](docker_check.log) |
| Mutation testing | **16/16 mutants killed** after round 2; round 1 killed 13/16 | [mutation_report.md](mutation_report.md), [mutation_round1_before_fixes.txt](mutation_round1_before_fixes.txt) |
| Solvability filter | 318 of 618 candidates rejected; 80% rejected at level 5 | Table below |
| Model evaluation | 3 models; every reply published verbatim and machine-scored | [../../benchmark/RESULTS.md](../../benchmark/RESULTS.md) |

## How a reference answer is protected

1. **Math key.** `oracle.py` computes every answer from the sampled spec. It never sees pixels or model replies.
2. **Pixel cross-check.** An OpenCV ray detector reads the needle angle from the rendered pixels without seeing the stored angle. It must agree within 2° on the clean dial, and within min(3.5°, 0.48 minor tick) after the camera effects are undone.
3. **Solvability filter.** Candidates whose evidence is damaged are discarded and re-sampled. That covers an occluded needle, occluded labels or markers, tick spacing under 4 px, low LCD contrast, a needle near the red boundary, and panel winners that are too close to call.
4. **Replay audit.** `gaugeforge validate` re-generates each task from its seed and checks four things: the saved PNG matches its recorded SHA-256, the re-rendered pixels match exactly, the answer, tolerance, question and explanation are recomputed identically, and the OpenCV checks still pass.
5. **Scoring.** The scorer parses each reply and compares it with the key, using a half-minor-tick tolerance for numbers and exact matches for YES/NO and gauge IDs. Unparseable replies count as wrong and are reported separately.

## Solvability filter: benchmark/data (seed 2026)

| Level | Candidates | Rejected | Rate |
|---:|---:|---:|---:|
| 1 | 64 | 4 | 6% |
| 2 | 60 | 0 | 0% |
| 3 | 74 | 14 | 19% |
| 4 | 115 | 55 | 48% |
| 5 | 305 | 245 | 80% |

| Rejection reason | Count |
|---|---:|
| Needle not recoverable after camera effects (all gauges) | 424 |
| Panel winner ambiguous at half-tick precision | 46 |
| Scale or LCD text occluded | 22 |
| Needle occluded | 11 |
| Threshold marker occluded | 11 |
| LCD contrast too low | 2 |

A rejected candidate can have more than one reason, so the counts add up to more than 318.

## Mutation testing

`python scripts/mutation_test.py` copies the package to a temporary folder, plants one bug, and runs `pytest` and `gaugeforge validate examples/tasks` on the copy. The 16 mutants cover the answer key (unit factor, comparison direction, tolerance, panel winner, delta sign, display threshold, angle direction), the scorer, the parser, the renderer, and the validator's own filters.

**Round 1: 13/16 killed.** Three bugs went undetected:
- The display-agreement threshold widened to two ticks. The generator only produces 0.5- and 2.5-tick mismatches, so the stored answers did not change.
- The parser took the first `ANSWER:` line instead of the last one.
- The red-boundary ambiguity filter was disabled.

**Fix.** We added three targeted tests: the boundary at 1 and 1.5 ticks, a reply with two `ANSWER:` lines, and a needle half a tick from the red boundary.

**Round 2: 16/16 killed.**

## Manual fixes and failure cases (documented)

| Issue | Where it showed | Fix |
|---|---|---|
| `validate` failed for all 24 examples inside Docker with "image hash or deterministic replay differs" | First Linux run | We measured the drift: every pixel was identical, and only the zlib-compressed PNG bytes differed between the Windows and Linux builds. Replay now compares decoded pixels, and the SHA-256 is still checked against the saved file. A new test confirms that recompressed PNGs pass and that a single changed pixel fails. |
| Ollama models are slow to swap on an 8 GB GPU | Running two models at once | Models are evaluated one after another with `--concurrency 1`. |
| Qwen 3.5 spends many tokens on hidden reasoning | Probe run | The adapter sets `think: false`, with greedy decoding. |
| Qwen's first pass had 39 unparseable replies, 37 of them on panel comparisons | Qwen run 1 | Its visible step-by-step working hit our 1,024-token cap before it wrote `ANSWER:`, so this was our harness's fault, not the model's. We raised the cap to 4,096 and cleared the 61 replies that hit the cap plus 1 HTTP error from the cache, then reran. With greedy decoding, every other reply is unchanged. Run 1 is archived in [qwen_run1_truncated/](qwen_run1_truncated/). |
| 3 surviving mutants | Mutation round 1 | Tests added (see above). |

No task package, answer or model reply was edited by hand.
