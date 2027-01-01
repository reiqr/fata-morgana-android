"""Project-local Windows build tools and pinned upstream inputs. No downloads on import."""
import hashlib
import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
from urllib.request import urlopen

UP = Path("upstream")
TOOLS = UP / "tools"
SDL = UP / "SDL-release-3.4.8"
JAVA_SRC = "android-project/app/src/main/java/org/libsdl/app"
BT = Path("build-tools/34.0.0")
PLATFORM = Path("platforms/android-34")
KRKR = "https://github.com/2468785842/krkr2/releases/download/v2.1.0/"
ENGINE = {
    "arm64-v8a": "572486b2cf78400452d7c95a92e5775067a96b39d61b04b80610b7e21a104774",
    "x86_64": "369c42e37f39938c212988269b3149bc5c7f8be93a136cca4443078fdaf1b3f8",
}
# Verify the actual inputs (including names), independent of Git's CRLF checkout.
SOURCES = {
    UP / "source": ("2468785842/krkr2", "45d2ce21d6c155cf4a9602d2dcf49d69add8f705",
                    ("LICENSE", "licenses/"),
                    "2c7400bcb7932b246fc621c84dc3fb9e6378719f9925a1c1de369fd310aeddaa"),
    Path("krkr2-fata"): ("voyevoda-atelier/the-house-in-fata-morgana",
                         "f08883da69b858811e1bec17d20ac2b4ebaf5d05",
                         ("LICENSE", "tools/port/fata/Override2.tjs"),
                         "352d86aae9b6cdbd54ef1f63f72a8931b2fc952d39ec6aa502ac537bfcffbc5b"),
    SDL: ("libsdl-org/SDL", "refs/tags/release-3.4.8", ("LICENSE.txt", JAVA_SRC + "/"),
          "4f12732dec54903bd41bf4d7c4a6b50526c58c07005419d35239e5fb2244eb97"),
}
GOOGLE = "https://dl.google.com/android/repository/"
# Google repository2-1.xml publishes SHA-1 for these exact Windows SDK archives.
SDK_ZIPS = {
    BT: ("build-tools_r34-windows.zip", "62cfde1b6fcc3ad12a4d2ba1b537e752768bfd47"),
    PLATFORM: ("platform-34-ext7_r03.zip", "1f2e9478d6a7601425ceaa553311dc43191f103d"),
}


def sha(path, algorithm="sha256"):
    with path.open("rb") as f:
        return hashlib.file_digest(f, algorithm).hexdigest()


def fingerprint(root, paths):
    items = []
    for entry in paths:
        p = root / entry
        items.extend((f for f in p.rglob("*") if f.is_file()) if entry.endswith("/") else [p])
    h = hashlib.sha256()
    for f in sorted(items, key=lambda f: f.relative_to(root).as_posix()):
        data = f.read_bytes().replace(b"\r\n", b"\n")
        h.update(f.relative_to(root).as_posix().encode() + b"\0" + hashlib.sha256(data).digest())
    return h.hexdigest()


def jdk():
    roots = [TOOLS / "jdk"]
    if os.getenv("JAVA_HOME"):
        roots.append(Path(os.environ["JAVA_HOME"]))
    if exe := shutil.which("javac.exe"):
        roots.append(Path(exe).resolve().parent.parent)
    for p in roots:
        if (p / "release").is_file() and all((p / "bin" / (name + ".exe")).is_file()
                                             for name in ("javac", "java", "jar", "keytool")):
            version = re.search(r'JAVA_VERSION="(\d+)', (p / "release").read_text("utf8"))
            if version and 17 <= int(version[1]) <= 21:
                return p.resolve()


def sdk():
    roots = [TOOLS / "sdk"]
    roots.extend(Path(os.environ[name]) for name in ("ANDROID_HOME", "ANDROID_SDK_ROOT") if os.getenv(name))
    if os.getenv("LOCALAPPDATA"):
        roots.append(Path(os.environ["LOCALAPPDATA"]) / "Android/Sdk")
    for p in roots:
        if (p / PLATFORM / "android.jar").is_file() and all((p / BT / f).is_file() for f in
                ("aapt2.exe", "zipalign.exe", "apksigner.bat", "d8.bat", "lib/d8.jar", "lib/apksigner.jar")):
            return p.resolve()


