"""The pages waiting for the next app release (new features, Android and iPhone together).

Until then, RELEASED is False and render.py publishes them hidden:
  - a copy of a live page, with the release's changes, at /next/<same address>
  - a brand new page at the address it will keep
Each has the new menu and is noindex. Nothing on the live site links to them; /sean/ lists them.

On release day:
  1. Fill in APP_STORE, VERSION and RELEASE_DATE, and check COUNTS against the app that ships.
  2. Add the pictures still missing to SHOTS, or delete their figures, and take those in RETAKE again.
  3. Run render.py. For each "has changed since" note, bring that change into the copy, then set
     the copy's date and hash (the note prints the new hash).
  4. Set RELEASED = True, run render.py and delete the next/ folder. Every copy is now the live
     page, the new pages are public, and the whole site has the new menu.
"""
import hashlib
import html
import re
from pathlib import Path

RELEASED = False

APP_STORE = ""      # the App Store address of the iPhone app
VERSION = ""        # "v1.4.0"
RELEASE_DATE = ""   # "March 1, 2027", for the legal pages' "Last updated" lines

# Every number the pages quote from the app, in one place. {{BULLETS}} and so on in _next/.
COUNTS = {
    "BULLETS": "1,479",
    "FA_LOADS": "2,637", "FA_MAKERS": "33", "FA_CARTRIDGES": "130",
    "FA_CENTERFIRE_CARTRIDGES": "129", "FA_CENTERFIRE": "2,612", "FA_RIMFIRE": "25",
    "FA_CURRENT": "2,431", "FA_UNAVAILABLE": "193", "FA_DISCONTINUED": "13",
    # Data points per shot: today's 63 and 119, plus the batch of ammo. Mover shots add more.
    "DP_BASE": "64", "DP_THREE_METERS": "120",
}

