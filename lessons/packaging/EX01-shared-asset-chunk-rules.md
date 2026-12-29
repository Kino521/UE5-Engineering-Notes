# EX01　大厅和活动都要这张金框，手机要下载几份？

玩家刚装好游戏，打开大厅，头像外面有一圈金框。第二天「雪山集市」开了。玩家点进去，奖励格子外面也有一圈一模一样的金框。

美术只画了一张图，叫 `T_Frame`。程序在两个界面里都用了它。

**如果你负责打包，会把它放在哪里？**

![大厅头像框和雪山集市的礼盒框共用同一张图。大厅先到手机，集市后到。](EX01-frame.svg)

[下载单步演示](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/ex01-chunk-walk.html) · [在 GitHub 查看演示文件](ex01-chunk-walk.html) · [看两个函数](#跟着金框走一遍源码) · [查源码位置](#源码位置) · [跟着做 UE 实验](#在-ue-里做一遍) · [配套视频](#配套视频)

用浏览器打开下载的 HTML，选「大厅和集市的金框」。每点一次「下一步」，都看看方括号里的数字。也可以直接往下读。

## 想想孩子上学要带几把尺子

明天上午有数学课，下午有美术课。两位老师各发了一张用品清单，都写着「直尺」。

你早上会放两把尺子进书包吗？带一把就够了。下午画画时，早上那把尺子还在。

现在换个条件。周末有两个兴趣班，孩子可以只报其中一个。两个班各自发一套材料，孩子也不一定带书包。这时你能让美术班把直尺拿掉，说「隔壁班发过了」吗？

**决定能不能省掉一份的，是用它的那一刻，孩子手边能不能保证已经有一份。** 这就是 UE 分包时要表达的关系。

| 生活里 | 在这个游戏里 |
| --- | --- |
| 早上就背着的书包 | 首次安装就给玩家的内容，我们给它编号 `0` |
| 下午才发的美术材料 | 玩家点击集市才取的内容，编号 `1001` |
| 两份清单都写了直尺 | 大厅和集市都选了 `T_Frame` |
| 下午一定还带着书包 | 集市可以使用首包里的文件。分组规则里，0 是 1001 的父组 |

所以这次把金框留在 **0 组**。集市包只需带上自己独有的东西，比如海报。两处依旧可以引用同一张贴图，无须复制资产，也无须改它的路径。

### 先分清 UE 在谈哪一种「包」

- **Package** 是这次拿来分组的东西。这里看的是保存金框贴图的那个资产文件，长包名是 `/Game/PakLab/Art/T_Frame`。
- **Chunk** 是准备一起交给玩家的一组内容。`0`、`1001` 都是组号。**这节课算的是一张图应该属于哪几组。**
- **Pak** 是后面打出来的文件。一个组能拆成几个文件，也可能采用 IoStore。编号本身不会帮手机发起下载。

下文用传统 Pak 做练习，先约定客户端总有 0 组。项目如果把所有 Pak 都随安装发出，光勾选分包不会让安装包变小。

## 跟着金框走一遍源码

假设在编辑器里，我们新建了两张叫 **PrimaryAssetLabel** 的资产标签。你可以先把它看成一张填好了组号的用品清单。

| 标签 | 写的组号 | 手动勾选了哪些图 |
| --- | ---: | --- |
| `PAL_Lobby` 大厅 | 0 | `T_Frame` |
| `PAL_Fair` 集市 | 1001 | `T_Frame`、`T_Poster` |

为什么故意勾两次？要看懂 UE 怎么处理重复请求，就得让两个地方都明确提出请求。两张标签同优先级，先把递归关掉。再假设这张图之前没被手工分过组。

![TargetChunks 和 OutChunkList 是同一个数组。先找到管理者，读出 0 和 1001，去掉子组的重复项，最后只登记 0。](EX01-chunk-list.svg)

### 谁先来问这张图该分到哪一组？

**Cook** 会把编辑器里的资源处理成目标设备可用的数据。这里看的是一次完整 Cook 接近收尾的时候。引擎已经知道这次做出了哪些资源，接下来要给它们列分组清单。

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
    // 给 Id 对应的分组清单登记这张金框。
}
~~~

