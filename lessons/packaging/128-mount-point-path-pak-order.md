# 第 128 课 · 两个 Version.txt，谁说了算？

[Pak 路线](PAK_SERIES.md) · [← 127](127-pak-platform-file-mount.md) · [129 →](129-pak-file-read-compression.md)

UE 5.8 · Pak 连载 4/10 · 含实验约 80 分钟

今天你拿到两条消息。打包同事说新版里写的是 Version=2。测试同事把手机递过来，登录界面清清楚楚显示着 1。

你打开日志，两个 Pak 都挂载成功。有人说“把补丁优先级再加个零”。先别改。请你当一次文件系统，亲手选一遍。

## 第一轮，你选谁？

登录界面查的是 `Content/UI/Version.txt`。为了看清目录，下面省略两边相同的项目前缀。教学数字越大表示有效读取优先级越高。

| 容器 | 实际挂载根 | 条目相对名 | 有效优先级 | 正文 |
| --- | --- | --- | ---: | --- |
| Base | Content/ | UI/Version.txt | 10 | Version=1 |
| Update | Content/UI/ | UI/Version.txt | 100 | Version=2 |

<details>
<summary>选好了再看结果</summary>

胜出的是 Base。把 Update 的两段拼起来，得到 `Content/UI/UI/Version.txt`。多出来的 UI 让它落到了另一个地址。优先级加到一百万，仍然回答不了原来的请求。

</details>

## 第二轮，修好路径以后，屏幕上还是 1

这次把 Update 的相对名改成 Version.txt。重新打开同一路径，读到的正文是 Version=2。你把手机转回来，屏幕上还是 1。

先猜下面这三行分别会留下什么值。这里用伪代码省略你的工程接口。

```cpp
LabelText = ReadVersion();     // 登录页创建时保存字符串
ActivatePatch();               // 新容器现在可以参与查找
Log(ReadVersion());            // 再打开一次，打印 2
```

谁负责给 LabelText 第二次赋值？

现在你知道为什么每次碰到“补丁没有生效”，我都想让你先打印一次**重新打开后的正文**。短短一行，就能决定接下来该跟文件系统，还是跟界面更新。

```mermaid
flowchart TD
 A["同一路径重新打开"] --> B{"实际读到什么？"}
 B -->|旧值| C["记录命中来源、完整路径、有效读取顺序"]
 B -->|新值| D["追踪保存旧值的对象与下一次赋值"]
 B -->|失败| E["查候选列表、路径和删除记录"]
```

## 为什么优先级很高也可能找不到

给每个包画一本自己的目录。调用者拿的是全地址，包内索引用的是相对名。让每个候选包按自己的根做换算，可以让整个目录随挂载根迁移。代价是调试时必须同时拿到根和条目名。只截取文件名末尾会把两个目录的结果混在一起。

![同一个请求，两个完全不同的相对名](128-design.svg)

*若条目名仍是 UI/Version.txt，就多了一层 UI。*

**纸上推演**　以下是教学记录或伪代码。

~~~text
Q = Content/UI/Version.txt
Base    根 Content/     → 查 UI/Version.txt → 命中
Update  根 Content/UI/  → 查 Version.txt    → 原始错误布局未命中
~~~

### 哪个条件让当前候选退出，哪个条件让整次搜索结束？

在 `Engine/Source` 目录用 ripgrep 查找，或在 IDE 中逐个搜索符号。先看定义，再查调用方。路径与重载以项目分支为准。

~~~bash
rg -n 'FindFileInPakFiles|GetRelativePathFromMountInline|EFindResult' Runtime/PakFile
~~~

进入 `FindFileInPakFiles`，用同一个 Q 记录每轮候选的实际 ReadOrder。进 `FPakFile::Find`，在相对路径换算后抄下查询键。回到调用者观察找到、未找到、删除记录分别如何影响后续迭代。上面按包列出推演结果，实际循环可能在命中后提前结束。

**断点记录**　逐包记下查询键、有效顺序与命中结果。

