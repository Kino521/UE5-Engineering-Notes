# EX04　集市和雪道都用同一枚印章，谁来带？

雪山集市里有个集章摊位。玩家逛完三个摊位，可以往手册上盖一枚雪花印章。隔壁滑雪赛道的终点也能盖同一枚章。

你打开两份资源清单，居然都看到了 `T_Seal`。同事说「重复了，把雪道那份删掉吧」。

**先换一台刚装好的手机。跳过集市，直接滑到终点。印章从哪里拿？**

## 先决定玩家可以怎么玩

假设我们把大厅随安装发出，集市和雪道让玩家自己挑。给这三组内容起三个编号，UE 把这种编号叫 **Chunk ID**。

| 手机上已经有什么 | 玩家接下来想做什么 | 印章必须能从哪里拿到 |
| --- | --- | --- |
| 大厅 0、集市 1001 | 逛摊位 | 大厅或集市 |
| 大厅 0、雪道 1002 | 滑到终点 | 大厅或雪道 |
| 只有大厅 0 | 看排行榜 | 暂时用不着印章 |

所以，如果首包里没放印章，两个活动又必须能单独玩，各带一份就有道理。编号是我们在项目里约定的，编号本身不会让下载器替你安装任何东西。

## UE 怎么给一张图记下两个号？

想象集市和雪道各交了一张用图清单。两边都勾了印章。UE 先看这张图原来有没有编号，再把管理它的规则给出的编号补上。同一个号只记一次。

![集市和雪道各要一枚章。如果雪道依赖集市，并且集市已经带了章，才有条件去掉雪道里的副本。](EX04-design.svg)

右下角是假设玩法改了，必须先逛集市才能进雪道。我们把这层依赖告诉 UE，下载器也确实先装好集市，那么雪道就能用集市的印章。

注意两个活动都依赖大厅的情况。**印章不会自己搬到大厅。**只有大厅也被分到了这张图，UE 才有机会去掉下面两份。

如果你决定只留一份，先在新装手机上列出每种玩法能拿到的文件，再去改规则。

<details>
<summary>自己动手让印章出现一次、两次，再合并为同一个编号</summary>

在练习工程里单独放一张印章图 `/Game/ChunkProbe/T_Seal`。为集市和雪道各新建一个 PrimaryAssetLabel（用来指定资源和打包规则的标签）。按下面的表在 Explicit Assets 中勾选印章。固定 Always Cook，关闭目录选择和递归。确保 Label 能被扫描，没有其他启动引用，目标平台使用分包清单。先查两个分组间是否存在父子关系。

| 批次 | 只变一件事 | 在去冗余前预测 | 看到什么就换方向 |
| --- | --- | --- | --- |
| A | 只让集市选中印章，ID 1001 | 1001 | 多了 0，查已有输入与启动集合 |
| B | 雪道也直接选中它，ID 1002 | 1001、1002 | 只剩一项，查两个管理者和观察位置 |
| C | 将雪道的编号改成 1001 | 1001 | 两个管理者仍可存在，编号合并 |

每次保存后重新 Cook，抄下 `Existing → Managers → Before/After → Manifest`。把最终的文件列表另记一栏。若 B 中两个候选在返回时还在，成品里却只有一份，去 [EX06](EX06-chunk-manifests.md) 查后续分组。别在错误的阶段调参数。

</details>

<details>
<summary>调试时，为什么复制了资产路径却停不下来？</summary>

- `/Game/ChunkProbe/T_Seal.T_Seal` 是对象路径。适合向加载系统说明想要哪个对象。
- `/Game/ChunkProbe/T_Seal` 是长包名。用它在分组函数里筛选。一个 Package 可以包含多个对象。
- `../../../PakLab/Content/ChunkProbe/T_Seal.uasset` 是传统 Pak 路径示例。它可能另有导出、批量数据文件。开启 IoStore 后，不能靠这条路径列举所有包数据。

试着把第一种名字直接拿去筛选第二种。断点不命中，你可能白白花一个下午研究标签优先级。

</details>

<details>
<summary>读源码，找出 0、1001、1002 分别从哪里来</summary>

