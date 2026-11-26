# Hack2skill submission text

Paste-ready text for the submission form. Each field is limited to 1024 characters.

## Prototype Brief

GaugeForge is a factory for visual tasks that tests whether AI vision models can safely read analog industrial gauges, the dials that inspection robots, drones and CCTV check in plants. Seeded code draws pressure and temperature dials with tilt, glare, blur, low light, occlusion and distractor pointers. It asks 6 kinds of question: reading, red-zone, multi-gauge comparison, setpoint delta, unit conversion and display agreement. Answers come from math, never from a model. An independent OpenCV check re-reads each needle from pixels, and unanswerable images are rejected (80% at level 5). Scoring is automatic and tracks a safety metric: "said safe while the needle was in red". On 300 verified tasks, Claude Opus 5.5 scored 85.6% on a 90-task blind subset. Qwen 3.5 9B scored 41.3%. NVIDIA Cosmos-Reason2 8B scored 29.3% and called all 25 red-zone gauges safe. The benchmark runs with one Docker command and needs no API keys. Mutation testing caught 16/16 planted bugs.

## Technology Stack being used

Python 3.12. NumPy for seeded sampling. Pillow for gauge rendering. OpenCV for camera effects and independent needle verification. Pydantic v2 for task schemas. Typer for the CLI. pandas and Plotly for reports and charts. Streamlit for the GaugeForge Studio dashboard. pytest plus a custom mutation-testing harness. Docker (python:3.12-slim) with pinned versions in requirements.lock. Ollama with httpx for key-free local vision models: Qwen 3.5 9B and NVIDIA Cosmos-Reason2 8B on an RTX 5050 laptop GPU. Claude Opus 5.5 via Claude Code was used to help build the pipeline and was evaluated through a blind answer sheet. Optional adapters for the OpenAI, Gemini and Anthropic APIs, and for OpenAI-compatible servers. Optional Blender bpy script for 3D panel previews. Git and GitHub.
