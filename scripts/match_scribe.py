#!/usr/bin/env python3
"""Match Scribe song-window transcripts to Bhajan Sangrah lyrics.

A hit requires a distinctive lyric line, not a song number. Exact normalized
matches are kept. Near matches are kept only when the line is long and the
transcript window is close enough to that one song.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

SCRIBE = Path("/tmp/stt-year/scribe")
LINES = Path("/tmp/stt-year/lyric_lines.json")
OUT = Path("/tmp/stt-year/lyric_matches.json")

GMAP = str.maketrans("૦૧૨૩૪૫૬૭૮૯", "0123456789")
NAME = re.compile(
    r"^(?P<video>.+)__w(?P<window>\d+)_c(?P<chunk>\d+)_(?P<start>\d+)_(?P<end>\d+)\.json$"
)
LAUGH = re.compile(r"\[laughs\]", re.I)


def norm(text: str) -> str:
    text = (text or "").translate(GMAP)
    text = LAUGH.sub(" ", text)
    text = re.sub(r"\([^)]*\)", " ", text)
    text = text.replace(":", " ").replace("ઃ", " ").replace(".", " ")
    text = re.sub(r"[^\w\u0A80-\u0AFF]+", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def laughs_only(text: str) -> bool:
    stripped = (text or "").strip()
    if not stripped:
        return True
    remainder = LAUGH.sub("", stripped)
    remainder = re.sub(r"[\s\.\,\!\?]+", "", remainder)
    return remainder == ""


def tokens(text: str) -> list[str]:
    return [tok for tok in text.split(" ") if tok]


def load_songs() -> tuple[list[dict], dict[str, set[int]]]:
    songs = json.loads(LINES.read_text())
    index: dict[str, set[int]] = defaultdict(set)
    for song in songs:
        song["token_lines"] = [tokens(line) for line in song["lines"]]
        song["rare"] = set()
        for line_tokens in song["token_lines"]:
            for tok in line_tokens:
                if len(tok) >= 4:
                    index[tok].add(song["n"])
                    song["rare"].add(tok)
    # Tokens shared by many songs are weak evidence and slow the fuzzy pass.
    rare_index = {tok: nums for tok, nums in index.items() if len(nums) <= 3}
    by_num = {song["n"]: song for song in songs}
    for tok, nums in rare_index.items():
        for num in nums:
            by_num[num]["rare"].add(tok)
    return songs, rare_index


def best_window(hay_tokens: list[str], line_tokens: list[str]) -> tuple[float, int]:
    if not hay_tokens or not line_tokens:
        return 0.0, 0
    width = len(line_tokens)
    line_set = set(line_tokens)
    if width > len(hay_tokens):
        ratio = SequenceMatcher(None, " ".join(hay_tokens), " ".join(line_tokens)).ratio()
        return ratio, 0
    best = 0.0
    best_at = 0
    line = " ".join(line_tokens)
    for i in range(0, len(hay_tokens) - width + 1):
        window_tokens = hay_tokens[i : i + width]
        shared = len(line_set.intersection(window_tokens))
        if shared < max(3, int(width * 0.55)):
            continue
        window = " ".join(window_tokens)
        ratio = SequenceMatcher(None, window, line).ratio()
        if ratio > best:
            best = ratio
            best_at = i
            if best >= 0.97:
                break
    return best, best_at


def segment_time(segments: list[dict], char_index: int, raw_text: str) -> float:
    if not segments:
        return 0.0
    # Map a character offset in the joined raw transcript back to a segment start.
    cursor = 0
    for seg in segments:
        piece = seg.get("text") or ""
        nxt = cursor + len(piece)
        if char_index <= nxt:
            start = seg.get("start") or 0
            return float(start)
        cursor = nxt + 1
    start = segments[-1].get("start") or 0
    return float(start)


def match_chunk(record: dict, songs: list[dict], chunk_start: int) -> list[dict]:
    response = record.get("response") or {}
    raw = response.get("text") or ""
    if laughs_only(raw):
        return []
    hay = norm(raw)
    if len(hay) < 16:
        return []
    hay_tokens = tokens(hay)
    hay_set = set(hay_tokens)
    segments = response.get("segments") or []
    hits = []
    candidates = set()
    for tok in hay_set:
        candidates.update(RARE.get(tok, ()))
    for song in songs:
        if song["n"] not in candidates and song.get("unique"):
            # Exact lines can still match even when tokenization split a rare word.
            if not any(line in hay for line in song["lines"] if len(line) >= 20):
                continue
        best = None
        for line, line_tokens in zip(song["lines"], song["token_lines"]):
            if len(line) < 16:
                continue
            exact_at = hay.find(line)
            if exact_at >= 0:
                score = 1.0
                kind = "exact"
                token_at = len(hay[:exact_at].split())
            else:
                if len(line) < 22 or len(line_tokens) < 4:
                    continue
                score, token_at = best_window(hay_tokens, line_tokens)
                kind = "fuzzy"
                # Short or shared lines are too easy to confuse after recognition errors.
                need = 0.86 if song.get("unique") else 0.92
                if score < need:
                    continue
            # Locate the match in the raw transcript approximately by token position.
            raw_tokens = raw.split()
            prefix = " ".join(raw_tokens[:token_at])
            char_index = len(prefix)
            when = chunk_start + segment_time(segments, char_index, raw)
            candidate = {
                "song": song["n"],
                "score": round(score, 3),
                "kind": kind,
                "line": line,
                "t": int(when),
            }
            if best is None or candidate["score"] > best["score"]:
                best = candidate
        if best:
            hits.append(best)
    # If two songs claim the same chunk, keep a song only when it is clearly ahead.
    hits.sort(key=lambda row: row["score"], reverse=True)
    kept = []
    for hit in hits:
        if kept and hit["score"] < 0.98 and kept[0]["score"] - hit["score"] < 0.06:
            continue
        if kept and hit["song"] != kept[0]["song"] and hit["score"] < kept[0]["score"]:
            # A weaker second song in the same window is usually a false neighbor.
            if hit["score"] < 0.95:
                continue
        kept.append(hit)
    return kept


RARE: dict[str, set[int]] = {}


def main() -> None:
    global RARE
    songs, RARE = load_songs()
    by_video: dict[str, list[dict]] = defaultdict(list)
    scanned = 0
    skipped = 0
    for path in sorted(SCRIBE.glob("*.json")):
        match = NAME.match(path.name)
        if not match:
            skipped += 1
            continue
        record = json.loads(path.read_text())
        if not record.get("ok"):
            skipped += 1
            continue
        scanned += 1
        video = match.group("video")
        chunk_start = int(match.group("start"))
        for hit in match_chunk(record, songs, chunk_start):
            hit["video"] = video
            hit["chunk"] = path.name
            by_video[video].append(hit)

    # One performance per song per service: keep the earliest strong hit.
    performances = []
    for video, hits in by_video.items():
        best: dict[int, dict] = {}
        for hit in hits:
            prev = best.get(hit["song"])
            if prev is None or hit["t"] < prev["t"] or (
                hit["t"] == prev["t"] and hit["score"] > prev["score"]
            ):
                best[hit["song"]] = hit
        performances.extend(best.values())

    performances.sort(key=lambda row: (row["song"], row["video"], row["t"]))
    payload = {
        "scanned": scanned,
        "skipped": skipped,
        "matches": len(performances),
        "songs": len({row["song"] for row in performances}),
        "videos": len({row["video"] for row in performances}),
        "performances": performances,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False))
    print(
        "scanned",
        scanned,
        "matches",
        payload["matches"],
        "songs",
        payload["songs"],
        "videos",
        payload["videos"],
    )
    song11 = [row for row in performances if row["song"] == 11]
    print("song11", len(song11))
    for row in song11:
        print(row["video"], row["t"], row["kind"], row["score"], row["line"])


if __name__ == "__main__":
    main()
