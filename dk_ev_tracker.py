#!/usr/bin/env python3
"""
DraftKings $1M Bracket — Live EV Tracker
Steve Demko | 3-Entry Portfolio (Illinois / St. John's / Iowa State)

Usage:
python3 dk_ev_tracker.py              # single update
python3 dk_ev_tracker.py --watch 60  # refresh every 60 seconds

Requirements:
pip install requests

API: https://ncaa-api.henrygd.me  (no key needed)
"""

import requests
import json
import time
import sys
import os
from datetime import datetime, date
from collections import defaultdict

# ── ANSI COLORS ───────────────────────────────────────────────────────────────

R  = "\033[91m"   # red
G  = "\033[92m"   # green
Y  = "\033[93m"   # yellow
B  = "\033[94m"   # blue
M  = "\033[95m"   # magenta
C  = "\033[96m"   # cyan
W  = "\033[97m"   # white bold
DIM= "\033[2m"    # dim
RST= "\033[0m"    # reset
BLD= "\033[1m"    # bold

def clr(text, color): return f"{color}{text}{RST}"
def bold(text):        return f"{BLD}{text}{RST}"

# ── CONTEST CONSTANTS ─────────────────────────────────────────────────────────

PRIZE_POOL   = 1_000_000
FIELD_SIZE   = 9_196
ENTRY_FEE    = 100
SKILL_EDGE   = 1.30   # 30% edge over avg bracket

ROUND_POINTS = {1: 10, 2: 20, 3: 40, 4: 80, 5: 160, 6: 320}

PRIZE_TABLE = [
    (1,     1,    200_000),
    (2,     2,     75_000),
    (3,     3,     50_000),
    (4,     4,     25_000),
    (5,     5,     10_000),
    (6,    10,      5_000),
    (11,   20,      2_500),
    (21,   50,      1_000),
    (51,  100,        750),
    (101, 200,        500),
    (201, 300,        400),
    (301, 500,        350),
    (501, 750,        300),
    (751,1000,        250),
    (1001,1375,       200),
    (1376,2375,       150),
]

# ── LOCK-DATA CO-PICKERS (from CSV analysis of 9,196 entries) ─────────────────

CO_PICKERS = {
    "Illinois":   276,   # 3.00% of field
    "St. John's":  98,   # 1.07% of field
    "Iowa State": 450,   # 4.89% of field
}

WIN_PROB = {
    "Illinois":   0.049,
    "St. John's": 0.032,
    "Iowa State": 0.059,
    "Michigan":   0.152,
    "Arizona":    0.118,
    "Florida":    0.094,
    "Duke":       0.110,
    "Houston":    0.058,
    "Purdue":     0.058,
    "UConn":      0.039,
}

# ── ENTRY DEFINITIONS ─────────────────────────────────────────────────────────

