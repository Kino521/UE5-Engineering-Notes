# Pak 分包实战 09 · 下载进度已经 100%，为什么活动按钮还不能点？

[← EX08](EX08-generate-patch.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX10 →](EX10-iostore-patch.md)

**制作下载清单，区分缓存、挂载、加载与业务确认**　｜　约 80 分钟，构建等待另计

## 01　你愿意让一个布尔值打开活动吗

客户端弹出“下载成功”，UI 发布了进入活动的消息，玩家点进去只看见空白。你在回调里停住，`bSuccess` 确实为真。服务器同事也没有收到失败请求。先别查网速。**如果压根没有发出请求，两个人说的会不会都是真的？**

在本地 UE 5.7.4 分支读到一个很好的反例。单个 `DownloadChunk` 和 `MountChunk` 遇到查不到编号或没有映射文件的路径时，会记录警告，并有按成功安排回调的分支。这里的“本次没有要继续做的工作”，不等于“活动内容已经可以用”。同一分支 `GetChunkStatus` 对未知编号会给出 `Unknown`。这条结论限定在读过的实现和对应单项接口，升级时重新验证。

![清单选定版本，下载取得字节，挂载建立访问，资源探针决定是否开放。](EX09-design.svg)

## 02　先把打包机的语言翻译给手机

EX06 的 `pakchunklist.txt` 是构建过程使用的列表。手机关心的是这次发布有哪些文件、自己缺哪些、去哪里取。我们给 EX08 的传统 Pak 做一个**仅用于验证格式**的单行样本。它依赖已安装的 base，不能把只有几个文本的练习包当活动资产包。

~~~text
$NUM_ENTRIES = 1
$BUILD_ID = Lab11
v11_P.pak	608	event-v11	1001	/Windows/v11_P.pak
~~~

最后一行有四个真实 Tab。依次是文件名、文件长度（字节）、文件版本、下载组 ID、相对于本次 Build 目录的路径。`608` 来自上一课的那一次运行，换一台机器请用实际长度。这个 1001 是实验清单手工分配的组号，不会改写容器内部。

要避免复制时 Tab 变空格，用 PowerShell 从自己的实验目录生成一份 UTF-8 无 BOM 文件。这里在已有 `v11_P.pak` 同目录执行，输出路径应是新文件。

~~~powershell
$f = Get-Item -LiteralPath '.\v11_P.pak' -ErrorAction Stop
$line = @($f.Name, $f.Length, 'event-v11', '1001', '/Windows/v11_P.pak') -join [char]9
$rows = @('$NUM_ENTRIES = 1', '$BUILD_ID = Lab11', $line)
$dest = Join-Path $f.DirectoryName 'BuildManifest-Windows.txt'
if (Test-Path -LiteralPath $dest) { throw 'Use a fresh directory' }
[IO.File]::WriteAllLines($dest, [string[]]$rows, [Text.UTF8Encoding]::new($false))
~~~

本次已用上面这段命令从实测的 v11_P.pak 写出同样的五列清单。假定受控测试站点根为 `https://cdn.example.invalid/lab`，在其下准备 `Lab11/BuildManifest-Windows.txt` 和 `Lab11/Windows/v11_P.pak`。域名仅作示意，不会有可访问的服务。本机离线运行 `python lab.py manifest` 就能对照正确、错组、空格替 Tab 三种结果。校验器是本课约定的严格子集。

## 03　从配置读到缓存

在空白 C++ 工程启用 ChunkDownloader，给实际使用的模块添加 `ChunkDownloader` 依赖。头文件为 `ChunkDownloader.h`。`DefaultGame.ini` 的示意如下。真实联调时使用自己控制的测试地址，先确认目标平台和打包方式支持该交付路径。

~~~ini
[/Script/Plugins.ChunkDownloader Lab]
+CdnBaseUrls=https://cdn.example.invalid/lab
~~~

