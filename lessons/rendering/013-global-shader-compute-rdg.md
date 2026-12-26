# 第 13 课 · Global Shader 与 RDG Compute Pass：为什么不把所有 GPU 计算都塞进 Material？

> **开放式 UE5 源码进阶 · 第 13 课新编衔接讲义（非原历史讲义恢复）** · UE 5.8 · 建议学习时间 80–90 分钟  
> **归档边界**：经过旧 Git 仓库、现有索引和可检索历史对话核对，尚未发现原第 13 课的真实标题、完整正文或准确课纲。因此本文是接续第 11 课 RHI、第 12 课 RDG **新编的课程**，不声称恢复了历史第 13 课，也不对应 UE_DAY 50 天体系的 Day013（Subsystem）。文中的代码是源码阅读/教学节选，未在 UE 5.8 或 Android 真机编译实测。

[上一课：RDG](012-rdg-render-dependency-graph.md) · [离线互动实验：工作组和资源依赖](../../demos/advanced/013-global-shader-dispatch-lab.html) · [课程目录](../README.md)

**今天只带走一个核心概念：Global Shader 是能够脱离某个物体材质运行的 GPU 程序；RDG 负责让这个程序所读写的资源和 Pass 与整帧渲染正确衔接。**

![图 13-1：Material Shader 与 Global Shader 的职责对照](../../assets/advanced/013-material-vs-global-shader.svg)

*图 13-1 · 自绘教学示意，不是 UE5 编辑器截图。*

## 一、先从一个只想修改纹理的需求开始

假设我们制作一张 1024×1024 的战斗热力图。角色受伤时更新热力纹理，随后多个特效、UI 面板都可以采样它。

最容易想到的办法是：做一个材质，把伤害数据和纹理采样接到 Base Color，然后显示在一个平面上。但现在增加了三个条件：

1. 这张纹理需要作为**计算结果**，不只是绘制某个表面的颜色。
2. 后续多个渲染 Pass 都要读取它。
3. 数据更新是独立操作，不应该依赖“这次有没有画某个三角形”。

如果把所有任务塞进 Actor 的材质，问题会逐渐出现：数据生产和表面展示绑死；GPU 计算任务需要被人为塞进一个网格绘制；它的输入、输出和生命周期也很难单独讨论。

**为什么引擎要划分不同 Shader 类型？** 因为“给可见物体着色”和“让 GPU 处理一批数据”原本就不是同一个需求。

UE5.8 官方 Adding Global Shaders 文档明确说明：Global Shader 不通过 Material Editor 创建，可用于自定义后处理、Compute Dispatch 等不需要绑定特定材质或网格的功能。

## 二、如果没有 Compute Shader，会付出什么代价？

第 8 课学过传统图形管线：

~~~text
顶点数据 → Vertex Shader → 光栅化 → Pixel Shader → 渲染目标
~~~

但计算热力图时，我们不需要三角形。真正的问题是：给每个像素分派一个 GPU 工作位置，读取旧值并生成新值。

~~~text
热力图输入纹理（读 SRV）
           ↓
Compute Shader（大量并行线程）
           ↓
热力图输出纹理（写 UAV）
~~~

**好处**：计算不必围绕一个可见 Mesh；结果纹理可以被后续多个 Pass 重用。**代价**：程序员必须处理线程布局、访问越界、资源读写声明、格式兼容、生命周期和平台限制。

这不代表 Compute 一定比 Material 快。对于非常简单的整屏视觉效果，Render Target + Material 往往更易开发。选哪一条路，应从**数据需要被谁消费、结果存活多久、是否确实需要 UAV 写入、测得的 GPU 成本如何**来判断。

## 三、一个小数学题：17×10 像素，8×8 工作组

先看一个 Compute Shader 常用声明：

~~~hlsl
// 仅用于理解工作组与索引的简化片段
[numthreads(8, 8, 1)]
void MainCS(uint3 ID : SV_DispatchThreadID)
{
    if (ID.x >= Width || ID.y >= Height)
        return; // 尾部线程必须避免越界
    // 输入读取与输出写入留给实际 Shader 实现
}
~~~

一个工作组负责 8×8=64 个线程。目标是 17×10：

\[
Groups_X=\lceil17/8\rceil=3,\qquad Groups_Y=\lceil10/8\rceil=2
\]

共调度 3×2×64=384 个线程，真正有像素位置的只有 170 个，多出来的 214 个必须跳过写入。

![图 13-2：17×10 的纹理如何被 8×8 工作组覆盖](../../assets/advanced/013-compute-groups-bounds.svg)

