# EX09　进度条满了，为什么还领不到雪币？

玩家进了大厅，点「雪山集市」。进度从 0 走到 100%，礼盒却没出现。

[下载试玩，选「02 进场领奖」](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/poster-lab.html)。选第四项「文件到了，游戏还没打开它」，点进入。等进度条走满，先别点下一步。

现在去问下载器，它的工作做完了吗？做完了。活动包已经存到了手机。

再去问画界面的 Image 控件，它拿到这张海报了吗？还没有。

## 中间还差两步

**挂载。** 文件已经在手机上了。得让 UE 知道，以后有人找这张海报时，还要去这个包里查。

**加载。** 活动页真的去拿这张贴图，等 UE 把它做成可以交给界面使用的对象。即使包已经挂好，路径写错、少一个分卷，也可能拿不到图。

现在点「让游戏打开资源包，再加载海报」。看到金色日出和礼盒后，再点礼盒，背包里就有 100 枚雪币。这里模拟领奖，正式游戏还要由服务器核对资格并防止重复发奖。

![正确编号能一路下载、挂载并加载。错误编号在清单里找不到，应该留在大厅。](EX09-design.svg)

## 再试两个测试人员常遇到的情况

| 选择 | 玩家看见什么 | 先查什么 |
| --- | --- | --- |
| 下载到一半断网 | 进度停在 50%，还能留在大厅 | 半个文件不能开放活动。恢复网络后再试，能否续传取决于下载器和服务器 |
| 活动编号填错了 | 点了活动却一张图都没下来 | 运营表要求 1099，清单上只有 1001。先修编号，再看网络 |

第二种最容易骗人。在本地 UE 5.7.4 分支里，单个 `DownloadChunk` 或 `MountChunk` 遇到未知编号或空文件列表时，有一条路径会发出警告，随后仍可能回调成功。因为它这一轮没有文件要处理。而此时查询未知编号，状态仍是 `Unknown`。

所以按钮要先查**这个活动到底有没有相应的文件**。再等该下的都下完、该挂的都挂好，最后试着加载集市独有的资源。如果上一次打开的页面已经关了，迟到的结果也不能把新页面顶掉。

<details>
<summary>用 EX08 的开幕包做一张下载清单</summary>

EX06 的 `pakchunklist.txt` 是构建过程使用的列表。手机关心的是这次发布有哪些文件、自己缺哪些、去哪里取。拿 EX08 的开幕补丁练习写一行清单。假设手机上已经有原包。这里用 SVG 练习包验证清单格式。真正加载 UE 贴图还要换成目标平台的 Cook 产物。

~~~text
$NUM_ENTRIES = 1
$BUILD_ID = SnowFair
fair_P.pak	13290	sunrise	1001	/Windows/fair_P.pak
~~~

最后一行有四个真实 Tab。依次是文件名、文件长度（字节）、这份文件的内容标识、下载组 ID、相对于本次 Build 目录的路径。`13290` 来自上一课的那一次运行，换一台机器请用实际长度。这个 1001 是实验清单手工分配的组号，不会改写容器内部。

要避免复制时 Tab 变空格，用 PowerShell 从自己的实验目录生成一份 UTF-8 无 BOM 文件。这里在已有 `fair_P.pak` 同目录执行，输出路径应是新文件。

~~~powershell
$f = Get-Item -LiteralPath '.\fair_P.pak' -ErrorAction Stop
$line = @($f.Name, $f.Length, 'sunrise', '1001', '/Windows/fair_P.pak') -join [char]9
$rows = @('$NUM_ENTRIES = 1', '$BUILD_ID = SnowFair', $line)
$dest = Join-Path $f.DirectoryName 'BuildManifest-Windows.txt'
if (Test-Path -LiteralPath $dest) { throw 'Use a fresh directory' }
[IO.File]::WriteAllLines($dest, [string[]]$rows, [Text.UTF8Encoding]::new($false))
~~~

本次已用上面这段命令从实测的 fair_P.pak 写出同样的五列清单。假定受控测试站点根为 `https://cdn.example.invalid/lab`，在其下准备 `SnowFair/BuildManifest-Windows.txt` 和 `SnowFair/Windows/fair_P.pak`。域名仅作示意，不会有可访问的服务。回到 `build-lab` 目录，离线运行 `python lab.py manifest` 就能对照正确、错组、空格替 Tab 三种结果。校验器是本课约定的严格子集。

</details>

<details>
<summary>对照 ChunkDownloader 源码，查清单从哪里来，文件去了哪儿</summary>

在空白 C++ 工程启用 ChunkDownloader，给实际使用的模块添加 `ChunkDownloader` 依赖。头文件为 `ChunkDownloader.h`。`DefaultGame.ini` 的示意如下。真实联调时使用自己控制的测试地址，先确认目标平台和打包方式支持该交付路径。

~~~ini
[/Script/Plugins.ChunkDownloader Lab]
+CdnBaseUrls=https://cdn.example.invalid/lab
~~~

