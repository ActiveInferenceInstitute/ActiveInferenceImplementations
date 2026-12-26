#!/usr/bin/env bash
#
# Single entry point for every gate of this repository. Each arm is separately
# runnable, and `.github/workflows/ci.yml` calls the same arms, so a local run
# and CI never diverge.
#
#   ./run.sh                # default arm: test-fast
#   ./run.sh setup          # Julia environment, notebook runtime, IJulia kernel
#   ./run.sh lint           # syntax checks (Julia, Python, JSON, shell)
#   ./run.sh test-fast      # static gates: no RxInfer, no inference
#   ./run.sh test           # full suite (includes the static gates)
#   ./run.sh docs           # links, timing table and Normal evidence
#   ./run.sh gnn            # GNN conformance against specs/gnn-pin.json
#   ./run.sh contract       # canonical Education checker (requires courses checkout)
#   ./run.sh notebooks      # execute both notebooks into _build/executed
#   ./run.sh gate           # every gate arm above, failures aggregated
#   ./run.sh --list         # print the arm names, one per line
#
# The GNN arm uses, in order of precedence: $GNN_RUNTIME_PYTHON, a
# $GNN_ROOT checkout run with ${GNN_PYTHON:-python3}, or a runtime it provisions
# from the pin into `_build/gnn-runtime` with `uv`.
#
# The notebooks arm requires the hash-verified runtime provisioned by setup
# in `_build/notebook-runtime`.

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
ROOT=$(pwd)
BUILD="$ROOT/_build"
GNN_PIN="specs/gnn-pin.json"
GNN_REQUIREMENTS="specs/gnn-runtime-requirements.txt"
NOTEBOOK_REQUIREMENTS="specs/notebook-runtime-requirements.txt"
NOTEBOOK_RUNTIME="$BUILD/notebook-runtime"
IJULIA_VERSION="1.34.4"

JULIA_BIN=${JULIA_BIN:-julia}
PYTHON_BIN=${PYTHON_BIN:-python3}

ARMS=(setup lint test-fast test docs gnn contract notebooks gate)
MEASURED_ARMS=(lint test-fast test docs gnn contract notebooks)
NOTEBOOKS=(RxInfer.jl/00_intro.ipynb RxInfer.jl/01_message_passing.ipynb)

usage() {
    sed -n '3,30p' "$0" | sed 's/^# \{0,1\}//'
}

pin_field() {
    "$PYTHON_BIN" -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' \
        "$GNN_PIN" "$1"
}

gnn_runtime() {
    local runtime="$BUILD/gnn-runtime"
    local commit fingerprint
    commit=$(pin_field commit)
    fingerprint=$("$PYTHON_BIN" -c \
        'import hashlib, sys; print(sys.argv[1] + ":" + hashlib.sha256(open(sys.argv[2], "rb").read()).hexdigest())' \
        "$commit" "$GNN_REQUIREMENTS")
    if [ -x "$runtime/bin/python" ] && [ "$(cat "$runtime/.pin-commit" 2>/dev/null || true)" = "$fingerprint" ]; then
        printf '%s\n' "$runtime/bin/python"
        return 0
    fi
    command -v uv >/dev/null 2>&1 || {
        echo "gnn arm: uv is required to provision the pinned runtime (or set GNN_RUNTIME_PYTHON / GNN_ROOT+GNN_PYTHON)" >&2
        return 2
    }
    local repository
    repository=$(pin_field repository)
    mkdir -p "$BUILD"
    # The pin and the pinned helper requirements together identify the runtime.
    uv python install 3.12 >/dev/null
    uv venv --clear --python 3.12 "$runtime" >/dev/null
    uv pip install --python "$runtime/bin/python" --link-mode=copy \
        --require-hashes -r "$GNN_REQUIREMENTS" >/dev/null
    uv pip install --python "$runtime/bin/python" --link-mode=copy --no-deps \
        "generalized-notation-notation @ git+${repository}@${commit}" >/dev/null
    printf '%s\n' "$fingerprint" > "$runtime/.pin-commit"
    printf '%s\n' "$runtime/bin/python"
}

notebook_requirements_fingerprint() {
    "$PYTHON_BIN" -c \
        'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' \
        "$NOTEBOOK_REQUIREMENTS"
}

notebook_runtime_ready() {
    [ -x "$NOTEBOOK_RUNTIME/bin/python" ] &&
        [ -r "$NOTEBOOK_RUNTIME/.requirements.sha256" ] &&
        [ "$(<"$NOTEBOOK_RUNTIME/.requirements.sha256")" = "$1" ]
}

