# EX01-03　PrimaryAssetLabel 怎么创建、保存和读取

[上一课](02-manager-and-registry.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [源码位置](../EX01-shared-asset-chunk-rules.md#源码位置)

策划说「集市用两张图，大厅只用金框。下周整场集市可能还要调包。」每张图上都写组号会怎样？改一次活动就要逐个打开资产。我们把经常一起变化的东西放在一张单子上。

想想超市的购物清单。单子上写着「买什么」和「送到哪儿」。改收货地址时，购物车里那两件商品都不用改。UE 的 `PrimaryAssetLabel` 就很适合做这种单子。

## 在编辑器里填两张需求单

打开 `Labels` 文件夹。在空白处点右键，选 **Miscellaneous（杂项）→ Data Asset（数据资产）**。弹窗里搜索 `PrimaryAssetLabel`，选择引擎自带的类型。建两次，分别取名 `PAL_Lobby`、`PAL_Fair`。这里不创建蓝图子类。

双击打开标签，按表填写。`Explicit Assets` 右边点 `+` 就能加一行，展开后选对应的纹理。两张单子要选**同一份** `T_Frame`。

| 详情面板里的字段 | 大厅 `PAL_Lobby` | 集市 `PAL_Fair` | 这次为什么这么填 |
| --- | --- | --- | --- |
| Chunk ID | `0` | `1001` | 大厅随首包，集市准备按需发 |
| Priority | `1` | `1` | 让两边条件相同，单独观察父子组去重 |
| Apply Recursively | 关 | 关 | 先不沿材质等引用继续找图 |
| Label Assets in My Directory | 关 | 关 | 只用下面的手选名单 |
| Explicit Assets | `T_Frame` | `T_Frame` 和 `T_Poster` | 两边都明确要求金框 |
| Cook Rule | Always Cook | Always Cook | 表达要参与构建的意图，第 5 课给两张图另设明确的 Cook 入口 |

点 **Save All**。如果感到操作太多，先看 [Epic 中文图文教程](https://dev.epicgames.com/documentation/unreal-engine/preparing-assets-for-chunking-in-unreal-engine?lang=zh-CN) 的「整理分块计划」。它演示的是按目录选择，这里改用手选，方便让两张标签同时点到一个金框。只观察分组时不需要先搭下载服务器。

![两张标签在详情面板里应该填的值，两个选择框指向同一个资源路径。字段位置为示意。](03-labels.svg)

找不到 **Chunk ID** 时，展开 **Rules**。长得像勾选框的 **Is Runtime Label** 保持关闭。我们只想在做包时用这张单子，运行时界面会读图，无需读取标签。**Explicit Blueprints** 也留空，贴图在 **Explicit Assets** 里选。

**先检查一次。** 关掉两个标签页面，重新打开 `PAL_Fair`。确认 `Explicit Assets` 有两行，分别点右侧浏览按钮，看它们跳到 `Art` 里的哪两个文件。再打开 `PAL_Lobby`，金框也应跳到完全相同的路径。同名且放在别处的复制品是另一个包，后面的去重实验会失效。

## 点 Save 时，UE 究竟保存了什么？

如果你来设计存档，最不划算的做法是把海报像素再拷一份塞进标签。存下它的地址就够了。这样别人能查到标签选了谁，需要显示时再取图。软引用大致就是这种地址。

下面按 **一次保存** 的顺序读。文件都在 `Engine/Source/Runtime/Engine/`，行号对应 UE 5.7.4。

1. **你选了海报。** `Classes/Engine/PrimaryAssetLabel.h` 第 43–44 行，`ExplicitAssets` 是软对象引用数组。属性上还有 `AssetBundles="Explicit"`。这行标记告诉整理名单的代码，要把这里填的路径归到名为 `Explicit` 的一栏。`Rules` 另存组号等配置，字段定义在 `Classes/Engine/AssetManagerTypes.h` 第 66–87 行。
2. **你点击保存。** `Private/DataAsset.cpp` 第 40–49 行，`UPrimaryDataAsset::PreSave` 调用 `UpdateAssetBundleData` 并刷新资产信息。它是虚函数，实际对象是标签，执行会进入 `Private/PrimaryAssetLabel.cpp` 第 33 行。
3. **为什么又回到父类？** 标签第 35 行调用 `Super::UpdateAssetBundleData()`。父类在 `DataAsset.cpp` 第 30–36 行处理各类主数据资产都能用的属性标记。`Private/AssetManager.cpp` 的 `InitializeAssetBundlesFromMetadata` 及其递归实现 `InitializeAssetBundlesFromMetadata_Recursive` 在 5552、5580、5621、5647 行附近读标记和软引用，把路径交给 `AddBundleAsset`。手选的两张图就是这样进入 `Explicit` 那一栏的。
4. **回到标签自己的代码。** `PrimaryAssetLabel.cpp` 第 45–69 行可按目录补充资产，72–90 行还可按集合补充。我们没开这些选项。到第 95 行，`SetPrimaryAssetRules` 把这张主资产的规则登记给管理器。到这里，名单与编号已经能通过同一个 ID 对上。

把调试器里的字段译成三行，集市这张单子大概长这样。它是读数示意，实际资产由 UE 序列化，无需自己写配置文件。

~~~text
主资产 ID    PrimaryAssetLabel:PAL_Fair
Explicit    /Game/PakLab/Art/T_Frame.T_Frame
            /Game/PakLab/Art/T_Poster.T_Poster
规则         ChunkId = 1001，Priority = 1，bApplyRecursively = false
~~~

**Bundle 和 Chunk 都能分组，为什么要两个名字？** 前者是单子里的一栏，可以用名字区分用途，例如角色的大厅预览图和进战斗才用的模型。后者是交付时的组号。大厅和集市的手选栏都叫 `Explicit`，却能分别写 0 和 1001。这就说明名字不能拿去当发货编号。

## 关掉编辑器，打包进程又怎么知道？

保存过程中留在内存里的对象会消失。新进程扫描主资产时，可以从资产记录取得 `TaggedAssetBundles`，在 `AssetManager.cpp` 第 1660–1662 行附近缓存。准备管理关系时，`ApplyPrimaryAssetLabels` 会加载标签。`DataAsset.cpp` 第 105–112 行的 `PostLoad` 也会更新 Bundle 数据，于是又有机会按当前设置登记规则。**保存时更新和下一次读取是两次执行。** 想观察第二次，给新进程下断点，别在 Save 后一直按单步。

### 做一次可撤销的小实验

把 `PAL_Fair` 中的金框移走，海报留下，保存再重开。大厅的金框仍然在，`Art` 下的两张图也都在。你改动的是一张需求单。**把金框重新加回集市并保存**，下一课才会查到两个管理者。

还可以预测一个容易点错的选项。标签在 `Labels`，图在隔壁 `Art`。只勾 **Label Assets in My Directory** 会扫描标签所在目录及子目录，不能跨到同级的 `Art`。而 **Apply Recursively** 决定是否顺着已选资产的依赖继续找。前者看文件夹，后者看引用。上面的练习都关掉，方便单独认识手选名单。

## 配套视频与阅读

- [Epic · ChunkDownloader Explained，16:15–27:39](https://www.youtube.com/watch?v=h3A8qVb2VFk&t=975s)　边看分块演示边找到自己的标签面板。视频里的内容与目录可以不同，重点看怎样把编号交给 UE。
- [Epic · Asset Manager Explained，19:10–20:30](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=1150s)　听 Asset Bundles 的用途，再回头找 `Explicit` 这个名字。
- [标签 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UPrimaryAssetLabel) · [规则字段](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FPrimaryAssetRules)

---

[上一课](02-manager-and-registry.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [下一课 · UE 如何建立资源之间的管理关系](04-management-database.md)
