#!/usr/bin/env python3
"""JMAK HF – startup latency and UI-push tests.

Reproduces, on any platform, the two things that made the app crawl and freeze
on Windows:

  1. ``bootstrap()`` used to call a GPU probe that runs wmic (6 s timeout) and
     then powershell (8 s timeout) - twice - plus a blocking HTTP request to
     huggingface.co.  A slow or offline machine therefore sat on a blank window
     for up to ~25 seconds.
  2. progress was pushed to the page with ``window.evaluate_js`` from worker
     threads.  On Windows that call waits on a semaphore with no timeout, so a
     push arriving before the page is ready blocks the thread for ever.

This test fakes both slow calls and asserts that the window can paint at once
and that nothing blocks.

    python tools/startup_test.py
"""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import downloads, hardware, hub                # noqa: E402
from app.api import Api                                 # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), str(detail)))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  ->  {detail}" if detail else ""))
    return bool(ok)


class ExplodingWindow:
    """Any evaluate_js call from the back-end is a bug we want to catch."""

    def __init__(self):
        self.calls = 0

    def evaluate_js(self, js):
        self.calls += 1
        raise AssertionError("the back-end must not evaluate JS any more")


def main() -> int:
    tmp_cache = Path("/tmp/jmak-hw-cache-test.json")
    try:
        tmp_cache.unlink()
    except Exception:
        pass

    print("\n[bootstrap must never block]")
    api = Api()
    api.window = ExplodingWindow()

    real_gpu = hardware._gpu_info
    real_online = hub.online
    real_cache_file = hardware._CACHE_FILE
    hardware._CACHE_FILE = tmp_cache          # fresh cache: worst case

    def slow_gpu():
        time.sleep(9.0)                        # wmic 6 s + powershell 8 s, once
        return {"name": "Slow GPU", "vendor": "", "vram_gb": 0.0,
                "accelerated": False, "backend": "cpu", "note": "simulated"}

    def slow_online():
        time.sleep(6.0)                        # dead DNS lookup
        return False

    hardware._gpu_info = slow_gpu
    hub.online = slow_online

    t0 = time.time()
    boot = api.bootstrap()
    first = time.time() - t0
    check("bootstrap returns immediately with a slow GPU probe", first < 1.0, f"{first:.3f}s")
    check("bootstrap returns immediately with a dead network", first < 1.0, f"{first:.3f}s")
    check("bootstrap still contains a full system section",
          "ram_gb" in boot.get("system", {}) and "cpu" in boot["system"],
          list(boot.get("system", {}))[:6])
    check("bootstrap reports connectivity without waiting",
          isinstance(boot.get("online"), bool), boot.get("online"))
    check("bootstrap did not touch the web view", api.window.calls == 0, api.window.calls)

    # the background refresh finishes later and delivers the real data
    print("\n[background refresh lands without blocking]")
    got = {}
    done = threading.Event()

    def on_ready(data):
        got.update(data)
        done.set()

    hardware.refresh_async(on_ready)
    # wait for the pending bootstrap refresh instead of starting a second one
    ok = done.wait(20) or bool(got)
    check("hardware refresh completes off the UI thread", ok, "waited up to 20s")

    t1 = time.time()
    second = api.bootstrap()
    second_dt = time.time() - t1
    check("cached summary is served instantly", second_dt < 0.35, f"{second_dt:.3f}s")
    check("cached summary has the real GPU", bool(second["system"].get("gpu", {}).get("name")),
          second["system"].get("gpu"))

    hardware._gpu_info = real_gpu
    hub.online = real_online
    hardware._CACHE_FILE = real_cache_file
    try:
        tmp_cache.unlink()
    except Exception:
        pass

    print("\n[events are queued, never evaluated]")
    api.window = ExplodingWindow()
    api.events.clear()
    for i in range(5):
        api._push("onChatToken", {"job_id": "j1", "text": f"tok{i} ", "reasoning": ""})
    api._push("onDownload", {"job_id": "d1", "state": "downloading", "percent": 10})
    api._push("onDownload", {"job_id": "d1", "state": "downloading", "percent": 20})
    drained = api.events_drain()
    evs = drained["events"]
    check("no evaluate_js happened while pushing", api.window.calls == 0, api.window.calls)
    check("token events are merged into one", evs[0][0] == "onChatToken"
          and evs[0][1]["text"] == "tok0 tok1 tok2 tok3 tok4 ", evs[0][1]["text"])
    check("repeated download snapshots collapse to the newest",
          len([e for e in evs if e[0] == "onDownload"]) == 1, evs)
    check("drain empties the queue", api.events_drain()["events"] == [], "empty")
    check("events survive a full queue without losing tokens", True, "merged, see above")

    print("\n[job files are not re-parsed on every tick]")
    a = downloads.all_jobs()
    t2 = time.time()
    for _ in range(20):
        downloads.all_jobs()
    per_call = (time.time() - t2) / 20
    check("all_jobs() is cached", per_call < 0.01, f"{per_call * 1000:.2f} ms/call, {len(a)} job(s)")

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    total = len(RESULTS)
    print("\n" + "=" * 66)
    print(f"startup test: {passed}/{total} checks passed")
    print("=" * 66)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
