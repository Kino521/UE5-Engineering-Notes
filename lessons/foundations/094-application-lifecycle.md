# 第 94 课 · 回到游戏后，为什么背包动画有时不动，有时跑两倍？

[目录](../README.md) · [上一课](093-android-surface-focus.md) · [离线实验](../../demos/advanced/094-application-lifecycle.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

从桌面回到游戏，日志里先后出现回到前台和重新激活。两个回调都启动了一份刷新任务，动画速度翻倍。另一个版本只在回到前台时尝试恢复，恰好当时窗口没准备好，之后就一直暂停。怎样让相同条件最终得到相同结果？

![只有从暂停到运行时才启动一次](../../assets/advanced/094-application-lifecycle.svg)

## 一、先给回调分工 · 10 分钟

打开 Runtime/Core/Public/Misc/CoreDelegates.h，结合 UApplicationLifecycleComponent 的说明，找到四个生命周期委托。把它们当作不同事实的输入。

| 通知 | 本课更新的状态 |
|---|---|
| ApplicationWillDeactivateDelegate | 应用暂不活跃 |
| ApplicationHasReactivatedDelegate | 应用重新活跃 |
| ApplicationWillEnterBackgroundDelegate | 应用进入后台 |
| ApplicationHasEnteredForegroundDelegate | 应用回到前台 |

这里设计的是需要交互的背包轮询，要求前台、活跃和当前窗口就绪都成立。第 93 课允许失焦时保留低频背景动画，两种功能可以有不同的运行条件。UE 的应用委托也不能与某一个 Java 回调简单一一对应。

## 二、让事件只改变事实 · 20 分钟

在第 60 课的游戏实例子系统模式上新建 UBagActivitySubsystem，包含 Misc/CoreDelegates.h。所有状态先汇集到游戏线程。下面的 StartPolling 和 StopPolling 是项目函数，分别创建和清理唯一的刷新任务。

~~~cpp
void UBagActivitySubsystem::Reconcile()
{
    check(IsInGameThread());
    const bool bWant = !bClosing && bForeground &&
                       bActive && bCurrentWindowReady;
    if (bWant == bRunning) return;
    bRunning = bWant;
    if (bRunning) StartPolling();
    else StopPolling();
}

void UBagActivitySubsystem::OnForeground()
{
    bForeground = true;
    Reconcile();
}

void UBagActivitySubsystem::OnBackground()
{
    bForeground = false;
    Reconcile();
}
~~~

另外两个回调分别写 bActive，窗口变化时写 bCurrentWindowReady，最后都调用 Reconcile。初始化时从项目的已知启动状态同步一遍，不能指望订阅后自动重播已经发生的通知。若启动轮询可能失败，需把失败状态回写并安排有界重试，示例假设这两个操作同步成功。

~~~mermaid
stateDiagram-v2
 [*] --> Paused
 Paused --> Paused: 条件仍不全
 Paused --> Running: 最后一个条件到齐
 Running --> Running: 重复的有效通知
 Running --> Paused: 任一条件丢失
 Paused --> Closed: 子系统关闭
 Running --> Closed: 停止并关闭
~~~

## 三、订阅和拆除必须能对上 · 20 分钟

以下展示一对委托。把两个 FDelegateHandle 声明为成员，在 Initialize 中完成父类初始化后注册。另两项以同样方式注册和解除。

~~~cpp
EnterHandle = FCoreDelegates::ApplicationHasEnteredForegroundDelegate
    .AddUObject(this, &UBagActivitySubsystem::OnForeground);
LeaveHandle = FCoreDelegates::ApplicationWillEnterBackgroundDelegate
    .AddUObject(this, &UBagActivitySubsystem::OnBackground);
~~~

在 Deinitialize 里先禁止再次恢复，停止已有任务，接着解除所有订阅，最后调用父类。

~~~cpp
bClosing = true;
Reconcile();
FCoreDelegates::ApplicationHasEnteredForegroundDelegate.Remove(EnterHandle);
FCoreDelegates::ApplicationWillEnterBackgroundDelegate.Remove(LeaveHandle);
~~~

搜索这四个委托的 Broadcast 位置，再对照 Android 平台事件消费逻辑和 Runtime/Engine 下的 ApplicationLifecycleComponent.cpp。检查实际回调线程；若项目另有非游戏线程来源，按第 92 课先投递并核对接收者。全局委托可能通知多个游戏实例，PIE 要记录对象路径。若轮询实际依赖某个世界的 TimerManager，换图时还要重建对应任务，不能只看 bRunning。

## 四、模拟恢复顺序和进程消失 · 15 分钟

打开[交互实验](../../demos/advanced/094-application-lifecycle.html)，交换前台、激活、窗口三个通知顺序，重复最后一条。比较每次就绪都新建任务与只在条件变化时启动。再模拟关闭后迟到的通知。

在真机上执行弹窗、Home 返回、重复切换和后台进程被系统回收后的冷启动。前几组检查有效任务数最多一个；最后一组应从已持久化状态恢复。移动端不保证退出委托一定触发。第 58 课的关键进度要在操作期间及时保存，进入后台只能作为补充机会。下一课要找的是这些数据在 Android 上究竟落到了哪个目录。

## 资料与验证范围

[应用生命周期组件](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UApplicationLifecycleComponent) · [核心委托](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FCoreDelegates) · [Android 生命周期](https://developer.android.com/guide/components/activities/activity-lifecycle)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 手机里找不到存档，游戏怎么还能读到？](095-android-save-path.md) · [返回目录](../README.md)
