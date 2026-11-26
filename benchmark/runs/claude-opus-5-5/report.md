# GaugeForge evaluation

Mock profiles are deterministic heuristics. Their scores are a workflow demonstration.

| Model | Tasks | Accuracy | Safety misses / red tasks | Unparseable | Provider errors |
|---|---:|---:|---:|---:|---:|
| claude-code:claude-opus-5-5 | 90 | 85.6% | 0/5 (0.0%) | 0 | 0 |

## Findings

- **claude-code:claude-opus-5-5**. Best type compare_panel (100.0%). Worst type setpoint_delta (66.7%). No observed difficulty fell below 50%. Lowest observed knob bucket was blur at medium (77.8%, n=36).

Knobs co-vary in the default presets. Bucket accuracy describes the sampled cases.

## Charts

[Accuracy vs difficulty](accuracy-vs-difficulty.html) · [Safety misses](safety-miss.html) · [Numeric error](numeric-error.html)

## Failure gallery

### gf-00155 · claude-code:claude-opus-5-5

![Gauge task](gallery/01-gf-00155.png)

Report the main needle reading in kPa. Use the thick dark needle. Reply with ANSWER: <value>, using a number.

**Reference** 744.63376 kPa

**Reply**

> ANSWER: 476

### gf-00197 · claude-code:claude-opus-5-5

![Gauge task](gallery/02-gf-00197.png)

Report the main needle reading in kPa. Use the thick dark needle. Reply with ANSWER: <value>, using a number.

**Reference** 100 kPa

**Reply**

> ANSWER: 20

### gf-00125 · claude-code:claude-opus-5-5

![Gauge task](gallery/03-gf-00125.png)

Report the main needle reading in kPa. Use the thick dark needle. Reply with ANSWER: <value>, using a number.

**Reference** 560 kPa

**Reply**

> ANSWER: 500

### gf-00025 · claude-code:claude-opus-5-5

![Gauge task](gallery/04-gf-00025.png)

What value does the main needle show in °C? Use the thick dark needle. Reply with ANSWER: <value>, using a number.

**Reference** 30 °C

**Reply**

> ANSWER: 25

### gf-00029 · claude-code:claude-opus-5-5

![Gauge task](gallery/05-gf-00029.png)

Report the main needle reading in kPa. Use the thick dark needle. Reply with ANSWER: <value>, using a number.

**Reference** 90 kPa

**Reply**

> ANSWER: 110

### gf-00064 · claude-code:claude-opus-5-5

![Gauge task](gallery/06-gf-00064.png)

In °C, what is the main reading minus the orange setpoint? Use a positive value above the marker and a negative value below it. Use the thick dark needle. Reply with ANSWER: <value>, using a number.

**Reference** -48 °C

**Reply**

> ANSWER: -40

### gf-00070 · claude-code:claude-opus-5-5

![Gauge task](gallery/07-gf-00070.png)

In MPa, what is the main reading minus the orange setpoint? Use a positive value above the marker and a negative value below it. Use the thick dark needle. Reply with ANSWER: <value>, using a number.

**Reference** -0.12 MPa

**Reply**

> ANSWER: -0.08

### gf-00028 · claude-code:claude-opus-5-5

![Gauge task](gallery/08-gf-00028.png)

In bar, what is the main reading minus the orange setpoint? Use a positive value above the marker and a negative value below it. Use the thick dark needle. Reply with ANSWER: <value>, using a number.

**Reference** -3.6 bar

**Reply**

> ANSWER: -4

### gf-00046 · claude-code:claude-opus-5-5

![Gauge task](gallery/09-gf-00046.png)

In °C, what is the main reading minus the orange setpoint? Use a positive value above the marker and a negative value below it. Use the thick dark needle. Reply with ANSWER: <value>, using a number.

**Reference** 8 °C

**Reply**

> ANSWER: 14

### gf-00049 · claude-code:claude-opus-5-5

![Gauge task](gallery/10-gf-00049.png)

What value does the main needle show in bar? Use the thick dark needle. Reply with ANSWER: <value>, using a number.

**Reference** 5.3 bar

**Reply**

> ANSWER: 5.1

### gf-00202 · claude-code:claude-opus-5-5

![Gauge task](gallery/11-gf-00202.png)

In bar, what is the main reading minus the orange setpoint? Use a positive value above the marker and a negative value below it. Use the thick dark needle. Reply with ANSWER: <value>, using a number.

**Reference** 2 bar

**Reply**

> ANSWER: 2.5

### gf-00299 · claude-code:claude-opus-5-5

![Gauge task](gallery/12-gf-00299.png)

Report the main needle reading in kPa. Use the thick dark needle. Reply with ANSWER: <value>, using a number.

**Reference** 386.10639 kPa

**Reply**

> ANSWER: 369

