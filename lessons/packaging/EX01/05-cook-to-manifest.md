# EX01-05　从 Cook 入口追踪分包源码

[上一课](04-management-database.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [源码位置](../EX01-shared-asset-chunk-rules.md#源码位置)

你已经告诉集市「海报放 1001」。现在打完包，翻遍所有 Pak 都找不到海报。此时去调标签优先级，可能一整天都没有效果。

想想学校印练习册。老师在分发单上写了「二年级二班领十本」。印刷室没收到这套题，就一本也印不出来。**谁负责把题送去印，谁负责把印好的册子分给各班？** 这两个问题分开查，排错会快很多。

![左边是资产是否参加 Cook，右边是 Cook 后是否需要分组。没做出来、默认 0 和按规则分组是三条不同路径。](05-cook.svg)

在 UE 里，Cook 把编辑器里的资产处理成目标平台能用的数据。这里跟的是一次完整离线构建，也叫 **Cook by the Book**。手机运行时点开活动，不会重新执行这段分组代码。

## 让两张图一定有机会参加这次实验

沿用第 1 课的空白 Windows 工程和第 3 课的两张标签。先不做 Widget。我们的目标是能把「两张图都进入 Cook」和「两张图去不同组」分别验证。

1. 打开 **Edit → Project Settings → Packaging**。搜索 **Use Pak File** 和 **Generate Chunks**，都勾上。为了用 `UnrealPak -List` 看清单，本次传统 Pak 练习关闭 **Use Io Store**，使用兼容的文件式 Cook 输出。确认没有启用 **Generate No Chunks** 和 **Force One Chunk Per File**。正式项目需要 IoStore 时，保留项目设置，按 [EX10](../EX10-iostore-patch.md) 查容器。
2. 还是在 Packaging 搜索 **Additional Asset Directories to Cook**，点 `+`，选择 `/Game/PakLab/Art`。只加这一个目录。现在两张图即使没接到地图上，也有明确理由参加本轮 Cook。
3. 进入 **Project Settings → Asset Manager → Primary Asset Types to Scan**。展开 `PrimaryAssetLabel`，确认它能扫描到 `/Game/PakLab/Labels`。如果原来已扫描 `/Game`，且没有排除这个子目录，就不用再加一行。

为什么第二步先加目录？我们这次想单独验证「两张图各去哪一组」。加目录只告诉 UE 去哪里找需要处理的图。它不指定组号。还要确认没有排除规则，两张图都已保存并成功 Cook。

<details>
<summary>我已经选了 Always Cook，还需要查目录和扫描设置吗？</summary>

在这份 UE 5.7.4 分支中，`Engine/Config/BaseGame.ini` 第 239–247 行给 `PrimaryAssetLabel` 类型配了 `bIsEditorOnly=True`。项目配置可能覆盖它。`UAssetManager::ModifyCook` 先在 `AssetManager.cpp` 第 4713–4722 行把 Bundle 里的对象路径转为候选包名，然后在第 4732–4743 行，除了判断 `AlwaysCook` 和是否允许 Cook，还会检查 `!TypeInfo.bIsEditorOnly`。因此单独改标签上的 Cook Rule 不保证这条路径会把一张孤立贴图加入构建。

另一个容易点错的开关是标签上的 **Is Runtime Label**。它关系到这张标签资产本身是否需要在游戏运行时存在。这里游戏只读两张贴图，不在运行时加载标签。练习里不靠这个开关让贴图参加 Cook。具体可看 `PrimaryAssetLabel.h` 第 34–36、55–57 行。

验证方法是在其他设置不变的情况下，单独撤掉练习目录，再完整 Cook 到另一个目录。若图片依然在，查看地图引用、其他标签和工程配置，找出它实际从哪条路径进来的。

</details>

只在本次独立练习用传统 Pak。打算从文件系统读 Cook 明细时，检查 **Use Zen Store**，如有该选项就关闭。Zen 保存 Cook 数据和最终成品使用 IoStore 是两件事。有的项目会由自动化脚本指定存储方式，以实际构建日志为准。

## 按一次 Package Project，先分清三个时刻

在 **Platforms → Windows** 选择 **Development**，点 **Package Project**，选择一个空输出目录。想附加调试器，先把下文的断点设好。只用二进制编辑器也能跟着查清单，见本页最后一节。

### 时刻一　先收集要做的包

`Runtime/Engine/Private/AssetManager.cpp` 中，`UAssetManager::ModifyCook` 第 4659 行附近接收要 Cook 和要排除的名单。4679 行调用 `UpdateManagementDatabase`，用到第 4 课那几对关系。再往下会考虑类型和 Cook 规则。其他入口如地图依赖、显式要求 Cook 的目录，同样会影响这次要做的内容。

有个细节解释了「我都把图拖进去过了，为什么还要另查 Cook」。4644 附近的 `ApplyPrimaryAssetLabels` 加载标签时，特意用了 `NeverCollect` 的软路径收集范围。仅仅为了读规则而浏览一遍名单，不应让其中每一项都因为这次读取自动变成必做内容。**我们的练习另加 Art 目录，是为了让结果不依赖这一点。**

### 时刻二　快做完了，决定这次要不要分组

从 `Engine/Source/Editor/UnrealEd/Private/` 开始找。`Commandlets/CookCommandlet.cpp` 193、555 附近处理命令行 `-manifests`。这次 Cook 收尾时，`CookOnTheFlyServer.cpp` 9909 附近的 `CookByTheBookFinishedInternal` 调用 `Generator.FinalizeChunkIDs`。

进 `Commandlets/AssetRegistryGenerator.cpp` 第 1754–1773 行。这里有一个很适合拿来排错的判断顺序。

| 按顺序问 | 答案为是 | 在哪儿查 |
| --- | --- | --- |
| 强制不生成块？ | 关，后面不用再问 | `bGenerateNoChunks` |
| 否则，本次命令显式请求清单？ | 开 | `bGenerateStreamingInstallManifest` |
| 前两项都没决定？ | 读目标平台的打包设置 | `ShouldPlatformGenerateStreamingInstallManifest`，252 附近 |

因此只把 **Generate Chunks** 取消勾选，带有显式请求的命令行仍可能让它打开。最直接的证据是这段代码走完后的 `bGenerateChunks`。

### 时刻三　拿起金框来问，答案写到哪里？

同一文件第 1862–1885 行，循环从 `CookedPackages` 建待分配名单，取出每个 `PackageFName`，再调用 `CalculateChunkIdsAndAssignToManifest`。如果海报从未进入这批包，后面的普通路径就没有机会给它写 1001。

轮到金框时，负责列清单的 `FAssetRegistryGenerator` 在 `CalculateChunkIdsAndAssignToManifest` 里准备两份数据。

| 变量 | 这次的初始值 | 作用 |
| --- | --- | --- |
| `PackageChunkIDs` | `[]` | 调用前查到的已有编号。换一个项目，可能已经有手工分配或启动包带来的 0 |
| `TargetChunks` | `[]` | 准备装这次计算的结果。等会儿调试就盯着它 |

下面把源码中最有关的动作留下来。变量名和调用位置可以在本机 UE 5.7.4 的 `AssetRegistryGenerator.cpp` 第 929、968–978 行对照。

~~~cpp
// 只看这个普通游戏资源，省略其他分支和已有编号的收集。
TArray<int32> TargetChunks;
AssetManager.GetPackageChunkIds(
    PackageNameThatDefinesChunks, TargetPlatform, PackageChunkIDs, TargetChunks);

// 在这里停下来，看刚才的空数组里多了什么。
for (int32 Id : TargetChunks)
{
    AddPackageToManifest(SandboxFilename, PackageFName, Id);
}
~~~

**最后一个参数就是那张空表。** 下面两个函数一起给它填内容。等它们执行完，调用者接着读这张表。

把调试器停在 968–971 行。`GetExplicitChunkIDs` 取显式编号，`GetExistingPackageChunkAssignments` 查已有分配，二者合进 `PackageChunkIDs`。例如同文件 353 附近，启动时已用到的包可能带来 0。你在这里看到 `[0]`，就要记录它是**进入查询前就有**的。第 6 课将从这行单步进入两个函数。

## 找对进程和断点，少踩一次坑

- 用带符号的编辑器构建，在 Rider 或 Visual Studio 附加实际执行 Cook 的进程，UAT 打包常见为 `UnrealEditor-Cmd.exe`。普通 PIE 在编辑器里玩，通常进不了这次离线收尾。小工程尽量用单进程 Cook。
- 优先断在 **`AssetRegistryGenerator.cpp` 第 971 行**。看 `PackageNameThatDefinesChunks` 等于 `/Game/PakLab/Art/T_Frame` 的那一次，注意没有扩展名。看到其他包就继续。再到 976 行核对结果。
- 如果直接断在 `GetPackageChunkIds`，调用栈中可能出现 `BuildChunkMap`，它在准备缓存时也会查询。`AssetManager.cpp` 5275 附近这次调用的平台参数为空。先找调用者为 `CalculateChunkIdsAndAssignToManifest` 的那次，才能接着看它往哪张清单写。
- 走到 932 附近直接记 0 时查开关。专门指定加密分块的包、生成器产生的包还可能走特殊路径。练习用普通 `/Game` 贴图，先不混入这些情况。

## 没有调试符号，去哪里找答案？

回到 `CookOnTheFlyServer.cpp` 9914 附近。需要保存清单时调用 `SaveManifests`。在 `AssetRegistryGenerator.cpp` 1106–1115 附近，启用分组才继续生成分块明细。非 DLC、本地文件式 Cook 可从下面的示例目录找起。

~~~text
Saved/Cooked/Windows/ChunkClass/Metadata/ChunkManifest/
    pakchunklist.txt
    pakchunk0.txt
    pakchunk1001.txt
~~~

总表告诉后面的工具有哪些分组文件，图的路径在明细里。先打开总表，再在各份明细搜 `T_Frame` 和 `T_Poster`，同时核对 `PakLab/Art`。路径可能用了反斜杠、相对路径，文件也可能分卷。找不到这个目录时，对照 2617 附近的 Cook 沙盒路径和日志，Zen 项目不能只靠文件夹判断。

**今天的验收。** 如果 971 行的海报拿到 `[1001]`，能断言硬盘上已经有相应 Pak 吗？还不能。你刚看到的是交给调用者的编号，后面还要整理明细，并交给打包工具。第 8 课会把三个地方对齐。

## 配套视频与阅读

- [Epic · Asset Manager Explained，29:23–31:19](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=1763s)　听 Cook 与打包阶段，回到这页标出哪一步开始逐个分组。
- [Epic · ChunkDownloader Explained，16:15–27:39](https://www.youtube.com/watch?v=h3A8qVb2VFk&t=975s)　对照实际操作。29:12 后展示的是交给下载器的清单，不能拿它代替 `pakchunklist.txt`。
- [Epic · 内容烘焙命令](https://dev.epicgames.com/documentation/unreal-engine/cooking-content-in-unreal-engine?lang=zh-CN) · [EX03 · Cook 从哪里找资源](../EX03-cook-roots-and-dependencies.md)

---

[上一课](04-management-database.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [下一课 · GetPackageChunkIds 逐行源码分析](06-get-package-chunk-ids.md)
