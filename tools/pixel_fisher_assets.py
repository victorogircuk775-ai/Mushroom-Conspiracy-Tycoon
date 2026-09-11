# -*- coding: utf-8 -*-
"""Вкладає картинки, шрифт і розкладку порту в pixel_fisher/pixel_fisher_01.html.

Гра — один файл, усе сидить усередині в base64. Аркуші паків у репозиторії
не лежать (ліцензія Minifantasy забороняє роздавати ассети окремо), тому
скрипту треба показати, де розпаковані паки:

    python3 tools/pixel_fisher_assets.py ~/packs

де в ~/packs лежать:
    Minifantasy_ShipsAndDocks_Assets/...   (Minifantasy — Ships and Docks)
    free_pixel_16_woods.png                (pixel_16_woods v2 free)

Шрифт лежить поруч із грою: pixel_fisher/pixel_font.ttf.
Розкладка порту — pixel_fisher/port.json, її пише pixel_fisher/editor.html.
Другим аргументом можна дати інший файл розкладки.
Скрипт міняє лише блоки між /* ASSETS-BEGIN */ і /* ASSETS-END */,
між /* PORT-BEGIN */ і /* PORT-END */, та підстановку __FONT__ —
решту файлу не чіпає, його можна правити руками.
"""
import base64, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
GAME = ROOT / "pixel_fisher" / "pixel_fisher_01.html"
EDITOR = ROOT / "pixel_fisher" / "editor.html"
FONT = ROOT / "pixel_fisher" / "pixel_font.ttf"
PORT = ROOT / "pixel_fisher" / "port.json"

# ім'я в грі -> шлях усередині теки з паками
SHEETS = {
    "docks":      "Minifantasy_ShipsAndDocks_Assets/Tileset/Docks/Docks.png",
    "ship":       "Minifantasy_ShipsAndDocks_Assets/Premade Ships/Premade Ship 1/"
                  "PremadeShip1_Assembled.png",
    "shipShadow": "Minifantasy_ShipsAndDocks_Assets/Premade Ships/Premade Ship 1/"
                  "PremadeShip1_shiphulkshadow.png",
    "props":      "Minifantasy_ShipsAndDocks_Assets/Tileset/Props/General Props/props.png",
    "lamp":       "Minifantasy_ShipsAndDocks_Assets/Tileset/Props/Lamp/Lamp.png",
    "woods":      "free_pixel_16_woods.png",
}


def find(base: pathlib.Path, rel: str) -> pathlib.Path:
    """Шукає файл за відносним шляхом, а як нема — за самою назвою."""
    p = base / rel
    if p.exists():
        return p
    hits = list(base.rglob(pathlib.PurePath(rel).name))
    if not hits:
        raise SystemExit("не знайшов %s у %s" % (rel, base))
    return hits[0]


def data_url(path: pathlib.Path, mime: str) -> str:
    return "data:%s;base64,%s" % (mime, base64.b64encode(path.read_bytes()).decode())


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    base = pathlib.Path(sys.argv[1]).expanduser()
    html = GAME.read_text(encoding="utf-8")

    lines = []
    for name, rel in SHEETS.items():
        path = find(base, rel)
        lines.append('  %s: "%s",' % (name, data_url(path, "image/png")))
        print("%-11s %s" % (name, path.name))
    block = "/* ASSETS-BEGIN */\n" + "\n".join(lines) + "\n/* ASSETS-END */"
    html = re.sub(r"/\* ASSETS-BEGIN \*/.*?/\* ASSETS-END \*/", lambda m: block,
                  html, flags=re.S)

    port_path = pathlib.Path(sys.argv[2]).expanduser() if len(sys.argv) > 2 else PORT
    if port_path.exists():
        port = json.loads(port_path.read_text(encoding="utf-8"))
        # у гру йде тільки те, що вона малює: аркуші зайвих полів не мають
        slim = {"scene": port["scene"],
                "sheets": {k: {"pieces": v["pieces"]} for k, v in port["sheets"].items()}}
        block = ("/* PORT-BEGIN */\n" + json.dumps(slim, ensure_ascii=False,
                 separators=(",", ":")) + "\n/* PORT-END */")
        html = re.sub(r"/\* PORT-BEGIN \*/.*?/\* PORT-END \*/", lambda m: block,
                      html, flags=re.S)
        print("розкладка   %s: %d речей" % (port_path.name, len(port["scene"]["items"])))

    if "__FONT__" in html:
        html = html.replace("__FONT__", data_url(FONT, "font/ttf"))
        print("шрифт      %s" % FONT.name)

    GAME.write_text(html, encoding="utf-8")
    print("готово: %s, %.0f КБ" % (GAME.name, GAME.stat().st_size / 1024))
    fill_editor(base, port_path)


