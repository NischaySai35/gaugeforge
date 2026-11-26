# Mutation testing

**16/16 mutants killed.** Each mutant breaks one rule in a temporary copy of the package. It counts as killed when `pytest` fails or `gaugeforge validate examples/tasks` rejects the committed task packages. Reproduce with `python scripts/mutation_test.py`.

| Area | Deliberate bug | Killed | Caught by |
|---|---|:---:|---|
| oracle | psi conversion factor off by 0.1% | yes | unit tests, validate |
| oracle | red-zone comparison inverted | yes | unit tests, validate |
| oracle | exact-read tolerance doubled | yes | validate |
| oracle | panel winner picks farthest gauge | yes | validate |
| oracle | setpoint delta sign flipped | yes | validate |
| oracle | display agreement allows two ticks | yes | unit tests |
| oracle | value-to-angle direction reversed | yes | unit tests, validate |
| scorer | numeric tolerance doubled | yes | unit tests |
| scorer | unit mismatch ignored | yes | unit tests |
| scorer | safety miss counts YES instead of NO | yes | unit tests |
| parser | 'below' no longer negates setpoint delta | yes | unit tests |
| parser | last explicit ANSWER line ignored | yes | unit tests |
| renderer | needle drawn 4 degrees off | yes | validate |
| validator | OpenCV clean cross-check disabled | yes | unit tests |
| validator | needle occlusion check disabled | yes | unit tests |
| validator | red-boundary ambiguity filter disabled | yes | unit tests |
