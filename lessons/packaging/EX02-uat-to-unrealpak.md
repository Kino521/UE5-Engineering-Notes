# Pak 分包实战 02 · 按下打包，谁把这 9 个字节写进了 Pak？

[← EX01](EX01-shared-asset-chunk-rules.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX03 →](EX03-cook-roots-and-dependencies.md)

**从 UAT 找到源文件、目标路径和 UnrealPak 响应文件**　｜　约 75 分钟，构建等待另计

## 01　把第 125 课的故事倒放一次

下午四点，发行问你能不能把登录页的 1 换成 2。你找到 `Content/PakLab/Version.txt`，改掉最后一位。打包成功，手机上还是 1。

[第 125 课](125-platform-file.md)从读者的角度发明了索引。今天把鼠标交给写入的人。假设你只拿到一个空的 `Game.pak` 和一份需求单，你需要向同事索取什么？

“把这个目录下的文件都装进去。”先试这句。你会连源贴图、测试图和上一次打出的包都装走。换台构建机，盘符也变了。难道客户端每次打开文件，都得知道今天是哪台机器值班？

你需要两列，**左边回答去哪里拿，右边回答玩家将用什么名字找**。先在纸上填一行。

~~~text
"D:/Lab/In/Version.txt" "../../../PakLab/Content/PakLab/Version.txt"
~~~

给左列换盘符，右列不动。玩家的请求不用改。给右列多加一层 `Test/`，原请求就可能失效，即使打进去的九个字节完全正确。这里项目名和 Content 下的实验目录都叫 PakLab，所以看到了两次。右列是本例的容器目标名，读清单时还要把挂载根和条目相对名拼回来。

## 02　为什么不能让 UnrealPak 自己扫描项目

给它一张源贴图，它该为哪种手机准备纹理？它怎么知道活动还没开放？假如全部塞进一个工具，每改一次 Android 目标格式，管理归档路径的同事也要跟着重写程序。

![文本从 Stage 进入 Pak，贴图先经 Cook。两条路径在装箱前汇合。](EX02-design.svg)

先看最容易漏掉的交点。`T_Frame` 由引擎针对目标平台处理。`Version.txt` 可以按普通文件交付。两者在收集待部署文件时才有机会出现在同一份响应文件里。给文本建一个资产标签，不能代替把文本列入部署输入。

| 你想改的东西 | 去哪里改 | 观察什么 |
| --- | --- | --- |
| 可执行程序 | Build / 目标配置 | 实际客户端二进制的构建号 |
| 贴图的目标平台表示 | Cook | 目标平台、Package、保存结果 |
| 普通文件随包交付 | Stage 的文件选择与路径映射 | 左列源路径、右列目标名 |
| 哪些条目一起写入容器 | 分组清单和写包参数 | 每个输出所用的响应文件 |
| 设备最终安装什么 | 平台包装、归档和部署 | 本次产物标识与设备读取结果 |

`Stage` 是准备部署内容的阶段。在下面这条实现路径中，它已经可以调用写包工具。若只在名为 `Package` 的函数里搜索，你反而会错过那次写入。

## 03　跟着一行清单走过两个进程

打开 `Source/Programs/AutomationTool/Scripts/`。**先调负责安排工作的 C# 进程**，再跟着它启动的原生工具。下表给的是定位顺序，跨进程处没有连续的 C++ 调用栈。

1. `BuildCookRun.Automation.cs` 的 `DoBuildCookRun`。看 `Project.Cook`、`Project.CopyBuildToStagingDirectory`、`Project.Package` 三个调用和本轮参数。某步可因参数跳过，进到函数不代表做了完整工作。
2. `CopyBuildToStagingDirectory.Automation.cs` 中搜索 `DoesChunkPakManifestExist`。普通新构建走到这里时，平台使用分包清单且能找到清单才走 `CreatePaksUsingChunkManifests`，另一条路是 `CreatePakUsingStagingManifest`。先关分包跑一遍更容易看清。
3. 在 `CreatePakResponseFileFromStagingManifest` 观察暂存文件与目标名。进 `CreatePaks`，再搜索 `WritePakResponseFile`、`RunUnrealPak`。记下本次 `PakList_*.txt` 和命令文件。多个输出可共用一次工具进程，要找到属于这个 Pak 的那行命令。
4. 另开调试会话，入口在 `Source/Programs/UnrealPak/Private/UnrealPak.cpp`。到 `Source/Developer/PakFileUtilities/Private/PakFileUtilities.cpp` 找 `ExecuteUnrealPak`，跟进 `ProcessPakFileSpecificCommandLine` 与 `CollectFilesToAdd`。对照 `Source` 和 `Dest`，再看文件排序与输出。最后回到[第 126 课](126-pak-format-index.md)的文件尾和索引。

