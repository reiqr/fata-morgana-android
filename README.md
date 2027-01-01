# 海市蜃楼之馆 · Android 合集

非官方 Android 移植工程。一个选集入口可启动本篇、《纯真的安魂曲》和五个番外。各作品独立保存进度与设置，支持触屏操作，适用于 ARM64 和 x86_64 设备。

## 准备本地资源

仓库包含 Android 宿主、图标、适配脚本、构建和测试代码。原游戏、字体、引擎依赖、签名密钥及完整 APK 均留在本地。请使用自己有权使用的游戏资源。

在仓库根目录的**上一级**创建 `Android资源`。在下列每个作品目录中放入对应的 `data.xp3`、`data_zh.xp3` 和 `fonts/`。保留文件名与目录大小写。

| 作品 | 相对于 Android资源 的目录 |
| --- | --- |
| 本篇 | `main/` |
| 纯真的安魂曲 | `requiem/` |
| 人气投票 Ⅰ、Ⅱ | `extras/Ninki/`、`extras/Ninki2/` |
| Oyabake Ⅰ、Ⅱ | `extras/Oyabake1/`、`extras/Oyabake2/` |
| 胡萝卜蛋糕 | `extras/Vegetable/` |

## 构建与校验

先按下方列出的版本将依赖放到仓库内的 `upstream/` 和 `krkr2-fata/`。首次构建会在 `signing/` 生成本地签名。更新已有安装时，请先恢复原签名文件，否则新生成的密钥无法用于覆盖升级。

在此目录使用 Windows、JDK 17、Python 3.11+ 和 Android SDK Platform 34、Build Tools 34.0.0。设置 ANDROID_HOME 和 JAVA_HOME，确保 javac、jar、keytool 可用。脚本不会改写上一级的 Android资源 或 Steam 游戏库。

```powershell
python -X utf8 -B build.py
python -X utf8 -B tests/integrity.py out/collection.apk
```

- `build.py` 用 aapt2、javac、D8、zipalign、apksigner 构建独立 APK。正式包输出到 `out/collection.apk`。保留本地 `signing/` 的私钥与口令以便覆盖升级，勿外传。调试参数 `--debug --only main` 只打入所选作品，`--debug --quick` 只用于已有同版私有资源的测试机，两者均不交付。
- `upstream/` 中的两个原生库来源包和 SHA256SUMS.txt 取自 [krkr2 v2.1.0](https://github.com/2468785842/krkr2/releases/tag/v2.1.0)。使用未修改的 libkrkr2、libc++_shared、libomp，源代码参考副本在 `upstream/source`。SDL Java 接口来自 [SDL release-3.4.8](https://github.com/libsdl-org/SDL/releases/tag/release-3.4.8)，路径为 `upstream/SDL-release-3.4.8/android-project/app/src/main/java/org/libsdl/app`。
- `krkr2-fata/` 取自[本篇开源移植工程](https://github.com/voyevoda-atelier/the-house-in-fata-morgana/tree/f08883da69b858811e1bec17d20ac2b4ebaf5d05)。旧中文资源在 Override2 之后创建 KAG 窗口，因此触屏修正随 AfterInit2 加载。Windows 子窗口确认框通过 System.inform 接到 Android。独立 Java 宿主从本地资源池按需落盘，使用独立进程和作品私有目录运行。
- `tests/acceptance.py` 是 1280×720、240 dpi 的 FataLab 测试机专用交互脚本，只在一次性测试数据上运行，会写入各作第 1 格。需要 adb、NumPy、Pillow、FFmpeg。录屏与现场截图仅供本地检查。阶段为 init、restart、audio，作品 ID 见 xp3.py。输出若标记需复核，应查看真实截图、系统日志和存档，不能把脚本结束当作验收通过。
- `test-env/` 存放可重建的 Google 模拟器镜像、临时测试机及本地验收素材。模拟器需使用纯英文路径。音频测试用模拟器的 screenrecord 与本机 FFmpeg 读取录屏，不调用麦克风。
