# 给 Agent 的任务书 · 海市蜃楼之馆 Android 合集

**给使用者**　把这份 Markdown 发给能访问你电脑文件、运行 PowerShell 的 Agent，附上一句话即可。游戏留在本机，不用发给 Agent 服务或上传到 GitHub。

> 请按这份任务书，在我的 Windows 电脑上优先识别 Steam 版，把找到的作品做成一个中文 APK，校验后告诉我文件在哪。缺依赖先告诉我，暂时不要安装到手机。

只想制作外传时，把“找到的作品”换成“仅《纯真的安魂曲》”。只想检查环境时，写“只检测，不下载、不编译”。

---

## Agent 的执行目标

项目地址为 **https://github.com/reiqr/fata-morgana-android**。使用这个项目把用户已有的中文游戏资源打包为一个签名 APK，手机端无需另装引擎、选择文件或联网。请实际执行授权范围内的步骤，最后报告产物和验证结果。

只有用户要求制作安装包或执行本任务书时才开始构建。在仓库里处理其他开发任务时，阅读本文件不会触发下载、编译、安装或发布。以使用者本次指定的作品、目录和停止条件为准。

### 1. 找到工程

工作环境为 Windows x64。先检查当前工作区是否已有本项目，查找 `build.cmd`、`build.py`、`sources.py` 和 `AndroidManifest.xml`。已有工程请复用，保留本地修改、签名和已有成品。不要在游戏安装目录内工作。

如果只拿到本文件且没有工程，在用户允许的工作目录获取公开源码。已有同名目录时另选空目录，不要覆盖。

```powershell
git clone https://github.com/reiqr/fata-morgana-android.git
if ($LASTEXITCODE -ne 0) { throw '克隆失败，请检查路径和网络' }
Set-Location -LiteralPath .\fata-morgana-android
```