**反例实验**　只改 Update 的条目名，保持顺序不变。修好后再只改有效顺序。第一轮验证能否参加竞争，第二轮验证参加后谁先被选中。若正文已变而控件没变，在 UI 设置文本的位置下断点。

## 到源码里验证自己的选择

在 `FPakPlatformFile::FindFileInPakFiles` 的候选查询处，选中你自己的请求。每看一轮，只写下容器、实际根、送进 Find 的名字和结果。把调用方给的 PakOrder 单独记在旁边，再检查运行时的 ReadOrder。自动扫描、文件名规则和手动挂载参数需要分开看。

这里还有个值得你停一下的分支。假设新补丁的任务是删掉一份旧配置。制包时只把它从新包里去掉，旧包还在。查找程序遇到“没有”，继续往下找，会发生什么？

旧配置又回来了。于是系统需要区分“我没有提供它”和“这个版本明确要求删除它”。找到 `FoundDeleted` 附近的处理，观察哪些候选还可以继续查。具体停止条件留给对应版本的实现来回答。

下方实验先让两个包的完整路径一致，只交换有效顺序。然后恢复原顺序，单独制造一次错根。不要一轮同时改两处，否则复现成功也很难说清是哪处起了作用。

**终于，手机显示 2 了。** 可测试同事又补了一句，“现在第一次进地图会顿一下。我们明明把包压得更小了啊？”

---

## 源码地图与上机实验

让两个包轮流胜出。先用 20 分钟读故事，20 分钟跟源码，35 分钟实验，最后 5 分钟复述判断依据。

> 故事与数字用于教学推演，玩具容器只演示原理。下列实验沿用独立 UE 工程和各自的文件名，未在 UE 或 Android 真机上运行。图示表达职责与预期路径，项目分支的实际调用栈需本地核对。

### 五种地址不要混在一起

以一个虚构的 PakLab128 工程的一张 Cook 后材质资产及普通文本为例。以下路径是 Windows 打包布局示意，不是固定 Android 目录。

| 地址 | 示例 | 所属系统 |
| --- | --- | --- |
| 容器所在位置 | 应用可访问目录/Updates/Update128.pak | 操作系统、底层 PlatformFile |
| Pak 的逻辑挂载根 | ../../../PakLab128/Content/ | FPakFile |
| Entry 的相对路径 | PakLab128/Version.txt 或 Art/M_Probe.uasset | 单个 Pak 的索引 |
| Package 名称 | /Game/Art/M_Probe | CoreUObject 的 Package 路径体系 |
| Object 路径 | /Game/Art/M_Probe.M_Probe | UObject 对象寻址 |

其中真正的业务文件请求，可能是 FPaths::ProjectContentDir() 拼接 PakLab128/Version.txt，也可能来自 Package 加载器中的文件寻址。前者是普通文件，不是 Package；不要用 LoadObject 读取 txt。

### 1. Pak 级 MountPoint

可以先将其想象成容器内部相对路径对外暴露的目录根：

```text
Pak 物理文件：Update128.pak
MountPoint（示意）：../../../PakLab128/Content/
Entry 相对路径：PakLab128/Version.txt
逻辑文件：../../../PakLab128/Content/PakLab128/Version.txt
```

文件查询时，引擎依据请求路径与容器挂载根的关系得到索引所需的相对路径。真实 MountPoint 可能是打包时推导的更深公共目录，不能假定所有 Pak 都使用 Content 作为根。比如 MountPoint 若已包含 PakLab128/ 子目录，Entry 只需 Version.txt；两者组合仍指向同一逻辑文件。要看工具列表和运行时实际值。

UE5.8 官方 FPakFile 文档公开 GetMountPoint、SetMountPoint、GetRelativePathFromMountInline 和 FindLocationFromIndex。GetRelativePathFromMountInline 会判定 Child 是否属于 MountPoint，并在匹配时转换为相对路径；对于恰好等于根的路径另有目录根语义。它是理解路径边界的好入口，不应用自己写的简单字符串 Replace 替代。

