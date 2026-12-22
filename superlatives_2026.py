"""2026 superlatives pages. Copy is hand-written from superlatives.py output (reg season wk 1-14, playoffs thru wk 15).

Run: python3 superlatives_2026.py <david-share dir>   writes one page per league + manifest entries
"""
import glob, html, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

DATE = "2026-12-22"
# (award, winner, big stat, stat label, why). First entry is the featured card.
PAGES = {
    "poverty-franchises-superlatives": ("Poverty Franchises", 14,
        {"RikShah", "retraso", "czmbrunnen", "soundfaster"}, [
        ("Hardest Worker, Worst Results", "xpoes", "55", "roster moves for 4 wins", "Most moves in the league and 37 different starters. Opened 0-6 anyway. Second-round pick A.J. Brown has 23.8 points."),
        ("Most Likely to Never Panic", "RikShah", "10-4", "best record in the league", "Sixth in scoring, first in the standings. The only team that never lost two in a row."),
        ("No Regrets", "retraso", "0", "losses a better lineup would have fixed", "Lost five times, and even a perfect lineup wouldn't have won any of them. Nobody else can say that."),
        ("Friendliest Schedule", "aravind55", "92.5", "points per game by opponents", "Nobody faced weaker opponents all year. Then soundfaster showed up in round one and won 133.08 to 63.44."),
        ("Scoring Champ, For All the Good It Did", "rohw", "1,686.2", "points, most in the league", "Beat czmbrunnen for the scoring title by 0.7 points. Lost to czmbrunnen in round one by 3.82."),
        ("Best Team, Least Effort", "czmbrunnen", "2", "pickups all season", "Used 11 starters all year and left 256 points on the bench. Still had the best record if everyone played everyone every week."),
        ("Drama Queen", "soundfaster", "38.9 to 173.18", "Week 6 to Week 8", "The league's lowest and highest scores, two weeks apart. Also started Josh Jacobs for zero points six weeks in a row."),
        ("Smoke and Mirrors", "BustdownmySP", "13th", "in scoring, with an 8-6 record", "Second-fewest points in the league and three wins by under 5. The luck ran out at the tiebreaker: missed the playoffs on points."),
        ("Peaked in High School", "freeokehios", "6-2", "start, then 1-5", "Scored 165.16 in Week 1 and never got back there."),
        ("Most Consistent", "inarush", "7-7", "never won or lost three straight", "The steadiest weekly scores in the league. Steadily average."),
        ("Drafted and Dipped", "MaxMaeder", "1", "pickup all season", "It was Konata Mumpfield. He started twice, scored 16 points, and that was the whole waiver strategy."),
        ("Worst First Date", "sophmoreshitter", "24.6", "points from the first-round pick", "Took De'Von Achane 13th overall. Recovered enough to beat rohw by 0.78 in Week 13."),
        ("Last of the Big Spenders", "1some1", "$200", "of a $200 waiver budget", "The only team to spend it all, including $75 on Sean Tucker in Week 14 of a 5-9 season. Also faced the most points in the league."),
        ("Group Project Carry", "sanj929", "27%", "of all points came from one guy", "Jaxon Smith-Njigba put up 337. The rest of the lineup included 29 starts worth zero or less."),
        ], [("Highest score", "173.18", "soundfaster, Week 8"), ("Lowest score", "38.90", "soundfaster, Week 6"), ("Closest game", "0.64", "BustdownmySP over sanj929, Week 5"), ("Biggest blowout", "105.54", "rohw over soundfaster, Week 1")]),
    "sharplabers-superlatives": ("SharpLabers", 8,
        {"anusoda", "xpoes", "TzNamsey", "StatsstatsstatS"}, [
        ("Worst Timing", "1some1", "43.0", "points from DeVonta Smith, on the bench", "Sat him in Week 12 for 43. Started him in Week 14 for zero. Then lost the last-place game to retraso by 0.82."),
        ("Valedictorian", "anusoda", "2,033.1", "points, most in the league", "Would have gone 75-23 playing everyone every week. Found Chuba Hubbard, the RB2, in round nine."),
        ("Luckiest Person Alive", "xpoes", "+3.1", "wins above what the scores earned", "Tied for the best record at 10-4 with 232 fewer points than anusoda. Would be under .500 playing everyone every week."),
        ("Worst Nemesis", "aitegin", "0.18", "point loss to StatsstatsstatS in Week 14", "Drew the same opponent the very next week in the playoffs. Lost again, by 9.86."),
        ("Shoulda, Coulda, Woulda", "GPickensGlazer", "5 of 7", "losses winnable with the right lineup", "Most in the league. Also never rostered George Pickens. retraso had him all year."),
        ("Comeback Kid", "TzNamsey", "1-6", "start, then 5-2", "Grabbed Brock Purdy off the wire for 224 points as a starter, then knocked out GPickensGlazer in round one."),
        ("Cinderella", "StatsstatsstatS", "5-9", "and still playing", "Snuck into the playoffs, beat a team with three more wins, and is in the semis."),
        ("Best Bench", "retraso", "308", "points left on the bench", "Most in the league. Includes 43.5 from George Pickens in Week 10, the biggest benched game in the league. Won that week anyway."),
        ], [("Highest score", "207.42", "xpoes, Week 12"), ("Lowest score", "61.46", "1some1, Week 14"), ("Closest game", "0.18", "StatsstatsstatS over aitegin, Week 14"), ("Biggest blowout", "96.14", "TzNamsey over StatsstatsstatS, Week 13")]),
    "fantasy-deployed-engineering-superlatives": ("Fantasy Deployed Engineering", 12,
        {"mdjorup", "wesleytj", "kramericaaa", "rishubkumar"}, [
        ("Perfect Season", "milanmardia", "0-14", "with zero roster moves", "Dropped the third-highest score of Week 1, 152.72, and lost. It never got better. Closest call: 4.68 points in Week 13."),
        ("Never Really Lost", "mdjorup", "12.56", "points, all three losses combined", "11-3, best record in the league. Two of the three losses were to tajtaj, who won four games."),
        ("Draft Day MVP", "wesleytj", "Round 7", "for Chuba Hubbard, the RB2", "Also Jaxon Smith-Njigba, the WR1, in round one and Brock Purdy, the QB4, in round 12."),
        ("Ice in the Veins", "kramericaaa", "1.74", "point win over djphilth in Week 14", "Also beat rishubkumar by 1.86 in Week 9. Got djphilth again in round one and won by 97."),
        ("Best Team to Win Nothing", "xpoes", "2,031.9", "points, most in the league", "Then saved the worst score of the year, 108.54, for the first round of the playoffs."),
        ("Neatest Homework", "rishubkumar", "93.9%", "of possible lineup points scored", "Best lineup setter in the league. Used it to knock out the top-scoring team by 49."),
        ("Forgot There Was a Game", "djphilth", "5", "starters who didn't play in Week 11", "Scored 57.4. Came back with 183.44 the next week, so the team was fine. The lineup wasn't."),
        ("Most Likely to Say \u201cI Would\u2019ve Won\u201d", "nickmhealey", "6 of 7", "losses winnable with the right lineup", "Third in scoring and missed the playoffs. Then put up 180.1 in the consolation bracket, the best score of Week 15."),
        ("Too Little, Too Late", "jeffreyzhou", "2-7", "start, then five straight wins", "Finished 7-7 and out. Also the only team that never started a zero."),
        ("Commitment Issues", "dylandpowers", "36", "different starters", "And 43 roster moves. The roster was more of a waiting room."),
        ("Hottest Start", "rohanshah59", "4-1", "then six straight losses", "First-round pick De'Von Achane has 24.6 points. Fourth-rounder Lamar Jackson has 80.1."),
        ("Giant Killer", "tajtaj", "2-0", "against first-place mdjorup", "Went 2-10 against everyone else. Made zero roster moves and used 10 starters all season."),
        ], [("Highest score", "217.56", "nickmhealey, Week 5"), ("Lowest score", "28.70", "milanmardia, Week 8"), ("Closest game", "1.74", "kramericaaa over djphilth, Week 14"), ("Biggest blowout", "158.92", "xpoes over milanmardia, Week 10")]),
}

