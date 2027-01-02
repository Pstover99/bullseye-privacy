#!/usr/bin/env python3
"""Build every page of the site from _layout.html.

    python3 render.py           # write the pages
    python3 render.py --check   # exit 1 if any page is stale (what CI runs)

Every .html page here is generated, never hand-edited. One layout carries the header, footer
and <head> for all of them, so a page cannot drift out of step with the others; the bodies live
in _pages/, and the privacy policy's body is rendered from PRIVACY_POLICY.md, a copy of
docs/PRIVACY_POLICY.md in the app repo. Editing the HTML directly is how the published policy
once still described an app with no accounts, months after accounts shipped.

The markdown is deliberately plain: headings, paragraphs, and bullets whose continuation
lines are indented two spaces. A bullet may hold several paragraphs, separated by a blank
line and indented the same way.

Underscored files and folders are not published: GitHub Pages' Jekyll build skips them.

Pages waiting for the next app release live in _next/ and are set up in next_release.py. Until
that release they are published hidden (noindex, linked only from /sean/ and each other).
"""
import hashlib
import html
import re
import sys
from pathlib import Path

import next_release as nxt

HERE = Path(__file__).parent
LAYOUT = HERE / "_layout.html"
MARKDOWN = HERE / "PRIVACY_POLICY.md"
SITE = "https://bullseyeballisticscalculator.com/"