### 2. Package 级 MountPoint

另一个名叫 MountPoint 的体系位于 CoreUObject：FPackageName::RegisterMountPoint。

其作用是将一个长 Package 根，例如 /Game/ 或 /PluginName/，关联到内容目录路径。在标准项目中 /Game/ 通常已注册，无须每挂一个补丁就重新注册。主动改变既有映射可能影响整个 Package 命名空间。5.8 官方文档还明确新注册/更新的映射会进入该体系的覆盖链前端；这不是 Pak 的 ReadOrder。

```mermaid
flowchart TD
    A["Object Path：/Game/Art/M_Probe.M_Probe"]
    B["Long Package Name：/Game/Art/M_Probe"]
    C["Package 根映射：FPackageName 等"]
    D["传统 Package 文件路径：项目 Content/Art/M_Probe.uasset"]
    E["活动 PlatformFile / Pak 层"]
    F["按容器 MountPoint 转换相对路径"]
    G["选择候选 Pak，索引定位 Entry"]
    H["底层读取；再由 Package/对象加载层处理数据"]
    A --> B --> C --> D --> E --> F --> G --> H
```

这张图仅表达传统 Pak 文件寻址的概念关系，不是所有 UObject 加载路径的严格函数调用栈。启用 IoStore 时，Package 的查找和数据流还涉及 PackageStore、IoDispatcher 等系统，第132课会展开。

尤其注意：不能因为编辑器中资产显示为 /Game/Art/M_Probe，就把字符串 /Game/ 当作 Pak Mount 的显式 InPath。在多数标准传统 Pak 场景下，应先保留容器原始映射，核对真实运行时查询路径，而不是凭路径看起来类似就替换挂载根。

### 从一条查询路径推导覆盖机制

假设三个容器均已挂载，目标普通文件实际为 ../../../PakLab128/Content/PakLab128/Version.txt。以下 ReadOrder 仅为教学数字，不是默认级别。

| 容器 | 实际逻辑路径 | 假设有效 ReadOrder | 内容 |
| --- | --- | --- | --- |
| Base128.pak | .../Content/PakLab128/Version.txt | 10 | Version=1 |
| Update128.pak | .../Content/PakLab128/Version.txt | 20 | Version=2 |
| Other128.pak | .../Content/Other128/Version.txt | 90 | Version=9 |

即使 Other128 的数值最高，也无法覆盖不属于它命名空间的目标文件。覆盖的前提是匹配同一个逻辑文件请求。这里用高有效优先级优先的通常补丁模型解释，实际决策还依赖版本和配置、删除记录及其他来源。

```mermaid
flowchart TD
    Q["请求目标普通文件"]
    N["规范化到运行时文件路径表示"]
    L["按引擎实际查找规则组织候选容器"]
    R{"对应容器的 MountPoint 和索引匹配吗？"}
    NEXT["继续检查合适的候选"]
    STATE{"单容器 Find 结果"}
    READ["选择可用来源并尝试读取"]
    DEL["进入删除记录相关处理"]
    MISS["未命中：依当前策略决定其他来源或失败"]
    Q --> N --> L --> R
    R -->|"不匹配"| NEXT
    R -->|"可查询"| STATE
    STATE -->|"NotFound"| NEXT
    STATE -->|"Found"| READ
    STATE -->|"FoundDeleted"| DEL
    NEXT -->|"还有候选"| R
    NEXT -->|"没有候选"| MISS
```

概念示意：实际查找可以使用列表快照、路径哈希、目录索引等，还可能先检查 loose files；图不表示每次一定线性扫描或严格按此执行。FindFileInPakFiles 公开了查询指定 Pak 集合或整个已挂载集合的重载，且能输出命中的 FPakFile 与 FPakEntry。我们就可以用它定位是哪一个容器提供了候选条目。实际读取结果还需要通过文件读取接口验证。

### 路径标准化要解决什么？