从 `Plugins/Runtime/ChunkDownloader/Source/Private/ChunkDownloader.cpp` 开始。先在纸上写 `Lab / Lab11 / Windows / event-v11 / 1001`。这五个值谁也代替不了谁。

| 停点 | 盯住的量 | 这一步能解释什么 |
| --- | --- | --- |
| `Initialize`、`LoadCachedBuild` | 平台字符串、部署名、本地旧清单 | 为什么第二次启动没走同样的网络路径 |
| `UpdateBuild`、`SetContentBuildId` | Deployment、ContentBuildId、配置段与拼出的根 | 版本和部署名相同可走快速返回，不能并发重入更新 |
| `TryLoadBuildManifest`、`TryDownloadBuildManifest` | 缓存 BUILD_ID、真实请求 URL | 为什么请求的文件叫 BuildManifest-Windows.txt |
| `ParseManifest`、`LoadManifest` | 行数、相对路径、文件版本、组内文件列表 | 旧版本标记被复用时，为什么客户端可能沿用缓存 |
| `DownloadChunkInternal`、`IssueDownloads` | 排队文件、请求和实际下载 | 是没映射、命中缓存，还是实际请求失败 |
| `MountChunkInternal`、`CompleteMountTask` | 各个文件状态和整组结果 | 一卷成功后是否还差另一卷 |

更新文件内容也要更新对应的文件版本与发布标识。普通版本字符串用于区分缓存，并不自动提供发布授权。受信任的清单、制品完整性和允许激活的版本沿用[第 130 课](130-pak-encryption-signing.md)与[第 133 课](133-android-patch-rollback.md)的约束。

## 04　专门试一次错号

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

要在**隔离诊断入口**重现开头的现象，可单独运行下面这段，不连接开放按钮。先确认 1099 确实不存在。它只在回调里打印状态，用弱引用避免延长协调器所持下载器的生命周期。调用者应在插件初始化并成功装载本轮清单之后发起，退出前协调完成。片段按本地头文件签名编写，未编译。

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

- A 轮在专用测试环境请求存在的 1001。记下文件版本、请求数、实际长度、挂载列表和新读的文本。
- B 轮只把需求改成 1099。先看防护在发请求前拒绝。若要观察原生回调，在独立诊断入口调用一次该未知 ID 的单项接口，只打印结果和状态，不改变业务可用标记。
- C 轮恢复 1001，保留完整缓存重启。没有网络流量也可能是正确的，把它与 B 的 Known 集合对照。
- D 轮用真实活动测试包替换格式样本，更新版本和长度。等待挂载后异步加载活动的独有标记资源，在游戏线程检查本次请求代次和对象结果。让旧回调晚到，观察它是否还能打开按钮。

首次进入前要同时满足本次版本、所需组可用和真实业务探针通过。退出时先让旧请求失效，再协调回调和 `Finalize`。不要把插件缓存当成永久回退副本，版本切换可能影响旧缓存。

## 05　把“下载成功”的日志拆开

一行记录 `build / request / id / expected files / actual bytes / mount / fresh read / asset / decision`。文本读取成功而地图打不开时，已经有理由把断点从网络层移开。下节课我们故意在 `.pak` 里找不到一张明明能显示的海报。

---

**Epic 资料**　[下载和挂载接口 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ChunkDownloader/FChunkDownloader) · [选择内容版本 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ChunkDownloader/FChunkDownloader/UpdateBuild) · [托管清单 · 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/hosting-a-manifest-and-assets-for-chunkdownloader-in-unreal-engine) · [插件配置 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/setting-up-the-chunkdownloader-plugin-in-unreal-engine)

源码相对 `Engine/`，实现细节取自本地 UE 5.7.4 分支静态阅读。链接标注查阅时的文档版本。[验证范围与复现实验](build-lab/README.md)

[← EX08](EX08-generate-patch.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX10 →](EX10-iostore-patch.md)
