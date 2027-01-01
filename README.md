# 海市蜃楼之馆 · Android 合集

非官方 Android 移植工程。一个选集入口可启动本篇、《纯真的安魂曲》和五个番外。各作品独立保存进度与设置，支持触屏操作，适用于 ARM64 和 x86_64 设备。

## Windows 双击构建

1. 在 Steam 安装[本篇（303310）](https://store.steampowered.com/app/303310/)或[纯真的安魂曲（804700）](https://store.steampowered.com/app/804700/)，确保游戏目录有中文包和字体。也可使用自己有权使用的同版解压目录。五个番外需要另备。
2. 在 Windows x64 解压仓库，双击 `build.cmd`。脚本从 Steam 注册表、库配置和这两部作品的安装清单读取位置及 Build ID，优先使用 Steam 版，缺少的作品从项目旁的 `Android资源` 补齐。只读取源文件，不启动游戏、不复制整库、不改 Steam。
3. 核对显示的作品和路径。输入 `D` 可拖入目录、粘贴路径或按回车打开目录选择器，可多次添加。手动添加的有效资源替换同作品的自动识别结果。可选 Steam 客户端、库根目录、`steamapps`、`common`、单个游戏目录、五番外父目录或整理好的资源根目录。
4. 输入 `1` 仅本篇，`2` 仅 FD，`1 2` 合集，或任意已识别编号。回车选全部已识别作品，`Q` 退出。缺少依赖时先显示来源，确认后才下载。看到最终编译提示时按 `Y` 开始，直接回车取消。
5. 在 `out/` 取签名 APK。完整七作为 `collection.apk`，子集如 `collection-requiem.apk`。手机上只显示已打包的作品，资源内置，不另装引擎。不同组合使用同一包名，覆盖安装前先保存游戏，保留原来的签名文件。切换组合不会主动删除未选作品的私有目录。

**仅检查**可在项目目录运行 `.\build.cmd --check`，不下载、不签名、不编译。它检查已识别作品和现有依赖，未找到的作品会单独标明。检查全部七作时，请核对显示的已选列表。

## 支持的本地资源

每部作品需要同版 `data.xp3`、`data_zh.xp3` 和完整的 `fonts/`。脚本按 XP3 内部文件和中文脚本特征识别，检查中文主字体。压缩包需先自行解压。缺少中文包、仅日文版或结构不同的版本不能直接使用。不会下载游戏、汉化或存档。已实测 Steam FD Build 26614044 的资源识别，本篇采用本地中文资源验证，未实测当前 Steam 本篇安装。

可选的自动补齐目录位于仓库**上一级**，与仓库并列。只放准备打包的作品即可。

| 编号 | 作品 | 命令行 ID | 相对于 Android资源 的目录 |
| --- | --- | --- | --- |
| 1 | 本篇 | `main` | `main/` |
| 2 | 纯真的安魂曲 | `requiem` | `requiem/` |
| 3、4 | 人气投票 Ⅰ、Ⅱ | `ninki`、`ninki2` | `extras/Ninki/`、`extras/Ninki2/` |
| 5、6 | Oyabake Ⅰ、Ⅱ | `oyabake1`、`oyabake2` | `extras/Oyabake1/`、`extras/Oyabake2/` |
| 7 | 胡萝卜蛋糕 | `vegetable` | `extras/Vegetable/` |

## 命令行与依赖

双击入口优先复用 Python 3.11+、JDK 17 至 21 和 Android SDK Platform 34、Build Tools 34.0.0。可设置 `JAVA_HOME`、`ANDROID_HOME`。缺少时按需准备[便携 Python](https://www.python.org/downloads/release/python-31312/)、[Microsoft OpenJDK 17](https://learn.microsoft.com/java/openjdk/download) 和 [Google Android SDK](https://developer.android.com/studio#terms)。SDK 许可须本人确认。下载的工具放在 `upstream/tools/`，不改系统环境变量。依赖校验失败时会停止，请核对版本，勿覆盖签名或游戏原件。

以下命令在项目根目录执行。使用便携 Python 时将 `python` 换为 `.\upstream\tools\python\python.exe`。命令行不带 `--only` 构建时要求七作齐全。指定 `--source` 后仅查指定位置，可重复指定。下列检查、依赖准备、编译和校验均可单独执行。

```powershell
# 只准备依赖，按提示确认下载
python -X utf8 -B build.py --prepare

# 只检查指定 Steam 库中的 FD
python -X utf8 -B build.py --check --source "E:\SteamLibrary" --only requiem

# 直接构建 FD 和一个番外，并验证该组合
python -X utf8 -B build.py --only requiem ninki
python -X utf8 -B tests/integrity.py out/collection-requiem-ninki.apk --only requiem ninki

# 直接构建并校验完整七作
python -X utf8 -B build.py
python -X utf8 -B tests/integrity.py out/collection.apk
```

- 首次构建在 `signing/` 生成 `collection.p12` 和 `pass.local`，请单独安全备份。覆盖升级必须沿用原签名。仓库不包含这些文件、原游戏、字体或完整 APK。调试参数 `--debug --quick` 跳过资源池，仅用于已有同版私有资源的测试机。
- 引擎 APK 从 [krkr2 v2.1.0](https://github.com/2468785842/krkr2/releases/tag/v2.1.0) 获取，按固定 SHA-256 校验，打包未修改的 libkrkr2、libc++_shared 和 libomp。脚本从对应源码获取许可文件，从 [SDL release-3.4.8](https://github.com/libsdl-org/SDL/releases/tag/release-3.4.8) 获取 Android Java 接口和许可，按构建所需文件的路径及内容校验。
- `krkr2-fata/` 取自[本篇开源移植工程](https://github.com/voyevoda-atelier/the-house-in-fata-morgana/tree/f08883da69b858811e1bec17d20ac2b4ebaf5d05)。旧中文资源在 Override2 之后创建 KAG 窗口，因此触屏修正随 AfterInit2 加载。Windows 子窗口确认框通过 System.inform 接到 Android。独立 Java 宿主从本地资源池按需落盘，使用独立进程和作品私有目录运行。
- `tests/acceptance.py` 是 1280×720、240 dpi 的 FataLab 测试机专用交互脚本，只在一次性测试数据上运行，会写入各作第 1 格。需要 adb、NumPy、Pillow、FFmpeg。录屏与现场截图仅供本地检查。阶段为 init、restart、audio，作品 ID 见 xp3.py。输出若标记需复核，应查看真实截图、系统日志和存档，不能把脚本结束当作验收通过。
- `test-env/` 存放可重建的 Google 模拟器镜像、临时测试机及本地验收素材。模拟器需使用纯英文路径。音频测试用模拟器的 screenrecord 与本机 FFmpeg 读取录屏，不调用麦克风。
