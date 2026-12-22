# 第133课 · 给手游设计一套能回退的热更新系统

[Pak 路线](PAK_SERIES.md) · [← 132](132-pak-iostore-zen-loader.md) · [134 →](134-pak-unmount-lifecycle.md)

UE5.8 · Pak 连载 9/10 · 85 分钟主动学习（构建和下载等待另计） · 2026-12-19

玩家终于看到下载进度 100%。服务器说 Version=2，签名也合法。可就在游戏准备启动新版地图时，Android 系统杀掉了进程。第二天再打开，登录页不见了。

假如旧版本有 600 MiB 的补丁、新版本需要下载 180 MiB，其中一个 UTOC 已下载完成，配套 UCAS 只写了一半。请先在纸上回答：如果下载器直接覆盖旧文件，重启时应该加载哪一份？如果保留旧文件，却在下载前把 ActiveVersion 写成 2，会怎样？即使 Mount 返回 true，为什么 UI 仍可能是 Version=1？

今天只有一个核心概念：**热更新是一次带持久化提交点的版本切换，而不是下载完成后调用一次 Mount。** 这是业务层架构建议，不是 UE 自带的事务接口。

## 从一次失败发明版本槽（15分钟）

假设 1 已经通过业务健康检查，正在服务玩家。为了省空间，我们把新版文件直接写进旧目录。只需断网一次，新旧文件就可能混在一起；Pak 签名和 IoStore 索引能帮助发现问题，却不能从已覆盖的字节恢复旧版本。

所以先把下载目标改成独立暂存目录。再进一步，给每组制品一个不可变版本目录；下载完成后也不修改当前选择。这里的版本是内容版本，和 APK 的 versionCode、引擎 Pak 格式版本、安装 Chunk ID 都不同。

![图1：下载与激活隔离，旧版本始终保留（自绘示意）](133-version-slots.svg)

教学目录（不是 UE 或 Android 固定目录）：

~~~text
PatchLab/
  releases/v1/        # 已确认版本；不可变
  releases/v2/        # 完整且已验证后才可进入此目录
  staging/v2/         # .part、下载日志；不参与挂载扫描
  state/activation.json
~~~

状态和暂存目录必须由自己的启动器管理，不能把未验证的候选文件放进 UE 或插件自动扫描的挂载目录。Android 用应用私有、可写、非自动清理的持久目录；不要把 cache 当唯一可用版本，不硬编码 /sdcard。实际路径由目标设备的 UE 平台文件层、FPaths 返回值、应用存储策略共同确认。避免把文件更新扩展到 native so、dex 或可执行代码；本课只讨论兼容当前客户端的游戏内容。

现在再算空间：旧 600 + 新 180 = 780 MiB，是假设二者独立、已包含所需文件且无额外拷贝时的最低同时占用。若将暂存 180 MiB 再复制到 releases，峰值是 960 MiB；还需留出系统和下载工作区。设备已有 600 MiB 时，新增至少需要 180 MiB（复制方案至少 360 MiB）。磁盘不足时应停止尝试，不能为了新包先删除唯一已确认旧版本。实际峰值需测量，不是引擎性能数据。

## 把「下载成功」拆成六个可以检查的承诺（20分钟）

下载之前获取可信清单：版本 ID、允许的客户端构建范围、平台/纹理格式、依赖基础版本、各制品相对路径、长度、SHA-256、需要的签名/密钥标识，以及服务器发布授权。清单自身必须有可信来源（如固定可信发布公钥验证签名）；从同一个不可信地址同时下载文件和摘要无法证明发布者身份。TLS 是传输保护，不代替独立发布授权。路径拒绝绝对路径、..、重复和目录逃逸；限制文件数与总量。续传要核对 ETag 或等效强身份、Range/Content-Range 与偏移；资源变化、服务器改为返回完整响应时重新开始，最后仍验证全文件。

第130课签名提供数据真实性方面的证据；第131课文件清单提供组成证据；第132课要求配套 Pak/UTOC/UCAS、分区与所依赖的基础容器属于兼容构建。现在将三者放在同一版发布清单。签名不等于文件组完整，也不等于客户端兼容，更不等于业务可用。合法旧签名也不代表任意降级授权：回退只选择本设备仍被策略允许的已确认版本；若服务端强制最低版本或有不可逆数据迁移，应阻止进入业务、引导修复或升级，而不是绕过限制。

