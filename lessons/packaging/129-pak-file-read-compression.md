# 第129课 · 文件读取、压缩与解压：为什么读取 4 KiB 可能需要解压整个块？

2026-12-16 · Pak 专项 05/10 · UE5.8 · 85 分钟

前置：[125 PlatformFile](125-platform-file.md) · [126 Pak 文件结构与索引](126-pak-format-index.md) · [127 Mount](127-pak-platform-file-mount.md) · [128 MountPoint 与 PakOrder](128-mount-point-path-pak-order.md)。结合 [W06 Android 地图打包](../world/006-map-cook-pak-iostore-android.md)。

> 核实范围：UE5.8 Epic 公开 API 的类、接口及注明的源码路径已核对；没有取得该版本完整私有函数体，图为教学职责链而非逐行调用栈。所有数据、代码、A/B 实验和菜单操作均为原创教学设计，未编译、未实际打包或真机测试。设计动机是工程解释，不是 Epic 内部历史记录。

## 一、从工程问题出发（8 分钟）

假设 Android 副本补丁 Mount 正常、路径命中最新 Pak，但进入地图时卡顿。若把包压得更小，加载一定更快吗？

前四课解决的是找到哪个文件、在哪个容器、对应哪个 Entry。本课从已命中 Entry 往下追，直到调用者得到逻辑文件的字节。目标是解释物理 I/O、解压和业务加载为何是独立成本，掌握 UE 中的压缩配置，并能设计可复现的随机读取实验。

早期最朴素的方案是把所有文件原样拼接，随机读取简单但下载及磁盘成本高；另一种极端是将整包做成一条压缩流，则从中间随机取数据可能要从流前部解码。独立可寻址压缩块把压缩收益与随机访问折中：不必解压整包，但会产生块边界读取放大、块表、临时缓冲和解码调度成本。

## 二、从逻辑文件句柄到容器字节（15 分钟）

```mermaid
flowchart TD
 A["业务：OpenRead(逻辑文件路径)"] --> B["活动 IPlatformFile 链"]
 B --> C["FPakPlatformFile：选择 Pak / Entry"]
 C --> D["FPakFileHandle：逻辑位置 ReadPos"]
 D --> E{"Entry 是否压缩"}
 E -->|否| F["映射逻辑位置到存储区间"]
 E -->|是| G["计算相交块与实际物理范围"]
 F --> H["底层容器 reader / I/O"]
 G --> H
 H --> I["按需要校验、解密、解压等处理"]
 I --> J["交付请求的逻辑字节"]
 J --> K["上层反序列化 / 业务"]
```

图不规定所有安全校验、解密、缓存和拷贝的准确执行顺序。同步和异步路线可能有不同实现；某些分支不用解压，某些直接写入目标缓冲，不一定存在额外一次复制。

| 层 | 职责及 UE5.8 已核对入口 |
| --- | --- |
| IPlatformFile | OpenRead、OpenAsyncRead，业务不直接操作压缩数据 |
| FPakPlatformFile | FindFileInPakFiles、OpenRead、OpenAsyncRead，定位容器和文件 |
| FPakFileHandle&lt;ReaderPolicy&gt; | 实现 IFileHandle；持有 Reader、ReadPos 和 FPakFile 引用 |
| FPakReaderPolicy&lt;EncryptionPolicy&gt; | Serialize(DesiredPosition, V, Length)、FileSize；是可研读的策略入口，不把它当作所有压缩路径的唯一实现 |
| FSharedPakReader | 临时持有共享 Archive 的包装对象 |
| FCompression | 按格式名提供解压等抽象接口；具体 codec 及调用点以本地源码为准 |

为什么要有 ReaderPolicy？句柄向上承诺的是可定位的逻辑文件视图，策略向下表达存储读取行为。这样同一个上层 Read/Seek 使用方式不必知道容器是否压缩或加密。模板是将不同策略组合的一种 C++ 设计，不等于每种 I/O 请求都走同一模板实例。

### 所有权与并发

FPakFileHandle 的 TRefCountPtr 保持容器对象引用；这并不承诺卸载后所有新读请求仍可发起。FSharedPakReader 的文档明确要求包装对象比 GetArchive 返回的引用活得更久。不要在临时包装对象上取引用后异步捕获该引用，也不要无同步地共享有可变读位置的句柄。参考第134课计划的卸载专题。

