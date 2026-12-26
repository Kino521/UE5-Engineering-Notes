# 第 121 课 · 着色器已经打进包，怎样把第一次绘制的等待提前？

[目录](../README.md) · [上一课](120-pso-precache-validation.md) · [离线实验](../../demos/advanced/121-shader-compilation-pso.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

回到最开始那只宝箱。大厅、雨天地牢和背包预览用的是同一份模型。大厅很顺，预览第一次打开却卡住。第 120 课确认其中一个目标组合没有被预缓存覆盖。现在我们要把一次玩家走过的绘制路径，变成下一次构建可以利用的输入。

![六个目标状态有几个及时可用？](../../assets/advanced/121-shader-compilation-pso.svg)

## 一、先把四种“缓存”放回原位 · 15 分钟

| 所在阶段 | 记录或产物 | 首先检查什么 |
|---|---|---|
| 着色器开发与 Cook | DDC 和材质 Shader Map | 目标组合是否成功产生 |
| 游戏交付 | Cooked Shader 代码 | 对应平台的代码是否可访问 |
| 提前准备 | 自动 PSO 收集或随包 PSO 描述 | 是否覆盖实际绘制状态 |
| 设备执行 | RHI 和驱动准备的管线 | 第一次需要前是否就绪 |

Shader Compilation 把所需程序准备成目标平台可使用的代码。图形 PSO 还包括第 119 课的顶点输入、渲染目标和固定状态。已知一份 PSO 描述，也不等于另一台设备可以直接复用本机驱动生成的结果。采集路线应按 RHI、Shader Format 和实际渲染路径区分。

## 二、把运行记录变成 Cook 输入 · 20 分钟

按 Epic 的 Bundled PSO 指南核对当前分支支持的平台、共享着色器代码、稳定键和采集设置。在隔离测试构建里确认生成 .shk，保留原始构建号和符号。若自动预缓存与手工采集并用，要记录本分支是否排除了已预缓存的条目，不能用记录数反推所有运行过的绘制。

~~~mermaid
flowchart TD
 A[目标平台首次 Cook] --> B[保留稳定键 shk]
 A --> C[运行采集包]
 C --> D[记录实际 PSO]
 B --> E[expand 匹配稳定键]
 D --> E
 E --> F[稳定记录 spc]
 F --> G[再次 Cook 并检查随包缓存]
 G --> H[目标设备回放同一路线]
~~~

启动采集包时按目标平台传入 -logPSO。运行冷开大厅、首次开预览、雨天和画质切换。检查记录写出日志并收集 .rec.upipelinecache。把同一采集构建对应的 Metadata/PipelineCaches 下的 .shk 一起放入专用目录。不要混入另一平台或无关构建的记录。

下面是 Windows 主机上的命令形式。BagGame 是教学项目，FORMAT 要替换成实际 Cook 日志中的 Shader Format，不能把 ASTC 纹理格式直接填进去。

~~~bat
Engine\Binaries\Win64\UnrealEditor-Cmd.exe "D:\Lab\BagGame.uproject" ^
 -run=ShaderPipelineCacheTools expand ^
 D:\LabPSO\*.rec.upipelinecache D:\LabPSO\*.shk ^
 D:\LabPSO\Lab_BagGame_FORMAT.spc
~~~

核对 expand 处理的记录数与未匹配项。按本分支 Cooker 的文件名匹配规则，将 .spc 放进项目 Build/目标平台/PipelineCaches，重新 Cook，检查 build 步骤、产物和运行时打开日志。文件存在只能说明某一步产出了东西。

## 三、在源码里找到三个交接点 · 15 分钟

1. 搜 UShaderPipelineCacheToolsCommandlet 的 expand 和 build 分支。对比从采集信息生成稳定记录，以及用新 Cook 的键恢复当前可用描述的过程。
2. 在 Runtime/RenderCore 下读 FShaderPipelineCache 的打开、批处理与剩余任务统计。在 Runtime/RHI 下查 FPipelineFileCacheManager 和 PipelineStateCache。区分文件被发现、请求被安排和管线已能使用。
3. 回到第 120 课的验证日志，查同一视图、同一材质和同一目标格式是否仍有遗漏或迟到。若提前编译时间增加，记录启动等待与峰值内存，不能只报游戏内尖峰消失。

## 四、按玩家走过的路径验收 · 15 分钟

打开[交互实验](../../demos/advanced/121-shader-compilation-pso.html)，固定预期六个唯一状态。先让采集只走四个，再模拟一个稳定键无法映射、一个创建迟到。按“实际需要、已记录、已映射、及时就绪”逐层核对。实验假设只有这一种准备来源，实际汇总时还要合并自动准备的覆盖并去重。

用独立测试环境对比基础包和带补充缓存的包。记录设备、驱动、冷热条件和预览完整显示时间。避免把上一次运行留下的驱动缓存当作新包的收益。若没有真实设备和对应 Cook 产物，只能验证流程与模型。

**接到第 122 课**　假设现在已经有了正确的着色器、完整的管线描述和准备好的绘制命令。Renderer 应该直接操作 VkDevice 吗？下一课沿同一份工作进入 RHI，看看引擎怎样把平台差异留给后端。

## 资料与验证范围

[着色器编译](https://dev.epicgames.com/documentation/unreal-engine/shader-development-in-unreal-engine) · [PSO 预缓存](https://dev.epicgames.com/documentation/unreal-engine/pso-precaching-for-unreal-engine) · [手工构建随包 PSO 缓存](https://dev.epicgames.com/documentation/unreal-engine/manually-creating-bundled-pso-caches-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · RHI 与 Vulkan](../rendering/122-rhi-vulkan.md) · [返回目录](../README.md)
