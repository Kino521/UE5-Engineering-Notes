# 第 55 课 · 背包关掉再打开，究竟要保存什么？

[目录](../README.md) · [上一课](054-game-user-settings.md) · [离线实验](../../demos/advanced/055-save-game-slot.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

你把背包控件隐藏再显示，药水还有 7 瓶。换张地图也有。彻底关闭游戏再进，却只剩初始的 2 瓶。前两个测试可能只证明某个对象一直活着。我们要做一个更严格的实验，让读端根本接触不到写端那块内存。

![先写 A，再写 B，重启读 A](../../assets/advanced/055-save-game-slot.svg)

## 一、从恢复现场倒推数据 · 10 分钟

假设只做离线单机背包，药水按物品种类堆叠。重开游戏需要根据稳定 ID 找到定义，再把数量交给新界面。图标能重新加载，排序能重新计算，旧控件地址毫无用处。若两把剑耐久不同，仅用物品种类合并就会丢数据，需要另存实例 ID 和耐久。

| 数据 | 本课去向 | 理由 |
|---|---|---|
| PotionSmall 和 7 | 存档 | 玩家改变了数量 |
| 图标路径、显示名 | 物品定义 | 更新定义后可复用 |
| 当前选中行 | 临时状态 | 排序变化后行号可能指向别的物品 |
| 预览数量上限 | 项目配置 | 由设备策略决定 |

## 二、先用同步路径做基线 · 20 分钟

在 BagSnapshot.h 声明一个极小快照。下例特意没给 Counts 标 SaveGame，用来检验默认槽位 API 的行为。

~~~cpp
#pragma once
#include "GameFramework/SaveGame.h"
#include "BagSnapshot.generated.h"

UCLASS()
class UBagSnapshot : public USaveGame
{
    GENERATED_BODY()
public:
    UPROPERTY()
    TMap<FName, int32> Counts;

    UPROPERTY(Transient)
    int32 HoveredRow = -1;
};
~~~

在包含 BagSnapshot.h、Kismet/GameplayStatics.h 的测试代码里，先只执行写段。使用独立测试槽，避免覆盖真实进度。

~~~cpp
const FString Slot = TEXT("Lab_ProfileA_01");
auto* Data = CastChecked<UBagSnapshot>(
    UGameplayStatics::CreateSaveGameObject(UBagSnapshot::StaticClass()));
Data->Counts.Add(FName(TEXT("PotionSmall")), 7);
Data->HoveredRow = 3;
const bool bOK = UGameplayStatics::SaveGameToSlot(Data, Slot, 0);
UE_LOG(LogTemp, Display, TEXT("write %s ok=%d"), *Slot, bOK);
~~~

重启后只执行读段。不要在启动时无条件运行写段。

~~~cpp
auto* Loaded = Cast<UBagSnapshot>(
    UGameplayStatics::LoadGameFromSlot(TEXT("Lab_ProfileA_01"), 0));
if (Loaded)
{
    const int32* Count = Loaded->Counts.Find(FName(TEXT("PotionSmall")));
    UE_LOG(LogTemp, Display, TEXT("found=%d count=%d row=%d"),
        Count != nullptr, Count ? *Count : 0, Loaded->HoveredRow);
}
~~~

预期找到 7，行号回到 -1。Find 能区分缺键与显式 0。默认 SaveGameToSlot 会写出非临时的可序列化属性，不以 SaveGame 标志筛选。自定义归档可能采用其他规则。把不需要的缓存移出快照，可直接降低序列化负担。

## 三、顺着字节边界读源码 · 15 分钟

在 Runtime/Engine 下按符号搜索 UGameplayStatics::SaveGameToSlot。找到 SaveGameToMemory 和 SaveDataToSlot 的分界，分别观察对象的类名、产生的字节数、槽名和 UserIndex。反向读 LoadDataFromSlot、LoadGameFromMemory，比较“读不到字节”和“得到对象但 Cast 失败”。

有的平台忽略 UserIndex。实验用固定的 ProfileA、ProfileB 两个槽，UserIndex 都为 0。正式项目应接入平台用户规则和稳定的内部档案标识。联网游戏的资产数量应以权威服务端为准。

## 四、设计能揭穿假成功的测试 · 20 分钟

打开[交互实验](../../demos/advanced/055-save-game-slot.html)，A 写入 7，B 写入 2，再读 A。切换到共享槽重做。两个写入都成功，为什么结果依然错？

1. 在独立游戏中跑一遍上述顺序。每次打印槽名、写入返回值、重启后物品是否存在。测试用不存在的槽时先确认没有历史残留。
2. 让另一个测试用 SaveGame 子类写进专用错型槽。把加载和 Cast 拆成两个语句，记录原始对象类型。读失败时保留原档，避免自动写空背包。
3. 增加一批不同 ID，用 Insights 分开计时构造快照、序列化和平台写入。若只有写入很慢，下一课的异步路径可能正好解决问题。若序列化本身就很贵呢？

## 资料与验证范围

[保存和加载](https://dev.epicgames.com/documentation/unreal-engine/saving-and-loading-your-game-in-unreal-engine) · [同步写入](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UGameplayStatics/SaveGameToSlot?application_version=5.8)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 存档已经异步了，为什么捡到物品还会卡？](056-async-save-load.md) · [返回目录](../README.md)
