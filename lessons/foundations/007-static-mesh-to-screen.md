# 第 7 课 · 从 StaticMesh 到屏幕像素——UE 到底是怎么把一个 Cube 画出来的？

UE5 基础架构 · 渲染入门 · 历史讲义重整理版  
原课日期：2026-08-14（历史记录定位）｜补录日期：2026-12-15（北京时间）｜适用版本：UE 5.8（传统非 Nanite 网格、桌面延迟渲染作为教学基线）  
建议学习时间：85 分钟

> 归档说明：第 6 课结尾确实预告了从 Static Mesh 到屏幕像素的课程。历史检索确认了原课标题和主线，但分享页面未能返回全文。本篇以该主线重新讲授，并补充 UE 5.8 官方资料、源码入口和练习，不是逐字恢复的历史原文。实验为原创复现方案，未在 UE 编辑器或目标设备实测；源码路径以公开 API 文档和官方技术文档为依据，不代表已编译、逐行核对引擎源码。

[上一课：Hard Reference、Soft Reference 与 Reference Viewer](006-hard-soft-references-reference-viewer.md)

## 一、先问一个问题：为什么把 Cube 拖进关卡，它就出现了？（10 分钟）

前六课，我们已经知道怎么创建 Actor、添加组件，怎么使用引用连接资产，以及为什么引用一项资源可能把一串依赖都带进内存。

但加载并不等于渲染。

假设你把一个蓝图 Actor 放进空关卡，给它添加 Static Mesh Component，在属性面板中选择 Cube，再指定红色材质。你没有写一行 OpenGL、DirectX 或 Vulkan 代码，屏幕上却出现了立方体。

请暂时不要把答案归结为“UE 自动渲染”。我们来拆分这个工程问题：

- 谁保存立方体的形状？
- 谁保存它在世界中的位置？
- 谁决定颜色、粗糙度、贴图和光照？
- 谁决定本帧是否值得画它、画在哪个阶段？
- 谁真正让 GPU 执行图形计算？

如果把这五种责任都交给 Actor，每个 Actor 都要理解 GPU API、摄像机、阴影以及资源同步；项目支持多个平台时，每个物体还要处理不同的图形接口。渲染也很难把相同物体的工作集中起来或与游戏逻辑并行。

今天的核心概念是 **渲染表示与游戏对象分离**。UE 用可共享的资产描述“画什么”，用组件描述“在哪儿画”，用渲染器决定“怎样组织绘制”，再由 RHI 和 GPU 执行。各层都不必掌握整个系统。

![图 1：多个 Static Mesh Component 共享一个网格体资产](../../assets/advanced/007-mesh-asset-components.svg)

*图 1 · SM_Cube 记录可共享几何信息，Actor 的组件保存自己的 Transform、材质覆盖和可见性。这是自绘教学示意图，不是 UE5 编辑器截图。*

**配套离线交互实验：**[共享 Mesh → 多个 Actor → SceneProxy → DrawCommand → RHI → GPU](../../demos/advanced/007-staticmesh-pipeline-lab.html)。支持新增实例、单独换材质、切换可见性并推进渲染职责阶段。

## 二、Static Mesh 与 Static Mesh Component：模型不是场景物体（10 分钟）

回到第 1、2、5 课的组成关系与对象引用。一个 `UStaticMesh` 是资产对象，描述可复用的几何数据；`UStaticMeshComponent` 是场景中的组件，引用网格体，并携带变换、可见性、材质覆盖等实例相关状态。

把同一个 Cube 资产分别指定给三栋房子中的三个组件，可以想象三个组件指向一份模型，而不是各自产生完整模型副本。资源的实际驻留和派生数据取决于引擎与平台，不应据此直接推算内存数值。

| 层 | 回答的问题 | 典型内容 |
| --- | --- | --- |
| Static Mesh Asset | 形状是什么？ | 顶点、索引、UV、法线、LOD、材质槽及碰撞等资产数据 |
| Static Mesh Component | 这个实例怎样摆放？ | 世界变换、资源引用、材质覆盖、可见性、碰撞设置 |
| Actor | 谁组织这个物体的行为？ | 组件、Gameplay 逻辑与生命周期 |