## 三、压缩块映射：从 ReadPos 算到物理 I/O（15 分钟）

第126课已经认识了 FPakEntry，本课将这些元数据用于真实读取的推演：

- UncompressedSize：逻辑文件长度；Size：序列化存储长度。
- CompressionBlockSize：参与逻辑块划分的块大小字段，具体含义与边界处理通过本地读实现确认。
- CompressionBlocks：压缩区间表，每项的 CompressedStart、CompressedEnd 描述存储区间。
- CompressionMethodIndex：容器算法表中的索引，不是跨版本固定的 codec 编号。
- Offset：文件记录位置，不必然等于用户数据首字节；需考虑序列化记录头、相对偏移版本及对齐。

教学模型假设文件由等长逻辑块 B 划分（末块可能较短），读取非空区间 [P,P+N)。先用 P >= 0、N > 0、P <= SizeLogical、N <= SizeLogical - P 检查边界，避免加法溢出。首块 = P / B；末块 = (P+N-1)/B，整数除法。实际解析不能把这个公式直接当作磁盘物理地址；查真实块表，并按版本解析存储偏移。

例：逻辑块 64 KiB，读取 P=62 KiB、N=4 KiB。

```text
逻辑文件：   0                  64                 128 KiB
             |------ Block 0 -----|------ Block 1 -----|
请求：                         [2 KiB|2 KiB]
压缩存储：   |-- 20 KiB --|-- 24 KiB --|  （自拟数据）
```

假设无缓存、两块完整且均需完整解码，物理压缩载荷为 44 KiB（不含头、对齐、校验、额外 I/O），解压输出总量为 128 KiB，业务收到 4 KiB。解压放大比 32 倍，压缩载荷与业务请求之比 11 倍。缓存命中、连续读合并或特定 codec 能力会改变实际量，不能把 44 KiB 当作真实磁盘计数。

| 假设逻辑块 | 4 KiB 对齐读取的解码量 | 跨一个边界的解码量 |
| --- | ---: | ---: |
| 64 KiB | 64 KiB（16 倍） | 128 KiB（32 倍） |
| 256 KiB | 256 KiB（64 倍） | 512 KiB（128 倍） |

表中假设各涉及块完整、均需整块解压且无缓存；不是 UE 默认块大小声明。末块输出长度应以实际逻辑剩余长度确定。FCompression::UncompressMemory 的输出长度参数必须是准确的解压尺寸，不能把用户需要的 4 KiB 随意作为完整块输出长度。

## 四、同步、异步与压缩策略（15 分钟）

同步读会让调用线程等待；异步读允许请求提交与等待结果分离，但不消除磁盘、CPU 解压或后续 Game Thread 初始化。UE5.8 IPlatformFile::OpenAsyncRead 公开文档还指出某些重载返回非空句柄并不代表文件已经确认存在。ReadRequest 提交偏移、长度、优先级等信息；等待完成、验证结果、缓冲所有权和回调线程要单独检查。不要在游戏线程发起异步后立即 WaitCompletion 并称作无阻塞优化。

在本地源码追踪同步 OpenRead → 句柄 Read / ReadAt → ReaderPolicy 选择；异步从 OpenAsyncRead → ReadRequest 追实际派生类型。检索 UncompressMemory 的调用者、缓存与解压任务，观察线程、锁、缓冲释放和错误传播。不要根据旧版教程推定压缩策略内部类名或锁粒度。

### Oodle Data 与压缩等级

Oodle Data 是包数据的压缩技术；Oodle Texture 涉及纹理编码，Oodle Network 针对网络；Android ASTC 是纹理格式。ASTC 与 Pak 压缩可能叠加，不能相互替代。

| 调整项 | 工程作用 |
| --- | --- |
| 是否启用压缩 | 包大小与 I/O、解码成本之间的平衡 |
| Oodle 方法（如 Kraken、Mermaid） | 压缩率与运行时解码速度的取舍 |
| Encoder Effort Level | 主要控制构建端编码投入；不能仅凭提高等级认定运行时一定变慢 |
| 块大小 | 影响局部读取放大与压缩收益 |
| 最小压缩收益阈值 | 避免对几乎不可压缩的内容浪费处理成本；实现可因 codec 而异 |