别急着记函数名。把 C# 交出的那一行和 C++ 收到的那一行并排放好。跨进程的问题就能在两边各停一次。

## 04　用真正的 UnrealPak 做一次最小构建

只用自己新建的实验目录。PowerShell 中把第一行改成工具位置。以下示例只创建新文件，不依赖 UE 项目。`WriteAllBytes` 避免编辑器额外写入 BOM 或换行。

~~~powershell
$tool = 'D:\UE\Engine\Binaries\Win64\UnrealPak.exe'
$dir = (New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))).FullName
$src = Join-Path $dir 'Version.txt'
$rsp = Join-Path $dir 'one.rsp'
$pak = Join-Path $dir 'one.pak'
[IO.File]::WriteAllBytes($src, [Text.Encoding]::ASCII.GetBytes('Version=1'))
$row = '"{0}" "../../../PakLab/Content/PakLab/Version.txt"' -f $src
[IO.File]::WriteAllText($rsp, $row + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
& $tool $pak "-Create=$rsp"
if ($LASTEXITCODE -ne 0) { throw 'Create failed' }
& $tool $pak -List
if ($LASTEXITCODE -ne 0) { throw 'List failed' }
& $tool $pak -Extract (Join-Path $dir 'out')
if ($LASTEXITCODE -ne 0) { throw 'Extract failed' }
Get-ChildItem (Join-Path $dir 'out') -File -Recurse | Select-Object Name, Length
~~~

**A** 应该找到 9 字节。**B** 只把目标名的 `/Content/PakLab/` 改为 `/Content/Test/`，在新目录重跑。先猜 `-List` 会改变哪一列。只有一个条目时，变化可能全在 Mount Point 上，屏幕上的短文件名仍是 `Version.txt`。再恢复 A。

想直接验证正文，运行[跨三版的自动实验](build-lab/real_pak.py)。它对解出的文件逐字节比较。本次也跑过上面的单文件 PowerShell 对照。两轮分别列出 `../../../PakLab/Content/PakLab/` 和 `../../../PakLab/Content/Test/` 两个挂载根，解出的 `Version.txt` 都是 9 字节的 `Version=1`。

## 05　把它放回编辑器

在空白练习项目中把文本放入 `Content/PakLab/Text/`。Project Settings → Project → Packaging 中，把相对 Content 的 `PakLab/Text` 加入 **Additional Non-Asset Directories to Package**，检查 `DirectoriesToAlwaysStageAsUFS`。这一轮启用 Use Pak File，使用支持传统 Pak 的目标，按[实验环境说明](build-lab/README.md)核实 IoStore 与 Zen Store。用项目实际目录拼右列，多出来的 `Text/` 必须纳入读取路径。

若外部库要求普通操作系统文件路径，另做一轮 **Additional Non-Asset Directories to Copy**，核对 NonUFS 的实际暂存位置。平台可能再包装这些文件，仍要实测库能否打开。两组选项只选一组，避免同路径多来源干扰。

**收工题**　响应文件里已经有正确目标，设备仍读到 1，下一步改什么？先什么都别改。解出这一份成品看正文。成品是 1，回查左列和本轮输入。成品是 2，去查部署批次、[同名覆盖](128-mount-point-path-pak-order.md)及[业务缓存](134-pak-unmount-lifecycle.md)。

下一轮把这一行交给美术。她交回来的却是一张没有出现在任何响应文件中的贴图。我们需要回到写包之前。

---

**Epic 资料**　[打包阶段与 Chunk · 5.8](https://dev.epicgames.com/documentation/en-us/unreal-engine/packaging-your-project?application_version=5.8) · [BuildCookRun 流程 · 5.9](https://dev.epicgames.com/documentation/unreal-engine/build-operations-cooking-packaging-deploying-and-running-projects-in-unreal-engine?lang=en-US)

源码相对 `Engine/`，实现细节取自本地 UE 5.7.4 分支静态阅读。链接标注查阅时的文档版本。[验证范围与复现实验](build-lab/README.md)

[← EX01](EX01-shared-asset-chunk-rules.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX03 →](EX03-cook-roots-and-dependencies.md)
