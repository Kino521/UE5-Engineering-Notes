# 第146课 · M12：展厅打包后，怎样验证每种表面都正确显示？

[材质十二课](MATERIAL_SERIES.md) · [上一课 M11](145-ui-material-radial-progress.md) · [Pak 与 IoStore](../packaging/PAK_SERIES.md)

UE5.8 · 2026-12-31 · 85 分钟主动学习，编译及部署另计。

## 展厅的最后一次开门（10 分钟）

还记得第135课那两个一模一样的立方体吗？左边是黄色塑料，右边是黄铜。现在 Android 开发包已经安装，入口圆环也显示了，但黄铜成了灰色棋盘，另一个展品第一次出现时卡了一下。策划问：「资源在包里啊，为什么还不能显示？」

想象一家餐厅：菜单写着菜名（材质绑定），仓库有原料（Cook 后资产），厨师有对应炉具的菜谱（目标 Shader），厨房已准备好锅具（PSO）。菜单正确，不意味着后面每项都已经就绪。

**核心：资产可加载、目标 Shader 可用、绘制状态就绪及最终外观正确，是四种独立的验收结论。** 先确定哪道门失败，再修改工程。

![图1：材质交付的两条线与验收门，自绘非真实截图](146-material-delivery.svg)

请先预测：如果黄铜的 UMaterialInstance 对象有效，GetMaterial(0) 返回正确对象，但它所需的 Shader Code 缺失，会不会仅凭这个指针让 GPU 正确画出黄铜？不会。再预测：同一 Shader 已包含，但运行时使用了以前未准备的混合与深度状态，是否一定缺少材质资产？也不会。

## 从编辑器到手机，为什么多一道 Cook（15 分钟）

编辑器里的材质图像一份源程序，不是任何手机都可直接执行的 GPU 程序。Windows 编辑器能显示，只证明当时选用的编辑器渲染路径可以使用该资源。Android Vulkan 或其他启用的目标格式有各自编译配置；纹理也需目标格式。Cook 生成平台数据，Stage 收集制品，Package 组织交付文件，运行时再加载和使用。UBT/UHT 编译 C++/反射数据不等于 Cook 材质。

第一条线是对象：关卡引用静态网格，网格或组件材质槽引用 MIC，MIC 引用母材质及纹理。显式软引用要按 Asset Manager、Cook 规则等核实收集，不应假定软引用一定漏 Cook，也不应认为字符串路径自然会被发现。

第二条线是程序：材质图、静态参数、质量档、目标 Shader Platform 与实际使用条件决定 Shader Map；共享代码启用时，相应 Shader 代码可被集中归档。Shader Map 组织编译结果及其引用，不是 PSO，也不是纹理。DDC 是构建加速缓存，不是手机必备的交付包；DDC 命中也不证明 Stage 收到了正确制品。

假设两个 MIC 只改 Tint，兼容时可以使用同一份程序；如果其中一个切换 Static Switch 使另一条计算路径生效，可能需要不同的 Shader Map。打包时只交付实际可用的目标编译配置，不是任意运行时新增静态组合。回顾第138、139、142课。

## 三个对象与一张库（20 分钟）

~~~mermaid
flowchart TD
    A["关卡 / Asset Manager 引用"] --> B["Cooked Package: 网格、MIC、纹理"]
    C["母材质图 + 静态参数 + 目标平台"] --> D["Material Shader Map"]
    D --> E["Shader Code Library 或对应内联代码"]
    B --> F["Stage / Pak / IoStore"]
    E --> F
    F --> G["运行时加载与库可见"]
    G --> H["组件材质槽 / UI Brush"]
    G --> I["Shader 资源"]
    H --> J["Pass / Vertex Factory / PSO"]
    I --> J
    J --> K["RHI / GPU / 显示"]
~~~

图2：交付职责示意，并非固定调用栈。共享库与内联代码受设置影响；Pak/IoStore 的具体文件、容器和挂载事件须以实际平台清单为准。

引擎为什么独立设计库？如果两个资产都需要相同代码，每个包各保存一份可能重复占空间。共享库使代码可按哈希查找和复用，但由此引入新的依赖：对象成功反序列化，并不代表它引用的代码也能找到。分包时要同时核实资产依赖及 Shader 库的归属和运行时可见性，不要只复制 uasset 或单个容器文件。

