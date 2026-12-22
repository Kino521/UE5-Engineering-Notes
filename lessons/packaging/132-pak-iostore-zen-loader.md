# 第132课 · 有了 Pak，为什么还要引入 IoStore？

[Pak 路线](PAK_SERIES.md) · [← 131](131-pak-list-audit.md) · [133 →](133-android-patch-rollback.md)

UE5.8 · Pak 连载 8/10 · 80–90 分钟主动学习（完整构建等待时间另计） · 2026-12-18

第125课，我们将30万个散文件塞进一个容器。第126课加上索引，第127–128课实现挂载和覆盖。第129课处理压缩，第130课解决信任，第131课学会检查清单。

我们以为系统已经完成。现在碰到新的需求：在手机上点击进入地图，除了 Version.txt 的9个字节，还必须尽快加载地图、网格、材质、纹理与 Shader。

构建同一个教学工程，打开 IoStore 后，原来在 Pak List 中可以观察到的地图包路径不一定还出现在清单中，可是地图仍然能正常进入。与此同时，普通的 Version.txt 还可以通过 FileHelper 读到。

**先预测：是不是地图没有被 Cook？是不是应该重新打进 Pak？为什么配置文本与地图出现不同结果？**

今天的核心不是多认识两个文件后缀，而是理解：**Pak 优化的是按文件名读取字节的容器；IoStore 和 Zen Loader 联合优化的是运行时包依赖处理与按 Chunk ID 读取数据的系统。**

## 一、回到引擎设计者的桌子：文件读得快，为什么加载还是慢？（15分钟）

假设一张小地图 L 引用网格 M，网格使用材质 K，材质引用纹理 T。真实 UE 的对象和依赖关系复杂得多，这里只画四个节点，目的是分清文件查找和依赖调度。

传统 Pak 已经能通过名字快速定位文件，也支持压缩、异步读取、缓存。问题不是 Pak 无法随机访问，而是通用文件接口只回答“哪里有这些字节”，并不天然告诉上层“下一个要创建或序列化哪个 UObject、它依赖谁、哪些请求可以并行”。

想象你只能拿着文件名请求：

1. 找到 L 的包数据，读取包头和必要元数据。
2. 根据导入信息找到 M、K 等依赖；如果尚未具备信息，还需要更多查找和处理。
3. 等待各对象满足创建与序列化条件，再完成加载。

这不是对旧加载器逐行执行的描述；旧 EDL 同样有异步加载与预加载依赖等优化。我们问的是：若部分依赖图在构建时已知，为什么要在每一台玩家手机上反复计算？

于是引擎设计者做两个决定：

- 在 Stage 阶段把已有 Cook 结果整理成适合加载器使用的包元数据和依赖关系，减少运行时准备工作。
- 将包数据、Shader 和部分 BulkData 放入可按标识符寻址的容器，由统一的 I/O 调度接口提交读取任务，使存储后端能够采用平台适合的策略。

UE5.0 发布说明和 UE5.8 Zen Loader 文档说明了这一架构演进。实际 I/O 性能仍受请求模式、压缩、缓存、线程、设备和内容影响，不能只凭启用 IoStore 宣称固定百分比提升。

![图1：普通文件与 Cook 后资源的双路径（自绘示意）](132-two-read-paths.svg)

图1说明的是职责分工，不是所有 UE5 版本的精确调用栈。两条路径可以在同一个安装包中共存。普通文本仍可能在 Pak 或 loose 文件；在本课 UFS 对照实验中预计由配套 Pak 提供。

## 二、三个层次的名字：不要把 PackageId、ChunkId、分包编号混成一个东西（15分钟）

我们从软对象路径 /Game/PakLab/T_Marker.T_Marker 出发。资源系统需要解释这个名字并加载所属 Package；Cook 后的实际字节则可能分散到不同用途的数据块。

| 名称 | 它在回答什么 | 教学示例 |
| --- | --- | --- |
| Long Package Name | 哪个 UE 包？ | /Game/PakLab/T_Marker |
| Object Path | 哪个包中的哪个对象？ | /Game/PakLab/T_Marker.T_Marker |
| FPackageId | 逻辑包的标识是什么？ | 由 FPackageId::FromName 生成 |
| FIoChunkId | 要读取哪一份可寻址内容？ | 包导出数据、BulkData 等不同 Chunk |
| 安装 Chunk ID | 资源属于哪组下载/安装内容？ | Primary Asset Label 选择 Chunk 0 或 1 |
| 容器 ID | 哪一个 IoStore 容器？ | FIoContainerId |

