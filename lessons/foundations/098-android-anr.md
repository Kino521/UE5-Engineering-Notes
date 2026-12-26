# 第 98 课 · 游戏没崩，系统为什么说应用无响应？

[目录](../README.md) · [上一课](097-android-native-symbols.md) · [离线实验](../../demos/advanced/098-android-anr.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

玩家从系统弹窗返回，背包卡在半透明状态。没有 SIGSEGV，也没有 Java 异常。系统随后提示应用无响应。有人盯着游戏线程里很长的等待事件，准备提高它的超时时间。先追一下，Android 这次到底在等谁？

![沿等待边寻找闭环](../../assets/advanced/098-android-anr.svg)

## 一、先确认系统报告的类型 · 10 分钟

ANR 有不同触发场景。本课只看输入分发相关问题。先记录系统给出的原因、时间、目标窗口、PID 和前后台状态。如果报告指向没有焦点窗口，优先核对第 89 课的页面启动与第 93 课的窗口状态。不能把所有 ANR 都归成同一条线程执行了一个慢函数。

| 现场 | 优先找的证据 |
|---|---|
| 主线程长时间 Running | 哪段逻辑持续占用 CPU |
| 主线程 Runnable 却很少运行 | 调度竞争、系统负载和线程优先级 |
| 主线程等待锁 | 持有者是谁，持有者还在等什么 |
| 同步 Binder 调用 | 对端服务与回复线程状态 |
| 抓栈时已经回到消息循环 | 样本是否晚于真正的卡顿窗口 |

## 二、用两条等待边复盘 · 15 分钟

回到第 92 课。假设插件在 Android UI 回调中投递一个游戏线程任务，并同步等待结果。恰好此时游戏线程为了关闭平台弹窗，向 UI 线程投递另一个任务，也在同步等待。

~~~mermaid
flowchart TD
 A[UI 线程处理返回] --> B[等待游戏任务完成]
 B --> C[游戏线程必须先腾出执行机会]
 C --> D[游戏线程正在等 UI 确认]
 D --> E[UI 队列必须执行关闭任务]
 E --> A
~~~

如果没有超时、取消或其他执行者打断，两边都无法推进。把一侧等待从一秒改为更长，只会让故障更难定位。若 UI 线程本来能及时返回，游戏线程单独卡住也可能仅仅表现为画面冻结。需要系统报告和实际等待关系共同支撑结论。

## 三、把同步问答改成请求和通知 · 20 分钟

以下是协议伪代码。UI 和游戏线程各自只处理自己拥有的状态。跨线程传递请求号和独立的数据副本。启动前注册接收者，停止时撤销。

~~~text
UI.OnPlatformResult(id, code):
    PostToGameThread(id, code)
    return

Game.OnResult(id, code):
    if not CurrentSessionAccepts(id): return
    ConsumeOnce(id, code)
    PostToUiThread(id, CloseIfStillCurrent)
    return

UI.OnClose(id):
    if PageStillOwns(id): ClosePanel()
~~~

在 Runtime/Core/Public/Async/Async.h 查 AsyncTask；在 Android 项目桥接层查 runOnUiThread、同步 Wait、锁和回调注册。标出每个调用是入队就返回还是等到另一端执行完。runOnUiThread 从 UI 线程调用时可能直接执行，写代码时要考虑同步重入。不要持有模型锁进入外部 SDK。

若第 93 课涉及 Surface 销毁，先区分平台强制的资源交接与业务自行添加的等待。不可为了去掉阻塞就让渲染线程继续访问已销毁的表面。

## 四、用同一时间窗验证 · 20 分钟

打开[交互实验](../../demos/advanced/098-android-anr.html)，依次解除两条同步等待。只有一条边时仍可能发生长等待。将工作耗时调大，解释为什么“没有环”不能证明界面响应及时。

在测试设备上用系统跟踪采集弹窗前后，保留 ANR 原因和线程栈。对齐同一轮次的 UI、游戏线程和 SDK 事件，先找输入未处理的时间窗，再看哪条线程占用或等待。若只拿到一份事后快照，应标注证据不足。不要在生产环境主动阻塞线程制造 ANR。

下一步把复现延长到十几分钟。若同一操作冷机很快、热机变慢，怎样区分工作量增加和设备性能变化？

## 资料与验证范围

[ANR 诊断](https://developer.android.com/topic/performance/anrs/diagnose-and-fix-anrs) · [系统跟踪](https://developer.android.com/topic/performance/tracing) · [Android Activity](https://developer.android.com/reference/android/app/Activity) · [UE 异步任务](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/AsyncTask)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 刚进游戏很流畅，十分钟后为什么开始掉帧？](099-android-thermal.md) · [返回目录](../README.md)