# (output, body source, root prefix, title, description). The root prefix is how a page reaches
# the site root with a relative link, so the pages also work under a project URL. 404.html is
# served at whatever path was missed, so only an absolute root works for it.
PAGES = [
    ("index.html", "_pages/home.html", "",
     "Bullseye Ballistics Calculator",
     "A ballistics calculator for Android that learns your rifle. Sagitta Ballistics AI that "
     "explains why you missed, live wind and weather from your Bluetooth sensors, hit "
     "probability, a gun number for every load, a shot log that trues the load, groups from a "
     "photo, matches, load development, Hunting Zero, Hunt Mode and an external HUD."),
    ("features/index.html", "_pages/features.html", "../",
     "Features · Bullseye Ballistics",
     "Every feature, screen by screen: Sagitta Ballistics AI, the solution card, live sensors, "
     "Live Wind, the solver, rifles and loads, the shot log, groups, matches, voice calls, the "
     "external HUD, the stability calculator, backup, the gun number, barrel care, load "
     "development, Hunting Zero and Hunt Mode."),
    ("comparison/index.html", "_pages/comparison.html", "../",
     "Comparison · Bullseye Ballistics",
     "Compare Bullseye Ballistics to other popular solver apps, feature by feature: firing "
     "solutions, sensors, the External Display, shot logging and analysis, truing, groups, "
     "matches, load development, barrel care and Sagitta AI."),
    ("choosing-a-solver/index.html", "_pages/choosing-a-solver.html", "../",
     "Choosing a Solver · Bullseye Ballistics",
     "Most ballistic solvers give an accurate hold. Six questions to ask before you pick one: who "
     "makes it, what else it does, what gear it ties you to, and whether it works offline."),
    ("open-ecosystem/index.html", "_pages/open-ecosystem.html", "../",
     "Open vs. Closed Ecosystems · Bullseye Ballistics",
     "What open and closed ecosystems mean for shooting gear, why the quality-control case for a "
     "closed one falls short, how open ones improve faster, and who a closed one really serves."),
    ("external-display/index.html", "_pages/external-display.html", "../",
     "Bullseye Ballistics External Display",
     "The optional Bullseye Ballistics External Display mounts to your rifle or scope and shows "
     "your elevation and windage holds during the trigger press, with built-in level and angle "
     "sensors. Try it in the simulator."),
    ("wind-corridor/index.html", "_pages/wind-corridor.html", "../",
     "Wind Corridor · Bullseye Ballistics",
     "Pair Bullseye Ballistics with Calypso LoRa wind meters downrange and see the wind between "
     "you and the target, live. Learn what it looks like in the mirage, leaves, trees and grass."),
    ("hunting/index.html", "_pages/hunting.html", "../",
     "Hunting · Bullseye Ballistics",
     "Hunting Zero works out exactly how high to sight in for your load, the animal's vital "
     "zone, your group size and the conditions where you hunt. Hunt Mode then tells you to hold "
     "center or gives the exact hold, and checks every shot is ethical."),
    ("Ballistic-Data-Capture/index.html", "_pages/ballistic-data-capture.html", "../",
     "100+ data points per shot · Bullseye Ballistics",
     "Every shot in the Bullseye Ballistics shot log carries 63 data points, and over 100 with the "
     "Wind Corridor: the call, the predicted solution, the conditions and where each came from, "
     "the equipment, and the measured velocity. Why that depth of record matters for finding the "
     "cause of a miss."),
    ("adaptive-mv/index.html", "_pages/adaptive-mv.html", "../",
     "Adaptive MV · Bullseye Ballistics",
     "With a chronograph connected, Bullseye Ballistics compares each reading to your load's MV. "
     "After ten readings it solves with the velocity your rifle is currently shooting, and keeps "
     "adjusting as the day goes on."),
    ("auto-logging/index.html", "_pages/auto-logging.html", "../",
     "Auto Logging · Bullseye Ballistics",
     "With a chronograph and meters connected, Bullseye Ballistics logs every shot the moment "
     "it's fired: its measured velocity, the wind and weather at that instant, what the solver "
     "dialed, the rifle, load and barrel round count, and your call."),
    ("chrono/index.html", "_pages/chrono.html", "../",
     "Chronograph integration · Bullseye Ballistics",
     "Pair your Doppler chronograph with Bullseye Ballistics. Live strings, one-tap velocity "
     "checks, imports from the chrono's memory and your shot log, auto-logged shots, and "
     "Adaptive MV."),
    ("load-development/index.html", "_pages/load-development.html", "../",
     "Load Development · Bullseye Ballistics",
     "Charge ladders and seating depth tests in Bullseye Ballistics: velocity readings and the "
     "actual groups you shot kept with every rung, a chart to compare them, one tap to turn a "
     "rung into a load, and velocity checks that follow your barrel's wear."),
    ("matches/index.html", "_pages/matches.html", "../",
     "Matches · Bullseye Ballistics",
     "Upload a match book or photograph a stage card, and Sagitta sets up the match in Bullseye "
     "Ballistics: every stage, position, target, distance and size, with the Match Director's "
     "notes. Then step through every target at the line."),
    ("live-wind/index.html", "_pages/live-wind.html", "../",
     "Live Wind · Bullseye Ballistics",
     "Live Wind streams your Calypso wind meter into the Bullseye Ballistics solver: a wind "
     "clock, a 2-minute speed bar and a hold for every condition, updated in real time."),
    ("under-the-hood/index.html", "_pages/under-the-hood.html", "../",
     "Under the Hood · Bullseye Ballistics",
     "How Bullseye Ballistics turns live wind into a hold: smoothing matched to your target "
     "distance, wind direction averaged as a vector, a full flight simulation in 1 ms steps, and "
     "air density that changes as an angled shot climbs or drops."),
    ("truing/index.html", "_pages/truing.html", "../",
     "Truing · Bullseye Ballistics",
     "Truing in Bullseye Ballistics: enter what you dialed to hit at two distances, and it "
     "corrects your velocity and drag together so every other distance matches too. With a "
     "before-and-after example, and how adaptive wind smoothing keeps your hold steady in gusts."),
    ("hit-probability/index.html", "_pages/hit-probability.html", "../",
     "Hit Probability · Bullseye Ballistics",
     "How Bullseye Ballistics works out your Hit Probability: today's conditions, the errors it "
     "plans for in wind, range, BC and muzzle velocity, and your own accuracy from measured "
     "groups, called shots or an estimate."),
    ("sagitta/index.html", "_pages/sagitta.html", "../",
     "Sagitta Ballistics AI · Bullseye Ballistics",
     "Sagitta Ballistics AI connects what the solver predicted, what the environment did, what "
     "you called and what actually happened, then explains why you missed and how to fix it."),
    ("sensors/index.html", "_pages/sensors.html", "../",
     "Supported Devices · Bullseye Ballistics",
     "Bluetooth wind and weather sensors that work with Bullseye Ballistics: Calypso and "
     "WeatherFlow Tempest, several at once."),
    ("get-the-app/index.html", "_pages/get-the-app.html", "../",
     "Get the app · Bullseye Ballistics",
     "Bullseye Ballistics is available now on Google Play for Android, and coming soon to the "
     "App Store for iPhone."),
    ("app-update-history/index.html", "_pages/app-update-history.html", "../",
     "App Update History · Bullseye Ballistics",
     "What changed in each Bullseye Ballistics release, newest first."),
    ("bullet-library/index.html", "_pages/bullet-library.html", "../",
     "Bullet Library · Bullseye Ballistics",
     "More than 700 match and hunting bullets inside the Bullseye Ballistics app. Search by "
     "caliber, maker or weight, tap your bullet, and its BC, weight and length land in your load."),
    ("contact/index.html", "_pages/contact.html", "../",
     "Contact us · Bullseye Ballistics",
     "Contact Bullseye Ballistics for questions or support. Send a message, email or call. "
     "Support is provided by Core Bridge, LLC., the company behind the app."),
    ("feature-request/index.html", "_pages/feature-request.html", "../",
     "Request a feature · Bullseye Ballistics",
     "Tell us what you want Bullseye Ballistics to do next. Feature requests help us prioritize "
     "our development roadmap."),
    ("privacy/index.html", "PRIVACY_POLICY.md", "../",
     "Privacy policy · Bullseye Ballistics",
     "What Bullseye Ballistics accesses on your phone, what an optional backup contains, and how "
     "to delete it."),
    ("terms/index.html", "_pages/terms.html", "../",
     "Terms of Use · Bullseye Ballistics",
     "The terms for using Bullseye Ballistics, Sagitta AI, the External Display and this website, "
     "including firearm and reloading safety, ballistic estimates and subscriptions."),
    ("delete-account/index.html", "_pages/delete-account.html", "../",
     "Delete your account · Bullseye Ballistics",
     "How to delete your Bullseye Ballistics account and everything backed up to it."),
    ("delete-data/index.html", "_pages/delete-data.html", "../",
     "Delete data · Bullseye Ballistics",
     "How to delete data from Bullseye Ballistics without deleting your account."),
    ("calypso-reel-b3a43b/index.html", "_pages/calypso-reel-b3a43b.html", "../",
     "Calypso · Bullseye Ballistics",
     "Calypso video."),
    ("athlon-rangecraft-chrono-4706a1/index.html", "_pages/athlon-rangecraft-chrono-4706a1.html", "../",
     "Athlon Rangecraft Chrono · Bullseye Ballistics",
     "Athlon Rangecraft Chrono video."),
    ("moving-target/index.html", "_pages/moving-target.html", "../",
     "Moving Target Coach · Bullseye Ballistics",
     "See how the lead on a moving target works: an interactive coach with a scope view and a "
     "view from above, for Ambush and Tracking, and the mistakes that cause misses."),
    ("m/index.html", "_pages/m.html", "../",
     "Shared match · Bullseye Ballistics",
     "A match was shared with you. It opens in the Bullseye Ballistics app."),
    ("mdev/index.html", "_pages/mdev.html", "../",
     "Test match link · Bullseye Ballistics",
     "This link opens in Bullseye Dev, the test version of Bullseye Ballistics."),
    ("sean/index.html", "_pages/sean.html", "../",
     "Unlisted pages · Bullseye Ballistics",
     "Unlisted pages."),
    ("404.html", "_pages/404.html", "/",
     "Page not found · Bullseye Ballistics",
     "There is no page at this address."),
]

