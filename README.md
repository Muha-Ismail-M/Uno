# Uno (Python)

This repository contains a Python implementation/prototype of the **UNO card game**, packaged as a minimal project with a single main game script and a separate settings file.

At a high level, the project is organized as:
- `cardgame.py` — the main game program (core game loop + gameplay/UI logic). <!--citation:1-->  
- `uno_settings.dat` — a JSON-style configuration file that controls runtime/game presentation settings (audio, animation speed, graphics toggles, etc.). <!--citation:1-->  

---

## What this project focuses on

- A playable UNO-style experience implemented in Python (game rules + turn flow inside `cardgame.py`). <!--citation:1-->  
- A **configurable** game experience via a dedicated settings file (so you can tune visuals/performance and gameplay feel without editing the main script). <!--citation:2-->  

---

## Config & customization (uno_settings.dat)

The `uno_settings.dat` file is formatted like JSON and is intended to be user-editable. It includes settings such as: <!--citation:2-->  

- Audio:
  - `sound_enabled`
  - `music_volume`
  - `sfx_volume`
- Visual/game feel:
  - `particle_density`
  - `animation_speed`
  - `card_fan_spread`
  - `show_tooltips`
  - `show_fps`
- AI/game pacing:
  - `ai_speed`
- Display/performance toggles:
  - `fullscreen`
  - `vsync`
  - `antialiasing`
  - `camera_orbit`

This separation (logic in code, tuning in config) is a strong pattern for game prototypes because it keeps iteration fast and keeps the main script cleaner. <!--citation:2-->  

---

## Repository structure

Because the repo is intentionally small, it’s easy to navigate:

- `cardgame.py` — “source of truth” for how the game behaves. <!--citation:1-->  
- `uno_settings.dat` — settings you can tweak to adjust the experience. <!--citation:1-->  

---

## Known limitations (current state)

- The repository is minimal and does not include additional documentation or a multi-file module structure yet (it’s essentially a single-script project plus settings). <!--citation:1-->  
- Since the gameplay and UI details live inside `cardgame.py`, the best way to understand or extend rules/features is to read that file and break it into modules over time. <!--citation:1-->  

---

## Professional upgrade ideas (optional, high impact)

If you want this repo to look “portfolio-ready” to recruiters:

- Add screenshots / a short GIF of gameplay
- Add a “Rules implemented” section (what cards/actions are supported, how drawing works, win condition, etc.)
- Add a `requirements.txt` (or `pyproject.toml`) so dependencies are explicit
- Add a `LICENSE` (MIT/Apache-2.0 are common choices)
- Add a basic `.gitignore` (and avoid committing `__pycache__/` if it appears later)

---