def missing():
    result = []
    if not jdk():
        result.append(TOOLS / "jdk")
    if not sdk():
        result.extend(TOOLS / "sdk" / p for p in SDK_ZIPS if not (TOOLS / "sdk" / p).exists())
        if all((TOOLS / "sdk" / p).exists() for p in SDK_ZIPS):
            raise ValueError("项目内 SDK 不完整，请检查 upstream/tools/sdk")
    for abi, digest in ENGINE.items():
        apk = UP / f"krkr2-2.1.0-android-{abi}.apk"
        if not apk.exists():
            result.append(apk)
        elif sha(apk) != digest:
            raise ValueError(f"{apk} SHA-256 不匹配，已停止")
    for dest, (_, _, paths, digest) in SOURCES.items():
        if not dest.exists():
            result.append(dest)
        elif fingerprint(dest, paths) != digest:
            raise ValueError(f"{dest} 源码或许可文件校验失败，保留现有文件，请核对版本")
    return result


def download(url, target, digest):
    print("下载", url, flush=True)
    with urlopen(url, timeout=90) as response, target.open("wb") as output:
        shutil.copyfileobj(response, output, 1024 * 1024)
    if digest and sha(target, "sha1" if len(digest) == 40 else "sha256") != digest:
        raise ValueError(f"下载校验失败 {url}")


def unpack(archive, root, paths=None):
    # Each archive has one top-level folder. Never extract links or absolute paths.
    with zipfile.ZipFile(archive) as z:
        for entry in z.infolist():
            name = entry.filename.partition("/")[2]
            if not name or entry.is_dir():
                continue
            if paths and not any(name == p or (p.endswith("/") and name.startswith(p)) for p in paths):
                continue
            if "\\" in name or ":" in name or any(part in ("", ".", "..") for part in name.split("/")):
                raise ValueError("压缩包中有无效路径")
            dest = root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(entry) as src, dest.open("xb") as out:
                shutil.copyfileobj(src, out)


def install(dest):
    if dest.exists():
        raise ValueError(f"保留已有目录 {dest}，请核对工具链版本和完整性")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        archive, stage = Path(tmp) / "download", Path(tmp) / "ready"
        if dest.suffix == ".apk":
            abi = next(a for a in ENGINE if dest.name.endswith(a + ".apk"))
            download(KRKR + dest.name, stage, ENGINE[abi])
        elif dest in SOURCES:
            repo, rev, paths, digest = SOURCES[dest]
            download(f"https://codeload.github.com/{repo}/zip/{rev}", archive, None)
            unpack(archive, stage, paths)
            if fingerprint(stage, paths) != digest:
                raise ValueError(f"{repo} 依赖校验失败")
        elif dest == TOOLS / "jdk":
            url = "https://aka.ms/download-jdk/microsoft-jdk-17-windows-x64.zip"
            with urlopen(url + ".sha256sum.txt", timeout=30) as r:
                digest = r.read(256).decode("ascii").split()[0]
            if not re.fullmatch("[a-fA-F0-9]{64}", digest):
                raise ValueError("Microsoft JDK 校验清单异常")
            download(url, archive, digest.lower())
            unpack(archive, stage)
        else:
            package, digest = SDK_ZIPS[dest.relative_to(TOOLS / "sdk")]
            download(GOOGLE + package, archive, digest)
            unpack(archive, stage)
        stage.rename(dest)


def prepare(allow_download):
    needed = missing()
    if needed:
        print("缺少依赖", ", ".join(map(str, needed)))
        if not allow_download:
            raise ValueError("请运行 python -B -X utf8 build.py --prepare 准备依赖")
        print("仅下载缺少的项目到当前工程。GitHub 提供 krkr2、SDL、Fata 移植脚本与许可文件。")
        if TOOLS / "jdk" in needed:
            print("Microsoft 提供 OpenJDK 17 (Windows x64)。")
        if any(p.is_relative_to(TOOLS / "sdk") for p in needed):
            print("Google 提供 Android SDK Platform 34 和 Build Tools 34.0.0。")
            print("请先阅读 https://developer.android.com/studio#terms")
            if input("是否接受 Android SDK 许可协议？[y/N] ").lower() != "y":
                raise ValueError("未接受 SDK 许可，未下载")
        if input("是否下载上述缺少的依赖？[y/N] ").lower() != "y":
            raise ValueError("已取消下载")
        for dest in needed:
            install(dest)
        if pending := missing():
            raise ValueError(f"仍缺少依赖 {pending}")
    home = jdk()
    os.environ["JAVA_HOME"] = str(home)
    os.environ["PATH"] = str(home / "bin") + os.pathsep + os.environ["PATH"]
    android = sdk()
    print("已校验引擎依赖。JDK", home, "Android SDK", android)
    return android