KEYS = {"poverty-franchises-superlatives": "poverty", "sharplabers-superlatives": "sharp", "fantasy-deployed-engineering-superlatives": "fde"}
ART = os.path.expanduser("~/data/fantasy-football/superlatives-art")   # png art from superlatives_art.py, av/ = Sleeper avatars
ASSETS = "superlatives-2026"
BASE = "https://share.djiang.xyz/fantasy-football/"

CSS = """
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font-family:var(--font-sans);font-size:var(--fs-body);line-height:1.5}
.hero{position:relative;min-height:min(78vh,720px);display:flex;align-items:flex-end;overflow:hidden}
.hero img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 30%}
.hero:after{content:"";position:absolute;inset:0;background:linear-gradient(to top,var(--bg) 2%,color-mix(in srgb,var(--bg) 70%,transparent) 28%,transparent 62%)}
.hero div{position:relative;z-index:1;width:100%;max-width:1160px;margin:0 auto;padding:var(--space-6) var(--space-4)}
h1{font-weight:700;font-size:clamp(38px,8vw,88px);line-height:.95;letter-spacing:-.03em;margin:0;text-wrap:balance}
.hero p{margin:var(--space-3) 0 0;font-size:var(--fs-lead)}
main{max-width:1160px;margin:0 auto;padding:var(--space-4) var(--space-4) var(--space-7)}
.awards{display:grid;grid-template-columns:repeat(6,1fr);gap:var(--space-4);perspective:1400px}
.a{grid-column:span 2;background:var(--surface);border:1px solid var(--line-2);border-radius:var(--radius-xl);overflow:hidden;display:flex;flex-direction:column;position:relative;transform:rotateX(var(--rx,0deg)) rotateY(var(--ry,0deg));transition:transform .18s ease-out}
.a.half{grid-column:span 3}
.a.full{grid-column:1/-1;display:grid;grid-template-columns:3fr 2fr}
.art{position:relative;overflow:hidden}
.art img{display:block;width:100%;height:auto;aspect-ratio:4/3;object-fit:cover}
.a.full .art img{height:100%}
.shine{position:absolute;inset:0;pointer-events:none;opacity:var(--on,0);transition:opacity .2s;mix-blend-mode:color-dodge;background:radial-gradient(circle at var(--mx,50%) var(--my,50%),color-mix(in srgb,var(--text) 45%,transparent),transparent 45%),linear-gradient(115deg,transparent 20%,color-mix(in srgb,var(--info) 40%,transparent) 38%,color-mix(in srgb,var(--accent) 45%,transparent) 50%,color-mix(in srgb,var(--bad) 40%,transparent) 62%,transparent 80%)}
.body{padding:0 var(--space-5) var(--space-5);display:flex;flex-direction:column;flex:1}
.a.full .body{justify-content:center;padding:var(--space-5)}
.who{display:flex;align-items:flex-end;gap:var(--space-3);margin-top:-34px;position:relative;z-index:1;font-weight:600;font-size:var(--fs-lead);min-width:0}
.a.full .who{margin-top:0;align-items:center}
.who span.n{overflow-wrap:anywhere;min-width:0}
.av{flex:none;width:68px;height:68px;border-radius:var(--radius-pill);border:4px solid var(--surface);background:var(--surface-3);object-fit:cover;display:grid;place-items:center;font-size:var(--fs-title);color:var(--text)}
.who .ui-pill{margin-bottom:3px;white-space:nowrap}
.a h2{font-weight:700;font-size:25px;line-height:1.1;letter-spacing:-.02em;margin:var(--space-3) 0 0;text-wrap:balance}
.a.full h2{font-size:clamp(28px,4vw,44px)}
.big{font-size:38px;font-weight:700;line-height:1.05;margin-top:var(--space-4);letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.a.full .big{font-size:clamp(56px,8vw,88px);color:var(--accent)}
.lab{color:var(--text-2);font-size:var(--fs-small);margin-top:var(--space-1)}
.why{margin:var(--space-3) 0 0;color:var(--text-2)}
h3{font-weight:700;font-size:32px;letter-spacing:-.02em;margin:var(--space-7) 0 var(--space-3)}
dl{margin:0;display:grid;grid-template-columns:repeat(4,1fr);gap:var(--space-4)}
dl div{border-top:2px solid var(--line-2);padding-top:var(--space-3);display:flex;flex-direction:column}
dt{color:var(--text-2)}dd{margin:0;color:var(--text-2)}dd.v{color:var(--text);font-weight:700;font-size:34px;line-height:1.2;font-variant-numeric:tabular-nums}
.foot{color:var(--muted);font-size:var(--fs-small);margin-top:var(--space-6);max-width:68ch}
@media(max-width:900px){.a,.a.half{grid-column:span 3}.awards .a.last{grid-column:1/-1}dl{grid-template-columns:1fr 1fr}}
@media(max-width:640px){.hero{min-height:62vh}.awards{display:flex;flex-direction:column}.a.full{display:flex}.a.full .art img{height:auto}.a.full .body{padding:0 var(--space-5) var(--space-5)}.a.full .who{margin-top:-34px;align-items:flex-end}}
@media(prefers-reduced-motion:reduce){.a{transform:none;transition:none}}
"""