**最后一个参数就是那张空表。** 下面两个函数一起给它填内容。等它们执行完，调用者接着读这张表。

### 第一步　`GetPackageChunkIds` 在查什么？

先把函数名念成一句话。**「给我这张图的名字，我来查它应该进哪些组。」**

写标签时，你的思路是「集市要金框和海报」。现在引擎正拿着金框，问题得倒过来问。

> 哪几张标签点名要过我？

`UAssetManager` 是负责管理这些规则的对象。它先保留传进来的已有编号，然后通过 `GetPackageManagers` 向资产注册表反查管理关系。这里查到两张标签。

| 观察的位置 | 此刻能看到什么 |
| --- | --- |
| `PackageName` | `/Game/PakLab/Art/T_Frame` |
| `ExistingChunkList` | `[]`，对应调用前的 `PackageChunkIDs` |
| `ManagersSet` | `PrimaryAssetLabel:PAL_Lobby` 和 `PrimaryAssetLabel:PAL_Fair`，顺序可能相反 |
| `OutChunkList` | 仍然是 `[]`。已经找到两张标签，还没读它们的组号 |

<details>
<summary>对照第一个函数的 C++，为什么还要把 Managers 变成 ManagersSet？</summary>

在 `Runtime/Engine/Private/AssetManager.cpp` 第 5095–5122 行，普通 `/Game/` 包可以抓住下面几个动作读。代码按教学目的简写，省去了变量声明、可选输出和引擎内置资源的特殊处理。

~~~cpp
OutChunkList.Append(ExistingChunkList.GetData(), ExistingChunkList.Num());
GetPackageManagers(PackageName, true, Managers);
Managers.GetKeys(ManagersSet);
return GetPrimaryAssetSetChunkIds(ManagersSet, TargetPlatform,
                                  ExistingChunkList, OutChunkList);
~~~

`Managers` 里有谁在管理它，以及这条管理关系的属性。下一步只需要管理者的 ID，就把这些键取出来。这里的 `true` 让查询还能沿管理关系向上找。父组 0 和子组 1001 的关系要到后面才处理。

</details>

**为什么不直接看这张图在哪个目录？** 金框在美术目录里只存一份。光看目录看不出大厅和集市都需要它。标签允许你保留美术的目录结构，单独表达游戏怎么交付。

### 第二步　`GetPrimaryAssetSetChunkIds` 又做了什么？

第一个函数已经查到了标签。第二个函数接着问 **「这几张标签各自写的是几号？哪些号可以省？」**

在 `AssetManager.cpp` 里会搜到两个同名的函数。第 5130 行附近的重载把集合交给另一个重载。继续往下看第 5136 行，那里才有循环。

| 单步走到这里 | 它刚做了什么 | `OutChunkList` |
| --- | --- | --- |
| `GetPrimaryAssetRules(PAL_Lobby)` | 读大厅标签的有效规则，`ChunkId` 是 0 | `[]` |
| `AddUnique(0)` | 还没记过 0，就添上 | `[0]` |
| 再读 `PAL_Fair`，执行 `AddUnique(1001)` | 1001 和 0 不相同，两个都先留着 | `[0, 1001]` |
| `RemoveRedundantChunks` | 1001 依赖 0，而且这张图已经给了 0。划掉 1001 | **`[0]`** |

这张表假设先读大厅。实际遍历也可能先读集市，看到 `[1001, 0]`，结果一样。

<details>
<summary>对照第二个函数的 C++，哪一行加号，哪一行划掉多余的号？</summary>

下面把 `AssetManager.cpp` 第 5136–5162 行的循环简写出来。实际实现还要统计最大的编号并准备依赖图。

~~~cpp
bool found = false;
for (const auto& id : PrimaryAssets)
{
    const int32 chunk = GetPrimaryAssetRules(id).ChunkId;
    if (chunk == INDEX_NONE) continue;  // 本条没指定，跳过
    found = true;
    OutChunkList.AddUnique(chunk);      // 两个不同的号现在都留着
}
DependencyInfo->RemoveRedundantChunks(OutChunkList);
return found;                          // 返回的是布尔值
~~~

