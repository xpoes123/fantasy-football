"""2026 season report cards, one page per league. Data: gradebook.py. Prose: verdicts_2026.py. Assets: superlatives art dir.

Run: python3 gradebook.py && python3 report_cards_2026.py <david-share dir>
"""
import html, json, os, statistics as st, subprocess, sys
from gradebook import POS
from superlatives_2026 import ART, ASSETS, BASE, build_assets
from verdicts_2026 import V
from whatwins import G, R

DATE = "2026-12-22"
SLUG = {"poverty": "poverty-franchises", "sharp": "sharplabers", "fde": "fantasy-deployed-engineering", "tnt": "touchdowns-and-transactions"}
PART = {"strength": "Team strength", "draft": "Draft", "lineup": "Lineups", "record": "Record", "pickups": "Pickups"}
e = lambda x: html.escape(str(x))

CSS = """
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);font-family:var(--font-sans);font-size:var(--fs-body);line-height:1.55}
.hero{position:relative;min-height:min(64vh,600px);display:flex;align-items:flex-end;overflow:hidden}
.hero img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 25%}
.hero:after{content:"";position:absolute;inset:0;background:linear-gradient(to top,var(--bg) 2%,color-mix(in srgb,var(--bg) 72%,transparent) 32%,transparent 68%)}
.hero div{position:relative;z-index:1;width:100%;max-width:1000px;margin:0 auto;padding:var(--space-6) var(--space-4)}
h1{font-weight:700;font-size:clamp(36px,7vw,72px);line-height:.98;letter-spacing:-.03em;margin:0;text-wrap:balance}
.hero p{margin:var(--space-3) 0 0;font-size:var(--fs-lead);max-width:60ch}
main{max-width:1000px;margin:0 auto;padding:var(--space-4) var(--space-4) var(--space-7)}
h2{font-weight:700;font-size:32px;line-height:1.1;letter-spacing:-.02em;margin:var(--space-7) 0 var(--space-3);text-wrap:balance}
h4{font-weight:600;font-size:var(--fs-body);margin:var(--space-5) 0 var(--space-2)}
p{margin:0 0 var(--space-3);max-width:68ch}a{color:var(--text);text-underline-offset:3px}
.t2{color:var(--text-2)}.sm{font-size:var(--fs-small);color:var(--text-2)}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:14px}
th{font-weight:500;font-size:var(--fs-small);color:var(--text-2);text-align:left;padding:6px 10px 6px 0;white-space:nowrap;border-bottom:1px solid var(--line-2);vertical-align:bottom}
td{padding:7px 10px 7px 0;border-bottom:1px solid var(--line);vertical-align:top;white-space:nowrap}
.n{text-align:right;white-space:nowrap}.g{font-weight:700;white-space:nowrap}.rank td{white-space:nowrap}
.rank .g1{font-size:20px}.rank tr:hover td{background:var(--surface)}
.rank a{font-weight:600}
.team{margin-top:var(--space-7);border-top:2px solid var(--line-2);padding-top:var(--space-5);scroll-margin-top:var(--space-3)}
.top{display:grid;grid-template-columns:1fr auto;gap:var(--space-5);align-items:start}
.rank td{vertical-align:middle}
.id{display:flex;gap:var(--space-3);align-items:center;font-weight:600;font-size:var(--fs-lead);overflow-wrap:anywhere}
.av{flex:none;width:52px;height:52px;border-radius:var(--radius-pill);background:var(--surface-3);object-fit:cover;display:grid;place-items:center;font-size:var(--fs-title)}
.id small{display:block;font-weight:400;font-size:var(--fs-small);color:var(--text-2)}
.top h2{margin:var(--space-3) 0 0}
.grades{display:flex;gap:var(--space-5);text-align:left}
.grades b{display:block;font-size:64px;line-height:1;letter-spacing:-.04em}.grades div+div b{color:var(--text-2)}
.grades span{font-size:var(--fs-small);color:var(--text-2)}
.lead{font-size:var(--fs-lead);margin:var(--space-4) 0}
.parts{display:grid;grid-template-columns:repeat(5,1fr);border-block:1px solid var(--line);margin:var(--space-4) 0}
.parts div{padding:var(--space-3) 0}.parts b{display:block;font-size:24px;line-height:1.2}.parts span{font-size:var(--fs-small);color:var(--text-2)}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:var(--space-5)}.three h4{margin-top:0}.three p{color:var(--text-2);margin:0}
.two{display:grid;grid-template-columns:3fr 2fr;gap:var(--space-6);margin-top:var(--space-4)}
svg{display:block;width:100%;max-width:600px;height:auto;overflow:visible}svg text{font-family:var(--font-sans);fill:var(--text-2)}
details{border-bottom:1px solid var(--line)}summary{cursor:pointer;padding:var(--space-3) 0;font-weight:600;min-height:var(--touch)}
details>div{padding-bottom:var(--space-4)}
.facts{list-style:none;margin:0;padding:0}.facts li{padding:7px 0;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;gap:var(--space-4)}
.facts span{color:var(--text-2)}.facts b{font-weight:600;text-align:right}
.find{margin:0;padding-left:1.2em;max-width:72ch}.find li{margin-bottom:var(--space-3)}
@media(max-width:760px){.two,.three{grid-template-columns:1fr;gap:var(--space-4)}.top{grid-template-columns:1fr;gap:var(--space-4)}.parts{grid-template-columns:repeat(3,1fr)}h2{font-size:27px}.grades b{font-size:56px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""


def weeks_svg(t):
    """My score per week as bars, opponent's score as a line marker, result letter underneath."""
    W, H, top = 560, 170, max(max(g["me"], g["th"]) for g in t["log"])
    step = W / len(t["log"]); y = lambda v: 140 - 128 * v / top; o = ""
    for i, g in enumerate(t["log"]):
        x = i * step + 4; w = step - 8
        o += (f'<g><title>Week {g["w"]}: {g["me"]:.1f} to {g["th"]:.1f} vs {e(g["opp"])}</title><rect x="{i * step:.1f}" y="0" width="{step:.1f}" height="{H}" fill="transparent"/>'
              f'<path d="M{x:.1f} 140V{y(g["me"]) + 4:.1f}q0-4 4-4h{w - 8:.1f}q4 0 4 4V140z" fill="var({"--ok" if g["won"] else "--line-2"})"/>'
              f'<line x1="{x - 2:.1f}" x2="{x + w + 2:.1f}" y1="{y(g["th"]):.1f}" y2="{y(g["th"]):.1f}" stroke="var(--text)" stroke-width="2"/>'
              f'<text x="{x + w / 2:.1f}" y="154" text-anchor="middle" font-size="11">{"W" if g["won"] else "L"}</text>'
              f'<text x="{x + w / 2:.1f}" y="168" text-anchor="middle" font-size="10">{g["w"]}</text></g>')
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Weekly scores, full table below">{o}</svg>'