JS = """
if(matchMedia('(hover:hover) and (prefers-reduced-motion:no-preference)').matches)document.querySelectorAll('.a').forEach(c=>{
c.onpointermove=e=>{const r=c.getBoundingClientRect(),x=(e.clientX-r.left)/r.width,y=(e.clientY-r.top)/r.height,k=c.classList.contains('full')?4:9;
c.style.cssText=`--ry:${(x-.5)*k}deg;--rx:${(.5-y)*k}deg;--mx:${x*100}%;--my:${y*100}%;--on:.55`};
c.onpointerleave=()=>{c.style.cssText=''}})
"""


def spans(n):
    """Card classes: one full-width card, then rows of 3, ending in rows of 2 where needed so there are no gaps."""
    rest = n - 1
    halves = {0: 0, 1: 4, 2: 2}[rest % 3]
    return ["full"] + [""] * (rest - halves) + ["half"] * halves


def tabs(slug, here):
    """Switch between a league's two pages, so one link covers both. `slug` ends in -superlatives."""
    pages = {"Report cards": slug.replace("-superlatives", "-report-cards"), "Superlatives": slug}
    return '<nav style="display:flex;gap:var(--space-3);margin-top:var(--space-4)">' + "".join(
        f'<a class="ui-btn{" ui-btn--primary" if t == here else ""}" href="{DATE}-{u}.html"{" aria-current=page" if t == here else ""}>{t}</a>' for t, u in pages.items()) + "</nav>"


