# The Forgotten House (all five chapters)
*Some doors were never meant to be opened.*

## Play in a browser (GitHub Pages)
The repository's file view on GitHub cannot run the game itself. GitHub Pages can
host a browser build so players can open it with a link and do not need to install
Python or pygame.

1. Upload this project to a GitHub repository.
2. In the repository, open **Settings → Pages** and set **Build and deployment →
    Source** to **GitHub Actions**.
3. Open **Actions**, enable workflows if asked, then run **Deploy game to GitHub
    Pages** (or push another commit to the default `main` branch).
4. When the workflow finishes, open the Pages URL shown in **Settings → Pages**.

The workflow builds the browser version and publishes it automatically. Browser
saves are kept in that browser's local storage; clearing site data removes them.
For a local browser build, install the packages from `requirements.txt` and
`pygbag`, then run `python build_web.py`; the generated site is in `build/web`.
## Play
Unzip, then double-click PLAY.bat. Needs Python 3 and, the first time, internet.

## Run on Windows (VS Code terminal, inside this folder)
    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python main.py

VS Code is configured to use `.venv\Scripts\python.exe`. Use **Run and Debug → Run The Forgotten House** if `main.py` is open.
If pygame fails to install on a very new Python, run
`.venv\Scripts\python -m pip install pygame-ce` instead.

## Jumpscares
Sudden face and loud sound. Turn them off under Settings.

## Controls
WASD move (or arrow keys in menus), SHIFT sprint, E interact / close text, F
flashlight, mouse aim, J journal, ESC pause. Click the game once if keyboard
controls do not respond immediately in the browser.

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
inventory, battery, audio. Art is simple.

## Phones and tablets (web version)
Hold the phone sideways. Drag on the left to walk, hold RUN to sprint, E to use,
F for the torch, J for the journal, II to pause.

## The ghost

Once you have the flashlight she follows you. Each touch costs 25 health. Hold the beam on her for 1.5 seconds to kill her; she returns after 20 seconds.