从 `Plugins/Runtime/ChunkDownloader/Source/Private/ChunkDownloader.cpp` 开始。先在纸上写 `Lab / SnowFair / Windows / sunrise / 1001`。这五个值谁也代替不了谁。

| 停点 | 盯住的量 | 这一步能解释什么 |
| --- | --- | --- |
| `Initialize`、`LoadCachedBuild` | 平台字符串、部署名、本地旧清单 | 为什么第二次启动没走同样的网络路径 |
| `UpdateBuild`、`SetContentBuildId` | Deployment、ContentBuildId、配置段与拼出的根 | 版本和部署名相同可走快速返回，不能并发重入更新 |
| `TryLoadBuildManifest`、`TryDownloadBuildManifest` | 缓存 BUILD_ID、真实请求 URL | 为什么请求的文件叫 BuildManifest-Windows.txt |
| `ParseManifest`、`LoadManifest` | 行数、相对路径、文件版本、组内文件列表 | 旧版本标记被复用时，为什么客户端可能沿用缓存 |
| `DownloadChunkInternal`、`IssueDownloads` | 排队文件、请求和实际下载 | 是没映射、命中缓存，还是实际请求失败 |
| `MountChunkInternal`、`CompleteMountTask` | 各个文件状态和整组结果 | 一卷成功后是否还差另一卷 |

更新文件内容也要更新对应的文件版本与发布标识。普通版本字符串用于区分缓存，并不自动提供发布授权。受信任的清单、制品完整性和允许激活的版本沿用[第 130 课](130-pak-encryption-signing.md)与[第 133 课](133-android-patch-rollback.md)的约束。

</details>

<details>
<summary>在测试项目里试一次错号，检查回调和实际状态</summary>

测试用的下载协调器由长寿命对象持有。先 `GetOrCreate`，初始化一次，加载缓存，再串行 `UpdateBuild`。清单就绪后，先验证本次所需的全部 ID，再下载、挂载、验收。`MountChunk` 本身可以联动下载，若项目必须先验收缓存，就不要提前走便利路径。

下面是插在更新成功回调中的最小诊断片段，`Downloader` 是已初始化的 `TSharedRef<FChunkDownloader>`，`RequiredId` 是该次需求。片段未编译，省略上层对象生命周期。

~~~cpp
TArray<int32> Known;
Downloader->GetAllChunkIds(Known);
if (!Known.Contains(RequiredId))
{
    UE_LOG(LogTemp, Error, TEXT("Missing chunk %d"), RequiredId);
    return;
}
UE_LOG(LogTemp, Display, TEXT("Before download id=%d status=%d"),
    RequiredId, int32(Downloader->GetChunkStatus(RequiredId)));
~~~

要在**隔离诊断入口**重现开头的现象，可单独运行下面这段，不驱动活动按钮。先确认 1099 确实不存在。它只在回调里打印状态，用弱引用，避免回调一直持有下载器。调用者应在插件初始化并成功装载本轮清单之后发起，退出前协调完成。片段按本地头文件签名编写，未编译。

~~~cpp
const int32 ProbeId = 1099;
TWeakPtr<FChunkDownloader> Weak = Downloader;
Downloader->DownloadChunk(ProbeId, [Weak, ProbeId](bool bOK)
{
    if (auto Pinned = Weak.Pin())
    {
        const auto State = Pinned->GetChunkStatus(ProbeId);
        UE_LOG(LogTemp, Display, TEXT("PakLab id=%d ok=%d state=%s"),
            ProbeId, bOK, FChunkDownloader::ChunkStatusToString(State));
    }
});
~~~

- A 轮在专用测试环境请求存在的 1001。记下文件版本、请求数、实际长度、挂载列表和新读取的海报文件。
- B 轮只把需求改成 1099。先看防护在发请求前拒绝。若要观察原生回调，在独立诊断入口调用一次该未知 ID 的单项接口，只打印结果和状态，不改变业务可用标记。
- C 轮恢复 1001，保留完整缓存重启。没有网络流量也可能是正确的，把它与 B 的 Known 集合对照。
- D 轮用真实活动测试包替换格式样本，更新版本和长度。等待挂载后异步加载活动的独有标记资源，在游戏线程检查本次请求编号和对象结果。让旧回调晚到，观察它是否还能打开按钮。

首次进入前要同时满足本次版本、所需组可用和活动实际打开成功。退出时先让旧请求失效，再协调回调和 `Finalize`。不要把插件缓存当成永久回退副本，版本切换可能影响旧缓存。

</details>

---

**Epic 资料**　[下载和挂载接口 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ChunkDownloader/FChunkDownloader) · [选择内容版本 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ChunkDownloader/FChunkDownloader/UpdateBuild) · [托管清单 · 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/hosting-a-manifest-and-assets-for-chunkdownloader-in-unreal-engine) · [插件配置 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/setting-up-the-chunkdownloader-plugin-in-unreal-engine)

源码路径从 `Engine/` 算起。按本地 UE 5.7.4 分支核对，其他分支可按函数名搜索。[验证范围与复现实验](build-lab/README.md)

[← EX08](EX08-generate-patch.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX10 →](EX10-iostore-patch.md)
