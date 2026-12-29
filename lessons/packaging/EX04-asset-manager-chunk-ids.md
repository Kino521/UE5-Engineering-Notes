# Pak 分包实战 04 · 同一张贴图，谁给它写上了两个 Chunk ID？

[← EX03](EX03-cook-roots-and-dependencies.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX05 →](EX05-primary-asset-label-rules.md)

**从 PackageName 追到管理者、已有归属和候选 Chunk**　｜　约 80 分钟，构建等待另计

## 01　试着给文件名加一列

昨天我们做出一张很短的已 Cook 名单。今天发行同事说，大厅随安装提供，活动等玩家点开再下。你在名单右侧加了一列。

| 包名省略 `/Game/PakLab/` | 第一次分配 | 理由 |
| --- | --- | --- |
| Lobby/M_Lobby | 0 | 进大厅就要画 |
| Event/M_Event | 1001 | 点活动才用 |
| Shared/T_Frame | ？ | 上面两个材质都要画 |

如果写 1001，没下载活动的玩家可能在大厅就丢边框。写 0 能解决眼前的问题。于是你准备给每张贴图加一个整数属性。现在再给你两套可以独立下载的活动，谁先安装都行，共享一段只在活动里用的语音。你还坚持一个整数吗？

可以复制到两组，也可以抽成独立公共组，再要求两组都先取得它。**一个资源的使用者可以有多个，交付策略可以改变，资源的逻辑名字却应当保持稳定。** 先把“谁要求带它”保留下来，再讨论能否去重。

![两名管理者与一条已有分配汇入同一个数组，再检查父子关系。](EX04-design.svg)

图中 1001、1002 是为了让你看清多重归属而设置的兄弟组。已有分配 1001 被去重。若另有一个已分配的父组，结果还可能缩短。图里的数组是手算，不是某个项目的断点截图。

## 02　换三个名字问同一个问题

- `/Game/PakLab/Shared/T_Frame.T_Frame` 是对象路径。适合向加载系统说明想要哪个对象。
- `/Game/PakLab/Shared/T_Frame` 是长包名。用它在分组函数里筛选。一个 Package 可以包含多个对象。
- `../../../PakLab/Content/PakLab/Shared/T_Frame.uasset` 是传统 Pak 路径示例。它可能另有导出、批量数据文件。开启 IoStore 后，不能靠这条路径列举所有包数据。

试着把第一种名字直接拿去筛选第二种。断点不命中，你可能白白花一个下午研究标签优先级。

## 03　调试时，先停在调用者

打开 `Source/Editor/UnrealEd/Private/Commandlets/AssetRegistryGenerator.cpp`，再开 `Source/Runtime/Engine/Private/AssetManager.cpp`。下面走普通、非生成的游戏包分支。

1. 从 `FinalizeChunkIDs` 走到 `CalculateChunkIdsAndAssignToManifest`。核对 `PackageFName`、`PackageNameThatDefinesChunks` 和目标平台。生成包可能沿生成者取分配，特殊分组也可能另有路径。两个名字不同就先抄下两个。
2. 在调用 `GetPackageChunkIds` **前**，分别看 `GetExplicitChunkIDs` 和 `GetExistingPackageChunkAssignments`。本地实现还会检查 `StartupPackages`，命中时能加入 0。若此处已经带着 0，先查它为何在启动集合里，别先怪大厅标签。
3. 进入 `UAssetManager::GetPackageChunkIds`。看 `ExistingChunkList` 如何进入输出，再看 `GetPackageManagers(PackageName, true, …)` 找到哪些 Primary Asset ID。这里有一条对 `/Engine/` 的特殊处理，本课用 `/Game/` 免得混在一起。
4. 在 `GetPrimaryAssetSetChunkIds` 里看实际带循环的重载。每个管理者通过 `GetPrimaryAssetRules` 取得规则，指定了 Chunk 的就加入候选，重复编号只加一次。观察 `UChunkDependencyInfo::RemoveRedundantChunks` **前后**。最后退回调用者，看 `AddPackageToManifest` 被调用了几次。

