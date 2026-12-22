"""Generate card art for superlatives_2026.py via the higgsfield CLI. Skips files that already exist.

Run: python3 superlatives_art.py [key ...]     keys are <league>-<winner> or <league>-cover
"""
import os, re, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

OUT = os.path.expanduser("~/data/fantasy-football/superlatives-art")
STYLE = ("Airbrushed 1990s sports trading card illustration, bold confident ink outlines, halftone shading, dramatic stadium "
         "floodlights, rich saturated color, dynamic low camera angle, funny and epic at once. Cartoon animal characters only, no humans. "
         "Generic football gear with blank jerseys and blank helmets. No text, no letters, no numbers, no logos, no border. Scene: ")
ART = {
    "poverty-cover": "a ragtag football team of scruffy alley animals (raccoon, possum, pigeon, one-eyed cat) in patched duct-taped uniforms striking a heroic team pose in front of a crumbling neon-lit stadium at night, one holding a dented tin can like a championship trophy",
    "poverty-xpoes": "an exhausted hamster in football pads sprinting furiously inside a giant hamster wheel, sweat flying, sticky notes and players' helmets whirling around, the wheel going nowhere",
    "poverty-RikShah": "a perfectly calm capybara in a football helmet sipping tea in a lawn chair at midfield while explosions and a chaotic pileup of linemen rage behind",
    "poverty-retraso": "a stoic old tortoise football coach standing in pouring rain with arms folded, serene and dignified, scoreboard sparking behind",
    "poverty-aravind55": "a cheerful golden retriever quarterback strolling to the end zone as tiny ducklings in football helmets politely step aside, sunny rose-petal path",
    "poverty-rohw": "a muscular bull running back buried up to the waist in a mountain of glittering gold footballs, holding a tiny sad participation ribbon, crying",
    "poverty-czmbrunnen": "a huge sloth in football pads asleep in a hammock strung between the goalposts, casually catching a football one-handed without waking up",
    "poverty-soundfaster": "a theatrical peacock football player split down the middle by lighting, one half on fire in triumph, other half frozen in ice in despair, stage curtains and spotlights",
    "poverty-BustdownmySP": "a sly fox magician in shoulder pads on a smoky stage, surrounded by mirrors, pulling a football from a top hat, smoke swirling",
    "poverty-freeokehios": "a middle-aged paunchy rooster in a too-tight old varsity letterman jacket, leaning on a muscle car, gazing wistfully at a dusty trophy case at sunset",
    "poverty-inarush": "a penguin football player perfectly balanced on a tightrope exactly at the center of a stadium, carrying a perfectly level balance scale with a football on each side",
    "poverty-MaxMaeder": "a cool sunglasses-wearing seal on an inflatable pool float drifting toward a tropical sunset, tossing a football playbook over its shoulder into the sea",
    "poverty-sophmoreshitter": "a heartbroken bulldog in a bow tie alone at a candlelit restaurant table, across from an empty chair holding a football helmet with a bandage and crutches, wilted roses",
    "poverty-1some1": "a flashy raccoon in a fur coat and gold chains throwing fistfuls of cash from the top of a pile of money in a football stadium, empty wallet flying",
    "poverty-sanj929": "a mighty ant in a football helmet heroically carrying an entire sleeping football team of large animals on its back up a steep hill",
    "sharp-cover": "a crew of slick animal card sharks (shark in a visor, owl with glasses, fox, wolf) in football pads around a glowing green poker table in the middle of a stadium, floating holographic line charts, a gleaming trophy as the pot",
    "sharp-1some1": "a panicking rabbit football coach holding a huge broken clock, behind him a benched player glowing with golden superhero energy sitting on the bench, lightning",
    "sharp-anusoda": "a proud owl football player in a graduation cap and gown over shoulder pads, holding a gleaming trophy like a diploma, confetti and light beams",
    "sharp-xpoes": "a grinning black cat football player walking under a ladder unharmed as an anvil just misses, showered with four-leaf clovers, horseshoes and gold coins",
    "sharp-aitegin": "a noble lion football player in a tense face-off with a tiny smug mouse in a black cape and helmet, dramatic lightning, both on a foggy field",
    "sharp-GPickensGlazer": "a frustrated bear football coach facepalming in front of a chalkboard covered with crossed-out football play diagrams of circles and arrows, thought bubble of a shining trophy",
    "sharp-TzNamsey": "a phoenix in football pads rising from a pile of ashes and broken helmets, wings of flame spread wide over the field, football under one wing",
    "sharp-StatsstatsstatS": "a scrappy little mouse in a sparkling ball gown and football helmet, sprinting down palace steps holding a football, one glass football cleat left behind, pumpkin carriage and midnight clock without numerals",
    "sharp-retraso": "a luxurious golden throne-like sideline bench where superhero-muscled animal players in glowing armor sit bored, while a confused small goat stands alone on the field",
    "tnt-cover": "a rowdy trading-floor of animal football players (bull, bear, fox, goat) in shoulder pads shouting and swapping helmets and footballs across a bargaining table set on the fifty yard line, an axe embedded in the table, dramatic stadium lights",
    "fde-cover": "a squad of animal software engineers (beaver, octopus, otter, robot dog) in football pads and headsets, in a football stadium whose walls are glowing server racks, charging forward with a rocket-powered football, dramatic hero pose",
    "fde-milanmardia": "a dignified skeleton of a dinosaur in a football helmet sitting on a sideline bench covered in cobwebs and moss, a single golden zero-shaped donut on a velvet pedestal under a spotlight",
    "fde-mdjorup": "a gigantic armored rhino football player with exactly three tiny band-aids, standing unshaken with arms crossed as defenders bounce off, epic sunset",
    "fde-wesleytj": "a wizard raccoon scout in shoulder pads peering into a crystal ball, a glowing diamond football being pulled from a pile of plain rocks",
    "fde-kramericaaa": "a polar bear kicker with icy blue frozen veins glowing, calmly kicking a football through the uprights as time expires, blizzard and breath vapor",
    "fde-xpoes": "a magnificent racehorse football player covered in gold medals tripping spectacularly over a tiny pebble one step before the finish line, trophy just out of reach",
    "fde-rishubkumar": "a meticulous hedgehog in glasses and football pads at a perfectly tidy school desk at midfield, arranging tiny football figurines with tweezers and a ruler, gold star glowing",
    "fde-djphilth": "a groggy bear in pajamas and a football helmet waking up in bed at midfield, alarm clock ringing, five empty jerseys on hangers standing in formation where players should be",
    "fde-nickmhealey": "a dramatic lawyer parrot in shoulder pads pleading passionately in a courtroom to a jury of unimpressed animal referees in striped shirts, pointing at an instant replay monitor",
    "fde-jeffreyzhou": "a turbo-charged snail football player with rocket boosters blasting at full speed toward a train station as the train is already pulling away, flames and dust",
    "fde-dylandpowers": "a commitment-phobic peacock football coach at a revolving door through which dozens of confused animal football players are spinning in and out, motion blur",
    "fde-rohanshah59": "a cheetah football player blasting off the starting line with rocket flames, while his shoes and the wheels of his cart fall off and engine smokes",
    "fde-tajtaj": "a tiny brave chipmunk in a football helmet with a slingshot loaded with a football standing atop a toppled giant armored rhino, triumphant sunbeam",
}


def one(k):
    dst = f"{OUT}/{k}.png"
    if os.path.exists(dst):
        return k, "exists"
    ar = "16:9" if k.endswith("cover") else "4:3"
    for _ in range(4):
        r = subprocess.run(["higgsfield", "generate", "create", "gpt_image_2_6", "--prompt", STYLE + ART[k], "--aspect_ratio", ar,
                            "--wait", "--no-color"], capture_output=True, text=True)
        if "rate_limit" not in r.stdout + r.stderr:
            break
        time.sleep(8)
    m = re.search(r"https://\S+", r.stdout)
    if not m:
        return k, "FAILED " + (r.stderr or r.stdout)[-200:]
    req = urllib.request.Request(m.group(0).rstrip('",'), headers={"User-Agent": "Mozilla/5.0"})
    open(dst, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    return k, "ok"


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    failed = False
    with ThreadPoolExecutor(4) as ex:   # starter plan rejects more than 4 concurrent jobs
        for r in ex.map(one, sys.argv[1:] or ART):
            print(*r, flush=True)
            failed |= r[1].startswith("FAILED")
    sys.exit(failed)
