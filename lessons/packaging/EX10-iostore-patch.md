# EX10　游戏里有海报，翻遍 Pak 怎么找不到？

你把测试机上的集市打开了。金色海报挂在摊位后面，清清楚楚。

回到电脑，你用上一课的方法把每一个 `.pak` 都列了一遍，搜 `T_Poster`。一个结果也没有。

先看打包输出目录。**除了 Pak，旁边还有没有 `.utoc` 和 `.ucas`？**

## 你刚才查了哪份清单？

传统 Pak 的练习里，海报是我们直接装进去的普通图片，列出文件名就找到了。现在回到游戏工程。美术导入了一张 UE 贴图，打包设置还开了 **Use Io Store**。这时负责把贴图读出来的系统和之前那次练习不同。

| 你打开的文件 | 它能告诉你什么 |
| --- | --- |
| `.pak` | 这个 Pak 里有哪些文件。有些工程仍会把配置等普通文件放在这里 |
| `.utoc` | IoStore 的目录。加载贴图时，要根据这里的记录找到要读的数据 |
| `.ucas` 及其分卷 | 存放对应的数据。少一个分卷，就可能出现查得到、读不出来的情况 |

所以要查海报，先从本次 Cook 结果确认包名，再找这批构建对应的容器清单。只凭文件名没搜到，还不能断定打包漏掉了这张图。

## 那还怎么比较两次打包？

假设集市一直叫 1001。玩家点的还是同一个按钮，但里面有几块数据换过了。先用四个方格算一遍。字母代表数据块，格子里的短记号代表内容。

![A 没变，B 内容不同，C 是新来的，D 只在旧清单上。](EX10-design.svg)

如果让你给已经有旧数据的玩家发更新，A 有机会沿用，B 和 C 需要拿到新内容。D 在新清单里消失了，光凭这一点还不知道游戏能不能从其他地方继续读到它。

这张图演示的是比较方法。最终究竟发了多少，得查生成的容器。有的平台会发整包。有的构建会参考上一次的排列顺序，却仍然把全套内容写出来。

**留两台手机做最后的对照。** 一台直接装完整新内容，一台只装原包和这次更新。两台都重新启动，打开同一个摊位，看到相同的海报和礼盒，再回头核对下载了哪些文件。

<details>
<summary>1001、FPackageId、FIoChunkId 各自表示什么？</summary>

| 名字 | 用它问的问题 | 错用的后果 |
| --- | --- | --- |
| 分包 ID，例如 1001 | 哪些内容计划一同交付 | 用 1001 去查一个底层块，得不到目标贴图 |
| `FPackageId` | 加载系统指向哪个包 | 仅知道 Package 仍不能列出所有关联数据 |
| `FIoChunkId` | 这次请求的具体 I/O 数据身份是什么 | 只查一个块会漏掉其他块和依赖 |

`.utoc` 提供容器目录及读取所需的元数据，`.ucas` 或其分卷承载数据。实际还可能有配套 Pak、公共容器、签名或平台文件。以当次构建的完整产物为准。**Zen Store 讨论 Cook 数据存在哪里，IoStore 讨论运行时容器如何形成和读取。** 它们有关联，不能只改一个开关就假设旧输出还能继续用。

</details>

<details>
<summary>读源码，判断这次究竟写了全包还是差异包</summary>

先在 `Source/Programs/AutomationTool/Scripts/CopyBuildToStagingDirectory.Automation.cs` 的 `CreatePaks` 停下。查看 `ShouldCreateIoStoreContainerFiles` 的实际结果，找到 `GetIoStoreCommandArguments`。抄下容器名、响应文件、源容器匹配式和生成差异的开关。

**第一次预测**　命令里带了 `-PatchSource=…`，结果就一定是小补丁吗？把它和 `-GenerateDiffPatch` 分开找。前者提供旧容器参照，后者涉及差异输出决策。实际还要检查平台策略、分组跳过规则和源容器命中数。

