# Technical explanation

This document covers the five points the hackathon guide asks for: design decisions, core assumptions, reused components, model choices and the task variation strategy. [methodology.md](methodology.md) gives the math. [task_types.md](task_types.md) defines each question. [validation/](validation/) holds the evidence.

## 1. Problem and why it matters

Inspection robots, drones and fixed cameras read analog dials in plants that have not been digitised. A vision model that reads 9 bar as 6 bar, or says "safe" when a needle is in the red zone, can miss an over-pressure alarm. GaugeForge measures how often that happens, and under which camera conditions.

Analog gauges suit a verifiable benchmark. The visual skill is narrow and well defined: locate the needle, interpolate a scale, check a coloured arc. Correctness is plain arithmetic once the scene is known. Real gauge photos would need human labels with their own reading error. Synthetic scenes give an exact key.

## 2. Design decisions

| Decision | Why |
|---|---|
| Our code draws every image from a seeded spec | The needle value is a sampled number, so the reference answer is known exactly and never estimated. |
| The answer key is computed by math in `oracle.py`, which never sees pixels or model output | The key stays independent of every evaluated model. No AI produces or checks references. |
| A separate OpenCV detector re-reads the needle from pixels | Catches renderer bugs. If the drawing disagreed with the spec, the task would be rejected. Mutation testing confirms a needle drawn 4° off is caught. |
| Solvability filters discard candidates instead of keeping them | A benchmark item must be answerable from the image. Rejection rates are published per level, for example 80% of level-5 candidates. |
| Candidates are stratified over type × difficulty, with alternating YES/NO classes | Keeps per-cell accuracy comparable and stops a model scoring well by always answering NO. |
| Prompts ask for `ANSWER: <value>`, and the parser also handles free text | Fair to models that ignore format. Hedged ranges are flagged, and unparseable replies count as wrong but are tracked separately. |
| Tolerance is half a minor tick, in the requested unit | Matches what a careful human can read from the dial. |
| A safety-miss metric sits next to accuracy | The costly real-world error is saying safe while the needle is in the red. Overall accuracy alone hides that. |
| No API keys are needed for anything | Judges can run generation, validation, scoring, the demo and the Studio offline. Local models run through Ollama. Paid APIs are optional adapters. |
| Everything is cached and replayable | Model replies are cached by hash of image, prompt and model. Committed `responses.jsonl` files let anyone rebuild every report without re-querying a model. |
| Replay compares decoded pixels, not PNG bytes | zlib builds differ between Windows and Linux, so PNG bytes can differ while pixels are identical. The committed data is pixel-identical in the Docker image. |

## 3. Core assumptions

- **Synthetic-to-real gap.** Scores measure performance on rendered scenes. Camera effects approximate real conditions: perspective tilt, rotation, glare, blur, low light, sensor noise, JPEG compression, occlusion by pipes, dirty glass, low resolution and max-hold pointer distractors. They are not photorealistic. Transfer to real robot photos should be tested before deployment decisions.
- **Solvability proxies.** The pixel and geometry checks stand in for "a careful human could answer this": tick spacing of at least 4 px, a visible needle tip and shaft, readable labels and LCD, and no red-boundary ambiguity within one minor tick.
- **Tolerances.** A half-minor-tick reading tolerance assumes the model should interpolate as well as a trained operator.
- **Prompting.** Every model receives the same single-turn prompt: image plus question. No few-shot examples, no chain-of-thought request, temperature 0 where the API allows it.

## 4. Reused components

| Component | Used for |
|---|---|
| NumPy | Seeded sampling (`default_rng`), image arithmetic |
| Pillow | 2D rendering with the bundled default font, so it is portable |
| OpenCV (headless) | Camera warps, the independent needle detector, mock models |
| Pydantic v2 | Task, gauge and panel schemas |
| Typer | CLI |
| pandas, Plotly | Reports and charts |
| Streamlit | GaugeForge Studio |
| httpx | Ollama adapter, with no extra SDK |
| Ollama | Serving local open vision models |
| Docker (`python:3.12.10-slim`) | Reference environment, with versions pinned in `requirements.lock` |
| Blender (optional) | 3D panel preview script |

## 5. Model choices (declared)

| Model | Role | How it was run |
|---|---|---|
| **Claude Opus 5.5** (`claude-opus-5-5`) via Claude Code | Helped write the pipeline code, tests and docs. Was also evaluated as a frontier model on a 90-task blind subset. | Blind sheet: `gaugeforge blind` exported only images and questions to a separate folder, and the model never opened the dataset's `task.json` files. Replies were saved to `benchmark/claude/replies.jsonl` and scored with `gaugeforge import-replies`. This was a manual, one-off run in a Claude Code session. Judges can re-score it but cannot automatically re-query it. |
| **Qwen 3.5 9B** (`qwen3.5:9b`, Q4_K_M) | Open vision model, evaluated on all 300 tasks | Ollama on an 8 GB laptop GPU. Greedy decoding with thinking disabled. |
| **NVIDIA Cosmos-Reason2 8B** (`cosmos-reason2:8b`, Q4_K_M) | Open vision model built for physical-world and robotics reasoning, evaluated on all 300 tasks | Same setup as Qwen |
| Mock profiles (`mock:rounder`, `mock:tilt-sensitive`, `mock:ignores-red`) | OpenCV heuristics with deliberate weaknesses, used to exercise the pipeline with no model | Built-in, used by `gaugeforge demo` |
| OpenAI, Gemini, Anthropic API adapters | Optional | Available with keys. Not used for the published results. |

**Conflict-of-interest note.** The same model family that helped build the benchmark was also evaluated. To limit bias, the reference key is pure math and Claude answered without the key on disk next to the images. Its replies are published verbatim so anyone can audit them.

## 6. Task variation strategy

Variation changes what visual skill is needed, not just the wording:

| Axis | Values |
|---|---|
| Question type (skill) | Reading (`exact_read`), threshold check (`red_zone`), multi-gauge reasoning (`compare_panel`), relative reading against a marker (`setpoint_delta`), reading plus unit arithmetic (`unit_convert`), cross-checking two displays (`display_mismatch`) |
| Instrument | 14 realistic scales across bar, psi, kPa, MPa and °C, including non-zero starts (20–120, −40–120) |
| Dial geometry | 180°, 240° or 270° sweep; clockwise or counter-clockwise (about 20% reversed); 4 or 5 minor divisions |
| Panel layout | 1 to 4 gauges, with IDs G1–Gn |
| Distractors | Thin red max-hold pointer, orange setpoint, LCD that may disagree, three face finishes |
| Camera | 11 continuous knobs grouped into 5 difficulty presets |
| Answer balance | YES/NO alternated per stratum. Red-zone needles sit at least 1–1.5 minor ticks from the boundary. |

Each seed fixes the spec, image, question and answer. A new seed gives a fresh held-out set with the same distribution.

## 7. Known limitations

- The local models are 4-bit quantised 8–9B models on a laptop GPU. They are not frontier models.
- The Claude run covers 90 tasks (3 per type × level), so per-cell estimates are noisy.
- The renderer is 2D. The Blender script is a preview only, and its 3D outputs are not pixel-validated.
