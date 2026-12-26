# 第134课 · 玩家还在游戏里，怎么安全地换掉旧资源？

[Pak 路线](PAK_SERIES.md) · [← 133](133-android-patch-rollback.md) · [EX01 →](EX01-shared-asset-chunk-rules.md)

UE5.8 · Pak 连载 10/10 · 85 分钟主动学习（构建等待另计） · 2026-12-20

## 登录页终于读到了 2，为什么画面还停在 1？（10分钟）

从第125课起，我们一直在改一个9字节的文本 Version=1。昨天我们把新补丁放入独立版本槽，验证后准备下一次启动。现在产品提出一个要求：玩家不退出游戏，立即换掉旧内容。

假设旧版登录页已经把 Version=1 复制到一个 FString，并加载了一张蓝色贴图。新版补丁的文本为 Version=2，贴图为红色。现在停掉旧包的挂载，新的文件读取得到2。请先预测三个问题：旧 FString 是否会自动变成2？持有蓝色 UTexture2D 的 Widget 会不会自动变红？正在读取蓝色贴图剩余 mip 的任务是否会随 Unmount 瞬间消失？

答案都不能由挂载结果推导。今天只有一个核心概念：**寻址规则的生命周期，不等于使用该规则获得的对象、请求与渲染资源的生命周期。** 这是资源所有权问题，不是再加一次 PakOrder 的问题。

## 如果由你设计引擎，为什么不能让 Unmount 把所有东西清空？（15分钟）

把 Pak 想成图书馆目录。撤掉一条索引能阻止借阅者再按这条索引找书，但已经抄在纸上的文字不会消失；正在借阅的读者和正在印刷的页面有自己的工作。引擎也一样：一次查找得到文件句柄；异步请求可能持有读取上下文；解析过的数据变成对象和业务状态；渲染资源又由另一组执行者使用。

![图1：同一版本的四种生命周期，自绘示意](134-four-lifetimes.svg)

| 层 | 看见什么 | 需要什么证据 |
| --- | --- | --- |
| 寻址 | 新打开的逻辑路径、Package/Chunk 路由 | 实际挂载列表、来源和新读结果 |
| I/O | 已打开句柄、在途请求、解压及回调 | 按请求 ID 观察完成与关闭；不能只看取消标记 |
| UObject / 业务 | 已反序列化对象、Widget、引用与已复制数据 | 找引用持有者、释放句柄、GC 后弱引用与业务值 |
| 渲染 | SceneProxy、纹理、RHI 资源、GPU 工作 | 渲染命令完成及所需 GPU 同步、资源所有者回收 |

四层并不总是严格串行；例如贴图 streaming 会从已存在的对象发出新的读请求。引擎不能因为撤掉索引就销毁世界仍引用的 UTexture2D。第6课的硬引用、第9课的线程分工、第123课的 GPU Fence 正好解释了这种分离。FString 更简单：它只是已经读出的值，不归 Pak 管理。

反例：两个 Actor 共用一个材质或贴图，一个 Actor 被销毁，并不能证明另一个已停止使用。普通 UObject 引用与非 UObject 的 RHI 所有权也不同。GC 可以让不可达对象进入销毁流程，但对象不可达不是 GPU 已完成，也不是所有文件句柄已关闭。反过来，已经上传的纹理可能不再依赖旧文件；只有后续流送、重建或持有的读上下文仍需要旧制品时，才有磁盘依赖。不要把每个存活的 GPU 资源机械等同于一个打开的 Pak 句柄。

## 从反例推导安全退役（20分钟）

设想你负责版本协调器：旧版本 v1 仍被一些工作持有，新版 v2 准备完成。最危险的时序是先删 v1，再等旧工作结束。正确的顺序不是一个万能 API，而是先停止产生新的依赖，再让已有依赖可证明地结束。

```mermaid
flowchart TD
    A["停止接受旧版本新业务请求"] --> B["停用旧场景与 UI，停止相关流送生产者"]
    B --> C["按所有者契约排空或取消并等待在途工作"]
    C --> D["释放句柄与业务引用，按需 GC"]
    D --> E["让渲染所有者完成安全释放"]
    E --> F{"本地分支支持卸载且无旧制品依赖？"}
    F -->|是| G["卸载容器，核对实际路由"]
    F -->|否或无法证明| H["保留旧文件，选择冷启动"]
    G --> I{"版本已确认且回退保留期结束？"}
    I -->|否| J["保留不可变制品"]
    I -->|是| K["按产品策略延迟回收文件"]
```

