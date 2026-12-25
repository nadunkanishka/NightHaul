"""Makes the asset sheets, one PDF for each kind of asset with one page per asset: python Tools/AssetSheets/build.py

Run render.py first. Titles, descriptions and the status of the Notion tasks are in assets.json.
Needs PyMuPDF: pip install pymupdf
"""
import glob
import json
import os
import re
import subprocess
import sys

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
PICTURES = os.path.join(HERE, "build")
OUT = "docs/asset-sheets"
SHEETS = {"Vehicles": ("Trucks", "Trailers"), "Props": ("Cargo", "Roadside"), "Nature": ("Nature",), "Roads": ("Roads",)}
FOLDERS = {"Truck": "Trucks", "Trailer": "Trailers", "Cargo": "Cargo", "Road": "Roads", "Prop": "Roadside"}
SCRIPTS = {"Nature": "nature.py", "Roads": "roads.py", "Roadside": "roadside.py"}  # these make the Blender files, which are not in Git. Their models have no prefab
NATURE = {
    "BirchTree": "Birch tree", "Bush": "Bush", "BushBerries": "Berry bush", "Cactus": "Cactus", "CactusFlower": "Flowering cactus",
    "CactusFlowers": "Flowering cactus", "CommonTree": "Common tree", "Corn": "Corn", "Flowers": "Flowers", "Grass": "Grass",
    "Grass_Short": "Short grass", "Lilypad": "Lily pad", "PalmTree": "Palm tree", "PineTree": "Pine tree", "Plant": "Plant",
    "Rock": "Rock", "TreeStump": "Tree stump", "Wheat": "Wheat", "Willow": "Willow", "WoodLog": "Fallen log",
}  # fmt: skip
DEAD_WOOD_AND_ROCKS = {"Rock", "TreeStump", "WoodLog"}

LEFT, RIGHT, BOTTOM = 36, 559, 818
SIZE, LEADING = 8.6, 10.6
INK, GREY, BLUE = (0.11, 0.15, 0.2), (0.36, 0.42, 0.46), (0.14, 0.41, 0.54)
GREEN, ORANGE, YELLOW = (0.1, 0.48, 0.26), (0.64, 0.29, 0.07), (0.54, 0.42, 0)
COLOURS = {"Yes": GREEN, "Done": GREEN, "In progress": YELLOW, "Not started": ORANGE, "Not yet": ORANGE}


def describe_nature(name):
    kind, version, number = re.fullmatch(r"(.+?)(?:_(Dead_Snow|Dead|Autumn|Snow|Moss))?(?:_(\d))?", name).groups()
    if kind not in NATURE:
        sys.exit(f"{name} is not in assets.json, and its kind is not in NATURE")
    title = NATURE[kind] + (f" {number}" if number else "") + (f", {version.replace('_', ', ').lower()}" if version else "")
    tasks = ["3.10"] if kind in DEAD_WOOD_AND_ROCKS else ["3.09", "16.05"]
    return {"title": title, "about": "Part of the set of nature models.", "tasks": tasks}


def describe_road(name):
    kind, _, shape = name.removeprefix("Road_").partition("_")
    if not shape:
        first, second = kind.split("To")
        title, about = f"{first} to {second.lower()}", f"Goes from {first.lower()} to {second.lower()}. Turned around, it goes back."
    else:
        title = f"{kind}, " + {"Straight": "straight", "Bend15": "15 degree bend", "Bend30": "30 degree bend", "HillStart": "start of a hill", "Hill": "hill", "HillTop": "top of a hill"}[shape]
        about = "Road tile."
        if "Bend" in shape:
            about += " Turned around, it is a bend to the left."
        elif "Hill" in shape:
            about += " Turned around, it goes downhill."
    return {"title": title, "about": about, "tasks": ["2.03", "3.11", "22.10"]}


def git_dates():
    """The day each model last changed in Git."""
    log = subprocess.run(["git", "log", "--format=@%as", "--name-only", "--", "Tools/Blender", "Assets/Models"], capture_output=True, encoding="utf-8", check=True)
    dates, day = {}, None
    for line in log.stdout.splitlines():
        if line.startswith("@"):
            day = line[1:]
        elif line:
            dates.setdefault(line, day)
    return dates