例：串行近似模型读取 128 MiB 逻辑数据，假设存储 200 MiB/s，压缩到 64 MiB，解压速度 400 MiB/s（以输出字节计）。未压缩 I/O 约 640 ms；压缩 I/O 约 320 ms + 解压约 320 ms = 640 ms。若能完全流水化，理想下界约 320 ms（忽略起停）；真实延迟还受队列、缓存、热降频等影响。全部为假设参数，不是任何 Android 设备跑分。不能以包大小单独预测地图加载耗时。

## 五、在 UE 中怎么使用：编辑器 A/B 配置及验证（22 分钟）

创建独立 C++ 教学工程 PakLab129，避免更改公司工程。准备两种各 1 MiB 的测试文件：重复文本和固定随机种子生成的二进制；另保留相同的测试地图、资源、Cook 输入。可以用 PowerShell 在工程外准备素材，再复制进 Content/PakLab（文件名 Probe.bin 为下文示例，使用重复文本的 ASCII 字节构造）。不要把测试数据提交到生产仓库。

```powershell
$lab = Join-Path $env:TEMP 'PakLab129'
New-Item -ItemType Directory -Force $lab | Out-Null
[IO.File]::WriteAllBytes((Join-Path $lab 'Probe.bin'),
    [Text.Encoding]::ASCII.GetBytes(('0123456789ABCDEF' * 65536)))
$r = New-Object System.Random 129
$b = New-Object byte[] 1048576
$r.NextBytes($b)
[IO.File]::WriteAllBytes((Join-Path $lab 'Random.bin'), $b)
```

### 编辑器步骤

1. Edit → Project Settings → Packaging，展开 Advanced，搜索 Use Pak File、Use Io Store、Create compressed cooked packages。只在支持该组合的教学目标平台测试传统 Pak；确认实际产物及构建日志，不能只看设置勾选。
2. 将测试文件放在 Content/PakLab，并在 Packaging 中配置 Additional Non-Asset Directories to Package 指向相对 Content 的 PakLab 目录（UFS），不是 Copy（Non-UFS）。核对 Cook/Stage 实际将这两份非资产文件放入容器。未打包进去则先修正配置。
3. A：关闭包压缩；B：开启压缩、启用 Oodle Data 插件（若可用），记录实际格式、方法、编码等级。两次使用相同引擎、配置、地图、设备、签名策略及独立输出目录。
4. 可增加 C：保持 B 的参数，尝试调整 Package Additional Compression Options（例如 -compressionblocksize=256KB）。选项和具体大小是否生效以当前版本构建日志和 UnrealPak 分析为准。不要在生产版本直接套用。
5. Platforms → Android → 支持的纹理格式（例如 ASTC）→ Development 打包。若本地目标平台不支持传统 Pak 组合，先用 Windows packaged Development 学习读路径，Android 留待实际支持的组合。PIE 只作功能对照。
6. 用匹配引擎版本的 UnrealPak -List 检查测试文件是否位于目标 Pak、是否有压缩及尺寸差异（输出字段因版本而异），保留包体大小、编码耗时和日志。具体命令及权限参照第126课；不要对已签名生产包做破坏性操作。

以上菜单和操作按公开文档设计，实际显示名称、格式和打包流程以本地 UE5.8 工程为准。完整双平台构建可能超过本节 22 分钟实验预算，可在今天先做 Windows 小包/已有实验工程，Android 真机作为延伸。

### C++ 探针：读取逻辑文件的一段

将以下函数放到教学 Actor 的 .cpp，从 BeginPlay 或实验按钮仅调用一次；包括 CoreMinimal.h 等。为了可比较性，不使用 FFileHelper 一次读全文件；固定偏移模拟随机访问。使用显式 bool 的 OpenRead 兼容重载（5.8 文档还提供新的 flags 重载，迁移时检查项目类型）。

