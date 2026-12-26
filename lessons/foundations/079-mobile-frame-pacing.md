# 第 79 课 · 同样是 45 帧，为什么换块屏幕就顺了？

[目录](../README.md) · [上一课](078-frame-percentiles.md) · [离线实验](../../demos/advanced/079-mobile-frame-pacing.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

开发机把背包滑动限制到 45 FPS。统计曲线很平，测试机却有规律地一快一慢。两台机器一台在 90 Hz，另一台在 60 Hz。先假设 GPU 无限快，屏幕只能在固定节拍换图，这个现象还可能出现吗？

![固定刷新率下分配六个呈现间隔](../../assets/advanced/079-mobile-frame-pacing.svg)

## 一、把一秒拆成格子 · 15 分钟

90 Hz 的屏幕每 11.11 ms 有一次刷新机会。45 FPS 的目标间隔是 22.22 ms，正好占两格。在固定 60 Hz 下，目标间隔却是 1 又 1/3 格。若必须保持平均 45 FPS，整格安排就不能处处相等。

| 固定刷新率 | 目标 | 一种理想化的连续间隔 | 相邻新画面的等待 |
|---|---|---|---|
| 60 Hz | 30 FPS | 2、2、2 格 | 约 33.33 ms |
| 60 Hz | 45 FPS | 2、1、1 格 | 约 33.33、16.67、16.67 ms |
| 90 Hz | 45 FPS | 2、2、2 格 | 约 22.22 ms |
| 120 Hz | 40 FPS | 3、3、3 格 | 25 ms |

第二行的三张新图覆盖四个刷新周期，算出来仍是 45 FPS。它只是数学排布示例。真实系统可能改变屏幕模式、选另一个目标或受排队影响。可变刷新率还会改变前提。

## 二、哪些量由谁决定 · 15 分钟

~~~mermaid
flowchart TD
 A[用户档位] --> B[游戏的帧率请求]
 C[设备配置] --> D[平台节奏策略]
 B --> E[每帧实际计算和提交]
 D --> F[安排呈现]
 E --> F
 G[系统显示模式] --> H[可用刷新机会]
 F --> I[实际显示间隔]
 H --> I
~~~

第 54 课的 GetFrameRateLimit 给出用户设置。第 77 课考察 CPU、GPU 是否赶得上预算。这里关注提交后的间隔。限帧只能约束节奏，不能把一个需要 28 ms 的工作量稳定塞进 22.22 ms。

## 三、从控制台追到平台实现 · 15 分钟

在 Runtime/ApplicationCore/Public/GenericPlatform/GenericPlatformFramePacer.h 找 FGenericPlatformRHIFramePacer::SetFramePace，再全文搜索 r.SetFramePace 的注册点。记录平台别名解析后的实际实现，进入 Android 分支查支持档位、刷新率选择与 Swappy 相关调用。不要用通用实现推断所有 Android Vulkan 设备的行为。

在支持控制台的独立 Development 测试包中先记下原始档位，再尝试以下两次独立测试，分别重跑相同滑动路径。

~~~text
r.SetFramePace 30
r.SetFramePace 45
~~~

查看控制台反馈和设备最终显示模式。若不支持 45，把该组记为未生效，不能按 45 解释结果。还要记录用户帧率限制、其他上限和省电模式，避免低一层的限制一直盖住实验。结束后恢复原设置并重启核对。

## 四、做一个有反例的验收 · 20 分钟

打开[交互实验](../../demos/advanced/079-mobile-frame-pacing.html)，分别试 60/45、90/45、120/45、120/40。注意更高的刷新率也未必恰好整除目标。模型按理想期限向上取整，展示前六次间隔。

真机按同一脚本连续滑动，保留游戏帧时间与设备呈现记录，分别统计 16.7、22.2、33.3 ms 附近的间隔数量。若只能拿到引擎轨道，明确标注显示间隔未测。先冷机运行，再稳定运行一段时间复测，检查温度、刷新模式和 GPU 工作量是否变化。

帧节奏稳定后，再反复开关背包。有时画面没问题，内存却一轮比一轮高。下一课先分清内存数字的口径。

## 资料与验证范围

[移动设备帧节奏](https://dev.epicgames.com/documentation/unreal-engine/frame-pacing-for-mobile-devices-in-unreal-engine) · [通用帧节奏实现](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/ApplicationCore/FGenericPlatformRHIFramePacer/SetFramePace)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 关掉背包，内存为什么没回到原点？](080-llm-memory-tags.md) · [返回目录](../README.md)
