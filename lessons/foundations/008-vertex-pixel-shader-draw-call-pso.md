# 第 8 课 · Vertex Shader、Pixel Shader、Draw Call 与 PSO

UE5 基础架构 · 渲染入门 · 历史讲义重整理版  
原课日期：2026-08-15（北京时间 08:46，历史记录定位）｜补录日期：2026-12-15（北京时间）  
适用版本：UE 5.8｜建议学习时间：85 分钟

> 归档说明：历史对话检索确认了原课标题、日期、主要内容、三角形 A/B/C 和汽车 Material Section 等例子、1/100/500 个 Cube 对比实验，以及下一课的线程主题。未能取得完整原文和原始官方资料链接。本篇沿原课主线重新讲授并补充经核对的 UE 5.8 官方资料，不是逐字恢复的原文。图、实验和示意数字均为原创教学设计；没有在引擎中编译、运行或测量，也未逐行阅读受限的私有引擎源码。

[上一课：从 StaticMesh 到屏幕像素](007-static-mesh-to-screen.md)

## 一、从一个 Cube 的工程问题出发（5 分钟）

上一课，我们追踪了 Cube 的几何资产、组件、场景代理、Mesh Pass、RHI 和 GPU。不过，一个场景中的 500 个 Cube，为什么可能比一个很复杂的模型更慢？又为什么一个物体在第一次出现时会卡顿，但以后再次出现却正常？

先别急着降低面数。把一帧拆开想：CPU 要组织绘制工作，GPU 要处理几何、计算表面，而执行绘制之前，图形后端还要准备正确的管线状态。

假设所有三维物体都要让 CPU 计算顶点、逐个确定覆盖像素并算出颜色，那么 CPU 会同时承担大量重复计算，还要处理游戏逻辑。历史上图形硬件经历了从固定功能到可编程着色阶段的变化；现代 GPU 擅长对大量相似数据并行执行计算，但这并不意味着 CPU 提交工作的成本消失了。

**今天的核心概念：一次绘制同时需要几何数据、着色程序、管线状态和提交命令。** 四者各有边界，故障也发生在不同的层次。

![图 1：顶点着色器、光栅化与像素着色器的传统光栅化工作链](../../assets/advanced/008-vertex-raster-pixel.svg)

*图 1 · 顶点不直接变成像素，光栅化负责覆盖区域及插值，Pixel Shader 参与针对片元的着色。图为简化示意，不代表所有 UE5 Pass。*

**配套离线交互实验：**[1 / 100 / 500 个 Cube、Section、实例化、PSO 第一次使用](../../demos/advanced/008-shader-pso-drawcall-lab.html)。数值明确限定为单 Pass 教学假设，不能当 UE 真机计数。

## 二、Vertex Shader 与 Pixel Shader：为什么要把工作分开？（15 分钟）

### 1. Vertex Shader 做什么？

想象一个只有三个顶点的三角形：

- A：模型局部坐标 (0, 0, 0)
- B：模型局部坐标 (100, 0, 0)
- C：模型局部坐标 (0, 100, 0)

这些是教学示意坐标，不代表引擎内置 Cube 的顶点数据。移动相机或旋转物体之后，三角形的局部坐标不必发生变化，屏幕位置却变了。因为模型坐标不是屏幕坐标。

传统光栅化路径中，顶点着色器（Vertex Shader，简称 VS）参与把顶点送到裁剪空间。中间涉及的概念如下：

| 空间 | 用来回答什么 |
| --- | --- |
| Local Space | 顶点相对于模型原点在哪里？ |
| World Space | 这个实例放在世界的哪个位置？ |
| View Space | 从当前相机观察，它在哪里？ |
| Clip Space | 投影变换后，如何表达并裁剪可投影的几何？ |
| NDC / Viewport | 透视除法与视口变换后，如何映射到屏幕采样区域？ |

概念上可以写成：

```text
Local → World → View → Clip
                  → 裁剪、透视除法、视口变换
```