不同调用方可能传入绝对路径、相对路径、不同分隔符或带父目录段的路径。目录还可能有尾部斜杠。对于同一个文件，路径表示应能够按照当前引擎约定形成一致的查找键。

但路径标准化绝不是简单地把全部字符转小写或删掉所有目录分隔符，也不能假定 Windows 的路径大小写和 Android 完全一样。让 UnrealPak 的 response 文件、运行时路径拼接和 Pak 查找采用一致的目标约定；断点中观察进入 Find 的实际 FString，以及最终转换的相对路径。如果路径出自外部清单，先验证其目标目录和允许的内容范围，不把不可信路径直接用作挂载覆盖规则。

第126课还讲过路径哈希索引与目录裁剪。因此工具列出的文件名数量和实际路径可命中情况不必始终一致；应对目标路径做直接查询，而非单靠枚举结果下结论。

### PakOrder、ReadOrder、文件名及扫描目录

### 1. 请求的顺序与实际顺序

UE5.8 公开 API 核对到：

- FPakMountArgs 的 PakOrder 为 uint32，含义是搜索顺序。
- FCoreDelegates::MountPak 的签名接收 FString 与 int32，返回 IPakFile*，底层 Mount 另有不同签名。不要把负数当成无条件安全的优先级或任意强制转换。
- FPakPlatformFile::FPakListEntry 包含 TRefCountPtr<FPakFile> PakFile 与 uint32 ReadOrder，说明挂载列表明确存储读取顺序数据。
- FPakPlatformFile 的 GetPakOrderFromPakFilePath 公开描述提及主游戏 Pak、游戏内容、引擎内容、Saved 目录这些默认顺序类别，并解释启动时配置系统尚未就绪的历史约束。
- GetPakFolders 是核对引擎候选扫描目录的入口。

这说明排序与查找不是由 UObject 自己决定的。同时，Mount 传入 PakOrder 不应直接等同于最终有效 ReadOrder。命名、挂载来源、版本逻辑和分支定制都应核对。应在本地 Mount 的记录发布位置观察传入值和实际记录值。

### 2. _P.pak 为什么常见？

Epic 的平台无关补丁指南描述将基础和补丁 Pak 同时挂载、优先查询补丁内容，并在安装步骤说明 _p.pak 文件名后缀用于识别补丁优先级。此次能读取的指南标注 UE5.9；5.8 版链接无法读取。因此只使用它解释命名约定与设计目的，5.8 的匹配方式、大小写处理、后缀数字解析、实际加权公式要读本地实现确认。

不要将网络旧代码中的 4/3/2/1 或加100等数字背成 UE5.8 的不变契约。本课不声称这些常见历史数值是当前分支实测值。尤其不要把补丁文件名排序、文件修改时间、挂载先后，直接当作引擎最终读取优先级。

用 Rider 搜索这些词：GetPakOrderFromPakFilePath、_P.pak、ReadOrder、PakFiles、Sort/StableSort、FPakListEntry 的比较运算。如果默认自动发现走其他入口，从 MountAllPakFiles 逐步跟进去，观察实际调用。

### 3. 同优先级怎么办？

公开 API 没有给出所有同级决胜细节；本次没有对应的私有实现权限，也没有实机测试。因此不能宣称“后挂载必胜”或“文件名大的必胜”。不同代码版本和分支还可能拥有不同的排序约束。

生产补丁系统最好在发布清单中避免有冲突路径且有效优先级相同的容器，明确基础版本、补丁版本、依赖关系、启用顺序；并对最终读取结果做验收。相同优先级只应用于无冲突资源或已明确定义行为的场景。

### 4. Loose file 不是另一个 Pak

FPakPlatformFile 还具有 bLookLooseFirst 及非 Pak 文件访问策略。官方说明该标志在相关配置下可使允许的 loose/non-UFS 文件先于 Pak 查询，并受 IsNonPakFilenameAllowed 约束。不能假设该行为适用于所有文件、所有构建或所有平台，也不能认为设置最高 PakOrder 就能覆盖任意外部文件。

