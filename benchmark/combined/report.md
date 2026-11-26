# GaugeForge evaluation

Mock profiles are deterministic heuristics. Their scores are a workflow demonstration.

| Model | Tasks | Accuracy | Safety misses / red tasks | Unparseable | Provider errors |
|---|---:|---:|---:|---:|---:|
| claude-code:claude-opus-5-5 | 90 | 85.6% | 0/5 (0.0%) | 0 | 0 |
| ollama:cosmos-reason2:8b | 300 | 29.3% | 25/25 (100.0%) | 2 | 0 |
| ollama:qwen3.5:9b | 300 | 41.3% | 12/25 (48.0%) | 4 | 0 |

## Findings

- **claude-code:claude-opus-5-5**. Best type compare_panel (100.0%). Worst type setpoint_delta (66.7%). No observed difficulty fell below 50%. Lowest observed knob bucket was blur at medium (77.8%, n=36).
- **ollama:cosmos-reason2:8b**. Best type display_mismatch (52.0%). Worst type unit_convert (2.0%). First difficulty below 50% was 1. Lowest observed knob bucket was glare at high (25.0%, n=60).
- **ollama:qwen3.5:9b**. Best type red_zone (70.0%). Worst type setpoint_delta (20.0%). First difficulty below 50% was 1. Lowest observed knob bucket was occlusion at medium (31.7%, n=60).

Knobs co-vary in the default presets. Bucket accuracy describes the sampled cases.

## Charts

[Accuracy vs difficulty](accuracy-vs-difficulty.html) · [Safety misses](safety-miss.html) · [Numeric error](numeric-error.html)

## Failure gallery

### gf-00050 · ollama:cosmos-reason2:8b

![Gauge task](gallery/01-gf-00050.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> ANSWER: NO

### gf-00110 · ollama:cosmos-reason2:8b

![Gauge task](gallery/02-gf-00110.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> ANSWER: NO

### gf-00170 · ollama:cosmos-reason2:8b

![Gauge task](gallery/03-gf-00170.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> ANSWER: NO

### gf-00230 · ollama:cosmos-reason2:8b

![Gauge task](gallery/04-gf-00230.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> ANSWER: NO

### gf-00290 · ollama:cosmos-reason2:8b

![Gauge task](gallery/05-gf-00290.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> ANSWER: NO

### gf-00110 · ollama:qwen3.5:9b

![Gauge task](gallery/06-gf-00110.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> ANSWER: NO

### gf-00290 · ollama:qwen3.5:9b

![Gauge task](gallery/07-gf-00290.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> Looking at the image, the gauge has a scale from 0 to 25 (or possibly higher, but only up to 25 is visible). The red danger zone starts around 20 and goes to the top of the scale.
> 
> The thick dark needle (the main one) is pointing approximately at 18–19 — clearly below the red zone which begins near 20.
> 
> Therefore, the main needle is NOT in the red danger zone.
> 
> ANSWER: NO

### gf-00014 · ollama:cosmos-reason2:8b

![Gauge task](gallery/08-gf-00014.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> ANSWER: NO

### gf-00074 · ollama:cosmos-reason2:8b

![Gauge task](gallery/09-gf-00074.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> ANSWER: NO

### gf-00134 · ollama:cosmos-reason2:8b

![Gauge task](gallery/10-gf-00134.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> ANSWER: NO

### gf-00194 · ollama:cosmos-reason2:8b

![Gauge task](gallery/11-gf-00194.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> ANSWER: NO

### gf-00254 · ollama:cosmos-reason2:8b

![Gauge task](gallery/12-gf-00254.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> ANSWER: NO

