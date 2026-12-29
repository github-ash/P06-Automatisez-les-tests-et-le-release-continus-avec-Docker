#!/usr/bin/env python3
"""Synchronize the frontend and backend versions for a stable release."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
VERSION_PATTERN = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")
GRADLE_VERSION = re.compile(r"(?m)^(version[ \t]*=[ \t]*)(['\"])[^'\"\r\n]+\2[ \t]*$")


def main(version):
    if not VERSION_PATTERN.fullmatch(version):
        raise ValueError(f"Invalid stable semantic version: {version}")

    frontend = ROOT / "P6_Front_Angular"
    package_file = frontend / "package.json"
    lock_file = frontend / "package-lock.json"
    gradle_file = ROOT / "P6_Back_Java" / "build.gradle"

    package = json.loads(package_file.read_text(encoding="utf-8"))
    lock = json.loads(lock_file.read_text(encoding="utf-8"))
    if package["version"] != lock["version"] or package["version"] != lock["packages"][""]["version"]:
        raise ValueError("Frontend package and lockfile versions are inconsistent")

    with gradle_file.open(encoding="utf-8", newline="") as stream:
        gradle = stream.read()
    if len(GRADLE_VERSION.findall(gradle)) != 1:
        raise ValueError("Expected exactly one top-level Gradle version declaration")

    if shutil.which("npm") is None:
        raise RuntimeError("npm is required to update frontend version files")
    args = ["npm", "version", version, "--no-git-tag-version", "--ignore-scripts", "--allow-same-version"]
    if os.name == "nt":
        args = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", subprocess.list2cmdline(args)]
    subprocess.run(args, cwd=frontend, check=True)

    package = json.loads(package_file.read_text(encoding="utf-8"))
    lock = json.loads(lock_file.read_text(encoding="utf-8"))
    if package["version"] != version or lock["version"] != version or lock["packages"][""]["version"] != version:
        raise ValueError("npm did not synchronize the frontend version files")

    updated = GRADLE_VERSION.sub(lambda match: f"{match.group(1)}{match.group(2)}{version}{match.group(2)}", gradle)
    with gradle_file.open("w", encoding="utf-8", newline="") as stream:
        stream.write(updated)

    print(f"Frontend and backend versions synchronized to {version}.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python sync-versions.py <major.minor.patch>")
    main(sys.argv[1])