ENTRIES = {
    "E1_Illinois": {
        "label":      "Entry 1 — Illinois",
        "champion":   "Illinois",
        "tiebreaker": 138,
        "color":      G,
        "bonus":      0,
        "picks": {
            1: [
                "Duke", "Ohio State", "St. John's", "Kansas",
                "Louisville", "Michigan State", "UCLA", "UConn",
                "Florida", "Iowa", "Vanderbilt", "Nebraska",
                "VCU", "Illinois", "Saint Mary's", "Houston",
                "Michigan", "Georgia", "Texas Tech", "Alabama",
                "Tennessee", "Virginia", "Santa Clara", "Iowa State",
                "Arizona", "Utah State", "Wisconsin", "Arkansas",
                "BYU", "Gonzaga", "Missouri", "Purdue",
            ],
            2: [
                "Duke", "St. John's", "Michigan State", "UConn",
                "Florida", "Vanderbilt", "Illinois", "Houston",
                "Michigan", "Alabama", "Virginia", "Iowa State",
                "Arizona", "Arkansas", "Gonzaga", "Purdue",
            ],
            3: [
                "Duke", "UConn",
                "Florida", "Illinois",
                "Michigan", "Iowa State",
                "Arizona", "Purdue",
            ],
            4: [
                "Duke",
                "Arizona",
                "Illinois",
                "Iowa State",
            ],
            5: [
                "Illinois",
                "Iowa State",
            ],
            6: [
                "Illinois",
            ],
        },
    },

    "E2_StJohns": {
        "label":      "Entry 2 — St. John's  ★ BONUS",
        "champion":   "St. John's",
        "tiebreaker": 143,
        "color":      Y,
        "bonus":      50,
        "picks": {
            1: [
                "Duke", "Ohio State", "St. John's", "Kansas",
                "Louisville", "Michigan State", "UCLA", "UConn",
                "Florida", "Iowa", "Vanderbilt", "Nebraska",
                "VCU", "Illinois", "Saint Mary's", "Houston",
                "Michigan", "Georgia", "Texas Tech", "Alabama",
                "Tennessee", "Virginia", "Santa Clara", "Iowa State",
                "Arizona", "Villanova", "Wisconsin", "Arkansas",
                "BYU", "Gonzaga", "Miami (FL)", "Purdue",
            ],
            2: [
                "Duke", "St. John's", "Michigan State", "UConn",
                "Florida", "Nebraska", "Illinois", "Houston",
                "Michigan", "Alabama", "Virginia", "Iowa State",
                "Arizona", "Arkansas", "Gonzaga", "Purdue",
            ],
            3: [
                "St. John's", "UConn",
                "Florida", "Houston",
                "Michigan", "Iowa State",
                "Arizona", "Purdue",
            ],
            4: [
                "St. John's",
                "Arizona",
                "Florida",
                "Michigan",
            ],
            5: [
                "St. John's",
                "Michigan",
            ],
            6: [
                "St. John's",
            ],
        },
    },

    "E3_IowaState": {
        "label":      "Entry 3 — Iowa State",
        "champion":   "Iowa State",
        "tiebreaker": 131,
        "color":      C,
        "bonus":      0,
        "picks": {
            1: [
                "Duke", "Ohio State", "St. John's", "Kansas",
                "Louisville", "Michigan State", "UCLA", "UConn",
                "Florida", "Iowa", "Vanderbilt", "Nebraska",
                "VCU", "Illinois", "Texas A&M", "Houston",
                "Michigan", "Georgia", "Texas Tech", "Alabama",
                "Tennessee", "Virginia", "Santa Clara", "Iowa State",
                "Arizona", "Utah State", "Wisconsin", "Arkansas",
                "Texas", "Gonzaga", "Missouri", "Purdue",
            ],
            2: [
                "Duke", "St. John's", "Michigan State", "UConn",
                "Florida", "Vanderbilt", "Illinois", "Houston",
                "Michigan", "Alabama", "Virginia", "Iowa State",
                "Arizona", "Arkansas", "Gonzaga", "Purdue",
            ],
            3: [
                "Duke", "UConn",
                "Florida", "Illinois",
                "Michigan", "Iowa State",
                "Arizona", "Purdue",
            ],
            4: [
                "UConn",
                "Purdue",
                "Florida",
                "Iowa State",
            ],
            5: [
                "UConn",
                "Iowa State",
            ],
            6: [
                "Iowa State",
            ],
        },
    },
}

# ── TOURNAMENT SCHEDULE ───────────────────────────────────────────────────────

ROUND_DATES = {
    1: ["2026-03-19", "2026-03-20"],
    2: ["2026-03-21", "2026-03-22"],
    3: ["2026-03-27", "2026-03-28"],
    4: ["2026-03-29", "2026-03-30"],
    5: ["2026-04-04"],
    6: ["2026-04-06"],
}

# ── NCAA API ──────────────────────────────────────────────────────────────────

API_BASE = "https://ncaa-api.henrygd.me"

def fetch_scoreboard(date_str):
    """Fetch all games for a given date (YYYY-MM-DD)."""
    y, m, d = date_str.split("-")
    url = f"{API_BASE}/scoreboard/basketball-men/d1/{y}/{m}/{d}/all-conf"
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        return r.json().get("games", [])
    except Exception as e:
        print(clr(f"  ⚠ API error for {date_str}: {e}", R))
        return []

def normalize_name(raw):
    """Normalize team name from API to match our picks."""
    if not raw:
        return ""
    raw = raw.strip()
    mappings = {
        "Ohio St.":          "Ohio State",
        "Saint Mary's (CA)": "Saint Mary's",
        "N. Dakota St.":     "North Dakota State",
        "N. Dakota St":      "North Dakota State",
        "Iowa St.":          "Iowa State",
        "Mich. St.":         "Michigan State",
        "Michigan St.":      "Michigan State",
        "VCU":               "VCU",
        "N. Carolina":       "North Carolina",
        "UConn":             "UConn",
        "High Point":        "High Point",
        "St. John's":        "St. John's",
        "Texas A&M":         "Texas A&M",
        "S. Florida":        "South Florida",
        "South Fla.":        "South Florida",
        "Villanova":         "Villanova",
        "Miami (FL)":        "Miami (FL)",
        "Kennesaw St.":      "Kennesaw State",
        "Tenn. St.":         "Tennessee State",
        "Tennessee St.":     "Tennessee State",
        "Santa Clara":       "Santa Clara",
        "Wright St.":        "Wright State",
        "Cal Baptist":       "Cal Baptist",
    }
    return mappings.get(raw, raw)

