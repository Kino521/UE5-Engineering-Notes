# 第 31 课 · 切到英文后，为什么背包还在说“获得了”？

[目录](../README.md) · [上一课](030-fname-fstring.md) · [离线实验](../../demos/advanced/031-ftext-localization.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

背包里掉落了三块铁矿。切到英文后，物品名称变成 Iron Ore，提示却显示“获得了 Iron Ore × 3”。你翻开翻译表，铁矿这一行明明已经翻译。现在要找的那一行究竟叫什么？

图中上下两种语言只用一份物品数据。为了让语序的差异更明显，英文把数量放到了物品前。

![同一份数据，两种句式](../../assets/advanced/031-ftext-localization.svg)

## 一、把翻译者请到代码旁边 · 10 分钟

假设你交给翻译者三块积木，“获得了”、物品名、“× 3”。他可以改变第一块，却不能把第三块移到中间。问题藏在拼接顺序里。

把整句话交给翻译者，留出 Item 和 Count 两个命名参数。现在他们可以写出两种排列。

| 用途 | 中文示例 | 英文示例 |
| --- | --- | --- |
| 模板 | 获得了{Item} × {Count} | Received {Count} × {Item} |
| Item | 铁矿 | Iron Ore |
| Count | 3 | 3 |

模板和物品名各自需要翻译。模板存在并不能证明物品行已被收集。不要把参数名也翻译掉。这里用数量符号简化例子，正式文案如涉及名词单复数，需按目标语言处理复数规则。

## 二、把句子建出来，再看它的身份 · 15 分钟

在测试模块的 .cpp 写下面的函数。为方便实验，这里以中文为源语言。若项目源语言为英文，应按项目约定交换源文与译文。

~~~cpp
#include "CoreMinimal.h"

#define LOCTEXT_NAMESPACE "BagRewardsLab"

static FText MakeRewardLab(const FText& Item, int32 Count)
{
    FFormatNamedArguments Args;
    Args.Add(TEXT("Item"), Item);
    Args.Add(TEXT("Count"), FText::AsNumber(Count));
    return FText::Format(
        LOCTEXT("PickupMessage", "获得了{Item} × {Count}"), Args);
}

static FText PreviewRewardLab()
{
    return MakeRewardLab(LOCTEXT("IronOre", "铁矿"), 3);
}

#undef LOCTEXT_NAMESPACE
~~~

把 PreviewRewardLab 的返回值交给 UTextBlock::SetText。用调试器分别看格式化前的 Item 和格式化后的消息。不要从一开始就将两者变成 FString。

本例的命名空间 BagRewardsLab 与键 PickupMessage 一起标识这条文案。源文更改时要重新核对翻译是否仍适用。Item 的 IronOre 是本地化键，业务行名即使也叫 IronOre，仍属于另一套系统。用文本显示结果查找装备会让存档受到语言切换影响。

## 三、做一个看起来一样的错误版本 · 10 分钟

~~~cpp
const FText Rich = PreviewRewardLab();
const FString SavedCharacters = Rich.ToString();
const FText Frozen = FText::AsCultureInvariant(SavedCharacters);
~~~

给两个文本控件分别设置 Rich 和 Frozen。刚创建时看起来几乎相同。前者保留格式化所需的文本历史，后者明确要求把当前字符当作不随文化变化的内容。切换语言并查看支持文本刷新的控件时，后者仍是旧字符。

这种写法在玩家自取的角色名上可能刚好合适。角色名叫“铁矿”，你通常不希望切换语言后他的名字突然变成 Iron Ore。判断标准是这段文字由谁创作、是否需要翻译。不要把 FText::FromString 当成给任意运行时字符串补上翻译键的办法。

## 四、源码跟读与蓝图对照 · 15 分钟

进入 Engine/Source/Runtime/Core，打开 Public/Internationalization/Text.h。把断点放在自己写的 MakeRewardLab 中，先观察进入参数，再跟进具体重载。

1. 搜 LOCTEXT 与 NSLOCTEXT，观察源字符串、命名空间和键如何进入文本构造流程。对比 AsCultureInvariant 的入口。哪些参数根本没有传过去？
2. 找 FText::Format 与 FTextFormat，跟到命名参数被取出的地方。修改模板中的参数顺序，调用方代码不用动。若每帧反复构建相同格式，先检查是否可以只在数量变化时刷新。
3. 找 FText::AsNumber，比较数量 3 和 12345 的显示。数字是否分组取决于区域格式和选项。语言影响译文，区域设置影响数字格式，两者可独立变化。
4. 在 UMG 蓝图添加两个 Text Block。第一条用 Format Text 节点填入模板，连接 Item、Count。第二条先把结果变成 String，再通过不变文本路径显示。检查蓝图自动生成的文本身份，不要假定它会自动复用 C++ 里的 PickupMessage。

## 五、编辑器能切换，手机为什么不行 · 15 分钟

打开[交互实验](../../demos/advanced/031-ftext-localization.html)。依次改变显示语言、模板翻译可用性和数量。注意模板缺失时只回退模板，物品译名仍可能正确。模型固定了两种语言与回退规则，不加载真实本地化资源。

在独立练习项目中用 Localization Dashboard 建立或选择游戏目标，确认收集范围覆盖测试模块代码和相关资产。加入目标语言，收集后搜索 PickupMessage 和 IronOre，填入译文并编译本地化资源。在独立游戏进程中比较两种语言，再用包含目标语言的 Development 包验证。

| 观察 | 下一项检查 |
| --- | --- |
| 一条键也搜不到 | 模块路径是否在收集范围，运行时拼接是否缺少可收集的字面量 |
| 只有半句话变了 | 模板与 Item 的键分别是否存在，是否把其中一段提前转成字符 |
| 编辑器可用，安装包全回退 | Packaging 的本地化语言选择、国际化数据与实际 Stage 的资源 |
| 切换后新提示正确，旧提示不动 | 控件保存的是带历史的 FText 还是字符串快照，是否有后续逻辑覆盖 |

**验收**　语言切换前后，实例 ID、模板行名和数量不变，句子语序随翻译改变。下一课把物品名和攻击力从代码移到数据表里。

## 资料与验证范围

[Epic 文本本地化](https://dev.epicgames.com/documentation/unreal-engine/text-localization-in-unreal-engine) · [FText::AsNumber](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FText/AsNumber) · [FText 类型](https://dev.epicgames.com/documentation/unreal-engine/ftext-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 策划把攻击力改到 50，为什么背包仍显示 42？](032-data-table-rows.md) · [返回目录](../README.md)