最后一段由图形管线完成，不应笼统地说 Vertex Shader 自己输出的是最终二维像素坐标。实际 UE5 还可能使用 translated world、大世界坐标以及合并变换，矩阵形式和坐标约定要以对应着色路径为准。

为什么还要有 Vertex Factory？普通静态网格、骨骼网格、实例化网格的顶点来源和组织方式可能不同。引擎借助顶点输入相关抽象把这些几何数据与着色阶段接起来，使材质和渲染 Pass 不必为每一个模型分别实现完整的数据读取过程。

### 2. Rasterizer（光栅化器）负责哪一段？

给定三角形的投影几何，GPU 要确定它覆盖了哪些位置，一般还会涉及图元装配、裁剪、背面剔除和插值。UV 等顶点属性能通过插值提供给后续着色工作。这部分不能用“Shader 把三个点变成颜色”一句话概括。

可以想象 A/B/C 分别附带 UV。某个三角形内部的位置会获得合适的插值结果，再用于纹理采样。传统 GPU 管线因而能将连续几何转化为可针对屏幕区域并行处理的工作。

### 3. Pixel Shader 做什么？

像素着色器（Pixel Shader，简称 PS；Vulkan 环境常称 Fragment Shader）处理光栅化产生的片元，按着色规则计算输出，比如颜色、表面属性、深度等。在 UE 中，材质图参与生成不同 Pass 所需的着色程序。

请注意：一个最终屏幕像素不意味着永远执行一次 PS。遮挡、透明叠加、辅助像素执行组、采样方式以及提前深度测试等都会影响工作量；同一物体可能出现在多个 Pass。延迟渲染的 Base Pass 也不等同于最终光照结果。

如果一个复杂材质被放在占据屏幕大半部分的平面上，即使只有两个三角形，也可能比远处一个高面数的小模型更费 GPU 时间。实际效果取决于着色成本、覆盖范围、带宽、几何与渲染路径，需要测量，而不是凭面数猜。

```mermaid
flowchart TD
    A["网格数据：顶点 Position / Normal / UV"]
    B["Vertex Shader：生成裁剪空间位置和插值数据"]
    C["图元装配、裁剪与光栅化"]
    D["Pixel / Fragment Shader：计算表面输出"]
    E["深度、混合及渲染目标"]
    F["后续光照、后处理与屏幕呈现"]
    T["材质参数、纹理与 Shader 资源"]
    A --> B --> C --> D --> E --> F
    T --> B
    T --> D
```

图为普通光栅三角形的概念链路，不表示深度测试总是在像素着色之后。Nanite、Compute Shader、光追等走不同或混合路径，本课不深入。

## 三、Draw Call：为什么 1000 个 Actor 不一定有 1000 次绘制？（10 分钟）

一个 Draw Call 可以理解为图形命令流中一次请求绘制几何的操作。它需要有效的顶点/索引数据、着色程序、管线状态以及相应绘制参数；可以绘制多个实例，也可能通过间接参数提交。

回想第 1、5、7 课：Actor 是游戏中的对象，组件是渲染实例入口，网格资产可以共享。它们和 Draw Call 不是一一对应关系。

以一辆汽车为例，网格可能按车身、玻璃、轮胎等材质区段组织。不同区段可能要求不同绘制状态；车还可能参与阴影、深度和基础渲染阶段。一辆车可以产生多次绘制请求。相反，许多使用相同网格和兼容状态的实例可能通过实例化或其他合并机制减少提交次数。

举一个纯理论对照：500 个可见 Cube、每个一个区段、只考虑一个 Pass 且没有合批时，容易想到 500 次绘制；若条件适合，实例化可以把大量实例合并提交。**500 不是实际 UE 统计结果**，一个更复杂的场景不能按这个数字估算总 Draw Call。

为什么需要引擎做这些组织？CPU 每次准备绘制命令、绑定资源、切换状态都有成本；UE 把可复用的绘制描述留在渲染器里，以便缓存、排序和合并。代价是不同材质绑定、Pass、实例参数和可见性会限制复用。