一个 Package 不等于一个 FIoChunkId；一个安装分包也不等于一次 I/O 读取。举例，T_Marker 的对象数据和非内联纹理 BulkData 可以有不同的 I/O 标识。不要直接把 PackageId 的整数当成 ChunkId，也不要试图用 Object Path 直接在 UCAS 中当文件名搜索。FIoChunkId 的生成规则因 Chunk 类型而异，应以本版本生产者为准。

### UTOC 和 UCAS 究竟各负责什么？

| 产物 | 角色 | 如何诊断 |
| --- | --- | --- |
| .pak | 通用文件归档，可存放非包数据及其他支持的文件；关闭 IoStore 时通常也承载 Cook 包文件 | 用匹配版本 UnrealPak 的传统 List |
| .utoc | 容器目录和描述信息，关联 Chunk 标识与逻辑范围、压缩块及容器元数据 | 读取 TOC、枚举 Chunk、检查大小与容器配对 |
| .ucas | 实际的数据载荷，可存在多个分区文件 | 根据 TOC 访问对应分区和块，而非扫描全文 |
| global.utoc / global.ucas | 在常见构建中属于全局容器相关产物 | 和同次完整构建中的其他容器一起检查，不凭文件名猜其完整内容 |

![图2：从 Chunk ID 到实际容器块（自绘示意，所有 ID 与偏移是教学符号）](132-utoc-ucas.svg)

图2故意将一个 Chunk 跨多个压缩块画出来。逻辑 Offset 不能简单等同于物理 OffsetOnDisk，分区也可能改变实际文件；5.8 的 FIoStoreTocChunkInfo 提供这些不同字段。TOC 不是资源依赖图的同义词：Package Store 负责包级加载元数据与导入包信息，TOC 负责容器内数据定位。Package Store 元数据如何编码到容器，以目标版本 Container Header 和 Stage 输出为准。

**反例：只有 UCAS，没有对应 UTOC，是否可以正常加载？** 在普通 IoStore 容器读取路径中缺失关联的索引就无法按预期定位数据。只有 UTOC 也不够，仍需数据分区。即使二者文件均存在，也不能自动推出已注册、版本兼容、完整性通过或依赖全部满足。

## 三、真正的设计变化：把一部分运行时工作搬到构建时（15分钟）

![图3：Cook、Stage、Runtime 的责任边界（自绘示意）](132-stage-runtime.svg)

~~~mermaid
flowchart TD
    A["Editor 资产和依赖"] --> B["Cook：面向目标平台的包数据"]
    B --> C{"Stage：Use Io Store"}
    C -->|关闭| D["Pak：文件索引与 Cook 文件"]
    C -->|开启| E["Package Store 元数据和加载关系"]
    C -->|开启| F["UTOC + UCAS：按标识寻址的数据"]
    C -->|开启| G["配套 Pak：普通文件等"]
    E --> H["Zen Loader：包依赖与对象加载"]
    H --> I["IoDispatcher：读请求与后端"]
    F --> I
    I --> J["必要的字节返回后进行对象加载"]
    D --> K["传统包读取路径"]
    K --> J
    G --> L["FileHelper / PlatformFile：文件路径请求"]
~~~

图4：构建到运行时的概念流向。实际创建和反序列化可在满足依赖后分阶段进行，箭头不代表所有包读取完成才开始创建任何对象。

Zen Loader 是加载器；IoDispatcher 是 I/O 接口和调度体系；IoStore 是容器体系。不要将三者等同。还有一个容易混淆的名字 Use Zen Store，它涉及 Cook 输出的开发期存储服务，不是打开 IoStore 或启动运行时 Zen Loader 的同义开关。5.8 项目设置对这三者给出了不同说明。

收益是运行时少做部分元数据处理、可以按 Chunk 发起 I/O、便于底层调度。代价是制品更强地依赖构建阶段的规则，包与依赖元数据必须一起匹配；某些传统文件管理和重定向思路无法不加验证地移植。官方 Zen Loader 文档也指出了非文件路径访问、内联 BulkData 重新读取及重定向限制，具体行为需核对本地 5.8 分支，不一概推广到所有软引用和加载类型。

### 源码地图：沿两个问题读，而不是一口气读完 CoreUObject

