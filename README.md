# The Forgotten House (all five chapters)
*Some doors were never meant to be opened.*

## Play in a browser (GitHub Pages)
The repository file view cannot run the game. GitHub Pages hosts a browser build
so players can play from a link without installing Python or pygame.

1. In **Settings → Pages**, set **Build and deployment → Source** to **GitHub Actions**.
2. Open **Actions** and run **Deploy game to GitHub Pages**, or push a commit to `main`.
3. When deployment finishes, open the Pages URL shown in **Settings → Pages**.

Browser saves are stored in that browser's local storage; clearing site data removes
them. To build locally, install the packages from `requirements.txt` and `pygbag`,
then run `python build_web.py`; the generated site is in `build/web`.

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
J journal, ESC pause. Click the game once if keyboard controls do not respond in
the browser.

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