```cpp
#include "CoreMinimal.h"
#include "HAL/PlatformFileManager.h"
#include "GenericPlatform/GenericPlatformFile.h"
#include "HAL/PlatformTime.h"
#include "Misc/Paths.h"

static void ProbePakRead(int64 Offset)
{
    const FString Path = FPaths::ProjectContentDir() / TEXT("PakLab/Probe.bin");
    IPlatformFile& PF = FPlatformFileManager::Get().GetPlatformFile();

    const double T0 = FPlatformTime::Seconds();
    TUniquePtr<IFileHandle> Handle(PF.OpenRead(*Path, false));
    const double T1 = FPlatformTime::Seconds();
    constexpr int64 Count = 4096;
    if (!Handle || Offset < 0 || Offset > Handle->Size() ||
        Count > Handle->Size() - Offset)
    {
        UE_LOG(LogTemp, Warning, TEXT("Probe: open or range failed"));
        return;
    }
    TArray<uint8> Bytes;
    Bytes.SetNumUninitialized(static_cast<int32>(Count));
    const double T2 = FPlatformTime::Seconds();
    const bool bOK = Handle->Seek(Offset) && Handle->Read(Bytes.GetData(), Count);
    const double T3 = FPlatformTime::Seconds();
    bool bMatch = bOK;
    if (bOK)
    {
        const ANSICHAR* Pattern = "0123456789ABCDEF";
        for (int32 I = 0; I < Bytes.Num(); ++I)
            bMatch &= Bytes[I] == static_cast<uint8>(Pattern[(Offset + I) % 16]);
    }
    UE_LOG(LogTemp, Display,
        TEXT("Probe Offset=%lld OpenMs=%.3f SeekReadMs=%.3f Match=%d"),
        static_cast<long long>(Offset), (T1-T0)*1000.0, (T3-T2)*1000.0, bMatch);
}
```

调用 ProbePakRead(60*1024) 与 ProbePakRead(62*1024) 对照；假设实际块为64 KiB，前者刚好止于边界，后者跨块。256 KiB 情况另用 252*1024、254*1024。注意测试文件的真实块表和压缩状态可能不同。预期各版本输出 Match=1；耗时没有预设赢家。若匹配失败先确认打包和命中容器，不修改引擎校验。IFileHandle::Read 在临近 EOF 时的行为不能简单假设成严格全长读取，故先检查范围；本实验文件不被并发修改。

上述函数测的是应用可见 Open 和 Seek+Read 时间，不直接测量解压耗时。为避免探针自身干扰，数据检查、日志与缓冲分配尽量不放入 Read 计时段。仅在实验环境运行；高频读取应避免阻塞 Game Thread。

### 性能对照表（待本地填写）

| 方案 | 最终容器大小 | 实际 codec/块 | Open ms | Read 中位数/P95 | CPU 解压/内存 | 字节验证 |
| --- | --- | --- | --- | --- | --- | --- |
| A 无压缩 | — | — | — | — | — | — |
| B 压缩 | — | — | — | — | — | — |
| C 不同块大小（可选） | — | — | — | — | — | — |

每个方案至少30次样本（P95 采用明确的百分位计算方法），分别记录新进程首读与热重复读，不能称重新启动进程一定清空 OS page cache。用固定读序列、设备温度和版本；计时收集与断点调试分开。Unreal Insights 的 Timing / File Activity（对应 trace 通道启用时）配合自定义计时区分等待 I/O、解码、Game Thread / 加载时序；官方指南此次可读版本为5.9，5.8 UI 和通道以本地为准。Android 用 adb logcat 收集探针日志；不把手机全局读盘统计当单 Pak 读取量。

## 六、源码研读路线与排错（7 分钟）

| 相对于 Engine/Source 的位置 | 入口与任务 |
| --- | --- |
| Runtime/PakFile/Public/IPlatformFilePak.h | FPakFileHandle、FPakReaderPolicy、FSharedPakReader、FPakEntry；看 ReadPos、所有权和策略 |
| Runtime/PakFile/Private/IPlatformFilePak.cpp | 从 OpenRead / OpenAsyncRead 跳实际定义，追创建句柄与解压选择；FSharedPakReader 构造函数的公开路径已核实 |
| Runtime/PakFile/Private/PakFile.cpp | FPakFile 构造及索引读取入口，回看块表及版本 |
| Runtime/Core/Public/GenericPlatform/GenericPlatformFile.h | IFileHandle、IPlatformFile 的同步接口契约 |
| Runtime/Core/Public/Async/AsyncFileHandle.h | IAsyncReadFileHandle、ReadRequest |
| Runtime/Core/Private/Misc/Compression.cpp | FCompression::UncompressMemory 的格式分发与错误处理 |
| Developer/DeveloperToolSettings/Classes/Settings/ProjectPackagingSettings.h | bCompressed 等构建配置；追 UAT 传参，区分编辑器选项和生效值 |