在调试器里，把 `OutChunkList` 放进 Watch，跨过 `RemoveRedundantChunks` 之前看一次，之后再看一次。

</details>

**为什么要分两次去重？** `AddUnique` 只认识数字相不相同。两张单子都写 1001，它能合成一个。可 0 和 1001 明明是两个数字，它怎么知道孩子下午还带着早上的尺子？这就得看组之间的依赖了。

在这份引擎的默认关系里，未另指定父组的普通非零组会挂到 0 下面。`RemoveRedundantChunks` 会看当前编号的祖先有没有也在**这张图的名单**里。只有已经在，才有理由把子组的副本省掉。

- **海报只有 `[1001]`。** 首包没有海报，保留 1001。不能因为有父组就把所有东西扔进首包。
- **印章是 `[1001, 1002]`。** 集市和雪道能独立玩，它们都依赖 0，但 0 没带印章。这里会留下两个号。不能只保留较小的号，否则只下雪道的玩家拿不到章。

### 第三步　`OutChunkList` 是从哪里返回的？

看到「检查返回的 OutChunkList」，你也许会想，函数明明返回 bool，哪里还返回了一个数组？看一个只有三行的 C++ 例子就能分清楚。

~~~cpp
void Fill(TArray<int32>& OutChunkList) { OutChunkList.Add(0); }
TArray<int32> TargetChunks;
Fill(TargetChunks);  // 即便 Fill 返回 void，TargetChunks 也已经是 [0]。
~~~

关键就在 `&`。调用者叫它 `TargetChunks`，函数里叫它 `OutChunkList`，**两个名字指着同一个数组**。你把纸递给我，我在上面写个 0，纸上的字就已经变了。

真正的 `GetPackageChunkIds` 还有一个 `bool` 返回值。对这份引擎的默认实现，下面两件事要分开看。

| 你想知道什么 | 该看哪里 | 本例 |
| --- | --- | --- |
| 管理者的规则里有没有找到有效编号？ | 函数返回的 `bool` | `true` |
| 最终这一步要把金框登记到哪些组？ | 调用者的 `TargetChunks` | `[0]` |

有个特别好的反例。调用之前已经分到了 1001，标签自己的 `ChunkId` 却是 `-1`，表示它没指定组。已有的 1001 被照抄保留。即使返回 `false`，数组里仍有 `[1001]`。在单步演示里选「已有编号的特例」就能看到。

### 两个函数走完，硬盘上就有 Pak 了吗？

还没有。回到调用者，`for` 循环读到一个 0，就调用一次 `AddPackageToManifest`，把金框登记到第 0 组清单。接下来处理海报时，另起一张空表，得到的是 1001。

| 现在翻开清单 | 只看本课两张图 |
| --- | --- |
| 0 组 | `T_Frame` |
| 1001 组 | `T_Poster` |

后面还会整理未分组的资源、处理父子清单中的重复、保存清单，再由构建工具准备真正的写包输入。**划掉的是金框这一行里的 1001。整个集市组还在，海报还在。**

## 为什么 UE 要把这件事拆成两个函数？

想象你在写这段代码。最省事的想法是给每张图加一个整数 `ChunkId`。一开始很顺利，直到集市和雪道要单独发，两边却都用同一枚印章。一个整数写哪一个？只写集市，单独滑雪的人就盖不了章。

往前再想一步。假设集市有五百件道具，运营希望下周把整场活动挪到另一个组。你愿意改五百份资产，还是在「集市」那张单子上改一个编号？这就是按**标签**配置规则、再按**资源**计算结果的好处。

源码里这两件事刚好可以分开做。

| 手里拿着什么 | 想问什么 | 从哪个函数开始 |
| --- | --- | --- |
| 一张贴图的包名 | 之前分过组吗？哪些主资产管理它？ | `GetPackageChunkIds` |
| 已经查好的主资产 ID 集合 | 各自给了什么编号？哪些副本能省？ | `GetPrimaryAssetSetChunkIds` |

这里的「主资产」可以先理解成资产管理器能按 ID 找到、能给它配管理规则的对象。`PAL_Fair` 就是一个。一个项目里地图、游戏自己定义的角色数据等也能承担这个角色，第二个函数因此接受一组主资产 ID。