| UE 源码入口（相对 Engine/） | 核对点 |
| --- | --- |
| Source/Runtime/Core/Public/IO/PackageId.h | FPackageId::FromName / Value：包名称到标识接口。 |
| Source/Runtime/Core/Public/IO/IoChunkId.h | FIoChunkId::GetChunkType / ToString / IsValid；搜索创建各类型 Chunk ID 的调用者。 |
| Source/Runtime/CoreUObject/Public/Serialization/PackageStore.h | IPackageStoreBackend::GetPackageStoreEntry：包元数据和导入依赖的查询契约。 |
| Source/Runtime/CoreUObject/Private/Serialization/AsyncLoading2.cpp | 本地搜索 FAsyncLoadingThread2、FAsyncPackage2、GetPackageStoreEntry、IoBatch，观察加载任务状态、查询依赖和提交请求的实际调用位置；私有实现需按分支核验。 |
| Source/Runtime/Core/Public/IO/IoDispatcher.h | FIoDispatcher::Get、NewBatch、DoesChunkExist；FIoBatch::Read 与 Issue 类接口，读取和提交是不同阶段。 |
| Source/Runtime/Core/Private/IO/ | 搜索 FIoDispatcherImpl、IIoDispatcherBackend 的实现和 TOC/压缩块相关解码位置，区分逻辑地址和真实文件读。 |
| Source/Runtime/PakFile/Public/IPlatformFilePak.h 与 Private/ | 检查 FPakPlatformFile::Mount 的本地实现及 companion container 处理条件；不是所有任意 Pak 都会挂载任意 IoStore 容器。 |
| Source/Developer/IoStoreUtilities/、Source/Programs/AutomationTool/ | 本地搜索 IoStore、Describe、bUseIoStore、SkipIoStore 与写容器分支，把 UAT 日志中的参数和响应清单追到实际实现。 |

**调试顺序 A（普通文本）**：从 FFileHelper::LoadFileToString 进入本地实现，沿文件打开/平台文件链追踪到实际来源。第128课已经研究过路径匹配和 PakOrder。

**调试顺序 B（首次加载纹理）**：在 Dev 构建中发起 Async Load Asset，先记录包名和已加载状态；从本地异步加载器查 Package Store 查询、相关 FIoBatch 提交、请求完成以及加载器对象阶段。记录实际线程、调用栈和 Chunk Type。不要预设每个软对象请求一定产生磁盘读取：对象已经驻留或缓存命中时可能没有新增读盘。

~~~mermaid
sequenceDiagram
    participant Game as 业务代码
    participant Loader as Zen Loader
    participant Store as Package Store
    participant IO as IoDispatcher
    participant Backend as 容器后端
    Game->>Loader: 请求未驻留的资产
    Loader->>Store: 查包标识对应的元数据
    Store-->>Loader: 导入依赖等信息
    Loader->>IO: 构建并提交 Chunk 读取请求
    IO->>Backend: 调度所需数据
    Backend-->>IO: 返回结果或错误
    IO-->>Loader: 通知读取完成
    Loader-->>Game: 满足加载条件后完成回调
~~~

图5：教学时序，只展示关键依赖关系，省略并发、优先级、重试、创建/序列化交错和缓存。FIoStoreReader 是工具侧方便读取容器的 API，不是这里的必经运行时函数。

## 把一次“地图慢”拆成可以证伪的假设

假设启动后第 5 ms 发起关键读取，9 ms 收到数据，38 ms 目标对象才就绪，50 ms 首次显示。有人建议把容器读取再提速一倍。假如其余工作完全串行且时间不变，最多能省多少？

![加载地图要等哪一段？](132-design.svg)

*只跟踪一条依赖路径。其他请求可以并行，不能把所有耗时相加。*

**纸上推演**　以下是教学记录或伪代码。

~~~text
关键读取      9 − 5 = 4 ms
读取耗时减半  4 ÷ 2 = 2 ms
预测首帧     50 − 2 = 48 ms   （教学假设）
~~~

### 谁请求包元数据，谁负责把读取送出去？

在 `Engine/Source` 目录用 ripgrep 查找，或在 IDE 中逐个搜索符号。先看定义，再查调用方。路径与重载以项目分支为准。

~~~bash
rg -n 'GetPackageStoreEntry|FIoBatch::Read|FAsyncPackage2' Runtime/CoreUObject Runtime/Core
~~~

