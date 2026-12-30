"""Build the Pygbag site and supply its missing BrowserFS runtime dependency."""

from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "build" / "web" / "index.html"
BROWSERFS_SCRIPT = (
    '<script src="https://cdn.jsdelivr.net/npm/browserfs@1.4.3/dist/browserfs.min.js" '
    'crossorigin="anonymous"></script>'
)
HORROR_LOADING_STYLE = """
    <style id="horror-loading-theme">
        @import url('https://fonts.googleapis.com/css2?family=Creepster&display=swap');

        html, body {
            width: 100%;
            height: 100%;
            min-height: 100%;
            margin: 0;
            background: #000 !important;
        }

        #transfer {
            position: fixed;
            inset: 0;
            z-index: 999998;
            display: grid;
            place-content: center;
            justify-items: center;
            gap: 18px;
            background: #000;
        }

        #transfer[hidden] { display: none !important; }
        #infobox[hidden] { display: none !important; }

        #status, #infobox {
            color: #e00020 !important;
            font-family: "Creepster", "Chiller", "Old English Text MT", fantasy !important;
            font-size: clamp(30px, 6vw, 64px) !important;
            font-weight: normal !important;
            letter-spacing: 2px;
            text-align: center;
            text-shadow: 0 0 8px #8b0015, 0 0 22px #58000d;
        }

        #status {
            margin: 0 !important;
            width: min(90vw, 700px);
        }

        #infobox {
            position: fixed !important;
            inset: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 24px;
            background: #000 !important;
            z-index: 999999;
        }

        #progress {
            width: min(360px, 72vw) !important;
            height: 12px !important;
            accent-color: #ba001b;
            filter: drop-shadow(0 0 8px #8b0015);
        }

        canvas, #canvas {
            display: block;
            max-width: min(100vw, 177.78vh);
            max-height: min(100vh, 56.25vw);
            width: min(100vw, 177.78vh);
            height: min(100vh, 56.25vw);
            margin: auto;
            image-rendering: auto;
        }

        canvas[hidden], #canvas3d { display: none !important; }

        @supports (height: 100dvh) {
            canvas, #canvas {
                max-width: min(100vw, 177.78dvh);
                max-height: min(100dvh, 56.25vw);
                width: min(100vw, 177.78dvh);
                height: min(100dvh, 56.25vw);
            }
        }

        #progress::-webkit-progress-bar { background: #210008; }
        #progress::-webkit-progress-value { background: #c0001c; }
        #progress::-moz-progress-bar { background: #c0001c; }
    </style>
"""


MOBILE_STYLE = """
    <style id="mobile-support">
        html, body { overflow: hidden; overscroll-behavior: none; touch-action: none;
                     user-select: none; -webkit-user-select: none; }
        body { display: grid; place-items: center; width: 100vw; height: 100vh; }
        @media (pointer: coarse) and (orientation: landscape) {
            canvas, #canvas { width: 100vw; height: 100vh; max-width: none;
                              max-height: none; }
        }
        @supports (height: 100dvh) {
            body { height: 100dvh; }
            @media (pointer: coarse) and (orientation: landscape) {
                canvas, #canvas { height: 100dvh; }
            }
        }
        @media (orientation: portrait) and (pointer: coarse) {
            body::after { content: "Turn your phone sideways"; position: fixed; inset: 0;
                          z-index: 1000000; display: flex; align-items: center;
                          justify-content: center; background: #000; color: #e00020;
                          font: 28px Creepster, fantasy; }
        }
    </style>
"""


def main() -> None:
    subprocess.run(
        [sys.executable, "-m", "pygbag", "--build", "."],
        cwd=ROOT,
        check=True,
    )

    html = INDEX.read_text(encoding="utf-8")
    marker = '<html lang="en-us">'
    browserfs_tag = re.compile(
        r'<script\b[^>]*src=["\'][^"\']*browserfs\.min\.js["\'][^>]*>\s*</script>',
        re.IGNORECASE,
    )
    html, replacements = browserfs_tag.subn(BROWSERFS_SCRIPT, html, count=1)
    if not replacements:
        if marker not in html:
            raise RuntimeError(f"Pygbag output did not contain expected HTML marker: {INDEX}")
        html = html.replace(marker, marker + BROWSERFS_SCRIPT, 1)
    if 'name="viewport"' not in html.lower():
        head_end = html.lower().find("</head>")
        if head_end < 0:
            raise RuntimeError(f"Pygbag output did not contain a closing head tag: {INDEX}")
        viewport = ('<meta name="viewport" content="width=device-width, initial-scale=1, '
                    'maximum-scale=1, user-scalable=no, viewport-fit=cover">')
        html = html[:head_end] + viewport + html[head_end:]
    if "horror-loading-theme" not in html:
        head_end = html.lower().find("</head>")
        if head_end < 0:
            raise RuntimeError(f"Pygbag output did not contain a closing head tag: {INDEX}")
        html = html[:head_end] + HORROR_LOADING_STYLE + html[head_end:]
    if "mobile-support" not in html:
        head_end = html.lower().find("</head>")
        html = html[:head_end] + MOBILE_STYLE + html[head_end:]
    INDEX.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