这里不要产生一个新的误解：“用材质实例就一定能合批。”材质实例通常能复用着色代码，但绑定的数据仍可能不同，是否合并还必须满足具体渲染条件。

![图 2：Shader、固定管线状态与顶点布局组合产生 PSO，绘制命令使用 PSO](../../assets/advanced/008-shader-pso-drawcall.svg)

*图 2 · Shader 代码已存在不等于 PSO 已经准备就绪。PSO 未命中只是首次卡顿的候选原因，需要结合日志和分析工具核实。自绘教学示意图。*

## 四、PSO：为什么 Shader 编译好了，第一次使用还会卡？（15 分钟）

### 1. Shader 不等于完整的管线状态

假设 GPU 已经有 VS 和 PS 程序。仅凭这两个程序，还不知道：

- 输入几何是什么布局和图元类型；
- 是否进行深度测试和深度写入；
- 哪些面应该剔除；
- 颜色怎么与已绘制内容混合；
- 输出目标是什么格式、采样设置如何。

PSO（Pipeline State Object，管线状态对象）把图形管线所需的多项相关状态组合起来，使现代显式图形 API 能在准备管线时处理组合约束和设备相关工作。

| 名词 | 例子 | 不应与什么混淆 |
| --- | --- | --- |
| Shader | 顶点/像素着色程序 | 不是完整 PSO |
| PSO | Shader 组合、混合/光栅/深度状态、渲染目标等 | 不保存所有对象的实际纹理和参数值 |
| Draw Call | 用到这些状态与资源的绘制请求 | 不等于创建 PSO |
| Resource binding | 这一次绘制使用的参数、Buffer、Texture 等 | 普通参数改变不必然创建新 PSO |

早期接口经常逐项设置不同状态，驱动必须根据实际组合在使用时进行协调。现代接口把许多状态组合显式化，给引擎更多提前准备和组织状态的机会。代价是组合数量可能非常庞大，而且不同 API/驱动关于动态状态、资源绑定和管线生成的细节并不完全一致。

### 2. 为什么 UE 的材质系统使这个问题更复杂？

相同材质可能用于不同几何类型、不同 Pass 和不同图形质量配置。另一种材质可能改变 Blend Mode 或让额外静态分支参与编译。运行时需要的 PSO 集合不能只通过一个 Material 资产的名字判断。

如果只修改材质实例的普通颜色参数，通常是更新运行时数据；如果改变静态开关或渲染状态，可能需要别的已编译 Shader 或管线组合。二者不能混为一谈。

### 3. 两种缓存解决什么问题？

传统桌面编译过程里，项目 Cook 后已经包含所需 Shader 代码，不代表目标设备已准备好所有可用 PSO 的最终设备相关实现。若某个状态组合在绘制时才首次请求创建，驱动或引擎可能需要额外处理并造成长帧。

UE 的两种典型策略：

- **PSO Precaching**：在组件等内容准备时，根据资源与使用条件推导可能需要的管线，提前异步准备。存在平台支持、覆盖范围及任务完成时机的约束。
- **Bundled PSO Cache**：通过测试运行收集实际使用的组合信息，与构建/平台的资源对应，之后提前请求准备。不是把任意 GPU 驱动的全部二进制状态通用保存。

预缓存不是免费优化。提前准备得太多，可能增加加载、CPU 工作和内存压力；覆盖不足或请求太迟，又可能留下首次使用的长帧。因此应测量 Missed、Too Late 等诊断项，以及实际帧时间和加载成本，而非追求“All PSO 全编译”。

```mermaid
flowchart TD
    MAT["材质和已编译 Shader 变体"]
    VF["Vertex Factory 与几何布局"]
    PASS["Mesh Pass 与渲染状态"]
    P["PSO 描述"]
    MAT --> P
    VF --> P
    PASS --> P
    P --> CACHE{"对应管线是否已准备就绪？"}
    CACHE -->|是| DRAW["绑定资源并组织绘制提交"]
    CACHE -->|否| CREATE["创建 / 编译 / 等待或采用可用策略"]
    CREATE --> DRAW
    DRAW --> RHI["RHI 与平台图形后端"]
    RHI --> GPU["GPU 执行"]
```

