#!/usr/bin/env python3
"""Rebuild the 2026 song list from Scribe lyric matches."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path("/tmp/year2026")
REPO = Path("/agent/repos/bhajan-review-2026")
MATCHES = REPO / "performances" / "lyric_matches.json"
OUT = REPO / "performances" / "data.json"

CHURCH = {
    "CNI Rajkot": "CNI Rajkot",
    "Methodist Maninagar": "Methodist Maninagar",
    "Sharon Methodist": "Sharon Methodist",
    "GCFP": "GCFP Philadelphia",
    "CNI Surat": "CNI Surat",
    "Centenary Vadodara": "Centenary Vadodara",
    "Raikhad": "Raikhad",
    "CNI Maninagar": "CNI Maninagar",
    "CNI St James": "CNI St. James",
}


def main() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "build_performances", REPO / "scripts" / "build_performances.py"
    )
    bp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bp)

    songs = json.loads((ROOT / "songs.json").read_text())
    services = {row["id"]: row for row in json.loads((ROOT / "fetch_list.json").read_text())}
    matches = json.loads(MATCHES.read_text())["performances"]

    performances: dict[int, list[dict]] = defaultdict(list)
    for hit in matches:
        meta = services.get(hit["video"]) or {}
        title = (meta.get("title") or "").strip()
        published = None
        transcript = ROOT / "transcripts" / f"{hit['video']}.json"
        if transcript.exists():
            published = json.loads(transcript.read_text()).get("published")
        date = bp.parse_date(title)
        if not date:
            loose = re.search(
                r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s*(\d{1,2})\b",
                title,
                re.I,
            )
            if loose:
                month_key = loose.group(1).lower()
                month = bp.MONTHS.get(month_key) or bp.MONTHS.get(month_key[:3])
                day = int(loose.group(2))
                if month and 1 <= day <= 31:
                    date = f"2026-{month:02d}-{day:02d}"
        if not date and published and str(published).startswith("2026"):
            date = str(published)[:10]
        channel = meta.get("channel") or ""
        performances[hit["song"]].append(
            {
                "church": CHURCH.get(channel, channel),
                "date": date,
                "title": title,
                "video": hit["video"],
                "t": hit["t"],
                "precision": "exact" if hit["kind"] == "exact" else "approx",
                "how": "lyrics",
                "score": hit["score"],
            }
        )

    catalog = []
    sung = 0
    for song in songs:
        num = song["num"]
        rows = sorted(
            performances.get(num, []),
            key=lambda row: (row["date"] or "9999", row["church"], row["t"] or 0),
        )
        if rows:
            sung += 1
        catalog.append(
            {
                "n": num,
                "title": song["phonetic"]
                if song["phonetic"] not in ("", "-", str(num))
                else (song.get("first_pe") or song.get("first") or str(num)),
                "gu": song["title"]
                if song["title"] not in ("", "-", str(num))
                else (song.get("first") or ""),
                "first": song.get("first_pe") or song.get("first") or "",
                "sung": bool(rows),
                "plays": rows,
            }
        )

    exact = sum(1 for rows in performances.values() for row in rows if row["precision"] == "exact")
    approx = sum(1 for rows in performances.values() for row in rows if row["precision"] == "approx")
    payload = {
        "year": 2026,
        "songs": 554,
        "sung": sung,
        "unsung": 554 - sung,
        "performances": sum(len(rows) for rows in performances.values()),
        "timing": {"exact": exact, "approx": approx, "unknown": 0},
        "note": (
            "Sung means a distinctive Bhajan Sangrah line was heard in a Scribe transcript "
            "of a 2026 song window. Song numbers alone were not used. Services without timed "
            "captions were not transcribed, so a song marked not sung may still have been sung there."
        ),
        "catalog": catalog,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    song11 = next(row for row in catalog if row["n"] == 11)
    print(
        "wrote",
        OUT,
        "sung",
        payload["sung"],
        "performances",
        payload["performances"],
        "song11",
        len(song11["plays"]),
    )


if __name__ == "__main__":
    main()
