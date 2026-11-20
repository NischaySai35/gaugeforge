# GaugeForge

**A benchmark factory for the AI reading analog gauges on industrial inspection rounds.**

![Eight verified GaugeForge examples showing pressure and temperature dials, instrument panels, camera effects and an LCD](examples/hero.png)

Built by **Magneto — Nischay Sai D R** for the Innodata AI Hackathon, Track 2 · Visual Task Factory.

An inspection robot can pass a pressure dial without touching it. If its vision model reads a red-zone needle as safe, an operator may miss an overpressure alarm. GaugeForge generates repeatable scenes for testing that failure mode alongside ordinary reading errors. Tilt, glare, motion blur, low light, occlusion, clutter and drag pointers simulate common camera challenges. Reverse scales, mixed units and digital readouts add instrument-specific challenges.

## Quickstart

From the repository root with Python 3.10 or later:

```sh
python -m pip install -e .
gaugeforge demo
streamlit run app/dashboard.py
```

Open the local URL printed by Streamlit. **Generate** lets you change the camera or generate a verified batch. **Model Arena** shows individual replies and how they scored. **Results** shows accuracy by difficulty, missed alarms and the failure gallery. The demo generates 60 accepted tasks and scores 180 image-only mock replies. The studio also includes a bundled 24-task mock run for immediate exploration.

## How the answer key is verified

- **Visual evidence.** Questions identify a target or operation. The needle, scale, red boundary, marker or LCD value must be read from the image.
- **Deterministic reference.** A seeded NumPy sampler produces the gauge values and scales. Pillow renders the specification. The oracle computes the answer and tolerance from that same specification using arithmetic.
- **Independent validation.** OpenCV estimates needle angle from pixels without access to the true angle, then compares it to the rendered angle. The pipeline checks the clean dial and the augmented image. It rejects samples with occluded evidence, compressed ticks, insufficient contrast or ambiguous thresholds. The dataset manifest records attempts and rejections by difficulty.
- **Automatic scoring.** Numeric answers use a half-minor-tick tolerance in the requested unit. Boolean and gauge ID answers use exact matches after parsing. Real and mock adapters receive the PNG and question. The scorer has the reference key.

| Task | Example | Expected form |
|---|---|---|
| Exact reading | What value does the main needle show in bar? | `6.2` |
| Red-zone check | Is the main needle in the red danger zone? | `YES` |
| Panel comparison | Which gauge is closest to the start of its red zone as a fraction of its scale? | `G2` |
| Setpoint delta | In psi, what is the main reading minus the orange setpoint? | `-4` |
| Unit conversion | Report the main needle reading in kPa. | `620` |
| Display agreement | Does the digital display agree with the dial within one minor tick? | `NO` |

## Evaluate image-capable models

Install the optional clients and copy [`.env.example`](.env.example) to `.env`. Fill in the keys for the providers you intend to use. Edit [`config.yaml`](config.yaml) to set model defaults and optional cost rates, or pass explicit `provider:model` IDs.

```sh
python -m pip install -e ".[api]"
gaugeforge generate --n 500 --seed 42 --difficulty 1-5 --types all --out data/run1
gaugeforge validate data/run1
gaugeforge evaluate data/run1 --models openai,gemini,anthropic --limit 200 --concurrency 4 --out outputs/run1
gaugeforge report outputs/run1
```

An OpenAI-compatible server can evaluate an open VLM. Set `OPEN_VLM_BASE_URL` and run `gaugeforge evaluate data/run1 --models open:<served-model>`. The CLI skips providers with missing credentials, limits concurrent requests and caches successful replies by image, prompt and model. The report includes CSV, JSON, interactive HTML charts and 12 failure examples. Provider usage is logged when returned. Cost estimates use the rates you supply. [vLLM server documentation](https://docs.vllm.ai/en/latest/serving/online_serving/openai_compatible_server/)

### Frontier and open-model results

| Provider | Model | Tasks | Accuracy | Safety misses / red cases |
|---|---|---:|---:|---:|
| OpenAI | Pending evaluation | — | — | — |
| Gemini | Pending evaluation | — | — | — |
| Anthropic | Pending evaluation | — | — | — |
| Open VLM | Pending evaluation | — | — | — |

A **safety miss** is a reply parsed as safe on a red-zone task whose reference is in-red. The denominator is all evaluated in-red red-zone tasks. The scorecard reports red detection, unparseable replies and provider errors alongside this metric.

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
| [examples/](examples/) | 24 verified task packages and a bundled mock run |
| [tests/](tests/) | Determinism, scoring, validation and end-to-end CLI tests |
| [docs/](docs/) | [Methodology](docs/methodology.md) and [task definitions](docs/task_types.md) |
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