如果业务需要应用自己的“包内默认值 → 外部授权配置覆盖”规则，应明确两个数据来源、路径优先顺序及权限校验，不依赖未经验证的默认文件系统回退，更不应为此改变正式包的安全策略。

### 删除记录与对象生命周期

如果旧文件不再需要，而新补丁中没有它，应该怎样理解？

- NotFound：在本容器没有命中目标条目，可按策略继续查找其他来源。
- Found：命中一个文件条目。
- FoundDeleted：命中删除记录；不能把它当作普通空文件，也不能简单等价为 NotFound。

UE5.8 的 FPakFile::EFindResult 明确提供这三个枚举值。GetPakEntry 的文档也说明了删除记录表示。删除记录相当于增量覆盖体系中的显式删除意图；跨 Pak 优先级、同级删除记录处理、其他来源回退等必须在实际 FindFileInPakFiles 中核查，不能笼统宣称任一删除记录会遮蔽所有物理文件。

更重要的边界：若某张贴图已经以 UObject 存在于内存中，安装更高优先级 Pak 并不会自动改写原对象、原有引用、组件状态或 GPU 资源。Asset Registry 更新也不是已经存活对象的强制热替换协议。新文件查询的来源改变、Package 被重新读取、对象的新版本真正被业务使用，需要分别验证。安全卸载和资源释放将在134课展开。

### 源码研读和实际工程排障

源码路径相对 Engine/Source：

| 文件 | 查找入口 | 任务 |
| --- | --- | --- |
| Runtime/PakFile/Public/IPlatformFilePak.h | FPakMountArgs、FPakListEntry、FPakFile、EFindResult | 看命名空间、顺序与三态返回值 |
| Runtime/PakFile/Private/IPlatformFilePak.cpp | Mount、GetPakOrderFromPakFilePath、FindFileInPakFiles、GetPakFolders | 观察输入 Order、有效 ReadOrder、排序和覆盖分支 |
| Runtime/PakFile/Private/PakFile.cpp | Find、GetRelativePathFromMountInline、FindLocationFromIndex | 观察逻辑路径如何变成索引键；实际定义位置以 IDE 查找为准 |
| Runtime/CoreUObject/Public/Misc/PackageName.h 与 Private/Misc/PackageName.cpp | RegisterMountPoint、TryConvertLongPackageNameToFilename | 验证另一套 Package 根映射 |
| Runtime/Core/Public/Misc/CoreDelegates.h | MountPak | 核对委托返回类型与绑定链 |

其中 Mount 与 FindFileInPakFiles 的实现路径由官方 API 明确列出，Package 的 RegisterMountPoint 实现路径同样已核实。其它函数实现位置和内部处理分支应在本地版本搜索确定。建议从 GetPakOrderFromPakFilePath、Mount、FindFileInPakFiles 三处断点开始；若 Find 未命中再进入单容器 Find 检查相对路径和三个返回状态。不要使用受限引擎代码贴文作为 UE5.8 权威证据。

### 公开工程案例：Mount 成功却不刷新已加载贴图