在 `AsyncLoading2.cpp` 从目标包名追到包标识，观察 Package Store 查询。再从 `FIoBatch::Read` 的调用方追一次实际数据请求，记录 Chunk 标识、提交和完成事件。最后在项目的对象可用回调与首帧分别打点。用请求标识关联，切换线程之后调用栈不一定连得起来。

**断点记录**　对齐包名、数据请求和首帧这三个时间点。

**反例实验**　用相同地图分别采集传统 Pak 和 IoStore 的加载轨迹。若最晚完成的是另一条依赖，这 2 ms 甚至不会改变首帧。先在 Insights 中找到首帧真正等待的任务，再决定要调读取、反序列化还是资源创建。

## 四、上机实验：同一个地图，做两套完整的包（30分钟主动操作）

### 1. 做一个只包含四种数据的工程（10分钟）

新建独立的 C++ Blank 工程 PakLab132。创建 /Game/PakLab/L_Start 和 L_Test 两张地图；在 L_Test 放置一个 Cube，使用自建材质 M_Marker 和导入的小纹理 T_Marker。让初始地图 L_Start 不硬引用 L_Test 或 T_Marker。准备一个按钮或按键，用 Blueprint Soft Object Reference 指向 T_Marker，调用 Async Load Asset，在完成分支打印是否有效；另一个按钮 Open Level（by Name）打开 L_Test，地图 BeginPlay 打印标识。

在磁盘 Content/PakLab/Version.txt 写入 ASCII 文本 Version=2（不加换行可保持9字节）。Project Settings > Project > Packaging 中：
- Use Pak File 开启，两组保持相同；
- 在 Additional Non-Asset Directories to Package 添加 PakLab，让普通测试文件按 UFS 规则进入制品（检查本地设置含义和 Stage 清单，不将 Copy 组混入）；
- Maps to include in a packaged build 明确加入两张地图；
- 固定 Development、同一平台与纹理压缩、相同压缩/加密/签名配置、相同地图和资产；简单教学工程暂关闭加密和签名，不用于生产。

![图6：对照配置及产物关系（设置名称示意，非编辑器截图）](132-packaging-ab.svg)

### 2. 只改变 Use Io Store（10分钟）

选择目标支持两种模式的 Windows Development 先验证。A 关闭 Use Io Store；B 开启。分别完全构建、Cook 和 Stage，归档到全新目录 A/、B/，不要在同一个旧 Stage 目录增量混用。把实际 UAT 命令、Cook 资产列表和日志随实验保存。5.8 官方文档也给出 -SkipIoStore 与 DefaultGame.ini 的 bUseIoStore=False 选项；本课不叠加命令行与 UI 覆盖，避免混淆。以最终 UAT 参数、生成的文件和实际运行结果确认配置生效。

若目标的构建策略强制 IoStore 或不支持其中一种模式，记录限制，改在支持的 Windows 实验目标验证；不要强改业务项目。

~~~powershell
# 在分别归档的 A、B 目录中枚举产物，路径自行替换
Get-ChildItem 'D:/PakLab132/A','D:/PakLab132/B' -Recurse -File |
  Where-Object { $_.Extension -in '.pak','.utoc','.ucas' } |
  Select-Object FullName,Length
~~~

观察 A 的地图及依赖在传统 Pak 列表中的条目；B 中重点看同组 UTOC、UCAS、可能的分区与配套 Pak。如果 Android 的 APK/扩展包把这些产物封装起来，先检查对应 Stage 输出和安装制品中的文件关系，不要只搜索 APK 外部目录。

### 3. 解答“这个地图到底有没有被打入容器？”（5分钟）

用同一次安装的 UnrealPak.exe。A 选真实存在的传统 Pak，B 选真实存在的配套 Pak 分别运行传统 List。第131课 Python 工具只审计传统文件名清单，不能用它的 PASS 证明 IoStore 中的地图完整；同样，未列出 .umap 不等于地图不在制品。

~~~powershell
$u = 'C:/UE_5.8/Engine/Binaries/Win64/UnrealPak.exe'
# 替换为 A/B 中实际找到的 Pak；输出分别保存
& $u 'D:/PakLab132/A/path/to/actual.pak' -List
& $u 'D:/PakLab132/B/path/to/actual.pak' -List
~~~

UE5.8 Zen Loader 文档还提供 IoStore 的 list/diff/extract 和 Describe 功能；Describe 示例使用 global.ucas 并输出包依赖及导入/导出。先看你实际版本的 UnrealPak 帮助及 UAT 日志，确认参数形式。若存在相应 global.ucas 且本地工具支持文档形式，可从完整 B 容器目录尝试以下只读描述（本课无加密和生产密钥）：

