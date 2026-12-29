# EX05　优先级调到 100，怎么还打了两份？

美术把雪花印章挪进了「公共」文件夹。你给公共资源的标签填了 100，集市的标签只填了 1。重新打包，集市里居然还有一份。

打开集市的标签，往下翻。在 **Explicit Assets** 那一栏，策划上周手动加过这枚印章。

**你改了谁优先，却没有撤掉「集市也要带上它」这条要求。**

## 先看这张图是怎么被选中的

在 UE 里，想对一批资源统一设打包规则，可以建一个 `PrimaryAssetLabel`。打开它，想象你在给集市挑道具。

| 你在编辑器里做的事 | 会挑中什么 |
| --- | --- |
| 勾选 Label Assets in My Directory | 把标签所在目录下符合条件的资源选进来。这份引擎里还会搜子目录 |
| 在 Explicit Assets 里加一张印章 | 直接选中它，放在哪个文件夹都行 |
| 打开 Apply Recursively | 摊位的材质用了目录外的印章，UE 可以顺着引用继续找 |

![标签选中了摊位材质和子目录里的图。印章在目录外，可能由材质带进来，也可能是手动选的。](EX05-design.svg)

现在把 **Apply Recursively** 关掉。你能切断「顺着摊位材质去找印章」这条路。可那张手动填进去的图还在。子目录里那张压根没人用过的图，也仍可能被整个目录选中。

这就是为什么只调 **Priority** 容易越调越糊涂。它会影响多条规则沿引用找到同一资源时的处理顺序，无法替你清空另一张标签的手选名单。

## 只改一项，看看猜得对不对

在测试副本里保持优先级不变。关掉集市标签的依赖递归，先打一次包做对照。第二次只从它的 Explicit Assets 移除印章。重新 Cook，先看集市是否还直接管理这张图，再查最终打了几份。

如果集市确实不再单独带印章，记得用一台**只进集市、从没玩过雪道**的手机试一次。公共包要是还没下，重复是消失了，章也盖不出来了。

<details>
<summary>编辑器里到哪里新建标签？每个选项管什么？</summary>

创建标签请用 Content Browser → Data Asset → **PrimaryAssetLabel**。先用引擎提供的原生类型，检查 Project Settings → Asset Manager 中 Primary Asset Types to Scan 的类型、目录和排除项。保存被选资源和标签后再启动新的 Cook。不要用蓝图派生的 Label 做这次分包对照。

| 设置 | 它管什么 | 可以怎么试 |
| --- | --- | --- |
| Label Assets in My Directory | 先圈出目录命中的集合 | 把无任何引用的贴图放进子目录 |
| Explicit Assets | 把圈外的名字逐一写进名单 | 加一张完全不在该目录的图 |
| Apply Recursively | 决定是否尝试沿依赖继续传播 | 让材质引用目录外、未显式指定的图 |
| Priority | 管理关系竞争时的处理依据之一 | 同时对比直接选中和间接传播 |
| Cook Rule | 影响是否要求或禁止 Cook | 比较 Cook 请求和目标结果 |
| Chunk ID | 给选中的资源指定分组 | 在 EX04 的两个数组处观察 |

`Is Runtime Label` 涉及运行时能否使用标签资产本身。不要用它的开关证明标签管理的每张贴图是否已交付。`ChunkId = -1` 表示该规则未指定编号，仍可能有其他来源。

</details>

<details>
<summary>用两个摊位材质做五次对照，分清手选和引用</summary>

空白项目中建 `/Game/LabelLab/A/M_A`、`/Game/LabelLab/B/M_B` 和 `/Game/LabelLab/Outside/T_Seal`。两个材质实际采样同一张印章。另建 `A/Sub/T_Unused`，谁也不引用它。两个原生 Label 分别放入 A、B。启用目录选择与 Always Cook，编号 1001、1002，兄弟组，无启动地图引用。先别选 Explicit Assets。

