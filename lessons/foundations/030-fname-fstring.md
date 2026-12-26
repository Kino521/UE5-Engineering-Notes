# 第 30 课 · IronSword 和 ironsword，在 UE 里算同一个名字吗？

[目录](../README.md) · [上一课](029-tset-selection.md) · [离线实验](../../demos/advanced/030-fname-fstring.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

策划表里有一行 IronSword。补丁文件又送来一行 ironsword。导入工具按大小写把它们当作两行，游戏里却只查到一条。你会先查 TMap 的哈希实现，还是先看两边怎样定义“相同”？

下面让同一对输入分别走一次严格字符串比较和普通 FName 相等比较。

![名称比较与项目规则](../../assets/advanced/030-fname-fstring.svg)

## 一、把程序要做的三件事拆开 · 10 分钟

你在背包里点开一把剑。对服务器，它是实例 101。对策划表，它来自 IronSword 那一行。对玩家，它叫“铁剑”。把语言切换到英文时，只有第三项需要变。

| 问题 | 本例选择 | 为什么 |
| --- | --- | --- |
| 玩家具体拿着哪一把剑 | 持久的实例 ID | 同一模板可以有多件 |
| 去哪一行取基础攻击 | FName 行名 | 有限且重复使用的标识，项目规定不区分大小写 |
| 原始文件到底写了什么 | FString | 保留输入，明确控制比较与清理 |
| 该向玩家显示什么 | FText | 让本地化系统处理翻译和格式 |

FString 允许编辑和切分内容。FName 复用名称表中的信息，并带有数字部分。已构造的名称可以按身份比较。代价是从文本创建名称本身也有成本，陌生输入还有可能增加名称表条目。不要为了比较一次临时日志或任意用户输入就把每个新字符串变成名称。

## 二、先预测四个结果 · 15 分钟

把函数放在测试模块的 .cpp。先写出每个 check 为什么会成立。这里用 ASCII 标识，避免把不同语言的大小写规则混进实验。

~~~cpp
#include "CoreMinimal.h"

static void CompareRowIdsLab()
{
    const FString A = TEXT("IronSword");
    const FString B = TEXT("ironsword");
    check(!A.Equals(B, ESearchCase::CaseSensitive));
    check(A.Equals(B, ESearchCase::IgnoreCase));

    const FName KeyA(*A);
    const FName KeyB(*B);
    check(KeyA == KeyB);
    TMap<FName, int32> Attack;
    Attack.Add(KeyA, 42);
    Attack.Add(KeyB, 80);
    check(Attack.Num() == 1 && Attack.FindChecked(KeyA) == 80);
}
~~~

两条原始记录确实不同。转换后的键却相等，所以第二次 Add 更新了值。回看第 28 课，哈希碰撞允许不同键共存，这里比较规则已经把两个键认成同一个。

现在把 B 的末尾加一个空格，先暂时去掉上面的断言，分别打印 B.Len()、键是否相等。日志用方括号包住原值，例如 UE_LOG(LogTemp, Display, TEXT("[%s]"), *B)。直接看两行文本，末尾的空格很容易被忽略。

## 三、在数据入口挡住歧义 · 15 分钟

本例给导入器定一个小约定。行名只允许英文字母开头，后接英文字母或数字。拒绝首尾空白、空字符串、保留名 None 和重复键。正式项目若允许下划线、汉字或其他字符，应按自己的协议设定规则。

~~~cpp
static bool TryRegisterLab(const FString& Raw, TMap<FName, FString>& Seen)
{
    if (Raw.IsEmpty() || Raw.Len() > 48) return false;
    auto Letter = [](TCHAR C)
    {
        return (C >= 'A' && C <= 'Z') || (C >= 'a' && C <= 'z');
    };
    if (!Letter(Raw[0])) return false;
    for (TCHAR C : Raw)
        if (!Letter(C) && !(C >= '0' && C <= '9')) return false;
    const FName Key(*Raw);
    if (Key.IsNone() || Seen.Contains(Key)) return false;
    Seen.Add(Key, Raw);
    return true;
}
~~~

这里的 48 是练习设定。工具实际使用时保留文件名、行号和首次出现的原文，同时报出冲突的两行。整批先写临时表，全部验证通过后再发布。否则第 500 行失败时，前 499 行可能已经破坏正在使用的表。

## 四、源码追踪 · 15 分钟

在 Engine/Source/Runtime/Core 内用跳转定义跟三次比较。先找声明，再从实际调用的重载进入，避免读到另一个字符类型的实现。

1. 在 Public/Containers/UnrealString.h 或其包含的实现文件里查 FString::Equals。观察 ESearchCase 参数如何选择比较路径。业务要求严格区分大小写就显式传参，不靠阅读者猜默认值。
2. 进入 Public/UObject/NameTypes.h，找 FName 的相等比较、GetComparisonIndex 和 GetNumber。分开观察身份与显示拼写。某些构建会保留大小写以供显示，不会因此改成区分大小写的普通相等比较。
3. 在 Private/UObject/UnrealNames.cpp 从名称构造和 ToString 反向追踪名称表。比较一次构造和重复比较的工作量。不要把表内索引直接写进存档或网络协议，另一进程的建表顺序可能不同。

**为什么不把行名转回字符串修复原始输入？** 多种写法已经归到同一身份，显示拼写不应承担还原每一份原始输入的责任。应在读入时保留 Raw。

## 五、规则验收 · 10 分钟

打开[交互实验](../../demos/advanced/030-fname-fstring.html)，第二条记录分别切换为不同大小写、末尾空格、另一把剑和 None。观察原文比较、普通名称比较、导入规则这三行。网页使用有限 ASCII 样例，空格用可见标记显示。

再把参数切到严格外部协议。如果服务端明确规定 IronSword 和 ironsword 是两件不同物品，客户端不能直接把这两个外部键作为 FName 存下来。保留严格字符串键，或者设计一张经验证无冲突的内部 ID 映射。

**复盘**　切换语言时，为什么不应该把行名改成“铁剑”？下一课让同一条装备提示在不同语言下改变语序，数据键保持不变。

## 资料与验证范围

[字符串类型总览](https://dev.epicgames.com/documentation/unreal-engine/string-handling-in-unreal-engine) · [FString 比较](https://dev.epicgames.com/documentation/unreal-engine/fstring-in-unreal-engine) · [FName](https://dev.epicgames.com/documentation/unreal-engine/fname-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 切到英文后，为什么背包还在说“获得了”？](031-ftext-localization.md) · [返回目录](../README.md)