def pos_svg(t, avg, n):
    m = 26; o = ""
    for i, q in enumerate(POS):
        d = t["pos"][q] - avg[q]; w = min(abs(d), m) / m * 100; y = i * 28
        x = 150 if d >= 0 else 150 - w
        o += (f'<g><title>{q}: {t["pos"][q]} a game, league average {avg[q]}</title><rect x="0" y="{y}" width="330" height="28" fill="transparent"/><text x="0" y="{y + 18}" font-size="13">{q}</text>'
              f'<rect x="{x:.1f}" y="{y + 7}" width="{max(w, 1):.1f}" height="14" rx="3" fill="var({"--ok" if d >= 0 else "--bad"})"/>'
              f'<text x="330" y="{y + 18}" font-size="13" text-anchor="end">{d:+.1f}  (#{t["posrank"][q]})</text></g>')
    return f'<svg style="max-width:400px" viewBox="0 0 330 170" role="img" aria-label="Points per game by position against league average"><line x1="150" x2="150" y1="0" y2="168" stroke="var(--line-2)"/>{o}</svg>'


def corr_svg():
    keep = ["Draft value, all rounds", "Starts by players who didn't play", "Lineup efficiency", "RB scoring", "QB scoring", "WR scoring", "Pickup value",
            "TE scoring", "DEF scoring", "Number of pickups", "Week-to-week steadiness", "K scoring"]
    lab = {"Starts by players who didn't play": "Not starting inactive players", "Draft value, all rounds": "Draft value"}
    o = ""
    for i, k in enumerate(sorted(keep, key=lambda k: -R[k][0])):
        r = R[k][0]; y = i * 28; w = abs(r) * 210; x = 225 if r >= 0 else 225 - w
        o += (f'<text x="0" y="{y + 18}" font-size="14">{e(lab.get(k, k))}</text><rect x="{x:.1f}" y="{y + 6}" width="{max(w, 1):.1f}" height="16" rx="3" fill="var(--info)"/>'
              f'<text x="{225 + max(r, 0) * 210 + 8:.1f}" y="{y + 18}" font-size="14">{r:+.2f}</text>')
    return f'<svg style="max-width:560px" viewBox="0 0 440 {28 * len(keep)}" role="img" aria-label="Correlation of each factor with team strength">{o}</svg>'


