# GaugeForge evaluation

Mock profiles are deterministic heuristics. Their scores are a workflow demonstration.

| Model | Tasks | Accuracy | Safety misses / red tasks | Unparseable | Provider errors |
|---|---:|---:|---:|---:|---:|
| ollama:qwen3.5:9b | 300 | 41.3% | 12/25 (48.0%) | 4 | 0 |

## Findings

- **ollama:qwen3.5:9b**. Best type red_zone (70.0%). Worst type setpoint_delta (20.0%). First difficulty below 50% was 1. Lowest observed knob bucket was occlusion at medium (31.7%, n=60).

Knobs co-vary in the default presets. Bucket accuracy describes the sampled cases.

## Charts

[Accuracy vs difficulty](accuracy-vs-difficulty.html) · [Safety misses](safety-miss.html) · [Numeric error](numeric-error.html)

## Failure gallery

### gf-00110 · ollama:qwen3.5:9b

![Gauge task](gallery/01-gf-00110.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> ANSWER: NO

### gf-00290 · ollama:qwen3.5:9b

![Gauge task](gallery/02-gf-00290.png)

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

### gf-00074 · ollama:qwen3.5:9b

![Gauge task](gallery/03-gf-00074.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> Looking at the image, the gauge has a scale from 0 to 6 bar. The red danger zone is typically marked on such gauges for high pressure — here it appears to be between approximately 4 and 5 bar (or possibly up to 6). The thick dark needle is pointing near 3–4 bar, which is outside the red zone.
> 
> Therefore, the main needle is NOT in the red danger zone.
> 
> ANSWER: NO

### gf-00194 · ollama:qwen3.5:9b

![Gauge task](gallery/04-gf-00194.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> Looking at the gauge:
> 
> - The scale goes from 0 to 1.6 MPa.
> - There is a red arc marking the “danger zone” — it starts around 1.2 and ends at 1.6.
> - The thick dark needle (the main pointer) is pointing just below 1.2, approximately at 1.1 or so.
> - Therefore, it is **not** in the red danger zone.
> 
> ANSWER: NO

### gf-00038 · ollama:qwen3.5:9b

![Gauge task](gallery/05-gf-00038.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> Looking at the gauge:
> 
> - The scale goes from 0 to 100 psi.
> - The red “danger zone” is marked on the right side of the dial, starting around 80–90 psi and going up to 100+.
> - The thick dark needle (the main pressure indicator) is pointing just past 70 psi — approximately at 72–75 psi.
> - This is well below the red zone, which begins near 80 psi.
> 
> Therefore, the main needle is **not** in the red danger zone.
> 
> ANSWER: NO

### gf-00098 · ollama:qwen3.5:9b

![Gauge task](gallery/06-gf-00098.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> Looking at the image, the main needle (thick dark one) is pointing near the 5 mark on the pressure gauge. The red danger zone starts around 5.5 and goes up to 6. Since the needle is below that threshold, it is not in the red danger zone.
> 
> ANSWER: NO

### gf-00158 · ollama:qwen3.5:9b

![Gauge task](gallery/07-gf-00158.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> Looking at the gauge:
> 
> - The scale goes from 0 to 16 bar, with markings at 0, 4, 8, 12, 16.
> - The red danger zone is typically marked near the upper end of the scale — here, it starts around 12 and goes up to 16 (or slightly beyond).
> - The thick dark needle (main pressure indicator) is pointing just below the “8” mark — approximately at 7 or 7.5 bar.
> - This is well within the green/normal operating range, far from the red zone.
> 
> Therefore, the main needle is NOT in the red danger zone.
> 
> ANSWER: NO

### gf-00278 · ollama:qwen3.5:9b

![Gauge task](gallery/08-gf-00278.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> Looking at the image, the main needle (thick dark one) is pointing to approximately 60°C on the temperature scale. The red danger zone starts around 80°C and goes up to 120°C. Since 60°C is below 80°C, the needle is not in the red danger zone.
> 
> ANSWER: NO

### gf-00002 · ollama:qwen3.5:9b

![Gauge task](gallery/09-gf-00002.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> The red danger zone on the gauge is between approximately 1.2 and 1.6 MPa. The main needle (thick dark one) is pointing near 0.8 MPa, which is well outside the red zone. Therefore, it is not in the red danger zone.
> 
> ANSWER: NO

### gf-00242 · ollama:qwen3.5:9b

![Gauge task](gallery/10-gf-00242.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> The red danger zone is on the left side of the gauge, between approximately 12 and 16 bar. The needle is pointing near the 8–9 bar mark, which is well outside the red zone. Therefore, the main needle is not in the red danger zone.
> 
> ANSWER: NO

### gf-00116 · ollama:qwen3.5:9b

![Gauge task](gallery/11-gf-00116.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> The main needle (thick dark one) is pointing near the 20 mark, which is just before the red zone that starts around 21–22 and goes to 25. Since it’s not yet in the red area, the answer is NO.
> 
> ANSWER: NO

### gf-00296 · ollama:qwen3.5:9b

![Gauge task](gallery/12-gf-00296.png)

Is the main needle in the red danger zone? Use the thick dark needle. Reply with ANSWER: <value>, using YES or NO.

**Reference** YES

**Reply**

> The main needle (thick dark one) is pointing to approximately 175 kPa, which falls within the red zone that starts at 200 kPa and goes up to 250 kPa — wait, actually, looking again: the red zone begins just after 200 kPa. The needle is between 150 and 200, closer to 200 but still below it. So it’s not in the red danger zone yet.
> 
> ANSWER: NO

