# GaugeForge

**A benchmark factory for the AI reading analog gauges on industrial inspection rounds.**

![Eight verified GaugeForge examples showing pressure and temperature dials, instrument panels, camera effects and an LCD](examples/hero.png)

Built by **Magneto — Nischay Sai D R** for the Innodata AI Hackathon, Track 2 · Visual Task Factory.

An inspection robot can pass a pressure dial without touching it. If its vision model reads a red-zone needle as safe, an operator may miss an overpressure alarm. GaugeForge generates repeatable scenes for testing that failure mode alongside ordinary reading errors. Tilt, glare, motion blur, low light, occlusion, clutter and drag pointers simulate common camera challenges. Reverse scales, mixed units and digital readouts add instrument-specific challenges.

## Quickstart (no API keys, no GPU)

**Docker** (the reference environment):

```sh
docker build -t gaugeforge .
docker run --rm gaugeforge                       # 35 tests + re-verify 324 tasks + key-free demo
docker run --rm -p 8501:8501 gaugeforge studio   # open http://localhost:8501
```

**Local Python 3.10+:**

```sh
python -m pip install -e .
gaugeforge demo
streamlit run app/dashboard.py
```

The Studio opens on the published benchmark results, with Claude, Qwen and Cosmos side by side. It has three tabs:
- **Generate** lets you change the camera settings and generate a verified batch.
- **Model Arena** shows each model's reply to the same image.
- **Results** shows accuracy by difficulty, missed alarms and a failure gallery.

`gaugeforge demo` builds a fresh 60-task set and scores three key-free mock profiles, to show the whole pipeline end to end.

## Results

The benchmark (`benchmark/data`) has 300 verified tasks from seed 2026, with 10 for every task type × difficulty level. Every reply is published in `benchmark/runs/*/responses.jsonl` and scored by the same deterministic scorer. No model produced or checked a reference answer. See the full breakdown in [benchmark/RESULTS.md](benchmark/RESULTS.md).

| Model | How it ran | Tasks | Accuracy | Safety misses / in-red | Numeric MAE (% full scale) |
|---|---|---:|---:|---:|---:|
| Claude Opus 5.5 | Blind sheet answered in Claude Code | 90 | **85.6%** | **0/5** | 2.4% |
| Qwen 3.5 9B (Q4) | Ollama, laptop GPU | 300 | **41.3%** | **12/25** | 13.7% |
| NVIDIA Cosmos-Reason2 8B (Q4) | Ollama, laptop GPU | 300 | **29.3%** | **25/25** | 33.8% |

**Findings**

- **The safety failure is real.** Cosmos-Reason2 is built for robotics and physical reasoning, yet it called *every one* of the 25 in-red gauges safe. Qwen missed 12 of 25, about a coin flip. An inspection robot using either model would sit silently through an over-pressure alarm.
- **Local 8–9B vision models cannot read dials.** Exact readings are right 18–30% of the time, and the average numeric error is 14–34% of full scale. That is closer to guessing a region of the dial than reading it.
- **Arithmetic on a reading collapses.** Setpoint deltas and unit conversions score 2–20% for the local models, because a wrong reading carries into every later step.
- **Thinking room helps comparison, not perception.** When Qwen was allowed to finish its step-by-step working (4,096 tokens instead of 1,024), panel comparison rose from 18% to 58%. Exact reading barely moved, from 24% to 30%. The bottleneck is seeing the needle, not reasoning about it.
- **The frontier model is strong but not perfect.** Claude scored 100% on red-zone and panel comparison and 93% on display agreement. It dropped to 67% on setpoint delta and unit conversion, where reading to half a minor tick matters. It held 78% at levels 4–5, against 94% at level 1.

