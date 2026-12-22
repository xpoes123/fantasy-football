"""Season gradebook: deep per-team facts and curved grades for every league (regular season only).

Run: python3 gradebook.py          writes data/cache/gradebook.json and prints a readable sheet
     python3 gradebook.py --test   offline self-check

Grade = 35% team strength (record if you played everyone every week), 25% draft, 15% lineup setting,
15% actual record, 10% pickups. Each part is a z-score against the league, so grades are on a curve.

Manager grade = the same recipe with luck removed: missed games by drafted players are credited at that player's own pace
(shrunk toward what the draft slot normally returns), and the head-to-head record is dropped because schedule is luck.
Starting someone who didn't play still counts against you: that one was avoidable.
"""
import json, math, os, statistics as st, sys, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from superlatives import FLEX, optimal, streaks

LEAGUES = {"poverty": "1393861542625169408", "sharp": "1400294771536171008",
           "fde": "1395587120424316928", "tnt": "1395399704828723200"}
WEIGHTS = {"strength": .35, "draft": .25, "lineup": .15, "record": .15, "pickups": .10}
POS = ("QB", "RB", "WR", "TE", "K", "DEF")
CUTS = [(1.25, "A+"), (.85, "A"), (.6, "A-"), (.35, "B+"), (.1, "B"), (-.15, "B-"), (-.4, "C+"), (-.65, "C"),
        (-.9, "C-"), (-1.25, "D"), (-9e9, "F")]
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "cache", "gradebook_api")


def api(path, ttl=6 * 3600):
    from monitor import _api
    f = os.path.join(CACHE, path.replace("/", "_") + ".json")
    if os.path.exists(f) and time.time() - os.path.getmtime(f) < ttl:
        return json.load(open(f))
    d = _api(path)
    os.makedirs(CACHE, exist_ok=True)
    json.dump(d, open(f, "w"))
    return d


MANAGER = {"healthy": .40, "draft_adj": .30, "lineup": .18, "pickups": .12}


def pace(pts, played, missed, slot_rate, prior=4):
    """Points the missed games were worth: own per-game rate, with `prior` games of slot-average mixed in."""
    return missed * (pts + prior * slot_rate) / (played + prior)


def letter(z):
    return next(g for c, g in CUTS if z >= c)


def zs(d):
    m, s = st.mean(d.values()), st.pstdev(d.values()) or 1
    return {k: (v - m) / s for k, v in d.items()}


def logfit(xy):
    """Least-squares y = a + b ln(x)."""
    lx, y = [math.log(x) for x, _ in xy], [v for _, v in xy]
    mx, my = st.mean(lx), st.mean(y)
    b = sum((a - mx) * (c - my) for a, c in zip(lx, y)) / sum((a - mx) ** 2 for a in lx)
    return lambda x: max(0, my + b * (math.log(x) - mx))


def rec_vs(mine, opp_of, scores, me, other, weeks):
    """My wins if I had `other`'s schedule."""
    w = 0
    for k in weeks:
        o = opp_of[k][other]
        o = other if o == me else o
        w += scores[k][me] > scores[k][o]
    return w


