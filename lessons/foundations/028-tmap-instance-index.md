# 第 28 课 · 给背包装一个 TMap，为什么还是找错装备？

[目录](../README.md) · [上一课](027-tarray-storage.md) · [离线实验](../../demos/advanced/028-tmap-instance-index.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

背包有 2000 条记录，40 个格子每次刷新都按实例 ID 从头找。最坏一轮要比较 8 万次。你决定做一张表，键是实例 ID，值是它在数组里的下标。

图里我们故意让三个 ID 挤进同一组。请先猜，添加第三个以后，前两个还找得到吗？

![教学散列 · ID 对 4 取余](../../assets/advanced/028-tmap-instance-index.svg)

## 一、先自己做一张查找表 · 10 分钟

假设只准备四个桶，用正整数 ID 除以 4 的余数选桶。101、105、109 都进 1 号桶。找 109 时，要在这一组里再比较完整 ID。分组只是缩小候选范围，最终还要判等。

这是为了说明冲突的教学模型，UE 的真实桶布局、哈希计算和查找顺序要读本地实现。**两个不同键得到相同哈希**和**两次插入同一键**是两回事。前者应能共存，后者在 TMap 中会替换原值。

如果把武器模板编号当作键，两把同款剑就会争一个位置。你可能以为是哈希冲突，实际却是业务把它们定义成了同一个键。

## 二、只改数组，故障就出现了 · 15 分钟

把下面函数放在测试模块 .cpp。图里的数字就是实例 ID。地图中的物品定义、皮肤和显示文字都先忽略。

~~~cpp
#include "CoreMinimal.h"

static void RunBagIndexLab()
{
    TArray<int32> Bag{101, 105, 109};
    TMap<int32, int32> Index;
    auto Rebuild = [&]()
    {
        Index.Reset();
        Index.Reserve(Bag.Num());
        for (int32 I = 0; I < Bag.Num(); ++I)
        {
            check(!Index.Contains(Bag[I]));
            Index.Add(Bag[I], I);
        }
    };
    Rebuild();
    Bag.RemoveAt(0);
    const int32 Stale = Index.FindChecked(105);
    check(Bag.IsValidIndex(Stale) && Bag[Stale] == 109);
    Rebuild();
    const int32* Fresh = Index.Find(105);
    check(Fresh && *Fresh == 0 && Bag[*Fresh] == 105);
    check(Index.Find(101) == nullptr);
}
~~~

第一回查询准确地返回了你之前存进去的 1。数组删掉首件后，1 已经属于 109。引擎无法知道 Map 里的整数恰好代表另一份数组的位置。这个关联要由背包自己维护。

这里的 check 用来检验教学前提。正式导入数据时应显式处理重复 ID，不能依赖 Shipping 构建中可能被移除的断言。

## 三、先决定谁是唯一的事实来源 · 10 分钟

| 布局 | 好处 | 必须支付的成本 |
| --- | --- | --- |
| 只保留数组 | 顺序清晰，小数据量实现简单 | 按 ID 查找可能遍历整个数组 |
| 数组加 ID 到下标的表 | 保留显示顺序，同时方便查找 | 每次结构性变动都要维护两者的一致性 |
| Map 存数据，界面另存有序 ID | 排序只移动 ID | 仍需处理失效的 ID 和额外存储 |

有序删除会使后续一段下标变化，最容易验证的做法是整批修改结束后重建一次。若顺序无关，RemoveAtSwap 只移入尾部元素，单删时可删除旧键，并在目标位置仍有效时更新移入者的下标。删末尾时没有移入者。执行排序后，之前的增量修正不再够用。

把这些动作收进同一个修改函数。等数组和索引都更新完再广播，避免第 20 课的监听者在中间状态读到旧下标。

## 四、沿一次 Find 读进源码 · 15 分钟

在 Engine/Source/Runtime/Core/Public/Containers 下打开 Map.h 与 Set.h。不同版本可能拆分到其他头文件，直接跟定义。

1. 找 TMapBase::Find，观察返回的指针指向哪一部分。值是 int32 时，返回的是 Map 内部保存整数的地址，和背包数组元素地址无关。
2. 追踪 Pairs 对应的容器类型和 KeyFuncs，查 GetKeyHash 与 Matches 的实现。用自定义键时，相等的键必须算出相同的哈希。已经插入的键不要原地修改影响哈希或判等的字段。
3. 找 FindOrAdd 的未命中分支。如果查询缺失 ID 时顺手插入默认整数 0，后续就可能选中首件。只读路径使用 Find，出现空指针才走“物品不存在”。
4. 给 Index 添加一批新键。不要跨可能改变容器的操作保存 Find 返回的指针。需要数字就先复制，结构变化后重新查找并验明实例。

~~~mermaid
flowchart TD
    A["用实例 ID 查 Find"] --> B{"返回非空？"}
    B -->|否| C["清空详情"]
    B -->|是| D{"数组下标有效且实例 ID 一致？"}
    D -->|是| E["展示装备"]
    D -->|否| F["拒绝操作并检查索引维护"]
~~~

## 五、不要用大 O 代替设备数据 · 15 分钟

打开[交互实验](../../demos/advanced/028-tmap-instance-index.html)，将桶数从 4 调到 5。把查询切到 113。它从未插入，即使进入了有其他装备的桶，也必须得到未命中。条形宽度表示候选项数量，模型假定按插入顺序线性比较。

在 Development 包中准备 16、256、2000 条数据，固定查询序列和命中比例。第一轮仅查找，第二轮每次刷新前删除和排序，再重建一次。分别记录重建耗时、40 次查询总耗时和容器 GetAllocatedSize()，保持两种实现返回相同结果。GetAllocatedSize 只覆盖容器自身报告的分配，不能推导整个对象图的内存。

**验收**　整批更新后先比 Index.Num() 与 Bag.Num()，再逐行验证每一个实例 ID 对应的下标。仅数量相等无法发现两把剑互换位置。若界面只需要记录“选中了哪些 ID”，还应该给每个键存一个没有意义的整数吗？

## 资料与验证范围

[Epic Map 容器](https://dev.epicgames.com/documentation/unreal-engine/map-containers-in-unreal-engine) · [TMap API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/TMap)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 批量选择三次，为什么只有两件装备？](029-tset-selection.md) · [返回目录](../README.md)