| 阶段 | 成功条件 | 失败处理 |
| --- | --- | --- |
| Downloading | 文件写入隔离 .part；进度可观察 | 保留可安全续传部分，不动已确认版本 |
| Verified | 可信清单、客户端兼容性、完整文件组与摘要全部通过；按配置核验容器签名 | 隔离候选，不挂载 |
| Ready | 完整制品已耐久化并形成不可变目录 | 检查空间与存储错误，仍选择旧版本 |
| PendingBoot | 持久记录候选与已确认版本、尝试次数/ID | 下一次冷启动尝试 |
| Trial | 启动前记录尝试已开始；挂载候选并执行业务探针 | 本进程若已污染，禁止继续业务；重启并选旧版本 |
| Confirmed | 探针通过且确认记录耐久写入 | 此前都不得删除旧版本；失败则仍视为未确认 |

![图2：候选启动与确认是不同状态（自绘示意）](133-activation-state.svg)

~~~mermaid
flowchart TD
    A["已确认 v1"] --> B["下载到暂存"]
    B --> C{"清单和全部制品验证通过？"}
    C -->|否| A
    C -->|是| D["耐久化完整 v2 目录"]
    D --> E["持久化 PendingBoot"]
    E --> F["冷启动前写入 Trial 标记"]
    F --> G["挂载候选并执行业务探针"]
    G --> H{"健康检查通过且确认记录写入成功？"}
    H -->|是| I["已确认 v2，旧版延迟回收"]
    H -->|否或进程中断| J["下一次冷启动回退 v1"]
    J --> A
~~~

图3：概念状态机，实际实现需要单写者锁、超时/重试策略和平台耐久性保证。不要直接把图当作 UE 内建状态机。

### 为什么只要一个权威提交点？

试试两个文件分别保存 active=2 与 confirmed=1：如果写入一半掉电，读者必须自行推断二者是否属于同一次切换。因此用一个小记录描述选择与试运行状态，例如：

~~~json
{"schema":1,"generation":7,"confirmed":"v1","candidate":"v2","phase":"PendingBoot","attempts":0}
~~~

启动协调器应在候选挂载前持久化 Trial/attempts=1，然后才允许进入候选。若进程在确认前被杀，下次读到 Trial 就知道上次未确认。教学策略选择一次尝试即回退，不声称适合所有产品；生产可按启动耗时、失败类型、网络条件和次数预算做调整，但必须有上限。确认记录在健康检查通过后才改为 confirmed=v2，清除 candidate。每次启动都重新核对所选目录的可信清单及必要文件；若确认版损坏且无获授权的旧版可用，进入安装包内独立修复入口。

同一文件系统内使用临时记录加平台支持的原子替换；确保写入文件数据和相关目录元数据的耐久性，处理错误与并发，保留可校验的上一代记录或 journal。原子可见性与断电耐久性不是一回事。不要假定 UE 的 MoveFile、SaveStringToFile 一次调用就提供 fsync、覆盖原子性或跨文件系统事务。Android 上须验证底层实现和实际存储行为；若不具备可靠语义，使用经过验证的事务存储方案。记录必须能检测截断、非法字段和不一致的版本 ID。应用数据备份/恢复或系统升级也需重新校验。这里不给一个看似可用却未经耐久验证的生产级提交函数。

## 从重启后的视角倒推写入顺序

把自己放到下一次启动的第一行。内存已经清空，你只能看到磁盘上的记录。若每次都在挂载成功后才写“开始试用”，而挂载恰好使进程退出，下次启动仍会把同一候选当作第一次尝试。这就是启动循环。

![在哪一次写入之后才算更新成功？](133-design.svg)

*中间断电时，下一次启动仍能识别未完成的试用。*

**纸上推演**　以下是教学记录或伪代码。

~~~text
刚进入试用     confirmed=1  candidate=2  trial=42  result=pending
确认写入成功   confirmed=2  candidate=空  trial=42  result=ok
重启仍见 pending → 按策略回到允许的已确认版本，或进入修复
~~~