*图 13-2 · 绿色是有效的目标位置，灰色是多余线程；GPU 实际执行顺序不由图示保证。*

在 [离线交互实验](../../demos/advanced/013-global-shader-dispatch-lab.html) 中改变宽高和工作组大小，先计算组数，再验证。

**反例实验**：关掉“边界检查”。结果并不一定马上崩溃，但这已经让线程有机会访问合法纹理之外的逻辑索引。遇到移动端随机黑块，不应把“PC 上没出现”当作边界代码正确的证明。

## 四、UE 怎样把它和第 12 课的 RDG 连起来？

第 11 课 RHI 解决“如何把命令交给 D3D12、Vulkan、Metal”；第 12 课 RDG 解决“哪些 Pass 读写哪些资源”。本课要加上“具体 GPU 算法是什么”。

~~~mermaid
flowchart TD
    A["计算需求：更新热力图"] --> B["FGlobalShader：定义可编译 Shader 类型"]
    A --> C["FRDGBuilder：创建或引用输入/输出"]
    B --> D["GetGlobalShaderMap / TShaderMapRef"]
    C --> E["FParameters：SRV 与 UAV 依赖"]
    D --> F["FComputeShaderUtils::AddPass"]
    E --> F
    F --> G["RDG：依赖、状态、生命周期"]
    G --> H["RHI 命令"]
    H --> I["Vulkan / D3D12 / Metal → GPU"]
~~~

这张图是职责关系，**不是固定线程上的完整逐函数调用栈**。

为什么 Shader 的参数必须告诉 RDG 自己要读哪个 SRV、写哪个 UAV？因为 RDG 不能靠猜测正确处理 Barrier、资源生命周期与 Pass 依赖。如果只在执行 Lambda 里偷偷使用一个 RDG 不知道的资源，可能破坏图的依赖分析。

下面只看 UE5.8 官方文档中出现的接口形状，不展示完整插件代码：

~~~cpp
SHADER_PARAMETER_RDG_TEXTURE_SRV(Texture2D, InputSRV)
SHADER_PARAMETER_RDG_TEXTURE_UAV(RWTexture2D, OutputUAV)

// 以下为参数调用的语义示意，并非完整编译单元：
FComputeShaderUtils::AddPass(
    GraphBuilder, RDG_EVENT_NAME("Heatmap"),
    ComputeShader, PassParameters, GroupCount);
~~~

实际项目还需要合法的 Shader 参数结构、FGlobalShader 派生类、IMPLEMENT_GLOBAL_SHADER、Shader 文件目录映射、模块依赖和正确的调用时机，不要把这几行直接粘贴为可运行插件。

## 五、最容易误判的失败：AddPass 成功但没有输出

你创建了一个 RDG Pass，写入临时纹理 T，但是后面**没有任何使用 T 的 Pass**，也没有其它必须保留的副作用。

站在函数调用层面看，AddPass 确实调用了；站在 RDG 全局图的视角看，结果无人使用，Pass 便可能被 Cull（裁剪）。

所以：

- **AddPass 返回，不等于 GPU 一定执行了这段计算。**
- **临时 FRDGTexture 的地址，不是下一帧可以保存在 UObject 中长期使用的纹理。**
- **输出需要被后续 Pass 明确消费，或按合法机制导出/保持资源生命周期。**

这正是 RDG 的架构取舍：允许全局优化，同时要求调用者明确表达依赖和结果的归属。

| 出现什么问题 | 首先找哪项证据 | 不要立刻做什么 |
| --- | --- | --- |
| 图像全黑 | Output 是否真正被消费，Pass 是否被 Cull | 立即修改一大段 HLSL |
| 边缘像素异常 | ThreadID 是否越界，GroupCount 是否取上整 | 认定 GPU 驱动坏了 |
| PC 正常、Android 异常 | Shader Platform、UAV Format、Feature Level、编译结果 | 认定 Vulkan 天生不支持计算 |
| 第一次效果出现时卡顿 | Shader/PSO 准备、资源创建、GPU Pass 时间 | 用帧率下结论说 Compute 太慢 |

## 六、Blueprint 实践：先理解“产出一张纹理”是什么意思

为了避免一上来写上百行 Shader 插件，先用 Blueprint 验证“GPU 输出有独立生产者和消费者”。**这个实验不是 Global Shader Compute Dispatch，不能冒称验证了 FComputeShaderUtils::AddPass。**

在独立 UE5.8 空白工程中：

