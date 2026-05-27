from __future__ import annotations

import subprocess
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent


SCRIPTS = [
    "figure2_capacity_land_scenarios.py",
    "figure3_shadow_prices.py",
    "figure4_power_structure.py",
    "figure5_price_patterns.py",
]


def main() -> None:
    for script in SCRIPTS:
        print(f"Running {script}...")
        subprocess.run([sys.executable, str(SCRIPT_DIR / script)], check=True)


if __name__ == "__main__":
    main()
