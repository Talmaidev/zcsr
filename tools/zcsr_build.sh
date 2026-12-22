#!/bin/sh
# ZCSR workspace build entry (POSIX sh).
#
# Component names, order, sibling directories and dependencies are read from
# components.json. Each component receives its own out-of-tree build directory
# under a shared build root. The entry reports per-component configure, build
# and ctest status; ctest output is written to a component log and is not
# summarized into counts or pass rates.
#
# This script depends only on POSIX sh, common coreutils, awk/sed and cmake/ctest.

set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
META_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
COMPONENTS_FILE="$META_ROOT/components.json"

WORKSPACE=""
BUILD_ROOT=""
ONLY="all"
CONFIG="Release"
CONFIGURE_ONLY=0
BUILD_ONLY=0
SKIP_TESTS=0
CLEAN=0
DRY_RUN=0
JOBS=""
GENERATOR=""
CMAKE_BIN=""

usage() {
	cat <<'EOF'
Usage: zcsr_build.sh [options]

Workspace-level configure, build and test entry for ZCSR components. The
component set, order and sibling directories are read from components.json.

Options:
  -h, --help                  show this help and exit
  --workspace DIR             directory containing the sibling checkouts
                              (default: parent of this umbrella checkout)
  --build-root DIR            out-of-tree build root; must be outside every
                              checkout (default: system temporary directory)
  --only LIST                buildable component name, or comma-separated
                              names; default: all
  --config Release|Debug      CMake build configuration (default: Release)
  --configure-only            stop after configure
  --build-only                skip configure; build the existing tree
  --ctest                     explicitly run ctest
  --skip-tests                do not run ctest
  --clean                     remove the build root before the requested steps
  --jobs N                    parallel build job count
  --generator NAME            CMake generator; auto-selected when omitted
  --dry-run                   print commands without creating a build tree

The build root must stay outside the workspace and every component checkout.
EOF
}

die() {
	printf 'error: %s\n' "$1" >&2
	exit 2
}

trim() {
	printf '%s' "$1" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//'
}