def table(head, rows, right=()):
    c = lambda i: ' class="n"' if i in right else ""
    return ('<div class="scroll"><table><tr>' + "".join(f"<th{c(i)}>{h}</th>" for i, h in enumerate(head)) + "</tr>"
            + "".join("<tr>" + "".join(f"<td{c(i)}>{x}</td>" for i, x in enumerate(r)) + "</tr>" for r in rows) + "</table></div>")


def avatar(k, w):
    return (f'<img class="av" src="{ASSETS}/av/{k}-{e(w)}.webp" alt="" loading="lazy">' if os.path.exists(f"{ART}/av/{k}-{w}.webp")
            else f'<span class="av" aria-hidden="true">{e(w[0].upper())}</span>')


def luck_line(t):
    s = t["luck"]; i = t["injvs"]
    a = f"{abs(s):.1f} wins {'gained' if s > 0 else 'lost'}"
    b = f"{abs(i)} points {'more' if i > 0 else 'less'} than average"
    return a, b


def team(k, w, t, g):
    head, verdict, good, bad, nxt = V[k][w]
    sched, inj = luck_line(t); alt = t["sched"]; hi, lo = max(alt.values()), min(alt.values()); n = g["n"]
    beat = sorted(t["draft"], key=lambda d: -d["val"]); hit = sum(x["tag"] == "hit" for x in t["ledger"])
    facts = [("Against everyone, every week", f"{t['allplay'][0]}-{t['allplay'][1]}"), ("Schedule luck", sched), ("Value lost to missed games", inj),
             ("Record on other teams' schedules", f"{lo} to {hi} wins"), ("Wins with a bottom-half score", t["luckyw"]), ("Losses with a top-half score", t["unluckyl"]),
             ("Points left on the bench", f"{t['left']} ({t['left'] / g['last']:.0f} a week)"), ("Record with perfect lineups", f"{t['optw']}-{g['last'] - t['optw']}"),
             ("Starts by players who didn't play", len(t["dnp"])), ("Best pick", f"{e(beat[0]['p'])}, round {beat[0]['rd']}"), ("Worst pick", f"{e(beat[-1]['p'])}, round {beat[-1]['rd']}"),
             ("Pickups that hit", f"{hit} of {len(t['ledger'])}")]
    log = table(["Wk", "Opponent", "Result", "Score", "Rank", "Perfect", "Best starter", "Worst starter", "What happened"],
                [[x["w"], e(x["opp"]), "Win" if x["won"] else "Loss", f"{x['me']:.2f} to {x['th']:.2f}", f"{x['rk']} of {n}", f"{x['opt']:.0f}", f"{e(x['best'][1])} {x['best'][0]:.1f}",
                  f"{e(x['dud'][1])} {x['dud'][0]:.1f}", x["note"]] for x in t["log"]], (3, 4, 5))
    if t["wk15"][1]:
        a, o, b = t["wk15"]; log += f'<p class="sm" style="margin-top:12px">Week 15, not graded: {"beat" if a > b else "lost to"} {e(o)}, {a:.2f} to {b:.2f}.</p>'
    led = table(["Wk", "Player", "Pos", "Cost", "Weeks kept", "Starts", "Points", "Over a fill-in", "Verdict"],
                [[x["w"], e(x["p"]), x["pos"], f"${x['bid']}" if x["bid"] else "Free", x["held"], x["starts"], f"{x['pts']:.1f}" if x["starts"] else "", f"{x['val']:+.1f}" if x["starts"] else "",
                  {"hit": "Hit", "useful": "Useful", "filler": "Filler", "hurt": "Hurt you", "never started": "Never started"}[x["tag"]]] for x in t["ledger"]], (3, 4, 5, 6, 7)) if t["ledger"] else "<p>No pickups in the regular season.</p>"
    dr = table(["Rd", "Pick", "Player", "Finished", "Points", "Missed", "Vs slot", "Injuries removed"],
               [[d["rd"], d["no"], e(d["p"]), f"{d['pos']}{d['rank']}", f"{d['pts']:.0f}", d["out"] or "", f"{d['val']:+d}", f"{d['adj']:+d}"] for d in t["draft"]], (1, 4, 5, 6, 7))
    gone = [d for d in t["drops"] if d[0] >= 40]
    dp = table(["Cut in", "Player", "Points after that", "Started for"], [[f"Week {d[2]}", e(d[1]), f"{d[0]:.0f}", ", ".join(f"{e(a)} ({b:.0f})" for a, b in d[3].items()) or "Nobody here"] for d in gone], (2,)) if gone else "<p>Nobody you cut went on to matter.</p>"
    sw = table(["Wk", "Benched", "Started", "Points lost", ""], [[s[1], f"{e(s[2])} {s[3]:.1f}", f"{e(s[4])} {s[5]:.1f}", f"{s[0]:.1f}", "Cost the game" if s[6] else ""] for s in {tuple(x) for x in t["cost"] + t["swaps"]} and sorted({tuple(x) for x in t["cost"] + t["swaps"]}, key=lambda s: (not s[6], -s[0], *map(str, s)))], (3,))
    tr = "".join(f"<p>Week {a}: " + "; ".join(f"{e(q)} got {e(', '.join(p))}" for q, p in b.items()) + ".</p>" for a, b in t["trades"])
    return f"""<section class="team" id="{e(w)}"><div class="top"><div><div class="id">{avatar(k, w)}<div>{e(w)}<small>{t['w']}-{t['l']}, {t['pf']:,.1f} points, seed {t['seed']}</small></div></div><h2>{e(head)}</h2></div>
<div class="grades"><div><b>{t['grade']}</b><span>Season</span></div><div><b>{t['mgrade']}</b><span>Manager</span></div></div></div>
<p class="lead">{e(verdict)}</p>
<div class="parts">{"".join(f"<div><b>{t['parts'][p]}</b><span>{l}</span></div>" for p, l in PART.items())}</div>
<div class="three"><div><h4>What worked</h4><p>{e(good)}</p></div><div><h4>What didn't</h4><p>{e(bad)}</p></div><div><h4>Next year</h4><p>{e(nxt)}</p></div></div>
<div class="two"><div><h4>Every week</h4>{weeks_svg(t)}<h4>Points per game against the league average</h4>{pos_svg(t, g['avg'], n)}</div>
<div><h4>The numbers</h4><ul class="facts">{"".join(f"<li><span>{a}</span><b>{b}</b></li>" for a, b in facts)}</ul></div></div>
<h4>Everything else</h4>
<details><summary>Every matchup</summary><div>{log}</div></details>
<details><summary>Every pickup ({len(t['ledger'])})</summary><div>{led}</div></details>
<details><summary>Every draft pick</summary><div>{dr}</div></details>
<details><summary>Lineup calls that hurt most</summary><div>{sw}</div></details>
<details><summary>Players cut too early{" and trades" if tr else ""}</summary><div>{dp}{tr}</div></details>
<p class="sm" style="margin-top:12px"><a href="#rankings">Back to the rankings</a></p></section>"""


