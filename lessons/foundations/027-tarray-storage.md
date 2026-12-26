# 第 27 课 · 背包扩容后，保存的装备地址还能用吗？

[目录](../README.md) · [上一课](026-insights-task-timing.md) · [离线实验](../../demos/advanced/027-tarray-storage.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

昨天把所有操作都放回了游戏线程，崩溃仍在。你拿到一份报告，打开详情页、领取邮件附件、再点强化，有时强化的是旁边那件装备。

先把代码缩到三个名字。背包里依次是剑、盾、弓。你选了盾，记下它的地址和下标 1。后来有人把剑拿走了。现在下标 1 合法吗？它还是盾吗？

![有序删除前后，绿色为选中物品](../../assets/advanced/027-tarray-storage.svg)

## 一、先看两种完全不同的失效 · 10 分钟

图中每格是一件装备。普通 RemoveAt(0) 删除剑后，后面的元素依次前移，盾来到 0，弓来到 1。IsValidIndex(1) 只能回答有没有这个位置。它没答应过这个位置永远属于盾。

换一组操作。保留剑，向末尾追加大量新物品。原来的盾仍在下标 1，但底层存储可能已经搬家。下标没变，原来指向数组元素的指针却可能失效。两个故障可以独立出现。

| 保存了什么 | 追加导致存储重分配 | 删除前面的元素 |
| --- | --- | --- |
| 元素地址 | 不得继续依赖旧地址 | 位置可能换成别的对象或失效 |
| 数组下标 | 原有顺序不变时仍指向原物品 | 即使合法也可能指向另一件 |
| 不复用的物品实例 ID | 可在新数组重新找 | 被删则查找失败，不能回退到同下标 |

若同一种剑能有两把，物品模板 ID 也不能替代实例 ID。

## 二、为什么要多留一些空位 · 10 分钟

假设每次追加一个元素，只申请刚好够装下全部内容的新空间，并搬运旧数据。连续放入 100 个物品，最坏的这个教学方案要搬 0 + 1 + … + 99 = 4950 个旧元素。保留一些空闲容量，就能让多数追加直接在末尾构造。代价是空位也占内存。

在 UE 中 Num() 是有效元素数，Max() 是当前可容纳的元素数。Reserve(100) 让容量至少满足需要，不会替你创建第 100 个有效元素。具体增长策略由分配器和版本决定，不要把每次翻倍写进业务逻辑。

## 三、在代码中观察，别解引用失效指针 · 15 分钟

下面是两个独立实验。前半只观察存储，后半只观察物品身份。请在教学模块的 .cpp 中运行一次。

~~~cpp
#include "CoreMinimal.h"

static void RunArrayLab()
{
    TArray<int32> Bag{101, 202, 303};
    const UPTRINT OldAddress = reinterpret_cast<UPTRINT>(Bag.GetData());
    const int32 OldMax = Bag.Max();
    Bag.Reserve(OldMax + 128);
    UE_LOG(LogTemp, Display, TEXT("Num=%d Max=%d Moved=%d"),
        Bag.Num(), Bag.Max(),
        OldAddress != reinterpret_cast<UPTRINT>(Bag.GetData()));

    const int32 SelectedId = Bag[1];
    Bag.RemoveAt(0, 1, EAllowShrinking::No);
    const int32 NewIndex = Bag.IndexOfByKey(SelectedId);
    check(Bag.IsValidIndex(1) && Bag[1] == 303);
    check(NewIndex == 0 && Bag[NewIndex] == 202);
}
~~~

为什么保存一个数值地址？它只用来比较，不会被转回去读内存。分配器可能原地扩展，所以 Moved 为 0 也正常。关键证据是 Num 仍为 3，且 Max 满足请求。一次没有搬家不能建立长期保证。

把 RemoveAt 换成 RemoveAtSwap(0, 1, EAllowShrinking::No)。这个例子里弓填到空位，盾暂时留在 1。若删的是盾，最后一个元素又会补过来。允许打乱顺序时可以少搬一些元素，但不能因此承诺下标稳定。

## 四、源码只跟一条追加路径 · 15 分钟

进入 Engine/Source/Runtime/Core/Public/Containers/Array.h，搜索以下符号。在少优化构建中，一次预留足够空间，一次填到 Num 等于 Max 再追加。注意从非空数组开始，避免把首次分配和扩容混在一起。

1. 从 Add 跳到 Emplace，找为新元素腾出槽位的路径。记下追加前的 Num、Max 以及返回的新下标。
2. 追踪 AddUninitialized 和 ResizeGrow 或当前分支对应的增长函数。查看分配器如何计算新容量。增长只在部分追加中发生。
3. 进入 Reserve，比较它与 SetNum 的差别。前者解决空间，后者改变有效元素数量。不要给非平凡类型随意使用未初始化槽位。
4. 在 RemoveAt 和 RemoveAtSwap 中观察源区间和目标区间。即使禁止收缩，删除导致的搬移也能改变下标含义。

对比 TArray<FItem> 与 TArray<TObjectPtr<UObject>>。后一种存的是引用槽位。槽位搬迁不代表目标 UObject 跟着数组搬迁。是否能继续安全访问目标还要回到第 17 课的生命周期规则。

## 五、做一次详情页修复 · 15 分钟

打开[交互实验](../../demos/advanced/027-tarray-storage.html)，改变选中下标和删除下标。先选盾删剑，再选盾删盾。把“下标合法”和“实例仍然存在”分两列记录。这个模型只演示有序删除，不预测物理地址。

改造详情页时，打开面板只记实例 ID。按钮按下后，在游戏线程从当前背包按 ID 查找。找不到就清空选择并提示装备已移除。若中间弹出二次确认或等待网络响应，在真正执行前再次确认目标。服务端仍应按自己的权威状态校验。

**验收**　空背包、删除末件、两把相同模板的剑、排序后确认、选中物品被移除。每个用例都应作用于原来的实例或明确拒绝。如果现在每一格都从头扫一遍数组，下一课我们给实例 ID 建一个索引。

## 资料与验证范围

[Epic 数组容器](https://dev.epicgames.com/documentation/unreal-engine/array-containers-in-unreal-engine) · [TArray API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/TArray)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 给背包装一个 TMap，为什么还是找错装备？](028-tmap-instance-index.md) · [返回目录](../README.md)
