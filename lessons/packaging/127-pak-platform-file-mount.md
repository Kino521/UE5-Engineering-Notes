# 第 127 课 · 游戏没重启，新下载的文件怎么就能读了？

[Pak 路线](PAK_SERIES.md) · [← 126](126-pak-format-index.md) · [128 →](128-mount-point-path-pak-order.md)

UE 5.8 · Pak 连载 3/10 · 含实验约 80 分钟

上次做好的包已经到了手机上。你用工具列出文件，看到了 Version.txt。游戏也没报下载错误，登录页却还在显示旧版本。

有人提议“等两秒再读一次”。先别急着加延迟。两秒之后，究竟哪一行代码会把新容器交给查找系统？

## 让打开文件的人自己去找，行不行？

当然行。每次 OpenRead 先遍历下载目录，见到新包就准备索引。这个方案有个隐藏的决定，**第一个打开文件的人要替所有人付发现补丁的成本**。如果它恰好在游戏线程上准备首屏，你就把一次目录检查和潜在的索引准备放到了玩家面前。

再想一步。下载到 99% 时，目录项已经存在。第 126 课里我们最后才写的那一段数据，此刻在哪里？

这下问题具体了。下载器知道何时写完，容器代码知道怎样理解索引，登录界面只知道它要读一个名字。让下载流程在候选文件准备好之后，明确请求文件系统接纳它。这个动作就是我们要研究的 Mount。

## 把一次挂载拆给两个线程看

假设下载完成回调已经在工作线程排队，游戏线程这时打开登录页。如果只记一条“下载 100%”，两条时间线在日志里会长得完全一样。解决办法是让读取依赖准备结果，并给同一轮操作分配一个编号。代价是要处理等待、失败和回调晚到。

![谁把下载好的包交给读者？](127-design.svg)

*实验分开记录落盘、加入候选和重新读取三个时刻。*

**纸上推演**　以下是教学记录或伪代码。

~~~text
request 42   文件关闭 → 提交挂载请求 → 等待结果
UI           首次读取 1                   ↓
request 42                         确认候选 → 重新读取 ?
~~~

### 启动扫描和运行时下载各从哪里进入挂载？

在 `Engine/Source` 目录用 ripgrep 查找，或在 IDE 中逐个搜索符号。先看定义，再查调用方。路径与重载以项目分支为准。

~~~bash
rg -n 'MountPak|MountAllPakFiles|GetMountedPakFilenames' Runtime/Core/Public/Misc Runtime/PakFile
~~~

在 `CoreDelegates.h` 查当前分支的 `MountPak` 签名，查找绑定位置，从实际回调进入 `FPakPlatformFile::Mount`。在准备索引前和挂载流程返回后分别观察，返回后再用 `GetMountedPakFilenames` 查完整容器路径。若是启动扫描已挂载，先追 `MountAllPakFiles`。别在持锁断点中再次调用可能取同一把锁的函数。

**断点记录**　给同一次请求留下挂载前后的两份候选列表。

**反例实验**　把独有文件 `Probe.txt` 和同名配置一起打进补丁。若独有文件可读、配置仍旧，说明新包至少有一条路径已接通。停止重试下载，把两个配置的实际路径和顺序交给下一课。

## 你会把断点放在哪里？

先看一个简化到只有三步的测试。假设路径正确，没有同名散文件，只有补丁包含目标。

```mermaid
sequenceDiagram
 participant T as 测试代码
 participant P as 活动 Pak 层
 participant F as 候选容器
 T->>P: 第一次打开目标文本
 P-->>T: 未命中
 T->>P: 提交挂载请求
 P->>F: 检查容器并准备查询信息
 F-->>P: 返回准备结果
 P-->>T: 返回挂载结果
 T->>P: 第二次打开同一路径
 P-->>T: 预期读到补丁内容
```

如果只允许停一次，我会先在第二次打开时检查 `FindFileInPakFiles` 可见的候选。列表里没有目标容器，就往挂载方向追。容器已经在列表里，就检查请求名与实际挂载根。一次观察能分出两条调查路线。