to_posix_path() {
	p=$(printf '%s' "$1" | sed 's|\\|/|g')
	case "$p" in
		[A-Za-z]:/*)
			drive=${p%%:*}
			rest=${p#*:}
			drive=$(printf '%s' "$drive" | tr 'A-Z' 'a-z')
			p="/$drive$rest"
			;;
	esac
	printf '%s' "$p"
}

while [ $# -gt 0 ]; do
	case "$1" in
		-h|--help)
			usage
			exit 0
			;;
		--workspace)
			shift
			WORKSPACE=${1:-}
			[ -n "$WORKSPACE" ] || die "missing value for --workspace"
			;;
		--workspace=*)
			WORKSPACE=${1#*=}
			[ -n "$WORKSPACE" ] || die "missing value for --workspace"
			;;
		--build-root)
			shift
			BUILD_ROOT=${1:-}
			[ -n "$BUILD_ROOT" ] || die "missing value for --build-root"
			;;
		--build-root=*)
			BUILD_ROOT=${1#*=}
			[ -n "$BUILD_ROOT" ] || die "missing value for --build-root"
			;;
		--only)
			shift
			ONLY=${1:-}
			[ -n "$ONLY" ] || die "missing value for --only"
			;;
		--only=*)
			ONLY=${1#*=}
			[ -n "$ONLY" ] || die "missing value for --only"
			;;
		--config)
			shift
			CONFIG=${1:-}
			[ -n "$CONFIG" ] || die "missing value for --config"
			;;
		--config=*)
			CONFIG=${1#*=}
			;;
		--configure-only) CONFIGURE_ONLY=1 ;;
		--build-only) BUILD_ONLY=1 ;;
		--ctest) ;;
		--skip-tests) SKIP_TESTS=1 ;;
		--clean) CLEAN=1 ;;
		--dry-run) DRY_RUN=1 ;;
		--jobs)
			shift
			JOBS=${1:-}
			[ -n "$JOBS" ] || die "missing value for --jobs"
			;;
		--jobs=*)
			JOBS=${1#*=}
			;;
		--generator)
			shift
			GENERATOR=${1:-}
			[ -n "$GENERATOR" ] || die "missing value for --generator"
			;;
		--generator=*)
			GENERATOR=${1#*=}
			;;
		*)
			die "unknown option: $1"
			;;
	esac
	shift
done

case "$CONFIG" in
	Release|Debug) ;;
	*) die "--config must be Release or Debug" ;;
esac
if [ -n "$JOBS" ]; then
	case "$JOBS" in
		*[!0-9]*) die "--jobs must be an integer" ;;
	esac
fi

if [ -z "$WORKSPACE" ]; then
	WORKSPACE=$(CDPATH= cd -- "$META_ROOT/.." && pwd)
fi
WORKSPACE=$(to_posix_path "$WORKSPACE")
if [ -z "$BUILD_ROOT" ]; then
	if [ -n "${TEMP:-}" ]; then
		BUILD_ROOT="$TEMP/zcsr-build"
	elif [ -n "${TMPDIR:-}" ]; then
		BUILD_ROOT="$TMPDIR/zcsr-build"
	else
		BUILD_ROOT=/tmp/zcsr-build
	fi
fi
BUILD_ROOT=$(to_posix_path "$BUILD_ROOT")

COMP_TMP=""
cleanup() {
	[ -n "$COMP_TMP" ] && rm -f "$COMP_TMP"
}
trap cleanup EXIT
COMP_TMP=$(mktemp 2>/dev/null || printf '%s' "${TEMP:-/tmp}/zcsr-build.$$.components")

# Extract component rows as: name|local_dir|buildable|comma-separated deps.
awk -v out="$COMP_TMP" '
function reset() {
	name = ""; dir = ""; buildable = "true"; dep = ""; have = 0
	dep_raw = ""; dep_collect = 0
}
function extract_deps(arr,    tok, rest) {
	dep = ""
	rest = arr
	while (match(rest, /"[^"]*"/)) {
		tok = substr(rest, RSTART + 1, RLENGTH - 2)
		if (tok != "depends_on") {
			dep = (dep == "" ? tok : dep "," tok)
		}
		rest = substr(rest, RSTART + RLENGTH)
	}
}
BEGIN { depth = 0 }
{
	line = $0
	opens = gsub(/{/, "{", line)
	closed = gsub(/}/, "}", line)
	depth += opens
	depth -= closed

	if (depth == 2 && /\{/) reset()

	if (!have && match($0, /"name"[[:space:]]*:[[:space:]]*"[^"]*"/)) {
		s = substr($0, RSTART, RLENGTH)
		sub(/^[^:]*:[[:space:]]*"/, "", s)
		sub(/".*$/, "", s)
		name = s
		have = 1
	}
	if (match($0, /"local_dir"[[:space:]]*:[[:space:]]*"[^"]*"/)) {
		s = substr($0, RSTART, RLENGTH)
		sub(/^[^:]*:[[:space:]]*"/, "", s)
		sub(/".*$/, "", s)
		dir = s
	}
	if (match($0, /"buildable"[[:space:]]*:[[:space:]]*(true|false)/)) {
		s = substr($0, RSTART, RLENGTH)
		buildable = (s ~ /true/) ? "true" : "false"
	}

	if (dep_collect) {
		dep_raw = dep_raw " " $0
		if (/\]/) {
			dep_collect = 0
			extract_deps(dep_raw)
		}
	} else if (/depends_on/ && !/\]/) {
		dep_collect = 1
		dep_raw = $0
	} else if (match($0, /"depends_on"[[:space:]]*:\[[^]]*\]/)) {
		extract_deps(substr($0, RSTART, RLENGTH))
	}

	if (depth == 1 && /}/) {
		if (name != "") {
			printf "%s|%s|%s|%s\n", name, dir, buildable, dep > out
		}
	}
}
' "$COMPONENTS_FILE"

if [ ! -s "$COMP_TMP" ]; then
	die "could not parse components.json: $COMPONENTS_FILE"
fi

comp_field() {
	awk -F'|' -v c="$1" -v f="$2" '$1 == c { print $f }' "$COMP_TMP"
}
comp_dir() { comp_field "$1" 2; }
comp_buildable() { comp_field "$1" 3; }
comp_dep() { comp_field "$1" 4; }
all_components() { awk -F'|' '{print $1}' "$COMP_TMP"; }

selected=""
if [ "$ONLY" = "all" ]; then
	for n in $(all_components); do
		[ "$(comp_buildable "$n")" = "true" ] && selected="$selected $n"
	done
else
	oldifs=$IFS
	IFS=,
	set -- $ONLY
	IFS=$oldifs
	for n in "$@"; do
		n=$(trim "$n")
		[ -n "$n" ] || continue
		found=0
		for c in $(all_components); do
			[ "$c" = "$n" ] && found=1
		done
		[ "$found" -eq 1 ] || die "unknown component: $n"
		[ "$(comp_buildable "$n")" = "true" ] || die "component is not buildable: $n"
		selected="$selected $n"
	done
fi

# Emit in components.json order, filtered to the selected set.
ordered=""
for c in $(all_components); do
	case " $selected " in
		*" $c "*) ordered="$ordered $c" ;;
	esac
done
ordered=$(trim "$ordered")
[ -n "$ordered" ] || die "no component selected"

# Check out self and dependency checkouts before touching the build root.
required=""
for n in $ordered; do
	required="$required $n"
	for d in $(comp_dep "$n"); do
		required="$required $d"
	done
done
for n in $required; do
	[ -n "$n" ] || continue
	repo="$WORKSPACE/$(comp_dir "$n")"
	if [ ! -d "$repo" ] || [ ! -f "$repo/CMakeLists.txt" ]; then
		die "missing checkout or CMakeLists.txt for $n: $repo"
	fi
done

normpath() {
	p=$(to_posix_path "$1")
	case "$p" in
		/*) ;;
		*) p="$WORKSPACE/$p" ;;
	esac
	o=$IFS
	IFS=/
	set -- $p
	IFS=$o
	out=""
	for s in "$@"; do
		case "$s" in
			""|.) ;;
			..) out=${out%/*} ;;
			*) out="$out/$s" ;;
		esac
	done
	printf '%s' "${out:-/}"
}

uname_s=$(uname -s 2>/dev/null || echo unknown)
case "$uname_s" in
	MINGW*|MSYS*|CYGWIN*) casefold=1 ;;
	*) casefold=0 ;;
esac

path_inside() {
	child=$(normpath "$1")
	parent=$(normpath "$2")
	if [ "$casefold" -eq 1 ]; then
		child=$(printf '%s' "$child" | tr 'A-Z' 'a-z')
		parent=$(printf '%s' "$parent" | tr 'A-Z' 'a-z')
	fi
	[ "$child" = "$parent" ] || case "$child" in
		"$parent"/*) return 0 ;;
		*) return 1 ;;
	esac
}

if path_inside "$BUILD_ROOT" "$WORKSPACE"; then
	die "build root must not be inside the workspace checkout directory: $BUILD_ROOT"
fi
for n in $(all_components); do
	repo="$WORKSPACE/$(comp_dir "$n")"
	if path_inside "$BUILD_ROOT" "$repo" || path_inside "$repo" "$BUILD_ROOT"; then
		die "build root must not overlap a component checkout: $BUILD_ROOT"
	fi
done

if [ -n "$GENERATOR" ]; then
	GEN="$GENERATOR"
	GEN_ARCH=""
	case "$GEN" in
		Visual\ Studio*) GEN_ARCH="-A x64" ;;
	esac
elif command -v ninja >/dev/null 2>&1; then
	GEN=Ninja
	GEN_ARCH=""
else
	GEN=""
	GEN_ARCH=""
	case "$uname_s" in
		MINGW*|MSYS*|CYGWIN*|Windows_NT)
			GEN="Visual Studio 18 2026"
			GEN_ARCH="-A x64"
			;;
		Darwin*)
			if command -v xcodebuild >/dev/null 2>&1; then
				GEN=Xcode
			else
				GEN="Unix Makefiles"
			fi
			;;
		*)
			GEN="Unix Makefiles"
			;;
	esac
fi

find_vs_candidate() {
	for root in "/c/Program Files/Microsoft Visual Studio" "/c/Program Files (x86)/Microsoft Visual Studio"; do
		[ -d "$root" ] || continue
		for f in "$root"/*/*/Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe; do
			if [ -f "$f" ]; then
				printf '%s' "$f"
				return 0
			fi
		done
	done
	return 1
}