**拆开后有什么实际好处？** 在 `AssetManager.cpp` 第 4616 行，`UpdateManagementDatabase` 已经拿到了管理者集合，直接调用第二个函数就能算编号，省去再查一次「谁管它」。而在 Cook 里，手上只有贴图包名，就从第一个函数进入。这个调用点能解释为什么第二个函数值得单独存在。

### 源码位置

<details>
<summary>展开查看从编辑器到打包清单的源码文件、行号和调用理由</summary>

下面以本地 UE 5.7.4 分支为准。路径从 `Engine/Source/` 开始。先看表中加粗的三个位置，其余等遇到具体问题再查。行号只用于定位这份分支，其他引擎可以搜函数名。

| 你做了什么 | 源码文件和位置 | 这一站记住什么 |
| --- | --- | --- |
| 你把图填进 Explicit Assets | `Runtime/Engine/Classes/Engine/PrimaryAssetLabel.h` 第 43–44 行 | `ExplicitAssets` 保存手选的软引用，属性上有 `AssetBundles` 标记 |
| 你填了组号和优先级 | `Runtime/Engine/Classes/Engine/AssetManagerTypes.h` 第 66–87 行 | `FPrimaryAssetRules` 把组号、优先级、是否递归和 Cook 规则放到一起 |
| 保存或重新加载标签 | `Runtime/Engine/Private/DataAsset.cpp` 第 30、44、112 行，`Runtime/Engine/Private/PrimaryAssetLabel.cpp` 第 33、35、95 行 | 父类读取带标记的属性，子类还可以按目录选图，并用 `SetPrimaryAssetRules` 登记这张标签的规则 |
| UE 提前记下谁管哪张图 | `Runtime/Engine/Private/AssetManager.cpp` 第 4430、4480–4508、4535–4561 行 | `UpdateManagementDatabase` 从标签取出包名，调用 `SetManageReferences`。本例关了递归，仍会保留手选的直接关系 |
| Cook 准备列分组清单 | `Editor/UnrealEd/Private/CookOnTheFlyServer.cpp` 第 9909、9914 行 | `CookByTheBookFinishedInternal` 先调用 `FinalizeChunkIDs` 算组号，随后 `SaveManifests` 保存清单 |
| **调用者拿着金框来问** | `Editor/UnrealEd/Private/Commandlets/AssetRegistryGenerator.cpp` 第 1880 行调用，第 929、968–978 行处理 | 逐个处理包。先收集已有的编号，再把 `TargetChunks` 传进去 |
| **第一个函数查管理者** | `Runtime/Engine/Private/AssetManager.cpp` 第 5095–5122 行，反查在第 4097–4098 行 | `GetPackageChunkIds` 保留已有编号，查询资产注册表里的 `Manage` 关系，拿到 `ManagersSet` |
| **第二个函数读组号** | 同一文件第 5130–5162 行 | `GetPrimaryAssetSetChunkIds` 逐个读有效规则，加入没见过的号，再按父子关系去重 |
| 子组里那一份为什么消失了 | `Editor/UnrealEd/Private/Commandlets/ChunkDependencyInfo.cpp` 第 93–102、146–159 行 | 默认补齐父组关系。`RemoveRedundantChunks` 只有在数组里已经有祖先编号时才去掉相应子组 |
| 写进清单，再检查一次 | `AssetRegistryGenerator.cpp` 第 2497–2512、2655–2680、1115 行 | `AddPackageToManifest` 登记包，后续整理未分配的条目、父子组副本和最终清单 |

这些位置跨越了保存资产、准备管理关系、Cook 和写清单几个时刻。调试器不会从保存按钮一路单步走到最后一行。

</details>

<details>
<summary>在 Rider 或 Visual Studio，下哪几个断点？每次停下来该看谁？</summary>

给带调试符号的编辑器构建附加调试器，选实际执行 Cook 的进程。通过 UAT 打包时通常要找正在运行 Cook 的 `UnrealEditor-Cmd.exe`。先用单进程的练习工程，避开并行任务带来的干扰。

