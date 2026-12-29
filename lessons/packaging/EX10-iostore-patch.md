# Pak 分包实战 10 · Pak 清单里没有海报，补丁究竟改了什么？

[← EX09](EX09-chunkdownloader.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX11 →](EX11-android-release-lab.md)

**对照传统 Pak 与 IoStore 的构建输入、数据寻址和差异**　｜　约 85 分钟，构建等待另计

## 01　先猜一个看起来荒唐的结果

同一张海报，传统包和 IoStore 构建都能显示。两边的 `Version.txt` 也都能读到。你把所有 `.pak` 逐个列出来，第二套里却找不到海报的 `.uasset`。这份构建该退回吗？

回想[第 132 课](132-pak-iostore-zen-loader.md)。普通文本的读者按文件名请求，加载资产的系统还关心包、导出和批量数据。先问一遍“我列举的是哪一种东西”。只查一条访问路径，无法替另一条下结论。

![交付组 1001 可以装下多个不同的 I/O 数据块，变化按标识与内容分别比较。](EX10-design.svg)

图中 A、B、C 是教学用数据块代号。即使交付分组始终是 1001，它里面也可以有许多 I/O 数据块。反过来，分组重排可能让内容相同的数据离开原容器。

## 02　把三个容易写成 Chunk 的名字分栏

| 名字 | 用它问的问题 | 错用的后果 |
| --- | --- | --- |
| 分包 ID，例如 1001 | 哪些内容计划一同交付 | 用 1001 去查一个底层块，得不到目标贴图 |
| `FPackageId` | 加载系统指向哪个包 | 仅知道 Package 仍不能列出所有关联数据 |
| `FIoChunkId` | 这次请求的具体 I/O 数据身份是什么 | 只查一个块会漏掉其他块和依赖 |

`.utoc` 提供容器目录及读取所需的元数据，`.ucas` 或其分卷承载数据。实际还可能有配套 Pak、公共容器、签名或平台文件。以当次构建的完整产物为准。**Zen Store 讨论 Cook 数据存在哪里，IoStore 讨论运行时容器如何形成和读取。** 它们有关联，不能只改一个开关就假设旧输出还能继续用。

## 03　同一份构建中，哪里决定是否只写差异

先在 `Source/Programs/AutomationTool/Scripts/CopyBuildToStagingDirectory.Automation.cs` 的 `CreatePaks` 停下。查看 `ShouldCreateIoStoreContainerFiles` 的实际结果，找到 `GetIoStoreCommandArguments`。抄下容器名、响应文件、源容器匹配式和生成差异的开关。

**第一次预测**　命令里带了 `-PatchSource=…`，结果就一定是小补丁吗？把它和 `-GenerateDiffPatch` 分开找。前者提供旧容器参照，后者涉及差异输出决策。实际还要检查平台策略、分组跳过规则和源容器命中数。

1. 在 `Source/Developer/PakFileUtilities/Private/PakFileUtilities.cpp` 看 `ExecuteUnrealPak` 的 IoStore 分发路径。从 `Source/Developer/IoStoreUtilities/Private/IoStoreUtilities.cpp` 的 `CreateIoStoreContainerFiles` 找 `PatchSource=`、`GenerateDiffPatch` 和 `CreatePatchSourceReaders`。匹配式非空不代表成功读到基线。
2. 找 `EnableDiskLayoutOrdering` 的调用。到同目录 `IoStoreWriter.cpp` 查看旧 Reader 枚举的 `ChunkId` 和 `ChunkHash` 如何进入前一版本布局。即便输出完整容器，历史布局也有价值。
3. 在 `FinalizeLayout` 中固定一个 `WriteQueueEntry`。观察旧 ID 是否命中、内容摘要是否相同、`bAdded` 与 `bModified` 何时被置位，再看 `ContainerSettings.bGenerateDiffPatch` 怎样处理旧布局。另一个名为 `CreateContentPatch` 的入口可用来对照算法，别把两条路径硬接成一次调用栈。

