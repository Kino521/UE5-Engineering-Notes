# 第 65 课 · 箭头总慢一帧，该让谁先 Tick？

[目录](../README.md) · [上一课](064-actor-end-play.md) · [离线实验](../../demos/advanced/065-tick-prerequisites.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

把第 64 课的宝箱放到移动平台上。箭头每帧都更新，宝箱也每帧移动，录屏慢放却能看见箭头在追它。我们先去掉相机和 UI，只让一个 Actor 写横坐标，另一个 Actor 把读到的值画成点。

![箭头读取的是哪一帧的样本？](../../assets/advanced/065-tick-prerequisites.svg)

## 一、先在纸上跑两帧 · 10 分钟

让宝箱每帧向右走 10 cm，起点为 0。箭头直接读取位置，不做平滑。假设两者都在同一个 Tick Group。

| 帧 | 若箭头先读 | 宝箱写完 | 若箭头后读 |
|---|---:|---:|---:|
| 1 | 0 | 10 | 10 |
| 2 | 10 | 20 | 20 |
| 3 | 20 | 30 | 30 |

日志里两边的帧号完全相同，读到的内容却可能属于上一帧。下一步应该让生产者写入一个样本编号，消费者同时打印自己所在帧和样本编号。仅打印调用次数看不出这个差别。

## 二、组解决阶段，依赖解决先后 · 15 分钟

~~~mermaid
flowchart TD
 A[物理前提交运动意图] --> B[物理模拟]
 B --> C[物理后读取刚体]
 C --> D[更新宝箱定位点]
 D --> E[箭头读取定位点]
 C --> F[无关的地面检测]
~~~

TG_DuringPhysics 中物理结果可能尚未准备好。需要本帧最终物理结果时可从 TG_PostPhysics 开始考虑。若定位点和箭头都在物理后，仍然要说明它们之间的依赖。把所有箭头挪到更晚的一组会让它们等待更多无关工作，而这里真正需要等待的是某一个生产者。

## 三、声明一条有方向的边 · 20 分钟

在测试用 AHintArrow 的构造函数里设置 PrimaryActorTick.bCanEverTick = true 和 PrimaryActorTick.TickGroup = TG_PostPhysics。用同样方式让测试用宝箱 Actor 在物理后更新一个自定义定位点。给箭头声明 TWeakObjectPtr<AActor> Source。目标切换时执行以下成员函数。

~~~cpp
void AHintArrow::SetSource(AActor* Next)
{
    if (AActor* Old = Source.Get())
        RemoveTickPrerequisiteActor(Old);
    Source.Reset();
    if (!IsValid(Next) || Next == this || Next->GetWorld() != GetWorld())
        return;
    Source = Next;
    AddTickPrerequisiteActor(Next);
}
~~~

调用者是箭头，传入的前置项才是生产者。离场时调用 SetSource(nullptr)。若实际写入发生在移动组件的 TickComponent，检查 AddTickPrerequisiteComponent，单纯等所属 Actor 的主 Tick 可能等错对象。

在 Runtime/Engine 下按符号跟踪 AActor::AddTickPrerequisiteActor、FTickFunction::AddPrerequisite，再去 Private/TickTaskManager.cpp 看任务入队时如何处理前置项。记录两个 Tick 的注册、启用状态和执行组。不要再添加一条反向依赖。

## 四、试着让修复失效 · 20 分钟

打开[交互实验](../../demos/advanced/065-tick-prerequisites.html)，先用每帧更新，再把生产者改成每隔三帧更新，停在第 5 帧。即使先写后读，生产者这帧没有运行，依赖也无法创造新样本。实验固定无依赖时读者先执行，实际调度未必恰好如此。

在项目里每次成功更新定位点时记下 GFrameCounter，消费时同时打印当前值。先固定相机、关闭插值，再分别测试无依赖、正确依赖、生产者停用。用 Insights 对照写点与读点的位置。若读到了同帧坐标，屏幕仍有滞后，继续检查相机更新和投影时点。

最后想一想，箭头位置需要每帧更新，但“附近有没有宝箱”真要每帧遍历吗？下一课把发现和跟踪分开。

## 资料与验证范围

[Actor Tick 分组](https://dev.epicgames.com/documentation/unreal-engine/actor-ticking-in-unreal-engine) · [Actor 前置项](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor/AddTickPrerequisiteActor)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 附近有多少宝箱，需要每帧都查吗？](066-gameplay-timers.md) · [返回目录](../README.md)
