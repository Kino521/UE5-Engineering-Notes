# EX01-04　UE 如何建立资源之间的管理关系

[上一课](03-primary-asset-label.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [源码位置](../EX01-shared-asset-chunk-rules.md#源码位置)

现在，抽屉里有两张单子。你拿起集市那张，马上知道要备金框和海报。换个位置试试。你站在仓库，手里只有一只金框，**谁订了它？**

只有两张单子时，翻一遍就能答。项目里有几百个活动、几万件物品，要是每拿起一件就从头翻所有订单，同一张单子会被翻很多次。仓管员会在收单时顺手做件事。每个货架上放一张卡，写下谁订了这里的货。

![左边两张单据，中间三次点名，右边按贴图反查。金框有两名管理者，海报只有一名。](04-lookup.svg)

**拿纸把右边盖住。** 读大厅单，给金框记一次「大厅」。读集市单，再给金框记一次「集市」，顺手给海报记一次「集市」。现在把左边盖住，能回答仓管员了吗？这就是为什么源代码里既有 `AddDependency`，又有 `AddReferencer`。

### 自己改一次名单

[下载离线实验页](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/EX01/04-lab.html) · [查看文件](04-lab.html)。下载后用浏览器打开，先按「集市取消金框」，再按「恢复两张单」。只看右边的管理者一栏和去重后那一栏。哪一行变了？读完本页末尾再试「两个活动各带一份」。这是可随时复原的教学模拟，下面再去 UE 看真实数据。

## 先用 UE 观察一个容易误判的现象

选中 `T_Frame`，右键 **Reference Viewer**，看左边有哪些来源。在工具栏的引用筛选里找管理引用显示选项（英文常见为 **Show Management References**）。打开 **Tools → Audit → Asset Audit**，让编辑器准备管理数据，再刷新引用图。若这个项目还没启用分组，后面按第 5 课开启 **Generate Chunks** 后再对照预览。只想看直接关系时把深度调到一层。

看到 `PAL_Fair` 连向金框，先看线代表哪种关系。手选名单存了软引用，管理器又可以据此建立管理关系。**同一对资产之间可以同时有不止一种关系。** 界面选项、数据刷新和筛选都会影响显示。最终以接下来的 `Manage` 查询为准。

| 你刚做的事 | 能说明什么 | 还不能说明什么 |
| --- | --- | --- |
| 控件的画刷选了金框 | 控件使用这张图，存在内容引用 | 这个控件有权给金框指定 1001 |
| 集市标签手选金框，管理关系建好 | 集市是金框的一个管理者 | 最终一定在集市包里写一份 |
| 打开成品包找到金框 | 这次构建确实把它写进了这个文件 | 最初是谁提出要它 |

## 建表，沿着一张集市单走

下面的位置从 `Engine/Source` 算起。打开 `Runtime/Engine/Private/AssetManager.cpp`，搜 `UpdateManagementDatabase`。可以把这次调用看作仓管员整理货架卡的时刻。

**第一步，取单。** 第 4430 行附近调用 `ApplyPrimaryAssetLabels`，后者在 4644 附近。上节的手选路径在 `CachedAssetBundles` 里能按 `PrimaryAssetLabel:PAL_Fair` 找到。某些调用会复用已有数据，刚改完先保存，必要时用一次新的 Cook 进程观察。

**第二步，把对象地址变成包名。** 第 4480–4505 行遍历 Bundle 的路径，取 `GetPackageName()`，再排序、去重。下面是集市那张单里一项的变化。

~~~text
挑选对象时   /Game/PakLab/Art/T_Frame.T_Frame
按包登记时   /Game/PakLab/Art/T_Frame
管理者       PrimaryAssetLabel:PAL_Fair
~~~

同一张单里两个来源都选中了同一个包，记一次就够。大厅的单子独立处理，所以它也能留下自己的名字。这里没有删掉第二位订货人。

**第三步，决定还要不要往下找。** 第 4508–4510 行看 `Rules.bApplyRecursively`。这两张单都关了递归，配对进入 `NoReferenceManagementMap`。名字容易误读，只数本课两张图，它里面仍然有三对关系。第 4535–4538、4553–4561 行的回调返回 `SetButDoNotRecurse`，意思是「把这一对记下来，到这儿就停」。随后调用注册表的 `SetManageReferences`。

| 管理者 | 目标包，只列末尾 | 在哪里选中的 |
| --- | --- | --- |
| `PAL_Lobby` | `T_Frame` | 大厅单第 1 项 |
| `PAL_Fair` | `T_Frame` | 集市单第 1 项 |
| `PAL_Fair` | `T_Poster` | 集市单第 2 项 |

**第四步，一对关系怎样支持两个方向？** 打开 `Runtime/AssetRegistry/Private/AssetRegistry.cpp`，在 `SetManageReferences` 第 10279–10281 行附近停。只看集市与金框这一对。下面用容易认的变量名改写这两次操作。

~~~cpp
// 示意。实现在这里把金框叫 ModifiedNode，把集市叫 ManagerNode。
Frame->AddReferencer(Fair);                 // 将来拿着金框，可以找回集市
Fair->AddDependency(Frame, Manage, Properties);    // 从集市出发，知道这条边属于管理关系
~~~

当大厅那一对也写完，金框的反向来源就包含两张单。这里说的「卡」是内存里的关系数据，不会改写金框像素，也不会在目录里多出一份金框。

## 查表，手里只有金框时怎么走回来？

换到后面分包的时刻。`GetPackageManagers(PackageName, true, Managers)` 带着长包名来，查找顺序和刚才相反。

1. `AssetManager.cpp` 第 4097–4098 行，`GetPackageManagersInternal` 调用 `GetReferencers`，明确要求类别为 `Manage`。所以连着金框的普通控件不会光凭一条画刷引用就变成管理者。
2. 沿 `Runtime/AssetRegistry/Private/` 下的 `AssetRegistry.cpp` 3520、`AssetRegistryState.cpp` 1987、`DependsNode.cpp` 326 附近读。先按标识找到节点，再从反向来源中核对类别与属性。这也解释了上一步为什么要在两个方向都留记录。
3. 回到 `AssetManager.cpp` 4100–4111，提取有效主资产 ID，合并同一管理者的属性。4113–4136 处理 `true` 的含义。若活动本身还有上级管理者，也向上找。这里查的是「谁管理谁」，第 7 课的「安装 1001 前保证有 0」另有一张依赖表。

**现在得到的还是名字，连 1001 这个数字都没有读。** 下一步才会把这些名字交给查规则的函数。

## 用一次看似没变化的实验验收

先记下两位管理者，再从 `PAL_Fair` 只移除金框，保存并重建管理数据。分别观察 `AssetManager.cpp` 第 5122 行的 `ManagersSet` 和调用结束时的数组。若这时还没配打包，先用下方表格预测，第 5 课给出进入断点的方法。

| 集市是否手选金框 | 金框的管理者 | 第 6 课算出的组号 |
| --- | --- | --- |
| 选 | 大厅、集市 | `[0]` |
| 取消 | 大厅 | `[0]` |

为什么两次结果一样？第一次两边都要，首包已提供，集市能省一份。第二次从头到尾就只有大厅要。**只看成品有一个 0，分不清这两种过程。** 所以定位标签问题要去看 `ManagersSet`。做完把金框加回集市并保存。

## 配套视频与阅读

- [Epic · Asset Manager Explained，19:10 资产集合](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=1150s)　对应前半段，先看名单怎么组织。
- [同一课，38:08 调试和审计](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=2288s)　对照编辑器查资产。上面两处登记和反查的 C++ 细节由本课补充。
- [Epic 中文 · 引用查看器](https://dev.epicgames.com/documentation/unreal-engine/reference-viewer-in-unreal-engine?lang=zh-CN)

---

[上一课](03-primary-asset-label.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [下一课 · 从 Cook 入口追踪分包源码](05-cook-to-manifest.md)
