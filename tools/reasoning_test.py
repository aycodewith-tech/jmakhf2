#!/usr/bin/env python3
"""JMAK HF – thinking / reasoning tests (no model required).

Proves that
  * a streamed answer is split into "reasoning" and "content" correctly, even
    when a tag is split across two chunks,
  * a model whose chat template already opened a think block (Qwen3 / Qwen3.5)
    is handled,
  * switching thinking off rewrites the prompt the way it is supposed to and
    drops the reasoning instead of showing it,
  * "Continue" removes a repeated tail instead of duplicating the answer.

    python tools/reasoning_test.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.engine import Engine                                    # noqa: E402
from app.reasoning import ReasonStream, overlap_tail, strip_reasoning  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), str(detail)))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  ->  {detail}" if detail else ""))
    return bool(ok)


def feed_all(chunks, **kw):
    rs = ReasonStream(**kw)
    out = []
    for c in chunks:
        out += rs.feed(c)
    out += rs.flush()
    return out


def main() -> int:
    print("\n[reasoning splitter]")

    out = feed_all(["<think>", "2+2 is 4", "</think>", "The answer is 4."])
    kinds = [k for k, _ in out]
    check("tags are removed from the text", "".join(t for _, t in out) == "2+2 is 4The answer is 4.", out)
    check("reasoning comes before content", kinds[0] == "reasoning" and kinds[-1] == "content", kinds)

    out = feed_all(["<thi", "nk>secret</thi", "nk>visible answer"])
    check("a tag split across chunks is still detected",
          [k for k, _ in out] == ["reasoning", "content"], out)
    check("split-tag text is correct",
          "".join(t for k, t in out if k == "reasoning") == "secret" and
          "".join(t for k, t in out if k == "content") == "visible answer", out)

    out = feed_all(["<|channel>thought", "hmm let me see", "<channel|>", "42"])
    check("gemma thought channel is handled",
          "".join(t for k, t in out if k == "reasoning") == "hmm let me see" and
          "".join(t for k, t in out if k == "content") == "42", out)

    out = feed_all(["still thinking", "</think>", "answer"], start_in_reasoning=True)
    check("template that starts inside <think> is handled",
          [k for k, _ in out] == ["reasoning", "content"] and
          "".join(t for k, t in out if k == "reasoning") == "still thinking", out)

    out = feed_all(["plain answer, no tags at all"])
    check("plain models pass straight through",
          out == [("content", "plain answer, no tags at all")], out)

    out = feed_all(["I pondered <thinking> deeply </thinking> ok"])
    check("a mid-sentence tag pair still splits",
          "".join(t for k, t in out if k == "content") == "I pondered  ok", out)

    out = feed_all(["compare a < b and c > d"])
    check("ordinary < and > never trigger a false split",
          [k for k, _ in out] == ["content"], out)

    answer, reasoning = strip_reasoning("<think>why</think>because")
    check("strip_reasoning splits a finished message", (answer, reasoning) == ("because", "why"), (answer, reasoning))

    print("\n[thinking switch]")
    e = Engine()
    e.metadata = {"architecture": "qwen35"}
    msgs = [{"role": "system", "content": "You are helpful."},
            {"role": "user", "content": "Hello"}]

    on = e.prepare_messages(msgs, {"thinking": True})
    check("thinking ON leaves the prompt untouched", on == msgs, on)

    off = e.prepare_messages(msgs, {"thinking": False})
    check("thinking OFF adds the no-reasoning directive",
          "thinking process" in off[0]["content"].lower(), off[0]["content"][-90:])
    check("thinking OFF keeps the original system prompt",
          off[0]["content"].startswith("You are helpful."), off[0]["content"][:40])
    check("thinking OFF uses the qwen3 soft switch",
          off[-1]["content"].endswith("/no_think"), off[-1]["content"])

    e.metadata = {"architecture": "qwen2"}
    off2 = e.prepare_messages(msgs, {"thinking": False})
    check("other families do not get /no_think", "/no_think" not in off2[-1]["content"],
          off2[-1]["content"])
    check("the caller's message list is never mutated",
          msgs[1]["content"] == "Hello" and msgs[0]["content"] == "You are helpful.", msgs)

    check("thinking defaults to on", e.thinking_enabled({}) is True, e.thinking_enabled({}))
    check("thinking can be switched off", e.thinking_enabled({"thinking": False}) is False)

    print("\n[continue de-duplication]")
    existing = "The three main causes are: first, a missing driver; second, a bad cable;"
    extra = "second, a bad cable; and third, a flat battery."
    check("a repeated tail is removed",
          overlap_tail(existing, extra) == "and third, a flat battery.",
          overlap_tail(existing, extra))
    check("fresh text is left alone",
          overlap_tail(existing, "Third, the battery is flat.") == "Third, the battery is flat.",
          overlap_tail(existing, "Third, the battery is flat."))
    check("short overlaps are not eaten",
          overlap_tail("Hello there", "there we go") == "there we go",
          overlap_tail("Hello there", "there we go"))

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    total = len(RESULTS)
    print("\n" + "=" * 66)
    print(f"reasoning test: {passed}/{total} checks passed")
    print("=" * 66)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
