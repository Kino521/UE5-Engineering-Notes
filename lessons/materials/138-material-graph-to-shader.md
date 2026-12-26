# 第138课 · M04：一根材质连线，怎样变成 Shader 里的计算？

[材质十二课](MATERIAL_SERIES.md) · [上一课 M03：材质与光照](137-material-lighting-and-reflections.md)

UE5.8 · 2026-12-24 · 85 分钟主动学习（编译、Cook 等待另计）

## 展厅的灯牌需要一个亮度旋钮（10分钟）

上一课，我们关掉展厅主灯，发现黄铜变暗，但材质参数没有改变。今天展厅需要一块自己发光的标牌：玩家转动旋钮，亮度从 0 到 1。先不用灯光，做一个 Unlit 材质，将线性 RGB (0.8, 0.5, 0.1) 乘以一个亮度值，接到 Emissive Color。

先手算：亮度是 0.25、0.5、1 时，结果分别是什么？如果把乘法节点复制十份，但只有一份连到 Emissive，GPU 会执行十份吗？如果游戏每秒改六十次亮度，是否需要每秒启动六十次编译器？

**核心概念：材质图是一种声明式的着色程序描述；引擎在编译阶段把依赖图翻译成可供目标渲染路径使用的程序，而运行阶段主要使用已编译程序和数据。** 不是每个像素在 CPU 上逐个执行 UObject 节点。

![图1：颜色乘法从材质图到 GPU；自绘示意](138-graph-to-shader.svg)

图1 上半部的两根连线表示值依赖，不表示蓝图式执行顺序。下半部是编译与执行的边界。色块非真实 UE 截图，流程非精确调用栈。

## 如果你来写材质系统（15分钟）

第135课把几何和材质绑定分开，第136、137课把表面属性和光照分开。现在需要让美术能够定义自己的表面公式。最简单的方案是固定 C++ 枚举：红色、金属、玻璃。但每出现一种特殊效果就要重编引擎。如果改成每像素在 CPU 解释图，再上传结果，既无法有效利用 GPU 并行，又引入大量 CPU/GPU 数据传输。让每位美术手写不同平台 shader，则把类型检查、平台适配与渲染 Pass 接口的负担交给作者。

因此提供一个图作为前端：节点表达操作，连线表达生产者与消费者，根节点声明所需输出。编译器理解类型、选择有效依赖，将逻辑降低为更适合分析和翻译的中间表示（IR），最后与引擎的 shader 模板及目标编译环境结合。传统翻译路径和 MIR 路径可能并存；本课只沿公开 5.8 MIR API 观察，不断言所有项目默认使用 MIR。

手算答案（线性数据，不是截图 RGB）：

| Gain | Tint × Gain |
| --- | --- |
| 0 | (0, 0, 0) |
| 0.25 | (0.2, 0.125, 0.025) |
| 0.5 | (0.4, 0.25, 0.05) |
| 1 | (0.8, 0.5, 0.1) |

标量乘向量是逐分量计算。两个不匹配的多分量向量则需要按规则显式处理，例如 ComponentMask 或 AppendVector。编辑器的连线有输出索引和通道信息，不只是一个 UObject 指针。

用 C++ 的编译思想类比：函数源码里写了 a*b，并不保证机器码恰好有一条乘法。如果两者都是常量，编译器可能折叠；若某个值对整次绘制不变，某些计算可能移到 uniform 求值；如果表达式不影响任何活动输出，就可能不参与最终程序。这里的优化例子是通用原理，具体 UE 结果需观察。即使连接两个相同表达式，也不能承诺公共子表达式一定被合并。材质图节点数、HLSL 行数、平台指令数、GPU 时间是四个不同的指标。

## 从一根线追到 MIR（25分钟）

5.8 公开 API 显示 UMaterialExpressionMultiply 继承 UMaterialExpression，输入 A、B 为 FExpressionInput，未连接时各有 ConstA、ConstB 默认值。Build(MIR::FEmitter&) 是一个生成材质中间表示的入口；编译期进行语义检查并发出 IR 值，不是执行像素的函数。

用如下教学 IR 表达图（不是 UE MIR 文本转储格式）：

~~~text
v0 : float3 = parameter(Tint)
v1 : float  = parameter(Gain)
v2 : float3 = mul(v0, v1)
output Emissive = v2
~~~