再回到 `FCoreDelegates::MountPak`。先搜绑定位置，再搜执行位置。看到 `IsBound()` 返回真，你能向测试承诺什么？只能承诺此刻有处理者。它尚未看你的文件。继续走到处理者，检查本次请求的返回值，最后重新打开文本。把这三个结果各记一行。

## 一次“全绿”的失败实验

假设你测出挂载前能读，挂载后也能读，内容相同。表面上没有一步失败。你能证明刚加的 Mount 有用吗？

<details>
<summary>这里最值得追的是第一条成功记录</summary>

把实验文件换成只在新包中出现的唯一名字，移出自动扫描目录，再冷启动。如果第一条仍能读，追查来源。也许测试散文件被一起打进了基础包。只有先弄清初始状态，才知道第二次成功意味着什么。

</details>

下方实验使用独有的 Probe.txt，故意把版本竞争拿掉。等你能稳定复现“之前没有、之后出现”，再把文件改回玩家真正关心的 Version.txt。

**麻烦来了。旧包里也有这个名字。** 两份索引现在都能查到它，谁该回答登录界面？

---

## 源码地图与上机实验

把第一次失败和第二次成功放进同一段日志。先用 20 分钟读故事，20 分钟跟源码，35 分钟实验，最后 5 分钟复述判断依据。

> 故事与数字用于教学推演，玩具容器只演示原理。下列实验沿用独立 UE 工程和各自的文件名，未在 UE 或 Android 真机上运行。图示表达职责与预期路径，项目分支的实际调用栈需本地核对。

### 这四个角色到底是什么关系？

| 类/结构 | 所在层 | 解决的问题 |
| --- | --- | --- |
| IPlatformFile | 接口 | 上层如何发起文件查询、打开、读取等操作 |
| FPlatformFileManager | 链管理 | 当前文件访问入口是谁，如何找到已经启用的包装层 |
| FPakPlatformFile | 文件系统包装层 | 管理挂载容器、选择候选来源、向底层传递适当的请求 |
| FPakFile | 单个容器 | 解释 Pak 元信息、索引和条目；对象生命周期与容器数据相关 |
| FPakEntry | 单个文件的元数据 | 逻辑文件在容器中如何定位和读取 |

```mermaid
flowchart TD
    App["FFileHelper / IFileManager / 其他文件读取者"]
    Top["FPlatformFileManager：活动顶层 IPlatformFile"]
    Wrap["可选的其他文件系统包装层"]
    Pak["FPakPlatformFile"]
    List["已挂载 Pak 列表"]
    A["FPakFile：基础容器"]
    B["FPakFile：补丁容器"]
    Inner["LowerLevel：后续包装层或物理文件系统"]
    OS["操作系统存储"]
    App --> Top --> Wrap --> Pak
    Pak --> List
    List --> A
    List --> B
    A --> Inner
    B --> Inner
    Pak -->|"不命中且策略允许等情形"| Inner
    Inner --> OS
```

这是一张职责图，并不表示任何时刻只有一个固定的调用链。Pak 容器实际读取用到的底层句柄可能已被缓存；某些包装层和查找分支也可能不存在。

注意这里有两套不同关系：IPlatformFile 包装链是“文件操作交给哪一层”；Pak 列表是“这一层有哪些容器供选择”。FPakPlatformFile 不是 FPakFile 的父类，也不应该为每个热更新包创建一个全局 FPakPlatformFile 并替换原链。

### 为什么需要 LowerLevel？

假设磁盘存在 Test.pak，想读取它内部的 Probe.txt。Pak 层必须能向下面的文件访问实现读取 Test.pak 自身，而不能让处理容器物理 I/O 的逻辑不断绕回自己。这也是文件包装层要保存底层接口的原因。具体代码可能复用既有 reader，不必每次从磁盘重新打开文件。

UE5.8 官方 FPlatformFileManager API 明确区分 FindPlatformFile（在现有活动链查找）与按名字的 GetPlatformFile（创建实例的接口）。在项目中优先确认现有 Pak 层，避免动态创建一个新的层替换全局状态，尤其是已经存在异步读请求时。

