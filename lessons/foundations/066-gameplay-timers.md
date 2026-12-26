# 第 66 课 · 附近有多少宝箱，需要每帧都查吗？

[目录](../README.md) · [上一课](065-tick-prerequisites.md) · [离线实验](../../demos/advanced/066-gameplay-timers.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

箭头终于跟上了宝箱。接着你在 Insights 里发现，最贵的部分是遍历整个区域挑出最近的目标。玩家站在原地看菜单，这段搜索还在每秒跑 60 遍。若把整个箭头改成每秒更新五次，成本降了，画面却开始跳。

![少做多少搜索，可能晚发现多远？](../../assets/advanced/066-gameplay-timers.svg)

## 一、两个问题有两种时钟 · 10 分钟

“指向哪只宝箱”需要遍历候选。“它现在在哪儿”通常只需读一个目标的定位点。让发现过程低频运行，保留逐帧跟踪，再给离场和交互各留一个即时检查点。

假设每次遍历 300 个对象，游戏稳定在 60 FPS。每帧扫描需要每秒 18000 次候选检查。改为每 0.2 秒扫描一次，稳定期约 1500 次。单次扫描仍要处理 300 个对象。若问题是每次扫描本身就很慢，降频只会把持续开销变成周期性的尖峰。

## 二、让定时器只管发现 · 20 分钟

在第 65 课 AHintArrow 中声明 FTimerHandle ScanHandle 和 void RefreshTarget()。头文件在 generated.h 前包含 TimerManager.h。在 RefreshTarget 中向第 62 课的索引查询最近可用目标，仅当目标改变时调用 SetSource。下面省略距离比较。

~~~cpp
void AHintArrow::BeginPlay()
{
    Super::BeginPlay();
    GetWorldTimerManager().SetTimer(
        ScanHandle, this, &AHintArrow::RefreshTarget, 0.2f, true);
    RefreshTarget();
}

void AHintArrow::EndPlay(const EEndPlayReason::Type Reason)
{
    GetWorldTimerManager().ClearTimer(ScanHandle);
    SetSource(nullptr);
    Super::EndPlay(Reason);
}
~~~

主动首查让玩家不必等第一个周期。Tick 只读已选目标，弱引用无效就隐藏。目标离场通知可以提前清除选择。真正开箱时重新检查距离、状态和权限，避免在两个采样点之间使用已经失效的资格。

~~~mermaid
flowchart TD
 A[低频刷新] --> B[选出候选]
 B --> C[缓存弱引用]
 D[每帧绘制] --> E{目标仍可用吗}
 C --> E
 E -->|是| F[读取当前定位点]
 E -->|否| G[隐藏并等待重选]
 H[目标离场] --> G
~~~

## 三、读计时器真正推进的位置 · 15 分钟

从 Runtime/Engine/Private/TimerManager.cpp 看 FTimerManager::Tick、SetTimer 的内部实现和 ClearTimer。观察定时器进入活动集合的时点、到期时间、委托执行次数和清除后的句柄状态。再沿 AActor::GetWorldTimerManager 到 UWorld::GetTimerManager，确认本分支实际返回的实例。

定时器由引擎在更新时检查。0.2 秒是请求的周期，不能保证在两帧之间独立唤醒。遇到长帧应观察同一帧的回调次数。跨图时检查接收对象和具体管理器的生命周期，避免仅凭入口名字判断定时器能否延续。

## 四、给间隔定一个可以解释的上限 · 20 分钟

打开[交互实验](../../demos/advanced/066-gameplay-timers.html)，设速度 600 cm/s，周期 200 ms。目标刚好在上次扫描之后出现，那么理想条件下角色到下一次扫描可移动接近 120 cm。若入口提示区域只有 80 cm，玩家可能穿过去仍没被发现。改短周期、扩大检测区域或接入重叠事件，分别有什么代价？

在 Development 里给 RefreshTarget 加独立 CPU 事件，统计稳定运行十秒的调用次数、最慢一帧耗时和目标进入到首次显示的延迟。记录首查，单独标注卡顿和暂停帧。再反复开关箭头，验证结束后没有重复回调。若多个玩家同时扫描造成同帧峰值，可以错开首次延迟并复测。

现在提示可靠了。键盘 E、手柄按键和背包里的确认键可能共用同一个物理输入，下一课让当前玩法决定这次按键代表什么。

## 资料与验证范围

[游戏计时器](https://dev.epicgames.com/documentation/unreal-engine/gameplay-timers-in-unreal-engine) · [定时器管理器](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FTimerManager)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 按一次确认，怎么把背包外的宝箱也开了？](067-input-context.md) · [返回目录](../README.md)
