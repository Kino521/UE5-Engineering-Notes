# EX02　大厅里一个小按钮，怎么让玩家多下了 20 MB？

策划想在游戏大厅右下角加一个「雪山集市」按钮。点进去，整屏都是雪山、灯笼和小木屋。

美术给了一张很漂亮的海报。你把它拖进大厅的 Image 控件，把按钮宽度从 300 调到 96，跑起来正好。

第二天测试来找你。**「我连活动都没点，怎么安装游戏就多下了 20 MB？」**

[下载「雪山集市」试玩一下](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/poster-lab.html)。用浏览器打开下载好的文件。第一关先点 B，再点 C，注意右下角的按钮。

![三次新安装。A 和 C 的按钮看起来一样，下载量分别是 60 MB 和 40.2 MB。B 只下了 40 MB，按钮上缺图。](fair-lobby.svg)

## 你把什么改小了？

点开大厅蓝图 `W_Lobby`，找到这个 Image。先别看宽度，看 Brush 里填的是哪张图。

里面还写着 `T_Poster`。把控件从 300 缩到 96，改变的是画到屏幕上的大小。打包时，UE 看到大厅仍要用那张大海报。假设游戏要求断网也能显示大厅，又没有备用图，你就得让玩家提前拿到它。

现在试试 B。你把大图挪到活动包，第一次进大厅时手机上还没有它。按钮该画什么？这就是中间那张空白图的来历。

**C 只多做了一张缩略图。** 大厅用 `T_Thumb`。玩家点进集市，游戏再下载大图，交给活动页 `W_Fair`。回到大厅检查，默认 Brush、预加载列表和别的控件里都不能偷偷留着大图。

这道题假设大厅 40 MB、大图 20 MB、小图 0.2 MB，忽略压缩。只进大厅的人少下 19.8 MB。真正进了活动的人一共下 60.2 MB，比原来多下了 0.2 MB。换来的好处是，所有人都能早点进大厅。

## 按下打包，谁把海报写进去？

[第 125 课](125-platform-file.md)从游戏读文件讲起。今天把问题倒过来。游戏按名字找海报，**谁负责把这个名字和图片放在一起？**

1. **先做出手机能用的图。** 编辑器里导入的贴图需要按目标平台处理。UE 把这道工序叫 Cook。
2. **再列好清单。** UE 的自动化工具 UAT 安排构建。在 Stage 这一步，它整理出文件从哪儿拿、装好以后该叫什么。
3. **最后写 Pak。** 走传统 Pak 这条路时，UnrealPak 按清单把文件写进去，另写一份索引。以后游戏拿着名字就能找到内容。

假设最终包里没有海报。先去看打包时交出去的清单。要是上面根本没写海报，重跑十遍写包工具也没用。[下一课](EX03-cook-roots-and-dependencies.md)就查这件事。

<details>
<summary>想亲手打一个 Pak？用这张夜景图就够了</summary>

先把写包这一步单独拿出来试。用仓库里的[蓝色夜景](build-lab/art/night.svg)当普通文件，暂时不需要 UE 项目。拿到仓库副本后，在 [build-lab](build-lab/README.md) 文件夹里打开 PowerShell，填入自己机器上的工具路径。

~~~powershell
$tool = 'D:\UE\Engine\Binaries\Win64\UnrealPak.exe'
python real_pak.py $tool
~~~

打开输出的 `PakLab-…` 目录。先看 `base.rsp`，找到类似下面的一行。左边是练习脚本把夜景图复制到的位置，右边是游戏以后查找它的名字。

~~~text
"D:/练习目录/base/Poster.svg" "../../../PakLab/Content/Fair/Poster.svg"
~~~

再到这个输出目录执行下面的命令。把列表中的挂载根和条目相对名合起来，和右边那列对照。最后打开 `base-extracted` 下面的 `Poster.svg`，确认看到蓝色夜景。其余三个包留到 [EX08](EX08-generate-patch.md)。

~~~powershell
& $tool (Resolve-Path -LiteralPath '.\base.pak').Path -List
~~~

![普通文件可以按目录收集，导入的贴图要先 Cook。图示为项目中的传统 Pak 流程。](EX02-design.svg)

图中上路是项目把普通文件作为 UFS 内容收进包时的做法。练习脚本直接给 UnrealPak 清单，跳过了 UAT。下路才是游戏里导入的 `UTexture2D`。把 SVG 塞进 Pak 并不会自动得到一个能被 UMG 加载的贴图资产。

回到练习项目，在 Project Settings → Packaging 勾选 **Use Pak File**，选用支持传统 Pak 的文件输出，关掉 **Use Io Store** 和不兼容的 Zen Cook 输出。先关分包做一次完整 Development 构建。拿本次日志中的 `PakList_*.txt` 搜索 `T_Poster`，再查成品。启用了 IoStore 的项目见 [EX10](EX10-iostore-patch.md)。

</details>

<details>
<summary>想跟源码？在 UAT 交出清单和 UnrealPak 收到清单时各停一次</summary>

打开 `Source/Programs/AutomationTool/Scripts/`。**先调负责安排工作的 C# 进程**，再跟着它启动的原生工具。下表给的是定位顺序，跨进程处没有连续的 C++ 调用栈。

1. `BuildCookRun.Automation.cs` 的 `DoBuildCookRun`。看 `Project.Cook`、`Project.CopyBuildToStagingDirectory`、`Project.Package` 三个调用和本轮参数。某步可因参数跳过，进到函数不代表做了完整工作。
2. `CopyBuildToStagingDirectory.Automation.cs` 中搜索 `DoesChunkPakManifestExist`。普通新构建走到这里时，平台使用分包清单且能找到清单才走 `CreatePaksUsingChunkManifests`，另一条路是 `CreatePakUsingStagingManifest`。先关分包跑一遍更容易看清。
3. 在 `CreatePakResponseFileFromStagingManifest` 观察暂存文件与目标名。进 `CreatePaks`，再搜索 `WritePakResponseFile`、`RunUnrealPak`。记下本次 `PakList_*.txt` 和命令文件。多个输出可共用一次工具进程，要找到属于这个 Pak 的那行命令。
4. 另开调试会话，入口在 `Source/Programs/UnrealPak/Private/UnrealPak.cpp`。到 `Source/Developer/PakFileUtilities/Private/PakFileUtilities.cpp` 找 `ExecuteUnrealPak`，跟进 `ProcessPakFileSpecificCommandLine` 与 `CollectFilesToAdd`。对照 `Source` 和 `Dest`，再看文件排序与输出。最后回到[第 126 课](126-pak-format-index.md)的文件尾和索引。

别急着记函数名。把 C# 交出的那一行和 C++ 收到的那一行并排放好。跨进程的问题就能在两边各停一次。

</details>

---

**Epic 资料**　[打包阶段与 Chunk · 5.8](https://dev.epicgames.com/documentation/en-us/unreal-engine/packaging-your-project?application_version=5.8) · [BuildCookRun 流程 · 5.9](https://dev.epicgames.com/documentation/unreal-engine/build-operations-cooking-packaging-deploying-and-running-projects-in-unreal-engine?lang=en-US)

源码路径从 `Engine/` 算起。按本地 UE 5.7.4 分支核对，其他分支可按函数名搜索。[验证范围与复现实验](build-lab/README.md)

[← EX01](EX01-shared-asset-chunk-rules.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX03 →](EX03-cook-roots-and-dependencies.md)