### Mount 到底发生了什么？

从架构上看，Mount 相当于把一个尚未加入的存储容器转换成可被文件系统查询的来源。

```mermaid
flowchart TD
    A["外部下载或启动发现 Pak"]
    B["应用侧：可信来源、长度、摘要或签名检查"]
    C["挂载请求：委托 / 引擎初始化"]
    D["FPakPlatformFile：Mount"]
    E["打开容器并解释 FPakInfo、索引及挂载参数"]
    F{"按当前格式、索引和安全策略是否可用"}
    G["拒绝、记录错误或等待所需密钥"]
    H["建立可查询的容器记录"]
    I["后续路径查找"]
    J["独立的文件读取与资源加载"]
    A --> B --> C --> D --> E --> F
    F -->|"否或条件未齐"| G
    F -->|"可用"| H --> I --> J
```

这是启用普通索引加载的教学模型。检查顺序、重复挂载、延迟挂载、索引加载选项和 IoStore 关联处理必须以本地版本实现为准。安全校验不能依靠这张图或单个返回值推断。

可以按五个阶段阅读源码：

1. 确认请求和容器位置：物理路径正确、当前运行时 Pak 层具备服务能力。
2. 建立或取得单容器表示：读取尾部信息、检查格式，依据当前选项加载索引。
3. 处理挂载路径与查找顺序：使用容器的挂载信息或显式参数，形成候选记录。
4. 向已挂载集合发布可用记录，管理引用及并发访问；条件未满足的容器可能不会出现在成功列表。
5. 后续文件查询才会使用这份已挂载信息，并按目标路径读取所需数据。

UE5.8 的官方 FPakPlatformFile 类文档列出了 PakFiles、PakListCritical、PendingEncryptedPakFiles。它们分别说明运行时需要管理容器集合、集合的同步以及缺少动态加密密钥的待处理容器。仅凭成员名称与公开描述不能确定某个具体锁的持有范围或某次 Mount 的原子性，需本地读实现。

有个常见误区：Mount 成功一定比下载成功多做了什么，但不保证所有数据块均已实际读取、所有资源依赖均齐全或者所有异步加载已完成。尤其使用签名、压缩或关联 IoStore 时，要结合实际读取和相关回调/状态核实。

### 启动挂载与运行时挂载

- 启动：引擎初始化时依据配置、平台和启动参数发现可使用的容器；FPakPlatformFile 提供 Initialize、FindAllPakFiles、MountAllPakFiles 等阅读入口。
- 运行时：补丁管理器在下载并完成项目安全校验后提出新增挂载请求；应该使用当前引擎提供的接口，在明确的生命周期阶段协调其他读取工作。
- 不要只因为编辑器里读取正常就推断真机行为相同。编辑器可能使用 loose files，且文件系统包装层、Cook 格式以及打包配置可能不同。

本课不背诵具体启动扫描目录、_P 后缀优先级或同优先级排序。它们由第128课逐一核对。

### UE5.8 的 Mount API：为什么首先查委托？

旧教程经常展示直接创建 FPakPlatformFile 或使用某个旧版 OnMountPak 委托。问题在于，引擎版本变化会让这些教学代码失效。

此次实际核对 UE5.8 的 API：

- FPakPlatformFile::Mount 有接受 FPakMountArgs 的重载，另有显式传入文件名、PakOrder、InPath、bLoadIndex、OutPakListEntry 的重载。
- FPakMountArgs 公开字段为 PakFilename、PakOrder、Path、bLoadIndex、MountOptions。
- 第一种 Mount 形式包含 FIoStatus* 输出，说明现代实现还可能涉及关联的 IoStore 状态。
- 官方 Mount 文档建议一般业务调用优先走 FCoreDelegates 中的挂载委托，而非直接调用底层 Mount。
- UE5.8 FCoreDelegates 的 MountPak 类型是 TDelegate<IPakFile *(const FString &, int32)>。它不是旧教程里那个随便假定为 bool 的接口。调用前检查 IsBound，调用后核对返回结果，并进一步验证实际可见性。

