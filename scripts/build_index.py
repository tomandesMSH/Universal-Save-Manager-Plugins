"""Build index.json (the catalog the app downloads) from plugins/*.toml.

    python scripts/build_index.py          write index.json
    python scripts/build_index.py --check  fail if index.json is out of date
                                           or a plugin is invalid (CI)

Needs only the Python 3.11+ standard library.
"""

import hashlib
import json
import pathlib
import re
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLUGINS = ROOT / "plugins"
INDEX = ROOT / "index.json"

ID = re.compile(r"^[A-Za-z0-9_-]+$")
VERSION = re.compile(r"^\d+(\.\d+){0,3}$")
CODECS = {
    "utf8", "latin1", "json", "lines", "dotnet_string", "jsab_json", "base64",
    "zlib", "gzip", "xor", "aes_ecb", "skip", "struct", "godot_variant",
    "godot_encrypted", "es3", "amf3", "dotnet_aes", "crc32", "hash_prefix", "pse_savegame", "pse_entries", "forager_cin", "defold_table", "hades_sav", "record", "sqlite_kv", "utf16le", "char_shift", "sol", "aes_cbc", "klei", "gvas", "odin_json", "loose_json", "nrbf",
}
FIELD_TYPES = {"int", "float", "bool", "string", "json", "choice"}
PLACEHOLDERS = {
    "steam", "steam_userdata", "appdata", "localappdata", "locallow",
    "documents", "savedgames", "home",
}


def check(path: pathlib.Path, m: dict) -> list[str]:
    errs = []
    for key in ("id", "name", "version", "description"):
        if not isinstance(m.get(key), str) or not m[key].strip():
            errs.append(f"missing `{key}`")
    if isinstance(m.get("id"), str):
        if not ID.match(m["id"]):
            errs.append("id may only use letters, digits, - and _")
        if path.stem != m["id"]:
            errs.append(f"file must be named {m['id']}.toml")
    if isinstance(m.get("version"), str) and not VERSION.match(m["version"]):
        errs.append("version must look like 1.0.0")
    saves = m.get("save") or []
    if not saves:
        errs.append("needs at least one [[save]]")
    seen = set()
    for s in saves:
        sid = s.get("id", "?")
        if sid in seen:
            errs.append(f"save `{sid}` defined twice")
        seen.add(sid)
        if not s.get("paths"):
            errs.append(f"save `{sid}` has no paths")
        for p in s.get("paths", []):
            for name in re.findall(r"\{([^}]*)\}", p):
                if name not in PLACEHOLDERS:
                    errs.append(f"save `{sid}`: unknown placeholder {{{name}}}")
        for stage in s.get("pipeline", []):
            name = stage if isinstance(stage, str) else stage.get("codec")
            if name not in CODECS:
                errs.append(f"save `{sid}`: unknown codec `{name}`")
        for f in s.get("field", []):
            label = f.get("label", "?")
            ftype = f.get("type", "string")
            if ftype not in FIELD_TYPES:
                errs.append(f"field `{label}`: unknown type `{ftype}`")
            if (ftype == "choice") != bool(f.get("options")):
                errs.append(f"field `{label}`: `options` goes with type = \"choice\" and only with it")
            if ftype == "choice" and not m.get("min_app_version"):
                errs.append(f"field `{label}`: choice fields need min_app_version = \"0.1.1\" or later")
            rx = f.get("regex")
            if rx is not None and f.get("path"):
                errs.append(f"field `{label}`: use `path` or `regex`, not both")
            elif rx is None and not f.get("path"):
                errs.append(f"field `{label}`: needs `path` or `regex`")
            if rx is not None:
                try:
                    if re.compile(rx).groups < 1:
                        errs.append(f"field `{label}`: the regex needs a capture group around the value")
                except re.error as e:
                    errs.append(f"field `{label}`: bad regex: {e}")
                if version_tuple(m.get("min_app_version")) < (0, 1, 2):
                    errs.append(f"field `{label}`: regex fields need min_app_version = \"0.1.2\" or later")
    return errs


def version_tuple(v) -> tuple:
    if not isinstance(v, str) or not VERSION.match(v):
        return ()
    return tuple(int(x) for x in v.split("."))


def build() -> tuple[dict, list[str]]:
    entries, errors = [], []
    for path in sorted(PLUGINS.glob("*.toml")):
        raw = path.read_bytes()
        try:
            m = tomllib.loads(raw.decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            errors.append(f"{path.name}: {e}")
            continue
        errors += [f"{path.name}: {e}" for e in check(path, m)]
        entries.append({
            "id": m.get("id"),
            "name": m.get("name"),
            "version": m.get("version"),
            "description": m.get("description"),
            "steam_app_id": m.get("steam_app_id"),
            "min_app_version": m.get("min_app_version"),
            "file": f"plugins/{path.name}",
            "sha256": hashlib.sha256(raw).hexdigest(),
            "paths": [p for s in m.get("save", []) for p in s.get("paths", [])],
        })
    entries.sort(key=lambda e: (e["name"] or "").lower())
    return {"schema": 1, "plugins": entries}, errors


def main() -> int:
    index, errors = build()
    text = json.dumps(index, indent=2, ensure_ascii=False) + "\n"
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    if "--check" in sys.argv:
        current = INDEX.read_text(encoding="utf-8") if INDEX.exists() else ""
        if current != text:
            print("index.json is out of date: run python scripts/build_index.py", file=sys.stderr)
            return 1
        print(f"ok: {len(index['plugins'])} plugins")
        return 0
    INDEX.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote index.json with {len(index['plugins'])} plugins")
    return 0


if __name__ == "__main__":
    sys.exit(main())
