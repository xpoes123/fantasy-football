"""What separated good teams from bad across all four leagues. Reads data/cache/gradebook.json (run gradebook.py first).
All correlations are on within-league z-scores, so league size and scoring don't matter. n = 46, so |r| under ~0.29 is noise."""
import json, os, statistics as st
from collections import defaultdict
from gradebook import zs
G = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data/cache/gradebook.json")))
F = {
 "Draft value, all rounds": lambda t: t["draftval"],
 "Rounds 1-3 value": lambda t: sum(d["val"] for d in t["draft"] if d["rd"] <= 3),
 "Rounds 4-6 value": lambda t: sum(d["val"] for d in t["draft"] if 4 <= d["rd"] <= 6),
 "Rounds 7+ value": lambda t: sum(d["val"] for d in t["draft"] if d["rd"] >= 7),
 "Best single pick": lambda t: max(d["val"] for d in t["draft"]),
 "Pickup value": lambda t: t["pickval"], "Number of pickups": lambda t: len(t["ledger"]),
 "Lineup efficiency": lambda t: t["eff"], "Starts by players who didn't play": lambda t: -len(t["dnp"]),
 "Early picks' missed games": lambda t: -t["core_out"],
 "Value lost to missed games (low)": lambda t: -t["injlost"], "Draft value, injuries removed": lambda t: t["draftadj"],
 "Week-to-week steadiness": lambda t: -t["sd"], "Points against (low)": lambda t: -t["pa"],
 **{f"{q} scoring": (lambda t, q=q: t["pos"][q]) for q in ("QB", "RB", "WR", "TE", "K", "DEF")}}
def pooled(f):
    return [z for g in G.values() for z in [zs({k: f(t) for k, t in g["teams"].items()})] for z in [z[k] for k in g["teams"]]]
def r(a, b): return st.correlation(a, b)
S, W = pooled(lambda t: t["allplay"][0]), pooled(lambda t: t["w"])
R = {k: (round(r(pooled(f), S), 2), round(r(pooled(f), W), 2)) for k, f in F.items()}
if __name__ == "__main__":
    print("strength vs actual wins r", round(r(S, W), 2))
    for k, v in sorted(R.items(), key=lambda z: -z[1][0]): print(f"{k:36s} strength {v[0]:+.2f}  wins {v[1]:+.2f}")
    T = [(k, w, t) for k, g in G.items() for w, t in g["teams"].items()]
    lk = [t["luck"] for *_, t in T]; print("luck sd", round(st.pstdev(lk), 2), "range", min(lk), max(lk), "abs>=2:", sum(abs(x) >= 2 for x in lk))
    print("eff mean", round(st.mean(t["eff"] for *_, t in T), 1), "left/wk", round(st.mean(t["left"] / 14 for *_, t in T), 1))
    losses = sum(t["l"] for *_, t in T); print("losses", losses, "winnable w/ perfect lineup", sum(t["optw"] - t["w"] for *_, t in T))
    one = sum(len({s[1] for s in t["cost"]}) for *_, t in T); print("teams' top cost games", one)
    L = [e for *_, t in T for e in t["ledger"]]; print("pickups", len(L), {k: sum(e["tag"] == k for e in L) for k in ("hit", "useful", "filler", "hurt", "never started")})
    for q in ("QB", "RB", "WR", "TE", "K", "DEF"):
        x = [e for e in L if e["pos"] == q]; print("  ", q, len(x), "hit", sum(e["tag"] == "hit" for e in x), "never", sum(e["tag"] == "never started" for e in x))
    print("FAAB spends", sorted([(e["bid"], e["p"], e["starts"], e["val"]) for e in L if e["bid"] >= 20], reverse=True))
    own = defaultdict(list)
    for k, w, t in T:
        for d in t["draft"]: own[d["p"]].append((k, w, t["allplay"][0] / sum(t["allplay"]), t["grade"], d["val"], d["rd"]))
    A = sorted(((round(st.mean(x[2] for x in v), 3), p, round(st.mean(x[5] for x in v), 1), round(st.mean(x[4] for x in v)), [f"{x[1]}:{x[3]}" for x in v]) for p, v in own.items() if len(v) == 4), reverse=True)
    print("BEST to draft"); [print("  ", a) for a in A[:12]]; print("WORST"); [print("  ", a) for a in A[-12:]]
    B = [d["val"] for *_, t in T for d in t["draft"]]
    for a, b in ((1, 1), (2, 2), (3, 3), (4, 6), (7, 9), (10, 15)):
        x = [d for *_, t in T for d in t["draft"] if a <= d["rd"] <= b]; print(f"R{a}-{b} n{len(x)} hit(val>=25) {sum(d['val'] >= 25 for d in x) / len(x):.0%} bust(<=-25) {sum(d['val'] <= -25 for d in x) / len(x):.0%}")
    fq = lambda t: next((d["rd"] for d in t["draft"] if d["pos"] == "QB"), 99)
    for lab, c in (("QB by R3", lambda t: fq(t) <= 3), ("QB R4-6", lambda t: 4 <= fq(t) <= 6), ("QB R7+", lambda t: fq(t) >= 7)):
        x = [t["allplay"][0] / sum(t["allplay"]) for *_, t in T if c(t)]; print(lab, len(x), round(st.mean(x), 3))
    for lab, q in (("RB in R1-3", "RB"), ("WR in R1-3", "WR")):
        for c in range(4):
            x = [t["allplay"][0] / sum(t["allplay"]) for *_, t in T if sum(d["pos"] == q and d["rd"] <= 3 for d in t["draft"]) == c]
            if x: print(lab, c, "n", len(x), round(st.mean(x), 3))
    for lab, c in (("<10 adds", lambda n: n < 10), ("10-24", lambda n: 10 <= n < 25), ("25+", lambda n: n >= 25)):
        x = [(t["allplay"][0] / sum(t["allplay"]), t["w"]) for *_, t in T if c(len(t["ledger"]))]; print(lab, "n", len(x), "allplay", round(st.mean(a for a, _ in x), 3), "wins", round(st.mean(b for _, b in x), 1))
    print("work", sorted([(t["work"], w, k) for k, w, t in T], reverse=True))
    H, U = pooled(lambda t: -t["injlost"]), pooled(lambda t: t["luck"])
    print("injury luck vs schedule luck r", round(r(H, U), 2), "| injury luck vs strength", round(r(H, S), 2), "| vs wins", round(r(H, W), 2), "| schedule luck vs wins", round(r(U, W), 2))
    print("lineup errors vs injury", round(r(pooled(lambda t: len(t["dnp"])), pooled(lambda t: t["injlost"])), 2))
    print("season -> manager grade")
    for k, w, t in sorted(T, key=lambda z: (z[0], z[2]["rank"])): print(f"  {k:8s}{w:16s}{t['grade']:3s}->{t['mgrade']:3s} z {t['z']:+.2f}->{t['mz']:+.2f} injlost {t['injlost']} (vs avg {t['injvs']:+d}, #{t['injrank']}) sched {t['luck']:+.1f} work {t['work']} luckyW {t['luckyw']} unluckyL {t['unluckyl']} mparts {t['mparts']}")
