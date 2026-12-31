"""Build a reproducible offline itch.io upload ZIP for this host."""
from argparse import ArgumentParser
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
APP_PATHS = ("src/core", "src/app", "src/adventure", "assets")
LAUNCH_SH = """#!/bin/sh
set -eu
cd "$(dirname "$0")"
python_bin="${PYTHON:-python3}"
"$python_bin" -m venv .runtime
.runtime/bin/python -m pip install --no-index --find-links wheels wheels/*.whl
exec .runtime/bin/python pac-man.py config.json
"""
LAUNCH_BAT = r"""@echo off
cd /d "%~dp0"
setlocal
if not defined PYTHON set "PYTHON=python"
"%PYTHON%" -m venv .runtime || exit /b 1
for %%f in (wheels\*.whl) do (
    .runtime\Scripts\python -m pip install --no-index --find-links wheels "%%f"
    if errorlevel 1 exit /b 1
)
.runtime\Scripts\python pac-man.py config.json
"""


def add(archive: ZipFile, name: str, data: bytes,
        executable: bool = False) -> None:
    """Store a file with stable metadata and explicit mode bits."""
    info = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = (0o100755 if executable else 0o100644) << 16
    archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)


def build(wheel: Path, wheelhouse: Path | None) -> Path:
    """Package game source, licensed runtime wheels, and platform launchers."""
    if not wheel.is_file() or not wheel.name.startswith("mazegenerator-"):
        raise ValueError("Supply the assigned mazegenerator wheel file.")
    if wheel.suffix != ".whl":
        raise ValueError("The supplied maze dependency must be a wheel.")
    target = ROOT / "dist"
    target.mkdir(exist_ok=True)
    abi = f"cp{sys.version_info.major}{sys.version_info.minor}"
    host = f"{platform.system().lower()}-{platform.machine().lower()}"
    result = target / f"relic-run-{host}-{abi}.zip"
    with TemporaryDirectory() as scratch:
        cache = Path(scratch)
        if wheelhouse is None:
            subprocess.run(
                [sys.executable, "-m", "pip", "download",
                 "--only-binary=:all:", "--dest", str(cache),
                 f"pygame-ce=={pygame_version()}",
                 str(wheel)], check=True
            )
        else:
            import shutil
            for dependency in wheelhouse.glob("*.whl"):
                if not dependency.name.startswith("mazegenerator-"):
                    shutil.copyfile(dependency, cache / dependency.name)
            shutil.copyfile(wheel, cache / wheel.name)
        wheels = sorted(cache.glob("*.whl"))
        if not any(path.name.startswith("pygame_ce-") for path in wheels):
            raise ValueError("The wheelhouse must contain pygame-ce.")
        verify_environment(cache, wheel)
        temp = result.with_suffix(".zip.tmp")
        try:
            with ZipFile(temp, "w") as archive:
                files = [ROOT / name for name in ("pac-man.py", "config.json",
                                                  "README.md")]
                for folder in APP_PATHS:
                    files.extend(path for path in (ROOT / folder).rglob("*")
                                 if path.suffix in (".py", ".png", ".json"))
                for path in sorted(files):
                    add(archive, path.relative_to(ROOT).as_posix(),
                        path.read_bytes())
                for path in wheels:
                    add(archive, f"wheels/{path.name}", path.read_bytes())
                help_text = (
                    "Relic Run\n\nRun launch.bat on Windows or ./launch.sh "
                    "on Linux. Install the matching Python ABI first: "
                    f"{abi}. No internet is required by the launchers.\n\n"
                    "Use arrows and Enter for menus. "
                    "Move with WASD or arrows. Esc pauses. "
                    "See README.md for config and controls.\n"
                )
                add(archive, "PLAY.txt", help_text.encode())
                add(archive, "launch.sh", LAUNCH_SH.encode(), executable=True)
                add(archive, "launch.bat",
                    LAUNCH_BAT.replace("\n", "\r\n").encode())
            temp.replace(result)
        finally:
            temp.unlink(missing_ok=True)
    return result


def pygame_version() -> str:
    """Read the installed pygame-ce version for the destination bundle."""
    from importlib.metadata import version
    return version("pygame-ce")


def verify_environment(cache: Path, wheel: Path) -> None:
    """Resolve and validate the wheelhouse against the active platform."""
    env = {**os.environ, "PIP_DISABLE_PIP_VERSION_CHECK": "1"}
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--dry-run",
         "--ignore-installed", "--no-index", "--find-links", str(cache),
         "pygame-ce",
         str(cache / wheel.name)], check=True, env=env
    )


def main() -> int:
    """Run the packaging step with actionable dependency diagnostics."""
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("--wheelhouse", type=Path)
    args = parser.parse_args()
    try:
        print(build(args.wheel.resolve(), args.wheelhouse))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Packaging failed: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