def scenes_with(paths, scenes):
    """The scenes that use one of these files."""
    guids = []
    for path in filter(os.path.exists, paths):
        with open(path + ".meta", encoding="utf-8") as f:
            guids.append(re.search(r"^guid: (\w+)", f.read(), re.M)[1])
    return [name for name, text in scenes.items() if any(g in text for g in guids)]


def yes(found, detail=""):
    return ("Yes", detail) if found else ("Not yet", "")


def status_rows(facts, folder, model, prefab, used):
    tests = [s for s in used if s.endswith("Test")]
    game = [s for s in used if s not in tests]
    versions = facts["distance_versions"]
    distance = yes(versions, f", {len(versions)} ({', '.join(f'{v:,}' for v in versions)} triangles)")
    if os.path.exists(model + ".meta"):
        with open(model + ".meta", encoding="utf-8") as f:
            if "generateMeshLods: 1" in f.read():
                distance = yes(True, ", made by Unity for each part")
    if facts["hit_boxes"]:
        boxes = yes(True, f", {facts['hit_boxes']} ({facts['hit_box_triangles']:,} triangles)")
    else:
        boxes = ("", "None, on purpose. Trucks drive through it")
    return [
        ("Model in Blender", *yes(True)),
        ("Hit boxes", *boxes),
        ("Distance versions", *distance),
        ("In Unity", *yes(os.path.exists(model))),
        *([("Unity prefab", *yes(os.path.exists(prefab)))] if folder not in SCRIPTS else []),
        ("In a test scene", *yes(tests, ", " + ", ".join(tests))),
        ("In a game scene", *yes(game, ", " + ", ".join(game))),
    ]


def fact_rows(facts, info):
    parts = [re.sub(r"^SM_(Cargo_|Trailer_|Truck_|Semi_|Road_|Prop_)?", "", p) for p in facts["parts"]]
    rows = [
        ("Width x length x height", " x ".join(f"{x:.2f}" for x in facts["size"]) + " m"),
        ("Triangles / points", f"{facts['triangles']:,} / {facts['points']:,}"),
        ("Colour pictures", ", ".join(facts["pictures"]) or "None, plain colours"),
        ("Goes on", f"{info['trailer']} trailer" if "trailer" in info else ""),
        ("Marker points", ", ".join(facts["markers"])),
        ("Shape keys", ", ".join(facts["shape_keys"])),
        (f"Parts ({len(parts)})", ", ".join(parts)),
        (f"Materials ({len(facts['materials'])})", ", ".join(facts["materials"])),
    ]
    return [(label, "", text) for label, text in rows if text]


def file_rows(facts, folder, model, prefab, dates):
    if folder in SCRIPTS:
        script = f"Tools/Blender/{folder}/{SCRIPTS[folder]}"
        source, blend = model if os.path.exists(model) else script, f"Not in Git. {script} makes it"
    else:
        source = blend = f"Tools/Blender/{folder}/{facts['file']}"
    rows = [("Blender file", blend)] + [("Unity model", model)] * os.path.exists(model) + [("Unity prefab", prefab)] * os.path.exists(prefab)
    return [(label, "", text) for label, text in rows + [("Last change in Git", dates.get(source, "Not in Git yet"))]]


def wrap(text, start):
    lines = [""]
    for word in re.split(r"(?<= )", text):
        if lines[-1] and start + pymupdf.get_text_length((lines[-1] + word).rstrip(), "helv", SIZE) > RIGHT:
            lines.append("")
        lines[-1] += word
    return lines


def draw_rows(page, y, heading, rows, column=120):
    """Draws rows of (label, coloured word, text) under a heading. Returns the next y."""
    page.insert_text((LEFT, y + 14), heading, fontsize=11.5, fontname="hebo", color=BLUE)
    y += 20
    for label, word, text in rows:
        page.insert_text((LEFT + 3, y + 9), label, fontsize=SIZE, color=GREY)
        x = LEFT + column
        if word:
            page.insert_text((x, y + 9), word, fontsize=SIZE, fontname="hebo", color=COLOURS[word])
            x += pymupdf.get_text_length(word, "hebo", SIZE)
        lines = wrap(text, x)
        for i, line in enumerate(lines):
            page.insert_text((x, y + 9 + i * LEADING), line, fontsize=SIZE, color=INK)
        y += len(lines) * LEADING + 3.2
        page.draw_line((LEFT, y - 0.8), (RIGHT, y - 0.8), color=(0.84, 0.86, 0.88), width=0.5)
    return y + 3