# The header's links, by the {{CURRENT_...}} key in _layout.html, and the folder each opens.
NAV = {
    "FEATURES": "features/", "SAGITTA": "sagitta/", "SENSORS": "sensors/", "LOADDEV": "load-development/",
    "WIND": "wind-corridor/", "EXTERNAL": "external-display/",
    "HUNTING": "hunting/", "MATCHES": "matches/", "MOVINGTARGET": "moving-target/", "LIVEWIND": "live-wind/",
    "TRUING": "truing/", "HOOD": "under-the-hood/", "HITPROB": "hit-probability/", "COMPARISON": "comparison/",
    "SOLVER": "choosing-a-solver/", "OPEN": "open-ecosystem/", "GET": "get-the-app/",
    "CHRONO": "chrono/", "ADAPTIVEMV": "adaptive-mv/", "AUTOLOG": "auto-logging/",
    "DATACAPTURE": "Ballistic-Data-Capture/", "BULLETLIB": "bullet-library/",
}
# The dropdowns, by the {{GROUP_...}} key: the group of the page you're on is marked too.
NAV_GROUPS = {
    "FEATURES": ["FEATURES", "SAGITTA", "SENSORS", "WIND", "EXTERNAL", "CHRONO", "ADAPTIVEMV", "BULLETLIB", "AUTOLOG"],
    "FIELD": ["HUNTING", "MATCHES", "MOVINGTARGET", "LIVEWIND"],
    "HOOD": ["TRUING", "HOOD", "HITPROB", "LOADDEV", "DATACAPTURE"],
    "COMPARE": ["SOLVER", "OPEN", "COMPARISON"],
}

