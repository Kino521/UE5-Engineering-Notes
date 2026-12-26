# 第 64 课 · 宝箱离场又回来，旧回调为什么还能点亮它？

[目录](../README.md) · [上一课](063-local-player-subsystem.md) · [离线实验](../../demos/advanced/064-actor-end-play.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

一只宝箱在进场时请求金色特效。玩家离开区域，关卡开始卸载，又立刻折返。这次宝箱已经被打开，应当保持熄灭。旧请求此时才完成，弱指针检查通过，箱子重新发光。我们究竟要验证对象还活着，还是要验证这次请求仍属于当前这轮交互？

![第 2 号请求回到游戏线程](../../assets/advanced/064-actor-end-play.svg)

## 一、把游戏离场和内存回收画在两条线上 · 15 分钟

Epic 的 Actor 生命周期文档提到一种特殊情况。流送关卡快速卸载再载入，若相关对象尚未被回收，在某些配置和时序下可能复用原 Actor，成员变量也可能留存。实际分支中还可能直接生成新对象。两条路径都应该正确。

~~~mermaid
flowchart TD
 A[第一轮进场并请求特效] --> B[EndPlay 停用交互]
 B --> C{旧对象是否被复用}
 C -->|是| D[同一对象再次进场]
 C -->|否| E[新对象进场]
 D --> F[旧弱引用可能有效]
 E --> G[旧引用无法代表新对象]
 F --> H[检查活动状态及请求编号]
 G --> H
~~~

只在析构函数中注销宝箱会把清理推迟到内存回收阶段。只在 Destroyed 中处理，又可能漏掉普通切图和流送移除。把与参与游戏相关的清理放在 EndPlay，清理还要能承受服务已经停用的情况。

## 二、先关门，再拆登记 · 20 分钟

接第 62 课，在 ABagChest 中声明 bool bActiveInWorld = false 和 uint64 VisualEpoch = 0。覆盖 BeginPlay 和 EndPlay，包含 BagChestIndex.h 与 Engine/World.h。所有状态变化都在游戏线程执行。

~~~cpp
void ABagChest::BeginPlay()
{
    Super::BeginPlay();
    if (IsActorBeingDestroyed()) return;
    bActiveInWorld = true;
    ++VisualEpoch;
    if (auto* Index = GetWorld()->GetSubsystem<UBagChestIndex>())
        Index->RegisterChest(this);
}

void ABagChest::EndPlay(const EEndPlayReason::Type Reason)
{
    bActiveInWorld = false;
    ++VisualEpoch;
    if (UWorld* W = GetWorld())
        if (auto* Index = W->GetSubsystem<UBagChestIndex>())
            Index->UnregisterChest(this);
    Super::EndPlay(Reason);
}
~~~

发起新特效时再取 const uint64 Ticket = ++VisualEpoch。以值捕获 Ticket 和 TWeakObjectPtr<ABagChest> Weak(this)。下面放在成员函数内创建的完成 lambda 中，确保已经回到游戏线程。

~~~cpp
ABagChest* Chest = Weak.Get();
if (!Chest || !Chest->bActiveInWorld ||
    Chest->VisualEpoch != Ticket) return;
// 此时再根据当前开箱状态决定是否显示。
~~~

开箱使旧请求作废时也要推进编号。不要在 BeginPlay 把编号重设为零，否则下一轮可能重复使用同一张票。取消底层请求可以减少浪费，接收端仍要对已排队的完成事件做检查。

## 三、追踪离场原因 · 15 分钟

从 Runtime/Engine/Private/Actor.cpp 搜 AActor::RouteEndPlay、EndPlay、Destroyed。在 Engine/EngineTypes.h 查 EEndPlayReason::Type。分别主动 Destroy、普通换图、卸载流送区域和结束 PIE，记录实际进入哪个断点及 Reason。观察项目分支的调用栈，不要假定所有路径都会先经过 Destroyed。

把同一只宝箱的身份和请求号一起打印。让第 63 课的焦点服务在目标离场通知中比较当前候选是否正好等于离场对象，匹配才清除。否则旧宝箱的退出可能误伤刚选中的新目标。面板也可在再次交互前查询世界登记表确认资格。

## 四、让故障稳定重现 · 15 分钟

打开[交互实验](../../demos/advanced/064-actor-end-play.html)，让第一轮请求在对象复用后到达。依次只查弱引用、再查活动标记、最后比较代次。比较“离场未回”和“已重新进场”两个时点，找出第二种方案漏掉的情况。

无需等磁盘碰巧慢下来。用测试替身保存第一轮 lambda，离场后手动释放一次，再单独跑一组重入后释放的测试。若实际流送每次都生成新对象，可以在纯状态测试中模拟同一对象重复进入，避免从业务代码手动调用引擎生命周期函数。验证每轮最多登记一次，旧请求应用次数为零，当前请求能正常点亮未开启的箱子。

下一步，目标每帧都在移动时，提示箭头应该在哪一刻读取它的位置？

## 资料与验证范围

[Actor 生命周期](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-actor-lifecycle) · [离场原因](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/EEndPlayReason__Type) · [Actor 的 EndPlay](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor/EndPlay)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 箭头总慢一帧，该让谁先 Tick？](065-tick-prerequisites.md) · [返回目录](../README.md)