把四个停点压成下面这个教具。只模拟已有编号、管理者和已知祖先，省略平台特例与项目重载。运行 `python lab.py chunks` 可改输入重算。

~~~python
candidates = set(existing)
candidates.update(i for i in manager_ids if i >= 0)
kept = {i for i in candidates if not (ancestors.get(i, set()) & candidates)}
~~~

### 为什么没有给兄弟组自动发明一个新家

打开本地 5.7.4 的 `Source/Editor/UnrealEd/Private/Commandlets/ChunkDependencyInfo.cpp`。在 `BuildChunkDependencyGraph` 观察未明确指定父级的普通非零组如何补入以 0 为父组的关系。跟进 `AddChildrenRecursive`，查看 `ChildToParentMap` 缓存的祖先。最后进入 `RemoveRedundantChunks`，它检查**候选数组里是否已有祖先**。如果有，就能去掉这个后代。

于是 `[1001, 1002]` 共用父组 0，也不意味着这个操作会凭空把它们改为 `[0]`。若输入已经是 `[0, 1001, 1002]`，才可能只剩 0。别因为旁边还有 `FindHighestSharedChunk` 就假设当前路径调用了它。对照 [UE 5.8 的 UChunkDependencyInfo](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/UChunkDependencyInfo?lang=en-US) 时，公开头文件已指向 `Runtime/CoreUObject/Public/Misc/ChunkDependencyInfo.h`。跨版本用符号定位，比记住旧的模块位置可靠。

### 一个容易漏掉的返回值

在本地这个普通路径里，内部布尔值记录是否从管理者规则找到有效分配。假设已有分配为 `[1001]`，管理者都没有指定编号。函数可能返回 `false`，数组里却仍然有 1001。若你写的诊断工具见到 `false` 就打印“没分包”，这次会误报。也不要把可选的 `OutOverrideChunkList` 当成全量来源表。

## 04　拿同一张图做三次预测

回到 EX01。先看原来的边框，再复制一个隔离样本 `/Game/ChunkProbe/T_Seal`，用独立目录的两个 PrimaryAssetLabel 在 Explicit Assets 中直接选中它。固定 Always Cook，关闭目录选择和递归。确保 Label 能被扫描，没有其他启动引用，目标平台使用分包清单。先查两个分组间是否存在父子关系。

| 批次 | 只变一件事 | 在去冗余前预测 | 看到什么就换方向 |
| --- | --- | --- | --- |
| A | 只让活动甲选中印章，ID 1001 | 1001 | 多了 0，查已有输入与启动集合 |
| B | 活动乙也直接选中它，ID 1002 | 1001、1002 | 只剩一项，查两个管理者和观察位置 |
| C | 将乙的编号改成 1001 | 1001 | 两个管理者仍可存在，编号合并 |

每次保存后重新 Cook，抄下 `Existing → Managers → Before/After → Manifest`。把最终的文件列表另记一栏。若 B 中两个候选在返回时还在，成品里却只有一份，去 [EX06](EX06-chunk-manifests.md) 查后续分组。别在错误的阶段调参数。

## 05　想清楚谁应该负责

假设技术美术把所有 Label 的 Priority 都改成 10。两个直接选中印章的管理者还在，函数又逐个收集有效编号，究竟是哪一行会替你删掉第二个？

在这段收集逻辑里找不到这样的通用裁决。要弄清为什么有些项目提高优先级确实有效，得再往前走一步，看看**管理者名单是怎么形成的**。

---

**Epic 资料**　[包的输入与输出 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/GetPackageChunkIds?application_version=5.8) · [管理者到分组 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/GetPrimaryAssetSetChunkIds?lang=en-US) · [Cook 结束时的分组 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/FAssetRegistryGenerator/FinalizeChunkIDs?application_version=5.8)

源码相对 `Engine/`，实现细节取自本地 UE 5.7.4 分支静态阅读。链接标注查阅时的文档版本。[验证范围与复现实验](build-lab/README.md)

[← EX03](EX03-cook-roots-and-dependencies.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX05 →](EX05-primary-asset-label-rules.md)