def draw_page(page, name, folder, info, sections, tasks, read_on):
    page.insert_text((LEFT, 48), info["title"], fontsize=21, fontname="hebo", color=INK)
    page.insert_text((LEFT, 64), f"Night Haul asset sheet  |  {folder}  |  {name}", fontsize=SIZE, color=GREY)
    page.insert_text((LEFT, 80), info["about"], fontsize=9.5, color=INK)
    width = (RIGHT - LEFT - 10) / 2
    height = width * 0.8
    for i, side in enumerate(("front", "back")):
        x = LEFT + i * (width + 10)
        page.insert_image((x, 92, x + width, 92 + height), filename=os.path.join(PICTURES, f"{name}_{side}.jpg"))
        page.insert_text((x + 6, 85 + height), side.capitalize(), fontsize=8, color=INK)
    y = 94 + height
    for heading, rows in sections:
        y = draw_rows(page, y, heading, rows)
    # the number and the name of a task share the first column, because they are always short
    y = draw_rows(page, y, f"Tasks in the Notion tracker, read on {read_on}", [(f"{t}   {tasks[t]['task']}", tasks[t]["status"], "") for t in info["tasks"]], 440)
    if y > BOTTOM:
        sys.exit(f"{name}: too much text for one page")


def main():
    os.chdir(os.path.join(HERE, "..", ".."))
    with open(os.path.join(HERE, "assets.json"), encoding="utf-8") as f:
        book = json.load(f)
    scenes = {}
    for path in sorted(glob.glob("Assets/Scenes/*.unity")):
        with open(path, encoding="utf-8") as f:
            scenes[os.path.basename(path)[:-6]] = f.read()
    dates = git_dates()

    assets = {}
    for path in sorted(glob.glob(os.path.join(PICTURES, "*.json"))):
        with open(path, encoding="utf-8") as f:
            facts = json.load(f)
        name = facts["name"]
        folder = FOLDERS.get(name.split("_")[0], "Nature")
        if folder not in SCRIPTS and name not in book["assets"]:
            sys.exit(f"{name} is not in assets.json")
        assets.setdefault(folder, []).append((facts, book["assets"].get(name) or (describe_road if folder == "Roads" else describe_nature)(name)))
    drawn = {facts["name"] for group in assets.values() for facts, _ in group}
    missing = sorted(set(book["assets"]) - drawn) + [f for s in SHEETS.values() for f in s if f not in assets]
    if missing:
        sys.exit(f"Run render.py first. No pictures of: {', '.join(missing)}")

    os.makedirs(OUT, exist_ok=True)
    for sheet, folders in SHEETS.items():
        doc = pymupdf.open()
        bookmarks = []
        for folder in folders:
            bookmarks.append([1, folder, len(doc) + 1])
            for facts, info in assets[folder]:
                name = facts["name"]
                model, prefab = f"Assets/Models/{folder}/{name}.fbx", f"Assets/Prefabs/{folder}/{name}.prefab"
                sections = [
                    ("Status", status_rows(facts, folder, model, prefab, scenes_with((model, prefab), scenes))),
                    ("Facts", fact_rows(facts, info)),
                    ("Files", file_rows(facts, folder, model, prefab, dates)),
                ]
                draw_page(doc.new_page(width=595, height=842), name, folder, info, sections, book["tasks"], book["tasks_read_on"])
                bookmarks.append([2, info["title"], len(doc)])
        doc.set_toc(bookmarks)
        doc.set_metadata({"title": f"Night Haul asset sheets: {sheet}"})
        # no new id and no date, so that a sheet with no changes stays the same file for Git
        doc.save(f"{OUT}/{sheet}.pdf", garbage=4, deflate=True, no_new_id=True)
        print(f"{OUT}/{sheet}.pdf: {len(doc)} assets")


main()