此图展示依赖关系与就绪性问题，不是 UE 固定函数调用栈。实际缺失 PSO 时的行为取决于阶段、功能配置和平台，例如某些组件可以延迟显示或使用替代材质，不能认定每次缺失都会同步等待。

## 五、源码阅读：把概念对应到 UE 5.8（10 分钟）

沿着第 7 课已经读过的 Mesh Pass 链继续，不急着读整份 Shader 编译器实现。下面均是 UE 5.8 公开 API 已核实的类或函数及声明位置；建议在合法可访问的本地源码中打开。路径相对 `Engine/Source/Runtime/`。

| 源码入口 | 主要职责与阅读问题 |
| --- | --- |
| `FShader` — `RenderCore/Public/Shader.h` | 已编译着色器及参数绑定等表示；观察它与高层 Material 有何区别。 |
| `FVertexFactory` — `RenderCore/Public/VertexFactory.h` | 顶点数据来源的抽象；为什么静态网格与骨骼网格能够接入共同的材质框架？ |
| `FMeshDrawCommand` — `Renderer/Public/MeshPassProcessor.h` | 查看 IndexBuffer、ShaderBindings、NumInstances、CachedPipelineId 等；理解绘制所需数据和状态关联。 |
| `FGraphicsPipelineStateInitializer` — `RHI/Public/RHIResources.h` | 查看 BoundShaderState、BlendState、RasterizerState、DepthStencilState 等；理解 Shader 之外的管线条件。 |
| `UPrimitiveComponent::SetupPrecachePSOParams` — `Engine/Private/Components/PrimitiveComponent.cpp` | 理解组件属性为什么能够参与推导 PSO。 |
| `PrecachePSO` — `Engine/Public/PSOPrecache.h` 与 `Engine/Private/PSOPrecache.cpp` | 阅读参数和调用者，认识提前准备管线的 API 边界。 |

建议先看头文件和字段，再按名称查找构造和使用位置。此处并不声称所有类按表格顺序互相调用，也不要求基础阶段立即改写管线。完整调用与支持条件应在目标版本源码中验证。

读完后试着回答：为什么仅仅持有一个 UMaterialInterface 引用，并不能确定该组件最终使用的全部 PSO？

## 六、动手实验：用 1 / 100 / 500 个 Cube 区分 CPU 与 GPU 问题（15 分钟）

以下保留原课历史检索确认的实验主线，并补足可复现步骤。使用独立实验工程和传统非 Nanite 简单网格，测试尚未实机完成。不要在工作项目直接修改资产或配置。

### 实验 A：对象数量与绘制组织

1. 复制第 7 课的测试 Cube，创建 Actor Blueprint `BP_DrawCallLab`，只保留默认根组件和 Static Mesh Component，关闭不需要的 Tick，使用同一个简单不透明材质。
2. 制作三份测试地图（或者在同一蓝图中用 Construction Script 的 For Loop 生成组件，记录生成方式；不要同时混用两种方案）。分别放置 1、100、500 个同款 Cube；尽量使测试物体可见，关闭不必要的阴影，保持摄像机和分辨率一致。
3. 打开 PIE 或独立运行，等待资源与编译工作稳定。通过控制台输入：

```text
stat unit
stat RHI
stat scenerendering
```

4. 记录 Game、Draw、GPU 帧时、当前构建可用的绘制计数与三角形计数。实际显示的字段可能随平台/版型而变。
5. 做对照：在另一个 Actor Blueprint 添加 Instanced Static Mesh Component，同样用 100 或 500 个变换调用 [`Add Instance`](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UInstancedStaticMeshComponent/AddInstance?application_version=5.8)（注意使用一致的局部或世界坐标设置），让它使用同一网格和材质。保证位置、阴影和可见性尽量与原方案一致，再测。UE 本身可能已对符合条件的传统组件绘制进行合并，差异大小不可预设。

