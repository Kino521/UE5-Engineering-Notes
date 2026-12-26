# 第 59 课 · 背包关了，谁来等存档写完？

[目录](../README.md) · [上一课](058-save-queue.md) · [离线实验](../../demos/advanced/059-game-instance.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 58 课有两个格子，7 瓶正在写，9 瓶还在等。现在玩家按下传送，背包面板被移除，角色结束游戏逻辑。即使平台最终把 7 写成功了，谁还能记得那份没发出去的 9？先把这件事想清楚，再决定队列放在哪个类。

![延迟到来的完成通知还能被接住吗？](../../assets/advanced/059-game-instance.svg)

## 一、找一个恰好活得够久的对象 · 15 分钟

先限定场景。单机离线游戏，一个本地档案，从大厅通过普通 OpenLevel 进入地牢，不重启进程。我们需要跨地图保留的是快照、修订号和重试状态。旧角色、旧背包面板和大厅里那只宝箱都不该跟着过去。

| 让谁负责 | 可能发生什么 | 结论 |
|---|---|---|
| 背包面板 | 移除后可能被缓存，也可能失去引用 | 界面的缓存策略会改变保存结果 |
| 大厅中的普通 Actor | 离开地图会 EndPlay | 适合采集数据，难以跨图调度 |
| GameInstance | 同一次游戏实例内可跨这次换图 | 适合本例 |
| 进程静态变量 | 同进程多个 PIE 实例可能共用 | 测试容易串档 |

选择依据是“这份工作允许在哪个边界停止”。把对象活得尽可能久会带来反方向的问题。例如一个保存在 GameInstance 中的强引用，可能让大厅的 UI 和资源迟迟不能释放。

## 二、用两张地图验证猜想 · 20 分钟

建两张测试地图 LabA、LabB，各放一个 ABagProbe。在 BeginPlay 和 EndPlay 中分别调用下面的成员函数。包含 Engine/World.h、Engine/GameInstance.h。把函数声明加进 Actor 头文件。

~~~cpp
void ABagProbe::TraceScope(const TCHAR* Phase) const
{
    UWorld* W = GetWorld();
    UGameInstance* GI = W ? W->GetGameInstance() : nullptr;
    UE_LOG(LogTemp, Display, TEXT("%s Actor=%s World=%s GI=%s"),
        Phase, *GetPathName(), *GetPathNameSafe(W),
        *GetPathNameSafe(GI));
}
~~~

再在项目自定义 GameInstance 中添加一个普通 int32 VisitCount = 0，每次探针 BeginPlay 成功取得该实例后递增一次。记得在 Maps & Modes 选中实际派生类，并确保每张图只有一个探针。

| 操作 | 探针预期值 | 还要看什么 |
|---|---|---|
| 启动 LabA | 1 | 实际 GI 类名 |
| 普通切到 LabB | 2 | World 路径变化 |
| 普通切回 LabA | 3 | 同名地图也会有新一轮 BeginPlay |
| 停止 PIE 后重新启动 | 1 | 新会话开始 |

对象名和内存地址都可能复用。若要跨轮比对，在 Init 时生成 FGuid 并同时打印。不要用地图同名推断对象持续存活。

## 三、沿着创建和换图分别读 · 15 分钟

在 Runtime/Engine/Private/GameInstance.cpp 搜 UGameInstance::Init、Shutdown，分别在启动和停止时采集调用栈。在 UnrealEngine.cpp 查 UEngine::LoadMap，关注 WorldContext 所持的游戏实例以及新 World 获得实例的位置。再用 LabA 到 LabB 的日志检查 Init 是否重新执行。

把队列放进 GI 只解决了所有者问题。如果重试仍绑在旧 World 的计时器上，换图后队列可能一直等不到唤醒。记录等待截止时间，在新地图恢复时重新检查，或选择与游戏实例同寿命的调度来源。回调更新纯数据，新面板打开后主动查询状态。

## 四、故意卡住第一笔 · 15 分钟

打开[交互实验](../../demos/advanced/059-game-instance.html)，让完成事件落在切图之后。切换所有者，再模拟整个会话结束。模型只问第二笔能否发出，不承诺磁盘写入成功。

用第 58 课的测试替身延迟完成通知，在 LabB 手动释放。验收日志要包含同一个队列 ID、第一次完成、第二次发起。切换档案则另建身份边界，避免把 A 的结果送到 B。移动端进程可能被直接回收，重要进度应提前提交，不能只等 Shutdown。

如果下载、统计、存档都塞进同一个 GameInstance 派生类，三个插件应该由谁来负责创建和拆除？下一课把队列单独拆出来。

## 资料与验证范围

[游戏实例](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UGameInstance) · [Actor 生命周期](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-actor-lifecycle)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 三个插件都想接管 GameInstance，怎么办？](060-game-instance-subsystem.md) · [返回目录](../README.md)