源码阅读（相对 Engine/Source/；公开 API 已核实的入口标明，私有调用链须本地跟踪）：

| 文件 | 入口、要观察的证据 |
| --- | --- |
| Runtime/Engine/Public/Materials/Material.h；Runtime/Engine/Private/Materials/Material.cpp | UMaterial::CacheResourceShadersForCooking：目标 Platform、TargetPlatform，DDC 未命中时的编译入口（5.8 API） |
| Editor/UnrealEd/Private/Cooker/ShaderLibraryCooking.cpp | UCookOnTheFlyServer::OpenGlobalShaderLibrary：全局库单独组织（5.8 API） |
| Runtime/RenderCore/Public/ShaderCodeLibrary.h；Runtime/RenderCore/Private/ShaderLibrary/ShaderCodeLibrary.cpp | FShaderLibraryCooker::BeginCookingLibrary、FShaderCodeLibrary::OpenLibrary、ContainsShaderCode、PreInit；观察库名、目录、Hash、平台（5.8 API，部分函数仅类页可查） |
| Runtime/Engine/Private/Components/MeshComponent.cpp | UMeshComponent::GetMaterial、SetMaterial：检查槽位及实际对象（本地导航） |
| Runtime/RenderCore/Public/ShaderPipelineCache.h | FShaderPipelineCache::NumPrecompilesRemaining：加载界面可参考的当前待处理计数（5.8 PSO 指南） |
| Runtime/Renderer/Public/MeshPassProcessor.h | FMeshPassProcessor::CollectPSOInitializers：观察 Pass、材质与 Vertex Factory（5.8 PSO 指南） |

先给 CacheResourceShadersForCooking 打断点，用 Development Editor 符号运行 Cook，记下目标平台、母材质、是否命中缓存。再看 BeginCookingLibrary：库名、对应目标和输出日志。最后在带符号的目标开发包中观察 OpenLibrary 的返回值；如果正常打开了一个库，也不能推出所有所需哈希都存在。仅当日志或调试器提供真实 shader hash 时，才考虑 ContainsShaderCode 验证；不要用材质对象名或文件 SHA 当 Shader Hash。私有逻辑因分支而异，不能凭此表编造调用栈。

PSO 还需要 Shader 之外的顶点布局、混合、深度及渲染目标等状态。预缓存尝试提前准备实际可能使用的组合。5.8 官方文档列出了延迟 Proxy 创建、暂用默认材质或等待编译等表现，所以短暂灰色或消失也可能来自 PSO 策略，而非 Shader 库永久缺失。NumPrecompilesRemaining=0 仅说明当时已知队列状态，不保证未来所有动态内容都无卡顿。第123课的 GPU Fence 也不能用来证明材质正确显示。

## 亲手做一张展厅验收卡（20 分钟）

在空白测试项目新建 L_MaterialDelivery146，加入同一个 Cube 的三份实例：黄色塑料（Metallic=0）、黄铜（Metallic=1）、Unlit 金色对照；前两者固定 Roughness=0.25、同一 Base Color (0.8,0.5,0.1)，固定主灯、天空光、反射环境、曝光和相机。加入上一课 UI 圆环，固定 50%。不使用任何公司资产。用已放入关卡的组件做明确硬引用基线。另建一个仅通过运行时字符串查找、没有其他引用的 MIC 作为缺失对照；核实实际 Cook 规则，若仍被收集，记录原因而非宣称故障必然出现。

Editor：保存资产，记录 Reference Viewer 的依赖；在 Maps & Modes / Packaging 确认测试地图纳入目标构建。用 Android 目标预览做第一层对照，它不能代替真机。通过 Project Launcher 或 Platforms 为 Android 生成 Development 包，记录实际 RHI、纹理目标、质量档、Share Material Shader Code、Use Io Store、是否分包；具体界面以本地 UE5.8 为准。先使用完整 Cook 基线，不依赖旧 Stage；不删除正式项目的数据。保留 UAT 日志、实际 Cook/Stage 清单和产物标识。对 Pak 用对应版本 UnrealPak 的列表功能；IoStore 用本地版本支持的容器清单工具，不能以 Pak 列表代替 IoStore Package/Chunk 清单。用独立测试设备安装开发包，记录实际后端、设备和构建标识。