源码定义实际所在文件以 IDE 跳转为准，未核实的私有策略、缓存和任务类名不列作已确认接口。

| 现象 | 优先检查 |
| --- | --- |
| OpenRead 失败 | 125–128课的活动层、路径、挂载、命中条目 |
| 句柄成功，Read 失败 | 文件长度、块范围、版本、底层 I/O、压缩格式、签名/密钥及错误日志 |
| 读取慢且 CPU 忙 | 解压工作及并发、块大小、内存、热降频 |
| CPU 不忙但长时间等待 | 物理 I/O、队列、缓存、调度、同步等待 |
| 读很快但地图仍卡 | UObject 反序列化、依赖、组件注册、World 初始化、PSO（结合 W01–W06） |

IoStore 可能与 Pak 同时存在。Oodle Data 的配置可适用于两者，不代表 IoStore 的 Package 读取走 FPakEntry 和 FPakFileHandle；它的 chunk/容器读取、调度及压缩块将在132课单独研究。AES 和签名安全边界在130课讲，本课只作性能与数据访问分析。

## 七、复盘及验收（3 分钟）

1. 为什么业务读取的位置与 Pak 物理偏移不同？
2. 一个4 KiB请求为何可能解压128 KiB？实际物理读取量又为何不同？
3. FPakFileHandle 为什么要保持 FPakFile 引用？为什么不能让 FSharedPakReader 的引用逃逸？
4. 异步为什么不意味着没有 CPU 成本？
5. Oodle method 和 encoder effort 有什么差异？ASTC 是什么层的格式？
6. 压缩后包更小、地图加载却变慢，如何设计可重复对照？

验收：提交两组 A/B 的配置、真实日志及字节校验结果，说明一次跨块读取的实际证据，能区分应用计时和底层统计。课程已发布不等于已掌握。

## 八、官方资料（2026-12-16）

UE5.8 API 页面及可检索正文已核对：

- [FPakFileHandle（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFileHandle?lang=en-US)
- [FPakReaderPolicy（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakReaderPolicy)
- [FSharedPakReader（5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/PakFile/FSharedPakReader)
- [FPakEntry（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakEntry?application_version=5.8)
- [FPakCompressedBlock（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakCompressedBlock?lang=en-US)
- [FPakPlatformFile（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile?application_version=5.8)
- [FCompression::UncompressMemory（5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Core/FCompression/UncompressMemory)
- [IPlatformFile::OpenRead（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/IPlatformFile/OpenRead?application_version=5.8)
- [IPlatformFile::OpenAsyncRead（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/IPlatformFile/OpenAsyncRead?application_version=5.8)
- [IFileHandle::Read（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/IFileHandle/Read)
- [IAsyncReadFileHandle（5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Core/IAsyncReadFileHandle)
- [UProjectPackagingSettings（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Developer/DeveloperToolSettings/UProjectPackagingSettings?application_version=5.8)

图文参考：[Oodle Data（5.9）](https://dev.epicgames.com/documentation/unreal-engine/oodle-data?lang=en-US)（5.8 固定版读取失败）、[Timing Insights（5.9）](https://dev.epicgames.com/documentation/unreal-engine/timing-insights-in-unreal-engine?lang=en-US)；只作流程及设置理解，非5.8逐项验证。[Reducing Package Sizes with Oodle Compression](https://dev.epicgames.com/community/learning/tutorials/ry2D/unreal-engine-reducing-package-sizes-with-oodle-compression) 为 Epic Developer Community 公开案例（2022-04-08，2026-03-03 更新），不是本项目实测或普遍压缩率承诺。

视频：[Packaging Your Project in Unreal Engine](https://www.youtube.com/watch?v=-OyVWhP2ekk)（Unreal Engine 官方频道，2025-12-17）仅作基础打包操作参考；标题、频道、描述已检索核实，视频本身未播放，未找到能核实的直接讲解 UE5.8 Pak 解压内部调用栈的官方专项视频。

下一课：130 · AES 加密与 Pak 签名（Pak 专项 06/10）。