# Pictures from the User Guide's screens folder, by screen number: what each one shows.
# The file is assets/img/nx-<number>.webp. {{SHOT|number|what it is}} in _next/ shows it, or an
# empty frame while it isn't listed here.
SHOTS = {
    "WC-2": "See the Wind in Wind Corridor: the line of fire to a 1,024-yard target over an aerial photo, with wind, hold, shot height and speed at three meters, max ordinate 8.4 ft at 569 yd, time-of-flight ticks, and a clearance table over ground and treetops.",
    "KW-4": "Kentucky Windage Challenge, round 1 of 5: 12 seconds left to call, NET WIND hidden, a call of 4 mph from the right typed in, and a Send it button.",
    "KW-5": "The reveal: a call of 4.0 mph beside a NET WIND of 4.6 mph, 0.6 mph under-called, a hit 4.3 inches left of center on a 2 MOA target at 1,024 yards.",
    "KW-6": "How you did: an average miss of 0.8 mph, 4 of 5 hits, a bar for each call against NET WIND, and your tendencies.",
    "LIB-1": "Libraries: Bullet Library with 1,479 bullets, Factory Ammo Library with 2,637 loads and 130 cartridges, and the Shared Matches Library.",
    "LIB-3": "The Berger 6mm 120 grain LRHT: diameter, weight, BC, length and twist, with Berger's twist advice beside the rifle's own twist.",
    "LIB-5": "The Hornady 6mm Creedmoor 80 grain ELD-VT: published velocity 3,300 fps, 24 inch test barrel, bullet weight and BC, with a link to the bullet and a Use in a new load button.",
    "LOG-4": "Shot call settings: the Listen for shot calls switch, voice and speech speed, what it listens for, and where the audio goes.",
    "M-5": "Open questions for a match: two to ask, grouped by stage, each with Fill in and Answer, and Copy list and Share list at the top.",
    "M-6": "Stage 1, Pillars: 90 seconds, 10 points, 9 steps and 2 positions, with points shown on each step and position, and a check that they add up.",
    "M-8": "Preview callouts for stage 1, with Play all at the top and a play button for each step.",
    "M-9": "Dope cards: a preview of the stage 1 card with targets, sizes, distances and elevation, then choices for which stages, how many copies and which load.",
    "M-10": "Choosing a dope card's columns and their order: step, position, target, size, distance, elevation, wind and two blank columns.",
    "M-11": "The dope card for a nine-step stage called Pillars: each step's position, target, size in inches, distance in yards and elevation in mils, with two blank columns for wind.",
    "MOV-1": "Mover view at 1,024 yards: elevation 7.90 mil up, windage 2.07 mil right made of 2.22 lead and 0.16 wind, for a target moving right at 3 mph.",
    "MOV-3": "The speed timer: two timings of a target crossing 10 mils, averaging 1.39 mil per second, with a button to use it.",
    "MOV-5": "Mover view with a suggested timing of 0.17 seconds under Tracking timing, one tap to use.",
    "MOV-6": "Mover coach, Tracking, done right: the scope view with the lead held and a hit.",
    "P-8": "Pick a cartridge: 130 cartridges and 2,637 loads, a search box, and the cartridge that fits the rifle's bullet diameter at the top.",
    "P-9": "Hornady's six 6mm Creedmoor loads, each with its line, part number, bullet weight, velocity, test barrel and BC.",
    "P-11": "A load with its factory ammo filled in: Berger 6mm GT 109 grain Long Range Hybrid Target, published at 2,820 fps, with the bullet and velocity filled from it.",
    "RR-1": "Reloading details for a 6GT load: powder and charge, bullet and seating, primer, brass and sizing, then its batches.",
    "RR-4": "One batch: date loaded, 33 rounds, the brass and its prep, the bullets and their lot, and spaces for powder and primer lots.",
    "RR-6": "Print or export: Load sheet, Box label or Spreadsheet, with a preview of the load sheet and Print, Share and Save PDF buttons.",
    "RR-8": "A lot of Lapua 6GT brass: its history of loads and prep, and cases fired 9 times.",
}
# Shown for now, but take again before release. The release switch waits for these too.
RETAKE = {
    "WC-2": "Sean is sending a better picture to replace it",
    "M-8": "the callouts are test wording",
    "P-8": "taken on a 357 Legend rifle, not the 6GT the other pictures use",
    "RR-1": "the seating line says 1.994 in into the lands",
    "RR-6": "the load sheet says 1.994 in into the lands",
}

# Kentucky Windage pictures from a real group game, and the file each one comes from. Save it as
# assets/img/nx-<number>.webp and add its description to SHOTS.
GAME_SHOTS = {
    "KW-P3": "player-3-make-the-call-ready-to-send",
    "KW-P4": "player-4-call-locked-in-received",
    "KW-H1": "host-1-round-calling-pause-button",
    "KW-H3": "host-3-playback-review",
}

# Copies of live pages: live output -> (date copied, hash of the live source when copied).
# The copy is _next/<name of the live source>.
COPIES = {
    "index.html": ("January 2, 2027", "80504f1fcc87"),
    "features/index.html": ("January 2, 2027", "228c0406557a"),
    "sagitta/index.html": ("January 2, 2027", "4ba4d3dc9810"),
    "wind-corridor/index.html": ("January 1, 2027", "b81b76fdb30e"),
    "sensors/index.html": ("January 1, 2027", "eecc9d4ef9a8"),
    "chrono/index.html": ("January 1, 2027", "1ec347cd2180"),
    "bullet-library/index.html": ("January 2, 2027", "9e0e60e40df8"),
    "auto-logging/index.html": ("January 1, 2027", "3adaf9c9943b"),
    "matches/index.html": ("January 2, 2027", "6928af3943e3"),
    "moving-target/index.html": ("January 1, 2027", "effc0cf606ab"),
    "live-wind/index.html": ("January 1, 2027", "c3370daea614"),
    "load-development/index.html": ("January 1, 2027", "8368ad9de8fd"),
    "Ballistic-Data-Capture/index.html": ("January 1, 2027", "5bd26901cb57"),
    "choosing-a-solver/index.html": ("January 1, 2027", "9a6038e3f361"),
    "comparison/index.html": ("January 1, 2027", "9f0a7d7bab6b"),
    "contact/index.html": ("January 1, 2027", "37d04c1e923c"),
    "feature-request/index.html": ("January 1, 2027", "0c369a94af05"),
    "privacy/index.html": ("January 1, 2027", "1042bef1234b"),
    "terms/index.html": ("January 1, 2027", "241c4465b06f"),
    "delete-data/index.html": ("January 1, 2027", "f505539026ac"),
    "app-update-history/index.html": ("January 2, 2027", "336a8183fdd4"),
    "m/index.html": ("January 1, 2027", "80d2d37eaa05"),
}

