# EX01-06　GetPackageChunkIds 逐行源码分析

[上一课](05-cook-to-manifest.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [源码位置](../EX01-shared-asset-chunk-rules.md#源码位置)

先想象你在仓库窗口交了一张空白纸。工作人员拿着纸去查两张订单，在上面写下 `0` 和 `1001`，又查到有了集市就必定有大厅，于是把 `1001` 划掉。他把纸还给你，嘴上只说了一句「查到了」。

**「查到了」是函数返回的 `true`。纸上剩下的 `[0]` 才是你拿来装箱的编号。** 上一课中把纸递出去的是 `FAssetRegistryGenerator`。这一次不跳过任何一次交接。

[下载单步演示](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/ex01-chunk-walk.html) · [查看 HTML 文件](../ex01-chunk-walk.html) · [看调用者](05-cook-to-manifest.md) · [管理者是怎么查出来的](04-management-database.md)

浏览器打开下载的文件，选「大厅和集市的金框」。每按一次右方向键，看看哪一个值变了。下图按先大厅后集市画，实际集合不保证顺序。

![TargetChunks 和 OutChunkList 是同一个数组。先找到管理者，读出 0 和 1001，去掉子组的重复项，最后只登记 0。](../EX01-chunk-list.svg)

## 先把调试器停在调用前

打开 `Engine/Source/Editor/UnrealEd/Private/Commandlets/AssetRegistryGenerator.cpp`。在 `CalculateChunkIdsAndAssignToManifest` 第 971 行附近，确认正在处理金框。桌上现在有两张纸。`PackageChunkIDs` 写着进入函数前已经分配的号码，`TargetChunks` 是这次要填写的新纸。先假设两张都空。

~~~cpp
AssetManager.GetPackageChunkIds(
    PackageNameThatDefinesChunks, TargetPlatform, PackageChunkIDs, TargetChunks);
~~~

| 调用者传进去的实参 | 进 `GetPackageChunkIds` 后的名字 | 这次怎样用它 |
| --- | --- | --- |
| `PackageNameThatDefinesChunks` | `PackageName` | 拿金框的长包名去反查 |
| `TargetPlatform` | `TargetPlatform` | 传递目标平台。默认这段循环没有按平台给金框另选号 |
| `PackageChunkIDs` | `ExistingChunkList` | 只读的已有编号视图 |
| `TargetChunks` | `OutChunkList` | 按引用填写结果，离开函数仍保留 |

声明里还可能看见第五个参数 `OutOverrideChunkList`。它是可选指针，这一处没传。下面只看 UE 5.7.4 的默认实现，代码为节选或简化，行号均指 `Runtime/Engine/Private/AssetManager.cpp`。

## 第一步　`GetPackageChunkIds` 在查什么？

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

在 `Runtime/Engine/Private/AssetManager.cpp` 第 5095–5122 行，普通 `/Game/` 包可以抓住下面几个动作读。代码按教学目的简写，省去了变量声明、可选输出和引擎内置资源的特殊处理。

~~~cpp
OutChunkList.Append(ExistingChunkList.GetData(), ExistingChunkList.Num());
GetPackageManagers(PackageName, true, Managers);
Managers.GetKeys(ManagersSet);
return GetPrimaryAssetSetChunkIds(ManagersSet, TargetPlatform,
                                  ExistingChunkList, OutChunkList);
~~~

`Managers` 里有谁在管理它，以及这条管理关系的属性。下一步只需要管理者的 ID，就把这些键取出来。这里的 `true` 让查询还能沿管理关系向上找。父组 0 和子组 1001 的关系要到后面才处理。

### 对着函数逐行停一次

| 行号 | 跨过这一句发生了什么 | 如果停下来读错了会怎样 |
| --- | --- | --- |
| 5095 | 进入函数。`OutChunkList` 的类型带 `&` | 把它看成新建的局部数组，就解释不了调用者为什么能看到变化 |
| 5098–5102 | 追加已有编号。可选输出有地址时也接收已有号 | 进来就有 0 时，别先认定是大厅标签写的 |
| 5104–5113 | 路径从 `/Engine/` 开头的包额外保留 0。金框从 `/Game/` 开头，跳过 | 把内置资源的特殊处理套给所有贴图，会误以为永远有 0 |
| 5116–5117 | 创建 `Managers`，`Reserve(128)` 预留空间 | 预留容量不代表找到了 128 个管理者 |
| 5119 | 调用第 4 课的反查，得到 ID 和管理属性 | 此时只找到名字，还没给数组添号 |
| 5120–5121 | 把键取进 `ManagersSet`，同一个 ID 只出现一次 | 两个不同标签就算填同一个组号，这里也仍是两个 ID |
| 5122 | 把集合和同一个输出数组交给下一函数，转交后者返回的布尔值 | 要单步进入这一行，按跳过会直接回到调用者 |

## 第二步　`GetPrimaryAssetSetChunkIds` 又做了什么？

第一个函数已经查到了标签。第二个函数接着问 **「这几张标签各自写的是几号？哪些号可以省？」**

在 `AssetManager.cpp` 里会搜到两个同名的函数。第 5130 行附近的重载把集合交给另一个重载。继续往下看第 5136 行，那里才有循环。

| 单步走到这里 | 它刚做了什么 | `OutChunkList` |
| --- | --- | --- |
| `GetPrimaryAssetRules(PAL_Lobby)` | 读大厅标签的有效规则，`ChunkId` 是 0 | `[]` |
| `AddUnique(0)` | 还没记过 0，就添上 | `[0]` |
| 再读 `PAL_Fair`，执行 `AddUnique(1001)` | 1001 和 0 不相同，两个都先留着 | `[0, 1001]` |
| `RemoveRedundantChunks` | 1001 依赖 0，而且这张图已经给了 0。划掉 1001 | **`[0]`** |

先看看 5143 行到底读了谁。`GetPrimaryAssetRules` 在 1839–1865 行附近，先取该主资产类型的规则，有针对该 ID 的覆盖时再应用。调试时读的是合并后的 `Rules.ChunkId`，所以最有用的操作是把它跟自己填进标签的值对照。`SetPrimaryAssetRules` 在 1806–1818 附近拿每个字段与通用默认值比较，决定要覆盖哪些字段。比如标签上写 -1，可能仍会沿用类型层的组号。只有合并后的 `Rules.ChunkId` 仍是 -1，下面的循环才会跳过。

这张表假设先读大厅。实际遍历也可能先读集市，看到 `[1001, 0]`，结果一样。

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

| 行号 | 这句话的用处 |
| --- | --- |
| 5130–5133 | 集合转成数组，交给下面同名重载。停在这里没看到循环，再进一层 |
| 5139–5143 | `bFoundAny` 初始为假，`HighestChunk` 从 0 起，每次只读一个主资产的规则 |
| 5145–5148 | `INDEX_NONE` 即 -1，跳过。0 是有效组号。有效时先置真，再用 `AddUnique` 追加 |
| 5150–5153 | 记录遇到的最大规则编号，方便准备依赖图。数字大不表示优先 |
| 5158–5160 | 取依赖信息，准备图，按祖先是否也在当前数组里删去重复副本 |
| 5162 | 把 `bFoundAny` 返回。调用者的数组已经改过了 |

**为什么需要两次检查？** `AddUnique` 可以把两次 1001 合成一次。0 和 1001 是两个不同数字，只有它们的交付关系才能告诉我们第二份金框可以省掉。把演示切换到海报，试试只有 1001 时，执行同一句为什么一个号也没划掉。

## 第三步　`OutChunkList` 是从哪里返回的？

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

## 两个函数走完，硬盘上就有 Pak 了吗？

还没有。回到调用者，`for` 循环读到一个 0，就调用一次 `AddPackageToManifest`，把金框登记到第 0 组清单。接下来处理海报时，另起一张空表，得到的是 1001。

| 现在翻开清单 | 只看本课两张图 |
| --- | --- |
| 0 组 | `T_Frame` |
| 1001 组 | `T_Poster` |

后面还会整理未分组的资源、处理父子清单中的重复、保存清单，再由构建工具准备真正的写包输入。**划掉的是金框这一行里的 1001。整个集市组还在，海报还在。**

在调用者第 980–985 行还会遍历旧分配，清掉没被保留的旧记录。你看到的「省掉一个号码」，现在才真正影响到初始清单。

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

## 用你自己的调试器验证

<details>
<summary>在 Rider 或 Visual Studio，下哪几个断点？每次停下来该看谁？</summary>

给带调试符号的编辑器构建附加调试器，选实际执行 Cook 的进程。通过 UAT 打包时通常要找正在运行 Cook 的 `UnrealEditor-Cmd.exe`。先用单进程的练习工程，避开并行任务带来的干扰。

1. 在 `AssetRegistryGenerator.cpp` 第 971 行停。按包名筛选 `/Game/PakLab/Art/T_Frame`，不加 `.uasset` 或 `.T_Frame`。记下 `PackageChunkIDs` 和 `TargetChunks`。已有 0 时，回第 341–358 行查 `StartupPackages` 和已有清单。关了 **Generate Chunks** 时，这份实现第 932 行附近会走另一条分支。
2. 单步进入 `GetPackageChunkIds`。第 5119 行调用之后检查 `Managers`。第 5122 行观察 `ManagersSet`。找不到 `PAL_Fair` 就先核对是否保存、扫描目录及 Explicit Assets，先别改优先级。
3. 进 `GetPrimaryAssetSetChunkIds` 第 5143 行的循环。每次抄下 `PrimaryAssetId`、`Rules.ChunkId`，再执行 `AddUnique` 看数组。停在第 5160 行，先读数组再单步跨过这次调用。这里最容易看到 `[0, 1001]` 变成 `[0]`。
4. 回到 `AssetRegistryGenerator.cpp` 第 976 行。对比 `TargetChunks` 和刚才的 `OutChunkList`。第 978 行记录到底给哪组登记了这张图。这个调用没有传可选的 `OutOverrideChunkList`，也没有拿布尔返回值决定是否遍历。
5. 如果这时只登记一次，成品却出现多份，去 [EX06](../EX06-chunk-manifests.md) 查最终清单和自动化工具的规则。传统 Pak 的 UAT 入口在 `Programs/AutomationTool/Scripts/CopyBuildToStagingDirectory.Automation.cs` 的 `CreatePaksUsingChunkManifests`。跨到 C# 工具时要换调试进程。

若项目自定义了 `UAssetManager`，用「转到实现」看看最终调到了哪个类。`override` 意味着项目可以改写分组算法。`Super::GetPackageChunkIds(...)` 表示还调用了父类实现。没有调用父类时，应从项目自己的函数追起。

</details>

## 不装 UE 也能单步看

第一次看，直接[下载单步演示](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/ex01-chunk-walk.html)。浏览器打开后按右方向键。先在「金框」里走到第 5 步，猜一下第 6 步还剩几个编号。再切换到「两个活动的印章」，看同样的函数为什么留下了两个号。

想在 IDE 里看 `&` 到底怎么改了数组，可以打开 [ex01_chunk.cpp](../build-lab/ex01_chunk.cpp)。这是一个独立的 C++17 小程序。它用 `std::vector` 演示数组引用，手工给出查到的标签，约定所有正编号都直接依赖 0。实际 UE 会读取资产注册表和完整依赖图。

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

## 配套视频与 API

- [Epic · Asset Manager Explained，16:58 C++ 用法](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=1018s) · [33:46 配置分组](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=2026s)。这是调用背景。视频没有按本课这份源码逐行演示，实际单步用上面的 HTML 或调试器。
- [GetPackageChunkIds 参数](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/GetPackageChunkIds?application_version=5.8) · [GetPrimaryAssetSetChunkIds 重载](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/GetPrimaryAssetSetChunkIds?application_version=5.8)。公开页用 5.8 对参数，行号以这里的 5.7.4 实现为准。

---

[上一课](05-cook-to-manifest.md) · [八课目录](../EX01-shared-asset-chunk-rules.md) · [下一课 · 共享资源、优先级和父子分包规则](07-shared-rules.md)