def page(k):
    g = G[k]; T = sorted(g["teams"].items(), key=lambda z: z[1]["rank"]); n = g["n"]
    title = f"{g['name'].replace('🪓', '').strip()} Report Cards 2026"
    desc = f"A season grade for all {n} teams, with every week, matchup, draft pick and pickup."
    rank = "".join(f'<tr><td class="n">{t["rank"]}</td><td><a href="#{e(w)}">{e(w)}</a></td><td class="g g1">{t["grade"]}</td><td class="g">{t["mgrade"]}</td><td>{t["w"]}-{t["l"]}</td><td>{t["allplay"][0]}-{t["allplay"][1]}</td>'
                   + "".join(f"<td>{t['parts'][p]}</td>" for p in PART) + f'<td class="n">{t["luck"]:+.1f}</td><td class="n">{t["injvs"]:+d}</td></tr>' for w, t in T)
    up, down = max(T, key=lambda z: z[1]["mz"] - z[1]["z"]), min(T, key=lambda z: z[1]["mz"] - z[1]["z"])
    weeks = ""
    for i in range(g["last"]):
        L = [(w, t["log"][i]) for w, t in T]; wins = sorted(((x["me"] - x["th"], w, x) for w, x in L if x["won"]))
        hi, lo = max(L, key=lambda z: z[1]["me"]), min(L, key=lambda z: z[1]["me"])
        weeks += (f"<details><summary>Week {i + 1}: {e(hi[0])} led with {hi[1]['me']:.1f}</summary><div><p class='sm'>Lowest: {e(lo[0])}, {lo[1]['me']:.1f}. Closest: {e(wins[0][1])} over {e(wins[0][2]['opp'])} by {wins[0][0]:.2f}. Biggest win: {e(wins[-1][1])} by {wins[-1][0]:.1f}.</p>"
                  + table(["Winner", "", "Loser", "", "Margin", "Loser with a perfect lineup"], [[e(w), f"{x['me']:.2f}", e(x["opp"]), f"{x['th']:.2f}", f"{m:.2f}",
                          ("Wins, " if g["teams"][x["opp"]]["log"][i]["opt"] > x["me"] else "Still loses, ") + f"{g['teams'][x['opp']]['log'][i]['opt']:.0f}"] for m, w, x in wins], (1, 3, 4)) + "</div></details>")
    pk = sorted(((x["val"], w, x) for w, t in T for x in t["ledger"]), key=lambda z: -z[0])
    best = table(["Player", "Team", "Wk", "Cost", "Starts", "Points", "Over a fill-in"], [[e(x["p"]), e(w), x["w"], f"${x['bid']}" if x["bid"] else "Free", x["starts"], f"{x['pts']:.0f}", f"{v:+.0f}"] for v, w, x in pk[:10]], (2, 3, 4, 5, 6))
    cut = sorted(((max(d[3].values(), default=0), w, d) for w, t in T for d in t["drops"]), key=lambda z: -z[0])[:8]
    cuts = table(["Player", "Cut by", "Wk", "Then started for", "Points"], [[e(d[1]), e(w), d[2], e(max(d[3], key=d[3].get)), f"{v:.0f}"] for v, w, d in cut if v], (2, 4))
    al = [x for w, t in T for x in t["ledger"]]; loss = sum(t["l"] for _, t in T); fix = sum(t["optw"] - t["w"] for _, t in T)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{desc}">