def get_round_for_date(date_str):
    rounds = []
    for rnd, dates in ROUND_DATES.items():
        if date_str in dates:
            rounds.append(rnd)
    return rounds

def fetch_all_results():
    """Fetch completed game results across all tournament dates so far."""
    today = date.today().isoformat()
    results = {}

    for rnd, dates in ROUND_DATES.items():
        for d in dates:
            if d > today:
                continue
            games = fetch_scoreboard(d)
            for g in games:
                gm = g.get("game", {})
                state = gm.get("gameState", "")
                if state not in ("final", "live"):
                    continue
                away_raw   = (gm.get("away", {}) or {}).get("names", {}).get("short", "")
                home_raw   = (gm.get("home", {}) or {}).get("names", {}).get("short", "")
                away_score = int((gm.get("away", {}) or {}).get("score", 0) or 0)
                home_score = int((gm.get("home", {}) or {}).get("score", 0) or 0)
                period     = gm.get("currentPeriod", "")
                clock      = gm.get("contestClock", "")

                away = normalize_name(away_raw)
                home = normalize_name(home_raw)

                is_final = (state == "final")
                is_live  = (state == "live")

                if is_final:
                    winner = away if away_score > home_score else home
                    loser  = home if away_score > home_score else away
                    results[(away, home)] = {
                        "winner": winner, "loser": loser,
                        "away_score": away_score, "home_score": home_score,
                        "state": "final", "period": period, "clock": clock,
                        "round": rnd,
                    }
                elif is_live:
                    leader = away if away_score >= home_score else home
                    results[(away, home)] = {
                        "winner": leader, "loser": None,
                        "away_score": away_score, "home_score": home_score,
                        "state": "live", "period": period, "clock": clock,
                        "round": rnd,
                        "away": away, "home": home,
                    }

    return results

def find_game_result(team, results):
    for (away, home), result in results.items():
        if team in (away, home):
            return result
    return None

def score_entry(entry_key, results):
    entry    = ENTRIES[entry_key]
    score    = 0
    max_poss = 1920
    detail   = []

    for rnd in sorted(entry["picks"].keys()):
        pts = ROUND_POINTS[rnd]
        for team in entry["picks"][rnd]:
            result = find_game_result(team, results)

            if result is None:
                detail.append((rnd, team, "upcoming", 0, None))
                continue

            state = result["state"]
            if state == "final":
                if result["winner"] == team:
                    score    += pts
                    detail.append((rnd, team, "hit", pts, result))
                else:
                    max_poss -= pts
                    detail.append((rnd, team, "miss", 0, result))
            elif state == "live":
                if result["winner"] == team:
                    detail.append((rnd, team, "live_winning", pts, result))
                else:
                    detail.append((rnd, team, "live_losing", 0, result))

    return score, max_poss, detail

def calc_ev(entry_key, score, max_poss):
    entry      = ENTRIES[entry_key]
    champion   = entry["champion"]
    bonus      = entry["bonus"]
    co_pickers = CO_PICKERS.get(champion, 500)
    win_prob   = WIN_PROB.get(champion, 0.05)

    pick_pct      = co_pickers / FIELD_SIZE
    ratio         = win_prob / pick_pct
    base_ev       = PRIZE_POOL / FIELD_SIZE
    raw_ev        = base_ev * ratio * SKILL_EDGE
    net_ev        = raw_ev - ENTRY_FEE + bonus
    ceiling_factor= max_poss / 1920
    adjusted_ev   = net_ev * ceiling_factor

    return raw_ev, net_ev, adjusted_ev, ratio, pick_pct * 100

def get_prize_for_rank(rank):
    for lo, hi, prize in PRIZE_TABLE:
        if lo <= rank <= hi:
            return prize
    return 0

def print_header():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print()
    print(clr("━" * 72, W))
    print(clr("  DraftKings $1M Bracket — Live EV Tracker", W) +
          clr(f"  [{now}]", DIM))
    print(clr("━" * 72, W))
    print(clr(f"  Field: {FIELD_SIZE:,} entries  │  Prize pool: ${PRIZE_POOL:,}  │  "
              f"Entry: ${ENTRY_FEE}  │  Skill edge: {(SKILL_EDGE-1)*100:.0f}%", DIM))
    print()