| 测试条件 | Game ms | Draw ms | GPU ms | Draw 相关计数 |
| --- | --- | --- | --- | --- |
| 1 个 Cube | 待测 | 待测 | 待测 | 待测 |
| 100 个 Cube | 待测 | 待测 | 待测 | 待测 |
| 500 个 Cube | 待测 | 待测 | 待测 | 待测 |
| 500 个 ISM 实例 | 待测 | 待测 | 待测 | 待测 |

预期：增加对象可能带来游戏线程、渲染线程或 GPU 的额外成本；实例化方案可能减少独立组件管理与部分提交工作，但不能保证 GPU 帧时按同样比例下降。稳定渲染时间不是 CPU 与 GPU 各项的简单相加。

### 实验 B：面数不变，改变像素着色工作

在同一可见 Cube 上准备两个不透明材质，保持几何、光照和视图相同：

- `M_SimpleLab`：Base Color 使用一个常量或向量参数。
- `M_SampleLab`：通过多个实际参与 Base Color 等输出的纹理采样与数学节点增加工作；使用不同纹理或实际采样坐标，避免测试分支被编译器完全消除。

切换材质，使用视口中的 Shader Complexity（或 `viewmode shadercomplexity`）观察视觉差异，再回到 Lit 记录 GPU 帧时。可以将同一对象靠近相机，使其覆盖更多屏幕区域，观察复杂着色成本是否更加明显。

着色复杂度颜色是辅助指标，并不直接给出全部 GPU 成本或毫秒数。验证时改变的应当只有对应变量；切换调试 View Mode 后的 GPU 时间不能直接当作正常游戏成本。

可选 Blueprint 验证：给简单材质的一项 Vector Parameter 命名 `Tint`，在 Actor BeginPlay 调用网格组件的 `Create Dynamic Material Instance`（Element Index 0），Source Material 指定 M_SimpleLab，将有效返回对象存到变量；事件触发时调用 Set Vector Parameter Value 修改 `Tint`。观察 Cube 颜色变化，联想“普通参数数据更新不等于重新生成 Shader 代码”。相关入口已通过 [UPrimitiveComponent API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UPrimitiveComponent?application_version=5.8) 与 [UMaterialInstanceDynamic API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceDynamic?application_version=5.8) 的 UE 5.8 函数列表核对；这个示例也未实际运行，不能用于证明当前帧绝对没有其他原因的 PSO 创建。

## 七、真实工程问题：Android 第一次出现技能材质卡顿，如何定位？（10 分钟）

### 公开工程背景