~~~powershell
& $u IoStore '-Describe=D:/PakLab132/B/path/to/global.ucas' '-DumpToFile=D:/PakLab132/describe-B.txt'
$LASTEXITCODE
~~~

以上路径为占位示例；结合同目录全套关联容器。若工具要求其他参数、CryptoKeys 或不同路径形式，检查相同版本帮助和实际错误，不猜命令、不把缺文件当空清单。对于加密测试，仅使用隔离工程生成的测试密钥，不将密钥上传仓库。若 Describe 不可用，用实际版本支持的容器列表工具或 FIoStoreReader 枚举，记录无法核实的字段。

### 4. 运行时分别验证文本与资产（5分钟）

在自己的测试 Actor（初始地图）BeginPlay 执行：

~~~cpp
#include "CoreMinimal.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "IO/PackageId.h"

// 放在独立的函数内，供 BeginPlay 调用；不是整个 Actor 定义。
static void ProbePakLab132()
{
    FString Version;
    const FString FilePath =
        FPaths::ProjectContentDir() / TEXT("PakLab/Version.txt");
    const bool bRead = FFileHelper::LoadFileToString(Version, *FilePath);
    const FName PackageName(TEXT("/Game/PakLab/T_Marker"));
    const FPackageId PackageId = FPackageId::FromName(PackageName);
    UE_LOG(LogTemp, Display,
        TEXT("Lab132 text ok=%d value=%s, PackageId=0x%016llx"),
        bRead, *Version, static_cast<unsigned long long>(PackageId.Value()));
}
~~~

这个探针只表明文本读取结果和包标识，PackageId 有效不代表资源存在。资产证据来自蓝图的 Async Load Asset 完成结果，地图证据来自 Open Level 后的 BeginPlay。首次启动 A 和 B 后做同一操作顺序；不要用 PIE 当作已打包验证。使用实际名称，确保 T_Marker 被 Cook（例如 L_Test 的材质硬引用它）。

再做一个反例：不修改完整制品，从 B 的一个**副本**中移开某个必需的 .ucas 分区，尝试启动和加载之前记录的目标资产；可能启动阶段就失败，也可能目标包读取失败，取决于缺失内容。记录第一条真实错误；恢复原始同组文件再复测。不要用损坏制品覆盖基线，不修改签名或密钥配置。

[下载实验记录模板](132-lab-record.md)。

| 测试 | A：Pak | B：IoStore | 如何验收 |
| --- | --- | --- | --- |
| 读 Version.txt | 预期 Version=2 | 预期 Version=2 | 业务日志和实际文本来源 |
| 传统 Pak List 找到地图 | 预期能观察传统 Cook 文件条目 | 不要求出现地图文件条目 | 对照各自实际制包清单 |
| IoStore 容器元数据 | 通常不生成此类包容器 | 预期存在配对容器 | 工具退出码、包描述或 Chunk 证据 |
| Async Load Asset / Open Level | 预期成功 | 预期成功 | 回调、实际对象、地图 BeginPlay |
| B 副本缺必需数据分区 | 不适用 | 预期失败，阶段待测 | 第一条错误、恢复后重试 |

上表是待验证预期，不是实测结果。本课未运行 UE5.8、Windows/Android/iOS 打包或工具命令。

## 五、转回你的移动端工程：Pak 挂载成功，地图却打不开（10分钟）

不要直接沿用昨天只看 PakOrder 的思路。5.8 官方 Zen Loader 文档说明，在相应机制下挂载 Pak 时也会挂载关联容器。因此“Pak 与 IoStore 完全没有关系”也不正确；实际是否发现配套容器、何时注册包元数据、如何报告失败，需要以本地分支及日志为准。FPakPlatformFile 的成功返回不是所有目标 Package 和依赖加载成功的证明。

| 现象 | 第一条应采集的证据 | 后续方向 |
| --- | --- | --- |
| Version.txt=2，但 L_Test 打不开 | Cook/Stage 中的 L_Test 包记录与容器读取、包查询日志 | 查地图是否被 Cook、包元数据是否可用、容器是否实际挂载 |
| 有 UTOC，没有同构建的 UCAS 或分区 | 归档清单与可信制品摘要 | 补齐配套产物，不调 PakOrder |
| 容器在手机文件夹里，但仍无法加载包 | 挂载/注册事件及对应 PackageId | 按目标分支确认启动扫描、挂载、命名和授权 |
| 纹理已加载，换完容器仍显示旧版 | 资源对象是否已经驻留；业务缓存和渲染持有者 | 不把新读路径与正在使用的对象混为一谈（第134课） |
| 只有第一次加载卡顿 | Asset Loading Insights、CPU 和 File I/O trace 的时间线 | 区分 I/O 等待、解压、对象序列化、GT 初始化、Shader/PSO |