def print_live_scores(results):
    live_games  = [(k, v) for k, v in results.items() if v["state"] == "live"]
    final_games = [(k, v) for k, v in results.items() if v["state"] == "final"]

    if final_games:
        print(clr("  ── FINAL ──────────────────────────────────────────────────────", DIM))
        for (away, home), r in sorted(final_games, key=lambda x: x[1]["round"]):
            w, l = r["winner"], r["loser"]
            print(f"    {clr('✓', G)} {clr(w, G)} def. {clr(l, R)}  "
                  f"{clr(str(r['away_score']) + '–' + str(r['home_score']), DIM)}")

    if live_games:
        print(clr("\n  ── LIVE ───────────────────────────────────────────────────────", DIM))
        for (away, home), r in live_games:
            leader  = clr(r["away"] + " " + str(r["away_score"]), Y if r["winner"] == r["away"] else DIM)
            trailer = clr(r["home"] + " " + str(r["home_score"]), Y if r["winner"] == r["home"] else DIM)
            period  = r.get("period", "")
            clock   = r.get("clock", "")
            print(f"    🔴 {leader}  {clr('vs', DIM)}  {trailer}  "
                  f"{clr(period + ' ' + clock, DIM)}")
    print()

def print_entry(entry_key, results):
    entry = ENTRIES[entry_key]
    color = entry["color"]
    label = entry["label"]

    score, max_poss, detail = score_entry(entry_key, results)
    raw_ev, net_ev, adj_ev, ratio, pick_pct = calc_ev(entry_key, score, max_poss)

    champion = entry["champion"]
    co       = CO_PICKERS.get(champion, "?")
    win_prob = WIN_PROB.get(champion, 0) * 100
    tb       = entry["tiebreaker"]
    bonus    = entry["bonus"]

    print(clr("  " + "─" * 68, DIM))
    print(f"  {clr(label, color + BLD)}")
    print(f"  {clr('Champion:', DIM)} {clr(champion, color)}  "
          f"{clr(f'Win prob: {win_prob:.1f}%', DIM)}  "
          f"{clr(f'Co-pickers: {co}', DIM)}  "
          f"{clr(f'Pick%: {pick_pct:.2f}%', DIM)}  "
          f"{clr(f'TB: {tb}', DIM)}")
    print()

    pct_ceiling = f"{max_poss / 1920 * 100:.0f}%"
    print(f"    {clr('Score:', DIM)} {clr(str(score), W)}  "
          f"{clr('Max possible:', DIM)} {clr(str(max_poss), W)}  "
          f"{clr(f'({pct_ceiling} of perfect)', DIM)}")
    print()

    hits      = [d for d in detail if d[2] == "hit"]
    misses    = [d for d in detail if d[2] == "miss"]
    live_win  = [d for d in detail if d[2] == "live_winning"]
    live_lose = [d for d in detail if d[2] == "live_losing"]
    upcoming  = [d for d in detail if d[2] == "upcoming"]

    if misses:
        miss_str = ", ".join(f"{clr(d[1], R)} (R{d[0]})" for d in misses)
        print(f"    {clr('❌ Misses:', R)}  {miss_str}")
    if hits:
        hit_str = ", ".join(f"{clr(d[1], G)} (R{d[0]})" for d in hits[:12])
        suffix  = f" {clr(f'+{len(hits)-12} more', DIM)}" if len(hits) > 12 else ""
        print(f"    {clr('✅ Hits:  ', G)}  {hit_str}{suffix}")
    if live_win:
        lw_str = ", ".join(f"{clr(d[1], Y)} winning (R{d[0]})" for d in live_win)
        print(f"    {clr('🔄 Live ↑:', Y)}  {lw_str}")
    if live_lose:
        ll_str = ", ".join(f"{clr(d[1], R)} trailing (R{d[0]})" for d in live_lose)
        print(f"    {clr('🔄 Live ↓:', R)}  {ll_str}")
    if upcoming:
        up_str = ", ".join(f"{d[1]} (R{d[0]})" for d in upcoming[:8])
        suffix = f" +{len(upcoming)-8} more" if len(upcoming) > 8 else ""
        print(f"    {clr('⏰ Upcoming:', DIM)}  {clr(up_str + suffix, DIM)}")

    print()
    ev_color  = G if net_ev > 0 else R
    adj_color = G if adj_ev > 0 else R
    bonus_str = f"  {clr(f'+ ${bonus} bonus EV', Y)}" if bonus > 0 else ""
    print(f"    {clr('Value ratio:', DIM)} {clr(f'{ratio:.2f}×', color)}"
          f"  {clr('Raw EV:', DIM)} ${raw_ev:.0f}"
          f"  {clr('Net EV:', DIM)} {clr(f'${net_ev:+.0f}', ev_color)}{bonus_str}")
    print(f"    {clr('Ceiling-adjusted EV:', DIM)} {clr(f'${adj_ev:+.0f}', adj_color)}"
          f"  {clr(f'(based on {max_poss}/{1920} max remaining)', DIM)}")
    print()

