# Task definitions

All prompts request `ANSWER: <value>`. The parser also handles common free-text numeric and categorical replies. Approximate language and parsed ranges are flagged as hedged.

| Type | Visual evidence | Reference and scoring |
|---|---|---|
| `exact_read` | The thick dark needle and scale | Needle value in the requested native unit. Numeric tolerance is half a minor tick. |
| `red_zone` | The main needle and red arc | YES when the needle is at or above the start of red in gauge value coordinates. |
| `compare_panel` | All target needles, arcs, scales and gauge IDs | Gauge with the smallest absolute needle-to-red-boundary distance divided by its full scale. |
| `setpoint_delta` | The main needle, orange triangle and scale | Needle reading minus setpoint. A negative result means the reading is below the marker in value coordinates. Numeric tolerance is half a minor tick. |
| `unit_convert` | The main needle, tick labels and physical unit | Native value in kPa. The oracle uses 100 kPa per bar, 6.894757 kPa per psi and 1,000 kPa per MPa. Numeric tolerance is converted to kPa. |
| `display_mismatch` | The main needle, minor ticks and LCD | YES when the absolute difference between the digital and analog readings is within one minor tick, inclusive. |