一张网格通常用三角形表达可渲染表面。数学意义上的立方体有 8 个角和 12 个三角形，但实际渲染顶点数可以更大：同一空间位置在不同面可能需要不同法线和 UV，因此要拆成不同顶点。不要把“8 个角”直接当成 GPU 顶点数。

**为什么分开？** 美术改一次模型，可以在多个实例中复用；程序移动其中一个实例，不必修改整个共享网格。代价是系统必须追踪组件与资产的依赖、资源有效期以及状态变化。

第 6 课的引用链到这里有了意义：组件引用网格体，网格体可能关联材质，材质可能关联纹理。不过引用图只能解释资源关系，并不能告诉我们这个物体会发出几次绘制、产生多少像素。

## 三、Material、Texture 与 Shader：颜色参数不是一段 GPU 程序（10 分钟）

当 Cube 已经有几何形状，还缺少一种描述表面的办法。

`Material` 定义表面规则，例如 Base Color、Roughness、Metallic；`Texture` 是可供 GPU 采样的数据资源，比如颜色纹理或法线纹理；`Shader` 是真正执行图形计算的 GPU 程序。

在材质编辑器里把一个颜色参数接到 Base Color，实际是在给材质计算提供输入。材质系统根据材质定义、平台、渲染阶段以及其他编译条件组织所需的 Shader。运行时改变普通标量或向量参数通常只是更新参数数据；切换静态开关等编译条件则可能涉及不同 Shader 变体。具体细节留给 Shader 专题。

为什么不直接让美术手写 GPU 程序？材质抽象提高内容开发效率，也让引擎能够在不同渲染路径中复用材质表达。代价是编译组合、资源依赖、Shader 缓存和平台兼容性变得复杂。

注意：Base Color 是材质输入，不是最终的屏幕 RGB 值。光照、曝光、色调映射都会影响最终结果；在延迟渲染中，几何阶段还可能先把表面属性写入中间缓冲，后续才计算光照。

## 四、组件为什么还有一个 Scene Proxy？（10 分钟）

你可以在 Game Thread 的 Blueprint 中移动物体、换材质、销毁 Actor。但渲染器可能正在处理此前提交的场景状态。如果 GPU 相关准备工作直接读取 Actor 的所有属性，游戏逻辑同时修改或回收它，就有可能发生数据竞争。

因此 UE 在渲染侧提供独立表示。对普通可渲染组件而言，`FPrimitiveSceneProxy` 表示渲染器需要的组件信息；传统静态网格路径使用 `FStaticMeshSceneProxy` 一类实现。

这里要理解的是所有权边界，而不是背继承树：

- Game Thread 持有并更新 Gameplay 对象的状态。
- 渲染侧通过受控更新接收必要数据，建立渲染表示。
- 渲染资源的创建、更新和释放需要遵守线程及 GPU 生命周期要求。

这种设计有同步与缓存管理成本，有些状态并不在同一瞬间抵达所有阶段，但游戏逻辑和渲染工作获得了并行调度的空间。更重要的是，渲染器不必把游戏对象当成可以随时安全读取的共享数据源。

