"""Build & Packaging Script for Desktop Pet.
Runs asset generation, verification tests, and bundles the application with PyInstaller.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    workspace = Path(__file__).resolve().parent
    print("=" * 60)
    print("  BUILDING DESKTOP PET STANDALONE EXECUTABLE")
    print("=" * 60)

    # 1. Generate assets if needed
    print("\n[1/4] Ensuring sprite frames and assets exist...")
    gen_script = workspace / "tools" / "generate_assets.py"
    res = subprocess.run([sys.executable, str(gen_script)], check=True)
    if res.returncode != 0:
        print("Asset generation failed.")
        return 1

    # 2. Run test suite
    print("\n[2/4] Running automated test suite...")
    test_script = workspace / "tests" / "test_all_stages.py"
    res = subprocess.run([sys.executable, str(test_script)], check=True)
    if res.returncode != 0:
        print("Verification tests failed! Build aborted.")
        return 1

    # 3. Invoke PyInstaller
    print("\n[3/4] Compiling executable with PyInstaller...")
    spec_file = workspace / "DesktopPet.spec"
    res = subprocess.run(
        [sys.executable, "-m", "PyInstaller", str(spec_file), "--noconfirm", "--clean"],
        check=True
    )
    if res.returncode != 0:
        print("PyInstaller build failed.")
        return 1

    # 4. Copy config/settings.json to dist directory
    print("\n[4/4] Finalizing distribution bundle...")
    dist_dir = workspace / "dist" / "DesktopPet"
    config_dest = dist_dir / "config"
    config_dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(workspace / "config" / "settings.json", config_dest / "settings.json")

    exe_path = dist_dir / "DesktopPet.exe"
    if exe_path.exists():
        size_mb = exe_path.stat().st_size / (1024 * 1024)
        print("\n" + "=" * 60)
        print("  BUILD SUCCESSFUL!")
        print(f"  Executable: {exe_path}")
        print(f"  Binary size: {size_mb:.2f} MB")
        print("=" * 60)
        return 0
    else:
        print("Executable not found after build.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
