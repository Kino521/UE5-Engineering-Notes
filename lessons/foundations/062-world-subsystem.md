# 第 62 课 · 地牢卸载后，寻路提示怎么还指向旧宝箱？

[目录](../README.md) · [上一课](061-pie-world-context.md) · [离线实验](../../demos/advanced/062-world-subsystem.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

大厅和地牢各有一个名叫 Chest_01 的宝箱。上一版把所有宝箱都放进 GameInstance，切到地牢时提示仍然指向大厅的位置。加一行清空数组看似就够了。现在把大厅和地牢改成同一个世界里的两个流送关卡，清空时机又该放在哪儿？

![流送离场以后还剩几个宝箱？](../../assets/advanced/062-world-subsystem.svg)

## 一、分开处理两种离开 · 10 分钟

普通切图可能替换整个 UWorld。流送关卡离开时，原来的 UWorld 可以继续存在。世界级容器能把不同世界隔离开，容器里的成员仍需随自身进出更新。把“容器何时销毁”和“成员何时有效”拆开，两个问题都更容易测试。

| 事件 | 世界索引 | 宝箱成员 |
|---|---|---|
| 游戏世界创建 | 建空表 | 不假设宝箱已到齐 |
| 子关卡进入 | 复用原表 | 新宝箱登记 |
| 子关卡离开 | 保留原表 | 离场宝箱注销 |
| 世界退出 | 清空并停用 | 后续查询应停止 |

## 二、给世界一张小表 · 20 分钟

在 BagChestIndex.h 中加入下面的声明。小地图只有几十个宝箱，先用线性数组，方便断点观察。包含 Engine/World.h、GameFramework/Actor.h、Subsystems/WorldSubsystem.h，最后包含 BagChestIndex.generated.h。

~~~cpp
UCLASS()
class UBagChestIndex : public UWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual bool DoesSupportWorldType(EWorldType::Type T) const override
    {
        return T == EWorldType::Game || T == EWorldType::PIE;
    }

    void RegisterChest(AActor* Chest)
    {
        if (!IsValid(Chest) || Chest->GetWorld() != GetWorld()) return;
        Chests.AddUnique(TWeakObjectPtr<AActor>(Chest));
    }

    void UnregisterChest(AActor* Chest)
    {
        Chests.RemoveAll([Chest](const TWeakObjectPtr<AActor>& P)
        {
            return !P.IsValid() || P.Get() == Chest;
        });
    }

    virtual void Deinitialize() override
    {
        Chests.Reset();
        Super::Deinitialize();
    }
private:
    TArray<TWeakObjectPtr<AActor>> Chests;
};
~~~

从宝箱 BeginPlay 取得 GetWorld()->GetSubsystem<UBagChestIndex>()，判空后登记。在 EndPlay 中尝试注销，世界和子系统都可能已不可用。查询时用 P.Get() 获取有效对象，过滤不可交互的宝箱，不要拿 Chests.Num() 直接当作可领取数量。

弱引用避免索引为了查询而持有对象。一个已停止参与游戏、尚未被回收的 Actor 仍可能有有效弱引用，因此显式注销不能省。若成员频繁增删，测量 AddUnique 和 RemoveAll 的耗时后，再考虑使用对象键或空间分区。

## 三、把断点打在容易误解的地方 · 15 分钟

打开 Runtime/Engine/Public/Subsystems/WorldSubsystem.h。比较 DoesSupportWorldType、PostInitialize 和 OnWorldBeginPlay。前者限制创建范围，本课有意排除编辑器编辑世界；中者表示世界子系统的初始化阶段完成；后者发生在世界准备开始游戏时，不能推断所有 Actor 均已执行 BeginPlay。

依次在 OnWorldBeginPlay、第一只宝箱 BeginPlay、稍后动态生成的宝箱 BeginPlay 观察数组。只在启动时扫描一次，会漏掉第三个断点出现的对象。若世界为服务器或客户端，各自只知道自己的成员。登记表不会自动复制，客户端显示的提示也不能替代服务器校验。

## 四、换图和流送各做一次 · 20 分钟

打开[交互实验](../../demos/advanced/062-world-subsystem.html)。常驻区 2 个，流送区 3 个。先关掉注销，令流送区离场但对象还未回收。再让弱引用失效，区分数组长度、可解引用数、实际在场数。

实机练习先做两个普通地图，再做一张常驻地图加一个流送关卡。记录世界路径、索引路径、宝箱路径和 EndPlay 原因。重复载入相同区域，核对常驻区数量不受影响，重复登记同一实例不会增加数量。最后让两个本地玩家面对同一只宝箱，谁选中了它该存在哪里？

## 资料与验证范围

[世界子系统](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UWorldSubsystem) · [开始游戏的时点](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UWorldSubsystem/OnWorldBeginPlay) · [Actor 生命周期](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-actor-lifecycle)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 分屏时，为什么两个人的背包一起翻页？](063-local-player-subsystem.md) · [返回目录](../README.md)
