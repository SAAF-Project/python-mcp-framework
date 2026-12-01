"""Bundle entrypoint; paths are relative to this file, never the current folder."""

import json
import os
import platform
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
build = json.loads((root / "BUILD-INFO.json").read_text())
if (
    list(sys.version_info[:2]) != build["python"]
    or sys.platform != build["platform"]
    or platform.machine().lower() != build["machine"].lower()
):
    raise SystemExit(
        "Bundle runtime mismatch. Select the Python/platform listed in BUILD-INFO.json."
    )
vendor = root / "lib"
sys.path[:0] = [str(root / "src"), str(vendor)]
if sys.platform == "win32":
    # A portable wheel target is not site-packages, so pywin32.pth is not run.
    win32 = vendor / "win32"
    win32_lib = win32 / "lib"
    win32_dlls = vendor / "pywin32_system32"
    if not win32_lib.is_dir() or not win32_dlls.is_dir():
        raise SystemExit("Bundle is missing its packaged Windows runtime.")
    sys.path[2:2] = [str(win32), str(win32_lib)]
    win32_dll_directory = os.add_dll_directory(str(win32_dlls))

from usecase_mcp.server import main  # noqa: E402

main()