<meta property="og:image" content="{BASE}{ASSETS}/{k}-cover.jpg"><meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/ui/ui.css"><style>{CSS}</style></head><body>
<header class="hero"><img src="{ASSETS}/{k}-cover.jpg" alt=""><div><h1>{e(title)}</h1><p>{desc}</p></div></header><main>
<h2 id="rankings">Final grades</h2>
<p>There are two grades. <b>Season</b> is what happened. <b>Manager</b> takes out injury and schedule luck and grades what you controlled. In this league the split helped {e(up[0])} most ({up[1]['grade']} to {up[1]['mgrade']}) and hurt {e(down[0])} most ({down[1]['grade']} to {down[1]['mgrade']}).</p>
<div class="scroll"><table class="rank"><tr><th></th><th>Team</th><th>Season</th><th>Manager</th><th>Record</th><th>Vs everyone</th>{"".join(f"<th>{l}</th>" for l in PART.values())}<th class="n">Schedule<br>luck (wins)</th><th class="n">Injury cost<br>(vs average)</th></tr>{rank}</table></div>
<details style="margin-top:16px"><summary>How the grades work</summary><div><p>Everything is graded on a curve inside this league, so an average team gets a B-. Only Weeks 1 to {g['last']} count.</p>
<p><b>Season grade:</b> team strength 35% (your record if you played every team every week), draft 25% (what each pick scored compared with what that slot usually returns), lineups 15% (points scored out of the best possible, with a penalty for starting players who didn't play), actual record 15%, pickups 10% (points your adds scored as starters, above a typical fill-in).</p>
<p><b>Manager grade:</b> team strength 40%, draft 30%, lineups 18%, pickups 12%. Record is dropped, because the schedule is luck. Missed games are credited at that player's own pace, mixed with what the draft slot normally gives. Leaving an inactive player in your lineup still counts against you.</p>
<p><b>Limits:</b> the data shows that a player missed a game, not why, so a benching or suspension counts the same as an injury. "Perfect lineup" uses hindsight, and nobody hits 100%.</p></div></details>

<h2>What makes a good season</h2>
<p>We ran the same numbers on 46 teams across four leagues this year. The chart shows how closely each thing tracked with team strength. Zero means no relationship, and anything under about 0.3 could be chance.</p>
{corr_svg()}
<h4>What the 46 teams showed</h4><ul class="find">
<li><b>The draft matters most, but not only the early rounds.</b> Picks in rounds 1 to 3 tracked with strength at {R['Rounds 1-3 value'][0]:.2f}, and round 7 and later at {R['Rounds 7+ value'][0]:.2f}. All four teams that took Chuba Hubbard, between rounds 6 and 9, finished with an A- or better.</li>
<li><b>Showing up is nearly as important.</b> Not starting inactive players ({R["Starts by players who didn't play"][0]:.2f}) and lineup efficiency ({R['Lineup efficiency'][0]:.2f}) came next. Of 322 losses, 95 were winnable with a perfect lineup.</li>
<li><b>More pickups didn't help. Better ones did.</b> Teams with fewer than 10 pickups won 6.0 games on average, 10 to 24 won 7.9, and 25 or more won 7.0. Only 79 of 763 pickups really hit, and 215 never started.</li>
<li><b>Big waiver bids were a trap.</b> The five bids of $50 or more bought four total starts, and none beat a free fill-in.</li>
<li><b>Steady scoring is overrated.</b> Consistent teams were no better than streaky ones ({R['Week-to-week steadiness'][0]:+.2f}).</li>
<li><b>Schedule luck is big. Injury luck is separate.</b> The schedule moved 8 of 46 teams by two wins or more. Value lost to injuries had no link to schedule luck (0.04) and little to wins (0.07). Early picks missing games did hurt team strength ({R["Early picks' missed games"][0]:.2f}).</li></ul>
<h4>What other research says</h4><ul class="find">
<li>In Yahoo's 2023 public leagues, teams with an A+ draft grade won <a href="https://aol.com/sports/fantasy-football-sorry-draft-grades-202229753.html">52.9% of games and F drafts won 43.2%</a>. Those grades came before the season, which likely explains why the gap is smaller than ours. We graded picks on what they actually scored.</li>
<li>A <a href="https://www.r-bloggers.com/2023/12/measuring-manager-performance-in-fantasy-football/amp/">six-season study of one league</a> found schedule luck can swing a 14-game record by about 3 wins, and that managers leave about 20 points a week on the bench. Our 46 teams left 14.</li>
<li><a href="https://www.footballguys.com/article/2026-dynasty-in-theory-week14-no-one-is-good-at-setting-lineups">Footballguys looked at leagues of its own staff</a> and found 41 of 42 had quarterbacks and defenses who scored more on the bench than in the lineup. Start/sit is hard for everyone, so the easy win is avoiding zeros.</li></ul>
<p class="sm">Correlation isn't cause, and one season of 46 teams is a small sample. Draft value and team strength also overlap, since both count the same points.</p>

<h2>Around the league</h2><h4>Best pickups</h4>{best}
<h4>Cut too early</h4>{cuts}
<p class="sm" style="margin-top:12px">This league made {len(al)} pickups. {sum(x['tag'] == 'hit' for x in al)} hit and {sum(x['tag'] == 'never started' for x in al)} never started. A perfect lineup would have flipped {fix} of {loss} losses.</p>
<h4>Every matchup, week by week</h4>{weeks}

<h2>Team reports</h2><p class="t2">In the weekly charts, bars are your score and the line is your opponent's. Green is a win and gray is a loss.</p>
{"".join(team(k, w, t, g) for w, t in T)}
<p class="sm" style="margin-top:48px">Data and avatars from Sleeper. Cover art is AI-generated.</p></main></body></html>"""


def hub():
    """One link for everything: a card per league pointing at its report cards and superlatives."""
    cards = ""
    for k, s in SLUG.items():
        T = sorted(G[k]["teams"].items(), key=lambda z: z[1]["rank"]); u = f"{DATE}-{s}"
        sup = f'<a href="{u}-superlatives.html">Superlatives</a>' if k != "tnt" else ""
        cards += (f'<section><a href="{u}-report-cards.html"><img src="{ASSETS}/{k}-cover.jpg" alt=""></a><h2>{e(G[k]["name"].replace("🪓", "").strip())}</h2>'
                  f'<p class="t2">{len(T)} teams. Top of the class: {e(T[0][0])}, {T[0][1]["grade"]}.</p><p class="go"><a href="{u}-report-cards.html">Report cards</a>{sup}</p></section>')
    title, desc = "Fantasy Football 2026 Report Cards", "Season grades for all 46 teams in four leagues. Pick yours."
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:image" content="{BASE}{ASSETS}/poverty-cover.jpg"><meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/ui/ui.css"><style>{CSS}
main{{padding-top:var(--space-7)}}.hub{{display:grid;grid-template-columns:1fr 1fr;gap:var(--space-6);margin-top:var(--space-6)}}
.hub img{{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;object-position:50% 25%;border-radius:var(--radius)}}.hub h2{{font-size:26px;margin:var(--space-3) 0 var(--space-1)}}.hub p{{margin:0}}
.go{{display:flex;gap:var(--space-5);font-weight:600}}.go a{{padding:var(--space-3) 0}}@media(max-width:760px){{.hub{{grid-template-columns:1fr}}}}</style></head>
<body><main><h1>{title}</h1><p class="lead">{desc}</p><div class="hub">{cards}</div></main></body></html>"""


if __name__ == "__main__":
    share = os.path.abspath(sys.argv[1]); sys.path.insert(0, share)
    from app import manifest
    # the findings are quoted as text above, so fail loudly if the data moved under them
    own = [t["grade"] for g in G.values() for t in g["teams"].values() if any(d["p"] == "Chuba Hubbard" for d in t["draft"])]
    assert len(own) == 4 and set(own) <= {"A+", "A", "A-"}, own
    AT = [t for g in G.values() for t in g["teams"].values()]; AL = [x for t in AT for x in t["ledger"]]
    assert (len(AT), len(AL), sum(x["tag"] == "hit" for x in AL), sum(x["tag"] == "never started" for x in AL)) == (46, 763, 79, 215)
    assert (sum(t["l"] for t in AT), sum(t["optw"] - t["w"] for t in AT), sum(abs(t["luck"]) >= 2 for t in AT)) == (322, 95, 8)
    big = [x for x in AL if x["bid"] >= 50]; assert len(big) == 5 and sum(x["starts"] for x in big) == 4 and all(x["val"] <= 0 for x in big)
    build_assets(f"{share}/fantasy-football/{ASSETS}")
    d = manifest.load()
    for k, s in SLUG.items():
        rel = f"fantasy-football/{DATE}-{s}-report-cards.html"
        open(os.path.join(share, rel), "w").write(page(k))
        manifest.upsert_page(d, {"file": rel, "project": "fantasy-football", "date": DATE, "title": f"{G[k]['name']} Report Cards 2026", "tag": "grades",
                                 "visibility": "unlisted", "bare": True, "password": None, "redirect_from": []})
        print("https://share.djiang.xyz/" + rel)
    rel = f"fantasy-football/{DATE}-report-cards.html"
    open(os.path.join(share, rel), "w").write(hub())
    manifest.upsert_page(d, {"file": rel, "project": "fantasy-football", "date": DATE, "title": "Fantasy Football 2026 Report Cards", "tag": "grades",
                             "visibility": "unlisted", "bare": True, "password": None, "redirect_from": []})
    print("https://share.djiang.xyz/" + rel)
    manifest.save(d)
