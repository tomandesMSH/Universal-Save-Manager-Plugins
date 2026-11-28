"""Generate plugins/undertale.toml.

Line layout and ID tables from FloweysTimeMachine (crumblingstatue/
FloweysTimeMachine: research/savefile.md and main.js), checked against a
real save and the matching undertale.ini values.

    python scripts/gen_undertale.py && python scripts/build_index.py
"""

import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "plugins" / "undertale.toml"
VERSION = "1.1.0"

ITEMS = [
    "Empty", "Monster Candy", "Croquet Roll", "Stick", "Bandage", "Rock Candy",
    "Pumpkin Rings", "Spider Donut", "Stoic Onion", "Ghost Fruit", "Spider Cider",
    "Butterscotch Pie", "Faded Ribbon", "Toy Knife", "Tough Glove", "Manly Bandana",
    "Snowman Piece", "Nice Cream", "Puppydough Icecream", "Bisicle", "Unisicle",
    "Cinnamon Bun", "Temmie Flakes", "Abandoned Quiche", "Old Tutu", "Ballet Shoes",
    "Punch Card", "Annoying Dog", "Dog Salad", "Dog Residue (1)", "Dog Residue (2)",
    "Dog Residue (3)", "Dog Residue (4)", "Dog Residue (5)", "Dog Residue (6)",
    "Astronaut Food", "Instant Noodles", "Crab Apple", "Hot Dog...?", "Hot Cat",
    "Glamburger", "Sea Tea", "Starfait", "Legendary Hero", "Cloudy Glasses",
    "Torn Notebook", "Stained Apron", "Burnt Pan", "Cowboy Hat", "Empty Gun",
    "Heart Locket", "Worn Dagger", "Real Knife", "The Locket", "Bad Memory", "Dream",
    "Undyne's Letter", "Undyne Letter EX", "Potato Chisps", "Junk Food", "Mystery Key",
    "Face Steak", "Hush Puppy", "Snail Pie", "temy armor",
]
WEAPONS = {3: "Stick (0 AT)", 13: "Toy Knife (3 AT)", 14: "Tough Glove (5 AT)", 25: "Ballet Shoes (7 AT)",
           45: "Torn Notebook (2 AT)", 47: "Burnt Pan (10 AT)", 49: "Empty Gun (12 AT)",
           51: "Worn Dagger (15 AT)", 52: "Real Knife (99 AT)"}
ARMORS = {4: "Bandage (0 DF)", 12: "Faded Ribbon (3 DF)", 15: "Manly Bandana (7 DF)", 24: "Old Tutu (10 DF)",
          44: "Cloudy Glasses (6 DF)", 46: "Stained Apron (11 DF)", 48: "Cowboy Hat (12 DF, +5 AT)",
          50: "Heart Locket (15 DF)", 53: "The Locket (99 DF)", 64: "temy armor (20 DF, +10 AT)"}
PHONE = {0: "Empty", 201: "Say Hello", 202: "Puzzle Help", 203: "About Yourself", 204: 'Call Her "Mom"',
         205: "Flirt", 206: "Toriel's Phone", 210: "Papyrus's Phone", 220: "Dimensional Box A",
         221: "Dimensional Box B"}


def q(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def options(table: dict) -> str:
    return "{ " + ", ".join(f"{k} = {q(v)}" for k, v in table.items()) + " }"


def field(group, label, line, typ="int", warning=None, opts=None):
    out = ["  [[save.field]]", f"  group = {q(group)}", f"  label = {q(label)}", f'  path = "{line}"', f'  type = "{typ}"']
    if opts:
        out.append(f"  options = {options(opts)}")
    if warning:
        out.append(f"  warning = {q(warning)}")
    return "\n".join(out) + "\n"


items = dict(enumerate(ITEMS))
F = []
F += [field("Player", "Name", 0, "string"),
      field("Player", "LOVE (LV)", 1, warning="Raising LOVE without the matching EXP and kills can make dialogue and endings behave oddly."),
      field("Player", "HP", 2), field("Player", "EXP", 9), field("Player", "GOLD", 10)]
F += [field("Equipment", "Weapon", 28, "choice", "Set Weapon AT to match the new weapon.", WEAPONS),
      field("Equipment", "Armor", 29, "choice", "Set Armor DF (and AT for Cowboy Hat or temy armor) to match the new armor.", ARMORS),
      field("Equipment", "AT", 4), field("Equipment", "Weapon AT", 5),
      field("Equipment", "DF", 6), field("Equipment", "Armor DF", 7)]
F += [field("Inventory", f"Slot {i + 1}", 12 + 2 * i, "choice", opts=items) for i in range(8)]
F += [field("Cell phone", "Has cell phone (0/1)", 545)]
F += [field("Cell phone", f"Option {i + 1}", 13 + 2 * i, "choice",
            "An item ID here can be used without ever running out." if i == 0 else None, PHONE) for i in range(8)]
F += [field("Kills", "Total kills", 11, warning="Kills decide the route (Pacifist, Neutral, Genocide). Changing them can change what happens next."),
      field("Kills", "Ruins", 232), field("Kills", "Snowdin", 233), field("Kills", "Waterfall", 234), field("Kills", "Hotland", 235)]
F += [field("Progress", "Plot value", 542, warning="How far the story has gone. A value the game never uses can break events or softlock the run."),
      field("Progress", "Room", 547, warning="Room ID you load into. A room the game can't enter from a save may crash or trap you."),
      field("Progress", "Play time (frames, 30 per second)", 548),
      field("Progress", "FUN", 35, warning="FUN picks rare events (Wrong Number Song, Gaster followers...). It is set once when a new game starts.")]

HEADER = f'''id = "undertale"
name = "UNDERTALE"
version = "{VERSION}"
min_app_version = "0.1.1"
description = "Save files as editable lines: name, LOVE, HP, gold, equipment, inventory, phone, kills, plot, room; plus undertale.ini."
steam_app_id = 391540
notes = [
  "file0 is your SAVE. file9 is a copy the game reloads after a Game Over; file8 appears after Flowey absorbs the six SOULs. Edit file0 and file9 the same way, or the game may load the other one.",
  "undertale.ini remembers things across resets (Flowey, Sans, endings). Editing it changes what characters remember.",
  "Close the game before editing or restoring.",
]

# Generated by scripts/gen_undertale.py; edit that instead.
# Line layout and IDs from FloweysTimeMachine (crumblingstatue/FloweysTimeMachine).

[[save]]
id = "saves"
label = "Save files"
paths = ["{{localappdata}}/UNDERTALE/file?"]
pipeline = ["utf8", "lines"]

'''

INI = '''
[[save]]
id = "ini"
label = "Persistent data (undertale.ini)"
paths = ["{localappdata}/UNDERTALE/undertale.ini"]
pipeline = ["utf8"]
'''

OUT.write_text(HEADER + "\n".join(F) + INI, encoding="utf-8", newline="\n")
print(f"wrote {OUT.name}")
