# 第 56 课 · 存档已经异步了，为什么捡到物品还会卡？

[目录](../README.md) · [上一课](055-save-game-slot.md) · [离线实验](../../demos/advanced/056-async-save-load.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

捡起药水的那一帧，游戏线程从 13 ms 涨到了 18 ms。你已经换成 AsyncSaveGameToSlot，磁盘写完要等 40 ms。现在有两个问题，哪一段挤占了这 5 ms？40 ms 后回来时，玩家还在原账号吗？这里的时间都是推演用的假设。

![发起帧与完成延迟分别计量](../../assets/advanced/056-async-save-load.svg)

## 一、把一条耗时拆成两种预算 · 15 分钟

从 Runtime/Engine/Private/GameplayStatics.cpp 打开 AsyncSaveGameToSlot 和 AsyncLoadGameFromSlot。对照同名官方接口，把发起、工作线程、回调各画一列。

~~~mermaid
sequenceDiagram
 participant G as 游戏线程
 participant W as 工作线程
 participant P as 平台存储
 G->>G: 生成快照并序列化
 G->>W: 交付字节和保存请求
 W->>P: 写入槽位
 G->>G: 可以继续后续帧
 P-->>W: 写入结果
 W-->>G: 调度保存回调
 G->>W: 请求读取
 W->>P: 读取同一槽位
 P-->>W: 存档字节
 W-->>G: 交付字节
 G->>G: 创建对象、反序列化并回调
~~~

写入前的快照复制和序列化都可能增加发起帧耗时。读取时，反序列化和重新构建背包 UI 又可能挤在完成帧。把 40 ms 写入直接加到主线程 13 ms 上会夸大卡顿。把 5 ms 序列化也从预算中扣掉则会漏掉卡顿。

## 二、切换账号时，哪个结果还有效 · 20 分钟

账号 A 发起读取，切到 B，再切回 A。旧 A 回来时槽名又对上了。只检查名字无法识别这是上一次会话。给每次新请求发一个递增编号，退出档案时也使编号失效。

在长期存活的 UObject，例如 UBagProfileReader 中声明 uint64 Epoch = 0 和 FString ActiveSlot。下列成员函数需在头文件声明，包含 Kismet/GameplayStatics.h 和上课的快照头。示例固定本地用户 0，只允许最新一次读取更新当前界面。

~~~cpp
void UBagProfileReader::Read(const FString& Slot)
{
    ActiveSlot = Slot;
    const uint64 Ticket = ++Epoch;
    FAsyncLoadGameFromSlotDelegate Done;
    Done.BindUObject(this, &UBagProfileReader::OnRead, Ticket);
    UGameplayStatics::AsyncLoadGameFromSlot(Slot, 0, Done);
}

void UBagProfileReader::OnRead(const FString& Slot, int32 User,
                               USaveGame* Data, uint64 Ticket)
{
    check(IsInGameThread());
    if (Ticket != Epoch || Slot != ActiveSlot || User != 0) return;
    const auto* Bag = Cast<UBagSnapshot>(Data);
    if (!Bag)
    {
        UE_LOG(LogTemp, Warning, TEXT("Load failed or wrong class"));
        return;
    }
    UE_LOG(LogTemp, Display, TEXT("Accepted %d types"), Bag->Counts.Num());
}
~~~

退出时执行 ++Epoch 并清空 ActiveSlot。BindUObject 处理接收对象的生存期，编号处理仍存活对象的业务时效。委托可能被复制到工作线程，附加参数选可安全按值复制的整数。若要跨帧保存已加载的对象，用受 GC 跟踪的强引用，或在当前回调里复制需要的值。

## 三、实验分离吞吐量和延迟 · 15 分钟

在[交互实验](../../demos/advanced/056-async-save-load.html)固定基础帧为 13 ms，序列化为 5 ms，尝试把写入从 40 改到 100。记录哪一行变化。再把序列化降到 2 ms，重新看 60 Hz 对应的 16.67 ms 预算。这里忽略了排队、资源竞争和回调调度等待。

用 Insights 给快照创建、AsyncSaveGameToSlot 调用范围和完成回调各加独立 CPU 事件。按请求编号关联日志。不要用一个跨线程的作用域计时器覆盖全过程。比较小背包与大背包，分别记录发起帧、完成帧和墙钟延迟。

## 四、手动制造乱序 · 15 分钟

写一个只调 OnRead 的测试入口，使用两个内存快照让药水分别为 7 和 9。模拟当前 Epoch 为 3，ActiveSlot 为 A。依次送入 A/3、B/2、A/1，确认只有第一条被接受。把第一条换成空对象，应该报告失败，后两条仍不能填充界面。这个实验不依赖平台允许并发读写。

最后想一想，假如 A/3 是昨天的老格式，今天新增了一个必填字段，成功 Cast 能证明它可以直接用吗？

## 资料与验证范围

[异步保存](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UGameplayStatics/AsyncSaveGameToSlot?application_version=5.8) · [异步加载](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UGameplayStatics/AsyncLoadGameFromSlot?application_version=5.8)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 新版把药水改名，老玩家的 7 瓶去了哪里？](057-save-migration.md) · [返回目录](../README.md)