# The title and description change on these. Everything else keeps the live page's.
TITLES = {
    "index.html": (
        "Bullseye Ballistics Calculator",
        "A ballistics calculator for Android and iPhone that learns your rifle. Sagitta Ballistics "
        "AI that explains why you missed, live wind and weather from your Bluetooth sensors, "
        "spoken holds in your headset, moving targets, matches you can share, factory ammo and "
        "bullet libraries, load development, Hunt Mode and an external HUD."),
    "features/index.html": (
        "Features · Bullseye Ballistics",
        "Every feature, screen by screen: Sagitta Ballistics AI, the solution card, live sensors, "
        "the solver, factory ammo, reloading records, the shot log, groups, matches and match "
        "sharing, dope cards, moving targets, spoken calls, load development, Hunting Zero and "
        "Hunt Mode."),
    "bullet-library/index.html": (
        "Bullet Library · Bullseye Ballistics",
        "{{BULLETS}} match and hunting bullets inside the Bullseye Ballistics app. Search by "
        "caliber, maker or weight, tap your bullet, and its BC, weight and length land in your load."),
    "load-development/index.html": (
        "Load Development · Bullseye Ballistics",
        "Charge ladders, single-shot ladders and seating depth tests in Bullseye Ballistics: "
        "velocity readings and the actual groups you shot kept with every test, charts to compare "
        "them, and velocity checks that follow your barrel's wear."),
    "matches/index.html": (
        "Matches · Bullseye Ballistics",
        "Upload a match book as a PDF, a Word file or a photo, and Sagitta sets up the match in "
        "Bullseye Ballistics: every stage, position, target, distance and size. Then share it, "
        "print dope cards and step through every target at the line."),
    "moving-target/index.html": (
        "Moving Targets · Bullseye Ballistics",
        "Mover mode works out the lead for a moving target with your own rifle and load and adds "
        "it to your wind hold. Mover coach shows how the lead works and what each mistake does."),
    "Ballistic-Data-Capture/index.html": (
        "100+ data points per shot · Bullseye Ballistics",
        "Every shot in the Bullseye Ballistics shot log carries {{DP_BASE}} data points, and over "
        "100 with the Wind Corridor: the call, the predicted solution, the conditions and where "
        "each came from, the equipment, and the measured velocity. Why that depth of record "
        "matters for finding the cause of a miss."),
}