图2：业务退役协议示意，不是 UE 内部调用栈；停止、排空、对象清理与渲染回收需要反复检查，不能将这张图直接当作通用 Unmount 实现。若卸载本身要求不同的顺序，以本地引擎/插件契约为准。

给每次版本请求附 generation，在切换时关闭旧 generation 的入口；晚到的回调即使完成，也不能再刷新新界面的数据。但丢弃回调结果不等于请求完成或底层资源可删。取消必须遵循该 API 的契约。IAsyncReadRequest::Cancel 是异步操作，不能紧跟 delete；先确认完成且回调不再使用关联内存。FStreamableHandle::ReleaseHandle 在完成前调用可能延迟释放；其他持有者或合并的加载请求也可能仍存在。FlushAsyncLoading 仅面向异步 Package 加载，不是全局 I/O 或 GPU 屏障。禁止在 Game Thread 每帧强行 GC、同步 flush、阻塞等待 GPU 来掩盖所有权错误。对等待有超时、失败记录、冷启动回退策略；不要阻塞必须运行才能完成请求的线程。

IoStore 要额外核对 Package Store 与 IoDispatcher backend 的注册、撤销、共享依赖和容器组。不能把普通文件的 Pak 卸载测试推广成 UTOC/UCAS 任意热卸载；公开 API 没有承诺通用同名 UObject 替换。平台不支持或无法证明旧制品不再被使用时，保留 v1，按第133课在冷启动选择 v2。Android 即使某次删除返回成功，也不能据此断定打开的文件描述符或旧资源已停止使用；Windows 上也可能因句柄拒绝删除。生产环境不直接覆盖挂载中的文件，不强杀其他工作，不删除唯一确认版本。

## 一个最容易漏测的时序

把蓝色图标的读取故意延迟。切换到红色后，旧回调才执行。即使当前文件系统每次都选对新包，最后写入控件的仍可能是旧请求。给业务请求带上递增的代次，在拥有界面的线程上检查它，才能判断这次写入是否仍然有效。

![最后到达的回调，应该更新谁？](134-design.svg)

*旧结果不再更新界面，读者和缓冲区仍要按契约清理。*

**纸上推演**　以下是教学记录或伪代码。

~~~text
提交时捕获 generation=17 和界面弱引用
切换时在界面线程将 generation 增至 18
完成时转到界面线程，核对弱引用和 generation
仅匹配时应用结果；所有路径都按契约回收请求资源
~~~

### 哪一条引用或异步工作仍需访问旧数据？

在 `Engine/Source` 目录用 ripgrep 查找，或在 IDE 中逐个搜索符号。先看定义，再查调用方。路径与重载以项目分支为准。

~~~bash
rg -n 'Unmount\\(|PollCompletion|ReleaseHandle' Runtime/PakFile Runtime/Core/Public/Async Runtime/Engine/Private/StreamableManager.cpp
~~~

在 `IAsyncReadRequest::Cancel` 的调用处停下，再找最终完成通知。分别记取消请求、真正完成、缓冲区最后一次使用。接着在 `FStreamableHandle::ReleaseHandle` 处查控件是否另有强引用。最后看 `FPakPlatformFile::Unmount` 的结果。四个时刻可能不同，代次检查只解决界面写入。

**断点记录**　给每一个旧读者标出最后使用点和负责人。

**反例实验**　让 18 先完成、17 后完成。验收既要看到最终仍是红色，也要看到旧请求数最终归零。若无法证明所有旧读者已退出，采取保留旧制品并下次冷启动切换的方案。

## 在源码里找到每一条边界（15分钟）

以下是源码导航入口而非已实测调用栈。路径相对 Engine/Source/Runtime/，建议在本地 5.8 分支断点核对。