| 参数语义 | 需要区分的东西 |
| --- | --- |
| PakFilename | 容器在文件系统中的位置 |
| PakOrder | 容器的查找顺序参数，不是版本号，也不是自动解决全部冲突的魔法 |
| Path | Pak 内部路径挂入的目标位置参数；本课不推导覆盖具体规则 |
| bLoadIndex | 索引加载选项；不把关闭索引加载当作默认优化方案 |
| MountOptions | 额外挂载选项，按对应版本源码确认 |
| OutIoMountStatus | 关联挂载状态的输出之一，不是 UObject 加载结果 |

如果委托没绑定，不应直接认为“那就强制装一个新 Pak 层”。先检查是不是正确的构建配置、当前阶段是否已初始化、运行时链上是否存在 Pak 层，以及本地版本的绑定逻辑。

公开的 FChunkDownloader API 还给出了一个实际架构参照：DownloadChunk 与 MountChunk 是独立的生命周期操作，MountChunk 提供异步处理后的回调。这正说明下载完成、挂载完成、内容可用应被分别建模。第133课才展开 Android 热更新状态机。

### Mount 之后，读取一个普通文件是什么流程？

例如业务代码读取 FPaths::ProjectContentDir() 下的一份 Probe.txt。可通过 FFileHelper 进入 UE 文件访问接口（注意它也有显式传入 IPlatformFile 等重载；实际调用路径要核对）。

```mermaid
flowchart TD
    A["FFileHelper：读取 Probe.txt"]
    B["活动文件系统：OpenRead"]
    C["FPakPlatformFile：按当前策略寻找来源"]
    D["FindFileInPakFiles：查询候选容器"]
    E["FPakFile：按路径/索引定位 FPakEntry"]
    F["对应 Pak reader：读目标字节，必要时处理压缩/加密"]
    G["返回逻辑文件的内容"]
    H["允许时走其他路径；否则返回未找到或失败"]
    A --> B --> C --> D
    D -->|"命中适用条目"| E --> F --> G
    D -->|"未命中等情形"| H
```

实际查询可能先检查 loose file，也可能存在删除条目和文件名安全限制。API 文档列出 bLookLooseFirst 和 IsNonPakFilenameAllowed 相关说明。不要把“Pak 查找失败必定读磁盘”或者“外部文件必定覆盖 Pak”当成引擎保证。精确优先级、删除记录和路径映射集中在下一课。

Mount 不会让操作系统 fopen 理解容器内部路径。业务如果绕过 UE 的容器感知文件接口，仍有可能找不到那个内部文件。

### 源码研读与 Android 排错

先打开对应 UE5.8 本地引擎源码（若使用自定义分支，比较版本修改）。

| 源码位置（相对 Engine） | 搜索词 | 阅读目标 |
| --- | --- | --- |
| Source/Runtime/Core/Public/HAL/PlatformFileManager.h | FindPlatformFile、GetPlatformFile | 已有活动链与创建实例的区别 |
| Source/Runtime/Core/Public/Misc/CoreDelegates.h | MountPak、MountPaksEx | 委托签名，搜索绑定点 |
| Source/Runtime/PakFile/Public/IPlatformFilePak.h | FPakPlatformFile、FPakFile、FPakMountArgs、PakFiles | 包装层和单容器数据的职责 |
| Source/Runtime/PakFile/Private/IPlatformFilePak.cpp | Mount、FindFileInPakFiles、Initialize、MountAllPakFiles | 先确认源码实现，再追委托、发布与查询链 |
| Source/Runtime/PakFile/Private/PakFile.cpp | LoadIndexInternal、Find | 承接126课的索引加载与定位 |
| Plugins/Runtime/ChunkDownloader/Source/Private/ChunkDownloader.cpp | DownloadChunk、MountChunk、FPakMountWork | 公开插件业务与挂载边界；具体定义以本地搜索为准 |