在 Development 设备临时使用官方文档介绍的 -LogCmds="LogStreaming veryverbose" 记录加载日志，限制短时测试，避免大量 verbose 日志干扰性能。Android 通过 adb logcat 按进程观察；iOS 使用 Xcode 设备日志。通过 Insights 观察 Asset Loading、CPU、文件 I/O 对应轨迹（按目标平台实际可用的 trace channel 启用；先做小样验证）。分别记录 A/B 中从请求到回调的 wall-clock、GT 峰值和 AssetLoadTime 所见的包加载轨迹。重启进程并控制缓存条件，至少重复5次，记录中位数和范围。不要将进程冷启动等同于 OS 缓存一定为冷；不要将 File Activity 中较少可见事件直接当成较少物理读盘。

### 今天结课：你现在应该可以解释这五件事

1. Pak 已经具备索引和异步读取，为什么 Zen Loader 仍能降低部分 CPU 工作？
2. PackageId、FIoChunkId、安装 Chunk ID 分别对应什么？
3. 为什么传统 Pak List 看不到地图不一定是缺资源？
4. 为什么只更新 UTOC 或只更新 UCAS 不能构成可靠的发布流程？
5. 如果 Version.txt 已显示2，但地图仍旧，下一条要查的是文件、包元数据、容器数据，还是对象生命周期？依据是什么？

下一课，第133课《给手游设计一套能回退的热更新系统》。今天的关键结论是，**一个版本不是一个孤立的文件，而是一组应当完整、匹配、受信任且真正被运行时激活的制品**。下一次玩家下载中断时，我们要保证旧版本仍然能启动。

<details>
<summary>官方文档、API 与视频（2026-12-18 核对）</summary>

- [UE5.8 Zen Loader](https://dev.epicgames.com/documentation/unreal-engine/zen-loader-in-unreal-engine?application_version=5.8)：Stage 预处理、配套 Pak/IoStore 容器、Chunk 寻址、容器检查与限制。
- [UE5.8 Project Settings](https://dev.epicgames.com/documentation/unreal-engine/project-section-of-the-unreal-engine-project-settings?application_version=5.8)：Use Pak File / Use Io Store / Use Zen Store 的差别。
- [UE5.0 Release Notes](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5.0-release-notes?application_version=5.0)：Zen Loader 演进的历史说明（不是 5.8 实现细节）。
- [FPackageId 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FPackageId?application_version=5.8)、[FIoChunkId 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FIoChunkId?application_version=5.8)：两类标识的公开 API。
- [IPackageStoreBackend 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/IPackageStoreBackend)：包查询接口。
- [FIoDispatcher 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FIoDispatcher?application_version=5.8)、[FIoBatch 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FIoBatch?application_version=5.8)：Chunk 请求和批量提交。
- [FIoStoreReader 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FIoStoreReader?application_version=5.8)、[FIoStoreTocChunkInfo 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FIoStoreTocChunkInfo?application_version=5.8)：工具侧容器读取与 TOC 元数据。
- [Unreal Insights 5.8](https://dev.epicgames.com/documentation/unreal-engine/unreal-insights-in-unreal-engine?application_version=5.8)：资产加载与性能观测。
- [Epic 官方视频：Packaging Unreal Engine Projects](https://www.youtube.com/watch?v=tcCcoY03ZWA)（Unreal Engine 官方频道，2026-05-20）：用于回顾构建阶段。已核实标题、频道与简介，未完整观看；未找到可核实且高度相关的 5.8 IoStore/Zen Loader 源码专项视频。

已核对公开文档与 API；没有完整授权引擎源码，私有函数及调用链以本地断点确认。文中自绘图是概念示意，不是实测架构图或真实编辑器截图；所有引擎实验和性能数值均待实际测试。

</details>

---

**带走一个问题**　既然一次加载涉及一组制品，更新到一半断电怎么办？

[Pak 路线](PAK_SERIES.md) · [← 131](131-pak-list-audit.md) · [133 →](133-android-patch-rollback.md)