1. 在 `Source/Developer/PakFileUtilities/Private/PakFileUtilities.cpp` 看 `ExecuteUnrealPak` 的 IoStore 分发路径。从 `Source/Developer/IoStoreUtilities/Private/IoStoreUtilities.cpp` 的 `CreateIoStoreContainerFiles` 找 `PatchSource=`、`GenerateDiffPatch` 和 `CreatePatchSourceReaders`。匹配式非空不代表成功读到基线。
2. 找 `EnableDiskLayoutOrdering` 的调用。到同目录 `IoStoreWriter.cpp` 查看旧 Reader 枚举的 `ChunkId` 和 `ChunkHash` 如何进入旧容器的布局。即便输出完整容器，历史布局也有价值。
3. 在 `FinalizeLayout` 中固定一个 `WriteQueueEntry`。观察旧 ID 是否命中、内容摘要是否相同、`bAdded` 与 `bModified` 何时被置位，再看 `ContainerSettings.bGenerateDiffPatch` 怎样处理旧布局。另一个名为 `CreateContentPatch` 的入口可用来对照算法，别把两条路径硬接成一次调用栈。

| 旧集 | 新集 | 最小手算 | 尚未回答 |
| --- | --- | --- | --- |
| A 对应 a1 | A 对应 a1 | 相同，可复用 | 老数据实际还在吗 |
| B 对应 b1 | B 对应 b2 | 同 ID 内容变更 | 是否有新的关联数据 |
| 无 | C 对应 c1 | 新增 | 谁提供它的依赖 |
| D 对应 d1 | 无 | 旧集独有 | 旧逻辑入口如何退役 |

运行 `python lab.py io`。把 A 的物理偏移想象成从 4 KiB 移到 8 MiB。只要身份和内容相同，这个手算仍然判断为相同。整个容器文件可能已经变了。反之，旧集合独有的 D 不能直接解释为传统 Pak 的删除记录。还需观察运行时的包路由和旧容器可见性。

</details>

<details>
<summary>用自己的测试容器导出清单，按数据块核对</summary>

把传统包样本记作 P0。另开 IoStore 完整构建一套原包，记作 I0。二者使用同一套地图、Label 和源资源，分别验证能冷启动。对 I0 再做一份只改海报内容的完整 I1，与基于 I0 的候选差异构建 Idiff。不要拿 P0 作为 I1 的比较基线。如果该平台不支持项目所需的差异路径，保留 I0/I1 的完整对照，记录限制。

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

处理所有实际安装根，分开存各批次的 CSV。沿 `ListContainer` 看 `EnumerateChunks` 的结果。先看本次生成的表头，再按容器、ChunkId、Hash、类型、原始和压缩大小对照。先做全局 ID 到**所有来源**的映射，保留重名与跨容器移动，别让后一行覆盖前一行。无目录索引时名字可能不完整，回到构建期映射和包元数据。表头存在也要检查是否真有目标行。

再比较三件事。I1 完整版本相对 I0 的变化，Idiff 实际携带的项，I0 加 Idiff 冷启动后的显示。只要后两者和预期对不上，就回到写入策略、关联容器和运行时加载追踪。存储字节、下载字节与首帧等待分栏统计。

</details>

---

**Epic 资料**　[容器读取器 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FIoStoreReader?application_version=5.8) · [数据块字段 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FIoStoreTocChunkInfo?application_version=5.8) · [Zen Loader · 5.9](https://dev.epicgames.com/documentation/unreal-engine/zen-loader-in-unreal-engine?application_version=5.9) · [Cook 输出存储 · 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-zen-storage-server-as-cooked-output-store-for-unreal-engine)

源码路径从 `Engine/` 算起。按本地 UE 5.7.4 分支核对，其他分支可按函数名搜索。[验证范围与复现实验](build-lab/README.md)

[← EX09](EX09-chunkdownloader.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX11 →](EX11-android-release-lab.md)
