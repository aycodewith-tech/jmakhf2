"""Split a streamed answer into "thinking" and the actual reply.

Reasoning models (Qwen3 / Qwen3.5, DeepSeek-R1 distills, Gemma 4 with its
``thought`` channel, ...) write their chain of thought before the answer.  Some
of them wrap it in tags, some are started inside a think block by their own chat
template.  This module turns that byte stream into two separate streams so the
UI can collapse the thinking, and so it can be dropped completely when the user
switches thinking off.

It is deliberately tolerant: unknown formats simply pass through as content,
and a partial tag at the end of a chunk is held back until the next chunk
arrives (so ``<thi`` + ``nk>`` still works).
"""
from __future__ import annotations

from typing import List, Tuple

# Tags that open a reasoning block.  Order matters only for readability.
OPEN_TAGS: Tuple[str, ...] = (
    "<think>",
    "<thinking>",
    "<|channel>thought",
    "<|begin_of_thought|>",
    "<reasoning>",
)

# Tags that close it.
CLOSE_TAGS: Tuple[str, ...] = (
    "</think>",
    "</thinking>",
    "<channel|>",
    "<|end_of_thought|>",
    "</reasoning>",
    "</thought>",
)

REASONING = "reasoning"
CONTENT = "content"


def _earliest(buf: str, tags: Tuple[str, ...]) -> Tuple[int, str]:
    """Index + value of the first tag found in *buf* (-1 when none)."""
    best_i, best_t = -1, ""
    for t in tags:
        i = buf.find(t)
        if i != -1 and (best_i == -1 or i < best_i):
            best_i, best_t = i, t
    return best_i, best_t


def _partial_tail(buf: str, tags: Tuple[str, ...]) -> int:
    """Length of the longest suffix of *buf* that may still become a tag."""
    keep = 0
    for t in tags:
        # try every suffix length of buf that is shorter than the tag
        for n in range(min(len(t) - 1, len(buf)), 0, -1):
            if n <= keep:
                break
            if buf.endswith(t[:n]):
                keep = n
                break
    return keep


class ReasonStream:
    """Feed model text in, get ``(kind, text)`` segments out.

    ``start_in_reasoning`` – the model's chat template already opened a think
    block, so the stream begins inside the reasoning (Qwen3/Qwen3.5 do this).

    ``keep_reasoning`` – when False the reasoning text is still tracked (so the
    tag parsing stays correct) but it is reported through :attr:`dropped` instead
    of being handed to the caller.
    """

    def __init__(self, start_in_reasoning: bool = False, keep_reasoning: bool = True):
        self.state = REASONING if start_in_reasoning else CONTENT
        self.keep_reasoning = bool(keep_reasoning)
        self.buf = ""
        self.dropped = 0          # chars of reasoning thrown away
        self.seen_content = 0     # chars of real answer emitted
        self.seen_reasoning = 0   # chars of reasoning emitted

    # ------------------------------------------------------------------ feed
    def feed(self, text: str) -> List[Tuple[str, str]]:
        if not text:
            return []
        self.buf += text
        return self._drain(final=False)

    def flush(self) -> List[Tuple[str, str]]:
        """Call once when the stream ends – releases anything still held back."""
        return self._drain(final=True)

    # --------------------------------------------------------------- internals
    def _drain(self, final: bool) -> List[Tuple[str, str]]:
        out: List[Tuple[str, str]] = []
        while True:
            if self.state == CONTENT:
                i, tag = _earliest(self.buf, OPEN_TAGS)
                if i == -1:
                    keep = 0 if final else _partial_tail(self.buf, OPEN_TAGS)
                    cut = len(self.buf) - keep
                    if cut > 0:
                        self._emit(out, CONTENT, self.buf[:cut])
                        self.buf = self.buf[cut:]
                    return out
                if i > 0:
                    self._emit(out, CONTENT, self.buf[:i])
                self.buf = self.buf[i + len(tag):]
                self.state = REASONING
            else:  # REASONING
                i, tag = _earliest(self.buf, CLOSE_TAGS)
                if i == -1:
                    keep = 0 if final else _partial_tail(self.buf, CLOSE_TAGS)
                    cut = len(self.buf) - keep
                    if cut > 0:
                        self._emit(out, REASONING, self.buf[:cut])
                        self.buf = self.buf[cut:]
                    return out
                if i > 0:
                    self._emit(out, REASONING, self.buf[:i])
                self.buf = self.buf[i + len(tag):]
                self.state = CONTENT

    def _emit(self, out: List[Tuple[str, str]], kind: str, text: str) -> None:
        if not text:
            return
        # a blank line right after a tag is formatting noise
        if kind == REASONING:
            self.seen_reasoning += len(text)
            if not self.keep_reasoning:
                self.dropped += len(text)
                return
        else:
            self.seen_content += len(text)
        out.append((kind, text))


def strip_reasoning(text: str) -> Tuple[str, str]:
    """Split a *complete* message into ``(answer, reasoning)``."""
    if not text:
        return "", ""
    rs = ReasonStream()
    answer: List[str] = []
    think: List[str] = []
    for kind, chunk in rs.feed(text) + rs.flush():
        (think if kind == REASONING else answer).append(chunk)
    return "".join(answer), "".join(think).strip()


def overlap_tail(existing: str, extra: str, window: int = 400) -> str:
    """Remove a repeated prefix from *extra* when a model re-emits the tail.

    Used by "Continue": models often repeat the last sentence before picking the
    thread back up.  We only match against the last *window* characters so a
    legitimate short answer is never eaten.
    """
    if not existing or not extra:
        return extra
    tail = existing[-window:]
    max_n = min(len(extra), len(tail), window)
    # longest suffix of the answer that equals a prefix of the continuation
    for n in range(max_n, 11, -1):
        if tail.endswith(extra[:n]):
            return extra[n:].lstrip()
    return extra
