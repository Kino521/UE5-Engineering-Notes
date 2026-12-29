# Pak 分包实战 01 · 大厅和活动共用一张贴图，放哪个包？

[Pak 路线](PAK_SERIES.md) · [← 134](134-pak-unmount-lifecycle.md) · [EX02 · 从 UAT 到 UnrealPak →](EX02-uat-to-unrealpak.md) · [回到第一课](125-platform-file.md)

建议 70 分钟 · 先修 125、126

策划说，活动要下周才开，今天别让玩家下载活动资源。美术把活动界面全移进 Event 目录。第二天看首包，只小了 2 MiB。打开大厅，那个金色边框还在。

先停一下。**如果玩家开了飞行模式，第一次启动时还能看到这个边框吗？** 你的答案决定了我们怎么分包。

## 先当一次设计者（10 分钟）

先约定大厅启动就要显示边框，活动点开才下载。用四个虚构的 Cook 后大小算账，忽略压缩和容器开销。箭头表示显示时必须具备的依赖。

```mermaid
flowchart TD
    A["大厅 4 MiB"] --> C["金色边框 8 MiB"]
    B["活动 2 MiB"] --> C
    B --> D["活动背景 60 MiB"]
```

最直观的办法是按目录搬文件。可你只要把边框放进活动包，就得让大厅等下载。那复制一份呢？

| 选择 | 首次安装 | 活动追加 | 总计 | 用户会遇到什么 |
| --- | ---: | ---: | ---: | --- |
| 仅放活动包 | 4 | 70 | 74 | 大厅缺边框，首启要求失败 |
| 两边各一份 | 12 | 70 | 82 | 首启可用，重复下载 8 MiB |
| 仅放首包 | 12 | 62 | 74 | 首启可用，活动依赖首包已有内容 |

单位均为 MiB。这是三种手工布局的成本模型。UE 实际生成哪些副本要查产物。若美术同意大厅首屏改用已有的纯色边框，第一种方案才值得重新考虑。**要省下那 8 MiB，先改变大厅的需求，再改分包。**

回到开头，按第三种布局本应少 62 MiB，怎么只少了 2？差值刚好是背景大小。先查大厅有没有预览活动背景的硬引用，再查打包结果。大小相等只能提供线索，压缩、重复文件和其他资源的变化都能干扰判断。

## 为什么需要规则（10 分钟）

试着给打包器写一句话，“把活动和它引用的一切都放进 1001”。活动独占背景时很好用。一旦大厅也提到边框，两套规则都要它。解决办法是让设计者表达谁负责哪些资源，再让构建过程按包名求出归属。

在这个实验里，PrimaryAssetLabel 用来把一组资源交给同一套规则。打开 `Engine/Source/Runtime/Engine/Classes/Engine/AssetManagerTypes.h`，找到 `FPrimaryAssetRules`。按你实际遇到的问题读成员。

| 问题 | 字段 | 设计理由 |
| --- | --- | --- |
| 这份内容是否需要 Cook？ | CookRule | 没有关卡直接引用的活动也能明确纳入构建 |
| 想随哪组内容交付？ | ChunkId | 可以调整交付组合，保留原资源路径。-1 表示此规则未指定 |
| 新加的依赖要不要跟着走？ | bApplyRecursively | 可以把规则延伸到引用的次级资产，减少手工维护 |
| 共享依赖由谁管理？ | Priority | 递归规则会受更高优先级管理者约束。为共享内容单独表达意图 |

这里的 Priority 影响构建时管理关系。[第 128 课](128-mount-point-path-pak-order.md)里的 PakOrder 影响运行时同路径查找。一个根本没交付的文件，调高挂载顺序也读不到。

## 一张海报怎么拖大了首包

给大厅加一个预览按钮。设计稿上它只有 96 像素宽，材质却直接采样活动的 60 MiB 原图。把按钮缩得更小不会改变依赖。先检查大厅的依赖图，再看分组计算，最后验证交付清单。三个观察点能分开定位美术引用、管理规则和制包流程的问题。

![一张边框的三种交付成本](EX01-design.svg)

*单位为 MiB。右侧方案成立的前提是活动总能使用首包。*

**纸上推演**　以下是教学记录或伪代码。