Blueprint：BeginPlay → Get Material(0) → Get Object Name → Print String（Print to Log）；再使用 Get Path Name 或 C++ 下列探针记录完整路径。第二个键触发 Set Material(0, 已 Cook 的 Unlit 对照)，观察是否恢复颜色；另一个键恢复黄铜实例。为 UI 单独记录 Brush ResourceObject 和 Progress=0.5。使用独立 MID 做动画时，GetMaterial(0) 可能是运行时 MID，此时比较实际引用和父材质，不比较短名称。

<details><summary>最小 C++ 槽位探针（测试 Actor 的 .cpp）</summary>

~~~cpp
#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInterface.h"

static bool CheckSlot146(
    UStaticMeshComponent* Mesh,
    UMaterialInterface* Expected)
{
    check(IsInGameThread());
    if (!IsValid(Mesh) || Mesh->GetNumMaterials() < 1)
    {
        UE_LOG(LogTemp, Warning, TEXT("M146: invalid mesh/slot"));
        return false;
    }
    UMaterialInterface* Actual = Mesh->GetMaterial(0);
    const bool bMatch = IsValid(Expected)
        && IsValid(Actual) && Actual == Expected;
    UE_LOG(LogTemp, Display,
        TEXT("M146 slot0 actual=%s expected=%s match=%d"),
        *GetPathNameSafe(Actual), *GetPathNameSafe(Expected),
        int32(bMatch));
    return bMatch;
}
~~~

将两个 UPROPERTY 测试引用分别指向组件与预期 MIC，在 BeginPlay 传入；测试模块依赖 Core、CoreUObject、Engine。若实际期望 MID，则传入同一个 MID，或另行验证其父级。返回 true 只证明 CPU 绑定身份匹配，不证明 Shader 或最终画面。没有在本次运行中编译 C++。

</details>

## 故意让结论失败（15 分钟）

| 实验 | 控制变量与预测 | 需要的证据 |
| --- | --- | --- |
| A 基线 | 确认四个样品同一构建可见 | PC 目标预览和 Android 对照截图、日志 |
| B 错槽位 | 黄铜槽故意换成已 Cook 的塑料；预计对象身份不同 | 探针返回 false；恢复后 true |
| C 未收集资产 | 仅运行时字符串引用 MIC；若未 Cook，加载应失败；若已收集则反证假设 | Cook 清单、加载结果、实际引用 |
| D 静态组合 | 两个 MIC 分别预先配置不同 Static Switch，均明确引用后完整 Cook | 目标 Shader 统计、各自截图；不能从 MID setter 推出静态组合 |
| E 首次 vs 再次 | 同一包、同一场景两次进入；如果只首进卡顿，查 IO / PSO / 资源上传 | Insights 时间线与 PSO 验证；不是直接证明 PSO |
| F 分包 | 测试项目把一个可选展厅放入独立 chunk；比较内容未安装与正常安装、库可见后的结果 | 容器及库归属、加载、画面与日志；不要破坏正式包 |
| G 光照反例 | 固定绑定与 Shader，关闭主灯或改变天空反射 | 黄铜外观变化但绑定仍相同；Unlit 对照不受普通灯光影响 |

Android 日志：adb devices；在游戏启动后获取 adb shell pidof <测试包名>，再用 adb logcat --pid=<实际 PID> -v threadtime 保存日志。若进程重启则重新取 PID；还应保留启动期日志。筛选 LogMaterial、LogShaderLibrary、LogShaderCompilers、LogIoDispatcher、LogPakFile 与 PSO 相关信息（日志类别及措辞依构建而异）。不要把没有打印错误当成不存在错误；Development 日志和 Shipping 日志等级不同。

PSO 验证：独立测试配置启用 r.PSOPrecache.Validation=2，支持时查看 stat PSOPrecache，并在 Insights 对应 Missed / Too Late 事件对齐时间。根据 5.8 指南，支持时用 -clearPSODriverCache 进行冷缓存对照，记录是否实际生效；不要把重装应用等同于清空驱动缓存。对照稳定帧、冷启动和热启动，记录设备温度。阈值由项目 QA 预先制定，不虚构性能提升。

