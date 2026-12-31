"""Hardware detection and smart defaults (cross platform).

Used to pick safe defaults for n_threads / n_ctx / n_gpu_layers and to show the
user what the app is running on, plus a hint of which quantisation fits their RAM.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import threading
import time
from typing import Any, Callable, Dict, List, Optional

from .config import CACHE_DIR, IS_MAC, IS_WIN, IS_LINUX

try:
    import psutil  # type: ignore
except Exception:  # pragma: no cover
    psutil = None  # type: ignore


def _total_ram_bytes() -> int:
    if psutil is not None:
        try:
            return int(psutil.virtual_memory().total)
        except Exception:
            pass
    try:
        if IS_MAC:
            out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], timeout=5)
            return int(out.strip())
        pages = os.sysconf("SC_PHYS_PAGES")
        page_size = os.sysconf("SC_PAGE_SIZE")
        return int(pages) * int(page_size)
    except Exception:
        return 0


def _available_ram_bytes() -> int:
    if psutil is not None:
        try:
            return int(psutil.virtual_memory().available)
        except Exception:
            pass
    return 0


_CPU_NAME: Optional[str] = None


def _cpu_name() -> str:
    global _CPU_NAME
    if _CPU_NAME:
        return _CPU_NAME
    try:
        if IS_MAC:
            _CPU_NAME = subprocess.check_output(
                ["sysctl", "-n", "machdep.cpu.brand_string"], timeout=5
            ).decode().strip()
            return _CPU_NAME
        if IS_WIN:
            return os.environ.get("PROCESSOR_IDENTIFIER", platform.processor() or "CPU")
        with open("/proc/cpuinfo", "r", encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                if line.lower().startswith("model name"):
                    _CPU_NAME = line.split(":", 1)[1].strip()
                    return _CPU_NAME
    except Exception:
        pass
    _CPU_NAME = platform.processor() or platform.machine() or "CPU"
    return _CPU_NAME


def _gpu_info() -> Dict[str, Any]:
    """Best-effort GPU description + whether llama.cpp can offload to it."""
    info = {"name": "", "vendor": "", "vram_gb": 0.0, "accelerated": False,
            "backend": "cpu", "note": ""}
    try:
        if IS_MAC:
            info["name"] = "Apple GPU" if platform.machine() == "arm64" else "Apple / Intel GPU"
            info["vendor"] = "Apple"
            info["backend"] = "metal"
            # Metal is only usable on Apple Silicon + recent macOS with the metal build
            metal_lib = False
            try:
                import llama_cpp, os as _os  # type: ignore
                libdir = _os.path.join(_os.path.dirname(llama_cpp.__file__), "lib")
                metal_lib = any("metal" in f for f in _os.listdir(libdir))
            except Exception:
                pass
            info["accelerated"] = bool(platform.machine() == "arm64" and metal_lib)
            info["note"] = ("Metal GPU offload available" if info["accelerated"]
                            else "CPU inference (BLAS accelerated)")
        elif IS_WIN:
            names = _win_gpu_names()
            if not names:
                # registry read failed – fall back to a (slow) shell query, but
                # never let it run for long: this used to add ~15 s to startup
                out = ""
                try:
                    out = subprocess.check_output(
                        ["powershell", "-NoProfile", "-Command",
                         "(Get-CimInstance Win32_VideoController).Name"],
                        timeout=5, stderr=subprocess.DEVNULL,
                    ).decode(errors="ignore")
                except Exception:
                    out = ""
                names = [l.strip() for l in out.splitlines() if l.strip() and "Name" not in l]
            if names:
                info["name"] = names[0]
            low = " ".join(names).lower()
            if "nvidia" in low:
                info["vendor"] = "NVIDIA"
                info["backend"] = "cuda"
                info["accelerated"] = _has_nvidia_smi()
            elif "amd" in low or "radeon" in low:
                info["vendor"] = "AMD"
                info["backend"] = "vulkan"
            else:
                info["vendor"] = "Intel"
            info["note"] = ("GPU offload available" if info["accelerated"]
                            else "CPU inference")
        else:  # Linux
            name = ""
            if shutil.which("lspci"):
                try:
                    out = subprocess.check_output(["lspci"], timeout=6).decode(errors="ignore")
                    for line in out.splitlines():
                        if "VGA" in line or "3D controller" in line:
                            name = line.split(":", 2)[-1].strip()
                            break
                except Exception:
                    pass
            info["name"] = name
            low = name.lower()
            if "nvidia" in low:
                info["vendor"] = "NVIDIA"
                info["backend"] = "cuda"
                info["accelerated"] = _has_nvidia_smi()
            elif "amd" in low:
                info["vendor"] = "AMD"
                info["backend"] = "vulkan"
            info["note"] = ("GPU offload available" if info["accelerated"]
                            else "CPU inference")
    except Exception as exc:  # never break the app because of detection
        info["note"] = f"detection issue: {exc}"
    return info


def _has_nvidia_smi() -> bool:
    if not shutil.which("nvidia-smi"):
        return False
    try:
        subprocess.check_output(["nvidia-smi", "-L"], timeout=5, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


def _win_gpu_names() -> List[str]:
    """GPU names straight from the registry – no subprocess, no delay."""
    try:
        import winreg  # type: ignore
    except Exception:
        return []
    names: List[str] = []
    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as key:
            i = 0
            while True:
                try:
                    sub = winreg.EnumKey(key, i)
                except OSError:
                    break
                i += 1
                if not str(sub).isdigit():
                    continue
                try:
                    with winreg.OpenKey(key, sub) as sk:
                        desc, _ = winreg.QueryValueEx(sk, "DriverDesc")
                        if desc:
                            names.append(str(desc))
                except Exception:
                    pass
    except Exception:
        return []
    return names


_CACHE_FILE = CACHE_DIR / "hardware.json"
CACHE_TTL = 6 * 3600
_refresh_lock = threading.Lock()
_refreshing = False
_pending_callbacks: List[Callable[[Dict[str, Any]], None]] = []


def _read_cache() -> Optional[Dict[str, Any]]:
    try:
        return json.loads(_CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None


def _write_cache(data: Dict[str, Any]) -> None:
    try:
        _CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        _CACHE_FILE.write_text(json.dumps({"_ts": time.time(), "data": data}), encoding="utf-8")
    except Exception:
        pass


def refresh_async(on_ready: Optional[Callable[[Dict[str, Any]], None]] = None) -> None:
    """Recompute the full summary (GPU probe included) off the UI thread.

    A second caller while a refresh is already running simply waits for the
    same result instead of starting another probe.
    """
    global _refreshing, _pending_callbacks
    with _refresh_lock:
        if on_ready:
            _pending_callbacks.append(on_ready)
        if _refreshing:
            return
        _refreshing = True

    def work() -> None:
        global _refreshing, _pending_callbacks
        try:
            data = summary()
            _write_cache(data)
            with _refresh_lock:
                callbacks, _pending_callbacks = _pending_callbacks, []
            for cb in callbacks:
                try:
                    cb(data)
                except Exception:
                    pass
        finally:
            with _refresh_lock:
                _refreshing = False

    threading.Thread(target=work, name="jmak-hardware", daemon=True).start()


def summary_cached(on_ready: Optional[Callable[[Dict[str, Any]], None]] = None) -> Dict[str, Any]:
    """Never-blocking variant of :func:`summary` used on the startup path.

    Returns the cached summary when it is fresh, otherwise the part that can be
    read instantly and refreshes the rest in the background (``on_ready`` is
    called with the complete dict when it lands).
    """
    cached = _read_cache()
    if cached and cached.get("data") and (time.time() - float(cached.get("_ts") or 0)) < CACHE_TTL:
        return cached["data"]
    quick = summary(quick=True)
    refresh_async(on_ready)
    return quick


def recommended_quant(ram_gb: float) -> str:
    if ram_gb >= 48:
        return "Q8_0 / f16 (up to 30B+)"
    if ram_gb >= 32:
        return "Q6_K / Q5_K_M (up to 13B)"
    if ram_gb >= 16:
        return "Q4_K_M (7B–8B sweet spot)"
    if ram_gb >= 8:
        return "Q4_K_M (3B–4B)"
    return "Q4_K_M (0.5B–1.5B)"


def defaults_for_hardware(gpu: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Safe, fast defaults for this machine."""
    logical = os.cpu_count() or 4
    phys = None
    if psutil is not None:
        try:
            phys = psutil.cpu_count(logical=False)
        except Exception:
            phys = None
    cores = int(phys or max(1, logical // 2))
    ram_gb = _total_ram_bytes() / (1024 ** 3)
    n_ctx = 4096 if ram_gb >= 8 else 2048
    return {
        "n_threads": int(max(1, cores)),
        "n_batch": 256,
        "n_ubatch": 256,
        "n_ctx": n_ctx,
        "n_gpu_layers": 0,
        "use_mmap": True,
        "use_mlock": False,
        "flash_attn": False,
    }


def summary(quick: bool = False) -> Dict[str, Any]:
    """Everything the UI needs for the system panel.

    ``quick=True`` skips the GPU probe (the only slow part on Windows) so the
    window can paint immediately.
    """
    cpus = os.cpu_count() or 1
    total = _total_ram_bytes()
    avail = _available_ram_bytes()
    ram_gb = round(total / (1024 ** 3), 1)
    if quick:
        cached = _read_cache() or {}
        gpu = (cached.get("data") or {}).get("gpu") or {
            "name": "", "vendor": "", "vram_gb": 0.0, "accelerated": False,
            "backend": "cpu", "note": "detecting…"}
    else:
        gpu = _gpu_info()
    try:
        free_disk = round(shutil.disk_usage(os.path.expanduser("~")).free / (1024 ** 3), 1)
    except Exception:
        free_disk = 0.0
    engine_version = ""
    engine_ok = False
    try:
        import llama_cpp  # type: ignore
        engine_version = getattr(llama_cpp, "__version__", "") or "installed"
        engine_ok = True
    except Exception as exc:
        engine_version = f"not installed ({exc.__class__.__name__})"
    try:
        import webview  # type: ignore  # noqa: F401
        webview_ok = True
    except Exception:
        webview_ok = False
    return {
        "os": platform.system(),
        "os_release": platform.release(),
        "os_label": f"{platform.system()} {platform.release()}",
        "arch": platform.machine(),
        "hostname": platform.node(),
        "cpu": _cpu_name(),
        "cpu_cores": cpus,
        "cpu_physical_cores": (lambda: (psutil.cpu_count(logical=False) if psutil else None) or 0)(),
        "ram_gb": ram_gb,
        "ram_available_gb": round(avail / (1024 ** 3), 1) if avail else 0.0,
        "gpu": gpu,
        "free_disk_gb": free_disk,
        "engine_ready": engine_ok,
        "engine_version": engine_version,
        "webview_ready": webview_ok,
        "recommended_quant": recommended_quant(ram_gb),
        "defaults": defaults_for_hardware(gpu),
    }