| 文件 | 函数 / 类 | 观察点 |
| --- | --- | --- |
| PakFile/Public/IPlatformFilePak.h；PakFile/Private/IPlatformFilePak.cpp | FPakPlatformFile::Unmount、GetMountedPakFilenames、FindFileInPakFiles | 列表变更、锁、引用计数、旧 reader 与 IoStore 撤销条件；Unmount 签名/实现须本地复核 |
| Core/Public/Async/AsyncFileHandle.h | IAsyncReadRequest::Cancel、PollCompletion、WaitCompletion、EnsureCompletion | 取消与完成不同，完成后才允许销毁请求 |
| Core/Public/IO/IoDispatcher.h；Core/Private/IO/IoDispatcher.cpp | FIoDispatcher | Chunk 请求与后端的生命周期，实际卸载支持按版本检查 |
| Engine/Classes/Engine/StreamableManager.h；Engine/Private/StreamableManager.cpp | FStreamableHandle::ReleaseHandle | 加载完成前释放的语义、其他活跃持有者 |
| CoreUObject/Public/UObject/UObjectGlobals.h；CoreUObject/Private/Serialization/AsyncPackageLoader.cpp | FlushAsyncLoading | 等待指定 Package 请求，不能覆盖其它工作 |
| CoreUObject/Private/UObject/GarbageCollection.cpp | CollectGarbage | 引用图、保持标记与清理边界 |
| RenderCore/Public/RenderCommandFence.h；RenderCore/Public/RenderResource.h | FRenderCommandFence、FRenderResource | 5.8 的 ESyncDepth 区分 RenderThread、RHIThread、Swapchain；按同步深度理解完成条件 |
| RHI/Public/RHIResources.h；RHI/Public/RHIContext.h | FRHIGPUFence::Poll、RHIWriteGPUFence | GPU 时间线上的显式完成证据；不在循环中忙等 |

不要用默认 RenderThread fence 证明 GPU 已完成。引擎资源释放依赖其所有者与后端的延迟回收机制；如果编写自定义 RHI 资源，必须追踪最后一次 GPU 使用和对应队列上的同步。也不要为了释放一张普通贴图随意插入全局 GPU 等待。官方 Threaded Rendering 文档提供基本原则，个别历史宏示例不是 5.8 当前代码的证明。

## 动手：同一个数字为什么同时显示 1 和 2？（20分钟）

只在自己新建的 Windows Development 传统 Pak 小工程操作，先关 Use Io Store。不要使用生产补丁。沿用第128课两个包中同一逻辑路径 Content/PakLab/Version.txt，基线1，较高优先级的候选2，均为无换行的9字节。按第127、128课使用本地已验证的挂载方式；备份制品，不让候选被自动扫描。若无法控制挂载时机，改为两个冷启动对照，不声称完成热挂载验证。先做下面的纯同步文本实验，关闭所有本实验句柄，不启动资产 streaming。把函数放进测试 Actor 的 .cpp，使用成员 FString 保存旧读值（这里只展示核心函数），通过自建测试按钮或调试命令在挂载前后各调用一次。

```cpp
#include "CoreMinimal.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

static bool ReadVersion134(FString& Out)
{
    Out.Reset();
    const FString Path = FPaths::ProjectContentDir()
        / TEXT("PakLab/Version.txt");
    return FFileHelper::LoadFileToString(Out, *Path);
}

static void CompareVersion134(const FString& Snapshot)
{
    FString Fresh;
    const bool bOK = ReadVersion134(Fresh);
    UE_LOG(LogTemp, Display,
        TEXT("Lab134 snapshot=%s read=%d fresh=%s"),
        *Snapshot, bOK, *Fresh);
}
```

步骤：基线只挂载 v1，ReadVersion134(Snapshot) 必须成功且等于 Version=1。挂载候选后调用 CompareVersion134(Snapshot)，预期 snapshot=Version=1 而 fresh=Version=2。再显式将 Fresh 的实际成功值写入业务状态、通知 Widget 刷新。若新读仍为1，先检查路径、挂载列表和优先级；若新读为2而 Widget 仍旧，则应检查业务缓存与绑定。只有确认这个纯文本包没有其它消费者及在途读、且本地版本支持 Unmount，才可在测试中卸载候选并复测 fresh=1；否则跳过卸载，保留制品。绝不测试在途时强卸载。观察其他来源或失败返回，不把旧值或读失败强写为2。