### 最后一个插件回调之后，项目还缺哪个决定？

在 `Engine/Source` 目录用 ripgrep 查找，或在 IDE 中逐个搜索符号。先看定义，再查调用方。路径与重载以项目分支为准。

~~~bash
rg -n 'DownloadChunk|MountChunk|UpdateBuild' ../Plugins/Runtime/ChunkDownloader
~~~

在 `FChunkDownloader` 的下载和挂载完成点分别记录 build ID，再到项目启动入口找谁读取 confirmed。若只能找到插件的成功回调，就还缺一段跨进程决策。把试用记录的持久写入放到首次使用候选之前，业务健康检查之后才提交确认。写入失败时保留上一份有效记录。

**断点记录**　画出试用前后两份应落盘的记录。

**反例实验**　人为延迟第 42 次尝试的回调，等第 43 次开始后才投递。比较版本号和尝试编号，两者都匹配当前试用才允许提交。仅比较版本号会让上一次试用替这一次签字。

## 到 UE 源码中确认哪些工作已经有人做过（15分钟）

Epic UE5.8 的 ChunkDownloader 插件已有下载缓存、构建清单、挂载等接口。先启用 Use Pak File、Generate Chunks，启用插件，C++ 模块依赖加入 ChunkDownloader。真实 Android 项目先核对插件对该制包模式的支持，不凭文档标题假设任意 IoStore 组都可使用相同方式。

| 入口（相对 Engine/） | 你要在断点里观察什么 |
| --- | --- |
| Plugins/Runtime/ChunkDownloader/Source/Public/ChunkDownloader.h | FChunkDownloader::UpdateBuild、LoadCachedBuild：构建标识、清单获取与缓存 |
| Plugins/Runtime/ChunkDownloader/Source/Private/ChunkDownloader.cpp | DownloadChunk/DownloadChunks：下载回调、重试、磁盘不足处理；MountChunk/MountChunks：下载后挂载和结果回调 |
| 同一插件头文件与实现 | ValidateCache、CheckFileSha1Hash、Finalize：缓存验证、摘要适用范围、停止与清理边界 |
| Source/Runtime/PakFile/Public/IPlatformFilePak.h 及 Private/ | FPakPlatformFile::Mount 与 GetMountedPakFilenames：挂载与实际挂载列表；本地核对配套 IoStore 注册、返回值和路径顺序 |
| Source/Runtime/Core/Public/Misc/FileHelper.h 与 Private/Misc/FileHelper.cpp | FFileHelper::LoadFileToString：重新读取逻辑文件、检查内容和失败值 |
| Source/Runtime/CoreUObject/Private/Serialization/AsyncLoading2.cpp | 沿第132课 Package Store / I/O 请求定位目标包的首次加载；私有实现以本地源码为准 |

官方 FChunkDownloader API 将 DownloadChunks 的下载缓存与 MountChunks 的下载加挂载区分开。ValidateCache 公开描述为检查完整缓存的版本摘要，不自动赋予清单发行权限，也不保证业务版本提交、掉电恢复或回滚。不要用它替代上面的状态机，不要在尚未满足检查条件时调用会自动下载并挂载的接口。缓存插件的路径和生命周期可能与自己的版本槽策略冲突，应先确认实现，选择适配方式；本课实验用手工隔离制品以便理解，不要求改插件。API 与公开路径已核对，私有源码和真实调用顺序未读取、未运行。

~~~mermaid
sequenceDiagram
    participant App as 启动协调器（业务）
    participant D as 下载器与验证器
    participant S as 持久状态
    participant P as UE 容器挂载层
    participant L as 资产加载与登录页
    App->>D: 准备候选（不挂载）
    D-->>App: 完整验证后 Ready
    App->>S: 写 PendingBoot
    Note over App,S: 下一次冷启动
    App->>S: 先写 Trial 标记
    App->>P: 按兼容版本清单选择容器
    P-->>App: 挂载结果
    App->>L: 文本重读、首次资产加载、UI 检查
    L-->>App: 返回实际证据
    App->>S: 仅在通过时确认 v2
~~~

图4：建议的业务编排时序，不是 ChunkDownloader 内部调用栈。回调使用 attempt ID 和 generation 防止已超时的旧请求把新版确认；只允许一个状态写者，回调线程先按 API 契约核实，访问 UObject/UI 的工作回到 Game Thread。

