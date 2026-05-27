from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

from common import ROOT, ensure_dir


def latex_command() -> str | None:
    for candidate in ["xelatex", "pdflatex"]:
        if shutil.which(candidate):
            return candidate
    return None


def compile_one(tex_path: Path, out_dir: Path, command: str) -> None:
    ensure_dir(out_dir)
    result = subprocess.run(
        [command, "-interaction=nonstopmode", f"-output-directory={out_dir}", str(tex_path)],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if result.returncode != 0:
        print(result.stdout)
        raise subprocess.CalledProcessError(result.returncode, result.args, output=result.stdout)

    stem = tex_path.stem
    for suffix in [".aux", ".log", ".xdv", ".fls", ".fdb_latexmk"]:
        path = out_dir / f"{stem}{suffix}"
        if path.exists():
            path.unlink()
    print(f"Compiled {tex_path.name} -> {out_dir / (stem + '.pdf')}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile standalone LaTeX composites for figures 2, 3, and 5.")
    parser.add_argument("--figure", action="append", choices=["figure2", "figure3", "figure5"], help="Compile only the selected figure. Repeatable.")
    args = parser.parse_args()

    command = latex_command()
    if command is None:
        raise SystemExit("No xelatex or pdflatex executable was found on PATH.")

    figures = args.figure or ["figure2", "figure3", "figure5"]
    for figure in figures:
        tex_path = ROOT / "latex" / f"{figure}.tex"
        compile_one(tex_path, ROOT / "outputs" / "final", command)


if __name__ == "__main__":
    main()
