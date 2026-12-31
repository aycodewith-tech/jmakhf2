# JMAK HF

### Local GGUF chat for HuggingFace models

![Python](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-informational)
![GUI](https://img.shields.io/badge/GUI-pywebview-4B8BBE)
![Engine](https://img.shields.io/badge/engine-llama.cpp-black)
![Offline](https://img.shields.io/badge/offline-100%25%20local-2ea44f)
![Version](https://img.shields.io/badge/version-1.0.0-blue)
![License](https://img.shields.io/badge/license-MIT-2ea44f)

**JMAK HF is a private, offline-first AI chat desktop app for HuggingFace GGUF models.**
It runs in its own native window, downloads models straight from HuggingFace, installs
them into your own library, and then answers questions on your machine with the Wi-Fi
turned off — no cloud, no account, no telemetry.

> Everything is local. Your prompts, your chats and your model files never leave the
> computer unless you ask the app to fetch a model.

A complete local LLM workstation in one window: search a model repository, pick a
quantisation, download it with live speed and ETA, load it into `llama.cpp`, chat with
streamed answers, attach your documents, and tune 29 engine parameters per model.

<p align="center">
  <img src="screenshots/chat-answer.png" alt="JMAK HF answering a question with a local Qwen2.5 model" width="900">
</p>

---

## Contents

- [Screenshots](#screenshots)
- [Why JMAK HF](#why-jmak-hf)
- [Feature tour](#feature-tour)
- [Requirements](#requirements)
- [Install](#install)
  - [The one-command install](#the-one-command-install)
  - [What the script does](#what-the-script-does)
  - [If the script stops](#if-the-script-stops)
  - [The manual route](#the-manual-route)
  - [Step 5: Install the inference engine](#step-5-install-the-inference-engine)
  - [Step 6: Verify the install](#step-6-verify-the-install)
- [Run it](#run-it)
  - [If a launcher does nothing](#if-a-launcher-does-nothing)
- [First run](#first-run)
- [Choosing a model](#choosing-a-model)
- [Where your stuff is stored](#where-your-stuff-is-stored)
- [Keyboard shortcuts](#keyboard-shortcuts)
- [Interface tour](#interface-tour)
- [Architecture](#architecture)
- [Performance notes](#performance-notes)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)
- [License](#license)
- [Credits](#credits)

---

## Screenshots

Every image below is a grab of the real running window — not a mock-up. They live in
[screenshots/](screenshots/) and can be regenerated with
`python tools/make_screenshots.py`, which drives the interface and captures the window
itself.

### Chat

![Chat: a streamed answer with tokens per second and timings](screenshots/chat-answer.png)

A real answer from `Qwen2.5-0.5B-Instruct-GGUF` running on the machine with the network
off. Under each reply: token count, tokens per second and the time it took. The sidebar
keeps every conversation, auto-titled from your first message.

![Chat: the welcome screen](screenshots/chat-welcome.png)

An empty conversation opens on the welcome screen, with one-click cards for the things you
are most likely to want next — browse the store, load a model, attach a document, pick a
theme.

### File attachments

![Chat: a file attached to a message and answered from its contents](screenshots/chat-attachments.png)

`project-phoenix.md` attached to the message and answered from its own contents. The chip
stays on the message, so follow-up questions and **Regenerate** still see the file.

![Chat: attachment chips above the composer](screenshots/chat-attachments-tray.png)

Picked files wait above the composer with their type, size, extracted characters and token
estimate. Remove one with the ✕ before sending, or just press send.

### Model store

![Model store: search results from HuggingFace](screenshots/model-store.png)

Search the HuggingFace GGUF catalogue, sort by downloads, likes, trending or recently
updated, or use one of the quick chips.

![Model store: the file list of one repository](screenshots/store-files.png)

Opening a repository lists every `.gguf` file with its size and quantisation. Files you
already have are marked **Installed**; the rest download in one click.

### Downloads

![Downloads: a transfer in progress with speed and ETA](screenshots/downloads.png)

Every transfer, live: state, progress, megabytes transferred, MB/s, ETA, and
**Cancel** / **Resume** / **Remove**. Close the app and the worker keeps going.

### My models

![My models: everything installed on this machine](screenshots/my-models.png)

Everything installed on the machine with its size, quantisation, source repository and
state. Load, eject, favourite, import a local `.gguf`, or delete.

### Model settings

![Model settings: the per-model parameter drawer](screenshots/model-settings.png)

Twenty-five live controls per model — sampling, repetition control, length, context and
performance — saved per model and applied on the next message.

### Settings

![Settings: themes, interface, chat behaviour, models and engine](screenshots/settings.png)

Themes, text size, animations, code wrapping, chat behaviour, the models folder, the
engine installer, the HuggingFace token and a full device report.

### Five themes

![The same conversation in all five themes](screenshots/themes.png)

Midnight, Aurora, Graphite, Sunrise and Ocean — the whole app re-skins instantly and the
choice is remembered. Individual full-size grabs:
[midnight](screenshots/chat-answer.png) ·
[aurora](screenshots/theme-aurora.png) ·
[graphite](screenshots/theme-graphite.png) ·
[sunrise](screenshots/theme-sunrise.png) ·
[ocean](screenshots/theme-ocean.png).

---

## Why JMAK HF

- **Your data stays yours** — models, chats, attachments and settings all live in a
  per-user folder on your disk. Chat works with the network blocked.
- **One window, no browser tab, no Electron** — the interface is HTML/CSS/JS rendered by
  pywebview through the operating system's own web engine (WebKit on macOS, WebView2 on
  Windows, GTK/WebKit2 or Qt WebEngine on Linux). The whole Python runtime is about
  120 MB instead of the several hundred MB a Chromium bundle costs.
- **A real model manager, not just a chat box** — search, browse files per repository,
  see quantisations and free-space warnings, download, resume, favourite, import a local
  `.gguf` from disk, and delete.
- **Downloads are not tied to the window** — close the app mid-transfer and the download
  keeps going. Reopen it and the Downloads section picks up exactly where the transfer is.

---

## Feature tour

### Native application window

The app opens as **JMAK HF** with its own title bar, remembers its window size between
launches, and can be closed to the desktop like any other application. No terminal has to
stay open and no browser is involved.

### HuggingFace model store

- Search GGUF repositories on HuggingFace with sort options for downloads, likes, trending
  and recently updated, plus quick chips for popular families (Qwen 2.5, Llama 3, Gemma,
  Phi-3, Mistral, SmolLM, TinyLlama, DeepSeek).
- Open a repository to see every `.gguf` file in it with its size and quantisation, and a
  warning when the file will not fit in your free disk space.
- Every card shows downloads, likes, how many GGUF files the repository holds, its
  tags, a `gated` tag when access is restricted, and an `in library` tag when you
  already own a model from it.
- **Offline tolerant** — search results and file lists are cached on disk, so the store
  still opens and shows what it knew the last time you were online.

### Downloads that survive closing the app

This is the part most desktop wrappers get wrong. In JMAK HF each download is a small job
record plus its own detached worker process:

- The transfer keeps running after you close the window, and even after the app process is
  killed. It is a separate operating-system process, not a thread inside the UI.
- The **Downloads** section lists every job live: file name, repository, state, progress
  bar, transferred/total, megabytes per second, ETA.
- States are explicit: `queued`, `starting`, `downloading`, `installed`, `cancelled`,
  `interrupted`, `error`.
- **Cancel**, **Resume** and **Remove** per job, plus **Clear finished** and **Open folder**.
- Interrupted or cancelled transfers resume from their `.part` file instead of starting
  over, and the finished file is verified against the size HuggingFace advertised.
- Up to **3 downloads run at once**; the rest queue and start automatically.
- A per-destination lock makes it impossible for two workers to append to the same file, so
  a double click can never corrupt a download.
- One toast per result — a finished, failed or cancelled download announces itself exactly
  once, and never repeats after you reopen the app.

### Fast local inference

- Powered by **`llama.cpp`** through `llama-cpp-python`, with token streaming so words
  appear as they are generated.
- Per-reply statistics: tokens per second, time to first token and context usage.
- **Stop** cancels generation mid-stream; **Regenerate** re-runs the last answer;
  **Continue** finishes an answer that was cut off.
- CPU threads default to the **physical core count** with the batch thread count matched to
  it. This is deliberate: `llama-cpp-python` otherwise uses every logical thread for prompt
  evaluation, which on hyper-threaded CPUs made the first token ~30× slower in my own
  measurements (10.2 s vs 0.27 s).
- **Any architecture your engine knows.** The app reads the architecture straight out of
  the GGUF header, so models such as `qwen2`, `qwen35`, `gemma4` and friends load and
  stream normally. If a model uses an architecture newer than your installed engine, you
  get a plain-English message naming the architecture, with a one-click **Install engine**
  in Settings instead of a silent failure.

### Thinking on and off

Reasoning models — Qwen 3 and Qwen 3.5, DeepSeek-R1 style distills, Gemma 4 with its
`thought` channel — write a chain of thought before they answer. That can be worth
hundreds of tokens, and on a small CPU machine it can take longer than the answer itself.

- A **Thinking** switch sits in the composer, right next to the paper-clip button. It is a
  real toggle: it shows `Thinking on` / `Thinking off` and remembers its state per model.
- **Thinking on** — the model reasons as it likes, and the thinking appears in a
  collapsible panel above the answer, with its own token count. It starts folded, so the
  reply stays the first thing you see, and it is saved with the conversation and restored
  when you reopen the chat.
- **Thinking off** — the model is told to answer directly, and Qwen 3-family models get the
  `/no_think` soft switch they are trained to obey. Anything they still think is parsed out
  before it reaches the screen or the transcript, so the reply is just the reply.
- The thinking is separated from the answer at the source, so it never pollutes the saved
  conversation, the token count of the answer, or a later **Continue**.
- Measured: Qwen 3.5 4B asked for `17 × 23` spent **303 tokens** thinking before a 5-token
  answer — 55 seconds. With Thinking off the same question took **61 tokens and 12
  seconds**, with the remaining 56 thinking tokens hidden. Same answer: `391`.

### Continue: pick the answer up where it stopped

- Every finished answer has a **Continue** button next to Copy and Regenerate.
- When an answer hits the `Max new tokens` limit the app says so: a small bar appears above
  the composer — *"The answer hit the token limit and was cut off"* — with a Continue button.
- Continue extends the **same** message: no new bubble, no duplicated text, no seam. The
  app rebuilds the model's own chat prompt and appends your half-written answer to it, so
  the model carries on from the very next word instead of starting again.
- If a model has no usable chat template, the app falls back to asking it to continue in
  words, and a repeated tail (the last sentence re-emitted verbatim) is trimmed.
- It also rescues the case where a reasoning model spends its whole budget thinking: raise
  `Max new tokens`, press Continue, or switch Thinking off.
- One tip: if you pinned a fixed **Seed**, the model reproduces the same text instead of
  carrying on. Set the seed back to `-1` and Continue behaves.

### Complete model settings

30 engine parameters, 25 of them exposed as live controls in the model settings drawer,
grouped into five sections:

- **Sampling** — temperature, top-p, top-k, min-p.
- **Repetition control** — repeat penalty, presence penalty, frequency penalty.
- **Length** — max new tokens, seed (fixed seed = reproducible answers).
- **Context and performance** — context size, batch size, CPU threads, GPU layers, flash
  attention, memory-map file, lock in RAM.
- **Advanced** — Mirostat 1/2 with target τ and rate η, typical-p, TFS-Z, chat template,
  stream tokens, stop sequences, system prompt.

The remaining five (repeat window, micro-batch, tokens to keep, context overflow strategy,
and the **thinking** switch) are tuned automatically or driven from the composer — the
thinking switch is the button described above, and it is remembered per model like every
other parameter here. Every value is validated and clamped, saved **globally and per
model**, and a change to a load-time option reloads the model automatically. **Reset** puts
all parameters back to the defaults for that model.

### File attachments

- Attach documents with the paper-clip button or by **dragging files onto the composer**.
- Plain text, markdown, logs, config files and source code are read directly; `.csv` and
  `.tsv` tables, `.json`, `.xml` and `.yaml` too.
- `.docx`, `.odt` and `.epub` are unpacked and their text extracted; `.pdf` is read with
  PyPDF2 or pdfminer (both are already present in the bundled environment).
- Images and other binaries are accepted but labelled honestly: a text-only GGUF model
  cannot look at a picture.
- Each chosen file appears as a chip above the composer with its type, name, size,
  extracted characters and approximate token cost, and a ✕ to drop it.
- Limits: 64 MB per file, 24,000 characters per file and 48,000 characters per message.
- Attachments are stored on the message, so **Regenerate** and follow-up questions still
  see the document.

### Chat management

- Conversations are saved to disk as you go, titled automatically from your first message,
  and can be pinned, renamed, deleted, exported as Markdown, copied or regenerated.
- Markdown rendering with headings, lists, quotes, links, inline code and fenced code
  blocks with per-block copy buttons — rendered offline by the app's own renderer.
- Streaming replies with a caret, a stop button while generating, and timings under each
  answer (can be switched off).
- Welcome cards on an empty conversation to get you started.

### Five themes, smooth by design

- **Midnight** — deep blue night.
- **Aurora** — violet and teal.
- **Graphite** — monochrome dark.
- **Sunrise** — warm light.
- **Ocean** — cool light.

Rounded corners, soft transitions and animated state changes throughout. The theme is
switched instantly from Settings and remembered between launches; text size, code
wrapping, smooth scrolling, compact sidebar, sidebar width and animations are all
adjustable.

### Hardware aware

On first launch the app detects your CPU, physical cores, total and available RAM and your
GPU, then picks safe settings and tells you which quantisation fits your machine. `GPU
layers` stays at 0 (pure CPU) by default, because that works on every operating system;
raise it if you have a CUDA, Metal or Vulkan build.

### Offline first

- Once a model is installed, chat needs no network at all.
- The store falls back to its disk cache and clearly labels results as cached.
- Settings carries a connection test, a full device report and a one-click reset.

---

## Requirements

- **Python 3.9 or newer.** Developed and tested on 3.11; 3.12 works; 3.13 is untested.
- **About 120 MB of disk** for the Python environment, plus whatever models you download
  (a 0.5B model is roughly 0.5 GB, an 8B model roughly 5 GB).
- **An operating system with a web engine.** macOS 10.13+ (WebKit), Windows 10 and 11
  (WebView2, already installed on Windows 11 and on current Windows 10), or Linux with
  GTK 3 + WebKit2 or Qt WebEngine.
- **Windows 8 and 8.1 need the WebView2 runtime installed by hand.** They ship without it,
  and without it Windows hands the window to the ancient Internet Explorer engine, where
  the interface loads but nothing responds. JMAK HF now detects that at startup and tells
  you to install *Microsoft Edge WebView2 Runtime* instead of leaving you with a frozen
  window.
- **A C++ compiler and CMake only when no prebuilt engine wheel exists for your
  platform** — Intel macOS, mainly. `setup.sh` installs CMake for you when Homebrew
  is present and prints the one command to run when it is not. See
  [Step 5](#step-5-install-the-inference-engine).

No GPU is required. CPU inference works everywhere; a GPU is a speed bonus.

---

## Install

Two ways in: run one script, or follow the six steps by hand. The script performs exactly
what the steps describe, in the same order, and skips anything already installed, so it is
safe to run again at any time.

### The one-command install

macOS and Linux, from inside the project folder:

```bash
bash setup.sh
```

Windows, from inside the project folder, or simply double-click the file:

```bat
setup.bat
```

That is the whole install. Expect about two minutes on Windows, Linux and Apple Silicon,
where a prebuilt engine wheel exists. On Intel macOS the engine has to be compiled and the
script says so before it starts; that adds five to twenty minutes, once.

When it finishes it prints the app's own environment report, followed by
`[ok] JMAK HF is ready to run`. Go to [Run it](#run-it).

### What the script does

One line per step, in this order:

- Finds a Python 3.9 or newer interpreter, preferring the versions this app has been tested
  on (3.11, then 3.12, 3.10, 3.9, 3.13), and never installs anything into it.
- Creates `./.venv`, or re-uses an existing one when it still runs. A `.venv` built on
  another machine is detected and rebuilt.
- Upgrades `pip`, `setuptools` and `wheel` inside the environment.
- Installs `pywebview`, `requests`, `psutil` and `huggingface_hub` from `requirements.txt`.
- Installs the inference engine: `llama-cpp-python` 0.3.38 as a prebuilt wheel where one
  exists for the platform, from source where one does not.
- Installs `pypdf` so `.pdf` attachments can be read. Optional; a failure here is ignored.
- Restores the executable bit on the launchers, which is the first thing a web upload loses.
- Runs `.venv/bin/python run.py --check` and reports what it found.

Options, identical on both scripts:

- `--check` — report on the current install and change nothing.
- `--rebuild` — delete `.venv` and install from scratch.
- `--no-engine` — everything except the inference engine.
- `--help` — the same list, in the terminal.
- `--no-pause` — Windows only; do not wait for a key press at the end.

### If the script stops

Every failure prints the one command that fixes it:

- **No Python found** — install from [python.org](https://www.python.org/downloads/) and run
  the script again.
- **Intel macOS, no compiler** — `xcode-select --install`, then run the script again.
- **Intel macOS, no CMake** — the script installs it with Homebrew when `brew` is present,
  otherwise it prints `brew install cmake` for you.
- **Linux, no compiler** — install `build-essential` and `cmake` with your package manager,
  then run the script again.
- **No network** — reconnect and run it again.

There is nothing to clean up first. A re-run skips every step that already succeeded, which
is also why the last step after a failed engine build is simply to run the script again.

### The manual route

If you would rather see each command, or the script cannot run on your machine, the six
steps below are what it does.

#### Step 1: Get the project folder

Clone it, download it as a ZIP, or copy the folder from a USB stick. Put it somewhere
permanent — your home directory, a projects folder, `Documents`. Every path inside the app
is resolved relative to that folder, so it can be moved later.

- **Git** — `git clone https://github.com/aycodewith-tech/jmakhf.git`
- **ZIP** — download it from the green **Code** button on GitHub and unzip it.

One warning, in case the files travelled through a web uploader or a ZIP made on another
machine: the executable bits on the launchers are lost, and macOS quarantines anything it
downloaded. Both are fixed in three seconds — see [Run it](#run-it).

#### Step 2: Install Python 3.9 or newer

- **macOS** — the installer from [python.org](https://www.python.org/downloads/) or
  `brew install python@3.11`. Check with `python3 --version`.
- **Windows** — the installer from [python.org](https://www.python.org/downloads/). Tick
  **Add python.exe to PATH** on the first screen. Check with `py -3 --version`.
- **Linux** — `sudo apt install python3 python3-venv python3-pip` (Debian/Ubuntu),
  `sudo dnf install python3 python3-pip` (Fedora).

#### Step 3: Create the virtual environment

From inside the project folder:

```bash
# macOS and Linux
python3 -m venv .venv

# Windows
py -3 -m venv .venv
```

This creates a `.venv/` folder holding a private copy of the interpreter and the packages
JMAK HF needs, so nothing is installed system-wide. The launchers look for this folder
first and `run.py` re-launches itself inside it, so every command below names
`.venv/bin/python` (macOS, Linux) or `.venv\Scripts\python` (Windows) explicitly and never
depends on which Python happens to be first on your PATH.

#### Step 4: Install the dependencies

macOS and Linux:

```bash
.venv/bin/python -m pip install -r requirements.txt
```

Windows:

```bat
.venv\Scripts\python -m pip install -r requirements.txt
```

The list is small on purpose — `pywebview` for the window, `llama-cpp-python` for the
inference engine, `requests` for the HuggingFace API, `psutil` for hardware detection,
`huggingface_hub` for model metadata.

Optional, for PDF attachments:

```bash
.venv/bin/python -m pip install PyPDF2      # or: pdfminer.six
```

Without a PDF reader everything else still works; only `.pdf` attachments are refused, with
a message that says so.

#### Step 5: Install the inference engine

This is the step that decides whether you can chat, so it is worth doing deliberately.

JMAK HF needs **`llama-cpp-python` 0.3.38 or newer**. That version bundles a `llama.cpp`
new enough to load the newest GGUF architectures (`qwen35`, `gemma4`, and everything older
than them). An older engine installs fine and then refuses those models with a message
naming the architecture it cannot read.

PyPI publishes 0.3.38 as **source only** — there is no wheel there. The project's author
publishes prebuilt wheels on his own index, and it covers most platforms:

- Windows x64 (`win_amd64`) — wheel available.
- Linux x86_64 and aarch64, glibc and musl — wheels available.
- macOS 11+ on Apple Silicon (`arm64`) — wheel available.
- Linux riscv64 and WebAssembly — wheels available.
- **Intel macOS (`macosx_x86_64`) — no 0.3.38 wheel.** The newest wheel there is 0.3.2
  from 2023, which is too old to load `qwen35` or `gemma4`.

So on Windows, Linux and Apple Silicon one command installs the engine without compiling:

```bash
.venv/bin/python -m pip install --upgrade llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```

```bat
.venv\Scripts\python -m pip install --upgrade llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```

Where no wheel exists — Intel macOS, or an unusual Python version — pip compiles the engine
from source. That needs a toolchain first:

- **macOS** — `xcode-select --install`, then `brew install cmake`.
- **Windows** — the *Desktop development with C++* workload from
  [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/),
  plus CMake.
- **Linux** — `sudo apt install build-essential cmake`.

Then:

```bash
.venv/bin/python -m pip install --upgrade llama-cpp-python
```

Compiling takes roughly five to twenty minutes on a laptop CPU and is a one-off. On an Intel
Mac it took five minutes here and produces a 0.3.38 engine that loads every architecture
the app knows.

There is also a button inside the app: **Settings → Install engine**, which runs
`pip install --upgrade llama-cpp-python` in the background and reports the result. It is
the convenient route on macOS and Linux; on Windows it will try to compile, so prefer the
wheel command above.

For GPU offload, reinstall the engine with the backend switched on, then raise `GPU layers`
in the model settings drawer (99 means "as many layers as will fit"):

```bash
CMAKE_ARGS="-DGGML_CUDA=on" .venv/bin/python -m pip install llama-cpp-python --upgrade --force-reinstall --no-cache-dir
```

Use `-DGGML_VULKAN=on` for Vulkan. On Apple Silicon the prebuilt `arm64` wheel already
carries Metal, so no rebuild is needed there.

Check what you ended up with:

```bash
.venv/bin/python -c "import llama_cpp; print(llama_cpp.__version__)"
```

`0.3.38` or higher means you are ready.

#### Step 6: Verify the install

```bash
.venv/bin/python tools/selftest.py --headless     # 20 checks, about 10 seconds
.venv/bin/python tools/selftest.py                # 46 checks, opens the real window
```

Every check prints `PASS` or `FAIL` and the run ends with a count. A clean install reports
`0 failed` in both. The headless run includes an `engine importable` check, which is the
one that catches a missing or wrong engine before you ever open a chat.

---

## Run it

Pick whichever line matches your platform. All four end up in the same window.

- **macOS** — double-click **`JMAK HF.command`**, or run `open "JMAK HF.app"` from Terminal.
- **Windows** — double-click **`JMAK HF.bat`**.
- **Linux** — run `./jmak-hf.sh`, or copy `jmak-hf.desktop` to
  `~/.local/share/applications/` for a menu entry with the app icon.
- **Any operating system from a terminal** — `.venv/bin/python run.py`

### If a launcher does nothing

Two pitfalls, both created by copying files around rather than by the app itself.

**The executable bit was lost.** This happens to every file uploaded through a web
interface. The symptom on macOS is a `.command` file that opens in TextEdit instead of
running; on Linux, `./jmak-hf.sh: Permission denied`. Fix it once:

```bash
chmod +x setup.sh "JMAK HF.command" jmak-hf.sh run.py "JMAK HF.app/Contents/MacOS/JMAKHF" tools/make_mac_app.sh
```

`bash setup.sh` does this for you as its last step, so a scripted install never leaves
the launchers dead.

Or skip the bit entirely by handing the file to the shell:

```bash
bash "JMAK HF.command"          # macOS
bash jmak-hf.sh                 # Linux
```

**macOS quarantined the bundle.** Anything unzipped from a download is flagged by
Gatekeeper, and the `.app` answers with "cannot be opened because it is from an
unidentified developer" or "is damaged and should be moved to the Trash". Clear the flag:

```bash
xattr -dr com.apple.quarantine "JMAK HF.app"
```

Right-click → **Open** works too, but only once per bundle.

To rebuild the bundle from scratch after moving the folder, run
`bash tools/make_mac_app.sh`. The generated `.app` works out its project root from its own
location, so it keeps working wherever the project folder is cloned or copied.

### Command-line flags

```bash
python run.py --check          # environment report: python, platform, packages
python run.py --install-deps   # install the dependencies for the current interpreter
python run.py --version        # print "JMAK HF 1.0.0"
```

One subtlety worth knowing: `--check` and `--version` report on the interpreter you call
them with and deliberately skip the jump into `.venv`. To see what the app itself will see,
use the environment interpreter:

```bash
.venv/bin/python run.py --check
```

That prints one line per dependency, ending with the engine, for example
`llama-cpp-python (inference engine) : OK 0.3.38`.

---

## First run

1. The app opens on the **Model store** and shows the most downloaded GGUF repositories.
2. Pick one — `Qwen/Qwen2.5-0.5B-Instruct-GGUF` is a good first download at around 470 MB.
3. Choose a quantisation (`Q4_K_M` is the usual sweet spot) and press **Download**. Watch
   it in the **Downloads** section, or just close the app — it will finish without you.
4. The model appears in **My models**. Press **Load & chat**.
5. Type a message. From now on, the chat works with Wi-Fi off.

---

## Choosing a model

Rough guide for `Q4_K_M`, the best quality-to-size balance for most people. The app shows
the same recommendation in Settings, based on your detected RAM.

- **8 GB RAM** — 0.5B to 1.5B models.
- **16 GB RAM** — 3B to 8B models.
- **32 GB RAM** — up to around 13B, or 8B at `Q5_K_M` / `Q6_K`.
- **48 GB or more** — larger models and `Q8_0`.

A few practical notes:

- A bigger quantisation is not always better. A 4B model at `Q8_0` will be slower than an
  8B at `Q4_K_M` and usually not smarter.
- Models that are still downloading appear with a `.part` file and are not usable until the
  download completes.
- If a model refuses to load, the error message now names the architecture it needs.

---

## Where your stuff is stored

Everything lives in a single per-user folder, which keeps the app portable and private.

- **macOS** — `~/Library/Application Support/JMAK HF/`
- **Windows** — `%LOCALAPPDATA%\JMAK HF\`
- **Linux** — `~/.local/share/jmak-hf/`

Inside it:

- `models/` — your GGUF files.
- `chats/` — one JSON file per conversation.
- `attachments/` — text extracted from the files you attached.
- `downloads/jobs/` — one JSON job record per download, written by the detached worker.
- `cache/` — installed-model index and the offline store cache.
- `settings.json` — theme, interface options, model parameters, per-model overrides,
  HuggingFace token.
- `logs/jmak-hf.log` — the application log, and `logs/downloads.log` — what the
  download workers did.

Set `JMAKHF_HOME=/some/path` before launching to relocate the whole set.

---

## Keyboard shortcuts

- `Enter` — send the message (can be turned off in Settings).
- `Shift+Enter` — new line.
- `Cmd/Ctrl+Enter` — send, even when Enter is set to insert a newline.
- `Cmd/Ctrl+K` or `Cmd/Ctrl+N` — new chat.
- `Cmd/Ctrl+,` — open Settings.
- `Esc` — close the model settings drawer or the file picker.

---

## Interface tour

### Sidebar

The brand, a new-chat button, five destinations — **Chat**, **Model store**, **My models**,
**Downloads** and **Settings** — the conversation list, and a live model pill with badges
for connection state, engine status and RAM. The Downloads entry carries a badge showing
how many transfers are running right now.

### Chat

Welcome cards on an empty conversation, streamed replies with a blinking caret, timings
under each answer, copy, regenerate and continue, a stop button while generating, and a
composer that grows with your text.

The paper-clip button attaches files; they show as chips above the composer and on the sent
message. The **Thinking** pill next to it switches reasoning on and off for the model you
are using. Thinking an answer out shows up in a fold-out panel above the reply; an answer
that was cut off shows a bar with a Continue button above the composer.

### Model store

Search field, sort selector, quick chips, and cards showing downloads, likes, tags and
whether a repository is already in your library. Opening a card lists every `.gguf` file
with its size, quantisation and a free-space warning; a download shows a progress bar with
MB/s and ETA and can be cancelled from there too.

### My models

Every installed model with its size, quantisation, source repository and path. Load or
eject, favourite, open the per-model settings, or delete with a confirmation. You can also
**import a `.gguf` file** you already have on disk, and open the models folder directly.

### Downloads

Every job, live: file, repository, state badge, progress bar, transferred/total, MB/s, ETA,
and **Resume** / **Cancel** / **Remove**, plus **Clear finished** and **Open folder**.

### Model settings drawer

The 25 live controls described above, saved per model, with a reset.

### Settings

Theme picker, text size, animations, code wrapping, chat behaviour, models folder, engine
install and status refresh, HuggingFace token, connection test, a full device report and a
one-click reset.

---

## Architecture

```
run.py                  launcher: venv bootstrap, environment check, CLI flags
app/
  main.py               creates the pywebview window, saves the window size on exit
  api.py                the API the interface calls; all long work runs on worker threads
  engine.py             llama.cpp wrapper: load, stream, cancel, context fitting
  reasoning.py          splits a streamed answer into thinking and the actual reply
  hub.py                HuggingFace search, file listing, resumable downloads, cache
  downloads.py          download jobs, supervisor, detach and resume logic
  download_worker.py    the detached process that performs one download
  attachments.py        text extraction for attached files
  registry.py           installed-model index derived from the models folder
  chats.py              conversation persistence and Markdown export
  settings.py           settings model, validation and clamping
  hardware.py           CPU / RAM / GPU detection and recommended defaults
  config.py             cross-platform paths and constants
  ui/
    index.html
    css/themes.css      five themes as CSS custom properties
    css/app.css         layout, components, animations
    js/markdown.js      offline Markdown renderer
    js/app.js           state, rendering, IPC with the backend
tools/                  the test suite and build helpers (see Testing)
JMAK HF.app             macOS bundle
JMAK HF.command          macOS launcher
JMAK HF.bat              Windows launcher
jmak-hf.sh              Linux launcher
jmak-hf.desktop         Linux desktop entry
setup.sh                one-command setup for macOS and Linux
setup.bat               one-command setup for Windows
requirements.txt
```

**Data flow.** JavaScript calls `pywebview.api.<method>()`. Python does the work on a
worker thread and queues everything it wants to say (`onChatToken`, `onDownload`,
`onChatDone`, ...). The page collects those events with `events_drain()` on a short timer
while something is happening and a slow one when idle, then calls the matching
`window.JMAK.on*()` handler. Nothing is ever evaluated into the page from a background
thread — see
[Windows startup and responsiveness](#windows-startup-and-responsiveness) for why that
matters. Streamed tokens are coalesced on the way in, so a fast model costs one round trip
per tick instead of one per token. Downloads never run in the UI process at all: the
supervisor starts a detached worker, and both sides communicate only through the job file.

**Cross-platform.** macOS, Windows and Linux are handled by the same code. The only
platform-specific parts are the data directory, the launcher script and how a process is
detached from its parent (`start_new_session` on POSIX, `DETACHED_PROCESS` plus
`CREATE_NEW_PROCESS_GROUP` on Windows).

---

## Performance notes

- CPU threads default to the physical core count, so hyper-threading does not slow down
  prompt evaluation.
- Batch size 256 is the default; 128 to 256 is usually optimal on CPUs.
- `GPU layers` is 0 by default. With a CUDA, Metal or Vulkan build, raise it (for example
  to 99) in the model settings drawer.
- Memory-mapping is on by default, which keeps RAM use low; "Lock in RAM" prevents swapping.
- Reference numbers measured on an Intel i5-8257U (4 cores, 16 GB) with
  Qwen2.5-0.5B-Instruct Q4_K_M: model load 0.65 s, first token 0.25 s, generation around
  34 tokens per second.
- A 4B model at `Q8_0` in 16 GB of RAM will run, but slowly. Quantisation and size matter
  more than anything else in the settings.
- **Thinking is not free.** The same question costs 5 tokens when the model answers directly
  and 300+ when it reasons first; see
  [Thinking on and off](#thinking-on-and-off). On a CPU small models spend most of their
  time in the reasoning, so the switch is the single biggest speed lever for those models.

### Windows startup and responsiveness

An earlier build was painfully slow to open and could freeze on Windows. The causes were
found and fixed, and each one has a test:

- **Startup waited for hardware probes and the network.** On Windows the GPU name was read
  by running `wmic` (6 s timeout) and then `powershell` (8 s timeout) — twice — and
  `bootstrap()` also made a blocking HTTP request to huggingface.co. A slow or offline
  machine sat on a blank window for up to about 25 seconds. The GPU is now read straight
  from the registry (instant, no subprocess), the full hardware report is cached on disk and
  refreshed in the background, and connectivity is checked asynchronously — the window
  paints at once and the details arrive a moment later.
- **Progress was pushed into the page from worker threads.** `window.evaluate_js` on
  Windows waits on a semaphore with **no timeout**, so a progress push that arrived before
  the page was ready blocked that thread for good. Every notification and token is now
  queued in the backend and collected by the page on its own schedule, which also merges
  bursts into one round trip.
- **Chat answers re-rendered the whole transcript** on every finished reply, and the
  markdown of a long answer was re-parsed every 55 ms. The finished bubble is now rebuilt
  on its own, and the paint interval scales with the length of the answer.
- **Idle polling.** The Downloads list was re-read every 1.2 s forever and every job file
  re-parsed on every tick; both are now adaptive and cached until the file actually changes.

Measured with the slow paths faked (`tools/startup_test.py`): `bootstrap()` **0.17 s**
instead of **18.29 s + 6.01 s**, and a cached start 0.001 s.

---

## Testing

Every test prints `PASS` or `FAIL` per check and exits non-zero on failure. The GUI tests
drive the real pywebview window, not a mock.

```bash
# is everything installed? one line per dependency, changes nothing
bash setup.sh --check

# back-end only, about 10 seconds
.venv/bin/python tools/selftest.py --headless

# back-end plus the real window (46 checks)
.venv/bin/python tools/selftest.py

# download a GGUF from HuggingFace, load it, generate, then prove chat works with sockets blocked
.venv/bin/python tools/model_test.py --all

# every complete model in the library loads and streams; unknown architectures are reported clearly
.venv/bin/python tools/model_compat_test.py

# real chat in the real window: streaming, timings, saved conversation, stop button
.venv/bin/python tools/gui_chat_test.py

# real download through the store UI, ending in "Installed"
.venv/bin/python tools/gui_store_test.py

# attachments in the real window: chips, question, correct answer from the file
.venv/bin/python tools/gui_attach_test.py

# a model with a brand-new architecture loads, answers, and raises no error toast
.venv/bin/python tools/gui_anymodel_test.py

# downloads outlive the app: kill it mid-transfer, resume from the .part
.venv/bin/python tools/download_survive_test.py

# the Downloads section in the real window, including close, reopen and re-attach
.venv/bin/python tools/gui_downloads_test.py

# exactly one notification per download result, never a repeating toast
.venv/bin/python tools/notify_test.py

# thinking: tag splitting (even mid-tag), the on/off prompt switch, continue de-duplication
.venv/bin/python tools/reasoning_test.py

# startup never blocks: a 9 s GPU probe and a 6 s dead network are faked, bootstrap must return
.venv/bin/python tools/startup_test.py

# the Thinking switch and the Continue button in the real window
.venv/bin/python tools/gui_think_continue_test.py

# re-shoot every image in screenshots/ from the real window (macOS)
.venv/bin/python tools/make_screenshots.py
```

The test suite was written alongside the features and is the reason this README does not
contain guesses: the numbers above were measured, not estimated.

---

## Troubleshooting

**Settings says "Not installed (ModuleNotFoundError: No module named 'llama_cpp')" — but I did install it**

The app is running on a different interpreter from the one you installed into. The ordinary
cause, and the one worth checking first, is a missing project environment: a fresh clone
never contains `.venv`, because a virtual environment is not stored in git. Without it the
launchers fall back to the system Python, which has `pywebview` but no engine. Create the
environment and put the engine inside it. `bash setup.sh` does all of the following in
one go:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install --upgrade llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
.venv/bin/python -c "import llama_cpp; print(llama_cpp.__version__)"
```

Then quit the app completely and open it again. If the last command prints a version number
the engine is definitely in the project environment. If the app still reports it missing you
are launching a different copy of the folder — the `root` line printed by
`.venv/bin/python run.py --check` tells you which copy is running.

**"This model needs the 'xyz' architecture…"**

The model is newer than your engine. Update the engine:
`.venv/bin/python -m pip install --upgrade llama-cpp-python`. Engine 0.3.38 or newer covers
the newest architectures.

**The engine install failed while compiling**

Read the last lines of the pip output. `CMake is not installed` and `No CMAKE_CXX_COMPILER
could be found` both mean the toolchain from
[Step 5](#step-5-install-the-inference-engine) is missing — Xcode command line tools plus
CMake on macOS, Visual Studio Build Tools plus CMake on Windows, `build-essential` plus
CMake on Linux. On Windows it is almost always faster to take the prebuilt wheel with
`--extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu` than to compile.

**A launcher does nothing when double-clicked**

The executable bit was stripped, usually by uploading the files through a web interface.
See [If a launcher does nothing](#if-a-launcher-does-nothing).

**macOS refuses to open the app bundle**

Gatekeeper has quarantined it: `xattr -dr com.apple.quarantine "JMAK HF.app"`. See
[If a launcher does nothing](#if-a-launcher-does-nothing).

**The window is blank on Linux**

Install a web engine: `sudo apt install python3-gi gir1.2-webkit2-4.1` for GTK and
WebKit2, or `python3-pyqt5.qtwebengine` for Qt WebEngine. The app detects what is available
and falls back to a local HTTP server.

**Windows: the app takes ages to open, or the window freezes**

Update to the current build — the blocking hardware probe, the blocking network check and
the unsafe progress push described under
[Windows startup and responsiveness](#windows-startup-and-responsiveness) are fixed. If you
still see a slow first start after an update, delete
`%LOCALAPPDATA%\JMAK HF\cache\hardware.json` and start once more: the hardware report is
then recomputed in the background while the window is already usable.

**Windows: the window opens but nothing responds, or buttons do nothing**

That is the old Internet Explorer engine, which Windows falls back to when the WebView2
runtime is missing — normal on a stock Windows 8 or 8.1. Install *Microsoft Edge WebView2
Runtime* from Microsoft and start the app again; current builds say this in a dialog instead
of opening a dead window.

**Windows: the model answers, but the window stutters while it types**

Lower `Max new tokens`, and switch **Thinking** off for models that reason first — that is
what the button in the composer is for. The paint rate now adapts to the length of the
answer instead of re-rendering four times a second.

**A repository says it is gated**

Create a HuggingFace read token and paste it into Settings, in the HuggingFace section.

**Downloads are slow**

Speed depends on HuggingFace's CDN. Cancelled or interrupted downloads resume from where
they stopped, so closing the app to come back later costs you nothing.

**A model fails to load with a GPU error**

Set `GPU layers` back to 0 in the model settings drawer. Pure CPU works everywhere.

**PDF attachments say the reader is missing**

Install one of the optional readers: `.venv/bin/python -m pip install PyPDF2` or
`pdfminer.six`.

**The app will not start after moving the folder**

Re-run the launcher (`JMAK HF.command`, `JMAK HF.bat`, `jmak-hf.sh`) or `python run.py`.
If you use the macOS bundle, rebuild it with `bash tools/make_mac_app.sh` so it points at
the new location.

---

## Known limitations

- **Text only.** A text GGUF model cannot see images, so attached images are stored and
  flagged but not interpreted.
- **Downloads were proven on macOS.** The Windows and Linux detach flags are implemented
  (`DETACHED_PROCESS`, `CREATE_NEW_PROCESS_GROUP`) and the logic is shared, but those paths
  could not be executed on a Mac.
- **Cloud models are not supported.** JMAK HF only runs local GGUF files; it will never
  fall back to an online API.
- **Switching thinking off is a soft switch.** The model is told not to reason and Qwen 3
  models get the `/no_think` switch they were trained on, and any reasoning that still comes
  back is stripped. A model that ignores both will still spend a few dozen tokens thinking —
  measured at 56 tokens instead of 303 on Qwen 3.5 4B — but you never see it.
- **Continue relies on the model's chat template.** The app renders the template and
  appends the unfinished answer, which is what makes the join seamless; models with no
  template at all fall back to asking the model to continue in words, which is less exact.
  A fixed `Seed` also makes a model repeat itself rather than carry on.
- **The Windows fixes were verified on macOS.** The slow paths were reproduced with fakes
  (`tools/startup_test.py`) and every other fix runs everywhere, but the WebView2 check and
  the registry GPU read could only be executed on Windows itself.

---

## License

JMAK HF is released under the [MIT License](LICENSE).

- **Use it for anything** — personal, commercial, private or public.
- **Modify it, fork it, ship it** — no permission needed.
- **The only condition** — keep the copyright notice and the permission notice in
  copies or substantial portions of the software.
- **No warranty** — the software is provided as is.

```
MIT License

Copyright (c) 2026 JMAK
```

The full text is in [LICENSE](LICENSE). Dependencies and the models you download keep
their own licences; see [Credits](#credits).

---

## Credits

Built with [llama.cpp](https://github.com/ggerganov/llama.cpp) via
[llama-cpp-python](https://github.com/abetlen/llama-cpp-python),
[pywebview](https://pywebview.flowrl.com/) for the native window, and the
[HuggingFace Hub](https://huggingface.co/) for model discovery and downloads.

Model files are downloaded from their original repositories and keep their original
licenses. Check the model card before you use a model for anything serious.