如果把 Gain 从参数改成常量 0.5，图的编译输入发生变化。如果只在 MID 写入已有的 Gain 参数值，表达式结构不变。将一个未连接的 Texture Sample 放在画布上，不等于它必然产生一次 GPU 纹理采样；应先看它是否属于活动输出的依赖，再看具体 Pass 及优化结果。

~~~mermaid
flowchart TD
    A["UMaterial：根属性与表达式图"] --> B["依赖 / 类型 / 输出分析"]
    B --> C["MIR Build：发出 IR 值"]
    C --> D["IR module"]
    D --> E["IRToHLSLTranslation：模板参数与环境"]
    E --> F["材质 HLSL + Pass / Vertex Factory"]
    F --> G["目标平台 Shader 编译"]
    G --> H["Shader Map / Cook 后的制品"]
    P["运行时参数数据（如 MID）"] --> I["绘制时绑定与执行"]
    H --> I
    I --> J["GPU 输出"]
~~~

图2：以 MIR 路径为例的职责图；其他翻译路径和缓存命中省略。UE 的 Shader Development 文档解释了材质 Shader Map、Pass 和 Vertex Factory 的组合。这也说明一个材质不等于一个 Pixel Shader，更不等于一个 PSO。PSO 还包含对应的管线状态；第一次创建 PSO 的卡顿与材质图翻译并非同一件事。

### 本地源码断点路线

以下路径相对于 Engine/。前三类接口和翻译 Run 的文件位置已通过 5.8 API 核对；其他项为本地阅读导航，不代表已读取授权源码。

| 文件 | 入口与观察目标 |
| --- | --- |
| Source/Runtime/Engine/Public/Materials/MaterialExpressionMultiply.h | UMaterialExpressionMultiply；A、B、ConstA、ConstB |
| Source/Runtime/Engine/Private/Materials/MaterialExpressionsToMIR.cpp | UMaterialExpressionMultiply::Build；跟踪输入、输出类型及 emitter 调用 |
| Source/Runtime/Engine/Public/Materials/MaterialIREmitter.h；Private/Materials/MaterialIREmitter.cpp（同 Engine 模块） | MIR::FEmitter；从 Build 跟入实际乘法发射函数，不猜私有签名 |
| Source/Runtime/Engine/Public/Materials/MaterialIRToHLSLTranslator.h；Private/Materials/MaterialIRToHLSLTranslator.cpp（同 Engine 模块） | FMaterialIRToHLSLTranslation::Run；观察 Module、OutShaderParameters、OutEnvironment |
| Source/Runtime/Engine/Private/Materials/MaterialExpressions.cpp；HLSLMaterialTranslator.cpp（同目录，按分支搜索） | Compile / FMaterialCompiler 传统翻译入口；5.8 Multiply::Compile 单页未能访问，需本地确认 |
| Source/Runtime/Engine/Private/Materials/MaterialShared.cpp；Source/Runtime/Engine/Public/MaterialShared.h | FMaterial / FMaterialShaderMap，目标与缓存标识；实际方法以本地源码为准 |
| Source/Runtime/Engine/Private/ShaderCompiler/ShaderCompiler.cpp；Source/Programs/ShaderCompileWorker/ | 编译任务和 worker，观察排队与完成 |
| Shaders/Private/MaterialTemplate.ush；BasePassPixelShader.usf | 模板与实际 Pass 消费的属性；若名称有调整，按 GetMaterialEmissive 搜索 |

FMaterialIRToHLSLTranslation::Run 的公开说明明确指出它填充模板参数并设置 shader 编译环境。生成的 HLSL 不是 GPU 最终机器指令。目标平台编译可能产生 DXIL 或 SPIR-V 等中间/目标格式，驱动和管线创建还有自己的职责。不能把编辑器 HLSL 面板当成 Android GPU 反汇编。

有源码编辑器时，在 Build 与 Run 下断点，修改有效图并 Apply。如果断点未命中，先检查调试符号、缓存、实际编译器路径与版本配置，不能据此断言 MIR 已启用或失效。对传统路径另设 Compile 入口。不要为单次实验全局删除共享 DDC；先用新的教学材质、修改真正影响输出的节点来触发编译。若只有 Launcher 编辑器，可完成下一节面板实验，不声称验证了私有调用栈。

## 亲手做编译和运行的对照（25分钟）