最近可供排查的案例：Epic 论坛 2026-10-19 有用户报告 UE5.8.3 在 Linux/Mac 主机构建 Android 时出现分包清单与 Shader 库不一致、默认材质回退。它是用户报告，不是官方确认的通用缺陷或本课实测结果；仅在日志与环境匹配时作为线索。不要直接套用其修改。

### 四道门的工程验收单

| 门 | 通过条件 | 本课实际状态 |
| --- | --- | --- |
| 资产 | 预期 Package 及依赖可加载 | 待测 |
| Shader | 目标平台代码及需要的 Shader Map 可用 | 待测 |
| PSO / 绘制 | 所需 Pass 可正常绘制，卡顿符合项目预算 | 待测 |
| 外观 | 固定条件下材质、光照、UI 与参考一致（允许平台合理差异） | 待测 |

任何一项失败：先定位再修复。若热更新，候选内容先验证完整性、依赖与业务健康，再激活；回滚需考虑已加载 UObject、在途读和渲染资源生命周期（第133–134课）。不要用 FlushRenderingCommands 或反复 SetMaterial 代替缺失资源排查。

## 复盘（5 分钟）

1. 为什么一个有效的 MIC 不证明目标 Shader 可用？
2. 为什么 Shader Map 不等于 PSO？为何首次显示灰色不一定缺库？
3. 黄铜变暗、Unlit 对照正常时，如何区分光照与绑定问题？
4. 分包新增材质时，除了资产清单还要检查什么？
5. UI 圆环的 Progress 已正确，但图像不对，检查 Brush、UI Shader、布局还是 PSO？怎样设计反例？

验收交付：四种样品对照截图、构建/设备/后端、Cook/Stage 清单、槽位探针、首进/再次进入时间线、四道门结果。缺任何证据标待测，不将讲义发布等同掌握。

M01–M12 讲义至此完成，开放式主线继续。下一课建议第147课：从一次资源首次使用卡顿出发，使用 Unreal Insights 将 IO、PostLoad、Game Thread、Render Thread 和 PSO 时间线连起来；以仓库实际状态为准。

<details><summary>官方文档与视频（2026-12-31 核实）</summary>

- [Content Cooking 5.8](https://dev.epicgames.com/documentation/unreal-engine/cooking-content-in-unreal-engine?application_version=5.8)、[Packaging 5.8](https://dev.epicgames.com/documentation/unreal-engine/packaging-your-project?application_version=5.8)：目标平台转换与构建环节。
- [UMaterial::CacheResourceShadersForCooking 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterial/CacheResourceShadersForCooking)、[FShaderLibraryCooker::BeginCookingLibrary 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FShaderLibraryCooker/BeginCookingLibrary)、[UCookOnTheFlyServer::OpenGlobalShaderLibrary 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/UCookOnTheFlyServer/OpenGlobalShaderLibrary)：接口与文件入口。
- [FShaderCodeLibrary 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FShaderCodeLibrary?application_version=5.8)、[PSO Precaching 5.8](https://dev.epicgames.com/documentation/unreal-engine/pso-precaching-for-unreal-engine?application_version=5.8)。
- [Game Engines & Shader Stuttering: Unreal Engine’s Solution](https://www.youtube.com/watch?v=i35yf-wh3Bs)（Unreal Engine 官方频道，2025-02-06）：直接讨论 PSO 预缓存和卡顿；不是 5.8 全链路打包源码教程。另见 [Mobile Game Development with Unreal Engine | Unreal Fest 2024](https://www.youtube.com/watch?v=rSswLKbKREk)（2024-12-06，Android/iOS 构建调试，5.4/5.5）。已核实视频标题、频道与简介，未完整观看。
- [5.8 Loading shaders failed due to directory separator issues](https://forums.unrealengine.com/t/5-8-loading-shaders-failed-due-to-directory-separator-issues/2858156)：社区报告，非已确认的官方通用故障。

公开资料、部分 API 与源码入口已核查；独立 GetMaterial/OpenLibrary 及带版本参数的 CacheResourceShadersForCooking 页面未能打开，后者无参数版本及库类页明确标注 5.8。完整私有源码、UE 编译、Blueprint、Android/iOS、实际图形捕获均待验证，SVG/Mermaid 未实际渲染。用户掌握未确认。

</details>