# Pages that don't exist on the live site yet: (output, source, title, description).
NEW = [
    ("libraries/index.html", "_next/libraries.html",
     "Libraries · Bullseye Ballistics",
     "Browse every bullet and factory load in Bullseye Ballistics, put one on your rifle in a new "
     "load, and find matches other shooters have shared."),
    ("factory-ammo-library/index.html", "_next/factory-ammo-library.html",
     "Factory Ammo Library · Bullseye Ballistics",
     "Pick the exact factory load you shoot and Bullseye Ballistics fills in the bullet, BC and "
     "muzzle velocity: {{FA_LOADS}} loads from {{FA_MAKERS}} makers across {{FA_CARTRIDGES}} cartridges."),
    ("reloading-records/index.html", "_next/reloading-records.html",
     "Reloading Records · Bullseye Ballistics",
     "Keep your recipe, brass, batches, lots and gear with each load in Bullseye Ballistics, see "
     "how each batch shot, and print load sheets and box labels."),
    ("spoken-calls/index.html", "_next/spoken-calls.html",
     "Spoken Calls · Bullseye Ballistics",
     "Bullseye Ballistics reads your elevation and wind hold into your Bluetooth headset and "
     "answers when you ask, even with the screen off."),
    ("match-sharing/index.html", "_next/match-sharing.html",
     "Match Sharing · Bullseye Ballistics",
     "Share a match and get one: the Bullseye Shared Library, links, QR codes, and Broadcast "
     "match over Bluetooth to phones nearby, which works offline."),
    ("dope-cards/index.html", "_next/dope-cards.html",
     "Dope Cards · Bullseye Ballistics",
     "Print wrist cards with your holds for every step of a match stage, worked out for your "
     "active load, or open a card full screen."),
    ("kentucky-windage/index.html", "_next/kentucky-windage.html",
     "Kentucky Windage Challenge · Bullseye Ballistics",
     "A wind-calling game scored against real wind meters downrange. Practice alone, or host a "
     "challenge for a group over Bluetooth with no cell service."),
]

NAV = {
    "FEATURES": "features/", "SAGITTA": "sagitta/", "SENSORS": "sensors/", "LOADDEV": "load-development/",
    "WIND": "wind-corridor/", "EXTERNAL": "external-display/",
    "HUNTING": "hunting/", "MATCHES": "matches/", "MOVINGTARGET": "moving-target/", "LIVEWIND": "live-wind/",
    "TRUING": "truing/", "HOOD": "under-the-hood/", "HITPROB": "hit-probability/", "COMPARISON": "comparison/",
    "SOLVER": "choosing-a-solver/", "OPEN": "open-ecosystem/", "GET": "get-the-app/",
    "CHRONO": "chrono/", "ADAPTIVEMV": "adaptive-mv/", "AUTOLOG": "auto-logging/",
    "DATACAPTURE": "Ballistic-Data-Capture/", "BULLETLIB": "bullet-library/",
    "LIBRARIES": "libraries/", "FACTORYAMMO": "factory-ammo-library/", "RELOADING": "reloading-records/",
    "SPOKEN": "spoken-calls/", "MATCHSHARE": "match-sharing/", "DOPECARDS": "dope-cards/",
    "KENTUCKY": "kentucky-windage/",
}
NAV_GROUPS = {
    "FEATURES": ["FEATURES", "SAGITTA", "SENSORS", "WIND", "EXTERNAL", "CHRONO", "ADAPTIVEMV", "SPOKEN",
                 "LIBRARIES", "BULLETLIB", "FACTORYAMMO", "RELOADING", "AUTOLOG"],
    "FIELD": ["HUNTING", "MATCHES", "MATCHSHARE", "DOPECARDS", "MOVINGTARGET", "LIVEWIND", "KENTUCKY"],
    "HOOD": ["TRUING", "HOOD", "HITPROB", "LOADDEV", "DATACAPTURE"],
    "COMPARE": ["SOLVER", "OPEN", "COMPARISON"],
}
READING_ORDER = [
    ("", "Home", ""),
    ("features/", "All features", "Everything the app does"),
    ("sagitta/", "Sagitta Ballistics AI", "The ballistics AI at the core"),
    ("wind-corridor/", "Wind Corridor", "See the wind downrange"),
    ("external-display/", "External display", "Your solution on the rifle"),
    ("sensors/", "Supported Devices", "Live velocity, wind and weather"),
    ("chrono/", "Chrono Live Feed", "Every shot's velocity, live"),
    ("adaptive-mv/", "Adaptive MV", "Solve with your current velocity"),
    ("spoken-calls/", "Spoken Calls", "Your holds, read into your headset"),
    ("libraries/", "Libraries", "Bullets, factory ammo and shared matches"),
    ("bullet-library/", "Bullet Library", "{{BULLETS}} bullets, ready to pick"),
    ("factory-ammo-library/", "Factory Ammo Library", "Pick the exact load on the box"),
    ("reloading-records/", "Reloading Records", "Recipe, brass, batches and gear"),
    ("auto-logging/", "Auto Logging", "Every shot logged the moment it's fired"),
    ("hunting/", "Hunting", "Hunting Zero and Hunt Mode"),
    ("matches/", "Matches", "From match book to first shot"),
    ("match-sharing/", "Match Sharing", "One shooter builds it, everyone has it"),
    ("dope-cards/", "Dope Cards", "Wrist cards with your own holds"),
    ("moving-target/", "Moving Targets", "The lead, worked out for your rifle"),
    ("live-wind/", "Live Wind", "Your wind meter, live in the solver"),
    ("kentucky-windage/", "Kentucky Windage Challenge", "Call the wind, then see how close you were"),
    ("under-the-hood/", "Solver Technical Detail", "How wind and elevation become a hold"),
    ("truing/", "Truing the Solver", "Match the solver to your rifle"),
    ("hit-probability/", "Hit Probability", "How your odds of a hit are worked out"),
    ("load-development/", "Load Development", "Better Records. Better Loads."),
    ("Ballistic-Data-Capture/", "100+ data points per shot", "What every logged shot records"),
    ("choosing-a-solver/", "Choosing a Solver", "Six questions to ask of any solver"),
    ("open-ecosystem/", "Open vs. Closed", "Who a closed ecosystem really serves"),
    ("comparison/", "Side by side", "Every feature, next to other apps"),
    ("get-the-app/", "Get the app", "On Android and iPhone"),
]