Epic Developer Community 论坛 2025-05-14 的一则[开发者报告](https://forums.unrealengine.com/t/how-to-override-and-refresh-loaded-asset-at-runtime-by-mounting-pak-file-manually/2509134)描述 UE4.27.2 的运行时补丁问题：挂载请求成功且设置较高优先级，贴图仍为旧版本；随后开发者报告纠正挂载参数后，新蓝图加载问题得到解决，而已加载资产刷新问题仍需处理。社区回复指出在内存的 Package 与之后发生的文件读取不能混为一谈。此为公开用户报告，不是 Epic 在 UE5.8 上的复现证明；不采用其旧接口或替换全局文件链的示例。

对应本课的 Android 排错原则：

| 观察 | 优先检查 | 不要直接 |
| --- | --- | --- |
| 补丁未出现在挂载列表 | 路径、校验、初始化和挂载结果 | 调大优先级 |
| 补丁挂载但 Find 命中基础容器 | MountPoint、Entry、有效 ReadOrder、删除记录 | 硬改 _P 命名或假定后挂载胜 |
| Pak 查询命中新包，实读却不是新文本 | loose 策略、活动包装链、读错误及诊断时序 | 断定 Asset Registry 出错 |
| 普通文件新版本正常，贴图/蓝图仍旧 | Package 名、Cook 版本、依赖、已加载对象、关联 IoStore | 无限扫描 Asset Registry |
| 新版本重启后正常 | 重点确认运行时旧对象/缓存及初始化顺序 | 随意 GC、卸载或释放正在使用的资源 |

性能角度：挂载多个大量重叠的 Pak 可能增加索引内存和查询工作。不能单凭容器数量认定瓶颈。用一致场景比较启动挂载耗时、后续查找耗时、实际文件首读耗时及内存。先定位路径查询，再优化资源解压或加载。压缩与文件读取机制属于下一课。

```mermaid
sequenceDiagram
    participant A as 业务
    participant B as Pak 层
    participant C as 候选容器
    A->>B: 重新打开 Version.txt
    B->>C: 按有效顺序检查路径和记录
    C-->>B: 命中、删除或缺失
    B-->>A: 返回所选来源或未命中
```

图只展开候选检查，命中前可能查询多个容器。

<details>
<summary>上机实操 · 完整步骤、命令和代码</summary>

测试对象为两个容器的 Version.txt，分别写 1 和 2。

| 轮次 | 操作 |
| --- | --- |
| A | 固定挂载先后与逻辑路径，令 Base 的有效读取顺序更高 |
| B | 重启后只交换两者的优先级，确认实际有效顺序确实交换 |

**如何判读**　若读取来源和正文一起翻转，支持顺序解释。若来源不变，先比完整路径和实际顺序。若已读到 2 但界面显示 1，沿配置缓存、对象引用和 UI 刷新继续查。

### 实践：两个 Pak、同一逻辑路径、三次读取

目标：只改变有效查找顺序和路径映射，不混入资产 Cook 兼容性或对象缓存。以下均为授权空白项目 PakLab128 的原创实验。使用传统 Pak 的 Development 包，关闭实验项目的 IoStore；源文件不放入游戏 Content，两个测试容器放在不被启动自动挂载的可读目录，并遵守实验项目实际签名/加密策略。不改变任何正式项目安全配置。

### A. UnrealPak 构造同名文件

Windows PowerShell（调整工具路径；命令沿用126/127课，尚未实际运行）：

```powershell
$lab = Join-Path $env:TEMP 'PakLab128'
New-Item -ItemType Directory -Force $lab | Out-Null
Set-Content "$lab\base.txt" 'Version=1' -Encoding ascii
Set-Content "$lab\update.txt" 'Version=2' -Encoding ascii
$dest = '../../../PakLab128/Content/PakLab128/Version.txt'
('"{0}\base.txt" "{1}"' -f $lab, $dest) |
    Set-Content "$lab\base.response" -Encoding ascii
('"{0}\update.txt" "{1}"' -f $lab, $dest) |
    Set-Content "$lab\update.response" -Encoding ascii
$tool = 'D:\UE_5.8\Engine\Binaries\Win64\UnrealPak.exe'
foreach ($name in @('base','update')) {
    & $tool "$lab\$name.pak" "-Create=$lab\$name.response"
    if ($LASTEXITCODE -ne 0) { throw "Create failed: $name" }
    & $tool "$lab\$name.pak" -List
    if ($LASTEXITCODE -ne 0) { throw "List failed: $name" }
    & $tool "$lab\$name.pak" -Test
    if ($LASTEXITCODE -ne 0) { throw "Test failed: $name" }
}
```

如果具体工具版本的语法或安全配置不同，先查本地 UnrealPak 帮助。List 中看真实 MountPoint、内部条目和组合路径，两个最终逻辑路径必须一致。用不带 _P 后缀的名字避免将补丁命名规则和显式优先级同时混入实验。项目名、运行时根路径不一致时调整映射，而不是先改大优先级数字。

### B. 用 C++ 输出命中来源与真正读出的内容

在实验项目模块 Build.cs 保留原有依赖，增加 PakFile。已有活动 Pak 层和初始化完成后，在测试 Actor 的 BeginPlay 等受控位置调用一次。BasePath/UpdatePath 必须是已经验证的自有实验容器的物理路径；Probe 为运行时实际逻辑路径。函数不创建新的文件包装层、不缓存裸返回指针、不提供面向不可信输入的挂载入口。

```cpp
#include "CoreMinimal.h"
#include "HAL/PlatformFileManager.h"
#include "IPlatformFilePak.h"
#include "Misc/CoreDelegates.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

void RunPakLab128(const FString& BasePath,
                  const FString& UpdatePath,
                  int32 BaseOrder, int32 UpdateOrder)
{
    IPlatformFile* Layer = FPlatformFileManager::Get()
        .FindPlatformFile(FPakPlatformFile::GetTypeName());
    if (!Layer || !FCoreDelegates::MountPak.IsBound())
        return;

    auto* PakLayer = static_cast<FPakPlatformFile*>(Layer);
    const FString Probe = FPaths::ProjectContentDir() /
        TEXT("PakLab128/Version.txt");

    auto Check = [&]()
    {
        TRefCountPtr<FPakFile> Source;
        FPakEntry Entry;
        const bool bHit = PakLayer->FindFileInPakFiles(
            *Probe, &Source, &Entry);
        FString Text;
        const bool bRead = FFileHelper::LoadFileToString(Text, *Probe);
        UE_LOG(LogTemp, Display, TEXT("Path=%s Hit=%d Read=%d Text=%s"),
            *Probe, bHit, bRead, *Text.TrimStartAndEnd());
        if (bHit && Source.GetReference())
        {
            UE_LOG(LogTemp, Display, TEXT("Pak=%s Root=%s"),
                *Source->GetFilename(), *Source->GetMountPoint());
        }
    };

    Check();
    if (FCoreDelegates::MountPak.Execute(BasePath, BaseOrder) == nullptr)
        return;
    Check();
    if (FCoreDelegates::MountPak.Execute(UpdatePath, UpdateOrder) == nullptr)
        return;
    Check();
}
```

注意 FindFileInPakFiles 反映 Pak 查询系统的候选命中，若存在 loose 优先、其他包装层或读取失败，实际读取来源未必与单独这次查询结果等价。本实验排除这些干扰，同时比较文本与容器名。上述代码按 5.8 公共 API 构造，尚未编译执行。

### C. 每组重启后只改变一个条件

| 实验 | Base 请求 Order | Update 请求 Order | 假设与预期 |
| --- | ---: | ---: | --- |
| A | 10 | 20 | 在无额外调整且高有效优先级优先时，未挂载失败 → Base Version=1 → Update Version=2 |
| B | 20 | 10 | 同样条件下，后挂载 Update 也不能盖过高有效优先级 Base |
| C | 10 | 10 | 记录实际 ReadOrder、列表排序和命中，不预设同级赢家 |
| D | 10 | 20 | 重做 Update 容器，把 response 目标改为 .../Content/Other128/Version.txt；原路径仍应命中 Base，不论优先级多高 |

每次在干净的新进程开始，确认自动挂载列表没有这些容器，且普通文件初始未命中；不要反复在同一进程 Mount 同一文件而不处理旧状态。另做命名测试时可在实验副本使用 _P 后缀并比较有效值，不能据猜测写入生产补丁规则。

实验验收不只看 Version=2：同时保存请求路径、容器 MountPoint、命中容器名、传入 Order、断点观察有效 ReadOrder 和实际文本。只有这些证据合起来，才有把握解释结果。

</details>

<details>
<summary>展开 Epic 官方资料与版本说明</summary>

- [FPakPlatformFile — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile?application_version=5.8)：GetPakFolders、GetPakOrderFromPakFilePath、ConvertToPakRelativePath、loose 文件安全策略等；部分独立函数页无法打开，使用已读类 API。
- [FPakPlatformFile::Mount — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/Mount?application_version=5.8)：参数与使用委托的建议。
- [FPakMountArgs — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakMountArgs?application_version=5.8)：Path、PakOrder 等字段。
- [FPakListEntry — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/FPakListEntry?application_version=5.8)：ReadOrder 和 PakFile。
- [FPakFile — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile?application_version=5.8)：GetMountPoint、SetMountPoint、GetFilename、Find 等。
- [GetRelativePathFromMountInline — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile/GetRelativePathFromMountInline?application_version=5.8)：根路径与子路径判定。
- [FindLocationFromIndex — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile/FindLocationFromIndex?application_version=5.8)：路径和 MountPoint 参与索引查询。
- [EFindResult — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile/EFindResult?application_version=5.8)：NotFound、Found、FoundDeleted。
- [FindFileInPakFiles — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/FindFileInPakFiles?application_version=5.8)：获取命中容器及条目。
- [FCoreDelegates — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FCoreDelegates?application_version=5.8)：MountPak 委托。
- [FPlatformFileManager — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FPlatformFileManager?application_version=5.8)：查找活动层。
- [LoadFileToString — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FFileHelper/LoadFileToString?application_version=5.8)：普通文件读取。
- [GetMountedPakFilenames — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/GetMountedPakFilenames?application_version=5.8)：挂载集合观察。
- [RegisterMountPoint — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/FPackageName/RegisterMountPoint?application_version=5.8)：Package 根与本地目录的映射。
- [FPackageName — UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/FPackageName)：Package 名与路径转换（实际读取的 API 页面标识 5.8；独立 TryConvertLongPackageNameToFilename 页面读取失败）。
- [How To Create a Patch (Platform-Agnostic) — UE5.9](https://dev.epicgames.com/documentation/unreal-engine/how-to-create-a-patch-in-unreal-engine)：补丁优先和 _p.pak 的官方设计背景；此次 5.8 版本不能直接读取，不将此流程当作 Android 商店部署说明。
- [Primer: Loading Content and Pak Files at Runtime](https://dev.epicgames.com/community/learning/knowledge-base/D7nL/unreal-engine-primer-loading-content-and-pak-files-at-runtime)：Epic Developer Community 知识库，2022 年公开讨论页确认主题与作者 Sebastian Thomeczek，[对应论坛归档](https://forums.unrealengine.com/t/knowledge-base-primer-loading-content-and-pak-files-at-runtime/536669)。正文为动态页面，未能取得完整内容，适用精确版本未核实，作为延伸阅读不依赖未读取的论点。

### 官方视频

[ChunkDownloader Explained | Inside Unreal](https://www.youtube.com/watch?v=h3A8qVb2VFk) — Unreal Engine 官方频道，2021-02-18，讲师 Michael Prinke。[Epic 官方活动归档](https://forums.unrealengine.com/t/inside-unreal-chunkdownloader-explained/157988)已打开核对。本节建议重点看 16:15（Cooking and Chunking Process）、1:23:40（Runtime ChunkDownloader）和 1:27:50（Live Debugging）。

没有找到可核实的专讲 UE5.8 MountPoint/PakOrder 私有实现的 Epic 官方视频，因此沿用与运行时容器挂载和调试直接相关的 Inside Unreal 视频，具体 API 以本课5.8文档为准。官方频道、日期、章节及活动归档已核对；YouTube 直接播放/页面读取失败，未完整观看，视频处于 UE4 时代，精确小版本未核实。

</details>

---

**带走一个问题**　拿到正确条目后，一次 Read 到底要做多少工作？

[配套 Python 练习](pak_walk.py) · [Pak 路线](PAK_SERIES.md) · [← 127](127-pak-platform-file-mount.md) · [129 →](129-pak-file-read-compression.md)
