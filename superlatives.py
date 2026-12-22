"""Per-team season stats for end-of-year superlatives (regular season, Sleeper).

Run: python3 superlatives.py [league_id ...]   prints one JSON-ish fact sheet per league
     python3 superlatives.py --test            offline self-check
"""
import statistics as st
import sys

LEAGUES = ["1393861542625169408", "1400294771536171008", "1395587120424316928"]
FLEX = {"FLEX": ("RB", "WR", "TE"), "WRRB_FLEX": ("RB", "WR")}


def optimal(pts, pos, slots):
    """Best legal lineup total. Fixed slots first, then flex: exact while flexes share one eligibility set."""
    left = sorted(pts, key=lambda p: -pts[p])
    total = 0
    for s in sorted((s for s in slots if s != "BN"), key=lambda s: s in FLEX):
        ok = FLEX.get(s, (s,))
        p = next((p for p in left if pos.get(p) in ok), None)
        if p:
            left.remove(p)
            total += max(pts[p], 0)
    return total


def streaks(results):
    best = {"W": 0, "L": 0}
    run, prev = 0, None
    for r in results:
        run = run + 1 if r == prev else 1
        prev = r
        if r in best:
            best[r] = max(best[r], run)
    return best


def league_facts(lid):
    import config, data
    from monitor import _api
    L = _api(f"league/{lid}")
    last = L["settings"]["playoff_week_start"] - 1
    slots = L["roster_positions"]
    meta = data.sleeper_players()
    pos = {p: m.get("pos") or m.get("position") for p, m in meta.items()}
    nm = lambda p: meta.get(p, {}).get("name") or meta.get(p, {}).get("full_name") or p
    users = {u["user_id"]: u for u in _api(f"league/{lid}/users")}
    rosters = _api(f"league/{lid}/rosters")
    name = {r["roster_id"]: (users.get(r["owner_id"]) or {}).get("display_name", "?") for r in rosters}
    T = {r: dict(res=[], pf=[], pa=[], opt=[], games=[], ap=[0, 0], started={}, zeros=[], bench=[], posn={},
                 adds={"waiver": 0, "free_agent": 0, "trade": 0}, faab=[], flip=0) for r in name}
    own = {}   # (rid, pid) -> {week: (pts, started)}
    for w in range(1, last + 1):
        ms = _api(f"league/{lid}/matchups/{w}")
        sc = {m["roster_id"]: m["points"] for m in ms}
        for m in ms:
            r, t = m["roster_id"], T[m["roster_id"]]
            o = next((x for x in ms if x["matchup_id"] == m["matchup_id"] and x["roster_id"] != r), None)
            pp = m["players_points"]
            opt = optimal(pp, pos, slots)
            t["pf"].append(sc[r]); t["opt"].append(opt)
            t["ap"][0] += sum(sc[r] > v for k, v in sc.items() if k != r)
            t["ap"][1] += sum(sc[r] < v for k, v in sc.items() if k != r)
            if o:
                d = sc[r] - o["points"]
                t["pa"].append(o["points"]); t["res"].append("W" if d > 0 else "L" if d < 0 else "T")
                t["games"].append((round(d, 2), w, name[o["roster_id"]], sc[r], o["points"]))
                t["flip"] += d < 0 and opt > o["points"]
            for p, v in pp.items():
                s = p in m["starters"]
                own.setdefault((r, p), {})[w] = (v, s)
                if s:
                    t["started"][p] = t["started"].get(p, 0) + v
                    t["posn"][pos.get(p)] = t["posn"].get(pos.get(p), 0) + v
                    if v <= 0:
                        t["zeros"].append((w, nm(p)))
                else:
                    t["bench"].append((v, w, nm(p)))
            t["zeros"] += [(w, "EMPTY SLOT")] * m["starters"].count("0")
    pick = {}
    trades = []
    for w in range(1, last + 2):
        for x in _api(f"league/{lid}/transactions/{w}"):
            if x["status"] != "complete":
                continue
            if x["type"] == "trade":
                trades.append((w, {name[r]: [nm(p) for p, q in (x["adds"] or {}).items() if q == r] for r in x["roster_ids"]}))
            for r in x["roster_ids"]:
                if x["type"] in T[r]["adds"]:
                    T[r]["adds"][x["type"]] += 1
            for p, r in (x["adds"] or {}).items():
                if x["type"] != "trade":
                    pick.setdefault((r, p), w)
                    bid = (x.get("settings") or {}).get("waiver_bid")
                    if bid:
                        T[r]["faab"].append((bid, nm(p), w))
    draft = _api(f"draft/{L['draft_id']}/picks")
    season = _api(f"stats/nfl/regular/{config.SEASON}")
    pt = lambda p: round((season.get(p) or {}).get("pts_ppr") or 0, 1)
    rank = {}
    for ps in ("QB", "RB", "WR", "TE", "K", "DEF"):
        for i, p in enumerate(sorted((d["player_id"] for d in draft if pos.get(d["player_id"]) == ps), key=lambda p: -pt(p))):
            rank[p] = i + 1
    drafted = {(d["roster_id"], d["player_id"]) for d in draft}
    print(f"\n===== {L['name']} thru wk{last}  scoring rec={L['scoring_settings'].get('rec')}  bracket:")
    for b in _api(f"league/{lid}/winners_bracket"):
        print("  R%s p=%s %s v %s -> %s" % (b["r"], b.get("p"), name.get(b["t1"]), name.get(b["t2"]), name.get(b.get("w"))))
    print("TRADES", *trades, sep="\n  ")
    for r, t in sorted(T.items(), key=lambda kv: (-kv[1]["res"].count("W"), -sum(kv[1]["pf"]))):
        g = sorted(t["games"])
        n = len(name) - 1
        tot = sum(t["pf"])
        picks = sorted((d for d in draft if d["roster_id"] == r), key=lambda d: d["pick_no"])
        show = lambda d: f"R{d['round']}#{d['pick_no']} {nm(d['player_id'])} {pos.get(d['player_id'])}{rank.get(d['player_id'])} {pt(d['player_id'])}"
        fa = sorted(((round(sum(v for v, s in own[k].values() if s), 1), nm(k[1])) for k in own
                     if k[0] == r and k in pick and k not in drafted), reverse=True)[:3]
        print(f"\n## {name[r]}  {t['res'].count('W')}-{t['res'].count('L')} PF {tot:.1f} PA {sum(t['pa']):.1f}")
        print(f" allplay {t['ap'][0]}-{t['ap'][1]} xW {t['ap'][0] / n:.1f} luck {t['res'].count('W') - t['ap'][0] / n:+.1f}"
              f" | eff {100 * tot / sum(t['opt']):.1f}% left {sum(t['opt']) - tot:.0f} flips {t['flip']} | sd {st.pstdev(t['pf']):.1f}"
              f" hi {max(t['pf'])}@{t['pf'].index(max(t['pf'])) + 1} lo {min(t['pf'])}@{t['pf'].index(min(t['pf'])) + 1}")
        print(" seq", "".join(t["res"]), streaks(t["res"]), "| worst", g[0], "best", g[-1],
              "| closeL", max((x for x in g if x[0] < 0), default=None), "closeW", min((x for x in g if x[0] > 0), default=None),
              "| <5pt", sum(0 < x[0] < 5 for x in g), "W", sum(-5 < x[0] < 0 for x in g), "L")
        print(" pos", {k: round(v) for k, v in t["posn"].items()}, "| top", [(nm(p), round(v)) for p, v in sorted(t["started"].items(), key=lambda z: -z[1])[:4]],
              "| uniq starters", len(t["started"]))
        print(" adds", t["adds"], "faab", sorted(t["faab"], reverse=True)[:3], "best pickups(started pts)", fa)
        print(" zeros", len(t["zeros"]), t["zeros"][:8], "| bench bombs", sorted(t["bench"], reverse=True)[:3])
        print(" draft", " ; ".join(map(show, picks[:5])), "|| late best", " ; ".join(map(show, sorted(picks[6:], key=lambda d: -pt(d["player_id"]))[:3])))


if __name__ == "__main__":
    if "--test" in sys.argv:
        P = {"a": "RB", "b": "RB", "c": "WR", "d": "TE", "e": "QB"}
        assert optimal({"a": 10, "b": 9, "c": 8, "d": 30, "e": 5}, P, ["QB", "RB", "WRRB_FLEX", "TE", "BN"]) == 54
        assert optimal({"a": 10, "d": 30}, P, ["RB", "WRRB_FLEX"]) == 10   # TE can't fill WRRB
        assert streaks("WWLLLW") == {"W": 2, "L": 3}
        print("ok")
    else:
        for lid in sys.argv[1:] or LEAGUES:
            league_facts(lid)
