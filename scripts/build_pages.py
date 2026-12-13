"""Build the standalone GitHub Pages index by inlining Plotly.js.

Reads ``webapp/index.html`` (committed template on main) and replaces the
single ``/*__PLOTLY_JS__*/`` placeholder with the bundled Plotly.js from the
installed plotly package, producing a fully self-contained static page that
runs entirely in the browser (no server, no CDN).

The 3D twin assets (vendored Three.js + CC0 GLB models + licenses) under
``webapp/assets/`` are copied next to the output page so relative
``./assets/...`` module/asset URLs resolve on GitHub Pages.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from plotly.offline import get_plotlyjs

PLACEHOLDER = "/*__PLOTLY_JS__*/"
TEMPLATE = Path(__file__).resolve().parents[1] / "webapp" / "index.html"
ASSETS_DIR = TEMPLATE.parent / "assets"


def build_pages(output: Path, template: Path = TEMPLATE) -> Path:
    """Write the standalone page to ``output`` and return its path."""
    html = template.read_text(encoding="utf-8")
    if html.count(PLACEHOLDER) != 1:
        raise ValueError(f"باید دقیقاً یک placeholder برابر {PLACEHOLDER} در قالب باشد.")
    rendered = html.replace(PLACEHOLDER, get_plotlyjs())
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(rendered, encoding="utf-8")
    assets_src = template.parent / "assets"
    if assets_src.is_dir():
        shutil.copytree(assets_src, output.parent / "assets", dirs_exist_ok=True)
    return output


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    target = Path(args[0]) if args else Path("index.html")
    build_pages(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