| 批次 | 只改上一轮一个条件 | 先观察，再解释 |
| --- | --- | --- |
| A | 两边递归打开，优先级同为 1 | 两条间接路径有没有都进入管理集合？保存实际结果 |
| B | 把 B 的优先级改成 100 | 对照 `T_Seal` 的管理者，低优先级路径在哪里停止？ |
| C | A 的 Explicit Assets 加入 `T_Seal` | A 现在能否直接管理印章？这次不要改 Priority |
| D | 关闭 A 的 Apply Recursively | 查 `A/Sub/T_Unused` 与显式印章是否仍在直接集合 |
| E | 只移除 A 对印章的显式选择 | 印章与 `T_Unused` 哪个先离开 A 的管理集合？ |

D 到 E 只移除了一个直接选择。即使印章仍受 B 管理、最终画面完全不变，你也能利用变化的 **A 的直接集合** 证明这次操作究竟改变了什么。实验后把 A 的设置恢复，保留各轮记录。

</details>

<details>
<summary>沿源码查看目录、优先级和直接引用</summary>

**第一站**　`Source/Runtime/Engine/Private/PrimaryAssetLabel.cpp` 的 `UPrimaryAssetLabel::UpdateAssetBundleData`。观察目录过滤器的 `PackagePaths` 和 `bRecursivePaths`。本地读到的目录筛选会遍历子路径。跟到 `DirectoryBundle`，核对包名，再看规则如何通过 `SetPrimaryAssetRules` 交给管理器。显式列表也要看最终的 Bundle 数据，别只数目录返回值。

**第二站**　`Source/Runtime/Engine/Private/AssetManager.cpp` 的 `UpdateManagementDatabase`。从 `CachedAssetBundles` 找到刚才的直接目标。看 `Rules.bApplyRecursively` 将它们送往哪里。在这份实现中，递归管理按优先级从高到低处理，非递归的直接关系另行加入。于是“给非递归标签调高 Priority 就能排除所有来源”这句话就解释不了两条都直接指定的规则。

**第三站**　进 `ShouldSetManager`。给同一目标记下 `IsDirectSet`、`TargetHasExistingManager`、`TargetHasDirectManager` 和返回值。已有更高优先级管理者时，一条间接路径可能被拒绝，直接路径仍可登记并停止继续传播。地图还有特殊分支。这就是为什么本课先用独立材质，最后才换回启动地图。

**第四站**　回到 EX04 的 `GetPackageManagers` 和 `GetPrimaryAssetSetChunkIds`。把上面发生的管理关系变化，与后面的 Chunk 去冗余分开记录。最后再看 EX06 的响应文件。

</details>

<details>
<summary>一个标签要求打，另一个要求不打，UE 听谁的？</summary>

假设一个标签要求 Always Cook，另一个同级管理者要求 Never Cook。此时不要拿两个 Chunk 编号挑较小的。沿 `GetPackageCookRuleManagers`、`GetPackageCookRule` 和 `CalculateCookRuleUnion` 查看哪些规则参与合并，留意同优先级相互矛盾的诊断。记录开发构建和生产构建的规则差异。只在隔离副本里制造冲突，预期可能出现构建错误。

正确的修复要先回答哪边的需求成立。若首屏必须显示它，就移出禁止范围。若资源只供内部测试，就移除首屏对它的生产依赖。最后确认一次无冲突的全量 Cook。

</details>

---

**Epic 资料**　[创建与审计 Label · 5.8](https://dev.epicgames.com/documentation/unreal-engine/preparing-assets-for-chunking-in-unreal-engine?application_version=5.8) · [规则字段 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FPrimaryAssetRules) · [汇总 Cook 规则 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/CalculateCookRuleUnion?lang=en-US)

源码路径从 `Engine/` 算起。按本地 UE 5.7.4 分支核对，其他分支可按函数名搜索。[验证范围与复现实验](build-lab/README.md)

[← EX04](EX04-asset-manager-chunk-ids.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX06 →](EX06-chunk-manifests.md)