Epic 的 [Threaded Rendering](https://dev.epicgames.com/documentation/unreal-engine/threaded-rendering-in-unreal-engine?application_version=5.8) 用过一个很典型的线程竞争示意：如果渲染代理直接访问其 Owner 的属性，而游戏线程同时修改对象甚至 GC 回收对象，就会出现不确定的行为。正确方向是经受控的状态传递机制向渲染侧提供其需要的数据。

![图 2：从组件经 SceneProxy、MeshDrawCommand、RHI 到 GPU 的职责链](../../assets/advanced/007-sceneproxy-render-pipeline.svg)

*图 2 · 绘制准备的核心职责链，并非 UE5 每个渲染 Pass 的精确逐函数调用栈。传统非 Nanite 路线为本课教学基线，移动端/其他渲染路径可能不同。*

## 五、一次绘制背后的链路（15 分钟）

下面这张图不是逐函数调用栈，而是传统非 Nanite 静态网格从资产到最终画面的职责关系。RDG 管理的是渲染 Pass 和资源依赖，不是每个 Actor 独有的绘制器；材质与纹理为网格绘制提供着色输入，并非顺次调用的对象。

```mermaid
flowchart TD
    subgraph Assets["资产与游戏线程"]
        SM["UStaticMesh：几何资产"]
        MAT["Material：表面规则"]
        TEX["Texture / Parameters"]
        C["UStaticMeshComponent：实例状态"]
        A["Actor"]
        A --> C
        C -->|引用| SM
        SM -->|材质槽| MAT
        C -->|可覆盖材质| MAT
        MAT --> TEX
    end
    subgraph Render["渲染侧：传统网格路径"]
        P["Scene Proxy"]
        B["FMeshBatch"]
        MP["Mesh Pass Processor"]
        D["FMeshDrawCommand"]
        RDG["Renderer / RDG：组织 Pass 与资源依赖"]
        CMD["RHI Command List"]
        P --> B --> MP --> D --> CMD
        RDG -->|组织 Pass 与提交| CMD
    end
    C -->|注册与受控更新| P
    SM -->|几何渲染数据| B
    MAT -->|着色规则及资源绑定| MP
    CMD --> RHI["RHI：平台图形接口"]
    RHI --> API["D3D12 / Vulkan / Metal 等"]
    API --> GPU["GPU：顶点处理、光栅化、着色等"]
    GPU --> RT["深度、颜色等渲染目标"]
    RT --> OUT["光照、后处理、合成与呈现"]
    OUT --> S["屏幕像素"]
```

### 1. Mesh Batch：描述可提交的网格工作

场景代理向渲染器提供几何信息。一个 `FMeshBatch` 表达使用相关顶点输入和材质的网格工作，并携带绘制元素等信息。传统静态网格路径可以复用一些不常变动的数据；每帧变化的内容则可能需要动态构建。

### 2. Mesh Pass：同一个 Cube 不一定只画一次

渲染器需要的不只是“画 Cube”。例如，一个物体可能参与深度预处理、阴影和 Base Pass 等不同工作。具体有哪些 Pass 取决于项目设置、材质、可见性和渲染路径。

Pass Processor 把通用网格描述转换为针对特定阶段的绘制描述，即 `FMeshDrawCommand`。其中包含顶点输入、Shader 资源绑定与绘制参数，以及关联的管线状态信息。合适的命令可缓存或合并，从而减少 CPU 反复准备工作的成本。

**工程判断：** 如果一份只有 12 个三角形的 Cube 被复制了上万次，低三角面数不一定意味着低 CPU 开销。实例数、材质分段、Pass 数量、可合批性都很重要。但不能简单用“对象数 × 材质数 × Pass 数”当成准确 Draw Call 计数。

### 3. RDG 与 RHI：管理依赖和表达命令不是一回事

RDG（Render Dependency Graph）帮助渲染器安排 Pass 的执行、资源读写依赖、临时资源生命周期等工作。RHI（Render Hardware Interface）提供跨图形后端的资源和命令抽象。

如果把光照计算、深度处理、后处理都写成直接的 API 调用，渲染代码要自行协调许多资源状态与顺序。RDG 可以从声明的依赖关系辅助组织这些工作；RHI 则让高层渲染功能不必为每个图形 API 重写一遍。

抽象的代价是调试必须定位到正确的层。一帧图像问题可能来自材质、Pass 组织、资源同步、平台后端或 GPU 工作，而不是只看 Actor 的状态。

### 4. GPU：从三维坐标到像素

用简化的传统光栅化路径理解：

1. 顶点阶段把模型坐标经世界、视图和投影等变换送到裁剪空间。
2. 图元装配、裁剪和光栅化确定三角形覆盖的屏幕采样位置。
3. 像素着色阶段按需要读取插值数据、纹理和参数，并计算输出。深度测试、混合等状态也会影响结果。
4. 输出可能先进入中间渲染目标；光照、AA、曝光与后处理完成后，再产生最终呈现的图像。

这不是 UE 每个渲染 Pass 的固定步骤。例如延迟渲染先收集表面信息再处理光照，移动端可能使用不同管线，Nanite 则有自己的几何处理与光栅化机制。不能用本课的传统网格调用链替代所有 UE5 渲染路径。

## 六、源码研读：只找四个入口（10 分钟）

不要从 Renderer 模块第一行开始读。以 UE 5.8 的公开 API 为导航，若你有合法访问的本地引擎源码，打开下列路径。

| 类或函数 | 源码入口（相对 Engine/Source/Runtime/） | 阅读时只回答一个问题 |
| --- | --- | --- |
| `FStaticMeshSceneProxy` 构造函数 | `Engine/Public/StaticMeshSceneProxy.h`、`Engine/Private/StaticMeshSceneProxy.cpp` | 为什么代理构造需要组件或代理描述数据？ |
| `FMeshBatch` | `Engine/Public/MeshBatch.h` | 哪些字段描述网格元素和渲染相关状态？ |
| `FMeshDrawCommand`、`SubmitDraw` | `Renderer/Public/MeshPassProcessor.h` | 顶点输入、索引、Shader 绑定和命令列表如何连接？ |
| `FDeferredShadingSceneRenderer::Render` | 在 Renderer 模块内搜索函数名（具体实现文件以本地版本为准） | 一次新帧的渲染从哪里组织起来？ |

再在 IDE 搜索 `DrawStaticElements`、`GetDynamicMeshElements`、`SubmitMeshDrawCommands`，用它们验证上一节的职责关系。前两者是网格提交的不同入口，不能假定每帧都会依次调用；实际路径取决于场景和对象。公开 API 文档已核实前三项的类名、声明位置及函数信息；最后一项是官方 Graphics Programming Overview 推荐的入门导航。未声称已经阅读私有实现或运行断点验证。

## 七、实践：用两个 Cube 证明模型、实例和材质相互独立（10 分钟）

使用独立的 UE 5.8 空白测试工程。在 Content Browser 中复制一个简单 Cube 到项目目录（避免修改引擎自带资产），确认该测试资产关闭 Nanite。准备一个相机能看见的场景，使用普通不透明材质。

1. 新建 Actor Blueprint `BP_CubeRenderLab`，添加 Static Mesh Component，给组件设置测试 Cube。
2. 将该 Blueprint 拖入关卡两次，设置不同的位置。在实例的网格组件详情中检查两者是否使用同一网格资产；将其中一个实例移动，观察另一个是否保持不动。
3. 新建材质 `M_CubeLab`，用 Constant3Vector 接入 Base Color，设为红色，保存。再创建蓝色材质 `M_CubeLab_Blue`。
4. 为两个实例分别覆盖材质槽 0，或者建一个 Blueprint 实例可编辑的 Material Interface 变量 `OverrideMaterial`，在 BeginPlay 中用组件的 `Set Material`（Element Index 取 0）设置它；给两个实例分别赋值。
5. 在编辑器视口切换 Lit、Unlit、Wireframe。确保两者网格一致，位置和颜色各自独立。再切换 Shader Complexity 观察可视化，但不要把颜色直接换算为 GPU 毫秒数。

预期：同一模型可以被多个实例使用，单个组件的变换或材质覆盖不必修改资产；Lit 和 Unlit 的显示差异帮助判断 lighting/material 的职责；Wireframe 使几何三角形可见。工程未实测，具体视口菜单、默认资产与显示表现以你的版本、平台和设置为准。

## 八、真实工程思维：为什么低面数场景仍可能很慢？（10 分钟）

**公开案例阅读。** 2024 年 Unreal Fest 演讲 *A Taste of Chocolate: Adding a Rendering Fast Path without Breaking Unreal Engine* 中，Creative Assembly 的 Grant Johnson 介绍了大量网格组件组成的场景所带来的流送与绘制开销，以及专用几何渲染方案的设计。官方课程页标注 UE 5.4。这是理解组件/实例管理与渲染表示成本的真实背景，并不意味着普通项目都应该修改渲染器。本课不引用该方案的具体性能收益，也未复现其项目。

**独立复现实验（可选，不含实测数据）。** 假设普通 Cube 大量出现后帧率下降，按以下顺序诊断：

1. 保持测试地图、相机、分辨率、光照一致；分别记录少量和大量 Cube 的 `stat unit`，关注 Game、Draw（渲染线程）和 GPU 时间。
2. 如果 CPU 侧 Draw 时间明显增长，调查场景组件数、可见对象、每个对象的材质分段、阴影、实例合批等因素；使用 `stat rhi`（若当前构建提供计数器）辅助观察，不把所有 RHI 计数都解释为本测试 Cube 的绘制数。
3. 如果 GPU 时间明显增长，使用 `profilegpu`（具体界面与呈现随版本/平台变化）查看主要阶段，并用 Unlit、Shader Complexity 或固定材质对照排查。也要排除帧率限制、同步等待和 GPU 空闲等因素。
4. 建立对照版本：尝试使用 Instanced Static Mesh Component 表达相同网格和材质的大量实例；同样条件下比较 CPU 和 GPU 项。实例化可能减少管理或提交成本，但未必降低每个可见像素的着色成本。
5. 若在 Android 观察到问题，要在实际目标机上测量，确认移动渲染路径、设备能力与 Vulkan/GLES 后端，不能直接套用桌面 GPU 结果。

另一个常见故障是：资源引用正确却看不到模型。先检查组件网格资产与可见性、变换、摄像机和 bounds，再用 Unlit/Wireframe 做对照，看材质透明度/裁剪和光照问题；最后检查渲染路径与平台日志。先证明问题在哪一层，再修改那一层。

## 九、复盘

1. 为什么 `UStaticMesh` 和 `UStaticMeshComponent` 要分开？Static 表示几何类型，是否意味着组件不能移动？
2. 硬引用的资产已经加载，能否保证此刻会显示在屏幕上？还缺哪些条件？
3. Material、Texture 和 Shader 分别解决什么问题？为什么 Base Color 不一定等于最终显示颜色？
4. 为什么渲染线程不能随意直接访问 Gameplay Actor？
5. `FMeshBatch` 和 `FMeshDrawCommand` 之间为什么要有 Pass Processor？
6. 一个 Cube 为什么可能对应不止一次 Draw？Nanite 是否可以直接套用传统网格调用链？
7. 如果复制很多简单物体之后帧率下降，你准备用什么证据确定 CPU 或 GPU 的真正瓶颈？

**复盘标准：** 合上文章，尝试画出 Asset → Component → Proxy → Mesh Pass → RHI → GPU → 屏幕之间的关系，并解释每一层存在的原因，而非只背类名。

**建议后续基础课：** 深入 Material、Shader 与材质实例；从修改颜色参数开始，区分参数更新和 Shader 编译。这是本次补录提出的衔接建议，不代表已经核实原第 8 课主题，也不改变当前第 127 课 Pak 专项计划。

## 十、官方学习资料

以下 UE 5.8 文档/API 页面已逐一打开并核对标题和适用版本（发布者：Epic Games / Epic Developer Community）；本课用原创语言概括相关概念。优先打开前三项，再对照源码入口。

| 官方资料 | 版本 | 推荐阅读目的 |
| --- | --- | --- |
| [Static Mesh Editor UI](https://dev.epicgames.com/documentation/unreal-engine/static-mesh-editor-ui-in-unreal-engine?application_version=5.8) | UE 5.8 | 认识模型资产、UV 和属性面板 |
| [Material Inputs](https://dev.epicgames.com/documentation/unreal-engine/material-inputs-in-unreal-engine?application_version=5.8) | UE 5.8 | 区分材质输入与最终颜色 |
| [Mesh Drawing Pipeline](https://dev.epicgames.com/documentation/unreal-engine/mesh-drawing-pipeline-in-unreal-engine?application_version=5.8) | UE 5.8 | 理解 Proxy、Batch、Draw Command 和缓存 |
| [Threaded Rendering](https://dev.epicgames.com/documentation/unreal-engine/threaded-rendering-in-unreal-engine?application_version=5.8) | UE 5.8 | 理解线程数据所有权与竞争 |
| [Render Dependency Graph](https://dev.epicgames.com/documentation/unreal-engine/render-dependency-graph-in-unreal-engine?application_version=5.8) | UE 5.8 | 理解 Pass 和资源依赖 |
| [Nanite Virtualized Geometry Overview](https://dev.epicgames.com/documentation/unreal-engine/nanite-virtualized-geometry-in-unreal-engine?application_version=5.8) | UE 5.8 | 认识传统网格路径的适用边界 |
| [Viewport Modes](https://dev.epicgames.com/documentation/unreal-engine/viewport-modes-in-unreal-engine?application_version=5.8) | UE 5.8 | 对照 Lit、Unlit、Wireframe、Shader Complexity |
| [Graphics Programming Overview](https://dev.epicgames.com/documentation/unreal-engine/graphics-programming-overview-for-unreal-engine?application_version=5.8) | UE 5.8（部分命令说明保留历史内容） | 渲染入口与性能工具；不要据此判断当前 RHI 默认设置 |
| [FStaticMeshSceneProxy 构造函数 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStaticMeshSceneProxy/__ctor) | 打开时为 UE 5.8 | 代理构造与源码路径 |
| [FMeshBatch API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMeshBatch?application_version=5.8) | UE 5.8 | 网格批次的字段 |
| [FMeshDrawCommand API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Renderer/FMeshDrawCommand?application_version=5.8) | UE 5.8 | 绘制命令、绑定与提交 |

### 官方视频（推荐两段）

- [Refactoring the Mesh Drawing Pipeline — Unreal Fest Europe 2019](https://www.youtube.com/watch?v=UJ6f1pm_sdU) · [Epic 官方活动页（含视频入口和讲义）](https://www2.unrealengine.com/events/unreal-fest-europe-2019/refactoring-the-mesh-drawing-pipeline-for-unreal-engine-4-22?lang=fr)。Unreal Engine 官方频道，Nick Penwarden，2019-05-20，基于 UE 4.22。重点理解当年的架构调整与实例化、绘制组织的工程动机，不用 UE4 的具体实现代替 UE5.8 源码。
- [A Taste of Chocolate — Unreal Fest 2024](https://www.youtube.com/watch?v=WGv_BjxvJ8M) · [Epic Developer Community 官方演讲页](https://dev.epicgames.com/community/learning/talks-and-demos/Bd5J/a-taste-of-chocolate-adding-a-rendering-fast-path-without-breaking-unreal-engine-unreal-fest-2024)。Unreal Engine 官方频道，Grant Johnson（Creative Assembly），视频发布于 2024-07-25，官方课程目录标记 UE 5.4。结合大量网格组件的实际工程问题理解本课取舍。

视频核实说明：已核对两条官方频道的检索元数据与演讲描述，并打开官方活动/课程页；第一项活动页有对应的 YouTube 嵌入链接。第二项 EDC 页面正文读取受限，版本字段来自其公开索引。YouTube 直页未能成功读取，未试听/核实时长或分段，不提供未经核实的时间戳。

[返回课程目录](../README.md)

---

## UE_DAY 补充 · 图文及可交互实验（2026-12-17）

本课保留原有架构推导、源码阅读、两个 Cube 的 Blueprint 验证、实际工程思考与 Epic 视频，另外补充图 1 / 图 2 和单文件离线可交互实验。推荐继续参考 [Mesh Drawing Pipeline（UE 5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/mesh-drawing-pipeline-in-unreal-engine?application_version=5.8) 以及 [A Taste of Chocolate — Unreal Fest 2024](https://dev.epicgames.com/community/learning/talks-and-demos/Bd5J/a-taste-of-chocolate-adding-a-rendering-fast-path-without-breaking-unreal-engine-unreal-fest-2024)，后者是 Epic 官方演讲，但对应 UE 5.4 的工程案例，不是 UE 5.8 源码逐函数演示。

交互演示的“推进渲染阶段”只是为了帮助识别职责与数据流，不能表示各线程严格同步按按钮依次运行；真实 GPU 输出、缓存行为和手机性能需要 UE5.8 编辑器与设备测量。本次完成的是 GitHub 归档、链接检查和静态内容检查，未实测引擎。

[下一课](008-vertex-pixel-shader-draw-call-pso.md) · [课程目录](../README.md) · [独立进度](../../../ADVANCED_PROGRESS.md)