def league(key, lid, meta, wk, byes):
    L = api(f"league/{lid}")
    last = L["settings"]["playoff_week_start"] - 1
    weeks = range(1, last + 1)
    slots = [s for s in L["roster_positions"] if s != "BN"]
    pos = {p: m.get("pos") or m.get("position") for p, m in meta.items()}
    pos = {p: q if q in POS else "WR" if meta[p].get("name") == "Travis Hunter" or meta[p].get("full_name") == "Travis Hunter" else q for p, q in pos.items()}
    nm = lambda p: meta.get(p, {}).get("name") or meta.get(p, {}).get("full_name") or p
    users = {u["user_id"]: u for u in api(f"league/{lid}/users")}
    ros = api(f"league/{lid}/rosters")
    name = {r["roster_id"]: (users.get(r["owner_id"]) or {}).get("display_name", "?") for r in ros}
    n = len(name)
    M = {w: {m["roster_id"]: m for m in api(f"league/{lid}/matchups/{w}")} for w in list(weeks) + [last + 1]}
    sc = {w: {r: m["points"] for r, m in M[w].items()} for w in M}
    opp = {w: {r: next((q for q, x in M[w].items() if q != r and m["matchup_id"] and x["matchup_id"] == m["matchup_id"]), None)
               for r, m in M[w].items()} for w in M}
    pts = lambda p, w: (wk[w].get(p) or {}).get("pts_ppr") or 0
    season = lambda p, a=1: sum(pts(p, w) for w in range(a, last + 1))
    gp = lambda p, w: bool((wk[w].get(p) or {}).get("gp"))
    # replacement level: the first player past what the league starts at each position
    need = {q: slots.count(q) * n for q in POS}
    flex = sum(s in FLEX for s in slots) * n
    te = any(s == "FLEX" for s in slots)
    need["RB"] += round(flex * (.45 if te else .5)); need["WR"] += round(flex * (.45 if te else .5)); need["TE"] += round(flex * .1) if te else 0
    allp = defaultdict(list)
    for p in {p for w in weeks for p in wk[w]}:
        if pos.get(p) in POS:
            allp[pos[p]].append((season(p), p))
    repl, prank = {}, {}
    for q, v in allp.items():
        v.sort(reverse=True)
        repl[q] = v[min(need[q], len(v) - 1)][0]
        prank.update({p: i + 1 for i, (_, p) in enumerate(v)})
    vor = lambda p: max(0, season(p) - repl.get(pos.get(p), 0))
    draft = api(f"draft/{L['draft_id']}/picks")
    exp = logfit([(d["pick_no"], vor(d["player_id"])) for d in draft])
    started = [(pos.get(p), m["players_points"].get(p, 0)) for w in weeks for m in M[w].values() for p in m["starters"] if p != "0"]
    base = {q: st.quantiles([v for a, v in started if a == q], n=10)[2] for q in POS}
    tx = [(w, x) for w in range(1, last + 2) for x in api(f"league/{lid}/transactions/{w}") if x["status"] == "complete"]
    T, raw = {}, {k: {} for k in WEIGHTS}
    ppg = {r: defaultdict(float) for r in name}
    for w in weeks:
        for r, m in M[w].items():
            for p in m["starters"]:
                if p != "0":
                    ppg[r][pos.get(p)] += m["players_points"].get(p, 0) / last
    for r, who in name.items():
        mine = [sc[w][r] for w in weeks]
        res = ["W" if sc[w][r] > sc[w][opp[w][r]] else "L" for w in weeks]
        ap = sum(sc[w][r] > v for w in weeks for q, v in sc[w].items() if q != r)
        drafted = {d["player_id"] for d in draft if d["roster_id"] == r}
        traded_in = {p for _, x in tx if x["type"] == "trade" for p, q in (x["adds"] or {}).items() if q == r}
        opt, dnp, swaps, pick, st_pts = [], [], [], defaultdict(list), defaultdict(float)
        for w in weeks:
            m = M[w][r]; pp = m["players_points"]; o = sc[w][opp[w][r]]
            opt.append(optimal(pp, pos, L["roster_positions"]))
            for p, s in zip(m["starters"], slots):
                if p == "0":
                    dnp.append((w, "empty slot", "empty")); continue
                v = pp.get(p, 0); st_pts[p] += v
                if pos.get(p) != "DEF" and not gp(p, w):
                    dnp.append((w, nm(p), "bye" if w in byes.get(meta.get(p, {}).get("team"), ()) else "out"))
                if p not in drafted and p not in traded_in:
                    pick[p].append(v - base[pos[p]])
                ok = FLEX.get(s, (s,))
                for b, bv in pp.items():
                    if b not in m["starters"] and pos.get(b) in ok:
                        swaps.append((round(bv - v, 1), w, nm(b), round(bv, 1), nm(p), round(v, 1),
                                      "cost the game" if sc[w][r] < o < sc[w][r] + bv - v else ""))
        gained = {p: sum(v) for p, v in pick.items()}
        alt = {name[q]: rec_vs(mine, opp, sc, r, q, weeks) for q in name if q != r}
        picks = sorted((d for d in draft if d["roster_id"] == r), key=lambda d: d["pick_no"])
        dl = [dict(rd=d["round"], no=d["pick_no"], p=nm(d["player_id"]), pos=pos.get(d["player_id"]), rank=prank.get(d["player_id"]),
                   pts=round(season(d["player_id"]), 1), val=round(vor(d["player_id"]) - exp(d["pick_no"])),
                   out=sum(not gp(d["player_id"], w) and w not in byes.get(meta.get(d["player_id"], {}).get("team"), ()) for w in weeks)) for d in picks]
        lost = 0
        for d in dl:
            q, played = d["pos"], sum(gp(d_id, w) for d_id in [next(x["player_id"] for x in picks if x["pick_no"] == d["no"])] for w in weeks)
            slot = (exp(d["no"]) + repl.get(q, 0)) / (last - 1)
            back = pace(d["pts"], played, d["out"], slot) if q != "DEF" else 0
            rr = repl.get(q, 0)
            d["adj"] = round(max(0, d["pts"] + back - rr) - exp(d["no"]))
            d["hurt"] = round(max(0, back - d["out"] * rr / (last - 1)))   # value above a replacement-level fill-in
            lost += d["hurt"]
        drops = []
        for w, x in tx:
            for p, q in (x["drops"] or {}).items():
                if q == r and w <= last and x["type"] != "trade" and pos.get(p) not in ("K", "DEF"):
                    back = any(p in M[k][r]["players_points"] for k in weeks if k > w)
                    by = defaultdict(float)
                    for k in weeks:
                        if k > w:
                            for q2, m2 in M[k].items():
                                if q2 != r and p in m2["starters"]:
                                    by[name[q2]] += m2["players_points"][p]
                    if not back:
                        drops.append((round(season(p, w + 1), 1), nm(p), w, {a: round(b, 1) for a, b in by.items()}))
        ledger = []
        for w, x in sorted(tx, key=lambda z: z[1]["status_updated"]):
            for p, q in (x["adds"] or {}).items():
                if q == r and x["type"] != "trade" and w <= last:
                    ledger.append(dict(w=w, p=nm(p), id=p, pos=pos.get(p), bid=(x.get("settings") or {}).get("waiver_bid") or 0, how=x["type"], held=0, starts=0, pts=0, val=0))
        for w in weeks:
            for p in M[w][r]["players_points"]:
                e = next((e for e in reversed(ledger) if e["id"] == p and e["w"] <= w), None)
                if e:
                    e["held"] += 1
                    if p in M[w][r]["starters"]:
                        v = M[w][r]["players_points"][p]
                        e["starts"] += 1; e["pts"] += v; e["val"] += v - base[pos[p]]
        for e in ledger:
            e.pop("id"); e["pts"], e["val"] = round(e["pts"], 1), round(e["val"], 1)
            e["tag"] = "never started" if not e["starts"] else "hit" if e["val"] >= 20 else "useful" if e["val"] >= 5 else "filler" if e["val"] > -5 else "hurt"
        log = []
        for i, w in enumerate(weeks):
            m = M[w][r]; me, th = sc[w][r], sc[w][opp[w][r]]
            rk = 1 + sum(v > me for v in sc[w].values())
            line = sorted(((m["players_points"].get(p, 0), nm(p)) for p in m["starters"] if p != "0"), reverse=True)
            won = me > th
            note = ("Would have beaten everyone else that week" if not won and rk == 2 else "Lost with a top-half score" if not won and rk <= n // 2 else
                    "The right bench call wins it" if not won and opt[i] > th else "No lineup saves this one" if not won else
                    "Top score of the week" if rk == 1 else "Won with a bottom-half score" if rk > n // 2 else "Comfortable" if me - th >= 25 else "Close one" if me - th < 5 else "Earned it")
            log.append(dict(w=w, opp=name[opp[w][r]], me=round(me, 2), th=round(th, 2), won=won, rk=rk, opt=round(opt[i], 1), best=line[0], dud=line[-1], note=note))
        donly = [optimal({p: pts(p, w) for p in drafted}, pos, L["roster_positions"]) for w in weeks]
        h2h = defaultdict(lambda: [0, 0])
        for w, a in zip(weeks, res):
            h2h[name[opp[w][r]]][a == "L"] += 1
        T[who] = dict(
            w=res.count("W"), l=res.count("L"), pf=round(sum(mine), 1), pa=round(sum(sc[w][opp[w][r]] for w in weeks), 1),
            games=[[w, round(sc[w][r], 2), round(sc[w][opp[w][r]], 2), name[opp[w][r]], a] for w, a in zip(weeks, res)],
            allplay=[ap, last * (n - 1) - ap], xw=round(ap / (n - 1), 1), luck=round(res.count("W") - ap / (n - 1), 1), sched=alt,
            sd=round(st.pstdev(mine), 1), half=[round(st.mean(mine[:7]), 1), round(st.mean(mine[7:]), 1)],
            eff=round(100 * sum(mine) / sum(opt), 1), left=round(sum(opt) - sum(mine)),
            optw=sum(o > sc[w][opp[w][r]] for w, o in zip(weeks, opt)), streaks=streaks(res),
            dnp=dnp, swaps=sorted(swaps, reverse=True)[:3], cost=sorted((s for s in swaps if s[6]), key=lambda s: -s[0])[:3],
            pos={q: round(ppg[r][q], 1) for q in POS}, posrank={q: 1 + sum(ppg[z][q] > ppg[r][q] for z in name) for q in POS},
            draft=dl, draftval=sum(d["val"] for d in dl), top=[(nm(p), pos.get(p), round(v, 1)) for p, v in sorted(st_pts.items(), key=lambda z: -z[1])[:6]],
            adds=sum(x["type"] != "trade" and r in x["roster_ids"] and bool(x["adds"]) for _, x in tx),
            pickups=[(nm(p), pos.get(p), len(pick[p]), round(st_pts[p], 1), round(g, 1)) for p, g in sorted(gained.items(), key=lambda z: -z[1])[:5]],
            pickval=round(sum(max(0, g) for g in gained.values())), pickpts=round(sum(st_pts[p] for p in pick)), drops=sorted(drops, key=lambda z: -z[0])[:4],
            faab=sorted(((x["settings"]["waiver_bid"], nm(next(iter(x["adds"]))), w) for w, x in tx if x["type"] == "waiver" and r in x["roster_ids"]
                         and x["adds"] and (x.get("settings") or {}).get("waiver_bid")), reverse=True)[:4],
            trades=[(w, {name[q]: [nm(p) for p, z in (x["adds"] or {}).items() if z == q] for q in x["roster_ids"]}) for w, x in tx if x["type"] == "trade" and r in x["roster_ids"]],
            h2h={k: v for k, v in h2h.items()}, wk15=[round(sc[last + 1].get(r) or 0, 2), name.get(opp[last + 1].get(r)), round(sc[last + 1].get(opp[last + 1].get(r)) or 0, 2)],
            injlost=lost, draftadj=sum(d["adj"] for d in dl), ledger=ledger, log=log, donly=round(sum(donly)), luckyw=sum(g["won"] and g["rk"] > n // 2 for g in log), unluckyl=sum(not g["won"] and g["rk"] <= n // 2 for g in log),
            core_out=sum(d["out"] for d in dl[:6]))
        raw["strength"][who], raw["record"][who] = ap, res.count("W")
        raw["draft"][who], raw["pickups"][who] = T[who]["draftval"], T[who]["pickval"]
        raw["lineup"][who] = T[who]["eff"] - len(dnp) * .25
    Z = {k: zs(v) for k, v in raw.items()}
    M2 = {"healthy": zs({k: t["pf"] + t["injlost"] for k, t in T.items()}), "draft_adj": zs({k: t["draftadj"] for k, t in T.items()}),
          "lineup": Z["lineup"], "pickups": Z["pickups"]}
    mgr = zs({k: sum(MANAGER[a] * M2[a][k] for a in MANAGER) for k in T})
    il = st.mean(t["injlost"] for t in T.values())
    for k, t in T.items():
        t.update(mz=round(mgr[k], 2), mgrade=letter(mgr[k]), mparts={a: letter(M2[a][k]) for a in M2}, injvs=round(t["injlost"] - il),
                 injrank=1 + sum(x["injlost"] > t["injlost"] for x in T.values()))
    for i, k in enumerate(sorted(T, key=lambda t: -mgr[t])):
        T[k]["mrank"] = i + 1
    comp = zs({who: sum(WEIGHTS[k] * Z[k][who] for k in WEIGHTS) for who in T})
    seeds = sorted(T, key=lambda t: (-T[t]["w"], -T[t]["pf"]))
    for i, who in enumerate(sorted(T, key=lambda t: -comp[t])):
        T[who].update(rank=i + 1, seed=seeds.index(who) + 1, z=round(comp[who], 2), grade=letter(comp[who]), parts={k: letter(Z[k][who]) for k in WEIGHTS},
                      partz={k: round(Z[k][who], 2) for k in WEIGHTS}, pfrank=1 + sum(t["pf"] > T[who]["pf"] for t in T.values()))
    ae = st.mean(t["eff"] for t in T.values()) / 100
    for t in T.values():
        t["work"] = round(t["pf"] - ae * t["donly"])   # points over a draft-only roster set at league-average skill
    chk = [abs(v - pts(p, w)) for w in weeks for m in M[w].values() for p, v in m["players_points"].items() if pos.get(p) != "DEF"]
    print(key, "stats vs league scoring: mean abs diff", round(st.mean(chk), 3), "max", round(max(chk), 1))
    return dict(name=L["name"], n=n, last=last, teams=T, avg={q: round(st.mean(ppg[r][q] for r in name), 1) for q in POS})


def show(key, G):
    print(f"\n######## {key} {G['name']}  pos avg {G['avg']}")
    for who, t in sorted(G["teams"].items(), key=lambda z: z[1]["rank"]):
        a = sorted(t["sched"].values())
        print(f"\n## {who} {t['grade']} z{t['z']} parts {t['parts']}\n {t['w']}-{t['l']} seed {t['seed']} PF {t['pf']}(#{t['pfrank']}) PA {t['pa']} allplay {t['allplay'][0]}-{t['allplay'][1]} luck {t['luck']} othersched {a[0]}-{a[-1]}w avg{st.mean(a):.1f} halves {t['half']} sd {t['sd']}")
        print(" games", " ".join(f"{w}{r}{m:.0f}-{o:.0f}{q[:5]}" for w, m, o, q, r in t["games"]), "| wk15", t["wk15"])
        print(" pos", " ".join(f"{q}{t['pos'][q]}(#{t['posrank'][q]})" for q in POS), "| top", t["top"])
        print(f" lineup eff {t['eff']} left {t['left']} optimal-record {t['optw']}w dnp {len(t['dnp'])} {t['dnp'][:7]}\n  swaps {t['swaps']}\n  cost {t['cost']}")
        print(f" draft val {t['draftval']} core_out {t['core_out']}:", "; ".join(f"R{d['rd']} {d['p']} {d['pos']}{d['rank']} {d['pts']:.0f} {d['val']:+d}{' out'+str(d['out']) if d['out'] else ''}" for d in t["draft"]))
        print(f" pickups n{t['adds']} val {t['pickval']} pts {t['pickpts']}", t["pickups"], "faab", t["faab"], "\n  drops", t["drops"], "trades", t["trades"])


if __name__ == "__main__":
    if "--test" in sys.argv:
        assert letter(2) == "A+" and letter(0) == "B-" and letter(-3) == "F"
        assert abs(sum(WEIGHTS.values()) - 1) < 1e-9
        assert abs(sum(MANAGER.values()) - 1) < 1e-9
        assert pace(100, 10, 0, 5) == 0 and pace(0, 0, 13, 5) == 65 and 13 < pace(200, 10, 1, 5) < 20
        f = logfit([(1, 100), (math.e, 50), (math.e ** 2, 0)]); assert abs(f(1) - 100) < 1e-6 and f(1000) == 0
        # a beats c, loses to b. On b's schedule a plays b itself in the week b played a.
        s, o = {1: {"a": 5, "b": 9, "c": 1, "d": 7}}, {1: {"a": "b", "b": "a", "c": "d", "d": "c"}}
        assert rec_vs(None, o, s, "a", "b", [1]) == 0 and rec_vs(None, o, s, "a", "d", [1]) == 1 and rec_vs(None, o, s, "a", "c", [1]) == 0
        print("ok"); sys.exit()
    import data
    meta = data.sleeper_players()
    with ThreadPoolExecutor(8) as ex:
        wk = dict(zip(range(1, 15), ex.map(lambda w: api(f"stats/nfl/regular/2026/{w}"), range(1, 15))))
        list(ex.map(api, [f"league/{l}/{k}/{w}" for l in LEAGUES.values() for k in ("matchups", "transactions") for w in range(1, 16)]))
    played = {w: {meta[p].get("team") for p, s in wk[w].items() if s.get("gp") and p in meta} for w in wk}
    count = {w: defaultdict(int) for w in wk}
    for w in wk:
        for p, s in wk[w].items():
            if s.get("gp") and p in meta:
                count[w][meta[p].get("team")] += 1
    teams = {t for w in played for t in played[w] if t}
    byes = {t: {w for w in wk if count[w][t] < 15} for t in teams}   # a few traded players still "play" on a bye week
    print("byes", {t: sorted(b) for t, b in byes.items()})
    out = {k: league(k, l, meta, wk, byes) for k, l in LEAGUES.items()}
    json.dump(out, open(os.path.join(os.path.dirname(CACHE), "gradebook.json"), "w"))
    for k, g in out.items():
        show(k, g)