Mount 和 FindFileInPakFiles 的实现文件由官方 API 明确标注；其余如具体初始化绑定点、锁、释放及分支顺序需要本地确认。建议在 Rider 给委托调用、FPakPlatformFile::Mount、FindFileInPakFiles 各打一次断点，然后画自己版本的调用关系，记录物理容器路径和查询路径，不记录真实业务私密信息。

### 一次下载成功但加载失败的排错决策表

公开工程参照：Epic 官方 Inside Unreal 的 ChunkDownloader 示例使用独立的下载、运行时挂载和调试过程；UE5.8 FChunkDownloader API 也公开区分下载和挂载。以下为基于该设计的自拟 Android 故障模型，不声称来自某真实项目的日志。

| 症状 | 优先调查 | 不应该做 |
| --- | --- | --- |
| 容器路径不存在或无法访问 | 下载落盘位置、应用沙盒、文件权限、写入是否完成 | 盲目修改 MountPoint |
| 容器存在但委托未绑定 | 活动文件链、初始化阶段、打包选项 | 直接 new 并全局替换 Pak 层 |
| Mount 失败或未进入成功列表 | 格式兼容性、索引、密钥、签名、关联 IoStore 状态及日志 | 自动允许任意未校验容器 |
| Mount 成功但目标文件未命中 | 规范化路径、MountPoint、索引、读取优先级 | 一律加大 PakOrder |
| 目标文件命中但读取失败 | 具体文件块、reader、压缩/解密、I/O 错误 | 认为索引能查到就一定数据完整 |
| 普通文件读取成功但资产加载失败 | Package 名称、Cook 兼容、依赖、Asset Registry/Package Store、对象已有缓存 | 认为 Mount 自动更新所有 UObject |
| 挂载时卡顿 | 分阶段测量校验、Mount、探测、Package 加载；采集 Unreal Insights | 用下载总耗时解释所有卡顿 |

Mount 可能涉及索引读入、验证、锁和内存分配，特别在低速存储设备上值得测量。建议将下载校验耗时、挂载耗时和首读耗时分开记录，在受控加载阶段执行而非随意从每帧 Tick 发起。线程可用性和回调所属线程按具体 API 合约验证，不能因为某插件支持异步挂载，就断言所有底层调用均可任意跨线程调用。

### IoStore 的边界

使用 IoStore 时，Package 数据可能位于 .utoc/.ucas，通过 IoDispatcher 和 Package Store 管理。UE5.8 的 Pak 层也具有相关后端与 Mount 的 OutIoMountStatus，因此“挂载了 .pak”与“全部关联容器、Package Store 与新资产都已可用”不能画等号。以相同构建配置生成的容器组、真实挂载状态和可用 Package 为证据。对于传统普通文件，本课实验仍然成立于相应配置；第132课专门讲 IoStore，第134课讲 Unmount 与仍存活引用。

```mermaid
sequenceDiagram
    participant A as 下载完成回调
    participant B as 挂载处理层
    participant C as 目标容器
    A->>B: 请求挂载
    B->>C: 准备与检查索引
    C-->>B: 准备结果
    B-->>A: 返回本次挂载结果
```

准备完成后再发起独立的文本读取。把这两个返回值分别记下。

<details>
<summary>上机实操 · 完整步骤、命令和代码</summary>

测试对象为未被启动扫描的 Lesson127.pak 与其中独有的 Probe.txt。

| 轮次 | 操作 |
| --- | --- |
| A | 挂载前从活动接口查询并尝试打开，记录初始候选 |
| B | 只增加一次显式挂载，用完全相同的路径重新打开并读正文 |

**如何判读**　预期从未命中变成读到 Version=127。若 A 已成功，检查同名散文件和自动挂载。若 B 仍失败，分开记录委托是否绑定、挂载结果、实际根和查询名。

### 最小可复现实验：挂载前后读取同一份文本

只改变一个变量：是否挂载测试容器。先不碰 UObject、资产依赖、压缩、加密等其他因素，也不修改商业工程规则。下面使用新建的实验项目 PakLab127 和用户自己生成的文本，非生产热更代码。

### A. 创建测试 Pak

复用第126课的 UnrealPak 操作。在 Windows PowerShell 使用对应引擎版本的 UnrealPak，实际工具路径自行调整：