_live_source = {}   # live output -> live source, filled by pages()


def _folder(output: str) -> str:
    return "" if output == "index.html" else output.removesuffix("index.html")


def _copy_source(output: str) -> str:
    return "_next/" + Path(_live_source[output]).name


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]


def _changed(here: Path, output: str) -> bool:
    return _hash(here / _live_source[output]) != COPIES[output][1]


def pages(live: list) -> list:
    """Every page to build: the live ones, then the hidden ones (or, once RELEASED, one set)."""
    _live_source.update({output: source for output, source, *_ in live})
    new = [(output, source, "../", fill(title), fill(desc)) for output, source, title, desc in NEW]
    if RELEASED:
        out = []
        for output, source, root, title, desc in live:
            if output in COPIES:
                source = _copy_source(output)
                title, desc = TITLES.get(output, (title, desc))
            out.append((output, source, root, fill(title), fill(desc)))
        return out + new
    copies = []
    for output, source, root, title, desc in live:
        if output in COPIES:
            title, desc = TITLES.get(output, (title, desc))
            copies.append(("next/" + output, _copy_source(output), root + "../", fill(title), fill(desc)))
    return live + copies + new


def fill(text: str) -> str:
    for key, value in COUNTS.items():
        text = text.replace("{{" + key + "}}", value)
    text = text.replace("{{APP_STORE}}", APP_STORE or "#app-store-link-to-come")
    text = text.replace("{{VERSION}}", VERSION or "Version to come")
    text = text.replace("{{RELEASE_DATE}}", RELEASE_DATE or "release date to come")
    return re.sub(r"\{\{SHOT\|([^|}]+)\|([^}]+)\}\}", _shot, text)


def _webp_size(f: Path) -> tuple:
    """Width and height from a plain (VP8) webp's header."""
    b = f.read_bytes()[:30]
    assert b[12:16] == b"VP8 ", f"{f.name} is not a plain webp"
    return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF


