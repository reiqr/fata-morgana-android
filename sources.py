"""Read only the two Steam manifests and supported Chinese XP3 installations."""
import os
import re
import struct
import zlib
from pathlib import Path
from xp3 import Archive, ROOT, TITLES

APPS = {"303310": "main", "804700": "requiem"}
LABELS = dict(zip(TITLES, ("本篇", "纯真的安魂曲 (FD)", "人气投票 Ⅰ", "人气投票 Ⅱ",
                          "Oyabake Ⅰ", "Oyabake Ⅱ", "胡萝卜蛋糕"), strict=True))
# Pairs of base archive markers and Chinese edition signatures. Directory names
# can change, especially when a user selects a loose copy without a manifest.
MARKERS = {
    "main": ("bgimage/2nd_01.jpg", "bgimage/オープニング.jpg"),
    "requiem": ("bgimage/fd_07b特殊.jpg", "bgimage/fd_オープニング.jpg"),
    "ninki": ("bgimage/人気1.jpg", "人気1"),
    "ninki2": ("bgimage/ninki_1.png", "ninki_1"),
    "oyabake1": ("sound/銃声.ogg", '"Oyabake!"'),
    "oyabake2": ("bgimage/見せられないよ.jpg", '"Oyabake!2"'),
    "vegetable": ("bgimage/事件現場.jpg", "胡萝卜蛋糕"),
}


def steam_roots():
    if os.name != "nt":
        return
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            yield Path(winreg.QueryValueEx(key, "SteamPath")[0])
    except FileNotFoundError:
        pass
    for var in ("ProgramFiles(x86)", "ProgramFiles"):
        if var in os.environ:
            yield Path(os.environ[var]) / "Steam"


def fields(path):
    # Quoted scalar keys in Steam's libraryfolders.vdf / appmanifest_*.acf.
    for key, value in re.findall(r'^[ \t]*"([^"\r\n]+)"[ \t]+"([^"\r\n]*)"', path.read_text("utf-8-sig"), re.M):
        yield key.lower(), value.replace("\\\\", "\\")


def steam_games(root, warnings):
    apps = root if root.name.lower() == "steamapps" else root / "steamapps"
    folders = [apps]
    vdf = apps / "libraryfolders.vdf"
    if vdf.is_file():
        for key, path in fields(vdf):
            if (key == "path" or key.isdigit()) and Path(path).is_absolute():
                folders.append(Path(path) / "steamapps")
    for folder in dict.fromkeys(folders):
        for appid, game in APPS.items():
            manifest = folder / f"appmanifest_{appid}.acf"
            if not manifest.is_file():
                continue
            try:
                meta = dict(fields(manifest))
            except (OSError, UnicodeError) as exc:
                warnings.append(f"{manifest} 无法读取 {exc}")
                continue
            name = meta.get("installdir", "")
            if (meta.get("appid") != appid or not name or name in (".", "..")
                    or any(c in name for c in "/\\:")):
                warnings.append(f"{manifest} 的 AppID 或安装路径无效")
                continue
            build = meta.get("buildid", "?")
            yield folder / "common" / name, game, f"Steam {appid} · Build {build}"


def files(base):
    yield base / "data.xp3"
    yield base / "data_zh.xp3"
    for f in sorted((base / "fonts").iterdir()):
        if f.is_file() and (f.suffix.lower() in {".ttf", ".otf", ".ttc", ".tft"}
                            or (f.suffix.lower() == ".txt" and
                                any(word in f.stem.lower() for word in ("license", "ofl")))):
            yield f


def identify(base):
    for name in ("data.xp3", "data_zh.xp3", "fonts/NotoSansCJKsc-Medium.ttf"):
        f = base / name
        if not f.is_file() or not f.stat().st_size:
            raise ValueError(f"缺少或为空 {name}，请检查简体中文资源")
    data, zh = (Archive(base / name) for name in ("data.xp3", "data_zh.xp3"))
    if "startup.tjs" not in data.index or "scenario/first.ks" not in zh.index:
        raise ValueError("缺少启动脚本或中文剧情")
    for key, (marker, signature) in MARKERS.items():
        if marker not in data.index:
            continue
        if key in ("main", "requiem"):
            match = signature in zh.index
        elif key in ("ninki", "ninki2"):
            match = signature in zh.text("scenario/scenario.ks").lower()
        else:
            match = signature in zh.text("system/config.tjs")
        if match:
            return key
    raise ValueError("不支持的作品版本，或中文包与本体不匹配")


def candidates(root, warnings):
    if not root.is_dir():
        warnings.append(f"目录不存在 {root}")
        return
    if root.name.lower() == "common" and root.parent.name.lower() == "steamapps":
        root = root.parent
    if root.name.lower() == "steamapps" or (root / "steamapps").is_dir():
        yield from steam_games(root, warnings)
        return
    if (root / "data.xp3").exists() or (root / "data_zh.xp3").exists():
        yield root, None, "手动指定"
        return
    for key, rel in TITLES.items():
        folder = root / rel
        if not folder.is_dir() and key not in APPS.values():
            folder = root / Path(rel).name
        if folder.is_dir():
            yield folder, key, "本地资源"


def discover(roots=()):
    """Explicit sources are isolated. Automatic mode prefers Steam to staged files."""
    warnings, found, seen = [], {}, set()
    if not roots:
        roots = [p for p in dict.fromkeys(steam_roots()) if p.is_dir()]
        if ROOT.is_dir():
            roots.append(ROOT)
    for root in roots:
        previous = len(warnings)
        try:
            choices = list(candidates(root, warnings))
        except (OSError, UnicodeError) as exc:
            warnings.append(f"{root} 无法读取目录或清单 {exc}")
            continue
        if not choices and len(warnings) == previous:
            warnings.append(f"{root} 未发现支持的安装目录")
        for base, expected, origin in choices:
            if base in seen or expected in found:
                continue
            seen.add(base)
            try:
                key = identify(base)
                if expected and expected != key:
                    raise ValueError(f"预期为 {LABELS[expected]}，实际为 {LABELS[key]}")
                found.setdefault(key, (base, origin))
            except (OSError, ValueError, struct.error, zlib.error, KeyError,
                    IndexError, OverflowError) as exc:
                warnings.append(f"{base} · {str(exc) or 'XP3 索引损坏'}")
    return {k: found[k] for k in TITLES if k in found}, warnings


def select(found, requested):
    keys = set(requested or found)
    missing = [LABELS[k] for k in TITLES if k in keys and k not in found]
    if missing:
        raise ValueError("缺少所选作品 " + "、".join(missing))
    if not keys:
        raise ValueError("没有可用作品。请指定 Steam 库、游戏安装目录或已整理的资源目录。")
    return {k: found[k][0] for k in TITLES if k in keys}


def cover(selected):
    for key in APPS.values():
        if key in selected:
            return Archive(selected[key] / "data_zh.xp3").read(MARKERS[key][1])
    # Extra-only editions use the publisher splash from the selected game.
    return Archive(next(iter(selected.values())) / "data.xp3").read("bgimage/novelogo.jpg")