def print_portfolio_summary(results):
    print(clr("  ── PORTFOLIO SUMMARY ──────────────────────────────────────────────", W))
    print()

    total_raw = 0
    total_net = 0
    total_adj = 0
    total_invested = len(ENTRIES) * ENTRY_FEE

    for ek in ENTRIES:
        score, max_poss, _ = score_entry(ek, results)
        raw_ev, net_ev, adj_ev, ratio, _ = calc_ev(ek, score, max_poss)
        total_raw += raw_ev
        total_net += net_ev
        total_adj += adj_ev

    roi     = total_net / total_invested * 100
    adj_roi = total_adj / total_invested * 100

    net_color = G if total_net > 0 else R
    adj_color = G if total_adj > 0 else R

    print(f"    {'Investment:':<28} ${total_invested}")
    print(f"    {'Total raw EV:':<28} ${total_raw:.0f}")
    print(f"    {'Total net EV:':<28} {clr(f'${total_net:+.0f}', net_color)}"
          f"  {clr(f'({roi:+.0f}% ROI)', net_color)}")
    print(f"    {'Ceiling-adjusted total EV:':<28} {clr(f'${total_adj:+.0f}', adj_color)}"
          f"  {clr(f'({adj_roi:+.0f}% ROI)', adj_color)}")
    print()
    print(f"    {clr('Note: Ceiling-adjusted EV scales down entries', DIM)}")
    print(f"    {clr('whose max-possible has been reduced by missed picks.', DIM)}")
    print()

    duke_result = find_game_result("Duke", results)
    if duke_result:
        if duke_result["state"] == "live":
            ldr    = duke_result["winner"]
            asc    = duke_result["away_score"]
            hsc    = duke_result["home_score"]
            period = duke_result.get("period", "")
            clock  = duke_result.get("clock", "")
            if ldr != "Duke":
                print(f"    {clr('⚡ DUKE IS LOSING LIVE', Y+BLD)} — {asc}–{hsc} ({period} {clock})")
                print(f"    {clr('   If Duke loses: 1,714 entries lose 320pts from max', Y)}")
                print(f"    {clr('   → effective field thins, improving your EV', Y)}")
                print(f"    {clr('   → Entry 2 (St. Johns) East path gets easier', Y)}")
                print()
        elif duke_result["state"] == "final":
            if duke_result["winner"] != "Duke":
                print(f"    {clr('⚡ DUKE ELIMINATED', G+BLD)} — 1,714 entries capped at ~1,600 max")
                print(f"    {clr('   Entry 2 (St. Johns) East path now much easier', G)}")
                print()

def run(watch_interval=None):
    while True:
        if watch_interval:
            os.system("clear" if os.name != "nt" else "cls")

        print_header()
        print(clr("  Fetching live scores from ncaa-api.henrygd.me...", DIM))
        results = fetch_all_results()
        n_final = sum(1 for v in results.values() if v["state"] == "final")
        n_live  = sum(1 for v in results.values() if v["state"] == "live")
        print(clr(f"  {n_final} games final  │  {n_live} games live", DIM))
        print()

        if results:
            print_live_scores(results)

        for ek in ENTRIES:
            print_entry(ek, results)

        print_portfolio_summary(results)

        print(clr("  ── CO-PICKER REFERENCE (from lock data) ────────────────────────", DIM))
        print()
        for champ, co in CO_PICKERS.items():
            wp    = WIN_PROB.get(champ, 0) * 100
            pp    = co / FIELD_SIZE * 100
            ratio = WIN_PROB.get(champ, 0) / (co / FIELD_SIZE)
            print(f"    {champ:<14} Co-pickers: {co:>4}  Pick%: {pp:>5.2f}%  "
                  f"Win prob: {wp:>4.1f}%  Value ratio: {ratio:.2f}×")
        print()

        if not watch_interval:
            break

        print(clr(f"  ↻  Refreshing in {watch_interval}s — Ctrl+C to exit", DIM))
        try:
            time.sleep(watch_interval)
        except KeyboardInterrupt:
            print(clr("\n  Stopped.", DIM))
            break

# ── ENTRY POINT ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    interval = None

    args = sys.argv[1:]
    if "--watch" in args:
        idx = args.index("--watch")
        try:
            interval = int(args[idx + 1])
        except (IndexError, ValueError):
            interval = 60

    if "--help" in args or "-h" in args:
        print(__doc__)
        sys.exit(0)

    run(watch_interval=interval)
