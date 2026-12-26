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
            min-height: 100%;
            background: #000 !important;
        }

        #transfer {
            position: fixed;
            inset: 0;
            z-index: 999998;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 18px;
            background: #000;
        }

        #transfer[hidden] { display: none !important; }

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

        #progress::-webkit-progress-bar { background: #210008; }
        #progress::-webkit-progress-value { background: #c0001c; }
        #progress::-moz-progress-bar { background: #c0001c; }
    </style>
"""


MOBILE_STYLE = """
    <style id="mobile-support">
        html, body { overflow: hidden; overscroll-behavior: none; touch-action: none;
                     user-select: none; -webkit-user-select: none; }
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
