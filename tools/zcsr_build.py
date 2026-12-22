#!/usr/bin/env python3
"""Workspace-level configure, build and test entry for ZCSR components.

The component set, dependency order and sibling directories are read from
``components.json``; this script does not copy build configuration into the
component repositories. Every component receives its own out-of-tree build
directory under a shared build root.

Examples:

    python tools/zcsr_build.py
    python tools/zcsr_build.py --only runtime
    python tools/zcsr_build.py --only editor,tools --config Debug
    python tools/zcsr_build.py --build-root D:/zcsr-build --dry-run

The script reports per-component configure, build and ctest status. ctest's
raw output is written to a component log; this entry does not summarize test
counts or pass rates.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

META_ROOT = Path(__file__).resolve().parent.parent
COMPONENTS_FILE = META_ROOT / "components.json"


def load_index() -> Tuple[Dict[str, dict], List[str]]:
    data = json.loads(COMPONENTS_FILE.read_text(encoding="utf-8"))
    components = {item["name"]: item for item in data["components"]}
    order = [
        item["name"]
        for item in data["components"]
        if item.get("build", {}).get("buildable", True)
    ]
    return components, order


def repository_dir(component: dict, workspace: Path) -> Path:
    build = component.get("build", {})
    local_dir = build.get("local_dir")
    if not local_dir:
        local_dir = component["repository"].rstrip("/").rsplit("/", 1)[-1]
    return workspace / local_dir


def topological_order(
    selected: Sequence[str], components: Dict[str, dict], order: List[str]
) -> List[str]:
    dependencies = {
        name: list(components[name].get("build", {}).get("depends_on", []))
        for name in selected
    }
    resolved: List[str] = []
    remaining = set(selected)
    index = {name: position for position, name in enumerate(order)}

    while remaining:
        satisfied = set(resolved)
        for dependency_names in dependencies.values():
            for dependency in dependency_names:
                if dependency not in remaining:
                    satisfied.add(dependency)
        ready = sorted(
            (
                name
                for name in remaining
                if set(dependencies[name]) <= satisfied
            ),
            key=lambda name: index[name],
        )
        if not ready:
            raise SystemExit("error: build dependency cycle or unresolved dependency")
        resolved.extend(ready)
        remaining.difference_update(ready)
    return resolved


def dependency_arguments(name: str, repositories: Dict[str, Path]) -> List[str]:
    engine = repositories["engine"]
    uim = repositories["UIM"]
    runtime = repositories["runtime"]

    if name == "engine":
        return []
    if name == "UIM":
        return [f"-DZCSR_ENGINE_INCLUDE={engine / 'include'}"]
    if name == "runtime":
        return [
            f"-DZCSR_ENGINE_DIR={engine}",
            f"-DZCSR_UIM_DIR={uim}",
        ]
    if name == "editor":
        return [
            f"-DZCSR_ENGINE_DIR={engine}",
            f"-DZCSR_UIM_DIR={uim}",
            f"-DZCSR_RUNTIME_DIR={runtime}",
        ]
    if name == "tools":
        return [
            f"-DZCSR_ENGINE_DIR={engine}",
            f"-DZCSR_RUNTIME_DIR={runtime}",
        ]
    return []


def find_cmake() -> Optional[Path]:
    override = os.environ.get("CMAKE_COMMAND") or os.environ.get("CMAKE")
    if override:
        return Path(override)
    found = shutil.which("cmake")
    if found:
        return Path(found)
    if sys.platform == "win32":
        program_files = [
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")),
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")),
        ]
        for root in program_files:
            if root.exists():
                matches = list(
                    root.glob(
                        "Microsoft Visual Studio/*/*/Common7/IDE/"
                        "CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe"
                    )
                )
                if matches:
                    return matches[0]
    return None


def select_generator(requested: Optional[str]) -> Tuple[str, List[str]]:
    if requested:
        architecture = ["-A", "x64"] if requested.startswith("Visual Studio") else []
        return requested, architecture
    if shutil.which("ninja"):
        return "Ninja", []
    if sys.platform == "win32":
        return "Visual Studio 18 2026", ["-A", "x64"]
    if sys.platform == "darwin" and shutil.which("xcodebuild"):
        return "Xcode", []
    return "Unix Makefiles", []


def is_visual_studio(generator: str) -> bool:
    return generator.startswith("Visual Studio")


def inside(child: Path, parent: Path) -> bool:
    return child == parent or parent in child.parents


def refuse_build_root(
    build_root: Path, workspace: Path, repositories: Dict[str, Path]
) -> Optional[str]:
    root = build_root.resolve()
    workspace_path = workspace.resolve()
    if inside(root, workspace_path):
        return "build root must not be inside the workspace checkout directory"
    for repository in repositories.values():
        repository_path = repository.resolve()
        if inside(root, repository_path) or inside(repository_path, root):
            return "build root must not overlap a component checkout"
    return None


def run_command(
    command: Sequence[str], log_path: Optional[Path], dry_run: bool
) -> Tuple[int, Optional[Path]]:
    if dry_run:
        print("  " + " ".join(str(part) for part in command))
        return 0, None
    assert log_path is not None
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("w", encoding="utf-8", newline="") as handle:
        process = subprocess.run(
            list(command), stdout=handle, stderr=subprocess.STDOUT, text=True
        )
    return process.returncode, log_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--workspace",
        type=Path,
        default=META_ROOT.parent,
        help="directory containing the sibling component checkouts",
    )
    parser.add_argument(
        "--build-root",
        type=Path,
        default=Path(tempfile.gettempdir()) / "zcsr-build",
        help="out-of-tree build root; must be outside every checkout",
    )
    parser.add_argument(
        "--only",
        default="all",
        help="buildable component name, or comma-separated names; default all",
    )
    parser.add_argument("--config", choices=("Release", "Debug"), default="Release")
    parser.add_argument("--configure-only", action="store_true")
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--ctest", action="store_true", help="explicitly run ctest")
    parser.add_argument(
        "--skip-tests", action="store_true", help="do not run ctest"
    )
    parser.add_argument("--clean", action="store_true", help="remove the build root before the requested steps")
    parser.add_argument("--jobs", type=int, help="parallel build job count")
    parser.add_argument("--generator", help="CMake generator; auto-selected when omitted")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    components, order = load_index()
    buildable = {name for name in order}

    if args.only == "all":
        selected = list(order)
    else:
        selected = [item.strip() for item in args.only.split(",") if item.strip()]
    unknown = [name for name in selected if name not in components]
    if unknown:
        print(f"error: unknown component: {', '.join(unknown)}", file=sys.stderr)
        return 2
    not_buildable = [name for name in selected if name not in buildable]
    if not_buildable:
        print(f"error: component is not buildable: {', '.join(not_buildable)}", file=sys.stderr)
        return 2

    workspace = args.workspace.resolve()
    repositories = {
        name: repository_dir(components[name], workspace)
        for name in components
    }
    ordered = topological_order(selected, components, order)

    required = set(ordered)
    for name in ordered:
        required.update(components[name].get("build", {}).get("depends_on", []))
    for name in sorted(required):
        repository = repositories[name]
        if not repository.is_dir() or not (repository / "CMakeLists.txt").is_file():
            print(f"error: missing checkout or CMakeLists.txt for {name}: {repository}", file=sys.stderr)
            return 2

    build_root = args.build_root.resolve()
    refusal = refuse_build_root(build_root, workspace, repositories)
    if refusal:
        print(f"error: {refusal}: {build_root}", file=sys.stderr)
        return 2

    cmake = find_cmake()
    if cmake is None:
        print("error: cmake was not found on PATH or in the Visual Studio CMake location", file=sys.stderr)
        return 2
    ctest = cmake.parent / ("ctest.exe" if sys.platform == "win32" else "ctest")

    generator, generator_arguments = select_generator(args.generator)
    multi_config = is_visual_studio(generator)
    run_configure = not args.build_only
    run_build = not args.configure_only
    run_tests = not args.skip_tests and not args.configure_only

    print(f"workspace: {workspace}")
    print(f"build root: {build_root}")
    print(f"generator: {generator}")
    print(f"components: {', '.join(ordered)}")

    if args.clean:
        if args.dry_run:
            print(f"clean: remove {build_root}")
        elif build_root.exists():
            shutil.rmtree(build_root)

    failed = False
    for name in ordered:
        repository = repositories[name]
        component_build = build_root / name
        configure_log = build_root / f"{name}-configure.log"
        build_log = build_root / f"{name}-build.log"
        test_log = build_root / f"{name}-ctest.log"
        variables = dependency_arguments(name, repositories)

        if run_configure:
            command = [
                str(cmake),
                "-S",
                str(repository),
                "-B",
                str(component_build),
                "-G",
                generator,
                *generator_arguments,
            ]
            if not multi_config:
                command.append(f"-DCMAKE_BUILD_TYPE={args.config}")
            command.extend(variables)
            print(f"[{name}] configure")
            return_code, _ = run_command(command, configure_log, args.dry_run)
            if return_code != 0:
                print(f"[{name}] configure FAILED; log: {configure_log}", file=sys.stderr)
                failed = True
                break

        if run_build:
            command = [str(cmake), "--build", str(component_build)]
            if multi_config:
                command.extend(["--config", args.config])
            if args.jobs:
                command.extend(["--parallel", str(args.jobs)])
            print(f"[{name}] build")
            return_code, _ = run_command(command, build_log, args.dry_run)
            if return_code != 0:
                print(f"[{name}] build FAILED; log: {build_log}", file=sys.stderr)
                failed = True
                break

        if run_tests:
            command = [str(ctest), "--test-dir", str(component_build)]
            if multi_config:
                command.extend(["-C", args.config])
            command.append("--output-on-failure")
            print(f"[{name}] ctest")
            return_code, _ = run_command(command, test_log, args.dry_run)
            if return_code != 0:
                print(f"[{name}] ctest FAILED; log: {test_log}", file=sys.stderr)
                failed = True
                break
        elif args.configure_only:
            print(f"[{name}] configure-only; build and ctest skipped")

    if failed:
        return 1
    print("build request finished")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
