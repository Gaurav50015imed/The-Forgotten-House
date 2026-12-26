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
    INDEX.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