第二个独立实验不碰容器：新建两个独立颜色的材质或贴图，在地图放两个 StaticMeshActor，先让两者都引用同一蓝色 Material。通过 Blueprint 的 Set Material 只将 A 切换到红色，B 不动。预期 A 红、B 蓝（固定光源，材质差异足够明显）。再清除测试 Widget / Blueprint 中的旧引用、释放已掌握的加载句柄，观察引用关系而非立刻看内存数字；B 仍引用旧材质时不能宣称旧对象可回收。这个对照证明消费者持有独立引用，不证明同名 Cooked Package 支持热替换。需要测试 GC 时可在隔离 Development 工程中用弱引用观测对象并在安全点执行 GC；编辑器可能持有额外引用，因此以打包测试结果为准。不要在材质仍被场景使用时调用 ConditionalBeginDestroy。

[图3：实验记录与验收矩阵](134-lab-record.md)。C++ 未编译，Blueprint、打包和设备实验均待本地运行。

## 十课结尾：给 Version=2 一个可验证的定义（5分钟）

回到第125课那9字节。现在 Version=2 至少需要四类证据：可信发布制品完整；实际路由读到2；业务和资产探针通过；候选确认持久化且重启仍一致。旧制品只有在回退策略允许且没有消费者依赖时才能回收。能不能不停服换资源，取决于资源所有权和引擎版本，而非一句 Mount 或 Unmount。

工程排错：用 generation、逻辑路径、包来源、请求 ID、完成时间、对象引用和业务结果串起日志。Insights 在支持的构建中采集 CPU、Asset Loading、File I/O 等可用轨迹；给自己的退役协调器加 TRACE_CPUPROFILER_EVENT_SCOPE 或时间戳，观察等待是否堵塞 Game Thread。对移动端比较冷启动与候选启动耗时及峰值内存；没有采样不报数字。已释放对象后内存曲线不降还可能是分配器/资源池保留，不等于泄漏。

复盘：① Cancel 返回后为什么不能销毁请求？② fresh=2、snapshot=1 应先查哪一层？③ GC 后能否立刻删除所有相关容器？④ RenderThread fence 和 GPU fence 的证据有何不同？⑤ 旧版仍是唯一获授权的回退版本，能否为了省空间删除？

下一课进入[材质专项 M01](../materials/MATERIAL_SERIES.md)：两个相同的网格如何获得不同表面？今天的对象引用和渲染资源生命周期，就是材质实例与动态参数更新的前置知识。

<details>
<summary>官方资料与核实边界（2026-12-20）</summary>

- [UE5.8 Threaded Rendering](https://dev.epicgames.com/documentation/en-us/unreal-engine/threaded-rendering-in-unreal-engine)：渲染线程、对象与资源的销毁边界。
- [UE5.8 IAsyncReadRequest](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/IAsyncReadRequest)：取消非阻塞及完成后销毁。
- [UE5.8 ReleaseHandle](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/FStreamableHandle/ReleaseHandle)、[CollectGarbage](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/CollectGarbage)、[FlushAsyncLoading](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/FlushAsyncLoading?lang=en-US)。
- [UE5.8 GetMountedPakFilenames](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/GetMountedPakFilenames?lang=en-US)、[FIoDispatcher](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FIoDispatcher?application_version=5.8)。
- [UE5.8 ESyncDepth](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RenderCore/FRenderCommandFence/ESyncDepth)、[GPU Fence Poll](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RHI/FRHIGPUFence/Poll?application_version=5.8)。
- [Unmount UE5.5 参考](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/Unmount?application_version=5.5)：5.8 专页此次无法取得，5.5 和 5.9 只作为源码导航线索，不充当 5.8 实现验证。
- [Switching to Unreal | Garbage collection in Unity and Unreal Engine](https://www.youtube.com/watch?v=Pjad5TVfWrU)（Unreal Engine 官方频道，2025-04-10）：GC 和 CPU 侧 UObject 所有权；已核实视频标题、日期及简介，未完整观看。未找到高度相关的 Pak Unmount 源码专项官方视频。

图为自绘，安全退役协议为工程推导，并非 Epic 提供的事务保证。未访问完整授权 UE5.8 源码，未编译 C++、未执行手机和编辑器实验；用户实际掌握未确认。

</details>

---

**带走一个问题**　再回到首包设计。如果从一开始就把共享资源分好，哪些内容根本不用跟着活动更新？

[配套 Python 练习](pak_walk.py) · [Pak 路线](PAK_SERIES.md) · [← 133](133-android-patch-rollback.md) · [EX01 →](EX01-shared-asset-chunk-rules.md)

[课程目录](../README.md) · [下一课 · 第 135 课](../materials/135-material-slots-component-override.md)