## 实验：让手机在三个不同时间点被杀（30分钟主动操作）

先用 Windows Development 传统 Pak 小工程，再在自建 Android Development 包上复测。沿用第132课的 L_Start、L_Test、T_Marker 与 Content/PakLab/Version.txt，基线 Version=1。另做同平台、同客户端兼容构建的候选补丁，Version=2；地图中使用明显不同的颜色作为第二个独立业务标识。实际补丁按目标引擎支持的制包流程创建；若启用 IoStore，始终保留该版本全套关联文件。不要在现有业务或生产设备操作。保留原始制品，所有损坏测试只针对候选副本。

在启动地图的 C++ Actor 的 BeginPlay 调用下列函数。它只负责探针，不实现下载、签名或事务。调用时传入候选清单指定的预期版本；基线传 Version=1。实验只读已挂载后的 UFS 逻辑路径，不读 staging 的原始字节。

~~~cpp
#include "CoreMinimal.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

static bool ProbeVersion133(const FString& Expected)
{
    const FString Path = FPaths::ProjectContentDir()
        / TEXT("PakLab/Version.txt");
    FString Actual;
    const bool bRead = FFileHelper::LoadFileToString(Actual, *Path);
    // 教学文件为严格9字节 ASCII，无换行。
    const bool bMatch = bRead && Actual == Expected;
    UE_LOG(LogTemp, Display,
        TEXT("PatchLab133 expected=%s read=%d actual=%s match=%d"),
        *Expected, bRead, *Actual, bMatch);
    return bMatch;
}
~~~

再在 L_Start 创建 Soft Object Reference 到 T_Marker，使用 Async Load Asset，在 Completed 分支检查 Is Valid；随后 Open Level L_Test，检查地图 BeginPlay 打印与真实颜色。不要先硬引用候选资源；健康探针之前应避免加载新旧同名业务对象。要求文本、资源加载、地图和 UI/业务契约同时符合预期；不要只读一个 Version.txt。测试工程无不可逆存档/网络变更，生产需要把数据兼容、服务端协议和健康检查隔离考虑。

实际操作可先手工模拟状态记录和文件选择，再实现完整启动协调器。**如果没有实现 PendingBoot/Trial 的耐久状态机，下面的杀进程实验只能证明手工恢复，不可宣称自动回滚已验证。**

| 轮次 | 在哪里故障注入 | 重启后预期 | 推翻设计的证据 |
| --- | --- | --- | --- |
| A | 旧版正常冷启动 | 文本1、旧地图、确认v1 | 基线不一致，停止后续实验 |
| B | 下载写到一半，关闭网络或杀进程 | 仍选v1；候选不可见 | 自动扫描挂载半包、读取失败 |
| C | 对候选副本改动1字节或缺失配套 UCAS | 完整性/文件组验证拒绝，仍选v1 | 失败组进入挂载 |
| D | Ready 后、PendingBoot 写入前杀进程 | v1；可重新评估孤儿候选 | 未被状态引用的候选被自动启用 |
| E | Trial 标记已耐久写入、确认前杀进程 | 下次选v1，不循环崩溃 | 每次启动仍重复同一失败候选 |
| F | 下载验证成功但故意指定不存在的探针资产 | 健康检查失败，隔离候选，重启v1 | Mount 成功直接确认v2 |
| G | 全部探针通过并耐久确认后杀进程 | 再次选择v2，文本2与新地图 | 重启丢失确认或旧包抢占 |

Android 测试用自己的包名替换下面占位符，在指定设备上运行。force-stop 是进程中断测试，不是实际断电；不要把它当作存储耐久性完整证明。独立保留每轮日志，先记录故障注入点再执行。

~~~powershell
adb devices
adb shell am force-stop com.example.patchlab133
# 手动重新打开自己的测试应用，记录首次选择版本与探针
adb logcat -d -s UE
# 日志 tag 以实际构建为准；必要时使用 adb logcat --pid=<实际进程ID>
~~~

[实验记录表](133-lab-record.md)。上述所有引擎/手机行为为预期，未实测。若测试目标强制不同容器模式或存储路径权限受限，记录限制，不改变生产配置。