~~~text
大厅 → 预览材质 → T_Poster        首屏可能依赖大图
大厅 → 预览材质 → T_Thumb         首屏只需缩略图
活动 → 活动材质 → T_Poster        安装完成后才打开
~~~

### 规则、已有分配和最终容器清单为什么要分开看？

在 `Engine/Source` 目录用 ripgrep 查找，或在 IDE 中逐个搜索符号。先看定义，再查调用方。路径与重载以项目分支为准。

~~~bash
rg -n 'GetPackageChunkIds|GetPrimaryAssetSetChunkIds|FPrimaryAssetRules' Runtime/Engine
~~~

在 `GetPackageChunkIds` 入口同时跟踪 T_Thumb 与 T_Poster，记录各自已有的分配。进 `GetPrimaryAssetSetChunkIds` 对照管理者集合。若两者仍由同一大厅标签管理，先查目录勾选和显式资产列表。移除一条引用不会自动消除独立的管理规则。

**断点记录**　追踪同一共享贴图在两次构建中的归属。

**反例实验**　只替换大厅预览材质的贴图输入，保持标签不变。先看 Reference Viewer 的直接引用消失了没有，再比较两次构建的最终分组。若大图仍在首包，就沿已有分配和其他管理者追查。

## 跟着一张贴图走进源码（15 分钟）

把断点下在执行 Cook 的进程中。先用单进程 Cook 和带调试符号的编辑器构建，若由 UAT 拉起命令行编辑器，确认调试器附加到了实际执行 Cook 的进程。项目若派生了 AssetManager，先找 override 和 Super 调用。

```mermaid
flowchart TD
    A["Cook 需要某个包的分组"] --> B["UAssetManager::GetPackageChunkIds"]
    B --> C["GetPrimaryAssetSetChunkIds"]
    C --> D["检查返回的 OutChunkList"]
    D --> E["对照构建清单与最终容器"]
```

中间两个函数是 Epic 文档明确的调用关系。首尾是观察步骤。打开 `Engine/Source/Runtime/Engine/Private/AssetManager.cpp`，按下面的顺序单步。不同分支可能选择不同重载。

1. 在 `GetPackageChunkIds` 入口看 `PackageName`。目标是 `/Game/PakLab/Shared/T_Frame`，不要拿磁盘路径或带点号的对象路径去匹配。记下 TargetPlatform 和 ExistingChunkList。后者表示已有分配，可能为空。入口已有 1001 时，先沿调用栈回查来源。
2. 进入 `GetPrimaryAssetSetChunkIds`。看本次传入的 Primary Asset ID 集合，找出哪个 Label 在管理边框。若根本没有共享 Label，先查扫描目录、资产类型和 Label 选中的资源。此时提高它的 Priority 帮不上忙。
3. 从内层返回，再走到外层返回，分别抄下 OutChunkList。为什么用数组？一个包可以有多个归属，调试时只看第一个元素会漏掉重复分配。若提供了 OutOverrideChunkList，另记由覆盖规则加入的项。它只描述一部分来源。
4. 再检查最终清单。函数返回值能说明当时如何分配。后续构建处理和实际交付仍需各自取证。若只查到单个归属却看到两份文件，先核对构建批次、目标平台和完整路径。

## 动手验证（25 分钟，另计构建等待）

使用空白练习项目。不要改线上包。为便于用 UnrealPak 查看，在支持传统 Pak 的测试目标上启用 Project Settings → Packaging → Use Pak File 和 Generate Chunks，关闭 Use Io Store，使用 Development。若必须使用 IoStore，按[第 132 课](132-pak-iostore-zen-loader.md)检查包数据，单看 .pak 无法判断资产是否缺失。

1. 创建 PakLab/Lobby、Event、Shared 三个目录。分别放入 M_Lobby、M_Event、T_Frame，活动目录再放一张 T_Poster。两个材质都实际采样 T_Frame，M_Event 再混合 T_Poster。把 M_Lobby 放到启动地图可见的平面上，启动地图不要引用 M_Event。用 Reference Viewer 核对引用方向。
2. 每个目录创建 Data Asset，基类选 PrimaryAssetLabel。确认 Asset Manager 扫描覆盖这些目录。三个 Label 都启用 Label Assets in My Directory，Cook Rule 设 Always Cook，按下表配置。保存全部资源。