CMAKE_BIN=${CMAKE_COMMAND:-${CMAKE:-}}
if [ -z "$CMAKE_BIN" ]; then
	candidate=$(command -v cmake 2>/dev/null || true)
	[ -n "$candidate" ] && CMAKE_BIN=$candidate
fi
if [ -z "$CMAKE_BIN" ]; then
	candidate=$(find_vs_candidate || true)
	[ -n "$candidate" ] && CMAKE_BIN=$candidate
fi
if [ -z "$CMAKE_BIN" ] && [ "$DRY_RUN" -eq 0 ]; then
	die "cmake was not found on PATH or in the Visual Studio CMake location"
fi
if [ -z "$CMAKE_BIN" ]; then
	CMAKE_BIN=cmake
	CTEST_BIN=ctest
else
	resolved=$(command -v "$CMAKE_BIN" 2>/dev/null || true)
	[ -n "$resolved" ] && CMAKE_BIN=$resolved
	CMAKE_DIR=$(CDPATH= cd -- "$(dirname -- "$CMAKE_BIN")" && pwd 2>/dev/null || echo .)
	case "$uname_s" in
		MINGW*|MSYS*|CYGWIN*|Windows_NT) CTEST_BIN="$CMAKE_DIR/ctest.exe" ;;
		*) CTEST_BIN="$CMAKE_DIR/ctest" ;;
	esac