## 排错的第一条证据（5分钟）

下载卡住：查 HTTP 状态、实际落盘长度与磁盘剩余空间；不能只看 UI 进度。验证失败：查可信清单 ID、容器组来源、摘要以及客户端/平台兼容性，绝不记录密钥。Mount 成功但新版打不开：查实际挂载列表、匹配容器元数据与首次 Package 加载结果，再检查旧 UObject/业务缓存。确认后重启回到1：先查 activation record 的 generation、写入结果与恢复决策，而不是调 PakOrder。

记录 attempt ID、客户端构建、候选版本、状态、单调时钟时间、错误码、字节数、启动选择和业务探针结果。开发包使用 Unreal Insights 的 CPU、Asset Loading 和可用 I/O 轨迹；给自己业务代码的验证/激活阶段增加 TRACE_CPUPROFILER_EVENT_SCOPE 或普通时间戳，观察摘要计算是否堵塞 Game Thread、首次加载是否超时。实际通道、宏和支持按本地分支验证，不编造耗时。不要在 Game Thread 同步扫描数百 MiB 文件，不把所有失败都当网络错误。

**今天结课（5分钟）**：为什么下载成功不等于 Ready？为什么要先写 Trial 才挂载？签名合法但旧版本被覆盖后，为什么无法自动回退？如果磁盘有180 MiB余量而还需要一次全量复制，应当怎样决策？如果文本2而地图旧，哪条证据能否定 PakOrder 是唯一原因？

下一课 134：玩家还在游戏里，如何安全换掉旧资源？今天刻意选择冷启动激活来避免已加载 UObject、在途 I/O 和 Render/GPU 资源仍引用旧制品的问题。明天再解决为什么 Unmount 不是释放所有对象，更不是无条件删除旧文件的许可。

<details>
<summary>官方文档、API、视频与核实边界（2026-12-19）</summary>

- [UE5.8 Setting Up the ChunkDownloader Plugin](https://dev.epicgames.com/documentation/unreal-engine/setting-up-the-chunkdownloader-plugin-in-unreal-engine)：插件及制包设置。
- [UE5.8 FChunkDownloader API](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ChunkDownloader/FChunkDownloader) 与 [DownloadChunk API](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ChunkDownloader/FChunkDownloader/DownloadChunk?lang=en-US)：下载和挂载接口、源码文件位置与缓存边界。
- [UE5.8 Zen Loader](https://dev.epicgames.com/documentation/unreal-engine/zen-loader-in-unreal-engine?application_version=5.8)：配套容器和寻址机制。
- [UE5.8 Mobile Patch Utility Nodes](https://dev.epicgames.com/documentation/en-us/unreal-engine/mobile-patch-utility-nodes-in-unreal-engine)：移动端下载、空间与安装功能概览，不作为自动回滚保证。
- [UE5.8 GetMountedPakFilenames](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/GetMountedPakFilenames?lang=en-US) 与 [FFileHelper](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FFileHelper?application_version=5.8)：挂载证据与文本读取。
- [Creating Optional Content for Unreal Games | Inside Unreal](https://www.youtube.com/watch?v=xqlS6iNGhL8)（Unreal Engine 官方频道，2026-04-30）：分包、Primary Asset Labels、插件式 DLC 构建；建议结合前课看，不是 Android 事务回滚专项。已核实视频标题、日期、频道和简介，未完整观看；未找到高度相关的官方事务回滚源码视频。
- 5.8 版本的 ChunkDownloader 游戏集成与清单托管文档直链本次无法打开，搜索结果为 5.9，故不以其实现作为 5.8 核实依据。

状态机、版本槽、清单安全策略及持久化协议均为教学架构推导，而非 Epic 内建保证。无完整授权引擎源码或设备；C++ 片段未编译，Android/Windows 故障实验未执行；图为自绘，未冒充真实界面。用户学习掌握状态未确认。

</details>

---

**带走一个问题**　冷启动能清空内存。玩家不愿重启，谁来处理还在使用的旧数据？

[Pak 路线](PAK_SERIES.md) · [← 132](132-pak-iostore-zen-loader.md) · [134 →](134-pak-unmount-lifecycle.md)