| 旧集 | 新集 | 最小手算 | 尚未回答 |
| --- | --- | --- | --- |
| A 对应 a1 | A 对应 a1 | 相同，可复用 | 老数据实际还在吗 |
| B 对应 b1 | B 对应 b2 | 同 ID 内容变更 | 是否有新的关联数据 |
| 无 | C 对应 c1 | 新增 | 谁提供它的依赖 |
| D 对应 d1 | 无 | 旧集独有 | 旧逻辑入口如何退役 |

运行 `python lab.py io`。把 A 的物理偏移想象成从 4 KiB 移到 8 MiB。只要身份和内容相同，这个手算仍然判断为相同。整个容器文件可能已经变了。反之，旧集合独有的 D 不能直接解释为传统 Pak 的删除记录。还需观察运行时的包路由和旧容器可见性。

## 04　带着两个版本去做一次清单核对

先固定传统包基线 P0，完整独立构建开启 IoStore 的 I0。二者使用同一套地图、Label 和源资源，分别验证能冷启动。对 I0 再做一份只改海报内容的完整 I1，与基于 I0 的候选差异构建 Idiff。不要拿 P0 作为 I1 的比较基线。如果该平台不支持项目所需的差异路径，保留 I0/I1 的完整对照，记录限制。

本地读到的 `ExecuteUnrealPak` 支持 `-ListContainer=` 分发到 `ListIoStoreContainer`，后者还需要 CSV 路径。下面是用于自己未加密测试容器的 PowerShell 模板，未取得真实 IoStore 样本运行。先用本机版本确认参数。

~~~powershell
$tool = 'D:\UE\Engine\Binaries\Win64\UnrealPak.exe'
$dir = 'D:\Lab\I0\Content\Paks'
$out = (New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))).FullName
$tocs = @(Get-ChildItem -LiteralPath $dir -File -Filter '*.utoc')
if (!$tocs.Count) { throw 'No .utoc files at the selected level' }
foreach ($toc in $tocs) {
    $csv = Join-Path $out ($toc.Name + '.csv')
    & $tool "-ListContainer=$($toc.FullName)" "-Csv=$csv"
    if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $csv)) { throw $toc.Name }
    Get-Content -LiteralPath $csv -TotalCount 2
}
~~~

处理所有实际安装根，分开存各批次的 CSV。沿 `ListContainer` 看 `EnumerateChunks` 的结果。先读本版本表头，再按容器、ChunkId、Hash、类型、原始和压缩大小对照。先做全局 ID 到**所有来源**的映射，保留重名与跨容器移动，别让后一行覆盖前一行。无目录索引时名字可能不完整，回到构建期映射和包元数据。表头存在也要检查是否真有目标行。

再比较三件事。I1 完整版本相对 I0 的变化，Idiff 实际携带的项，I0 加 Idiff 冷启动后的显示。只要后两者和预期对不上，就回到写入策略、关联容器和运行时加载追踪。存储字节、下载字节与首帧等待分栏统计。

## 05　回到玩家那张没出现的海报

给 `Version.txt` 一个独立读探针，再给海报一个首次加载探针。二者同时成功才继续进入测试地图，观察延迟请求的高分辨率数据。`.pak` 挂载成功、`.utoc` 能列清单、地图完整显示是三份不同的证据。不要用手工替换单个 `.ucas` 或随意卸载活跃容器来做上线验证。下一课把这些证据交给同一个版本决策。

---

**Epic 资料**　[容器读取器 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FIoStoreReader?application_version=5.8) · [数据块字段 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FIoStoreTocChunkInfo?application_version=5.8) · [Zen Loader · 5.9](https://dev.epicgames.com/documentation/unreal-engine/zen-loader-in-unreal-engine?application_version=5.9) · [Cook 输出存储 · 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-zen-storage-server-as-cooked-output-store-for-unreal-engine)

源码相对 `Engine/`，实现细节取自本地 UE 5.7.4 分支静态阅读。链接标注查阅时的文档版本。[验证范围与复现实验](build-lab/README.md)

[← EX09](EX09-chunkdownloader.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX11 →](EX11-android-release-lab.md)
