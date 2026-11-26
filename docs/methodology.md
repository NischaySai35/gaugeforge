# Methodology

## Scene and reference

Each dataset starts from one NumPy seed. Candidate seeds drive pressure and temperature scales, pointer direction, scale sweep, dial finish and scene effects. Needle values are sampled at half-minor-tick increments. Tasks are allocated across selected types and difficulty levels before candidates are sampled, and each rejected candidate is replaced within the same stratum. The generator alternates positive and negative reference classes across repeated red-zone and display-agreement strata.

A value at fraction `f = (value − minimum) / (maximum − minimum)` maps to the screen angle `270° + direction × sweep × (f − 0.5)`, with clockwise direction `+1` on a screen whose y-axis points down. Numeric scoring uses half of one minor interval. Converted readings and their tolerances use the same conversion factor.

## Independent pixel checks

The validator uses OpenCV to sample rays around the known dial center. Sustained dark-blue contrast along a ray identifies the main needle independently from its stored angle. The clean estimate must agree within 2°. For the augmented image, the validator rectifies the camera transform and compares the estimated angle within the smaller of 3.5° and 0.48 minor ticks. The detector receives dial geometry and pixels. Its output is compared with the true angle after detection.

The final image must preserve at least four projected pixels between adjacent ticks. The validator checks shaft and tip visibility, obstruction of scale text and relevant markers, and LCD contrast. Red-zone boundaries are separated from the needle by more than one minor tick on levels 1–4. Level 5 permits a one-tick margin. Panel comparisons require the winning distance to clear each competitor's half-tick uncertainty. Manifest rejection figures show how many candidates each difficulty loses. The checks are geometric and photometric proxies for human solvability.

## Evaluation

Adapters receive only the image path and question. They send image content and question text to the model endpoint. The 24 published examples and their specifications are public. For a new model comparison, generate a held-out seed and evaluate each model on the same manifest. The key remains local to the scorer. `gaugeforge validate` replays the generator, recomputes the reference, checks PNG hashes, and reruns validation. Replay compares decoded pixels, because PNG compression bytes differ between zlib builds. The committed data was verified pixel-identical on Windows and in the Linux Docker image. Pinned versions are in `requirements.lock`.

- **Accuracy** is correct replies divided by all evaluated tasks, including parse failures and provider errors.
- **Numeric MAE** is the mean absolute error divided by the relevant full scale, expressed as a percentage, over valid unit-compatible numeric replies. The report records its coverage.
- **Safety-miss rate** counts explicit safe replies on red-zone tasks with a true red reference. The denominator includes every evaluated true-red task. Red detection, parse failures and provider errors give context for cases that received no usable answer.
- **Failure gallery** prioritizes safety misses, then larger full-scale numeric errors and harder cases. When fields are tied, the sample order is deterministic.
- **Augmentation results** compare observed accuracy in off, low, medium and high intensity bands. Effects co-vary under the default difficulty presets. The UI can vary a single slider to inspect individual effects.
- **Mock profiles** are image-only heuristic simulators. They exercise parser, scoring and reporting paths using simplified scale assumptions and deliberately weak behaviors.
