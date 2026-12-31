#!/usr/bin/env bash
# =====================================================================
#  JMAK HF — one-command setup for macOS and Linux
#
#  What it does, in order:
#    1. finds a Python 3.9 or newer interpreter
#    2. creates ./.venv  (re-uses it when it already works)
#    3. installs pywebview, requests, psutil and huggingface_hub
#    4. installs the inference engine: a prebuilt wheel when one exists
#       for your platform, a source build when one does not
#    5. restores the executable bits on the launchers
#    6. runs the app's own environment check and reports the result
#
#  Usage:
#     bash setup.sh              install, or repair an existing install
#     bash setup.sh --check      report only, change nothing
#     bash setup.sh --rebuild    throw away .venv and install from scratch
#     bash setup.sh --no-engine  install everything except llama-cpp-python
#     bash setup.sh --help
#
#  Windows users: run setup.bat instead.
# =====================================================================
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT" || exit 1

VENV="$ROOT/.venv"
VENV_PY="$VENV/bin/python"
WHEEL_INDEX="https://abetlen.github.io/llama-cpp-python/whl/cpu"

MODE="install"      # install | check
REBUILD=0
WITH_ENGINE=1

# ---------------------------------------------------------------- output
if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then
  B=$'\033[1m'; DIM=$'\033[2m'; RED=$'\033[31m'; GRN=$'\033[32m'
  YEL=$'\033[33m'; CYA=$'\033[36m'; OFF=$'\033[0m'
else
  B=""; DIM=""; RED=""; GRN=""; YEL=""; CYA=""; OFF=""
fi

rule()  { printf '%s%s%s\n' "$DIM" "------------------------------------------------------------" "$OFF"; }
title() { printf '\n%s%s%s\n' "$B" "$*" "$OFF"; rule; }
step()  { printf '\n%s> %s%s\n' "$B$CYA" "$*" "$OFF"; }
ok()    { printf '%s  [ok] %s%s\n' "$GRN" "$*" "$OFF"; }
note()  { printf '%s       %s%s\n' "$DIM" "$*" "$OFF"; }
warn()  { printf '%s  [!]  %s%s\n' "$YEL" "$*" "$OFF"; }
die()   { printf '\n%s  [x]  %s%s\n\n' "$RED" "$*" "$OFF"; exit 1; }

usage() {
  cat <<'EOF'
JMAK HF — setup

  bash setup.sh              install, or repair an existing install
  bash setup.sh --check      report on the current install, change nothing
  bash setup.sh --rebuild    delete .venv and install from scratch
  bash setup.sh --no-engine  install everything except the inference engine
  bash setup.sh --help       this text

Windows: run setup.bat instead.
EOF
}

for arg in "$@"; do
  case "$arg" in
    --check|--dry-run) MODE="check" ;;
    --rebuild)         REBUILD=1 ;;
    --no-engine)       WITH_ENGINE=0 ;;
    -h|--help)         usage; exit 0 ;;
    *) printf 'setup.sh: unknown option %s\n\n' "$arg" >&2; usage; exit 2 ;;
  esac
done

case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*|Windows_NT)
    die "This looks like Windows. Run setup.bat instead (double-click it)." ;;
esac

title "JMAK HF — setup"
note "project folder : $ROOT"

# ------------------------------------------------------------- 1. python
score_of() {  # $1 = interpreter path -> prints a preference rank, fails if unusable
  # The versions this app has been tested on come first; newest last.
  "$1" - <<'PYEOF' 2>/dev/null
import sys
if sys.version_info < (3, 9):
    sys.exit(1)
order = [(3, 11), (3, 12), (3, 10), (3, 9), (3, 13), (3, 14)]
v = sys.version_info[:2]
rank = 100 - order.index(v) * 10 if v in order else 5
print(rank)
PYEOF
}

collect_candidates() {
  local v d n
  for v in 3.14 3.13 3.12 3.11 3.10 3.9; do
    for d in /opt/homebrew/bin /usr/local/bin /usr/bin \
             "/Library/Frameworks/Python.framework/Versions/$v/bin"; do
      [ -x "$d/python$v" ] && printf '%s\n' "$d/python$v"
    done
    n="$(command -v "python$v" 2>/dev/null || true)"
    [ -n "$n" ] && printf '%s\n' "$n"
  done
  d="/Library/Frameworks/Python.framework/Versions/Current/bin/python3"
  [ -x "$d" ] && printf '%s\n' "$d"
  for n in python3 python; do
    d="$(command -v "$n" 2>/dev/null || true)"
    [ -n "$d" ] && printf '%s\n' "$d"
  done
  return 0
}

pick_python() {
  local best="" best_score=-1 cand score
  while IFS= read -r cand; do
    [ -n "$cand" ] || continue
    [ -x "$cand" ] || continue
    score="$(score_of "$cand")" || continue
    [ -n "$score" ] || continue
    # an Apple stub in /usr/bin only wins when nothing else is available
    case "$cand" in
      /usr/bin/python*) [ "$best_score" -gt 0 ] && continue ;;
    esac
    if [ "$score" -gt "$best_score" ]; then
      best="$cand"; best_score="$score"
    fi
  done
  [ -n "$best" ] && printf '%s' "$best"
}

