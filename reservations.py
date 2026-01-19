#!/usr/bin/env python3
"""
Ministry Assignment Script (WITH LOGGING)

Fills:
- ministrySlots.chiefMinister (points-based)
- ministrySlots.nobleAdvisor (troop-level based)

SPECIAL TIME HANDLING
---------------------
JSON contains TWO "23:45" slots:
- First 23:45  -> CSV "00:00-00:15"
- Second 23:45 -> CSV "23:45-23:59"
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


# ============================================================
# Constants
# ============================================================

TRUEGOLD_POINTS = 2000
SPEEDUP_POINTS_PER_MIN = 30

TIME_RE = re.compile(r"^\d{2}:\d{2}$")
RANGE_RE = re.compile(r"^(\d{2}:\d{2})-(\d{2}:\d{2})$")


# ============================================================
# Helpers
# ============================================================


def safe_int(v: str) -> int:
    return int(float(v.strip())) if v and v.strip() else 0


def safe_float(v: str) -> float:
    return float(v.strip()) if v and v.strip() else 0.0


# ============================================================
# Slot Mapping (handles duplicate 23:45)
# ============================================================


def build_slot_index(slots: List[dict]) -> Dict[Tuple[str, Optional[int]], dict]:
    index: Dict[Tuple[str, Optional[int]], dict] = {}
    seen_2345 = 0

    for slot in slots:
        time = slot.get("time", "")
        if time == "23:45":
            index[(time, seen_2345)] = slot
            seen_2345 += 1
        else:
            index[(time, None)] = slot

    return index


def preference_to_slot_keys(token: str) -> List[Tuple[str, Optional[int]]]:
    token = token.strip()

    m = RANGE_RE.match(token)
    if m:
        start, end = m.groups()
        if start == "00:00" and end == "00:15":
            return [("23:45", 0)]
        if start == "23:45" and end == "23:59":
            return [("23:45", 1)]
        return [(start, None)]

    if TIME_RE.match(token):
        if token == "00:00":
            return [("23:45", 0)]
        if token == "23:45":
            return [("23:45", 1)]
        return [(token, None)]

    return []


def parse_preferred_times(cell: str) -> List[Tuple[str, Optional[int]]]:
    if not cell:
        return []
    out, seen = [], set()
    for raw in cell.split(","):
        for key in preference_to_slot_keys(raw):
            if key not in seen:
                seen.add(key)
                out.append(key)
    return out


# ============================================================
# Chief Minister
# ============================================================


@dataclass
class ChiefPlayer:
    name: str
    player_id: str
    points: int
    preferred: List[Tuple[str, Optional[int]]]


def compute_chief_points(truegold: int, speedup_days: float) -> int:
    minutes = int(speedup_days * 24 * 60)
    return truegold * TRUEGOLD_POINTS + minutes * SPEEDUP_POINTS_PER_MIN


def load_chief_csv(path: str, log: List[str]) -> List[ChiefPlayer]:
    players = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        required = {
            "Name",
            "Player ID Number",
            "Speedup days",
            "Truegold",
            "Preferred Time",
        }
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Chief CSV missing required headers")

        for row in reader:
            name = row["Name"].strip()
            pid = row["Player ID Number"].strip()
            tg = safe_int(row["Truegold"])
            su = safe_float(row["Speedup days"])
            prefs = parse_preferred_times(row["Preferred Time"])
            pts = compute_chief_points(tg, su)

            if name and pid and prefs:
                log.append(
                    f"[CHIEF] Loaded {name} ({pid}) → {pts:,} pts, prefs={prefs}"
                )
                players.append(ChiefPlayer(name, pid, pts, prefs))
            else:
                log.append(f"[CHIEF] Skipped row (missing data): {row}")

    players.sort(key=lambda p: p.points, reverse=True)
    return players


def assign_chief(players: List[ChiefPlayer], slots: List[dict], log: List[str]) -> None:
    slot_map = build_slot_index(slots)

    for p in players:
        placed = False
        for key in p.preferred:
            slot = slot_map.get(key)
            if slot and not slot.get("playerId"):
                slot["playerName"] = p.name
                slot["playerId"] = p.player_id
                slot["description"] = f"{p.points:,} pts"
                log.append(f"[CHIEF] ASSIGNED {p.name} → slot {key} ({p.points:,} pts)")
                placed = True
                break
            else:
                log.append(f"[CHIEF] {p.name} lost slot {key} (already filled)")
        if not placed:
            log.append(f"[CHIEF] UNASSIGNED {p.name} (no preferred slots available)")


# ============================================================
# Noble Advisor
# ============================================================


@dataclass
class NoblePlayer:
    name: str
    player_id: str
    troop_level: int
    speedups: float
    preferred: List[Tuple[str, Optional[int]]]


def load_noble_csv(path: str, log: List[str]) -> List[NoblePlayer]:
    players = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        required = {
            "Name",
            "Player ID Number",
            "Troop Level",
            "Speedup days",
            "Preferred Time",
        }
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Noble CSV missing required headers")

        for row in reader:
            name = row["Name"].strip()
            pid = row["Player ID Number"].strip()
            tl = safe_int(row["Troop Level"])
            su = safe_float(row["Speedup days"])
            prefs = parse_preferred_times(row["Preferred Time"])

            if not (1 <= tl <= 11):
                raise ValueError(f"Invalid troop level {tl} for {name}")

            if name and pid and prefs:
                log.append(
                    f"[NOBLE] Loaded {name} ({pid}) → T{tl}, {su:g}d speedups, prefs={prefs}"
                )
                players.append(NoblePlayer(name, pid, tl, su, prefs))
            else:
                log.append(f"[NOBLE] Skipped row (missing data): {row}")

    players.sort(key=lambda p: (p.troop_level, p.speedups), reverse=True)
    return players


def assign_noble(players: List[NoblePlayer], slots: List[dict], log: List[str]) -> None:
    slot_map = build_slot_index(slots)

    for p in players:
        placed = False
        for key in p.preferred:
            slot = slot_map.get(key)
            if slot and not slot.get("playerId"):
                slot["playerName"] = p.name
                slot["playerId"] = p.player_id
                slot["level"] = f"T{p.troop_level}"
                slot["description"] = f"T{p.troop_level}, {p.speedups:g}d speedups"
                log.append(f"[NOBLE] ASSIGNED {p.name} → slot {key} (T{p.troop_level})")
                placed = True
                break
            else:
                log.append(f"[NOBLE] {p.name} lost slot {key} (already filled)")
        if not placed:
            log.append(f"[NOBLE] UNASSIGNED {p.name} (no preferred slots available)")


# ============================================================
# Main
# ============================================================


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--chief-csv")
    parser.add_argument("--noble-csv")
    parser.add_argument("--log", help="Optional log output file")
    args = parser.parse_args()

    log: List[str] = []

    with open(args.template, encoding="utf-8") as f:
        plan = json.load(f)

    slots = plan["ministrySlots"]

    if args.chief_csv:
        log.append("=== CHIEF MINISTER ASSIGNMENT ===")
        chief_players = load_chief_csv(args.chief_csv, log)
        assign_chief(chief_players, slots["chiefMinister"], log)

    if args.noble_csv:
        log.append("=== NOBLE ADVISOR ASSIGNMENT ===")
        noble_players = load_noble_csv(args.noble_csv, log)
        assign_noble(noble_players, slots["nobleAdvisor"], log)

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)

    if args.log:
        with open(args.log, "w", encoding="utf-8") as f:
            f.write("\n".join(log))
    else:
        print("\n".join(log))

    print(f"\n✔ Ministry plan written to {args.out}")


if __name__ == "__main__":
    main()
