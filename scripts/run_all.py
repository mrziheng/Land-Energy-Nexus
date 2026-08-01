from __future__ import annotations

import subprocess
import sys
import shutil
import stat
from pathlib import Path

from common import BUILD_DIR, OUTPUT_DIR, ensure_dir


SCRIPT_DIR = Path(__file__).resolve().parent
SCRIPTS = [
    "figure2_capacity_land_scenarios.py",
    "figure3_shadow_prices.py",
    "figure4_power_structure.py",
    "figure5_price_patterns.py",
]


def remove_readonly(func, path, _exc_info) -> None:
    """Allow read-only temporary build trees to be removed on Windows."""
    Path(path).chmod(stat.S_IREAD | stat.S_IWRITE | stat.S_IEXEC)
    func(path)


def remove_build_dir() -> None:
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR, onerror=remove_readonly)


def main() -> None:
    remove_build_dir()
    ensure_dir(OUTPUT_DIR)
    try:
        for script in SCRIPTS:
            print(f"Running {script}...")
            subprocess.run([sys.executable, str(SCRIPT_DIR / script)], check=True)
        subprocess.run([sys.executable, str(SCRIPT_DIR / "compile_latex.py")], check=True)
    finally:
        remove_build_dir()


if __name__ == "__main__":
    main()
