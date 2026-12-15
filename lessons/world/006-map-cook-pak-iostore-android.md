# 关卡专题 W06 · Cook、Pak、IoStore 与 Android：为什么手机上加载不了地图？

2026-12-15（北京时间） · 关卡专题 06/06 · UE 5.8 · 90 分钟

[上一课 W05：World Partition：开放世界怎样自动决定加载哪些内容？](005-world-partition-runtime-streaming.md) · [返回关卡课程目录](../README.md#关卡专题) · [Pak 专项最新课程（第 128 课）](../packaging/128-mount-point-path-pak-order.md)

> 核实边界：本文以 UE 5.8 官方公开 API 声明与可读官方资料为准。未取得完整对应版本引擎实现，源码路径是研读入口，流程图是教学模型，实际函数调用顺序和平台分支需本地核实。练习、工程复现、示例日志与模拟数据为原创教学设计，未在 UE 编辑器或 Android 设备编译/实测；菜单为建议操作路线，不是已验证截图。公开案例的核实范围见文末。每课建议用时包含实践步骤。

## 一、问题：编辑器明明能打开，为什么 Android 黑屏（10 分钟）

前五课讲了地图怎样变成 World、怎样切换、怎样流送。移动端还多了一道关键边界：编辑器的 .umap 与资产是源数据，目标平台需要专门的 Cook 产物并通过实际部署的容器访问。开发人员看到文件下载成功、Pak mount 成功或 PIE 中 OpenLevel 成功，不代表 Android 游戏可以解析目标 Package、加载所有依赖并完成初始化。

**核心概念：Cook 决定什么平台数据存在，容器决定数据怎样被访问，加载器恢复 UObject，World/Level 系统将对象激活。四层成功条件相互独立。**

## 二、从编辑器资源到真机 World（15 分钟）

~~~mermaid
flowchart TD
    A["编辑器地图 /Game/Maps/LabArena"] --> C["Cook：目标平台地图、依赖及生成包"]
    D["地图列表、软引用与 Asset Manager 规则"] --> C
    C --> S["Stage / Package / 安装或补丁分发"]
    S --> P["传统 Pak：文件索引与平台文件层"]
    S --> I["IoStore：UTOC / UCAS，chunk 与 package store"]
    P --> L["Package loader / UObject 恢复"]
    I --> L
    L --> W["UWorld / ULevel 初始化"]
    W --> R["游戏业务、渲染、可交互"]
~~~

这是责任链，实际产物可以混用 Pak 与 IoStore：IoStore 管理 package 数据，Pak 可能仍承载其他文件。不能看到一个 .pak 就断定完全禁用了 IoStore，也不能直接用 FPakPlatformFile 的文件路径读取语义替代 IoStore Package Store。编辑器里的 Zen Storage Server 作为 Cook 输出存储，与运行时 Zen Loader / IoStore 不是同一机制。

| 阶段 | 负责 | 不能替代 |
| --- | --- | --- |
| Build | C++/模块、平台二进制 | Cook 地图与材质 |
| Cook | 将目标资源转为平台格式、准备运行时依赖与分区生成内容 | 设备容器安装 |
| Stage/Package/Deploy | 整理并分发产物、实际安装可用 | Package 被正确解析 |
| Mount/容器登记 | 将容器接入相应数据访问系统 | 全部依赖齐备、覆盖旧对象 |
| Load/Initialize | 恢复对象，建立 World / Level / Actor | 游戏资源、网络、渲染全部 ready |

W05 的 WP 关卡特别要关注生成的 runtime cell/package、外部 Actor 的 Cook 结果、依赖及 HLOD，而不是只看到源 .umap 就认为全部内容已经进包。

## 三、Cook：为何不能只依赖软引用和文件名（10 分钟）

地图使用 UE 长包名 /Game/Maps/LabArena；对象路径示例 /Game/Maps/LabArena.LabArena。前者是 Package 名，后者含对象名，均不是设备文件系统路径。OpenLevel(by Name) 建议明确包名；软引用可表达目标但并不保证所有动态可达内容被 Cook。

UProjectPackagingSettings 的 MapsToCook（未在命令行指定其他 map list 时使用）等配置是 Cook 选择输入之一；默认地图、硬引用、Asset Manager、其他 cook/命令行规则也会影响结果。不要把地图列表理解为唯一白名单或把没加入列表的地图必然漏 Cook 当成一般结论。对运行时用字符串动态打开的图，应明确配置 Cook 覆盖并检查最终产物。使用两个实验图而非公司资源，分别检查输出。

注意纹理格式（例如 Android ASTC）、平台 Shader、架构 ABI 与引擎版本/资源版本匹配；同名 Windows 的 cooked 地图不能因为路径相同就直接作为 Android 地图使用。补丁与基础版本必须有一致的目标平台、内容标识和兼容策略；本课不做实际热更新或签名绕过。

## 四、传统 Pak 与 IoStore 的取舍（15 分钟）

传统 Pak 主要给平台文件访问提供容器文件索引，按路径读数据；结合第 125–128 课的 PlatformFile、FPakPlatformFile、MountPoint 与 ReadOrder。路径覆盖只影响后续文件解析，不会自动替换已驻留 UObject。

IoStore 主要通过容器目录/索引与 chunk ID 访问数据，一般使用 .utoc（目录/索引）和 .ucas（数据容器），结合 Package Store/Zen Loader 工作。5.8 的 FIoDispatcher API 明确以 chunk 标识进行读操作；这和直接按 APK/磁盘物理路径寻找 .umap 不同。运行时容器安装还需符合对应平台、容器、package 元数据及依赖的注册逻辑。

| 判断 | 传统 Pak | IoStore |
| --- | --- | --- |
| 读路径语义 | 平台文件与虚拟路径 | chunk / package 标识与容器 |
| 常见产物 | .pak | .utoc + .ucas（可同时有 Pak） |
| 诊断原则 | 索引列表、MountPoint、实际读到的数据 | 容器及包元数据、chunk 可用性、Cook/加载日志 |
| 更新边界 | Mount 不代表旧 UObject 换版本 | 容器加入不代表旧 package 或引用自动更新 |

不要直接把某个 PakOrder 结论复制到 IoStore，或假设把文件放进某个外部目录就一定自动挂载。Android 应用沙箱、具体交付方式及启动/更新时机必须按项目配置和平台 API 验证。

## 五、关键源码阅读（15 分钟）

| 路径（Engine/Source 下） | 5.8 API 已核实入口 | 思考问题 |
| --- | --- | --- |
| Developer/DeveloperToolSettings/Classes/Settings/ProjectPackagingSettings.h | UProjectPackagingSettings、MapsToCook、bUseIoStore | 配置如何表达地图选择与容器路线？ |
| Runtime/CoreUObject/Public/Misc/PackageName.h | FPackageName、IsValidLongPackageName、DoesPackageExist | 逻辑包名如何区别于物理文件？ |
| Runtime/Core/Public/IO/IoDispatcher.h | FIoDispatcher | 为何 I/O 以 chunk 而非 .umap 路径组织？ |
| Runtime/Engine/Classes/Engine/Engine.h；Private/UnrealEngine.cpp | UEngine::Browse、LoadMap | Package 失败如何传递到 travel 结果？ |
| Runtime/Engine/Classes/Engine/World.h | UWorld::InitWorld、AddToWorld | 资源可访问之后谁负责运行时激活？ |

Cook、Stage、Pak 和 IoStore 实现的更多内部类留待 Pak 专项读源码，不在此处编造 Mount API 或打包参数。仅声明及其中公开说明已核实；具体 5.8 实现请用本地 IDE 验证。

## 六、Android 实践：制作可重复的 A/B 包（15 分钟）

创建新教学工程，两张地图 LabStart 与 LabArena（先非 WP）；在 LabStart 放一个按钮使用 Open Level (by Name) 指向 /Game/Maps/LabArena，LabArena 显示明显标识与 BeginPlay 日志。1）设置 Maps & Modes 的 Game Default Map；2）在 Project Settings → Packaging 的 maps to include 列表明确包含两图，并检查其他 cook 规则；3）以 Android Development、设备支持的目标纹理格式构建、部署（实际 SDK、插件、签名与工具配置因项目不同，按本地配置，不使用未经验证的参数）。

A 包：包含两图。B 包：在独立复现分支/副本中移除 LabArena 的明确 cook 输入，同时确保没有其他 Cook 规则或资产引用把它带入，不直接删公司项目资源。注意如果其他规则仍收录该图，B 包可能同样成功，这恰好验证 Cook 选择不是单一列表决定。

为每次构建记录配置、cook 日志和输出容器文件类型。若可行，在受控工程分别对比使用传统 Pak 的配置和 IoStore 配置（以该目标平台实际支持为准），确认容器产物；不改变正式项目。设备连接后用 adb logcat（按进程筛选且不公开设备标识）记录 travel/加载日志。可以加入纯语法检查：

~~~cpp
#include "Misc/PackageName.h"

const FString MapPackage = TEXT("/Game/Maps/LabArena");
FText Reason;
const bool bNameOK =
    FPackageName::IsValidLongPackageName(MapPackage, false, &Reason);
UE_LOG(LogTemp, Display, TEXT("Map name valid=%d"), bNameOK);
~~~

示例未编译。该接口验证根路径与命名合法性，不验证目标地图已 Cook、容器登记、依赖完整或实际加载成功。DoesPackageExist 的多个重载/实现语义须结合对应容器路线及本地源码确认；不要令它成为跨所有加载后端的唯一证明。

预期未实测：A 包通过目标图业务标识；若 B 图真的没有 Cook/部署，travel 失败且无目标探针；若 B 仍成功，追查依赖或 Cook 规则。增加目标图的动态依赖、WP 生成内容作为进阶验证。


### UE 编辑器与 Android 设备中如何操作（上述 15 分钟内）

- Content Browser：保存 LabStart/LabArena，用 Copy Reference 核对引用名；实际 Open Level (by Name) 使用长包名而不是带对象后缀的完整引用文本。
- Edit → Project Settings → Maps & Modes：Game Default Map 选 LabStart；Packaging 搜索 List of maps to include in a packaged build，添加两图。先关闭/核对 Cook everything、Always Cook 等可能影响 B 对照的策略，但不要误删必要依赖。
- Packaging 内搜索 Use Io Store 与 Use Pak File，按实验目标记录选项及实际支持情况；平台不允许某组合就不强行使用。为 A/B 产物使用不同输出目录并保留对应构建日志。
- Platforms 菜单选 Android 及设备支持的 texture format（如 ASTC），选择 Development 构建/Package Project；安装前用 adb devices 检查已授权的实验设备，按 UE 生成的安装脚本或该交付产物对应安装方式安装。不要把拆分 APK/AAB 当单 APK 直接安装。记录 Output Log 中 Cook/Stage/Package 结果，再在真机从启动图点入目标图。
- 在 Output Log 或 adb logcat 中筛选自定义 Lab 日志。对不同容器配置记录最终产物而不是只依赖项目设置截图；A/B 使用各自完整产物，避免旧补丁/旧缓存混淆结果。此路线未在本机实测，具体菜单、输出目录、Android SDK/签名和权限按你本地工程配置为准。

## 七、工程排错：先判定失败落在哪一层（5 分钟）

~~~mermaid
flowchart TD
    A["手机点击进入地图失败"] --> B{"目标平台 Cook/安装产物存在？"}
    B -->|否| C["修正地图与依赖选择、构建或部署"]
    B -->|是| D{"容器及逻辑包可用？"}
    D -->|否| E["对应 Pak 或 IoStore 容器/路径/元数据核对"]
    D -->|是| F{"目标 UWorld 建立？"}
    F -->|否| G["Travel URL / Package Loader / 错误日志"]
    F -->|是| H{"Actor 与 Pawn 准备？"}
    H -->|否| I["Gameplay / Streaming / 初始化"]
    H -->|是| J["镜头 / UI / Shader / PSO / 资源"]
~~~

公开视频 Packaging Your Project in Unreal Engine 的公开简介聚焦正确启动地图和最终构建配置；官方 Android 包装指南还描述部署过程。这是可引用的公开工程教程，而下面是自拟排错，并非公司的真实故障：
- 有容器、无目标包：确认 Cook、Stage 和平台内容。
- 目标 World 已出现但 WP 区域空：查生成包、Source、Data Layer 和依赖。
- 关卡存在但移动端黑屏：先看镜头/Pawn/业务 Ready，再查 Shader、PSO、材质和渲染。
- 下载更新后仍看到旧地图：查更新是否真正被该加载路线使用，并查旧 World/对象驻留状态；不一概等同于 ReadOrder 问题。

## 八、复盘与专题验收（5 分钟）

1. Build、Cook、Stage 和 Mount 为什么是独立步骤？
2. 地图软引用与 MapsToCook 各能解决什么问题？
3. /Game/Maps/LabArena 和设备目录路径有什么区别？
4. 如何区分传统 Pak 与 IoStore 的查找边界？
5. 为什么 Pak Mount 成功、Package 可访问及 World BeginPlay 并非同一结果？
6. 如何用 A/B 打包证明某个地图真的缺失，而不是 PIE 与 Android 的行为差异？

专题最终项目：用两张地图及一组传统 Streaming 或 WP 小场景，在 Standalone 观测 World/Level 状态，再打 Android Development 包，收集每层的证据链并写一页排错报告。学习完成由实际实验结果确认，发布讲义不等于掌握。后续回到 Pak 专项第 129 课（按主线实际进度），读压缩块和文件读取，再对照 IoStore；本专题不改变主线课号。

## Epic 官方学习资料（2026-12-15）

### UE 5.8 C++ API

已打开并核对页面标题、适用版本和相关符号；不把声明等同于完整实现。

- [UProjectPackagingSettings — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Developer/DeveloperToolSettings/UProjectPackagingSettings?application_version=5.8)：MapsToCook 与 bUseIoStore 打包配置。
- [FPackageName — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/FPackageName?application_version=5.8)：逻辑包名与有效性检查。
- [FIoDispatcher — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FIoDispatcher?application_version=5.8)：chunk 标识的数据访问。
- [UEngine — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEngine?application_version=5.8)：地图 travel 入口。

### 官方指南

[Cooking Content（UE 5.9）](https://dev.epicgames.com/documentation/en-us/unreal-engine/cooking-content-in-unreal-engine) 与 [Packaging Android Projects（UE 5.9）](https://dev.epicgames.com/documentation/unreal-engine/packaging-android-projects-in-unreal-engine)：平台 Cook 和 Android 打包流程；仅作流程参考，SDK/NDK 与界面配置按实际 UE 5.8 项目核对，不从 5.9 倒推版本要求。

### 官方视频

[Packaging Your Project in Unreal Engine](https://www.youtube.com/watch?v=-OyVWhP2ekk) — Unreal Engine 官方认证频道，2025-12-17，公开描述涉及打包与正确加载最终关卡，虽偏基础但直接对应本课配置验证；详情页打开失败，频道、标题和主题由检索元数据核实，确切引擎小版本、视频播放内容和时间戳未核实。未找到可完全核实且专讲 UE 5.8 Android 地图 IoStore 失败源码的 Epic 视频，容器细节以 5.8 API 与本地验证为准。