# The pages in the order the header lists them, left to right and top to bottom, after the home
# page. Each one ends with a button to the next, titled as in the header.
READING_ORDER = [
    ("", "Home", ""),
    ("features/", "All features", "Everything the app does"),
    ("sagitta/", "Sagitta Ballistics AI", "The ballistics AI at the core"),
    ("wind-corridor/", "Wind Corridor", "See the wind downrange"),
    ("external-display/", "External display", "Your solution on the rifle"),
    ("sensors/", "Supported Devices", "Live velocity, wind and weather"),
    ("chrono/", "Chrono Live Feed", "Every shot's velocity, live"),
    ("adaptive-mv/", "Adaptive MV", "Solve with your current velocity"),
    ("bullet-library/", "Bullet Library", "700+ bullets, ready to pick"),
    ("auto-logging/", "Auto Logging", "Every shot logged the moment it's fired"),
    ("hunting/", "Hunting", "Hunting Zero and Hunt Mode"),
    ("matches/", "Matches", "From match book to first shot"),
    ("moving-target/", "Moving Target Coach", "How the lead on a moving target works"),
    ("live-wind/", "Live Wind", "Your wind meter, live in the solver"),
    ("under-the-hood/", "Solver Technical Detail", "How wind and elevation become a hold"),
    ("truing/", "Truing the Solver", "Match the solver to your rifle"),
    ("hit-probability/", "Hit Probability", "How your odds of a hit are worked out"),
    ("load-development/", "Load Development", "Better Records. Better Loads."),
    ("Ballistic-Data-Capture/", "100+ data points per shot", "What every logged shot records"),
    ("choosing-a-solver/", "Choosing a Solver", "Six questions to ask of any solver"),
    ("open-ecosystem/", "Open vs. Closed", "Who a closed ecosystem really serves"),
    ("comparison/", "Side by side", "Every feature, next to other apps"),
    ("get-the-app/", "Get the app", "Now on Android, iPhone coming soon"),
]


def next_button(path: str, reading_order=READING_ORDER) -> str:
    order = [p for p, *_ in reading_order]
    if path not in order[:-1]:
        return ""
    i = order.index(path) + 1
    folder, title, blurb = reading_order[i]
    return (
        '\n<nav class="next-page" aria-label="Next page">\n  <div class="wrap">\n'
        f'    <a class="next-link" href="{{{{ROOT}}}}{folder}"><span class="label">Next</span>'
        f"<b>{title}</b><span>{blurb}</span></a>\n  </div>\n</nav>"
    )


# Pages not linked from anywhere, kept out of search results: unlisted pages shared by link only.
NOINDEX = {"calypso-reel-b3a43b/index.html", "athlon-rangecraft-chrono-4706a1/index.html", "sean/index.html"}

# Where the app's match links and QR codes land. The address carries the shared match's id, so
# these use a layout with no script at all: the Google tag in _layout.html would record it.
LINK_PAGES = {"m/index.html", "mdev/index.html", "next/m/index.html"}
LINK_LAYOUT = HERE / "_layout-link.html"


def inline(text: str) -> str:
    text = html.escape(text, quote=False)
    # Bold first, so the single-asterisk pass cannot chew through a ** pair.
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*(?!\s)([^*]+?)(?<!\s)\*(?!\*)", r"<em>\1</em>", text)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)


def render(md: str) -> str:
    lines = md.split("\n")
    out, i = [], 0
    while i < len(lines):
        line = lines[i]

        if not line.strip():
            i += 1
            continue

        if line.startswith("# "):
            out.append(f"  <h1>{inline(line[2:].strip())}</h1>")
            i += 1
            continue

        if line.startswith("## "):
            out.append(f"  <h2>{inline(line[3:].strip())}</h2>")
            i += 1
            continue

        if line.startswith("- "):
            out.append("  <ul>")
            while i < len(lines) and lines[i].startswith("- "):
                paras = [[lines[i][2:].strip()]]
                i += 1
                while i < len(lines):
                    nxt = lines[i]
                    if nxt.startswith("  ") and nxt.strip():
                        paras[-1].append(nxt.strip())
                        i += 1
                    elif not nxt.strip():
                        # A blank line continues the item only if indented text follows.
                        j = i + 1
                        if j < len(lines) and lines[j].startswith("  ") and lines[j].strip():
                            paras.append([])
                            i = j
                        else:
                            i += 1
                            break
                    else:
                        break
                body = "".join(
                    f"<p>{inline(' '.join(p))}</p>" if n else inline(" ".join(p))
                    for n, p in enumerate(paras)
                )
                out.append(f"    <li>{body}</li>")
            out.append("  </ul>")
            continue

        para = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "- ")):
            para.append(lines[i].strip())
            i += 1
        text = " ".join(para)
        cls = ' class="updated"' if text.startswith("Last updated:") else ""
        out.append(f"  <p{cls}>{inline(text)}</p>")

    return "\n\n".join(out)


