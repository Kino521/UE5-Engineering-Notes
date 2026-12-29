# EX01-08　完整 UE 工程打包与结果验证

[上一课](07-shared-rules.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [源码位置](../EX01-shared-asset-chunk-rules.md#源码位置)

快递员拿来两只封好的纸箱。箱子上分别写着「大厅」和「集市」。你能签收吗？先核对发货单，再开箱看实物，最后让只拿到第一箱的人试用。三次检查各能发现一种不同的错。

这次你要交给测试同事三条证据。**UE 给金框算了哪些组号，实际有哪些文件装了它，拿走整个集市后大厅能否正常显示。**

![A 和 B 两次构建的箱内清单对照。A 的金框只在 0，B 的金框分别在两个独立活动包。](08-verify.svg)

以下是独立 Windows Development 工程的可复现实验。图中与表中的 UE 分组是按 5.7.4 默认实现推演的预期，实测范围见文末。先做两次只含实验贴图与标签的对照，再接真实界面。不要在正式构建或已安装的游戏上挪文件。

## 第一轮　从空工程得到一份可以查的包

做过前面几课就沿用工程。直接跳到这里，按这张表把前置操作补齐。

| 在哪里 | 做什么 | 做完能看到什么 |
| --- | --- | --- |
| [第 1 课 · Content Browser](01-design.md) | Games → Blank → Blueprint 建 `ChunkClass`。把两张不同的 PNG 导入 `Content/PakLab/Art`，命名 `T_Frame`、`T_Poster` | 打开两张图确认内容不同 |
| [第 3 课 · 两张标签](03-primary-asset-label.md) | `Content/PakLab/Labels` 里右键 Miscellaneous → Data Asset → PrimaryAssetLabel。`PAL_Lobby` 写 0、手选金框。`PAL_Fair` 写 1001、手选金框和海报 | 两者 Priority 1，Cook Rule 选 Always Cook，关目录选取和递归。Save All 后重新打开核对 |
| [第 5 课 · Project Settings](05-cook-to-manifest.md) | Asset Manager 扫描范围覆盖 Labels。Packaging 添加 `/Game/PakLab/Art` 到 Additional Asset Directories to Cook | 两张图均有明确的 Cook 入口 |
| Packaging | 开 Use Pak File、Generate Chunks、Full Rebuild。关 Generate No Chunks、Force One Chunk Per File、Use Io Store。本地看松散清单时关闭 Use Zen Store（若提供）。用未加密、无补丁、无自定义编号映射的练习工程 | 成品可以用 UnrealPak 列出内容 |
| File → New Level | 新建 Empty Level，保存为 `/Game/PakLab/L_Start`。在 **Maps & Modes → Game Default Map** 指向它，Packaging 的 **List of maps to include in a packaged build** 加入此图 | 有确定的启动关卡。先不放控件，不引用实验贴图 |

现在 **Tools → Audit → Asset Audit**，加入两张图，记录 Chunks。第一次先看编辑器数据，有目标平台的 Cook 数据后再切到该平台对比。预览里出现了 0 和 1001，仍要继续查成品。

1. 选 **Platforms → Windows → Development → Package Project**，构建配置和打包按钮在部分界面分列。选择新的输出目录，例如 `D:/Lab/A`。确认输出日志中确实执行了本次 Cook 并且成功。不要复用 Skip Cook 或迭代缓存来比较两套规则。
2. 在 [第 5 课的明细目录](05-cook-to-manifest.md) 找 `pakchunklist.txt` 和各组明细。搜图片名，抄下所在的组。**在做第二轮前保留本轮明细的副本**，因为外部输出虽然是 A、B 两处，工程的 Cook 沙盒仍可能是同一处。
3. 在本次输出中找到 `Windows/ChunkClass/Content/Paks` 或实际等价目录，列出所有分卷。先确认没有 `.utoc`、`.ucas` 与这批 UE 资产一起输出。IoStore 项目另按 [EX10](../EX10-iostore-patch.md) 验证。

### 先手动看一次清单

把下面两处路径换成本机工具和本次 **未加密的传统 Pak 练习目录**。命令只列出内容。搜索结果里，`.uasset`、`.uexp` 等可能是同一个资源的配套文件。

~~~powershell
$tool = 'D:\UE\Engine\Binaries\Win64\UnrealPak.exe'
$folder = 'D:\Lab\A\Windows\ChunkClass\Content\Paks'
$paks = @(Get-ChildItem -LiteralPath $folder -Filter '*.pak' -Recurse -File)
if (!$paks.Count) { throw 'No Pak files found' }
foreach ($pak in $paks) {
    $rows = & $tool $pak.FullName -List -stdout -unattended -nopause 2>&1
    if ($LASTEXITCODE -ne 0) { throw $pak.FullName }
    Write-Output $pak.Name
    $rows | Select-String 'mount point|T_Frame\.|T_Poster\.'
}
~~~

同一次列包结果可能把路径分成两截。比如第一行的挂载点是 `../../../ChunkClass/Content/PakLab/Art/`，下面只写 `T_Frame.uasset`。把它们接起来才知道是不是本课这张图。另一个目录的同名贴图不算。`.uexp`、`.ubulk` 等可能是配套数据，不能按命中行数计算有几份。

### 再让脚本把每个包都查一遍

下载同目录的 [check_paks.py](check_paks.py)，用 Python 3.10 或更新环境。下面在脚本所在目录执行，`$tool` 和 `$folder` 沿用上一步。第一次命令检查 A，做完第二轮再执行 B。

~~~powershell
python .\check_paks.py --tool $tool --paks $folder --case A
if ($LASTEXITCODE -ne 0) { throw 'Check the A listing above' }
~~~

它会在指定目录递归查标准 `pakchunk<编号>` 文件，读挂载点和条目，按 `/Content/PakLab/Art/` 下两个 `.uasset` 的组号集合做比较。遇到混合 IoStore、无法解析的列表或不符预期会报错。它只查这两个资源头的组号，不判断配套数据是否完整、同组内物理副本数、运行时挂载或内存使用。请给它这一次练习的独立目录。

## 第二轮　只改一个数字

先不要把控件放进地图。`PAL_Lobby` 的 **Chunk ID 从 0 改成 1002**，其余不动。Save All，完整构建到 `D:/Lab/B`，重新核对清单。此时两张需求单相当于两个可单独安装的活动。确认没有保留第 7 课选做的额外父组配置。

~~~powershell
$folderB = 'D:\Lab\B\Windows\ChunkClass\Content\Paks'
python .\check_paks.py --tool $tool --paks $folderB --case B
if ($LASTEXITCODE -ne 0) { throw 'Check the B listing above' }
~~~

| 只看两张图 | A 预期 | B 预期 |
| --- | --- | --- |
| 金框执行 `RemoveRedundantChunks` 前 | `[0, 1001]` | `[1001, 1002]` |
| 返回调用者的 `TargetChunks` | `[0]` | `[1001, 1002]` |
| 明细和成品里找金框 | 仅 0 | 1001、1002 各有 |
| 明细和成品里找海报 | 仅 1001 | 仍仅 1001 |

组号顺序不限，B 中没有把原本的基础组整个删掉。海报是对照物。如果它也跟着变化，先检查自己到底动了哪些字段。**做完恢复大厅 0 并保存。**

### 我的数组对，成品却不对，接下来追哪段源码？

从 `Engine/Source` 起，先看 C++ 再看自动化工具的 C#。下面按数据经过的顺序读。

| 位置 | 对这两张图做什么 | 哪种现象值得停在这里 |
| --- | --- | --- |
| `Editor/UnrealEd/Private/Commandlets/AssetRegistryGenerator.cpp`，976、2497–2512 | `AddPackageToManifest` 用 `GetPakchunkIndex` 找出对应清单，登记路径，移出未分配集合 | 算到的组号与清单编号有映射差异 |
| 同文件 1885、2655–2680 | `FixupPackageDependenciesForChunks` 把剩余未分配包补进 0，再清理子组中已有父组副本 | 查号时数组为空，最后仍然看见 0 |
| 同文件 421、710、881、908 附近 | 写各组明细和总表 | 路径写成相对路径，或分卷后查漏清单 |
| `Programs/AutomationTool/Scripts/CopyBuildToStagingDirectory.Automation.cs`，6352–6358、5598 附近 | 常规打包启用清单且总表存在，才走 `CreatePaksUsingChunkManifests`，按总表读各组 | 有一个 Pak，却没有按预期分组 |
| 同一 C# 文件 5754、5838–5844、4648 附近 | 用 `ApplyPakFileRules` 等处理文件，填响应表，再沿 `RunUnrealPak` 找写包调用 | B 的数组有两组，成品只剩一个。检查重分配规则和 `Force One Chunk Per File` |

最后那个开关开启时，文件加入一个目标后，循环可以提前结束。不能据此推断一定保留最小组号，更不能认为它改写了早先的 `OutChunkList`。

## 第三轮　做一个真的能点的大厅

现在才接 UI。我们用一张地图和一个 Widget 模拟两个页面。两处金框都直接引用同一张纹理，海报等点击时再按地址取。这样就能看出首包缺图和可选内容未到有什么不同。

1. 在 `/Game/PakLab/UI` 下右键 **User Interface → Widget Blueprint**，选 **User Widget**，命名 `W_Lobby`。Designer 里放一个 Vertical Box，第一行放 Image，命名 `Img_AvatarFrame`，Brush → Image 选 `T_Frame`。第二行放 Button，文字写「打开雪山集市」。另放一个状态文本 `Txt_Status`，勾 **Is Variable**。
2. 添加一个 Overlay 命名 `FairPanel`，勾 **Is Variable**，默认 Visibility 设为 **Collapsed**。里面先放 `Img_Poster`，勾 **Is Variable**，让画刷保持空白。上面再叠一张 Image，Brush → Image 仍选同一张 `T_Frame`。用 Size Box 给两块展示区域设定合适的宽高，例如 256 和 192，避免空画刷把区域撑成零。金框图中间需透明，或者把第二张框放到海报旁边。
3. 在 Graph 新建变量 `PosterRef`，类型选 **Texture 2D → Soft Object Reference**。Compile 后在默认值选 `T_Poster`。不要先在任何画刷里选海报。用软引用能把实际加载延后，交付到哪一组还得重新查清单。
4. 选按钮，在 Details 添加 **On Clicked**。把 `PosterRef` 接到 **Async Load Asset** 的 Asset。等 **Completed** 再取加载结果，接 **Is Valid** 检查实际对象。若输出为 Object，先 **Cast To Texture2D**。成功时对 `Img_Poster` 调 **Set Brush from Texture**，显示 `FairPanel`，更新文字为「欢迎来到集市」。无效或转换失败就保持面板隐藏，把文字改成「集市资源还没装好」。检查的是加载出来的对象，单看软引用有地址无法保证加载成功。
5. 打开 `L_Start` 的 **Level Blueprint**。`Event BeginPlay` 执行 **Create Widget**，Class 选 `W_Lobby`，Owning Player 接 **Get Player Controller(0)**，返回值接 **Add to Viewport**。同一个 Player Controller 调 **Set Show Mouse Cursor** 为真，再设 **Set Input Mode Game and UI**。Compile、Save All。先 PIE 排查控件，再完整打包到新目录 `UI`，按 A 重新核对两张图的归属。

![从大厅点开集市，经加载完成后分出成功和失败两种界面状态，失败时保留大厅。](08-widget.svg)

### 蓝图明明走到了 Completed，为什么还要检查对象？

快递订单显示「处理结束」，有可能是已经签收，也可能是没能送达。蓝图也得确认自己究竟拿到了什么。按下面三处对照上图，路径从 `Engine/Source` 起算。

1. `Editor/BlueprintGraph/Private/K2Node_LoadAsset.cpp` 的 `ExpandNode`，75、93–96 附近。编译蓝图时，异步加载节点会展开成对 `UKismetSystemLibrary` 的函数调用等操作。找实现时不要只在 C++ 里搜节点显示文字。
2. `Runtime/Engine/Private/KismetSystemLibrary.cpp`，4449、4462–4467、4490–4493 附近。它按软路径请求加载。操作完成、句柄无效或取消都可能结束等待。回调拿到的是 `SoftObjectPath.ResolveObject()` 的结果。缺包时未必能取得可用对象，这正是要检查输出的原因。
3. `Runtime/UMG/Private/Components/Image.cpp` 的 `UImage::SetBrushFromTexture`，175–182 附近。传入纹理与旧画刷资源不同时，执行 `Brush.SetResourceObject(Texture)`。即使加载成功，蓝图只打印了路径，没把纹理交给画刷，屏幕上也不会自己冒出海报。

### 把断网要求变成一次能失败的测试

**关闭游戏**，在独立测试位置复制刚打好的 UI 构建，保留一份完整对照。测试副本只把本轮 1001 的所有分卷暂放到游戏扫描目录之外。不要删文件，不要动 0 组和引擎文件。只断网却把所有 Pak 留在本地，无法模拟资源缺失。

| 冷启动哪一份 | 大厅头像框 | 点开集市 |
| --- | --- | --- |
| 不含 1001 的副本 | 应显示 | 应走缺资源提示，大厅仍可操作 |
| 完整副本，或退出后恢复全部 1001 再启动 | 应显示 | 应看到海报和同一张金框 |

若缺包仍能看到海报，先查有无其他副本、是否误用 PIE、是否真的冷启动。若大厅先坏，查启动地图、画刷硬引用和金框所在组。若包齐全仍无法打开，检查对象路径、加载结果、挂载日志和控件可见性。这个实验模拟安装前后两种状态，实际在线下载、校验和挂载由 [EX09](../EX09-chunkdownloader.md) 继续讲。

## 实测范围与配套视频

- 已用独立 C++ 例子跑过七组输入。另用真实 UnrealPak 把普通 SVG 按预先指定的分组生成 Pak、列清单，并核对 A、B 及错误输入。脚本的 `--svg` 仅供这一类测试，跑 UE 工程时不要加。
- 这里的编辑器命令行进程在启动阶段退出，没有进入项目 Cook。两张真实贴图的自动分组、打包后 UI 和手机行为仍待工程实测。上表是验收要求。
- [Epic · Asset Manager Explained，38:08 调试与审核](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=2288s) · [中文视频 · 选集 03 审计资产](https://www.bilibili.com/video/BV1R24y1P7Nv/?p=3)。对着看编辑器里的资产资料。
- [Epic · ChunkDownloader Explained，16:15 分块实操](https://www.youtube.com/watch?v=h3A8qVb2VFk&t=975s) · [27:39 查看文件大小](https://www.youtube.com/watch?v=h3A8qVb2VFk&t=1659s) · [蓝图异步加载节点](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Utilities/AsyncLoadAsset)。视频里的下载服务超出本次本地对照的范围。

---

[上一课](07-shared-rules.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [EX02 · UAT 怎样把文件交给 UnrealPak](../EX02-uat-to-unrealpak.md)