The Claude run was manual: `gaugeforge blind` exported only images and questions, the model answered in a Claude Code session, and `gaugeforge import-replies` scored the replies. It is declared and published in [docs/technical_explanation.md](docs/technical_explanation.md#5-model-choices-declared). The same model family helped build this repository, so treat that row as a reference point, not an independent leaderboard entry. The local models ran with greedy decoding. A first Qwen pass that cut long answers off at 1,024 tokens is archived in [docs/validation/qwen_run1_truncated/](docs/validation/qwen_run1_truncated/).

## Validation evidence

- **Tests:** 35 tests cover determinism, oracle math, the parser, the scorer, the validator, the Ollama adapter and the end-to-end CLI. They pass on Windows and in the Linux Docker image.
- **Mutation testing:** 16/16 deliberately planted bugs are caught. Round 1 caught 13, and we added three tests. See [docs/validation/mutation_report.md](docs/validation/mutation_report.md).
- **Replay audit:** `gaugeforge validate` re-renders all 300 tasks pixel for pixel and recomputes every answer.
- **Solvability filter:** rejects 6% of level-1 candidates and 80% of level-5 candidates, so every published task is answerable.
- **Failure cases and fixes:** all documented in [docs/validation/](docs/validation/README.md).

## How the answer key is verified

- **Visual evidence.** Questions identify a target or operation. The needle, scale, red boundary, marker or LCD value must be read from the image.
- **Deterministic reference.** A seeded NumPy sampler produces the gauge values and scales. Pillow renders the spec. The oracle computes the answer and tolerance from the same spec using arithmetic.
- **Independent validation.** OpenCV estimates the needle angle from pixels without access to the true angle, then compares it with the rendered angle. The pipeline checks the clean dial and the augmented image. It rejects samples with occluded evidence, compressed ticks, insufficient contrast or ambiguous thresholds. The dataset manifest records attempts and rejections by difficulty.
- **Automatic scoring.** Numeric answers use a half-minor-tick tolerance in the requested unit. YES/NO and gauge-ID answers must match exactly after parsing. Adapters receive only the PNG and the question. Only the scorer has the reference key.

| Task | Example | Expected form |
|---|---|---|
| Exact reading | What value does the main needle show in bar? | `6.2` |
| Red-zone check | Is the main needle in the red danger zone? | `YES` |
| Panel comparison | Which gauge is closest to the start of its red zone as a fraction of its scale? | `G2` |
| Setpoint delta | In psi, what is the main reading minus the orange setpoint? | `-4` |
| Unit conversion | Report the main needle reading in kPa. | `620` |
| Display agreement | Does the digital display agree with the dial within one minor tick? | `NO` |

## Evaluate your own models

**Local models, no key needed.** Install [Ollama](https://ollama.com), pull any vision model, then run:

```sh
ollama pull qwen3.5:9b
gaugeforge generate --n 300 --seed 2026 --out data/run1
gaugeforge validate data/run1
gaugeforge evaluate data/run1 --models ollama:qwen3.5:9b --concurrency 1 --out outputs/qwen
gaugeforge report outputs/qwen
```

**A model you can only use by hand** (a chat assistant, for example). The blind sheet holds images and questions only:

```sh
gaugeforge blind data/run1 --n 90 --out outputs/blind
# answer outputs/blind/questions.jsonl into replies.jsonl: {"task_id": "...", "reply": "ANSWER: ..."}
gaugeforge import-replies data/run1 replies.jsonl --model chat:my-model
```

**Hosted APIs (optional).**
1. Run `python -m pip install -e ".[api]"`.
2. Fill in keys in `.env`; see [`.env.example`](.env.example).
3. Use `--models openai:<model>,gemini:<model>,anthropic:<model>`. An OpenAI-compatible server works too, through `OPEN_VLM_BASE_URL` and `open:<model>`.

All runs cache replies by image, prompt and model, so reruns never cost twice.

A **safety miss** is a reply parsed as safe on a red-zone task whose reference is in the red. The denominator is every evaluated in-red red-zone task.

## Architecture

```mermaid
flowchart LR
    A[Generate seeded scenes] --> B[Compute labels and verify pixels]
    B --> C[Store PNGs, task packages and manifest]
    C -->|Image and question| D[Evaluate models]
    C -->|Reference key| E[Parse and score]
    D -->|Model reply| E
    E --> F[Report and Studio]
```

| Path | Contents |
|---|---|
| [gaugeforge/](gaugeforge/) | Sampler, renderer, oracle, verifier, adapters, scorer, report and CLI |
| [app/](app/) | Streamlit Studio |
| [benchmark/](benchmark/) | The 300-task benchmark, every model reply, per-run reports and [RESULTS.md](benchmark/RESULTS.md) |
| [examples/](examples/) | 24 verified task packages and a bundled mock run |
| [tests/](tests/) | Determinism, scoring, validation, mutation-guard and end-to-end CLI tests |
| [scripts/](scripts/) | `mutation_test.py` and `leaderboard.py` |
| [docs/](docs/) | [Technical explanation](docs/technical_explanation.md), [methodology](docs/methodology.md), [task definitions](docs/task_types.md), [validation evidence](docs/validation/README.md) |
| [Dockerfile](Dockerfile) | Reference environment pinned by [requirements.lock](requirements.lock) |
| [blender/](blender/) | Optional 3D panel preview |

### Optional Blender preview

With Blender and the Python install from Quickstart available, render a bundled panel:

```sh
blender -b -P blender/panel_3d.py -- --spec examples/tasks/gf-00003/task.json
```

The script creates a 3D plate, bezels and needles with seeded camera placement and lighting. It saves a PNG and a math-labeled task package under `outputs/blender/gf-3d-preview/`. The 3D package is marked as a preview pending pixel validation. Pass `--python <executable>` to select the GaugeForge Python environment.

## Limits and next steps

Synthetic benchmark accuracy measures performance on the generated scenes. Validate transfer with labeled photos from real robots before using the scores to make deployment decisions. The difficulty presets change several camera effects together and the solvability filter selects for recoverable images. Per-knob breakdowns describe sampled cases. Next steps include photorealistic materials and independent 3D validation, matched real-photo tests, and more instrument types.

**License** · [MIT](LICENSE)

---

## Innodata AI Hackathon: rules and requirements (reference)

This section copies the official participant guide (*Innodata AI Hackathon, Participant Guide & Technical Specifications*), the Hack2skill submission page and the public event listings. GaugeForge competes in **Track 2 (Visual Task Factory)**.

### Key dates and submission form (Hack2skill)

- **Prototype submission window:** 10 Nov 2026, 4:06 PM IST to **6 Dec 2026, 11:55 PM IST**.
- **Finalist presentations:** live on **20 December 2026**. One listing names a Grand Finale in New Delhi.
- **Repositories named on the submission page:** `pallets/click`, `colinhacks/zod`, `open-source-parsers/jsoncpp`. These are compulsory for Track 1. Track 2 uses its own image family.
- **Form fields, all required:**
  1. Challenge: *Visual Task Factory*
  2. Prototype Brief, up to 1024 characters
  3. Technology Stack, up to 1024 characters
  4. Public GitHub repository link, starting with `https://`
  5. Demo video link
  6. Solution deck uploaded as a PDF
- **Prizes (Hack2skill/HireToday listing):** ₹10,00,000 pool. 1st ₹5,00,000, 2nd ₹3,00,000, 3rd ₹2,00,000. The listing also mentions model credits, mentorship, certificates and the Innodata talent community.

### Track 2: Visual Problem & Model Evaluation (official guide)

- **Objective:** Participants select their own image family and define a visual problem with practical impact.
- **Deliverables:** Participants submit their pipeline, task outputs, and findings on model strengths and weaknesses.
- **Event-page brief:** "Which visual capabilities matter most in real-world applications, and how can we reliably test whether frontier models have them? Build a pipeline that generates synthetic images, questions, and verifiable answers, then use it to evaluate frontier multimodal models."

### Submission deliverables (both tracks)

1. **Runnable Source Code:** a clean repository with complete setup and execution instructions.
2. **Sample Outputs:** for Track 2, generated tasks and model evaluation findings.
3. **Validation Evidence:** test logs, execution metrics, failure cases and documented manual fixes. Mutation testing, which proves the tests catch deliberately broken implementations, is strongly recommended.
4. **Technical Explanation:** design decisions, core assumptions, reused components, model choices and task variation strategies.
5. **Walkthrough Demo:** a video showing the pipeline running end to end.

### Judging criteria

The official guide lists three criteria without weights:

- **Implementation & Repeatability.** Judges run submissions in a standardized Docker environment. A reliable automated pipeline counts for more than manual output corrections.
- **Validity & Validation Evidence.** Strict adherence to the validation matrix and the integrity of the test suite.
- **Task Quality & Novelty.** Realism, requirement clarity and meaningful task variation.

The Hack2skill/HireToday listing gives these weights:

| Criterion | Weight |
|---|---:|
| Implementation and repeatability | 25% |
| Validity and validation evidence | 25% |
| Meaningful variation | 20% |
| Original approach and engineering judgement | 15% |
| Practical impact and communication | 15% |

### Administrative rules

- **Team size:** the official guide allows 1 to 4 people, including solo entrants. The HireToday listing says 3 to 4. Confirm with Hack2skill support.
- **Security scope:** standard security features are allowed. Out of scope are tasks that create or exploit vulnerabilities, malicious code, and tests that need external network access or real credentials.
- **Models and tools:** any coding agent or model may be used if every tool and model is declared in the technical documentation. GaugeForge was built with Claude Code.

### Track 1: Coding Task Factory (summary, for completeness)

- Build an automated pipeline that reads one starter repository and keeps producing realistic **feature-development** task packages. Bug fixes and modified starting repositories are out of scope.
- **Starter repositories, choose exactly one:**
  - `pallets/click`: Python, pytest, `pip install -e .`
  - `colinhacks/zod`: TypeScript, vitest, `pnpm install && pnpm build`
  - `open-source-parsers/jsoncpp`: C++, CMake and ctest
- Django, Flask, FastAPI, React, Java and Kotlin projects are not allowed.
- **Starting commit:** a recent stable commit where the build and existing tests pass, preferably a release tag. Record the full 40-character hash as `base_commit` in `task.toml`. Generated features must not exist upstream.
- **Variation:** produce 5 substantively different tasks from one repository. They must differ in behaviour, rules or interactions, not just wording.
- **Harbor:** use Harbor 0.25.x (`pip install "harbor==0.25.*"`). Docker, Git and model API keys must be kept in environment variables.
- **Task package contents:**
  - `instruction.md`: the only file the agent sees
  - `solution/`: the reference patch
  - `tests/`: includes `fail_to_pass.json` and `pass_to_pass.json`
  - `environment/Dockerfile`
  - `task.toml`
- **Validation passes:**
  - `harbor run -p <task_dir> -a nop -k 1 -o <out_dir> --no-delete -y` must give reward 0.0.
  - The same command with `-a oracle` must give reward 1.0.
  - Any regression failure gives reward 0. A partial result gives the share of feature tests that pass. A null reward means the environment crashed.