arm_setup() {
    local fingerprint
    fingerprint=$(notebook_requirements_fingerprint)
    if ! notebook_runtime_ready "$fingerprint"; then
        command -v uv >/dev/null 2>&1 || {
            echo "setup: uv is required to provision the notebook runtime" >&2
            return 2
        }
        mkdir -p "$BUILD"
        uv venv --clear --python 3.12 "$NOTEBOOK_RUNTIME" >/dev/null
        # Resolve dependencies during installation so an incomplete lock cannot
        # pass. Wheels avoid fetching unhashed build dependencies for sdists.
        if ! uv pip install --python "$NOTEBOOK_RUNTIME/bin/python" \
            --require-hashes --only-binary :all: -r "$NOTEBOOK_REQUIREMENTS" >/dev/null; then
            echo "setup: could not install the hash-verified notebook runtime; see docs/guides/notebooks.md for the complete lock requirements" >&2
            return 2
        fi
        printf '%s\n' "$fingerprint" > "$NOTEBOOK_RUNTIME/.requirements.sha256"
    fi
    "$JULIA_BIN" --project=. -e 'using Pkg; Pkg.instantiate()'
    # Never install the notebook kernel in the scientific project, even if
    # the caller selected that project through JULIA_PROJECT.
    local -x JUPYTER_DATA_DIR="$BUILD/jupyter"
    local kernel_project="$BUILD/ijulia"
    local -x JULIA_LOAD_PATH="@:@stdlib"
    mkdir -p "$kernel_project"
    if ! "$JULIA_BIN" --startup-file=no --project="$kernel_project" -e \
        'using IJulia; exit(pkgversion(IJulia) == VersionNumber(only(ARGS)) ? 0 : 1)' \
        "$IJULIA_VERSION" >/dev/null 2>&1; then
        "$JULIA_BIN" --startup-file=no --project="$kernel_project" -e \
            'using Pkg; Pkg.add(PackageSpec(name="IJulia", version=VersionNumber(only(ARGS))))' \
            "$IJULIA_VERSION"
    fi
    # `specname` keeps the kernelspec exactly `julia-1.13`, which is what the
    # notebooks request; `--project=@.` keeps this repository's Project.toml.
    "$JULIA_BIN" --startup-file=no --project="$kernel_project" -e \
        'using IJulia; @assert pkgversion(IJulia) == VersionNumber(only(ARGS));
         kernel_env = dirname(Base.active_project());
         load_path = join(["@", kernel_env, "@stdlib"], Sys.iswindows() ? ";" : ":");
         IJulia.installkernel("julia-1.13", "--project=@.", specname="julia-1.13",
                              env=Dict("JULIA_LOAD_PATH" => load_path))' \
        "$IJULIA_VERSION"
}