打开 `Source/Editor/UnrealEd/Private/Commandlets/AssetRegistryGenerator.cpp`，再开 `Source/Runtime/Engine/Private/AssetManager.cpp`。下面走普通、非生成的游戏包分支。

1. 从 `FinalizeChunkIDs` 走到 `CalculateChunkIdsAndAssignToManifest`。核对 `PackageFName`、`PackageNameThatDefinesChunks` 和目标平台。生成包可能沿生成者取分配，特殊分组也可能另有路径。两个名字不同就先抄下两个。
2. 在调用 `GetPackageChunkIds` **前**，分别看 `GetExplicitChunkIDs` 和 `GetExistingPackageChunkAssignments`。本地实现还会检查 `StartupPackages`，命中时能加入 0。若此处已经带着 0，先查它为何在启动集合里，别先怪大厅标签。
3. 进入 `UAssetManager::GetPackageChunkIds`。看 `ExistingChunkList` 如何进入输出，再看 `GetPackageManagers(PackageName, true, …)` 找到哪些 Primary Asset ID。这里有一条对 `/Engine/` 的特殊处理，本课用 `/Game/` 免得混在一起。
4. 在 `GetPrimaryAssetSetChunkIds` 里看实际带循环的重载。每个管理者通过 `GetPrimaryAssetRules` 取得规则，指定了 Chunk 的就加入候选，重复编号只加一次。观察 `UChunkDependencyInfo::RemoveRedundantChunks` **前后**。最后退回调用者，看 `AddPackageToManifest` 被调用了几次。

拿这几行代码手算一次。只模拟已有编号、管理者和已知祖先，省略平台特例与项目重载。运行 `python lab.py chunks` 可改输入重算。

~~~python
candidates = set(existing)
candidates.update(i for i in manager_ids if i >= 0)
kept = {i for i in candidates if not (ancestors.get(i, set()) & candidates)}
~~~

### 两个活动都依赖大厅，印章就会自动进大厅吗？

打开本地 5.7.4 的 `Source/Editor/UnrealEd/Private/Commandlets/ChunkDependencyInfo.cpp`。在 `BuildChunkDependencyGraph` 观察未明确指定父级的普通非零组如何补入以 0 为父组的关系。跟进 `AddChildrenRecursive`，查看 `ChildToParentMap` 缓存的祖先。最后进入 `RemoveRedundantChunks`，它检查**候选数组里是否已有祖先**。如果有，就能去掉这个后代。

于是 `[1001, 1002]` 共用父组 0，也不意味着这个操作会凭空把它们改为 `[0]`。若输入已经是 `[0, 1001, 1002]`，才可能只剩 0。别因为旁边还有 `FindHighestSharedChunk` 就假设当前路径调用了它。对照 [UE 5.8 的 UChunkDependencyInfo](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/UChunkDependencyInfo?lang=en-US) 时，公开头文件已指向 `Runtime/CoreUObject/Public/Misc/ChunkDependencyInfo.h`。跨版本用符号定位，比记住旧的模块位置可靠。

### 一个容易漏掉的返回值

在本地这个普通路径里，内部布尔值记录是否从管理者规则找到有效分配。假设已有分配为 `[1001]`，管理者都没有指定编号。函数可能返回 `false`，数组里却仍然有 1001。若你写的诊断工具见到 `false` 就打印“没分包”，这次会误报。也不要把可选的 `OutOverrideChunkList` 当成全量来源表。

</details>

---

**Epic 资料**　[包的输入与输出 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/GetPackageChunkIds?application_version=5.8) · [管理者到分组 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/GetPrimaryAssetSetChunkIds?lang=en-US) · [Cook 结束时的分组 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/FAssetRegistryGenerator/FinalizeChunkIDs?application_version=5.8)

源码路径从 `Engine/` 算起。按本地 UE 5.7.4 分支核对，其他分支可按函数名搜索。[验证范围与复现实验](build-lab/README.md)

[← EX03](EX03-cook-roots-and-dependencies.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX05 →](EX05-primary-asset-label-rules.md)
