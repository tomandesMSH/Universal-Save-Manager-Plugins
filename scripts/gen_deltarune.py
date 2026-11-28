"""Generate plugins/deltarune.toml.

Line numbers come from the order scr_saveprocess writes a save in each
chapter (decompiled code on code.deltarune.wiki), checked against real
saves. Chapter 1 stores 4 characters with 8 item fields and 9999 flags;
chapters 2 to 5 store 5 characters with 10 item fields and 2500 flags.

    python scripts/gen_deltarune.py && python scripts/build_index.py
"""

import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "plugins" / "deltarune.toml"
VERSION = "1.1.0"

# chapter -> layout
LAYOUT = {
    1: dict(char_size=54, chars={"Kris": 1, "Susie": 2, "Ralsei": 3}, light=287, plot=10315, time=10317),
    **{
        ch: dict(char_size=62, chars={"Kris": 1, "Susie": 2, "Ralsei": 3, "Noelle": 4}, light=523, plot=3052, time=3054)
        for ch in (2, 3, 4, 5)
    },
}
CHAR_START = 16
STATS = [("HP", 0), ("Max HP", 1), ("Attack", 2), ("Defense", 3), ("Magic", 4)]
# offsets from the `tension` line
LIGHT = [("LV", 5), ("Money ($)", 6), ("HP", 7), ("Max HP", 8)]


def field(group, label, line, typ="int", warning=None):
    out = [
        "  [[save.field]]",
        f'  group = "{group}"',
        f'  label = "{label}"',
        f'  path = "{line}"',
        f'  type = "{typ}"',
    ]
    if warning:
        out.append(f'  warning = "{warning}"')
    return "\n".join(out) + "\n"


def chapter(ch: int) -> str:
    L = LAYOUT[ch]
    s = [
        "[[save]]",
        f'id = "chapter{ch}"',
        f'label = "Chapter {ch}"',
        f'paths = ["{{localappdata}}/DELTARUNE/filech{ch}_*"]',
        'pipeline = ["utf8", "lines"]',
        "",
    ]
    s.append(field("Player", "Name", 0, "string"))
    s.append(field("Player", "Dark Dollars (D$)", 10))
    for name, idx in L["chars"].items():
        base = CHAR_START + L["char_size"] * idx
        for label, off in STATS:
            s.append(field(name, label, base + off))
    s.append(field("Party", "TP", L["light"], "float", "Tension points, 0 to Max TP."))
    s.append(field("Party", "Max TP", L["light"] + 1))
    for label, off in LIGHT:
        s.append(field("Light World", label, L["light"] + off))
    s.append(field(
        "Progress", "Plot value", L["plot"], "int",
        "How far the story has gone. Setting it to a value the game never uses can break events or softlock the chapter.",
    ))
    s.append(field("Progress", "Play time (frames, 30 per second)", L["time"]))
    return "\n".join(s)


HEADER = f'''id = "deltarune"
name = "DELTARUNE"
version = "{VERSION}"
description = "Save slots for chapters 1 to 5: name, money, party stats, Light World stats, plot and play time; settings and key config."
steam_app_id = 1671210
notes = [
  "Files are filech<chapter>_<n>: 0 to 2 are your three SAVE slots, 3 to 5 their Completion FILEs, 9 the Game Over file.",
  "Each line of a save holds one value. The JSON view shows them all as a list; the diff names changed lines by number.",
  "Close the game before editing or restoring.",
]

'''

SETTINGS = '''[[save]]
id = "settings"
label = "Settings and keys"
paths = [
  "{localappdata}/DELTARUNE/dr.ini",
  "{localappdata}/DELTARUNE/config_*.ini",
  "{localappdata}/DELTARUNE/keyconfig_*.ini",
  "{localappdata}/DELTARUNE/true_config.ini",
]
pipeline = ["utf8"]
'''

OUT.write_text(HEADER + "\n".join(chapter(c) for c in range(1, 6)) + "\n" + SETTINGS, encoding="utf-8", newline="\n")
print(f"wrote {OUT.name}")