PY="$(collect_candidates | pick_python)"

step "Python"
if [ -n "$PY" ]; then
  ok "found $("$PY" -V 2>&1) at $PY"
else
  warn "no Python 3.9 or newer found"
  echo
  echo "       Install one first, then run this script again:"
  echo "         macOS   : https://www.python.org/downloads/   or   brew install python@3.11"
  echo "         Debian  : sudo apt install python3 python3-venv python3-pip"
  echo "         Fedora  : sudo dnf install python3 python3-pip"
  echo "         Arch    : sudo pacman -S python"
  exit 1
fi

# ----------------------------------------------------------- 2. the venv
venv_works() { [ -x "$VENV_PY" ] && "$VENV_PY" -c 'import sys' >/dev/null 2>&1; }

if [ "$REBUILD" = "1" ] && [ -d "$VENV" ]; then
  step "Removing the old virtual environment"
  rm -rf "$VENV" && ok "deleted .venv"
fi

step "Virtual environment"
if venv_works; then
  ok "re-using $("$VENV_PY" -V 2>&1) in .venv"
else
  if [ -d "$VENV" ]; then
    warn "the existing .venv is broken or was built on another machine — recreating it"
    rm -rf "$VENV"
  fi
  if [ "$MODE" = "check" ]; then
    warn ".venv does not exist yet — run  bash setup.sh  to create it"
  else
    "$PY" -m venv "$VENV" \
      || die "could not create .venv. On Debian/Ubuntu install python3-venv first: sudo apt install python3-venv"
    venv_works || die "the new .venv does not run. Try another Python, e.g. brew install python@3.11"
    ok "created .venv with $("$VENV_PY" -V 2>&1)"
  fi
fi

# ------------------------------------------------ 3. the app dependencies
platform_wheel() {
  case "$(uname -s)" in
    Darwin)
      case "$(uname -m)" in arm64) echo yes ;; *) echo no ;; esac ;;
    Linux)
      case "$(uname -m)" in x86_64|amd64|aarch64|arm64|riscv64) echo yes ;; *) echo no ;; esac ;;
    *) echo no ;;
  esac
}

if venv_works && [ "$MODE" != "check" ]; then
  step "App dependencies"
  "$VENV_PY" -m pip install --quiet --upgrade pip setuptools wheel \
    || warn "could not upgrade pip — continuing with the version already there"

  CORE_REQ="$(mktemp -t jmakhf-requirements 2>/dev/null || echo "/tmp/jmakhf-requirements.$$")"
  grep -v -E '^[[:space:]]*llama-cpp-python' "$ROOT/requirements.txt" > "$CORE_REQ" \
    || die "could not read requirements.txt"
  if "$VENV_PY" -m pip install --quiet -r "$CORE_REQ"; then
    ok "pywebview, requests, psutil, huggingface_hub"
  else
    rm -f "$CORE_REQ"
    die "installing the dependencies failed. Check your network connection and run setup.sh again."
  fi
  rm -f "$CORE_REQ"

  for extra in pypdf pdfminer.six; do
    if "$VENV_PY" -m pip install --quiet "$extra" >/dev/null 2>&1; then
      note "optional PDF reader for attachments: $extra"
      break
    fi
  done
fi

# ------------------------------------------------------ 4. the engine
engine_version() {
  [ -x "$VENV_PY" ] || return 1
  "$VENV_PY" -c 'import llama_cpp; print(getattr(llama_cpp, "__version__", "unknown"))' 2>/dev/null
}

build_tools_ready() {
  local cc=""
  if [ "$(uname -s)" = "Darwin" ]; then
    if ! xcode-select -p >/dev/null 2>&1; then
      warn "the C++ compiler is missing (Xcode Command Line Tools)"
      echo "       Install it with:  xcode-select --install"
      echo "       then run  bash setup.sh  again — everything else is already done."
      return 1
    fi
  else
    for cc in cc gcc clang; do
      command -v "$cc" >/dev/null 2>&1 && break
      cc=""
    done
    if [ -z "$cc" ]; then
      warn "no C++ compiler found"
      echo "       Debian/Ubuntu : sudo apt install build-essential cmake"
      echo "       Fedora        : sudo dnf install gcc-c++ cmake"
      echo "       Arch          : sudo pacman -S base-devel cmake"
      echo "       then run  bash setup.sh  again — everything else is already done."
      return 1
    fi
  fi

  if ! command -v cmake >/dev/null 2>&1; then
    if [ "$(uname -s)" = "Darwin" ] && command -v brew >/dev/null 2>&1; then
      step "cmake is missing — installing it with Homebrew (one-off)"
      brew install cmake || { warn "brew install cmake failed"; return 1; }
      command -v cmake >/dev/null 2>&1 || { warn "cmake is still not on PATH"; return 1; }
      ok "cmake installed"
    else
      warn "cmake is missing"
      echo "       macOS         : brew install cmake"
      echo "       Debian/Ubuntu : sudo apt install cmake"
      echo "       Fedora        : sudo dnf install cmake"
      echo "       Arch          : sudo pacman -S cmake"
      echo "       then run  bash setup.sh  again — everything else is already done."
      return 1
    fi
  fi
  return 0
}