def render(slug, league, alive, awards, records):
    e, key = html.escape, KEYS[slug]
    names = [a[1] for a in awards]
    assert len(set(names)) == len(names) and alive <= set(names), league
    cards = ""
    for i, ((t, w, b, l, y), c) in enumerate(zip(awards, spans(len(awards)))):
        assert os.path.exists(f"{ART}/{key}-{w}.png"), w
        av = (f'<img class="av" src="{ASSETS}/av/{key}-{w}.webp" alt="">' if os.path.exists(f"{ART}/av/{key}-{w}.webp")
              else f'<span class="av" aria-hidden="true">{e(w[0].upper())}</span>')
        last = " last" if i == len(awards) - 1 and len(awards) % 2 == 0 else ""
        cards += (f'<article class="a {c}{last}"><div class="art"><img src="{ASSETS}/{key}-{w}.webp" alt="" width="1000" height="750"'
                  f'{" loading=lazy" if i > 2 else ""}><div class="shine"></div></div><div class="body"><div class="who">{av}<span class="n">{e(w)}</span>'
                  + ('<span class="ui-pill ui-pill--ok">still alive</span>' if w in alive else "")
                  + f'</div><h2>{e(t)}</h2><div class="big">{e(b)}</div><div class="lab">{e(l)}</div><p class="why">{e(y)}</p></div></article>')
    recs = "".join(f'<div><dt>{e(k)}</dt><dd class="v">{e(v)}</dd><dd>{e(x)}</dd></div>' for k, v, x in records)
    title = f"{league} Superlatives 2026"
    desc = f"{len(awards)} teams, {len(awards)} awards. Everyone gets one, deserved or not."
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{desc}">
<meta property="og:image" content="{BASE}{ASSETS}/{key}-cover.jpg"><meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/ui/ui.css"><style>{CSS}</style></head><body>
<header class="hero"><img src="{ASSETS}/{key}-cover.jpg" alt=""><div><h1>{e(title)}</h1><p>{desc}</p>{tabs(slug, "Superlatives")}</div></header>
<main><section class="awards">{cards}</section>
<h3>League records</h3><dl>{recs}</dl>
<p class="foot">Season stats and records cover Weeks 1 to 14. Playoff notes go through Week 15. Player totals are full PPR points this season. Data and avatars from Sleeper. Card art is AI-generated.</p>
</main><script>{JS}</script></body></html>"""


def build_assets(dst):
    os.makedirs(dst + "/av", exist_ok=True)
    jobs = []
    for f in glob.glob(ART + "/*.png"):
        n = os.path.basename(f)[:-4]
        size, ext = ("1344x", "jpg") if n.endswith("cover") else ("1000x", "webp")
        jobs.append(["magick", f, "-resize", size, "-quality", "82", f"{dst}/{n}.{ext}"])
    for f in glob.glob(ART + "/av/*.webp"):
        shutil.copy(f, dst + "/av/")
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda j: subprocess.run(j, check=True), jobs))


if __name__ == "__main__":
    share = os.path.abspath(sys.argv[1])
    sys.path.insert(0, share)
    from app import manifest
    build_assets(f"{share}/fantasy-football/{ASSETS}")
    d = manifest.load()
    for slug, (league, n, alive, awards, records) in PAGES.items():
        assert len(awards) == n, league
        rel = f"fantasy-football/{DATE}-{slug}.html"
        with open(os.path.join(share, rel), "w") as f:
            f.write(render(slug, league, alive, awards, records))
        manifest.upsert_page(d, {"file": rel, "project": "fantasy-football", "date": DATE, "title": f"{league} Superlatives 2026",
                                 "tag": "report", "visibility": "unlisted", "bare": True, "password": None, "redirect_from": []})
        print("https://share.djiang.xyz/" + rel)
    manifest.save(d)
