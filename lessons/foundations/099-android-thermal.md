# 第 99 课 · 刚进游戏很流畅，十分钟后为什么开始掉帧？

[目录](../README.md) · [上一课](098-android-anr.md) · [离线实验](../../demos/advanced/099-android-thermal.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

同一台手机，同一个背包，刚开局滚动时 Game 只用 9 ms，过了一阵变成 15 ms。有人直接把报告标题写成“手机降频”。可是这十分钟里，缓存、可见物品、后台任务和系统显示模式也可能发生变化。我们先设计一组能推翻这个解释的实验。

![升温立即减负，降温观察后恢复](../../assets/advanced/099-android-thermal.svg)

## 一、让设备和工作量都留下记录 · 15 分钟

准备固定角色位置、固定物品集合、同一段滚动脚本。每轮记录设备代号、构建、屏幕模式、亮度、充电状态、环境条件、活动 Profile 和帧率上限。不同测试尽量从相近热状态开始。不要用持续加压或禁用系统保护来制造样本。

| 观察 | 值得验证的解释 |
|---|---|
| 每轮绑定行数也在增加 | 先查重复订阅、控件复用和资源积累 |
| 工作量近似不变，热状态升高，多个任务变慢 | 结合调度、频率和 GPU 轨道验证热限制 |
| 帧间隔突然稳定成另一个档位 | 复查刷新模式和平台节奏策略 |
| 停止操作后仍大量刷新 | 查定时器、动画与后台任务 |

## 二、读一个有明确语义的信号 · 15 分钟

Android 的 PowerManager.getCurrentThermalStatus 从 API 29 起可用。它报告设备热限制状态，单位不是摄氏度，也不能据此反推 GPU 温度。下面的 Java 方法假设编译平台包含相应 API，-1 是本课的未知值。

~~~java
static int readThermal(android.content.Context context) {
    if (context == null || android.os.Build.VERSION.SDK_INT < 29) {
        return -1;
    }
    android.os.PowerManager pm = (android.os.PowerManager)
        context.getSystemService(android.content.Context.POWER_SERVICE);
    return pm == null ? -1 : pm.getCurrentThermalStatus();
}
~~~

在 Android 的 PowerManager.java 搜 getCurrentThermalStatus 和热状态监听器。沿第 91 课查 JNI 描述符，再按第 92 课把整数状态和时间戳交给游戏线程。通过监听或低频采样记录，不要在每个图标的 Tick 中跨 JNI 查询。退出时解除注册。未知值单列，不计入正常样本。

## 三、为什么降档和恢复不共用一条线 · 15 分钟

假设背包背景粒子只有普通和精简两种模式。以 Android 的 MODERATE 及以上为触发精简的教学阈值，回落到 LIGHT 或 NONE 后持续三个有效采样才恢复。这里的降档只改变可选特效，不干预系统温控。

~~~mermaid
stateDiagram-v2
 [*] --> Normal
 Normal --> Reduced: 达到示例阈值
 Reduced --> Reduced: 再次升高或数据中断
 Reduced --> Observing: 第一次较低读数
 Observing --> Reduced: 状态回升或未知
 Observing --> Normal: 连续三次较低读数
~~~

若读数在两级之间反复跳变，每次立刻恢复高负载会导致画质来回抖动。加入恢复观察期可以减少切换，但恢复变慢。采样频率改变后，同样三次读数代表不同时间，生产实现宜按单调时间计算连续稳定时长。

## 四、同一段脚本跑两遍 · 20 分钟

打开[交互实验](../../demos/advanced/099-android-thermal.html)，先让系统进入精简模式，再分别输入两次和三次低状态，中间插入未知值。确认未知不会直接触发恢复。阈值和窗口是教学选择，不适用于所有机型。

在 UE 中从 FEngineLoop::Tick 追第 77 课的业务事件，用 Timing Insights 比较同一段脚本的前后窗口。对照每秒绑定次数、CPU 工作、GPU 时间、系统热状态和第 79 课的实际帧节奏。一次采用固定画质，一次只切换背景特效。若工作量或设备条件差异太大，保留记录并重新配对。下一课把这些证据整理成一次可重复的性能验收。

## 资料与验证范围

[Android PowerManager](https://developer.android.com/reference/android/os/PowerManager) · [热管理 API](https://developer.android.com/games/optimize/adpf/thermal) · [UE 平台性能工具](https://dev.epicgames.com/documentation/unreal-engine/profile-android-projects-with-platformnative-tools)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 优化了三周，怎么证明这版背包真的更顺？](100-mobile-performance-review.md) · [返回目录](../README.md)
