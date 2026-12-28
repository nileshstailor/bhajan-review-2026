#!/usr/bin/env python3
"""Build the 2026 Bhajan Sangrah performance list with YouTube start times."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path("/tmp/year2026")
OUT = Path("/agent/repos/bhajan-review-2026/performances/data.json")

GMAP = str.maketrans("૦૧૨૩૪૫૬૭૮૯", "0123456789")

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

MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}

LYRIC_SONGS = {1, 6, 7, 9, 228, 268, 523}

# Song 553 has no directory first line. These are the opening phrases used for the year-end count.
RE_553 = re.compile(
    r"ખ્રિસ્તની\s*સુંદરતા|સુંદરતા\s*અને\s*પવિત્રતા|સુંદરતાને\s*પવિત્રતા|સુંદરતા\s*ને\s*પવિત્રતા"
)
HINDI = re.compile(r"હિન્દી|हिन्दी|hindi", re.I)
SONG_CTX = re.compile(r"ગીત|નંબર|ભજન|song", re.I)


def norm(text: str) -> str:
    text = (text or "").translate(GMAP)
    text = re.sub(r"\[.*?\]", " ", text)
    text = re.sub(r"[^\w\u0A80-\u0AFF]+", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def to_seconds(stamp: str | None) -> int | None:
    if not stamp:
        return None
    parts = stamp.strip().split(":")
    if not all(p.isdigit() for p in parts):
        return None
    nums = [int(p) for p in parts]
    if len(nums) == 2:
        return nums[0] * 60 + nums[1]
    if len(nums) == 3:
        return nums[0] * 3600 + nums[1] * 60 + nums[2]
    return None


def load_transcript(vid: str) -> dict:
    path = ROOT / "transcripts" / f"{vid}.json"
    if not path.exists():
        return {"segs": [], "timed": False, "text": ""}
    raw = json.loads(path.read_text())
    segs = []
    for item in raw.get("segs") or []:
        if isinstance(item, list) and len(item) >= 2:
            segs.append((item[0] or "", item[1] or ""))
        elif isinstance(item, str):
            segs.append(("", item))
    timed = len(segs) > 3 and any(to_seconds(t) not in (None, 0) for t, _ in segs[:8])
    # A single WebFetch blob is stored as one 0:00 segment.
    if len(segs) <= 3:
        timed = False
    text = " ".join(t for _, t in segs)
    return {"segs": segs, "timed": timed, "text": text}


def parse_date(title: str) -> str | None:
    t = title.translate(GMAP)
    m = re.search(r"\b(\d{1,2})[./-](\d{1,2})[./-](20\d{2}|\d{2})\b", t)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
        # Titles in this set are day/month/year.
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
        if 1 <= d <= 12 and 1 <= mo <= 31:
            return f"{y:04d}-{d:02d}-{mo:02d}"
    m = re.search(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\s*,?\s*(20\d{2})\b",
        t,
        re.I,
    )
    if m and m.group(2).lower() in MONTHS:
        return f"{int(m.group(3)):04d}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"
    m = re.search(
        r"\b([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?\s*,?\s*(20\d{2})\b",
        t,
        re.I,
    )
    if m and m.group(1).lower() in MONTHS:
        return f"{int(m.group(3)):04d}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}"
    m = re.search(r"\b(\d{1,2})[./-](\d{1,2})\b", t)
    if m:
        d, mo = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"2026-{mo:02d}-{d:02d}"
    m = re.search(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\b",
        t,
        re.I,
    )
    if m and m.group(2).lower() in MONTHS and "2025" not in t:
        return f"2026-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"
    return None


def in_2026(title: str, published: str | None, when: str | None) -> bool:
    blob = f"{title} {published or ''} {when or ''}"
    if re.search(r"2025|/25\b|14/12/25", blob):
        return False
    if published and not str(published).startswith("2026"):
        return False
    if when and re.search(r"year ago", when, re.I):
        return False
    return True


def longer_number_only(text: str, song: int) -> bool:
    hay = strip_tags(text).translate(GMAP)
    n = str(song)
    if re.search(rf"(?<!\d){n}(?!\d)", hay):
        return False
    return re.search(rf"(?<!\d){n}\d+", hay) is not None


def announcement_patterns(song: int) -> list[re.Pattern]:
    n = str(song)
    # Prefer a song announcement. Bare numbers are accepted only with ગીત / નંબર nearby.
    return [
        re.compile(rf"(?:ગીત\s*)?નંબર\s*{n}(?!\d)"),
        re.compile(rf"{n}\s*નંબર(?:નું|ના)?\s*ગીત"),
        re.compile(rf"ગીત\s*{n}(?!\d)"),
        re.compile(rf"ગીત\s*\d{{1,3}}\s*(?:અને|,|/)\s*{n}(?!\d)"),
        re.compile(rf"(?:song|bhajan)\s*(?:no\.?|number)?\s*{n}(?!\d)", re.I),
        re.compile(rf"ભજન\s*સંગ્રહ(?:માંથી)?\s*{n}(?!\d)"),
    ]


PAGE_NEAR = re.compile(r"(?:પાના?|પાનું|પૃષ્ઠ|page|verse|કલમ|અધ્યાય)\s*$", re.I)


def find_announcement(text: str, song: int) -> int | None:
    hay = text.translate(GMAP)
    best = None
    for pat in announcement_patterns(song):
        for m in pat.finditer(hay):
            prefix = hay[max(0, m.start() - 18) : m.start()]
            if PAGE_NEAR.search(prefix):
                continue
            if best is None or m.start() < best:
                best = m.start()
    return best


def find_lyric(text: str, key: str) -> int | None:
    if not key:
        return None
    hay = norm(text)
    idx = hay.find(key)
    return idx if idx >= 0 else None


def strip_tags(text: str) -> str:
    text = re.sub(r"\[.*?\]", " ", text or "")
    return re.sub(r"\s+", " ", text).strip()


def hindi_only_hit(text: str, song: int) -> bool:
    """True when every song-context mention of this number is a Hindi-hymnal announcement."""
    hay = strip_tags(text).translate(GMAP)
    n = str(song)
    saw_context = False
    for m in re.finditer(rf"(?<!\d){n}(?!\d)", hay):
        ctx = hay[max(0, m.start() - 60) : m.end() + 50]
        if not SONG_CTX.search(ctx):
            continue
        saw_context = True
        if not HINDI.search(ctx):
            return False
    return saw_context


def find_553(text: str) -> int | None:
    hay = strip_tags(text)
    m = RE_553.search(hay)
    return m.start() if m else None


def char_to_time(segs: list[tuple[str, str]], char_index: int, normalized: bool) -> int | None:
    """Map a character offset in joined transcript text back to a segment start."""
    if not segs:
        return None
    cursor = 0
    for stamp, text in segs:
        piece = norm(text) if normalized else text.translate(GMAP)
        # Joined with a space, matching load_transcript / norm joins loosely.
        next_cursor = cursor + len(piece) + 1
        if char_index < next_cursor:
            return to_seconds(stamp)
        cursor = next_cursor
    return to_seconds(segs[-1][0])


def window_stamp(segs: list[tuple[str, str]], index: int) -> str | None:
    # Prefer the segment that actually contains the cue; fall back to the window start.
    return segs[index][0]


def locate(transcript: dict, song: int, lyric_key: str | None, prefer_lyric: bool) -> tuple[int | float | None, str]:
    text = transcript["text"]
    segs = transcript["segs"]
    if not text.strip():
        return None, "missing"

    def scan_windows(kind: str) -> int | None:
        for i, (stamp, _seg) in enumerate(segs):
            chunk = " ".join(s for _, s in segs[i : i + 4])
            if kind == "announcement" and find_announcement(chunk, song) is not None:
                # Use the segment where the number itself appears, if it is inside this window.
                for j in range(i, min(len(segs), i + 4)):
                    if re.search(rf"(?<!\d){song}(?!\d)", (segs[j][1] or "").translate(GMAP)):
                        return to_seconds(segs[j][0])
                return to_seconds(stamp)
            if kind == "lyric" and lyric_key and lyric_key in norm(chunk):
                return to_seconds(stamp)
            if kind == "553" and find_553(strip_tags(chunk)) is not None:
                return to_seconds(stamp)
        return None

    if transcript["timed"]:
        order = ["lyric", "announcement"] if prefer_lyric else ["announcement", "lyric"]
        if song == 553:
            order = ["553", "announcement"]
        for kind in order:
            found = scan_windows(kind)
            if found is not None:
                return found, "exact"
        return None, "unlocated"

    # Untimed blob: return a character fraction; seconds are filled in later from duration.
    hay = strip_tags(text)
    idx = None
    denom = max(len(hay), 1)
    if song == 553:
        idx = find_553(hay)
    elif prefer_lyric and lyric_key:
        idx = find_lyric(hay, lyric_key)
        denom = max(len(norm(hay)), 1)
    if idx is None:
        idx = find_announcement(hay, song)
        denom = max(len(hay.translate(GMAP)), 1)
    if idx is None and lyric_key:
        idx = find_lyric(hay, lyric_key)
        denom = max(len(norm(hay)), 1)
    if idx is None:
        return None, "unlocated"
    return idx / denom, "fraction"


def lyric_key_for(song: dict) -> str | None:
    first = norm(song.get("first") or "")
    if not first or first == "-" or len(first) < 16:
        return None
    return first[:36]


def main() -> None:
    songs = json.loads((ROOT / "songs.json").read_text())
    by_num = {s["num"]: s for s in songs}
    final = json.loads((ROOT / "final_sets.json").read_text())
    sung = set(final["sung"])
    raw = json.loads((ROOT / "report_raw.json").read_text())
    services = {row["id"]: row for row in json.loads((ROOT / "fetch_list.json").read_text())}
    durations = {}
    dur_path = ROOT / "durations.json"
    if dur_path.exists():
        durations = json.loads(dur_path.read_text())

    performances: dict[int, list[dict]] = defaultdict(list)
    seen: set[tuple[int, str]] = set()

    def add(song: int, vid: str, channel: str, title: str, how: str) -> None:
        key = (song, vid)
        if key in seen:
            return
        seen.add(key)
        tr = load_transcript(vid)
        lyric = lyric_key_for(by_num[song]) if song != 553 else None
        located, kind = locate(tr, song, lyric, prefer_lyric=(how != "announcement"))
        start = None
        precision = "unknown"
        if kind == "exact" and isinstance(located, int):
            start = located
            precision = "exact"
        elif kind == "fraction" and isinstance(located, float):
            info = durations.get(vid) or {}
            seconds = info.get("seconds") if info.get("ok") else None
            if isinstance(seconds, int) and seconds > 0:
                start = max(0, min(seconds - 1, int(located * seconds)))
                precision = "approx"
        published = None
        tr_path = ROOT / "transcripts" / f"{vid}.json"
        if tr_path.exists():
            published = json.loads(tr_path.read_text()).get("published")
        date = parse_date(title) or parse_date(services.get(vid, {}).get("title") or "")
        if not date and published and str(published).startswith("2026"):
            date = str(published)[:10]
        performances[song].append(
            {
                "church": CHURCH.get(channel, channel),
                "date": date,
                "title": title.strip(),
                "video": vid,
                "t": start,
                "precision": precision,
                "how": how,
            }
        )

    dropped_hindi = 0
    for hit in raw["hits"]:
        tr = load_transcript(hit["id"])
        meta = services.get(hit["id"]) or {}
        published = None
        tr_path = ROOT / "transcripts" / f"{hit['id']}.json"
        if tr_path.exists():
            published = json.loads(tr_path.read_text()).get("published")
        if not in_2026(hit["title"], published, meta.get("when")):
            continue
        if hindi_only_hit(tr["text"], hit["song"]) or longer_number_only(tr["text"], hit["song"]):
            dropped_hindi += 1
            continue
        add(hit["song"], hit["id"], hit["channel"], hit["title"], "announcement")

    # Lyric additions for songs the announcement scan did not identify.
    for path in sorted((ROOT / "transcripts").glob("*.json")):
        vid = path.stem
        meta = services.get(vid)
        if not meta or meta.get("channel") == "Praise Bible Church":
            continue
        raw_tr = json.loads(path.read_text())
        if not in_2026(meta["title"], raw_tr.get("published"), meta.get("when")):
            continue
        tr = load_transcript(vid)
        if not tr["text"].strip():
            continue
        body = norm(tr["text"])
        for num in LYRIC_SONGS:
            key = lyric_key_for(by_num[num])
            if key and key in body:
                add(num, vid, meta["channel"], meta["title"], "lyrics")
        if find_553(tr["text"]) is not None:
            add(553, vid, meta["channel"], meta["title"], "lyrics")

    catalog = []
    sung_now = set()
    for song in songs:
        num = song["num"]
        rows = performances.get(num, [])
        rows.sort(key=lambda r: (r["date"] or "9999", r["church"], r["title"]))
        is_sung = bool(rows)
        if is_sung:
            sung_now.add(num)
        catalog.append(
            {
                "n": num,
                "title": song["phonetic"] if song["phonetic"] not in ("", "-", str(num)) else (song.get("first_pe") or song.get("first") or str(num)),
                "gu": song["title"] if song["title"] not in ("", "-", str(num)) else (song.get("first") or ""),
                "first": song.get("first_pe") or song.get("first") or "",
                "sung": is_sung,
                "plays": rows,
            }
        )

    exact = sum(1 for rows in performances.values() for r in rows if r["precision"] == "exact")
    approx = sum(1 for rows in performances.values() for r in rows if r["precision"] == "approx")
    unknown = sum(1 for rows in performances.values() for r in rows if r["precision"] == "unknown")
    payload = {
        "year": 2026,
        "songs": 554,
        "sung": len(sung_now),
        "unsung": 554 - len(sung_now),
        "performances": sum(len(v) for v in performances.values()),
        "timing": {"exact": exact, "approx": approx, "unknown": unknown},
        "note": "Sung means the song number or a distinctive opening line appeared in 2026 service captions. A song marked not sung may still have been sung.",
        "catalog": catalog,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    print(
        f"wrote {OUT} songs_with_plays {sum(1 for c in catalog if c['plays'])} "
        f"performances {payload['performances']} sung {payload['sung']} "
        f"exact {exact} approx {approx} unknown {unknown}"
    )
    print("dropped hindi-only hits", dropped_hindi)
    print("sung added vs year-end", sorted(sung_now - sung), "removed", sorted(sung - sung_now))
    print("553 plays", len(performances.get(553, [])))
    for n in sorted(LYRIC_SONGS):
        print(f"lyric {n}", len(performances.get(n, [])), [r["video"] for r in performances.get(n, [])])


if __name__ == "__main__":
    main()