1. 在 `AssetRegistryGenerator.cpp` 第 971 行停。按包名筛选 `/Game/PakLab/Art/T_Frame`，不加 `.uasset` 或 `.T_Frame`。记下 `PackageChunkIDs` 和 `TargetChunks`。已有 0 时，回第 341–358 行查 `StartupPackages` 和已有清单。关了 **Generate Chunks** 时，这份实现第 932 行附近会走另一条分支。
2. 单步进入 `GetPackageChunkIds`。第 5119 行调用之后检查 `Managers`。第 5122 行观察 `ManagersSet`。找不到 `PAL_Fair` 就先核对是否保存、扫描目录及 Explicit Assets，先别改优先级。
3. 进 `GetPrimaryAssetSetChunkIds` 第 5143 行的循环。每次抄下 `PrimaryAssetId`、`Rules.ChunkId`，再执行 `AddUnique` 看数组。停在第 5160 行，先读数组再单步跨过这次调用。这里最容易看到 `[0, 1001]` 变成 `[0]`。
4. 回到 `AssetRegistryGenerator.cpp` 第 976 行。对比 `TargetChunks` 和刚才的 `OutChunkList`。第 978 行记录到底给哪组登记了这张图。这个调用没有传可选的 `OutOverrideChunkList`，也没有拿布尔返回值决定是否遍历。
5. 如果这时只登记一次，成品却出现多份，去 [EX06](EX06-chunk-manifests.md) 查最终清单和自动化工具的规则。传统 Pak 的 UAT 入口在 `Programs/AutomationTool/Scripts/CopyBuildToStagingDirectory.Automation.cs` 的 `CreatePaksUsingChunkManifests`。跨到 C# 工具时要换调试进程。

若项目自定义了 `UAssetManager`，用「转到实现」看看最终调到了哪个类。`override` 意味着项目可以改写分组算法。`Super::GetPackageChunkIds(...)` 表示还调用了父类实现。没有调用父类时，应从项目自己的函数追起。

</details>

<details>
<summary>为什么把 Priority 调高了，两个号还都在？</summary>

想象老师亲手把尺子写在清单上，和「老师要求带文具袋，所以顺便带来一把尺子」。两种情况的来源不同。

在这份实现中，沿依赖传播的管理关系按优先级从高到低处理。可直接选中的关系有单独处理路径。`AssetManager.cpp` 第 4508、4519、4535–4561 行能看到这个区别。之后第 5143–5148 行对管理者取规则时，代码逐个加入有效组号。这里没有做「只保留优先级最高的标签」的操作。

本课两张标签都直接点名金框，所以不用优先级解释 1001 为什么消失。要看引用传播的不同结果，接着做 [EX05 的材质实验](EX05-primary-asset-label-rules.md)。运行时同名文件该读哪份则是 [第 128 课](128-mount-point-path-pak-order.md) 的问题。

</details>

## 在 UE 里做一遍

先用一个空白 Windows 工程。第一轮只要两张图、两张标签。这样你看见一个编号，就知道是哪张单子写进去的。等分组看明白，再把图接到界面上。

### 第一步　把两张图交给打包机

1. 在 Content Browser 的 `Content` 下建 `PakLab/Art` 和 `PakLab/Labels`。把两张容易区分的 PNG 导入 `Art`。一张叫 `T_Frame`，一张叫 `T_Poster`。用现成的任意两张小图也可以。点 **Save All**。
2. 打开 **Edit → Project Settings → Packaging**。搜索 **Use Pak File** 和 **Generate Chunks**，都勾上。为了用 `UnrealPak -List` 看清单，本次传统 Pak 练习关闭 **Use Io Store**，使用兼容的文件式 Cook 输出。确认没有启用 **Generate No Chunks** 和 **Force One Chunk Per File**。正式项目需要 IoStore 时，保留项目设置，按 [EX10](EX10-iostore-patch.md) 查容器。
3. 还是在 Packaging 搜索 **Additional Asset Directories to Cook**，点 `+`，选择 `/Game/PakLab/Art`。只加这一个目录。现在两张图即使没接到地图上，也有明确理由参加本轮 Cook。
4. 进入 **Project Settings → Asset Manager → Primary Asset Types to Scan**。展开 `PrimaryAssetLabel`，确认它能扫描到 `/Game/PakLab/Labels`。如果原来已扫描 `/Game`，且没有排除这个子目录，就不用再加一行。

