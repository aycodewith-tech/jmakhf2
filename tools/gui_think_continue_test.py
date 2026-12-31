#!/usr/bin/env python3
"""JMAK HF – GUI test for the Thinking switch and the Continue button.

Drives the real pywebview window:

  * the Thinking button exists in the composer, shows its state and switches
    the setting on/off through to the backend
  * a persisted "thinking" panel renders collapsed and expands on click
  * an answer that hits the token limit shows the Continue bar
  * pressing Continue extends the SAME message (no new message, no repeated text)

    python tools/gui_think_continue_test.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.api import Api                                  # noqa: E402
from app.config import UI_INDEX, ensure_dirs             # noqa: E402
from app.registry import ModelRegistry                   # noqa: E402
from app.settings import settings                        # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), str(detail)))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  ->  {detail}" if detail else ""))
    return bool(ok)


def main() -> int:
    ensure_dirs()
    api = Api()
    import webview  # type: ignore

    window = webview.create_window(
        "JMAK HF — thinking & continue test", url=str(UI_INDEX), js_api=api,
        width=1280, height=860, min_size=(980, 640), background_color="#080b12")
    api.bind_window(window)

    def js(expr):
        try:
            return window.evaluate_js(expr)
        except Exception as exc:
            return f"__ERR__ {exc}"

    def wait(pred, timeout=60, interval=0.35):
        end = time.time() + timeout
        while time.time() < end:
            v = pred()
            if v:
                return v
            time.sleep(interval)
        return None

    models = ModelRegistry().scan()
    target = next((m for m in models if "Qwen2.5" in m["key"]), models[0] if models else None)
    created = []
    old_params = {}

    def worker() -> None:
        try:
            if not target:
                check("a model is installed", False, "no .gguf in the models folder")
                return
            key = target["key"]
            old_params.update({k: settings.model_params(key).get(k)
                               for k in ("max_tokens", "seed", "thinking")})

            booted = wait(lambda: isinstance(js("document.querySelectorAll('.theme-dot').length"), (int, float))
                          and js("document.querySelectorAll('.theme-dot').length") >= 5, 30)
            check("front-end booted", bool(booted))
            if not booted:
                return

            # ── Thinking button exists and reports its state ──
            info = js("""(() => {
                const b = document.querySelector('#btn-think');
                if (!b) return null;
                return {pressed: b.getAttribute('aria-pressed'),
                        label: (document.querySelector('#btn-think-label')||{}).textContent,
                        visible: !!(b.offsetWidth || b.offsetHeight)};
            })()""")
            check("Thinking button is in the composer", bool(info) and info.get("visible"), info)
            check("Thinking shows ON by default", info and info.get("pressed") == "true"
                  and "on" in (info.get("label") or "").lower(), info)

            # ── load the model through the UI ──
            js("""(() => {
                const s = document.querySelector('#model-select');
                const opt = Array.from(s.options).find(o => o.textContent.toLowerCase().includes('qwen2.5')) || s.options[s.options.length-1];
                if (!opt) return 'no-option';
                s.value = opt.value;
                s.dispatchEvent(new Event('change', {bubbles: true}));
                return opt.textContent;
            })()""")
            loaded = wait(lambda: js("!!document.querySelector('.model-pill .dot.loaded')"), 90)
            check("model loads through the UI", bool(loaded), js("document.querySelector('#model-pill-name').textContent"))
            if not loaded:
                return

            # ── toggle thinking off and back on ──
            js("document.querySelector('#btn-think').click(); true")
            time.sleep(0.8)
            off = js("""(() => {const b=document.querySelector('#btn-think');
                return {pressed:b.getAttribute('aria-pressed'),
                        label:(document.querySelector('#btn-think-label')||{}).textContent};})()""")
            check("click turns Thinking off", off and off.get("pressed") == "false"
                  and "off" in (off.get("label") or "").lower(), off)
            saved = settings.model_params(key).get("thinking")
            check("the switch is saved for this model", saved is False, saved)

            js("document.querySelector('#btn-think').click(); true")
            time.sleep(0.8)
            on = js("document.querySelector('#btn-think').getAttribute('aria-pressed')")
            check("click turns Thinking back on", on == "true", on)
            check("the setting is saved again", settings.model_params(key).get("thinking") is True,
                  settings.model_params(key).get("thinking"))

            # ── a cut-off answer offers Continue ──
            # a tiny budget plus a long-answer prompt: the reply must hit the
            # limit, so the Continue path is always exercised.  (No fixed seed on
            # purpose - a pinned seed makes the model repeat the same answer
            # instead of carrying on, which is exactly what the README warns about.)
            settings.set_model_params({"max_tokens": 20}, key)
            # create the chat from the UI itself, then read its id back
            js("document.querySelector('[data-action=\"new-chat\"]').click(); true")
            time.sleep(1.2)
            cid = api.chats.list()[0]["id"]
            created.append(cid)
            check("a chat was opened in the UI", js("document.querySelectorAll('#messages').length") == 1, cid)

            js("""(() => {
                const i = document.querySelector('#input');
                i.value = 'Write a 300 word essay about the ocean. Begin now.';
                i.dispatchEvent(new Event('input', {bubbles: true}));
                document.querySelector('#btn-send').click();
                return true;
            })()""")
            done = wait(lambda: js("!document.querySelector('#btn-stop').classList.contains('hidden')") is False
                        and js("document.querySelectorAll('#messages .message.assistant').length") >= 1, 90)
            check("the answer streamed back", bool(done))
            time.sleep(1.0)

            chat_now = api.chats.get(cid)
            first_text = chat_now["messages"][-1]["content"] if chat_now["messages"] else ""
            finish = ((chat_now["messages"][-1].get("stats") or {}).get("finish_reason")
                      if chat_now["messages"] else "")
            check("the answer was cut off by the token limit",
                  bool(first_text) and finish == "length", f"{finish}: {first_text[:60]!r}")

            bar = js("""(() => {const b=document.querySelector('#continue-bar');
                return b && !b.classList.contains('hidden');})()""")
            check("the Continue bar appears when an answer is cut off", bool(bar), bar)

            action_btn = js("""(() => {
                const b = document.querySelector('.message.assistant:last-child [data-continue-msg]');
                return !!b;})()""")
            check("the last answer has its own Continue button", bool(action_btn), action_btn)

            js("document.querySelector('#btn-continue-bar').click(); true")
            time.sleep(3.0)
            wait(lambda: js("document.querySelector('#btn-stop').classList.contains('hidden')"), 90)
            time.sleep(0.6)

            chat_after = api.chats.get(cid)
            after_text = chat_after["messages"][-1]["content"] if chat_after["messages"] else ""
            check("Continue extended the same message (no new message)",
                  len(chat_after["messages"]) == len(chat_now["messages"]),
                  f"{len(chat_now['messages'])} -> {len(chat_after['messages'])}")
            check("Continue made the answer longer", len(after_text) > len(first_text),
                  f"{len(first_text)} -> {len(after_text)} chars")
            check("the continued text is not a copy of the old one",
                  not after_text.startswith(first_text + first_text), after_text[:90])

            # ── persisted thinking panel ──
            chat_after["messages"].append({
                "role": "assistant", "content": "The answer is 42.",
                "reasoning": "First I considered the question, then I computed it.",
                "stats": {"reasoning_tokens": 12, "completion_tokens": 6, "finish_reason": "stop"},
                "ts": int(time.time())})
            api.chats.save(chat_after)
            # click the open conversation to force a fresh render from disk
            js("""(() => {
                const act = document.querySelector('#chat-list .chat-item.active');
                if (act) { act.click(); return 'active'; }
                const any = document.querySelector('#chat-list .chat-item');
                if (any) { any.click(); return 'first'; }
                return 'none';})()""")
            time.sleep(1.5)
            box = js("""(() => {const b=document.querySelector('.think-box');
                if (!b) return null;
                return {open: b.classList.contains('open'),
                        label: (b.querySelector('.think-label')||{}).textContent,
                        body: (b.querySelector('.think-body')||{}).textContent};})()""")
            check("a saved thinking panel is rendered", bool(box), box)
            check("it starts collapsed with a token count",
                  box and box.get("open") is False and "token" in (box.get("label") or ""), box)
            js("document.querySelector('.think-box .think-head').click(); true")
            time.sleep(0.4)
            opened = js("""(() => {const b=document.querySelector('.think-box');
                const body=b.querySelector('.think-body');
                return {open:b.classList.contains('open'),
                        shown: body.offsetHeight > 0 && body.textContent.length > 0};})()""")
            check("clicking the header expands the thinking",
                  isinstance(opened, dict) and opened.get("open") and opened.get("shown"), opened)

            # ── put the model settings back ──
            settings.set_model_params({"max_tokens": old_params.get("max_tokens", 1024),
                                       "seed": old_params.get("seed", -1),
                                       "thinking": old_params.get("thinking", True)}, key)
            print("\n  (settings restored:",
                  {k: settings.model_params(key).get(k) for k in ("max_tokens", "seed", "thinking")}, ")")
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check("test ran without an exception", False, str(exc))
        finally:
            try:
                for cid in created:
                    api.chats.delete(cid)
            except Exception:
                pass
            time.sleep(0.3)
            try:
                window.destroy()
            except Exception:
                pass

    import threading
    threading.Thread(target=worker, daemon=True).start()
    webview.start(private_mode=True, http_server=True)

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    total = len(RESULTS)
    print("\n" + "=" * 66)
    print(f"thinking + continue GUI test: {passed}/{total} checks passed")
    print("=" * 66)
    return 0 if total and passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