在独立 MaterialLab 工程创建 M_Mul138；用普通 Surface / Opaque / Unlit（非 Substrate 教学路径），固定相机、曝光、后处理，使用一个平面或立方体。若启用 Substrate，另建支持传统教学路径的项目或记录差异。不要改商业工程。

1. 右键放 Vector Parameter，命名 Tint，默认线性 (0.8,0.5,0.1,1)，使用 RGB 输出；放 Scalar Parameter，命名 Gain，默认 0.5。两者分别连接 Multiply A/B，输出接 Emissive Color。Apply 并保存。图1 上部就是连线位置示意。
2. 打开 Material Editor 的 Window → Shader Code，选择实际桌面目标 HLSL（例如 DirectX SM6）；开启 Stats 和 Platform Stats。5.8 官方 UI 文档说明代码面板只读。先等待编译完成，再记录当前平台、质量等级、Pass、统计和代码片段。寻找 Emissive 求值、参数读取及 uniform 相关代码；不要假定文本一定出现 Tint、Gain 或独立乘号。
3. 在关卡创建两个同材质组件 A/B。Level Blueprint 选中 A 创建引用，取 Static Mesh Component，BeginPlay 调 Create Dynamic Material Instance（Element Index=0），保存返回值为 MID_A。按键 1 和 2 分别在 MID_A 调 Set Scalar Parameter Value（Parameter Name=Gain，Value=0.25 或 1）；B 不创建 MID，保持 0.5。PIE 中给视口输入焦点。检查 A 变化、B 不变，日志记录按键时间和参数；不每帧 Create MID。此处复用 EX01 的实例方式，不提前展开 M05–M08。
4. 退出 PIE，复制母材质为 M_Const138，将 Tint 和 Gain 都替换为 Constant3Vector 与 Constant（相同数值）。对比生成 HLSL、可用统计与输出；可能被折叠或提前求值。若结果代码仍复杂，查模板/Pass/uniform，不从节点数推断。
5. 再复制 M_Mul138，加一个完全不连接根属性的 Multiply 和 Texture Sample（选择有效测试贴图）；与基准比较同平台同 Pass 的采样与指令统计。不要用资产引用大小变化代替 GPU 采样证据。最后将 Texture Sample 的 RGB 真正连接 Multiply A，使用同一测试贴图，重新 Apply；观察 HLSL 与统计的实际变化。
6. Android 目标已配置时，在 Platform Stats 选择实际 Vulkan ES3.1 或项目使用的支持目标，记录是否可获得离线统计；按官方说明 Android 统计可能需要配置 Mali Offline Compiler。缺工具就记为不可用。Cook Development 包，确保材质通过地图或明确引用纳入 Cook。不要改生产配置或在手机上尝试动态编译任意新材质图。

| 轮次 | 唯一主动修改 | 预期 / 反例检查 |
| --- | --- | --- |
| A | 参数版初始 | 基线输出约 (0.4,0.25,0.05) 的线性 Emissive，最终屏幕 RGB 不必相同 |
| B | MID Gain 0.25 / 1 | A 变暗/变亮，B 不变；普通值修改不要求新增静态 shader 变体，首次 PSO/加载需区分 |
| C | 同值常量版 | 同等场景下外观应近似相同；检查折叠/提前求值，不保证具体指令差 |
| D | 画布上未连接的节点 | 活动输出不应改变；若统计变，先检查目标、编译完成、Pass、图是否真未连接 |
| E | 实际连接贴图 | 依赖图改变；若无预期采样或外观差，检查根连接、常量折叠、默认值和实际采样结果 |
| F | 同资产 Android | 正确参数及可见输出应一致于语义，精度/映射可有差异；记录目标 Shader 和设备 |

若 B 同时变化，检查是否共享 MID 或实际上修改了资产。若值变化但屏幕不变，排查参数拼写、有效材质槽、曝光、颜色饱和和渲染更新。若 B 出现编译任务，先检查是否有其他材质、缓存、预览或首次加载任务，不能把日志相关性当成 MID 触发编译的因果证明。每轮保持目标、质量、Pass 一致；不要将不同平台的指令数直接当作速度倍数。

<details>
<summary>最小 C++ 对照：不是 shader 编译器</summary>

以下放在测试 Actor .cpp，传入已由组件 CreateDynamicMaterialInstance 创建并持有的 MID。只在 Game Thread 调用。日志中的期望值是 CPU 手算，不是 GPU 读取；需要 GPU 捕获或独立输出证据验证。