# British spellings, the same list as the app's CopySpellingTest
# (Bullseye-VC: app/src/test/kotlin/com/ballistics/app/ui/CopySpellingTest.kt). docs/COPY_STYLE.md
# rule 10: US spelling, because testers read the British forms as odd. Keep the two lists in step.
BRITISH = {
    "centre": "center", "centres": "centers", "centred": "centered", "centring": "centering",
    "dialled": "dialed", "dialling": "dialing",
    "cancelled": "canceled", "cancelling": "canceling",
    "labelled": "labeled", "labelling": "labeling",
    "levelled": "leveled", "travelled": "traveled", "modelled": "modeled",
    "colour": "color", "colours": "colors", "coloured": "colored",
    "favour": "favor", "favours": "favors", "favoured": "favored",
    "behaviour": "behavior", "neighbour": "neighbor", "honour": "honor",
    "metre": "meter", "metres": "meters",
    "centimetre": "centimeter", "centimetres": "centimeters",
    "millimetre": "millimeter", "millimetres": "millimeters",
    "kilometre": "kilometer", "kilometres": "kilometers",
    "litre": "liter", "litres": "liters",
    "calibre": "caliber", "calibres": "calibers",
    "analyse": "analyze", "analysed": "analyzed", "analysing": "analyzing",
    "licence": "license", "catalogue": "catalog", "defence": "defense",
    "grey": "gray", "aluminium": "aluminum",
    "recognise": "recognize", "recognised": "recognized", "recogniser": "recognizer",
    "organise": "organize", "organised": "organized",
    "customise": "customize", "customised": "customized",
    "optimise": "optimize", "optimised": "optimized",
    "minimise": "minimize", "maximise": "maximize",
    "initialise": "initialize", "initialised": "initialized",
    "normalise": "normalize", "normalised": "normalized",
    "summarise": "summarize", "visualise": "visualize",
    "synchronise": "synchronize", "synchronised": "synchronized",
    "prioritise": "prioritize", "realise": "realize", "stabilise": "stabilize",
    "authorise": "authorize", "authorised": "authorized",
}

# Product names are spelled the way their makers spell them, British form or not.
BRAND_NAMES = ["Gunship Grey"]


def british_spellings(page: str) -> list[str]:
    """British spellings in a page's visible text: tags, comments, styles and scripts removed."""
    text = re.sub(r"<!--.*?-->|<(style|script)\b.*?</\1>", " ", page, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\b(?:%s)\b" % "|".join(BRAND_NAMES), " ", text)
    words = re.findall(r"[A-Za-z]+", text)
    return sorted({f"{w} -> {BRITISH[w.lower()]}" for w in words if w.lower() in BRITISH})


COPYRIGHT = "&copy; 2027 Core Bridge, LLC. All rights reserved."


def visible_text(page: str) -> str:
    text = re.sub(r"<!--.*?-->|<(style|script)\b.*?</\1>", " ", page, flags=re.S | re.I)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))


def company_slips(page: str) -> list[str]:
    """The owner's rules for every page: the copyright line is in the footer, and the company is
    always "Core Bridge, LLC." in full. An address such as appdevcorebridge@ is not a name."""
    slips = [] if COPYRIGHT in page else ["missing the footer line: " + html.unescape(COPYRIGHT)]
    for m in re.finditer(r"(?<![A-Za-z])core\s*bridge(?!, LLC\.)", visible_text(page), flags=re.I):
        slips.append(f'"{m.group(0)}" should read "Core Bridge, LLC."')
    return slips