1. 创建 Unlit Material **M_HeatLab**，用 UV、渐变或一个颜色参数驱动 Emissive。
2. 创建 Texture Render Target 2D **RT_HeatLab**，先设置 256×256。
3. 在 BP_HeatLabController 中使用 **Draw Material to Render Target**，把材质画进 RT_HeatLab。
4. 使用另一个材质或 UI 显示 RT_HeatLab，观察结果。
5. **对照组**：不执行 Draw Material to Render Target，只改变材质参数，比较结果纹理是否被实际刷新。

预期：创建材质、改变参数不等于已经向目标 RT 写入新内容；需要有效的绘制工作及后续消费者。该实验帮助确认“数据生产”和“显示”的分工，再阅读 Global Shader 源码。

## 七、源码精读：今天只找四个入口

| 对象 | UE5.8 源码位置 / API | 观察什么 |
| --- | --- | --- |
| FGlobalShader | RenderCore/Public/GlobalShader.h | 为什么它不属于某个 UMaterial |
| GetGlobalShaderMap / TShaderMapRef | GlobalShader / Shader Development 文档入口 | 如何拿到适合当前 Shader Platform 的编译结果 |
| FComputeShaderUtils::AddPass | RenderCore/Public/RenderGraphUtils.h | Shader、参数结构和 GroupCount 如何被组织到一项工作 |
| FRDGBuilder | RenderCore/Public/RenderGraphBuilder.h | 为什么 Pass 先记录到图里，之后才统一编排 |

建议先在 IDE 看头文件及其真实调用者，再沿 RDG 文档中的 Generate Mips Compute 示例理解 Shader 参数结构。**本课已核对公开文档，不等于已核对所有私有函数实现，也未完成编译验证。**

## 八、Android Vulkan 工程场景

假设热力图在 Windows 中正常，在 Android Vulkan 上偶尔旧帧或全黑。

调试时不要从 Actor 一路漫无目的地找。分四层留证据：

**调用**：确实产生了新的计算请求吗？**RDG**：输出被消费了吗？**Shader**：平台代码和资源格式正确吗？**RHI/GPU**：GPU Pass 执行了吗，出现格式或资源状态异常了吗？

如果问题在读取结果到 CPU 才出现卡顿，就不要继续堆 Compute 优化了——**下一课要讲数据怎样从 GPU 回到 CPU，以及为何它会迫使流水线等待。**

## 九、复盘题

1. Material Shader 和 Global Shader 的工程责任有什么不同？
2. 17×10、8×8 工作组需要多少线程，为什么需要边界判断？
3. 哪些条件下 RDG 会考虑裁剪一个 Compute Pass？
4. 为什么不能把临时 RDG Texture 指针长期保存在 UObject？
5. FGlobalShader、RDG 和 RHI 分别负责什么？
6. 什么情况下继续用 Material + RenderTarget 反而比单独写 Compute Shader 更合理？

<details><summary>提示</summary>

先想清楚“要生产数据，还是展示表面”，再回答谁拥有资源、谁消费输出、什么时刻必须同步。性能结论由真实测量而非 API 名字决定。

</details>

## 今日 UE 5.8 官方资料

- [Adding Global Shaders — Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/adding-global-shaders-to-unreal-engine?application_version=5.8)：讲解全局 Shader、Shader 文件和自定义 Pass；文中有历史 API 示例，不能全部无改动用于新 RDG 代码。
- [Render Dependency Graph — Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/render-dependency-graph-in-unreal-engine?application_version=5.8)：重点读 Compute Mip Generation 和 Shader/Pass Parameters。
- [FGlobalShader — UE5.8 C++ API](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RenderCore/FGlobalShader?application_version=5.8)
- [FComputeShaderUtils::AddPass — UE5.8 C++ API](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RenderCore/FComputeShaderUtils__AddPass?application_version=5.8)

**相关 Epic / Unreal Engine 官方视频：** [The Bright Future of Mobile Ray Tracing in Unreal Engine — Unreal Fest 2023](https://dev.epicgames.com/community/learning/tutorials/Jp4l/the-bright-future-of-mobile-ray-tracing-in-unreal-engine-unreal-fest-2023)。这是 Epic Developer Community 所收录的 Unreal Fest 演讲，介绍 Android Vulkan / Snapdragon 上的 Compute 优化。**它是最接近本课移动端 Compute 场景、能够核实的官方视频，不是专讲 UE5.8 FGlobalShader + RDG AddPass 的视频**；相关 C++ 接口以本节 UE5.8 文档为准。

**下一课（新编衔接稿）：** GPU 已经算出一张纹理，为什么 Read Render Target Pixel 只读一个点也可能造成卡顿？

[下一课 · 第 14 课](014-gpu-readback-sync-async.md)