Epic 工程团队在 2025 年 2 月的[技术文章](https://www.unrealengine.com/tech-blog/game-engines-and-shader-stuttering-unreal-engines-solution-to-the-problem)中解释了运行时图形管线编译产生卡顿的原因，并以 Fortnite 为例说明组合空间远大于一局实际需要的状态集合。这说明提前准备有价值，但无条件准备每一种组合不现实。这里不将该团队的历史性能数据当成 UE 5.8 或任何 Android 项目的实测结果。

### 自拟复现实验与排错

假设一个 Android Development 包使用 Vulkan。角色第一次触发某种技能特效时出现明显长帧，随后重复触发正常。

不要马上断言是 Shader 或 PSO。第 6 课已经告诉过我们：第一次使用可能触发资源加载。也可能存在解压、对象初始化、纹理上传、粒子模拟、PSO 创建或其他等待。以下是诊断顺序，不是已发生的公司项目故障：

1. 固定设备型号、驱动版本、分辨率、画质、温度和测试流程；把“第一次触发”与同一进程内“再次触发”分别记录。重启应用不等于 GPU 驱动缓存已清除，不随意删除设备上的系统缓存。
2. 使用 `stat unit` 确定长帧的主要阶段，再用 Unreal Insights 捕获前后 CPU/GPU 活动和资源加载（按平台与构建支持配置 Trace）。同时用 GPU 分析工具判断是否持续过载。
3. 在支持 PSO precaching 的独立测试构建中启用 `r.PSOPrecache.Validation=2`，用 `stat PSOPrecache` 查看诊断数据，包括 Missed、Too Late 等；详细日志会带来额外开销，不默认作为正式性能测量设置。结合具体版本、目标 RHI 和日志/Trace 的实际支持情况判断。
4. 如果首个长帧与资源 I/O、解压或初始化时间线吻合，优先验证提前加载和预热的作用；如果与管线创建或等待相关，同时有 PSO 验证证据，再调查预缓存覆盖与准备时机。
5. 针对确认的原因做一次最小修改，重复同一流程；同时关注加载时间、稳定帧时、内存以及第一次可见时间，避免只把一次长帧转移到另一个阶段。

| 现象（假设） | 进一步验证 | 可能方向 |
| --- | --- | --- |
| 只有首次出现长帧 | PSO 创建/等待、资产加载及 CPU 时间线 | 提前准备或减少首次工作 |
| 每次都 GPU 很慢 | 固定视图下 GPU Pass 耗时、着色复杂度 | 减少昂贵材质、过度绘制或带宽 |
| Draw 随组件数增长 | CPU Render/RHI 活动、绘制统计、ISM 对照 | 减少独立提交和组件管理 |
| Game 时间很高 | Gameplay Tick、对象初始化、脚本捕获 | 不一定是渲染问题 |

有关移动端支持与适用条件，先读 UE 5.8 的 PSO Precaching 文档，再根据当前 RHI 是否支持该功能决定方案。Bundled PSO Cache 是另一条工程路径；它需要构建、收集与版本匹配，不是在本课直接复制其他版本的打包命令。

## 八、复盘与下一课（5 分钟）

1. Vertex Shader 为什么不能简单地称为“负责画出最终像素”的程序？
2. Local、World、View、Clip 空间各自解决什么问题？谁负责后续屏幕映射？
3. 为什么两个三角形组成的大平面也可能消耗很多 GPU 时间？
4. 1000 个 Actor 为什么不一定产生 1000 个 Draw Call？材质区段与渲染 Pass 怎样影响绘制？
5. PSO 与 Shader 有什么区别？为什么普通颜色参数和静态开关有不同的编译含义？
6. Shader 已经 Cook，为什么仍可能首次出现卡顿？怎样区分资产加载、PSO 准备和持续 GPU 负载？
7. 预缓存越多越好是否成立？如何权衡加载耗时、内存与运行流畅度？

**验收标准：** 不看代码，能用“几何输入 → VS → 光栅化 → PS”和“材质/顶点布局/Pass → PSO → Draw”两条链解释对应问题；能说清楚遇到 Android 长帧时应该先收集哪些证据。

**历史下一课预告（第 9 课）：** Game Thread、Render Thread、RHI Thread 与 GPU 的分工。历史检索确认了主题，没有取得完整的标题或正文，待后续查找再补录。

第 8 课接续第 7 课的渲染链路，第 122–124 课在进阶系列继续讨论 RHI、Fence 与动态上传。本次补录不改变进阶系列和 Pak 专项的发布顺序。

## 九、官方学习资料（2026-12-15 核实）

优先读 UE 5.8 的 Shader Development、Mesh Drawing Pipeline、PSO Precaching，再打开 API 对照实际源码。下列 Epic 文档页面和 API 页面均已打开核实标题及页面版本，个别例外明确标注。

| 官方资源 | 适用版本 | 本节用途 |
| --- | --- | --- |
| [Shader Development](https://dev.epicgames.com/documentation/unreal-engine/shader-development-in-unreal-engine?application_version=5.8) | UE 5.8 | 认识着色器与材质/顶点输入之间的关系 |
| [Mesh Drawing Pipeline](https://dev.epicgames.com/documentation/unreal-engine/mesh-drawing-pipeline-in-unreal-engine?application_version=5.8) | UE 5.8 | 网格绘制描述、Pass 和命令复用 |
| [PSO Precaching](https://dev.epicgames.com/documentation/unreal-engine/pso-precaching-for-unreal-engine?application_version=5.8) | UE 5.8 | 预缓存支持、验证与性能取舍 |
| [Material Instances](https://dev.epicgames.com/documentation/unreal-engine/instanced-materials-in-unreal-engine?application_version=5.8) | UE 5.8 | 普通参数和静态参数的区别 |
| [Viewport Modes](https://dev.epicgames.com/documentation/unreal-engine/viewport-modes-in-unreal-engine?application_version=5.8) | UE 5.8 | Shader Complexity 及其限制 |
| [Stat Commands](https://dev.epicgames.com/documentation/unreal-engine/stat-commands-in-unreal-engine?application_version=5.8) | UE 5.8 | 对照性能统计命令 |
| [Coordinate Space Terminology](https://dev.epicgames.com/documentation/en-us/unreal-engine/coordinate-space-terminology?application_version=4.27) | UE 4.27；5.8 直页未读取 | 基础坐标空间名词，仅作概念参考，不照搬当前内部实现 |
| [FShader](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FShader?application_version=5.8) | UE 5.8 API | 着色器表示 |
| [FVertexFactory](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FVertexFactory?application_version=5.8) | UE 5.8 API | 顶点数据来源 |
| [FMeshDrawCommand](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Renderer/FMeshDrawCommand?application_version=5.8) | UE 5.8 API | 绘制描述 |
| [FGraphicsPipelineStateInitializer](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RHI/FGraphicsPipelineStateInitialize-?application_version=5.8) | UE 5.8 API | 管线状态字段 |
| [UPrimitiveComponent::SetupPrecachePSOParams](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UPrimitiveComponent/SetupPrecachePSOParams?application_version=5.8) | UE 5.8 API | 组件预缓存参数 |
| [PrecachePSO](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/PrecachePSO?application_version=5.8) | UE 5.8 API | 预缓存 API 入口 |

### 官方视频与公开案例

- **[Game Engines & Shader Stuttering: Unreal Engine’s Solution — Inside Unreal](https://www.youtube.com/live/i35yf-wh3Bs)**：Unreal Engine 已验证官方频道，2025-02-06 发布。配套 [Epic 官方技术文章](https://www.unrealengine.com/tech-blog/game-engines-and-shader-stuttering-unreal-engines-solution-to-the-problem)（2025-02-04，讨论至 UE 5.5 时期的方案进展）。重点看首次管线使用为何导致卡顿、预缓存如何减少此问题。视频本身未核实精确演示版本，不能将旧版本覆盖范围直接当作 UE 5.8 的现状。
- 核实说明：视频 watch 直页读取失败，但 Epic 官方技术文章直接链接对应 YouTube Live 页面，已打开获得正确标题，并用官方频道检索索引核实发布者和日期。未实际播放，未核实时间戳与演示版本。UE 5.8 行为以本节对应版本文档为准。

[返回课程目录](../README.md)

---

## UE_DAY 补充 · 图文及可交互实验（2026-12-17）

本课保留原有 VS/PS/PSO、FMeshDrawCommand、1/100/500 个 Cube、Android 首次使用卡顿与官方来源；新增两张中文自绘 SVG 和一个单文件离线交互实验。结合 Epic [PSO Precaching（UE 5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/pso-precaching-for-unreal-engine?application_version=5.8) 与 [Game Engines and Shader Stuttering 技术文章及 Inside Unreal 官方视频说明](https://www.unrealengine.com/tech-blog/game-engines-and-shader-stuttering-unreal-engines-solution-to-the-problem) 学习。

演示中的理论绘制提交数量只讨论单 Pass、指定 Section、假设没有或存在理想实例化的对照模型，不能据此推算 `stat rhi`、Draw Call 或 FPS。普通 MID Scalar 变化不能直接等同于更换编译期 Shader 变体或 Blend Mode。PSO 首次使用也不必然卡顿：实际还可能受到预缓存、驱动缓存、时序与平台策略的影响。未运行 UE5.8 / Android 真机，学习掌握状态未确认。

[上一课](007-static-mesh-to-screen.md) · [课程目录](../README.md) · [独立进度](../../PROGRESS.md)

[下一课 · 第 9 课](009-game-render-rhi-gpu-threads.md)