def version(asset: str) -> str:
    """A short hash of an asset, added to its URL. GitHub Pages lets browsers keep a file for ten
    minutes, so without it a fresh page can run against last version's script: the External
    Display simulator once kept its fixed holds that way, right after the solver shipped."""
    # Line endings normalized, so a Windows checkout and CI agree.
    return hashlib.sha256((HERE / asset).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:10]


def body_for(source: str) -> str:
    if source.endswith(".md"):
        doc = re.sub(r"\n +\n", "\n\n", render((HERE / source).read_text()).replace("\n", "\n  "))
        return (
            '<section class="doc">\n  <div class="wrap">\n    <div class="label">Legal</div>\n'
            f"  {doc}\n  </div>\n</section>\n"
        )
    return (HERE / source).read_text()


def build(output: str, source: str, root: str, title: str, description: str) -> str:
    """One page. Everything in _next/ gets the new menu; so does the whole site once RELEASED."""
    live = output.removeprefix("next/")   # the address the page has, or will have at release
    path = "" if live == "index.html" else live.removesuffix("index.html")
    waiting = source.startswith("_next/") and not nxt.RELEASED   # a hidden page
    new = waiting or nxt.RELEASED
    page = (HERE / "_next/layout.html" if new else LAYOUT).read_text()
    footer = page[page.index("<footer>"):page.index("</footer>") + len("</footer>")]
    if output in LINK_PAGES:
        page = LINK_LAYOUT.read_text().replace("{{FOOTER}}", footer)
    body = body_for(source).rstrip("\n")
    body += next_button(path, nxt.READING_ORDER) if new else next_button(path)
    if waiting and output not in LINK_PAGES:
        body = nxt.banner(output) + body
    hidden = waiting or output in NOINDEX
    fields = {
        "{{BODY}}": body,
        "{{TITLE}}": html.escape(title),
        "{{DESCRIPTION}}": html.escape(description),
        "{{ROBOTS}}": '\n<meta name="robots" content="noindex, nofollow">' if hidden else "",
        "{{CSS_V}}": version("assets/site.css"),
        "{{JS_V}}": version("assets/site.js"),
        "{{NEXT_CSS_V}}": version("assets/next.css") if new else "",
        "{{URL}}": SITE + ("" if output == "404.html" else output.removesuffix("index.html")),
        "{{WAITING_LIST}}": nxt.waiting_list(HERE) if source == "_pages/sean.html" else "",
    }
    # The nav: mark the page you're on, and the group its link sits in.
    nav, groups = (nxt.NAV, nxt.NAV_GROUPS) if new else (NAV, NAV_GROUPS)
    here = live.split("/")[0] + "/"
    for key, prefix in nav.items():
        fields["{{CURRENT_" + key + "}}"] = ' aria-current="page"' if here == prefix else ""
    for key, members in groups.items():
        fields["{{GROUP_" + key + "}}"] = " gn-current" if here in [nav[m] for m in members] else ""
    for key, value in fields.items():
        page = page.replace(key, value)
    if new:
        page = nxt.fill(page)
    if waiting:
        page = nxt.link_to_copies(page)
    # Last, so a {{ROOT}} inside a body is filled in too.
    return page.replace("{{ROOT}}", root)


if __name__ == "__main__":
    check = "--check" in sys.argv
    stale = []
    spelling = []
    company = []
    for output, *spec in nxt.pages(PAGES):
        page = build(output, *spec)
        spelling += [f"{output}: {hit}" for hit in british_spellings(page)]
        company += [f"{output}: {slip}" for slip in company_slips(page)]
        target = HERE / output
        if check:
            if not target.exists() or target.read_text() != page:
                stale.append(output)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(page)
            print(f"wrote {output}")
    for note in nxt.notes(HERE):
        print("Note: " + note, file=sys.stderr)
    if nxt.RELEASED and nxt.unfinished(HERE):
        print("Not ready to release:\n  " + "\n  ".join(nxt.unfinished(HERE)), file=sys.stderr)
        sys.exit(1)
    if company:
        print("Company name and copyright:\n  " + "\n  ".join(company), file=sys.stderr)
        sys.exit(1)
    if spelling:
        print("British spelling (docs/COPY_STYLE.md rule 10 is US spelling):\n  " + "\n  ".join(spelling), file=sys.stderr)
        sys.exit(1)
    if check:
        if stale:
            print("Out of date: " + ", ".join(stale) + "\nRun: python3 render.py", file=sys.stderr)
            sys.exit(1)
        print("every page is up to date")
