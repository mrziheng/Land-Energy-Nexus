from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

from common import BUILD_DIR, FINAL_DIR, ROOT, ensure_dir


COMPOSITE_FIGURES = {
    "figure2": ROOT / "latex" / "figure2.tex",
    "figure3": ROOT / "latex" / "figure3.tex",
    "figure5": ROOT / "latex" / "figure5.tex",
}


def latex_engine() -> str:
    for candidate in ["pdflatex", "xelatex", "lualatex"]:
        executable = shutil.which(candidate)
        if executable:
            return executable
    raise RuntimeError("No LaTeX engine found. Install pdflatex, xelatex, or lualatex.")


def compile_figure(name: str, engine: str) -> Path:
    source = COMPOSITE_FIGURES[name]
    build_dir = ensure_dir(BUILD_DIR / "latex" / name)
    subprocess.run(
        [
            engine,
            "-interaction=nonstopmode",
            "-halt-on-error",
            f"-jobname={name}",
            f"-output-directory={build_dir}",
            str(source),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    compiled = build_dir / f"{name}.pdf"
    destination = ensure_dir(FINAL_DIR) / f"{name}.pdf"
    shutil.copy2(compiled, destination)
    print(f"Compiled {source.name} -> {destination}")
    return destination


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compose final figures from component PDFs.")
    parser.add_argument(
        "--figure",
        action="append",
        choices=sorted(COMPOSITE_FIGURES),
        help="Figure to compile. Repeat the option to compile multiple figures.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    selected = args.figure or list(COMPOSITE_FIGURES)
    engine = latex_engine()
    for name in selected:
        compile_figure(name, engine)


if __name__ == "__main__":
    main()