def _shot(m: re.Match) -> str:
    """A picture by its number in the User Guide's screen list, or an empty frame if it isn't taken yet."""
    if m.group(1) in SHOTS:
        name = f"assets/img/nx-{m.group(1).lower()}.webp"
        width, height = _webp_size(Path(__file__).parent / name)
        return (f'<img src="{{{{ROOT}}}}{name}" width="{width}" height="{height}" loading="lazy" decoding="async" '
                f'alt="{html.escape(SHOTS[m.group(1)])}">')
    what = html.escape(m.group(2))
    source = GAME_SHOTS.get(m.group(1)) or f"User Guide screen {m.group(1)}"
    return (f'<div class="nx-shot" role="img" aria-label="Picture to come: {what}"><span class="label">Picture to come</span>'
            f"<b>{what}</b><span>{source}</span></div>")


def link_to_copies(page: str) -> str:
    """Inside the hidden pages, a link to a page that has a copy goes to the copy."""
    for output in COPIES:
        folder = _folder(output)
        page = re.sub(r'href="\{\{ROOT\}\}' + re.escape(folder) + r'(?=["#])', 'href="{{ROOT}}next/' + folder, page)
    return page


def banner(output: str) -> str:
    live = output.removeprefix("next/")
    if live in COPIES and output != live:
        what = f"Replaces {'the home page' if live == 'index.html' else '/' + _folder(live)}. Copied {COPIES[live][0]}."
    else:
        what = "New page."
    return f'<p class="nx-banner">Hidden until the app release. {what} <a href="{{{{ROOT}}}}sean/">All hidden pages</a></p>\n'


def waiting_list(here: Path) -> str:
    if RELEASED:
        return ""
    names = {folder: title for folder, title, _ in READING_ORDER}
    names.update({"contact/": "Contact us", "feature-request/": "Request a feature", "privacy/": "Privacy policy",
                  "terms/": "Terms of Use", "delete-data/": "Delete data", "m/": "Shared match link page",
                  "app-update-history/": "App Update History"})
    rows = []
    for output, (date, _) in COPIES.items():
        folder = _folder(output)
        state = "Yes" if _changed(here, output) else "No"
        rows.append(f'<tr><td style="padding-right:20px"><a href="{{{{ROOT}}}}next/{folder}">{names[folder]}</a></td>'
                    f'<td style="padding-right:20px"><a href="{{{{ROOT}}}}{folder}">/{folder}</a></td><td style="padding-right:20px;white-space:nowrap">{date}</td><td>{state}</td></tr>')
    new = "\n".join(f'      <li><a href="{{{{ROOT}}}}{_folder(o)}">{names[_folder(o)]}</a></li>' for o, *_ in NEW)
    return f"""<h2>Waiting for the app release: new pages</h2>
    <ul>
{new}
    </ul>
    <h2>Waiting for the app release: updated copies of live pages</h2>
    <div style="overflow-x:auto"><table style="text-align:left;border-spacing:0 6px;min-width:560px">
      <thead><tr><th scope="col" style="padding-right:20px">Updated copy</th><th scope="col" style="padding-right:20px">Replaces</th><th scope="col" style="padding-right:20px">Copied</th><th scope="col" style="padding-right:20px">Live page changed since?</th></tr></thead>
      <tbody>
      {chr(10).join(rows)}
      </tbody>
    </table></div>"""


def notes(here: Path) -> list:
    return [f"{_live_source[o]} has changed since its copy {_copy_source(o)} was taken. "
            f"Once the copy has the change, set its hash to {_hash(here / _live_source[o])}."
            for o in COPIES if _changed(here, o)]


def unfinished(here: Path) -> list:
    out = [f"{name} is empty in next_release.py" for name, value in
           (("APP_STORE", APP_STORE), ("VERSION", VERSION), ("RELEASE_DATE", RELEASE_DATE)) if not value]
    for f in sorted((here / "_next").iterdir()):
        for m in re.finditer(r"\{\{SHOT\|([^|}]+)\|([^}]+)\}\}", f.read_text()):
            if m.group(1) not in SHOTS:
                out.append(f"{f.name} still needs picture {m.group(1)}: {m.group(2)}")
            elif m.group(1) in RETAKE:
                out.append(f"{f.name} needs picture {m.group(1)} taken again: {RETAKE[m.group(1)]}")
    return out