| Label | Chunk ID | Priority | Apply Recursively |
| --- | ---: | ---: | --- |
| PAL_Lobby | 0 | 1 | 开 |
| PAL_Event | 1001 | 1 | 开 |
| PAL_Shared | 0 | 10 | 关 |

共享标签通过目录直接选中边框，关闭递归可限制它继续管理更深的引用。示例中的 10 只为高于 1。项目还有地图规则、手动分配或自定义覆盖时，仍以实际结果为准。

3. A 组完整打包到干净目录。预期边框在 0，海报在 1001。B 组只把 PAL_Shared 的 Chunk ID 从 0 改成 1001，重新完整打包到独立目录。预测边框是否跟随，再看证据。最后改回 0 重做 A。若 B 仍保留在 0，检查管理者集合、已有分配及地图依赖，别为了符合预测而删日志。
4. 用同版本工具检查全部 Pak。以下 PowerShell 在引擎根目录执行，把路径替换成当次输出。保留每包独立的完整列表，检查退出码。

```powershell
$pakTool = ".\Engine\Binaries\Win64\UnrealPak.exe"
$containers = @(Get-ChildItem "D:\PakLab\StageA" -Recurse -Filter *.pak)
if (!$containers.Count) { throw "No Pak files found" }
foreach ($pak in $containers) {
    $log = "$($pak.FullName).list.txt"
    & $pakTool $pak.FullName -List *> $log
    if ($LASTEXITCODE -ne 0) { throw "List failed for $($pak.FullName)" }
    Select-String -Path $log -Pattern 'T_Frame\.|T_Poster\.'
}
```

5. 从 A 组复制一份独立运行目录，仅在副本里移出活动分片及配套文件，保留启动必需内容。全新进程离线启动，看大厅边框并查缺包日志。恢复活动分片后再启动，用按需加载测试入口显示活动材质。切勿让启动地图为测试而硬引用活动。若启动器强制要求全部分片，先记录失败阶段，不能把启动器拒绝启动归因于材质。

| 批次 | 管理者与已有分配 | 函数返回 | 边框、海报分别在哪 | 离线首屏与日志 |
| --- | --- | --- | --- | --- |
| A | 待填 | | | |
| B | 待填 | | | |
| 恢复 A | 待填 | | | |

## 留一个反例（10 分钟）

产品又想在大厅里提前展示活动海报。你把 T_Poster 改成软引用，随后在大厅初始化里同步加载它。首包问题解决了吗？

没有。软引用可以改变引用方式，首屏仍然立即请求那张图。可以单独做一张小缩略图随首包交付，活动安装完成后再请求原图。验证时把设备断网，记录首次请求原图的时间，确认它发生在活动可用之后。若缩略图本身又引用了原图，回到 Reference Viewer 重新检查。

这次我们先选了边框随谁交付。[下一课](EX02-uat-to-unrealpak.md)把第 125 课的九个字节交给打包机，看看 UE 怎样把一次配置变成一行真正的写包指令。

## 源码与资料

按 UE5.8 的接口研读，Epic 在线页可能默认显示更新版本。本文根据公开 API 与配置说明编写，未在你的引擎分支逐行核对，未执行 UE 构建与真机测试。

- [Epic 分包设置与 PrimaryAssetLabel](https://dev.epicgames.com/documentation/en-us/unreal-engine/preparing-assets-for-chunking-in-unreal-engine)
- [FPrimaryAssetRules 字段](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FPrimaryAssetRules)
- [GetPackageChunkIds 参数和源码位置](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/GetPackageChunkIds)
- [GetPrimaryAssetSetChunkIds 重载与调用者](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/GetPrimaryAssetSetChunkIds)

---

**带走一个问题**　用一台没有活动包的设备离线启动，验证首屏的每一张图。

[Pak 路线](PAK_SERIES.md) · [← 134](134-pak-unmount-lifecycle.md) · [EX02 · 从 UAT 到 UnrealPak →](EX02-uat-to-unrealpak.md) · [回到第一课](125-platform-file.md)
