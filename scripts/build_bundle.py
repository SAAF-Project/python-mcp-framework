"""Build a platform-specific MCPB with an explicit source allowlist and locked wheels."""

import argparse
import asyncio
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]


def source_files(root: Path) -> list[Path]:
    """Ship regular Python source from a trusted, quiescent tree, never symlinks."""
    package = root / "src" / "usecase_mcp"
    if (root / "src").is_symlink() or package.is_symlink():
        raise RuntimeError("Bundle source directories must not be symlinks.")
    if not package.is_dir():
        raise RuntimeError("Bundle source package is missing.")
    files = []
    for path in package.rglob("*"):
        if path.is_symlink():
            raise RuntimeError("Bundle source contains a symlink; no archive built.")
        if path.is_file() and path.suffix == ".py" and "__pycache__" not in path.parts:
            files.append(path)
    if not files:
        raise RuntimeError("Bundle contains no Python source.")
    return sorted(files)


def build_bundle(root: Path = ROOT) -> Path:
    # Check the complete source selection before installation or archive creation.
    sources = source_files(root)
    uv = shutil.which("uv")
    if not uv:
        raise RuntimeError("uv is required. See docs/preparation.md.")
    dist = root / "dist"
    dist.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="mcp-bundle-") as temporary:
        stage = Path(temporary) / "bundle"
        stage.mkdir()
        manifest = json.loads((root / "packaging" / "manifest.json").read_text())
        major, minor = sys.version_info[:2]
        manifest["compatibility"] = {
            "platforms": [sys.platform],
            "runtimes": {"python": f">={major}.{minor}.0 <{major}.{minor + 1}.0"},
        }
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        (stage / "BUILD-INFO.json").write_text(json.dumps({
            "python": [major, minor], "platform": sys.platform,
            "machine": platform.machine(), "sdk": "2.2.0",
            "note": "Python is not bundled. Use a matching interpreter and architecture.",
        }, indent=2) + "\n")
        shutil.copy2(root / "packaging" / "server.py", stage / "server.py")
        shutil.copy2(root / "LICENSE", stage / "LICENSE")
        for source in sources:
            destination = stage / source.relative_to(root)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        requirements = Path(temporary) / "requirements.txt"
        subprocess.run([
            uv, "export", "--locked", "--no-dev", "--no-emit-project",
            "--format", "requirements-txt", "--output-file", str(requirements),
        ], cwd=root, check=True, stdout=subprocess.DEVNULL)
        subprocess.run([
            uv, "pip", "install", "--python", sys.executable,
            "--target", str(stage / "lib"), "--require-hashes",
            "--only-binary", ":all:", "-r", str(requirements),
        ], cwd=root, check=True)
        # Native dependencies make this archive specific to the build environment.
        output = dist / (
            f"{manifest['name']}-{manifest['version']}-{sys.platform}-"
            f"{platform.machine()}-py{major}{minor}.mcpb"
        )
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(stage.rglob("*")):
                if path.is_file() and not path.is_symlink() and "__pycache__" not in path.parts:
                    archive.write(path, path.relative_to(stage))
        return output


def verify_bundle(output: Path, root: Path = ROOT) -> None:
    """Check the built archive and start its vendored server in isolation."""
    from smoke_test import check

    expected_source = {path.relative_to(root).as_posix() for path in source_files(root)}
    metadata = {"manifest.json", "BUILD-INFO.json", "server.py", "LICENSE"}
    with tempfile.TemporaryDirectory(prefix="mcp-bundle-check-") as temporary:
        extracted = Path(temporary)
        with zipfile.ZipFile(output) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)) or any(
                PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts
                or "\\" in name or ":" in name for name in names
            ):
                raise RuntimeError("Archive contains duplicate or unsafe paths.")
            source_and_metadata = {name for name in names if not name.startswith("lib/")}
            if source_and_metadata != metadata | expected_source:
                raise RuntimeError("Archive entries differ from the expected source and metadata.")
            if "lib/mcp/__init__.py" not in names:
                raise RuntimeError("Archive does not contain its MCP runtime.")
            manifest = json.loads(archive.read("manifest.json"))
            if manifest["server"]["entry_point"] != "server.py":
                raise RuntimeError("Archive manifest points to an unexpected entrypoint.")
            archive.extractall(extracted)
        args = ["-I", "-S", str(extracted / "server.py")]
        asyncio.run(check(sys.executable, args, expect_empty=True))


def sha256(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def verify_with_evidence(output: Path, evidence: Path, root: Path) -> None:
    bundle_digest = sha256(output)
    record = {
        "version": 1,
        "verification": "packaged-stdio-expect-empty",
        "checkout_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True,
        ).strip(),
        "archive": output.name,
        "archive_sha256": bundle_digest,
        "lock_sha256": sha256(root / "uv.lock"),
        "source_manifest_sha256": sha256(root / "packaging" / "manifest.json"),
        "platform": sys.platform,
        "architecture": platform.machine(),
        "python": platform.python_version(),
    }
    verify_bundle(output, root)
    if sha256(output) != bundle_digest:
        raise RuntimeError("Archive changed during verification.")
    with evidence.open("x", encoding="utf-8") as destination:
        destination.write(json.dumps(record, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Test the archive via stdio")
    parser.add_argument("--evidence", type=Path, help="Write JSON evidence for a verified archive")
    args = parser.parse_args()
    if args.evidence and not args.verify:
        parser.error("--evidence requires --verify")
    try:
        output = build_bundle()
        if args.evidence:
            verify_with_evidence(output, args.evidence, ROOT)
        elif args.verify:
            verify_bundle(output)
        print(output)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Bundle build failed: {error}") from error


if __name__ == "__main__":
    main()
