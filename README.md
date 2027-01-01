<img src="res/drawable-nodpi/morgana_cover.png" align="right" width="112" alt="海市蜃楼之馆合集图标，黑白双影">

# 海市蜃楼之馆 · Android 合集

**The House in Fata Morgana** · 非官方简体中文移植工程

**交给 Agent 制作**　把 [AGENTS.md](AGENTS.md)（[纯文本](https://raw.githubusercontent.com/reiqr/fata-morgana-android/main/AGENTS.md)）发给能在你电脑上运行 PowerShell 的 Agent，告诉它想要哪些作品。只做外传时可以说“请按任务书识别 Steam 版 FD，只制作并校验 FD 的 APK，先不要装到手机。”

用 Windows 上已有的游戏文件，制作一份可离线游玩的 Android 安装包。可以只装本篇、只装《纯真的安魂曲》（FD），也可以把本篇、FD 和五个番外放进同一个 APK。手机端内置引擎和所选资源，各作品分别保存进度、已读记录与设置。

[快速开始](#快速开始) · [作品与资源](#作品与资源) · [安装与游玩](#安装与游玩) · [常见问题](#常见问题) · [命令行](#命令行) · [验证范围](#验证范围)

> 仓库提供移植代码和构建工具。游戏本体、中文资源、字体、签名密钥和完整 APK 需在本地准备或生成。请使用自己有权使用的游戏文件，勿公开分发含原作资源的安装包。

## 快速开始

**已经在 Steam 安装了 FD？** 在 Windows 上解压本项目，双击 [`build.cmd`](build.cmd)，确认列表第 2 项指向你的 Steam 安装目录，输入 `2` 并回车。按提示确认依赖和编译后，在 `out\collection-requiem.apk` 取安装包。整个过程无需准备本篇。

| 环境 | 要求 |
| --- | --- |
| 构建电脑 | Windows x64。首次补齐缺少的工具或引擎依赖时需要联网 |
| 游戏文件 | 至少一部受支持的中文 PC 版，已安装或解压到本地 |
| 手机或平板 | Android 9 及以上，ARM64 或 x86_64，支持 Vulkan 1.1 及引擎所需的图形功能 |
| 可用空间 | 七作版建议手机预留至少 6 GB。电脑也要为构建中间文件和成品预留数 GB |

### 第一次构建

1. 从 GitHub 的 **Code → Download ZIP** 下载源码并完整解压，或克隆仓库。在能看到 `build.cmd` 和 `AndroidManifest.xml` 的目录中操作。
2. 双击 **`build.cmd`**。程序会从 Steam 的库配置和安装清单查找本篇与 FD，列出作品、来源、Build ID 和路径。若同一作品有多个副本，请核对实际选中的目录。
3. 缺少作品时输入 **`D`**。可以粘贴或拖入目录，也可以直接按回车打开文件夹选择器。重复添加可组合不同位置的作品，后添加的有效目录会替换同一作品的自动识别结果。
4. 输入作品编号，多个编号用空格分隔。**直接回车会选择当前识别到的全部作品**。需要退出时输入 `Q`。
5. 脚本优先复用已有工具。缺少依赖时会列出下载来源，确认后才下载。若需要 Android SDK，请阅读并自行确认许可。看到“现在开始编译 APK？”时输入 `Y`，直接回车则取消编译。

| 想制作的版本 | 输入 | 在 `out\` 中生成的文件 |
| --- | --- | --- |
| 仅本篇 | `1` | `collection-main.apk` |
| 仅 FD | `2` | `collection-requiem.apk` |
| 本篇和 FD | `1 2` | `collection-main-requiem.apk` |
| 两部人气投票 | `3 4` | `collection-ninki-ninki2.apk` |
| 完整七作 | `1 2 3 4 5 6 7` | `collection.apk` |

想先看看识别结果，可以在项目目录打开 PowerShell 运行 `.\build.cmd --check`。这条命令只检查现有资源和依赖，不下载、不编译、不签名。若本机没有可用的 Python，双击入口会提示是否准备便携版。

## 作品与资源

Steam 版会优先从各个游戏库读取。脚本直接读取原目录，不启动游戏、不修改 Steam 文件，也不需要把整个游戏复制进仓库。没有在 Steam 找到的作品，可以从本地目录补齐。

| 编号 | 作品 | 命令行 ID | 自动识别来源 | 可选的本地相对路径 |
| --- | --- | --- | --- | --- |
| 1 | 海市蜃楼之馆 | `main` | [Steam 303310](https://store.steampowered.com/app/303310/) | `main/` |
| 2 | 纯真的安魂曲 · A Requiem for Innocence | `requiem` | [Steam 804700](https://store.steampowered.com/app/804700/) | `requiem/` |
| 3 | 人气投票 Ⅰ | `ninki` | 本地 | `extras/Ninki/` |
| 4 | 人气投票 Ⅱ | `ninki2` | 本地 | `extras/Ninki2/` |
| 5 | Oyabake Ⅰ | `oyabake1` | 本地 | `extras/Oyabake1/` |
| 6 | Oyabake Ⅱ | `oyabake2` | 本地 | `extras/Oyabake2/` |
| 7 | 胡萝卜蛋糕 | `vegetable` | 本地 | `extras/Vegetable/` |

**手动选择时，选到哪一层？** 单部作品请选择能同时看到以下三个项目的目录。也可以选择 Steam 客户端目录、库根目录、`steamapps`、`common`，或者包含上述五个番外子目录的文件夹。

```text
游戏安装目录/
├── data.xp3
├── data_zh.xp3
└── fonts/
    ├── NotoSansCJKsc-Medium.ttf
    └── …原版附带的其他字体和许可文件
```

本体与中文包应来自同一版本，保留完整的 `fonts/`。脚本会检查 XP3 内部文件和中文脚本特征。只有日文原版、中文包缺失或资源结构不同的版本，不能靠改文件名直接使用。

<details>
<summary>希望每次启动都自动带上本地番外？</summary>

在仓库旁边新建 `Android资源`，与项目目录同级。按上表的相对路径放入自己已有的作品，未拥有的作品可以省略。使用 Steam 本篇和 FD 时，只需准备 `extras/`。

```text
工作目录/
├── fata-morgana-android/
│   ├── build.cmd
│   └── build.py
└── Android资源/
    └── extras/
        ├── Ninki/
        ├── Ninki2/
        ├── Oyabake1/
        ├── Oyabake2/
        └── Vegetable/
```

</details>

## 安装与游玩

把生成的 APK 复制到手机，用系统安装程序打开。启动后从选集点击作品，首次进入时等待资源准备完成。之后游玩无需 Steam 客户端、外置引擎或单独的数据包。

| 操作 | 方法 |
| --- | --- |
| 开始与继续 | 本篇和人气投票 Ⅰ 在标题页选“推开『馆』的门扉”或“追溯记忆”。FD 选择 A Requiem for Innocence 或 Load。其余番外进入正文后可读档 |
| 推进与选择 | 轻触画面中部推进，出现选项时直接点选。部分开场与转场需等待 |
| 隐藏或恢复对话框 | 正文中使用系统返回键 |
| 存档、读档、设置 | 等文字显示完并停下来，点右侧按钮。空间不足时从右上角“菜单”打开 |
| 快进 | 宽屏右下角长按，松开停止。会跳过未读文字 |
| 切换作品 | 先手动存档，再从右上角返回选集。金色菱形只标记上次打开的作品 |

### 保留进度与覆盖更新

所有组合共用包名 `local.morgana.collection`。同一签名的不同组合会覆盖安装，手机上只显示新包内包含的作品。存档目录按固定作品 ID 区分，选集顺序变化不影响目录对应关系。当前没有 Steam 云同步或成就。

> **首次构建后，请将 `signing/collection.p12` 和 `signing/pass.local` 一起安全备份。** 换电脑或重新克隆后，在编译前把两份文件恢复到原位置。新生成的密钥无法覆盖旧签名。若系统提示签名冲突，请先停下核对，卸载或清除应用数据会删除本地存档。

## 常见问题

**Steam 已安装，但显示“未找到”**

先看列表上方的具体提示。在 Steam 中打开游戏的本地文件位置，用 `D` 指定该目录。确认有 `data_zh.xp3` 和中文字体。压缩包需先解压。若提示本体与中文包不匹配，请检查版本。

**为什么提示依赖校验失败？**

已有文件与项目指定的版本或校验值不一致时，脚本会停止。核对提示中的文件和下方依赖来源。手工放入的上游源码也必须对应指定版本。不要删除 `signing/` 或游戏目录。

**安装包已有 1 GB 多，为什么手机还需要额外空间？**

APK 保存了去重后的资源。首次打开每部作品时，程序还会在应用专属目录中准备该作的文件。以本地 v1.0.2 七作版为例，APK 约 1.66 GiB，七作全部打开后合计约 3.7 GiB，安装时还需临时空间。

**为什么正文里的存档按钮暂时不能用？**

标题页请使用游戏自己的菜单。正文中先关闭历史记录、恢复对话框、停止快进或自动播放，等待文字显示完毕。部分演出期间原作不允许存档。

## 命令行

以下命令在仓库根目录执行。使用项目内便携版时，把 `python` 换成 `.\upstream\tools\python\python.exe`。普通构建命令会直接开始编译，需要交互确认时使用 `--wizard`。

```powershell
# 只准备依赖，按提示确认下载
python -B -X utf8 build.py --prepare

# 离线检查指定 Steam 库里的 FD
python -B -X utf8 build.py --check --source "E:\SteamLibrary" --only requiem

# 从自动识别的来源构建本篇和 FD，并校验成品
python -B -X utf8 build.py --only main requiem
python -B -X utf8 tests/integrity.py out/collection-main-requiem.apk --only main requiem

# 构建并校验全部七作
python -B -X utf8 build.py
python -B -X utf8 tests/integrity.py out/collection.apk
```

- `--source` 可重复指定。显式指定后只查这些位置。校验时请沿用构建时的资源目录和作品 ID。
- `--only` 选择要打包的作品。普通命令行构建省略它时要求七作齐全，交互向导回车则选择当前已识别的作品。
- `--debug --quick` 会跳过游戏资源池，仅供已准备好相同资源的测试机调试，不能作为独立安装包交付。

<details>
<summary>工具链、上游项目与代码入口</summary>

构建工具优先复用 Python 3.11+、JDK 17 至 21、Android SDK Platform 34 和 Build Tools 34.0.0。可通过 `JAVA_HOME` 和 `ANDROID_HOME` 指定已有环境。按需准备的工具放在 `upstream/tools/`，不修改系统环境变量。

| 来源 | 用途 |
| --- | --- |
| [Python 3.13.12](https://www.python.org/downloads/release/python-31312/) · [Microsoft OpenJDK 17](https://learn.microsoft.com/java/openjdk/download) · [Google Android SDK](https://developer.android.com/studio#terms) | Windows 构建、对齐与签名 |
| [krkr2 v2.1.0](https://github.com/2468785842/krkr2/releases/tag/v2.1.0) | 校验两个架构的上游 APK，提取原生库并附带许可文件 |
| [SDL 3.4.8](https://github.com/libsdl-org/SDL/releases/tag/release-3.4.8) | Android Java 接口 |
| [Voyevoda Atelier 的本篇移植](https://github.com/voyevoda-atelier/the-house-in-fata-morgana/tree/f08883da69b858811e1bec17d20ac2b4ebaf5d05) | 触屏菜单适配。针对中文版本的窗口创建时机，在 AfterInit2 阶段加载 |

[资源识别](sources.py) · [XP3 读取](xp3.py) · [依赖与校验值](dependencies.py) · [构建与签名](build.py) · [选集界面](src/CollectionActivity.java) · [资源准备](src/Library.java) · [游戏进程与按键](src/GameActivity.java) · [游戏内菜单](support/Controls.tjs)

</details>

## 验证范围

| 项目 | 实际结果 |
| --- | --- |
| Steam 识别 | 在 Windows 上从另一块盘的 Steam 库识别到 FD，Build ID 为 `26614044`。本篇用本地中文版验证，未实测当前 Steam 本篇安装 |
| 资源与构建向导 | 混合读取 Steam FD、本地本篇和五个番外。与已有 v1.0.2 APK 逐项核对，82 个资源文件、封面和两套原生库一致。用本地缓存模拟了上游依赖准备，未验证全新电脑上的完整联网下载 |
| 可选作品构建 | 已检查 127 种非空组合的选择与排序，使用模拟资源验证子集清单和去重。尚未用新版脚本编译 APK 或在手机上验证动态选集 |
| 之前的七作版本 | Android 11、13 模拟器上做过七作运行检查，Android 13 上检查过中文、触控、存读档和重启恢复等。v1.0.2 已在 Redmi K70 上核验安装，未完成全篇通关测试 |

开发者可运行 `python -B -X utf8 tests/test_import.py` 做离线导入测试。[`tests/acceptance.py`](tests/acceptance.py) 按七作完整布局和专用模拟器坐标操作，会写入存档，请勿在日常使用的手机上运行。