没有 Git 也可从[项目源码 ZIP](https://github.com/reiqr/fata-morgana-android/archive/refs/heads/main.zip) 解压。以下步骤都在含 `build.py` 的目录执行。先阅读本地 `README.md`。若只能访问云端、看不到使用者电脑，请说明需要在本地执行，不能据此判定游戏未安装。

### 2. 只读识别 Steam 和本地游戏

```powershell
.\build.cmd --check
```

这一步不下载、不签名、不编译。先看逐作来源和警告，再看退出码。缺少引擎依赖也会使检查失败，此时前面已列出的游戏仍可能有效。全部七作未装齐时也能制作子集。

| 编号 | 作品 | 构建 ID | 来源 |
| --- | --- | --- | --- |
| 1 | 海市蜃楼之馆 | `main` | Steam 303310 或本地 |
| 2 | 纯真的安魂曲（FD） | `requiem` | Steam 804700 或本地 |
| 3、4 | 人气投票 Ⅰ、Ⅱ | `ninki`、`ninki2` | 本地 |
| 5、6 | Oyabake Ⅰ、Ⅱ | `oyabake1`、`oyabake2` | 本地 |
| 7 | 胡萝卜蛋糕 | `vegetable` | 本地 |

- 默认优先读取 Steam 各库的安装清单，再从仓库上一级的 `Android资源` 补齐。只需本篇或 FD 时，不要求其他作品。番外可以单独构建。
- 未找到指定作品时，检查用户提供的 Steam 库或游戏目录。每部需要同版 `data.xp3`、`data_zh.xp3` 和完整的 `fonts/`。只有日文包或文件不匹配时，明确告诉用户缺哪一项。不要改名冒充中文包、修改原文件或另找游戏下载。
- 用户要求“全部已识别作品”时，按实际识别结果选择。明确指定的作品缺失时先报告，不要悄悄删减。多个副本有歧义时只询问需要核实的路径。

### 3. 准备缺少的依赖

复用已有工具和项目缓存。下载前说明缺少的软件及来源，取得使用者同意后再继续，已有明确授权的项目无需重复询问。不要替用户接受 Android SDK 许可。

- 缺 Python 3.11+ 时，`build.cmd` 可从 python.org 准备便携 Python 3.13.12。它随后会进入交互向导，若只准备环境，在作品选择处输入 `Q`。不要用连续的 `Y` 自动回答所有提示。
- 有 Python 后，用下面的命令选解释器。保持同一个 PowerShell 会话。只有缺少其他依赖时才执行 `--prepare`，该命令本身不会编译。
- 项目可按需准备 Microsoft OpenJDK 17、Google Android SDK Platform 34 与 Build Tools 34.0.0，以及 GitHub 上的 krkr2 v2.1.0、SDL 3.4.8 和 Voyevoda Atelier 移植脚本。下载或校验失败时报告具体组件，不跳过校验。

```powershell
$ErrorActionPreference = 'Stop'
$py = if (Test-Path -LiteralPath '.\upstream\tools\python\python.exe') {
    '.\upstream\tools\python\python.exe'
} else { 'python' }
& $py -B -X utf8 -c "import sys; print(sys.version); sys.exit(sys.version_info < (3,11))"
if ($LASTEXITCODE -ne 0) { throw '需要 Python 3.11 或更高版本' }
```

```powershell
& $py -B -X utf8 build.py --prepare
if ($LASTEXITCODE -ne 0) { throw '依赖准备未完成' }
```

### 4. 锁定作品与来源

下面以**只选 FD** 为例。执行前务必把 `$titles` 换成用户实际需要的 ID，按表格顺序填写，不重复。例如本篇和 FD 写成 `@('main', 'requiem')`。以下命令让检查、编译、校验使用完全相同的参数。

```powershell
$titles = @('requiem')
$roots = @()
# 如需指定位置，改为实际路径。例如下行同时使用 Steam 库与番外目录
# $roots = @('E:\SteamLibrary', 'D:\游戏\五个番外')
$selection = @()
foreach ($folder in $roots) { $selection += @('--source', $folder) }
$selection += @('--only') + $titles
& $py -B -X utf8 build.py --check @selection
if ($LASTEXITCODE -ne 0) { throw '选定作品或构建环境未通过检查' }
```

`$roots` 留空即自动发现。只要指定了一个目录，脚本就仅查显式给出的目录，因此混合来源时要列全。核对终端的“已选”行和实际路径。**用户要求只检查或等确认时，到这里停止。**

### 5. 构建并核验成品

先确认用户已授权编译。首次构建会在 `signing/` 生成私钥和口令。若要覆盖手机上已有的同包应用，先确认原 `collection.p12` 和 `pass.local` 都在本地且来自原构建。只检查文件是否齐全，不展示内容，不要求用户在聊天中发送。缺失时请用户在本地恢复，不能生成新签名冒充可覆盖升级的版本。

```powershell
$name = if ($titles.Count -eq 7) { 'collection.apk' } else { 'collection-' + ($titles -join '-') + '.apk' }
$apk = Join-Path (Get-Location) "out\$name"
if (Test-Path -LiteralPath $apk) {
    $backup = "$apk.$(Get-Date -Format yyyyMMdd-HHmmss).bak"
    [System.IO.File]::Copy($apk, $backup, $false)
    Write-Host "已备份同名旧包 $backup"
}
& $py -B -X utf8 build.py @selection
if ($LASTEXITCODE -ne 0) { throw '构建或签名失败，不能把旧包当成本次成品' }
& $py -B -X utf8 tests/integrity.py $apk @selection
if ($LASTEXITCODE -ne 0) { throw '资源完整性校验失败' }
Get-Item -LiteralPath $apk | Select-Object FullName, Length
```

正式包不要使用 `--debug` 或 `--quick`。构建脚本会调用 `apksigner verify`。完整性脚本开头打印 APK 路径、字节数与 SHA-256，随后检查作品清单、封面、资源哈希、两套原生库和 CRC。确认逐作均有 `checked`、两个架构均通过且最后为 `CRC OK`。不要用 Python 优化模式运行校验，断言会被禁用。

### 6. 交付给使用者

报告实际选中的作品、Steam Build ID（如有）、APK 绝对路径、文件大小、SHA-256、签名和资源校验结果。说明如何把 APK 复制到手机并打开，首次进入作品需等待资源准备。提醒用户单独备份本地签名文件。

未上机时明确写“未安装，未验证手机运行”。仅当使用者另行要求且确认目标设备后才可安装。避免卸载、清除数据、改变安全设置或在个人手机上运行会写入存档的自动化脚本。签名冲突时停止并报告。

构建任务到本地交付为止。不要上传 APK、游戏资源、签名、存档或个人路径，不要自动发布 Release 或推送代码。