~~~cpp
#include "CoreMinimal.h"
#include "Materials/MaterialInstanceDynamic.h"

static void SetGain138(UMaterialInstanceDynamic* MID, float Gain)
{
    check(IsInGameThread());
    if (!IsValid(MID)) return;
    MID->SetScalarParameterValue(FName(TEXT("Gain")), Gain);
    UE_LOG(LogTemp, Display,
        TEXT("M04 MID=%s gain=%g expected=(%g,%g,%g)"),
        *MID->GetName(), Gain, .8f*Gain, .5f*Gain, .1f*Gain);
}
~~~

该片段未编译；实际参数若已修改 Tint，应以当前 Tint 为手算输入。Blueprint 方式足以完成实验。

</details>

## 手机排错和性能边界（5分钟）

预览正常不代表 Android shader 一定存在。先验证实际组件材质与参数，再查 Cook 日志、目标 Shader Format、编译失败及 fallback、材质使用标志与实际渲染路径；不要仅凭 Pak 里有 uasset 就断言 shader 已准备好。首次启动卡顿需要分开记录资产 I/O、Shader/PSO 准备、Game Thread 和 GPU 稳定帧。用 Unreal Insights 可用轨迹和自己的测试日志定位时间区间，GPU 实际成本以目标设备捕获/计时为准。UI 材质与 Surface 的输出接口也不同，M11 再研究 Slate 与材质域；本课仅使用 Surface Unlit。Shader 变体数量、静态参数与缓存代价留给 M08。

## 复盘（5分钟）

- 为什么 Multiply 是 UObject 节点，但 GPU 不逐像素调用它的 C++ Build？
- 什么是值依赖？为什么未连接节点不能直接计为 shader 指令？
- HLSL、Shader Map、PSO 三者的边界是什么？
- 如何用 A/B 实验区分运行时参数改变和图结构改变？
- 如果桌面可用而 Android 变成默认材质，先收集哪三项证据？

验收：A/B/C/D/E 至少记录参数、编译完成状态、同目标同 Pass 统计或 HLSL 摘录及截图；本地源码断点或不可用说明；Android 实验单独记录。未做实验不能标记掌握。下一课 M05：每种表面复制一份材质，改一次磨损效果要改几处？从编译逻辑复用进入材质实例与继承。

<details>
<summary>官方文档、API、视频及验证边界（2026-12-24）</summary>

- [UE5.8 Material Editor UI](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-material-editor-ui?application_version=5.8)：Shader Code、Stats、Platform Stats。
- [UE5.8 Math Material Expressions](https://dev.epicgames.com/documentation/unreal-engine/math-material-expressions-in-unreal-engine?application_version=5.8)：Multiply 的输入与运算规则。
- [UE5.8 UMaterialExpressionMultiply](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialExpressionMultiply?application_version=5.8)；[Build](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialExpressionMultiply/Build)：节点字段、Build 和文件位置。
- [UE5.8 FMaterialIRToHLSLTranslation::Run](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMaterialIRToHLSLTranslation/Run?application_version=5.8)：IR 到模板参数及编译环境。
- [UE5.8 Shader Development](https://dev.epicgames.com/documentation/unreal-engine/shader-development-in-unreal-engine?application_version=5.8)：材质 shader、Vertex Factory、Shader Map 与编译 worker。
- [Multiply Node · Material Editor Fundamentals for Game Development](https://dev.epicgames.com/community/learning/courses/pm/unreal-engine-material-editor-fundamentals-for-game-development/JZm/unreal-engine-multiply-node)：Epic Education and Training Staff，2021-04-01，UE4.25；直接对应本课乘法节点操作。已核实官方课程页面和主题，未完整播放视频；未找到高度相关的 5.8 MIR 源码专项官方视频，旧版界面与源码不可照搬。
- 5.8 Multiply::Compile 独立 API 本次无法访问；未将 5.5 路径当作已核实 5.8 实现。

图与 IR 为自绘/教学推导。未读取授权私有源码，未执行 UE 编辑器、C++、Android、GPU 捕获或 Insights 实验；用户掌握未确认。没有测量性能数字。

</details>

[课程目录](../README.md) · [下一课 · 第 139 课](139-material-instance-inheritance.md)