为什么第三步先加目录？我们这次想单独验证「两张图各去哪一组」。加目录只告诉 UE 去哪里找需要处理的图。它不指定组号。还要确认没有排除规则，两张图都已保存并成功 Cook。

<details>
<summary>我已经选了 Always Cook，还需要查目录和扫描设置吗？</summary>

在这份 UE 5.7.4 分支中，`Engine/Config/BaseGame.ini` 第 239–247 行给 `PrimaryAssetLabel` 类型配了 `bIsEditorOnly=True`。项目配置可能覆盖它。`UAssetManager::ModifyCook` 在 `AssetManager.cpp` 第 4732–4743 行，除了判断 `AlwaysCook` 和是否允许 Cook，还会检查 `!TypeInfo.bIsEditorOnly`。因此单独改标签上的 Cook Rule 不保证这条路径会把一张孤立贴图加入构建。

另一个容易点错的开关是标签上的 **Is Runtime Label**。它关系到这张标签资产本身是否需要在游戏运行时存在。这里游戏只读两张贴图，不在运行时加载标签。练习里不靠这个开关让贴图参加 Cook。具体可看 `PrimaryAssetLabel.h` 第 34–36、55–57 行。

验证方法是在其他设置不变的情况下，单独撤掉练习目录，再完整 Cook 到另一个目录。若图片依然在，查看地图引用、其他标签和工程配置，找出它实际从哪条路径进来的。

</details>

### 第二步　在编辑器里填两张单子

打开 `Labels` 文件夹。在空白处点右键，选 **Miscellaneous（杂项）→ Data Asset（数据资产）**。弹窗里搜索 `PrimaryAssetLabel`，选择引擎自带的类型。建两次，分别取名 `PAL_Lobby`、`PAL_Fair`。这里不创建蓝图子类。

双击打开标签，按表填写。`Explicit Assets` 右边点 `+` 就能加一行，展开后选对应的纹理。两张单子要选**同一份** `T_Frame`。

| 详情面板里的字段 | 大厅 `PAL_Lobby` | 集市 `PAL_Fair` | 这次为什么这么填 |
| --- | --- | --- | --- |
| Chunk ID | `0` | `1001` | 大厅随首包，集市准备按需发 |
| Priority | `1` | `1` | 让两边条件相同，单独观察父子组去重 |
| Apply Recursively | 关 | 关 | 先不沿材质等引用继续找图 |
| Label Assets in My Directory | 关 | 关 | 只用下面的手选名单 |
| Explicit Assets | `T_Frame` | `T_Frame` 和 `T_Poster` | 两边都明确要求金框 |
| Cook Rule | Always Cook | Always Cook | 表达要参与构建的意图，第一步另给了确定的 Cook 入口 |

