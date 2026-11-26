# Demo video script (about 3 minutes)

This is a walkthrough showing the pipeline running end to end, as the guide requires. Record your screen with your voice; OBS or the Windows Game Bar (Win + Alt + R) both work. Before recording:
- Open Docker Desktop.
- Run `docker build -t gaugeforge .` so the build is cached.
- Open a terminal in the repo with the font enlarged.
- Have the GitHub page open in a browser tab.

Upload the video to YouTube as **Unlisted**, or to Google Drive with "anyone with the link", and paste that link in the form.

---

### 0:00 – 0:20 · The problem

**Screen:** the GitHub README, scrolled to the hero image.

**Say:** "Inspection robots, drones and CCTV read analog pressure gauges in factories. If the AI reads a needle in the red zone as safe, nobody hears the alarm. GaugeForge is a factory that generates gauge-reading tasks with verified answers and tests vision models on them."

### 0:20 – 0:50 · Generate and verify, live

**Screen:** the terminal. Run:

```sh
gaugeforge generate --n 30 --seed 7 --out data/demo
```

**Say:** "One seed, thirty tasks. Our code draws every dial, so the correct answer comes from math, not from an AI. You can see the rejection counts. A separate OpenCV check re-reads every needle from the pixels, and any image a human couldn't answer gets thrown away. At the hardest level, most candidates are rejected."

Then run:

```sh
gaugeforge validate data/demo
```

**Say:** "Validate replays every task from its seed and recomputes every answer, pixel for pixel."

### 0:50 – 1:30 · The Studio

**Screen:** run `streamlit run app/dashboard.py`. In the **Generate** tab:
1. Pick *Red-zone check*.
2. Drag the glare and tilt sliders.
3. Point at the reference answer and the validation status.

**Say:** "Six question types, each testing a different skill: exact reading, red-zone check, comparing a panel of gauges, distance from a setpoint, unit conversion, and whether a digital display agrees with the needle. These camera sliders add tilt, glare, blur, low light, occlusion and distractor pointers."

### 1:30 – 2:15 · Results

**Screen:** the **Model Arena** tab, on the benchmark run.
1. Open a red-zone task where Cosmos says NO, ideally **gf-00116**.
2. Switch to the **Results** tab and show accuracy by difficulty and the safety-miss chart.

**Say:** "We tested three models on 300 verified tasks, with no API keys. Claude Opus 5.5 scored 85.6 percent on a blind subset. Qwen 3.5 9B, running locally, scored 41 percent. And NVIDIA Cosmos-Reason2, a model built for robotics, called all 25 red-zone gauges safe. Look at this one: a clean dial, needle at 20.5 bar, red starting at 15, and the model says it's not in the red. That's the failure GaugeForge exists to catch."

### 2:15 – 2:45 · Proof it's trustworthy

**Screen:** run `docker run --rm gaugeforge` and let it finish. Then scroll through `docs/validation/mutation_report.md`.

**Say:** "Judges can reproduce everything with one Docker command: 35 tests, a replay of all 324 committed tasks, and a demo. Mutation testing plants 16 deliberate bugs, like a wrong unit factor, a flipped comparison or a disabled filter, and the tests catch all 16."

### 2:45 – 3:00 · Close

**Screen:** the GitHub repository page.

**Say:** "GaugeForge: verified answers, real safety failures, one command. Every reply, log and result is in the repo. Thank you."

---

**Tips**
- Practise once. Keep each command's output on screen for two or three seconds.
- If the Studio is slow on first load, start it before you begin recording.
- Don't show your `.env` file or any API keys. None are needed anyway.