if venv_works && [ "$MODE" != "check" ] && [ "$WITH_ENGINE" = "1" ]; then
  step "Inference engine (llama-cpp-python)"
  if existing="$(engine_version)"; then
    ok "already installed: llama-cpp-python $existing"
  else
    WHEEL="$(platform_wheel)"
    installed=0

    if [ "$WHEEL" = "yes" ]; then
      note "a prebuilt wheel exists for this platform — installing it"
      if "$VENV_PY" -m pip install --quiet --only-binary llama-cpp-python \
           --extra-index-url "$WHEEL_INDEX" "llama-cpp-python>=0.3.0"; then
        installed=1
        ok "prebuilt wheel installed"
      else
        warn "no prebuilt wheel matched this Python version — falling back to a source build"
        WHEEL="no"
      fi
    fi

    if [ "$installed" = "0" ] && [ "$WHEEL" = "no" ]; then
      if [ "$(uname -s)" = "Darwin" ] && [ "$(uname -m)" = "x86_64" ]; then
        note "Intel macOS has no prebuilt wheel, so the engine is compiled here"
      else
        note "no prebuilt wheel exists for this platform, so the engine is compiled here"
      fi
      if build_tools_ready; then
        NCPU="$(getconf _NPROCESSORS_ONLN 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 4)"
        export CMAKE_BUILD_PARALLEL_LEVEL="$NCPU"
        note "compiling with $NCPU parallel jobs — usually 5 to 20 minutes, once"
        note "the last line of the pip output should read: Successfully installed llama-cpp-python"
        printf '\n'
        if "$VENV_PY" -m pip install --no-binary llama-cpp-python "llama-cpp-python>=0.3.0"; then
          installed=1
          ok "compiled and installed"
        else
          warn "the source build failed"
          echo "       Usually a missing build tool. Check with:"
          echo "         macOS : xcode-select -p   and   cmake --version"
          echo "         Linux : g++ --version     and   cmake --version"
          echo "       then run  bash setup.sh  again — it skips everything already done."
        fi
      fi
    fi

    if [ "$installed" = "1" ]; then
      if v="$(engine_version)"; then
        ok "engine importable: llama-cpp-python $v"
      else
        warn "the engine installed but does not import — the app would report it as missing"
      fi
    fi
  fi
fi

# ---------------------------------------------- 5. launcher permissions
if [ "$MODE" != "check" ]; then
  step "Launcher permissions"
  fixed=0
  for f in "JMAK HF.command" "jmak-hf.sh" "run.py" "setup.sh" \
           "JMAK HF.app/Contents/MacOS/JMAKHF" "tools/make_mac_app.sh"; do
    if [ -f "$ROOT/$f" ] && [ ! -x "$ROOT/$f" ]; then
      chmod +x "$ROOT/$f" && fixed=$((fixed + 1))
    fi
  done
  if [ "$fixed" -gt 0 ]; then
    ok "made $fixed launcher(s) executable again"
  else
    ok "launchers are already executable"
  fi
fi

# ------------------------------------------------------- 6. the verdict
step "Environment check"
CORE_OK=0
ENGINE_OK=0
if venv_works; then
  "$VENV_PY" "$ROOT/run.py" --check
  "$VENV_PY" -c 'import webview, requests, psutil' >/dev/null 2>&1 && CORE_OK=1
  "$VENV_PY" -c 'import llama_cpp' >/dev/null 2>&1 && ENGINE_OK=1
else
  warn "no usable .venv yet — nothing to check"
fi

printf '\n'
title "Done"
if [ "$MODE" = "check" ]; then
  note "report only — nothing was changed"
elif [ "$CORE_OK" = "1" ] && [ "$ENGINE_OK" = "1" ]; then
  ok "JMAK HF is ready to run"
elif [ "$CORE_OK" = "1" ]; then
  warn "the app will open, but the inference engine is still missing — see the report above"
else
  warn "the install is incomplete — see the report above"
fi

printf '\n%sStart it:%s\n' "$B" "$OFF"
if [ "$(uname -s)" = "Darwin" ]; then
  note "double-click  JMAK HF.command"
  note "or in Terminal:  open \"JMAK HF.app\""
else
  note "./jmak-hf.sh"
fi
note "or from any terminal:  .venv/bin/python run.py"

printf '\n%sYour models and chats are stored outside this folder:%s\n' "$B" "$OFF"
if [ "$(uname -s)" = "Darwin" ]; then
  note "~/Library/Application Support/JMAK HF"
else
  note "~/.local/share/JMAK HF"
fi
printf '\n'