点 **Save All**。如果感到操作太多，先看 [Epic 中文图文教程](https://dev.epicgames.com/documentation/unreal-engine/preparing-assets-for-chunking-in-unreal-engine?lang=zh-CN) 的「整理分块计划」。它演示的是按目录选择，这里改用手选，方便让两张标签同时点到一个金框。只观察分组时不需要先搭下载服务器。

### 第三步　确认配置到底产生了什么

1. 打开 **Tools → Audit → Asset Audit**，查两张图的分块信息。必要时把选中的资产加入审核窗口。这里适合快速检查。编辑器预览和目标平台的输出还要再对一次。
2. 在 **Platforms → Windows → Package Project** 做一次完整 Development 打包，输出到一个新目录。进入本轮的 `Windows/<项目名>/Content/Paks`。以实际输出的目录为准。
3. 找到 0 和 1001 对应的包。看所有分卷里的完整路径，别只看文件名。第一轮的预期是 **金框在 0，海报在 1001**。

<details>
<summary>怎么用 UnrealPak 逐个查文件？展开复制 PowerShell 命令</summary>

把下面两处路径换成本机工具和本次 **未加密的传统 Pak 练习目录**。命令只列出内容。搜索结果里，`.uasset`、`.uexp` 等可能是同一个资源的配套文件。

~~~powershell
$tool = 'D:\UE\Engine\Binaries\Win64\UnrealPak.exe'
$folder = 'D:\Lab\Windows\ChunkClass\Content\Paks'
$paks = @(Get-ChildItem -LiteralPath $folder -Filter '*.pak' -Recurse -File)
if (!$paks.Count) { throw 'No Pak files found' }
foreach ($pak in $paks) {
    $rows = & $tool $pak.FullName -List -stdout -unattended -nopause 2>&1
    if ($LASTEXITCODE -ne 0) { throw $pak.FullName }
    Write-Output $pak.Name
    $rows | Select-String 'Mount point|T_Frame\.|T_Poster\.'
}
~~~

找不到时先区分三种情况。Cook 根本没有做出这张图，就查第一步。做出来但分组不符，就查下面的断点。输出同时有 `.utoc` 和 `.ucas` 时，先确认 UE 贴图是否进了 IoStore，单看 Pak 清单可能看不到。

</details>

### 第四步　只改一格，预测下一次结果

只把 `PAL_Lobby` 的 **Chunk ID 从 0 改成 1002**。不要移动文件，也不改两张标签选中的图。重新打到另一个目录。假设 1001 和 1002 都只以 0 为父组，没有别的规则或启动分配影响金框。

| 观察对象 | 第一次 | 只改一格后 | 原因 |
| --- | --- | --- | --- |
| 金框 | `[0]` | `[1001, 1002]`，顺序不限 | 两组都点名要它，这次 0 没带它，两个活动也不能相互借 |
| 海报 | `[1001]` | `[1001]` | 仍然只有集市点名要它 |

这次故意把「大厅」当成另一个可选活动，只为观察两组互不依赖时会怎样。做完就把编号恢复成 0。**如果第二次还是只剩 0，先查 `ExistingChunkList`。** 只要入口已经有 0，后面就可能把两个子组编号都划掉。

### 最后把图放回游戏

建两个 Widget Blueprint。`W_Lobby` 的头像外放一个 **Image**，在 **Brush → Image** 选择 `T_Frame`。`W_Fair` 的奖励格也选它，背景另用 `T_Poster`。让大厅先显示，等活动已安装后再请求并打开活动页。保持第一轮两张图的分组设置。

在 **Reference Viewer** 里看大厅到贴图之间的引用。若大厅为了预览把活动页类或大海报直接引用进来，光挪贴图的文件夹很难解决首次启动就要用到它的问题。界面本身及其余依赖的分包还要另外配置，本实验只指定了两张贴图。

在可独立启动的测试副本上，先只提供启动必需的内容，冷启动看金框。再提供活动包，重新进入集市看奖励框和海报。游戏如果从一开始就拿到了所有 Pak，开飞行模式也验证不了缺少活动包时的表现。

<details>
<summary>如果保留两份金框，到底多下多少？</summary>

假设大厅其他内容 4 MiB，金框 8 MiB，活动其他内容 2 MiB，海报 60 MiB。忽略压缩、容器开销和其他资源，只比较三种手工安排。

![金框只放活动包会让大厅缺图，两边都放会多下载 8 MiB，只放首包能复用。](EX01-design.svg)

| 金框放哪儿 | 首次安装 | 再下集市 | 玩到集市共下载 | 结果 |
| --- | ---: | ---: | ---: | --- |
| 仅集市 | 4 | 70 | 74 MiB | 大厅缺图 |
| 两边各一份 | 12 | 70 | 82 MiB | 金框多下一次 |
| 仅首包 | 12 | 62 | 74 MiB | 两处都能显示 |

这里的「两边各一份」是假设强行保留副本时的对照。按前面默认的父子规则，UE 正在想办法省掉这 8 MiB。

</details>

## 不装 UE 也能单步看

第一次看，直接[下载单步演示](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/ex01-chunk-walk.html)。浏览器打开后按右方向键。先在「金框」里走到第 5 步，猜一下第 6 步还剩几个编号。再切换到「两个活动的印章」，看同样的函数为什么留下了两个号。

想在 IDE 里看 `&` 到底怎么改了数组，可以打开 [ex01_chunk.cpp](build-lab/ex01_chunk.cpp)。这是一个独立的 C++17 小程序。它用 `std::vector` 演示数组引用，手工给出查到的标签，约定所有正编号都直接依赖 0。实际 UE 会读取资产注册表和完整依赖图。

<details>
<summary>编译、下断点和预期输出</summary>

在 Visual Studio 的 x64 Native Tools Command Prompt 进入 `lessons/packaging/build-lab`，执行下面两行。

~~~bat
cl /nologo /std:c++17 /EHsc /utf-8 /Zi /Od ex01_chunk.cpp /Fe:ex01_chunk.exe
ex01_chunk.exe
~~~

在小程序第 58 行的调用处下断点。单步进入第 44 行开始的函数，继续跟到第 22 行开始的函数。第 30 行在往数组里加号，第 61 行已经回到调用者了。

~~~text
T_Frame
caller  []
after existing  []
PAL_Lobby  [0]
PAL_Fair  [0, 1001]
after parents  [0]
back in caller  [0]
bool=true
manifest 0 <- T_Frame
~~~

试着把第 22 行的 `Ids& OutChunkList` 中的 `&` 去掉，让它按值接收数组，看看程序里的检查会在哪里失败。练习后恢复引用。这个改动只在小程序副本里做。

</details>

**本次验证**　独立 C++ 示例编译运行，七组检查通过。浏览器演示在桌面和窄屏布局走完四个例子。另把小程序输出的前两条分组结果交给本地 UnrealPak，用普通 SVG 文件建包、列清单并解包核对。`pakchunk0.pak` 里是 `T_Frame.svg`，`pakchunk1001.pak` 里是 `T_Poster.svg`。本地编辑器在启动阶段退出，未进入 Cook。上文的 UE 自动分组是依据 5.7.4 源码推演的预期，尚未在完整工程和手机上实测。

## 配套视频

Epic 官方 [Asset Manager Explained · Inside Unreal](https://dev.epicgames.com/community/learning/livestreams/Lbo/asset-manager-explained-inside-unreal) 由 Ben Zeigler 主讲。英文视频录于 2021 年。先看下面几段理解设计，再用中文图文教程找 UE5 的菜单。

| 从哪里开始 | 带着哪个问题听 |
| --- | --- |
| [04:14　设计背景](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=254s) | 引擎已经能加载资源，为什么还要有 Asset Manager？ |
| [29:23　Cook 和打包](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=1763s) | 编辑器里看得到的图，怎样进入交付流程？ |
| [31:19　什么是 Chunk](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=1879s) | 分组到底解决了什么问题？ |
| [33:46　设置分组与 Cook 规则](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=2026s) | 在哪里告诉 UE 一组内容要怎么处理？ |
| [38:08　调试与审核](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=2288s) | 怎么检查自己的规则有没有生效？ |

[中文图文步骤](https://dev.epicgames.com/documentation/unreal-engine/preparing-assets-for-chunking-in-unreal-engine?lang=zh-CN) · [标签字段](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UPrimaryAssetLabel) · [分组规则](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FPrimaryAssetRules) · [第一个函数的参数](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/GetPackageChunkIds?application_version=5.8) · [第二个函数的重载](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/GetPrimaryAssetSetChunkIds?application_version=5.8) · [父子组去重](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/UChunkDependencyInfo?lang=en-US)

文档可能默认显示其他引擎分支。例如较新的公开 API 把 `UChunkDependencyInfo` 列在 CoreUObject，本文对照的本地实现位于 UnrealEd。找不到旧路径时，用类名和函数名搜索。

---

**带走一个问题**　金框可以跟着大厅。可策划又想在大厅右下角放一张活动海报的预览图。玩家还没点活动，就得先把整张海报下完吗？

[第 125 课 · 游戏怎么读文件](125-platform-file.md) · [Pak 路线](PAK_SERIES.md) · [EX02 · 一个按钮怎么让首包多了 20 MB？](EX02-uat-to-unrealpak.md)