```powershell
$lab = Join-Path $env:TEMP 'PakLab127'
New-Item -ItemType Directory -Force $lab | Out-Null
Set-Content "$lab\Probe.txt" 'Version=127' -Encoding ascii
('"{0}\Probe.txt" "../../../PakLab127/Content/PakLab127/Probe.txt"' -f $lab) |
    Set-Content "$lab\response.txt" -Encoding ascii
$tool = 'D:\UE_5.8\Engine\Binaries\Win64\UnrealPak.exe'
& $tool "$lab\Lesson127.pak" "-Create=$lab\response.txt"
if ($LASTEXITCODE -ne 0) { throw 'Create failed' }
& $tool "$lab\Lesson127.pak" -List
if ($LASTEXITCODE -ne 0) { throw 'List failed' }
& $tool "$lab\Lesson127.pak" -Test
if ($LASTEXITCODE -ne 0) { throw 'Test failed' }
```

命令行和 response 语法沿用前课，未在当前环境运行。请依实际 UnrealPak 帮助确认。检查 List 给出的 MountPoint、内部相对路径；最终查询路径应按实际项目和容器映射匹配。若项目不同名，请同时调整 response 及本地路径。在独立授权测试项目启用 Pak 打包并关闭 IoStore，使用 Development 包，按该项目的签名/加密安全策略生成兼容的实验容器。不要为了测试降低正式项目校验要求。

将 Lesson127.pak 放进应用可读的外部测试目录（如该实验项目 Saved/PakLab127；先确认不属于启动自动扫描目录）。不要把源 Probe.txt 复制进项目 Content，保证挂载前没有同名 loose file 或其他容器条目。Android 端目录可通过应用运行时取得的实际可访问路径决定，不套用固定厂商路径。

### B. 验证已有 Pak 层、委托及真实读取

在实验模块 Build.cs 的 PrivateDependencyModuleNames 中添加 PakFile（保留原有 Core、CoreUObject、Engine 等依赖），在 Development 包启动后的受控阶段，例如测试 Actor BeginPlay，调用下面的函数一次。只传入刚才确认的物理 Pak 文件地址。示例仅使用公开 API，不保留委托返回的裸指针，不替换活动文件链。未编译、未运行。

```cpp
#include "CoreMinimal.h"
#include "HAL/PlatformFileManager.h"
#include "IPlatformFilePak.h"
#include "Misc/CoreDelegates.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

void RunPakLab127(const FString& PakPath)
{
    auto& Manager = FPlatformFileManager::Get();
    IPlatformFile* Layer = Manager.FindPlatformFile(
        FPakPlatformFile::GetTypeName());
    if (!Layer || !FCoreDelegates::MountPak.IsBound())
    {
        UE_LOG(LogTemp, Warning, TEXT("Pak layer/delegate is unavailable"));
        return;
    }
    auto* PakLayer = static_cast<FPakPlatformFile*>(Layer);
    const FString Probe = FPaths::ProjectContentDir() /
        TEXT("PakLab127/Probe.txt");

    FString Before;
    const bool bBefore = FFileHelper::LoadFileToString(Before, *Probe);
    if (bBefore)
    {
        UE_LOG(LogTemp, Warning, TEXT("Probe already visible; reset test"));
        return;
    }

    // 实验用单容器，PakOrder 仅作初始参数；不要直接用于生产补丁规则。
    const bool bMounted =
        FCoreDelegates::MountPak.Execute(PakPath, 0) != nullptr;
    TArray<FString> Mounted;
    PakLayer->GetMountedPakFilenames(Mounted);

    FString After;
    const bool bAfter = FFileHelper::LoadFileToString(After, *Probe);
    FPakEntry Entry;
    const bool bFoundInPak =
        PakLayer->FindFileInPakFiles(*Probe, nullptr, &Entry);

    UE_LOG(LogTemp, Display,
        TEXT("Mount=%d Read=%d PakHit=%d Value=%s"),
        bMounted, bAfter, bFoundInPak, *After.TrimStartAndEnd());
    for (const FString& Name : Mounted)
    {
        UE_LOG(LogTemp, Display, TEXT("Mounted: %s"), *Name);
    }
}
```