arm_lint() {
    "$JULIA_BIN" --startup-file=no --history-file=no -e \
        'for f in ARGS; Meta.parseall(read(f, String)); end' \
        src/spec_reader.jl test/static_tests.jl test/runtests.jl scripts/capture_normal.jl
    local script
    for script in scripts/*.py; do
        "$PYTHON_BIN" -c 'import sys; compile(open(sys.argv[1], encoding="utf-8").read(), sys.argv[1], "exec")' \
            "$script"
    done
    "$PYTHON_BIN" -c 'import json,sys; [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:]]' \
        "$GNN_PIN" "${NOTEBOOKS[@]}"
    bash -n run.sh
}

# Fail early, with the fix, when Project.toml's packages are not installed in
# the active depot (a fresh host), instead of a stack trace from `using`.
require_julia_packages() {
    "$JULIA_BIN" --project=. --startup-file=no --history-file=no -e '
        import TOML
        deps = keys(get(TOML.parsefile(Base.active_project()), "deps", Dict()))
        missing = filter(collect(deps)) do name
            pkg = Base.identify_package(name)
            pkg === nothing || Base.locate_package(pkg) === nothing
        end
        if !isempty(missing)
            println(stderr, "Julia packages not installed: ", join(sort(missing), ", "))
            println(stderr, "Run ./run.sh setup (or: julia --project=. -e \"using Pkg; Pkg.instantiate()\") first.")
            exit(3)
        end'
}

arm_test_fast() {
    require_julia_packages || return
    "$JULIA_BIN" --project=. test/static_tests.jl
}

arm_test() {
    require_julia_packages || return
    "$JULIA_BIN" --project=. test/runtests.jl
}

arm_docs() {
    "$PYTHON_BIN" scripts/check_docs_links.py
    "$PYTHON_BIN" scripts/measure_gates.py --check
    "$PYTHON_BIN" scripts/normal_figures.py --check
}

arm_gnn() {
    if [ -n "${GNN_RUNTIME_PYTHON:-}" ]; then
        "$PYTHON_BIN" scripts/validate_gnn_spec.py \
            --gnn-runtime "$GNN_RUNTIME_PYTHON" --julia "$JULIA_BIN" --json
    elif [ -n "${GNN_ROOT:-}" ]; then
        "$PYTHON_BIN" scripts/validate_gnn_spec.py \
            --gnn-root "$GNN_ROOT" --python "${GNN_PYTHON:-$PYTHON_BIN}" \
            --julia "$JULIA_BIN" --json
    else
        local runtime
        runtime=$(gnn_runtime)
        "$PYTHON_BIN" scripts/validate_gnn_spec.py \
            --gnn-runtime "$runtime" --julia "$JULIA_BIN" --json
    fi
    # Offline unit tests of the validator's own failure modes (standard library,
    # no network).
    "$PYTHON_BIN" -m unittest discover -s test -p 'test_*.py'
}

arm_contract() {
    local checker="${EDUCATION_ROOT:-$ROOT/../courses}/software/scripts/check_education_contract.py"
    if [ ! -f "$checker" ]; then
        echo "contract arm: canonical checker not found at $checker; set EDUCATION_ROOT to a courses checkout" >&2
        return 2
    fi
    "$PYTHON_BIN" -B "$checker" specs/education/implementations.json
}

arm_notebooks() {
    local fingerprint
    fingerprint=$(notebook_requirements_fingerprint)
    if ! notebook_runtime_ready "$fingerprint"; then
        echo "notebooks: no hash-verified runtime for $NOTEBOOK_REQUIREMENTS; run ./run.sh setup" >&2
        return 2
    fi
    # macOS: FFMPEG_jll (loaded by Plots) needs libssl.3 through
    # DYLD_FALLBACK_LIBRARY_PATH; see the environment note in README.md. The
    # directory is absent on Linux, so CI is unaffected.
    if [ -d /opt/homebrew/opt/openssl@3/lib ]; then
        export DYLD_FALLBACK_LIBRARY_PATH="/opt/homebrew/opt/openssl@3/lib:/usr/lib${DYLD_FALLBACK_LIBRARY_PATH:+:$DYLD_FALLBACK_LIBRARY_PATH}"
    fi
    if [ ! -s "$BUILD/jupyter/kernels/julia-1.13/kernel.json" ]; then
        echo "notebooks: missing checkout-local Julia kernel; run ./run.sh setup" >&2
        return 2
    fi
    local -x JUPYTER_PATH="$BUILD/jupyter${JUPYTER_PATH:+:$JUPYTER_PATH}"
    mkdir -p "$BUILD/executed"
    "$NOTEBOOK_RUNTIME/bin/python" -I -m nbconvert --to notebook --execute \
        --ExecutePreprocessor.timeout=1800 \
        --output-dir "$BUILD/executed" "${NOTEBOOKS[@]}"
}

run_arm() {
    case "$1" in
        setup) arm_setup ;;
        lint) arm_lint ;;
        test-fast) arm_test_fast ;;
        test) arm_test ;;
        docs) arm_docs ;;
        gnn) arm_gnn ;;
        contract) arm_contract ;;
        notebooks) arm_notebooks ;;
        *) echo "unknown arm: $1" >&2; usage >&2; return 64 ;;
    esac
}

if [ $# -eq 0 ]; then
    set -- test-fast
fi

case "$1" in
    -h|--help)
        usage
        exit 0
        ;;
    --list)
        printf '%s\n' "${ARMS[@]}"
        exit 0
        ;;
    gate)
        failed=""
        for arm in "${MEASURED_ARMS[@]}"; do
            printf '\n=== %s ===\n' "$arm"
            # A fresh process, not run_arm: calling the function under `if !`
            # disables errexit inside it, so an early failing command (for
            # example the link checker) would be masked by a later passing one.
            if ! bash "$ROOT/run.sh" "$arm"; then
                failed="${failed}${failed:+ }${arm}"
            fi
        done
        if [ -n "$failed" ]; then
            printf '\nfailed arms: %s\n' "$failed" >&2
            exit 1
        fi
        printf '\nall arms passed\n'
        ;;
    *)
        run_arm "$1"
        ;;
esac
