# The Forgotten House (all five chapters)
*Some doors were never meant to be opened.*

## Play
Unzip, then double-click PLAY.bat. Needs Python 3 and, the first time, internet.

## Run on Windows (VS Code terminal, inside this folder)
    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python main.py
If pygame fails to install on a very new Python, run
`.venv\Scripts\python -m pip install pygame-ce` instead.

## Controls
WASD move, SHIFT sprint, E interact / close text, F flashlight, mouse aim,
J journal, ESC pause.

## Test
    .venv\Scripts\python -m unittest discover tests

## Implemented
Opening cinematic, Chapter One (four rooms), drawer puzzle, documents and journal,
flashlight cone, three story events, save/load.
Chapter Two: library, cabinet code puzzle, first apparition, basement door.
Chapter Three: basement, generator puzzle, ghost AI, chasing, hiding, game over.
Chapter Four: attic, memory flash, chest, portrait puzzle, hidden passage.
Chapter Five: ritual chamber, seal puzzle, three endings. Story: docs/NARRATIVE_DESIGN.md (spoilers).

## Not yet implemented
inventory, battery, audio, endings. Art is simple.