在 Android 或 Windows 上，实际路径标准化可能不同。若读取失败但容器在列表中，先打印 Probe 的实际字符串，对照 UnrealPak 列表的挂载目录及路径，不要随意调整生产优先级。FindFileInPakFiles 的可选容器输出还能帮助追踪命中来源，本实验只验证 Pak 命中。

预期结果（示意，未实测）：

| 观察点 | 预期 |
| --- | --- |
| 挂载前读取 | false |
| 委托返回结果 | 非空，转为 true |
| 挂载列表 | 能确认 Lesson127.pak 对应容器 |
| PakHit | true |
| 挂载后读取 | true，文本为 Version=127 |

复做失败组：使用不存在的容器路径，或在重启后的独立运行中故意查询不存在的 Probe 路径。记录缺失容器与目标文件缺失的差别。不要把破坏性文件操作、挂载未授权内容或反复卸载作为本课实验。

</details>

<details>
<summary>展开 Epic 官方资料与版本说明</summary>

以下 API/官方页面已打开核验标题、标注版本和相关内容，未复制受限引擎源码。

- [FPakPlatformFile — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile?application_version=5.8)：包装层、LowerLevel、容器列表、同步成员、隐藏在其他路径后的查找入口；独立 Initialize 页面未能读取，使用类索引。
- [FPakPlatformFile::Mount — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/Mount?application_version=5.8)：重载、委托建议、关联 IoStore 状态及实现文件。
- [FPakMountArgs — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakMountArgs?application_version=5.8)：挂载参数。
- [FCoreDelegates — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FCoreDelegates?application_version=5.8)：MountPak 与 MountPaksEx 的签名。
- [FPlatformFileManager — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FPlatformFileManager?application_version=5.8)：活动文件链和查找接口。
- [FPakFile — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile?application_version=5.8)：单容器与引用计数关系。
- [MountAllPakFiles — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/MountAllPakFiles?application_version=5.8)：启动发现后的批量挂载入口。
- [GetMountedPakFilenames — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/GetMountedPakFilenames?application_version=5.8)：成功挂载集合的观察接口。
- [FindFileInPakFiles — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/FindFileInPakFiles?application_version=5.8)：路径命中、Entry 输出及源码路径。
- [FFileHelper::LoadFileToString — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FFileHelper/LoadFileToString?application_version=5.8)：普通文件对照实验入口。
- [FChunkDownloader — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ChunkDownloader/FChunkDownloader?application_version=5.8)：下载、异步挂载及回调设计。
- [Inside Unreal 官方活动说明与视频归档](https://forums.unrealengine.com/t/inside-unreal-chunkdownloader-explained/157988)：活动时间、讲师及官方案例说明，已读取。

### 官方视频

[ChunkDownloader Explained | Inside Unreal](https://www.youtube.com/watch?v=h3A8qVb2VFk) — Unreal Engine 官方频道，2021-02-18 发布；Michael Prinke 与 Victor Brodin 参与。早于 UE5 正式发布，属于 UE4 时代资料；精确引擎小版本未核实，不当作 UE5.8 接口教程。

公开视频元数据的章节提供了 16:15 Cooking and Chunking Process、50:59 Implementing Code for ChunkDownloader、1:23:40 Runtime ChunkDownloader、1:27:50 Live Debugging 等定位点，建议重点看运行时流程和调试。已读取官方活动公告且核对官方频道标题与章节；YouTube 直接页面访问失败，未完整观看，不能声称核实视频中的逐行实现。未找到专讲 UE5.8 Mount 私有函数体的高度相关官方视频，采用此官方案例与当前 API 互补。

</details>

---

**带走一个问题**　同一个查询有两个可能的答案，怎么选？

[配套 Python 练习](pak_walk.py) · [Pak 路线](PAK_SERIES.md) · [← 126](126-pak-format-index.md) · [128 →](128-mount-point-path-pak-order.md)
