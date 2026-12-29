# EX01-07　共享资源、优先级和父子分包规则

[上一课](06-get-package-chunk-ids.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [源码位置](../EX01-shared-asset-chunk-rules.md#源码位置)

美术问你「同一张图同时进两个活动包，能不能把集市的 Priority 改成 100，强制只留集市那一份？」

先别改。设想两家分店都订了同一种礼品袋。总店说一店优先级更高，二店顾客就可以去一店取袋子吗？只有当你知道顾客**一定先去过一店，而且拿到过袋子**，才有理由省掉二店那一份。

![同一张金框的三个实验。零组已含金框时可以省一份。两个可选活动互不依赖时都要带。把一组设为另一组的前置后，只有前置需要带。](07-parents.svg)

## 先把三种「优先」分开

| 你想解决的事 | 去哪里改 | 看哪项证据 |
| --- | --- | --- |
| 两个活动沿着材质引用都找到了这张图，该让谁管理它？ | 标签的 `Priority` 和 `Apply Recursively` | 第 4 课的 `ManagersSet` 里还有谁 |
| 已有多个组号，这个组可不可以省掉副本？ | 确认分组之间的前置关系 | 第 6 课 `RemoveRedundantChunks` 之前和之后 |
| 已挂载的两个 Pak 里有同路径文件，游戏读哪份？ | 运行时挂载和文件查找顺序 | [第 128 课](../128-mount-point-path-pak-order.md) 的实际读取结果 |

**优先说话、能不能借、最后读哪份，是三个先后不同的问题。** 先做前两个，别把运行时的加载顺序带进来。

## 实验 A　大厅 0，集市 1001

沿用前面的两张单子，两边都明确选金框，只有集市选海报。递归关，Priority 都填 1。打开 **Tools → Audit → Asset Audit**，把两张图加入，查看 Chunks 列。编辑器能先给你线索。下面的表对应的是构建时的数组，成品检查放到第 8 课。

| 当前这张图 | 查到的候选 | 1001 的祖先 | 祖先也要这张图吗？ | 保留 |
| --- | --- | --- | --- | --- |
| 金框 | `[0, 1001]` | 0 | 是 | `[0]` |
| 海报 | `[1001]` | 0 | 否 | `[1001]` |

**把海报那一行再读一遍。** 1001 确实依赖 0，可是 0 没带海报，所以不能省。引擎也没有自动把海报提到 0。它只检查现有名单。

## 实验 B　让两个活动都能单独安装

还没给大厅做真实控件时，把 `PAL_Lobby` 的 **Chunk ID 从 0 改成 1002**。现在把这张单子当作「滑雪场」的需求单，名字先别改。保持图片、目录、优先级和递归都不动。保存，另做一次完整构建。

假设入口无已有编号，1001、1002 都只依赖 0。金框候选为 `[1001, 1002]`。只装滑雪场的玩家拿不到集市，反过来也一样。0 没有金框，所以两份都得留。海报依旧只有 `[1001]`。

**再只改 Priority。** 保持 B 的编号，把集市优先级改成 100，保存并刷新管理数据。预期金框仍有两名管理者，仍有两个组号。要是你猜「改成 100，1002 就会输」，下面四处代码能解释为什么没输。试完把 Priority 恢复为 1。

## Priority 在哪一步才有机会起作用？

打开 `Engine/Source/Runtime/Engine/Private/AssetManager.cpp`。

1. 在 `UpdateManagementDatabase` 的 4508 行，关了递归的配对放在 `NoReferenceManagementMap`。我们手选金框的两张单都走这里。
2. 4535–4538、4553–4561 行，这批配对使用直接登记的回调，结果为 `SetButDoNotRecurse`。没有在这里比较两个 Priority 决出唯一赢家。
3. 如果让规则沿依赖传播，4508、4519、4542–4550 行会按优先级从高到低处理递归分组。`ShouldSetManager` 在 4333–4343 附近遇到已有更高优先级管理者时，后来**间接找到**的可能会被拒绝。后来**直接点名**的仍可登记，但不继续向外扩展。其他直接管理者、地图等还有各自条件。
4. 到 5143–5148 行，循环只从现存管理者取有效组号。此时再找「保留优先级最高的组」那句，会找不到。管理者名单在前面已经形成。

### 真想观察优先级，换一种找图方式

开一个练习副本，保留 B 的两个可选组号。用两只不同的材质表示两个不同展台，各自间接用到金框。这样可以把「亲手写了直尺」改成「只写文具袋，打开才发现直尺」。

1. 在 `Art` 新建两个 Material，分别叫 `M_Fair`、`M_Ski`。打开每个材质，把 `T_Frame` 拖进图表，将 Texture Sample 的 RGB 接到 Base Color，Apply 并保存。用引用查看器确认两只材质都引用同一张图。
2. 两张标签都移除手选金框。集市改选 `M_Fair`，滑雪场那张改选 `M_Ski`。两边打开 **Apply Recursively**，仍关闭目录选取。其余管理者不要直接选金框。
3. 先让两边 Priority 相同，记录金框的 `ManagersSet`。再仅提高集市 Priority，重建后在 `ShouldSetManager` 观察目标为金框的调用，特别看 `TargetHasExistingManager` 与 `IsDirectSet`。当高优先级先取得管理权、低优先级沿材质间接到达时，后者可以在此被挡住。
4. 如果两轮没区别，先看目标究竟是不是金框、是否发生了递归、有无别的直接管理者、依赖类别是否允许传播。只看 Pak 数量很难区分这些原因。更完整的材质案例见 [EX05](../EX05-primary-asset-label-rules.md)。

即使操作真的让金框只随集市交付，只装滑雪场的玩家依旧可能缺图。**改变管理权不会替玩家下载缺的那一份。** 后面的打包练习回到原工程，别把两只材质夹带进去。

## 让组号小的那个反而消失

在 `Engine/Source/Editor/UnrealEd/Private/Commandlets/ChunkDependencyInfo.cpp` 找三段。

| 源码位置 | 动作 | 用金框来读 |
| --- | --- | --- |
| `BuildChunkDependencyGraph`，93–102 | 普通非零组没指定父组时补上 0 | B 中 1001、1002 都依赖 0 |
| `AddChildrenRecursive`，127–142 | 每个子组记下自己的祖先 | 如果 1001 依赖 1002，1002 又依赖 0，1001 的祖先就有两个 |
| `RemoveRedundantChunks`，146–159 | 倒着遍历数组，祖先也在当前数组里时，删当前子组并停止查它 | 若候选是 `[1001, 1002]` 且 1002 是 1001 的父组，删的是 1001 |

为什么倒着删？数组中间删掉一项，后面的元素会前移。倒着看，前移的那些已经检查过，不会漏掉下一个待查元素。这个循环只做删除，没有把兄弟组共同拥有的图主动提升到父组。

**选做实验 C。** 仅限 UE 5.7.4 这份类位于 UnrealEd 的空白练习副本，且没有为 1001 配过父组。保持 B 的直接点名，在 `Config/DefaultEngine.ini` 的对应节加入下列一项，保存、重启并完整构建。其他分支先从 `ChunkDependencyInfo.h` 核对模块和配置字段。

~~~ini
[/Script/UnrealEd.ChunkDependencyInfo]
+DependencyArray=(ChunkID=1001,ParentChunkID=1002)
~~~

在第 156 行观察 `ChildToParentMap` 中 1001 对应的集合。若确实含 1002，金框只留 `[1002]`，海报仍是 `[1001]`。这样就能排除「UE 永远取最小号」的猜测。代价是今后要进集市，交付流程必须先保证 1002 已安装可读。配置本身不会替你兑现这个承诺。验证后移除本次新增项，重启，恢复 A 的 `0 / 1001`。

## 配套视频与阅读

- [Epic · Asset Manager Explained，33:46–38:08](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=2026s)　对照规则面板。父子数组和优先级的反例在本页按源码推演，视频用于熟悉配置。
- [Epic · Creating Optional Content for Unreal Games](https://www.youtube.com/watch?v=xqlS6iNGhL8)　带着「只安装一种可选内容时，公共资源从哪里来」去看标签方案。
- [Epic · 分块与烘焙](https://dev.epicgames.com/documentation/unreal-engine/cooking-content-and-creating-chunks-in-unreal-engine?lang=zh-CN) · [UChunkDependencyInfo](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/UChunkDependencyInfo?lang=en-US)。较新的公开 API 把这个类列在 CoreUObject，可见配置节名需要结合分支确认。

---

[上一课](06-get-package-chunk-ids.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [下一课 · 完整 UE 工程打包与结果验证](08-package-and-verify.md)
