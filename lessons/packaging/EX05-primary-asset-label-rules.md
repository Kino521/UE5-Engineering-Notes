# Pak 分包实战 05 · 把 Priority 调到 100，为什么还会重复？

[← EX04](EX04-asset-manager-chunk-ids.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX06 →](EX06-chunk-manifests.md)

**拆开目录选择、依赖递归、Priority 与 CookRule 冲突**　｜　约 85 分钟，构建等待另计

## 01　先设一个看起来万无一失的规则

把 `PAL_Shared` 的 Priority 设为 100，Chunk ID 设为 1002。活动组 1001 的 Priority 只有 1。现在把印章交给同事检查。对方说两个包里都有。你把 100 改成 1000，重新等了二十分钟，结果没动。

先把设置面板合上。你想让高优先级规则做什么？阻止活动沿着材质继续接管印章，还是取消活动策划**亲手填进去**的 Explicit Assets？两种行为的代价不一样。后一种还会悄悄改写另一位同事明确要求交付的清单。

![目录子项可以被直接选中，目录外的引用需要另一条管理路径。](EX05-design.svg)

拿一支笔，先在目录里的资产旁画实心点，再用箭头连出资产引用。关掉 Apply Recursively，擦掉的是沿引用继续传播的机会。已经通过目录或列表选中的实心点还在。

## 02　把面板里的控件放回执行时刻

创建标签请用 Content Browser → Data Asset → **PrimaryAssetLabel**。先用引擎提供的原生类型，检查 Project Settings → Asset Manager 中 Primary Asset Types to Scan 的类型、目录和排除项。保存被选资源和标签后再启动新的 Cook。不要用蓝图派生的 Label 做这次分包对照。

| 设置 | 用纸笔模拟 | 最快的反证 |
| --- | --- | --- |
| Label Assets in My Directory | 先圈出目录命中的集合 | 把无任何引用的贴图放进子目录 |
| Explicit Assets | 把圈外的名字逐一写进名单 | 加一张完全不在该目录的图 |
| Apply Recursively | 决定是否尝试沿依赖继续传播 | 让材质引用目录外、未显式指定的图 |
| Priority | 管理关系竞争时的处理依据之一 | 同时对比直接选中和间接传播 |
| Cook Rule | 影响是否要求或禁止 Cook | 比较 Cook 请求和目标结果 |
| Chunk ID | 已管理包的交付组候选 | 在 EX04 的两个数组处观察 |

`Is Runtime Label` 涉及运行时能否使用标签资产本身。不要用它的开关证明标签管理的每张贴图是否已交付。`ChunkId = -1` 表示该规则未指定编号，仍可能有其他来源。

## 03　一个“递归”藏在目录里，另一个藏在引用图里

**第一站**　`Source/Runtime/Engine/Private/PrimaryAssetLabel.cpp` 的 `UPrimaryAssetLabel::UpdateAssetBundleData`。观察目录过滤器的 `PackagePaths` 和 `bRecursivePaths`。本地读到的目录筛选会遍历子路径。跟到 `DirectoryBundle`，核对包名，再看规则如何通过 `SetPrimaryAssetRules` 交给管理器。显式列表也要看最终的 Bundle 数据，别只数目录返回值。

**第二站**　`Source/Runtime/Engine/Private/AssetManager.cpp` 的 `UpdateManagementDatabase`。从 `CachedAssetBundles` 找到刚才的直接目标。看 `Rules.bApplyRecursively` 将它们送往哪里。在这份实现中，递归管理按优先级从高到低处理，非递归的直接关系另行加入。于是“给非递归标签调高 Priority 就能排除所有来源”这个预测已经站不住了。

**第三站**　进 `ShouldSetManager`。给同一目标记下 `IsDirectSet`、`TargetHasExistingManager`、`TargetHasDirectManager` 和返回值。已有更高优先级管理者时，一条间接路径可能被拒绝，直接路径仍可登记并停止继续传播。地图还有特殊分支。这就是为什么本课先用独立材质，最后才换回启动地图。

**第四站**　回到 EX04 的 `GetPackageManagers` 和 `GetPrimaryAssetSetChunkIds`。把上面发生的管理关系变化，与后面的 Chunk 去冗余分开记录。最后再看 EX06 的响应文件。

## 04　请你制造一次 Priority 失效

空白项目中建 `/Game/LabelLab/A/M_A`、`/Game/LabelLab/B/M_B` 和 `/Game/LabelLab/Outside/T_Seal`。两个材质实际采样同一张印章。另建 `A/Sub/T_Unused`，谁也不引用它。两个原生 Label 分别放入 A、B。启用目录选择与 Always Cook，编号 1001、1002，兄弟组，无启动地图引用。先别选 Explicit Assets。

| 批次 | 只改上一轮一个条件 | 先观察，再解释 |
| --- | --- | --- |
| A | 两边递归打开，优先级同为 1 | 两条间接路径有没有都进入管理集合？保存实际结果 |
| B | 把 B 的优先级改成 100 | 对照 `T_Seal` 的管理者，低优先级路径在哪里停止？ |
| C | A 的 Explicit Assets 加入 `T_Seal` | A 现在能否直接管理印章？这次不要改 Priority |
| D | 关闭 A 的 Apply Recursively | 查 `A/Sub/T_Unused` 与显式印章是否仍在直接集合 |
| E | 只移除 A 对印章的显式选择 | 印章与 `T_Unused` 哪个先离开 A 的管理集合？ |

D 到 E 只移除了一个直接选择。即使印章仍受 B 管理、最终画面完全不变，你也能利用变化的 **A 的直接集合** 证明这次操作究竟改变了什么。实验后把 A 的设置恢复，保留各轮记录。

## 05　当规则冲突发生在 Cook 阶段

假设一个标签要求 Always Cook，另一个同级管理者要求 Never Cook。此时不要拿两个 Chunk 编号挑较小的。沿 `GetPackageCookRuleManagers`、`GetPackageCookRule` 和 `CalculateCookRuleUnion` 查看哪些规则参与合并，留意同优先级相互矛盾的诊断。记录开发构建和生产构建的规则差异。只在隔离副本里制造冲突，预期可能出现构建错误。

正确的修复要先回答哪边的需求成立。若首屏必须显示它，就移出禁止范围。若资源只供内部测试，就移除首屏对它的生产依赖。最后确认一次无冲突的全量 Cook。

**收工题**　标签里只看到 1001，硬盘上却有两个名称带 1001 的 Pak。需要继续调 Priority 吗？先查这两个文件究竟来自两份分配，还是同一份分配写成了两卷。

---

**Epic 资料**　[创建与审计 Label · 5.8](https://dev.epicgames.com/documentation/unreal-engine/preparing-assets-for-chunking-in-unreal-engine?application_version=5.8) · [规则字段 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FPrimaryAssetRules) · [汇总 Cook 规则 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/CalculateCookRuleUnion?lang=en-US)

源码相对 `Engine/`，实现细节取自本地 UE 5.7.4 分支静态阅读。链接标注查阅时的文档版本。[验证范围与复现实验](build-lab/README.md)

[← EX04](EX04-asset-manager-chunk-ids.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX06 →](EX06-chunk-manifests.md)