# Редактор теж носить аркуші в собі: щоб не тягати zip щоразу, а відкрив —
# і вже є з чим працювати. Сюди йде весь пак, не лише те, що бачить гра.
EXTRA = {
    "docksShadow": "Tileset/Docks/DocksShadows.png",
    "propsShadow": "Tileset/Props/General Props/propsShadows.png",
    "lampLight":   "Tileset/Props/Lamp/LampLight.png",
    "canons":      "Tileset/Props/canons/Canons.png",
    "hulk":        "Tileset/Ship/Outdoor/ShipHulk.png",
    "hulkShadow":  "Tileset/Ship/Outdoor/ShipHulkShadows.png",
    "masts":       "Tileset/Ship/Outdoor/Masts.png",
    "sailsWhite":  "Tileset/Ship/Outdoor/Sails_white.png",
    "sailsBlack":  "Tileset/Ship/Outdoor/Sails_black.png",
    "sailsBlue":   "Tileset/Ship/Outdoor/Sails_blue.png",
    "indoor":      "Tileset/Ship/Indoor/ShipIndoor.png",
    "indoorShadow":"Tileset/Ship/Indoor/ShipIndoorShadows.png",
    "flagsPirate": "Tileset/Props/Flags/Flags_pirate.png",
    "flagsWhite":  "Tileset/Props/Flags/Flags_white.png",
    "flagsBlue":   "Tileset/Props/Flags/Flags_blue.png",
    "flagsBlack":  "Tileset/Props/Flags/Flags_black.png",
    "flagPole":    "Tileset/Props/Flags/Flags_pole.png",
    "ship2":       "Premade Ships/Premade Ship 2/PremadeShip2_Assembled.png",
    "ship2Shadow": "Premade Ships/Premade Ship 2/PremadeShip2_shiphulkshadow.png",
}


def fill_editor(base: pathlib.Path, port_path: pathlib.Path) -> None:
    if not EDITOR.exists():
        return
    html = EDITOR.read_text(encoding="utf-8")
    lines = []
    for name, rel in list(SHEETS.items()) + list(EXTRA.items()):
        try:
            path = find(base, rel)
        except SystemExit:
            print("  редактор: нема %s, пропускаю" % rel)
            continue
        lines.append('  %s: "%s",' % (name, data_url(path, "image/png")))
    block = "/* BUILTIN-BEGIN */\n" + "\n".join(lines) + "\n/* BUILTIN-END */"
    html = re.sub(r"/\* BUILTIN-BEGIN \*/.*?/\* BUILTIN-END \*/", lambda m: block,
                  html, flags=re.S)

    if port_path.exists():
        mk = "/* MARKUP-BEGIN */\n" + port_path.read_text(encoding="utf-8") + "\n/* MARKUP-END */"
        html = re.sub(r"/\* MARKUP-BEGIN \*/.*?/\* MARKUP-END \*/", lambda m: mk,
                      html, flags=re.S)
    EDITOR.write_text(html, encoding="utf-8")
    print("редактор:  %d аркушів, %.0f КБ" % (len(lines), EDITOR.stat().st_size / 1024))


if __name__ == "__main__":
    main()
