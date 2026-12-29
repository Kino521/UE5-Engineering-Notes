# EX01-02　为什么 UE 需要 Asset Manager 和 Asset Registry

[上一课](01-design.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [源码位置](../EX01-shared-asset-chunk-rules.md#源码位置)

还记得刚才导入的两张图吗？美术能在 Content Browser 搜出 `T_Poster`。运营接着问「第一次进游戏就得下载这张海报吗？」你能从搜索结果回答他吗？

现在先别建标签。**我们故意停在 UE 认识海报，却还没人告诉它集市该怎么发的时刻。**

## 一间图书馆里的两种工作

学校图书馆有一套目录。你搜《西游记》，看到作者、书架号和出版社。老师布置暑假阅读时，直接把这本书列进二年级书单。明年三年级也要读，老师再加一张书单。图书馆不用挪书，也不用把同一本书变成两本。

![左边是两条资产记录，右边是大厅和集市日后要填的需求。海报的位置本身推不出交付时机。](02-registry.svg)

| 在游戏里问的问题 | 谁能答 | 这一刻能答到哪儿 |
| --- | --- | --- |
| 有叫 `T_Poster` 的资产吗？类型是什么？ | Asset Registry，资产注册表 | 已有一条记录，能查到包名和 `Texture2D` 类型 |
| 哪些包引用了它？ | Asset Registry 的依赖查询 | 能查已登记的包引用。现在还没做 UI，可能没有来自界面的引用 |
| 谁决定它随集市发？ | Asset Manager，资产管理器 | 我们还没给集市写规则，不能凭文件名猜到 1001 |
| 规则确定后，反查哪些标签管这张图？ | 管理器去问注册表 | 要等第 4 课把管理关系登记好 |

这两个系统会合作。老师负责定书单，图书馆也能把书单里的关系记下来，方便按书名反查。**决定关系的人和保存关系的地方可以分开。**

## 用 UE 做一次「没有标签」的检查

1. 在 Content Browser 选中 `PakLab/Art`，切到列表或列视图，搜 `T_Poster`。悬停看类型、路径。清掉搜索框后应该能看到两张图。如果连海报都搜不到，先查导入、保存和当前搜索目录。
2. 右键海报，打开 **Reference Viewer（引用查看器）**。把海报放在中间，左边看谁用它，右边看它用了谁。此时留一张自己的截图，供第 4 课对照。它即使孤零零地在中间，注册表也认识这张图。
3. 打开 **Edit → Project Settings → Asset Manager → Primary Asset Types to Scan**。找 `PrimaryAssetLabel` 这一行，关注 **Directories** 和排除目录。默认扫描 `/Game` 的项目已覆盖 `/Game/PakLab/Labels`。记下你的值，暂时不动它。

第三步问的是哪些特殊资产能当「书单」。普通贴图在 Content Browser 里看得见，并不能证明存放标签的目录被这一项覆盖。把每张纹理都加成主资产也解决不了这个问题。

## 源码里，老师拿到的是书还是目录卡？

打开 `Engine/Source/Runtime/Engine/Private/AssetManager.cpp`。先搜函数名，再参考本课核对的 UE 5.7.4 行号。

| 停下来看的地方 | 正在做的事 | 对我们有什么用 |
| --- | --- | --- |
| `StartInitialLoading` 附近，4145–4152 | 开始按项目设置扫描主资产类型 | 你刚才在设置里看见的范围在这里开始起作用 |
| `ScanPrimaryAssetTypesFromConfig` 附近，3802–3824 | 按类型和扫描路径请求查找 | `PrimaryAssetLabel` 是类型，`/Game` 是去哪里找 |
| `ScanPathsForPrimaryAssets` 及后续登记，1279、1430、1660–1662 | 从注册表记录得到主资产资料，缓存可用的 `TaggedAssetBundles` | 第 3 课保存的书单能按 ID 找到 |
| `GetPackageManagersInternal`，4097 附近 | 向注册表反查 `Manage` 关系 | 打包金框时不用逐张打开所有标签 |

如果注册表仍在收集文件，扫描工作可能延后，看 4369 附近的处理。在编辑器启动阶段错过断点，可以下好断点再启动练习工程。第 3 课建完标签再观察，比盯着空目录更有效。

在调试器里，这三个名字分别解决不同问题。

~~~text
FAssetData            目录卡，能读包名、类型、标签等信息
FPrimaryAssetId       书单的编号，例如 PrimaryAssetLabel:PAL_Fair
UTexture2D            真正加载后可以交给界面显示的贴图对象
~~~

假设集市有五百张大图。为查哪个活动要它们就把五百张纹理全部加载，开销会很大。先查记录和路径，真正显示海报时再加载像素，才有机会控制内存。构建规则时 UE 也可能主动加载小小的标签对象，后面会看到 `ApplyPrimaryAssetLabels`。加载一张单子和加载它列出的全部纹理是两件事。

## 你能判断是哪一边出问题吗？

同事说「我能双击打开海报，为什么没出 1001？」先让他拿出集市的书单，检查有没有被扫描、写了什么号。双击成功只能说明贴图能被编辑器读到。等第 3 课有了书单，再找这条联系。

## 配套视频与阅读

- [Epic · Asset Manager Explained，02:50–04:14](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=170s)　对照刚才的搜索，听 Asset Registry 能告诉你什么。
- [同一课，04:14–08:54](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=254s)　听完设计原因与组件，再说说谁该决定集市归哪组。
- [Epic 中文 · 资产管理](https://dev.epicgames.com/documentation/unreal-engine/asset-management-in-unreal-engine?lang=zh-CN) · [资产注册表](https://dev.epicgames.com/documentation/unreal-engine/asset-registry-in-unreal-engine?lang=zh-CN)

---

[上一课](01-design.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [下一课 · PrimaryAssetLabel 怎么创建、保存和读取](03-primary-asset-label.md)