fi

case "$GEN" in
	Visual\ Studio*) MULTI=1 ;;
	*) MULTI=0 ;;
esac

echo "workspace: $WORKSPACE"
echo "build root: $BUILD_ROOT"
echo "generator: $GEN"
echo "components: $ordered"

if [ "$CLEAN" -eq 1 ]; then
	if [ "$DRY_RUN" -eq 1 ]; then
		echo "clean: remove $BUILD_ROOT"
	elif [ -d "$BUILD_ROOT" ]; then
		rm -rf "$BUILD_ROOT"
	fi
fi

run_step() {
	step_name=$1
	step=$2
	log=$3
	shift 3
	if [ "$DRY_RUN" -eq 1 ]; then
		printf '  %s\n' "$*"
		return 0
	fi
	mkdir -p "$BUILD_ROOT"
	: >"$log"
	"$@" >"$log" 2>&1
	rc=$?
	if [ "$rc" -ne 0 ]; then
		echo "[$step_name] $step FAILED; log: $log" >&2
		return 1
	fi
	echo "[$step_name] $step: OK"
	return 0
}

for name in $ordered; do
	repo="$WORKSPACE/$(comp_dir "$name")"
	comp_build="$BUILD_ROOT/$name"
	log_cfg="$BUILD_ROOT/$name-configure.log"
	log_build="$BUILD_ROOT/$name-build.log"
	log_test="$BUILD_ROOT/$name-ctest.log"

	if [ "$BUILD_ONLY" -eq 0 ]; then
		set -- "$CMAKE_BIN" -S "$repo" -B "$comp_build" -G "$GEN"
		[ -n "$GEN_ARCH" ] && set -- "$@" "-A" "x64"
		if [ "$MULTI" -eq 0 ]; then
			set -- "$@" "-DCMAKE_BUILD_TYPE=$CONFIG"
		fi
		case "$name" in
			UIM)
				eng="$WORKSPACE/$(comp_dir engine)"
				set -- "$@" "-DZCSR_ENGINE_INCLUDE=$eng/include"
				;;
			runtime)
				eng="$WORKSPACE/$(comp_dir engine)"
				uim="$WORKSPACE/$(comp_dir UIM)"
				set -- "$@" "-DZCSR_ENGINE_DIR=$eng" "-DZCSR_UIM_DIR=$uim"
				;;
			editor)
				eng="$WORKSPACE/$(comp_dir engine)"
				uim="$WORKSPACE/$(comp_dir UIM)"
				rt="$WORKSPACE/$(comp_dir runtime)"
				set -- "$@" "-DZCSR_ENGINE_DIR=$eng" "-DZCSR_UIM_DIR=$uim" "-DZCSR_RUNTIME_DIR=$rt"
				;;
			tools)
				eng="$WORKSPACE/$(comp_dir engine)"
				rt="$WORKSPACE/$(comp_dir runtime)"
				set -- "$@" "-DZCSR_ENGINE_DIR=$eng" "-DZCSR_RUNTIME_DIR=$rt"
				;;
		esac
		echo "[$name] configure"
		run_step "$name" configure "$log_cfg" "$@" || exit 1
	fi

	if [ "$CONFIGURE_ONLY" -eq 0 ]; then
		set -- "$CMAKE_BIN" --build "$comp_build"
		[ "$MULTI" -eq 1 ] && set -- "$@" "--config" "$CONFIG"
		[ -n "$JOBS" ] && set -- "$@" "--parallel" "$JOBS"
		echo "[$name] build"
		run_step "$name" build "$log_build" "$@" || exit 1
	fi

	if [ "$SKIP_TESTS" -eq 0 ] && [ "$CONFIGURE_ONLY" -eq 0 ]; then
		set -- "$CTEST_BIN" "--test-dir" "$comp_build"
		[ "$MULTI" -eq 1 ] && set -- "$@" "-C" "$CONFIG"
		set -- "$@" "--output-on-failure"
		echo "[$name] ctest"
		run_step "$name" ctest "$log_test" "$@" || exit 1
	elif [ "$CONFIGURE_ONLY" -eq 1 ]; then
		echo "[$name] configure-only; build and ctest skipped"
	fi
done

echo "build request finished"
