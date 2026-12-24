# 第 19 课 · 背包关了，为什么 C++ 数据还活着？

[基础课目录](../README.md) · [上一课](018-async-icon.md) · [离线实验](../../demos/advanced/019-smart-pointer-ownership.html)

UE5 C++ 基础 · 约 65 分钟 · 2026-12-24 新编

第 18 课有两行成员声明。一个是 `TSharedPtr<FStreamableHandle> Pending`，另一个是 `UPROPERTY(Transient) TObjectPtr<UTexture2D> Displayed`。假如让我把这两个字段统一成一种指针，代码会更好懂吗？

先别改。今天我们把纹理拿走，只留一份普通 C++ 数据。背包里有一把攻击力 42 的剑，右侧预览面板也要看到它。背包关闭之后，预览还能不能继续显示 42？

## 一、先决定谁有权让数据继续存在 · 10 分钟

如果预览只是跟随背包的小窗，背包关闭，小窗就该清空。一份独占数据就够了。如果玩家能把预览钉在屏幕上，用来对比商店里的武器，关掉背包也不能让它消失。你可以给预览复制一份快照，或者让两边共同持有原数据。选择取决于强化武器后，预览是否应该立刻跟着变化。

![两种预览需求下的所有权](../../assets/advanced/019-smart-pointer-ownership.svg)

先问“谁可以独立决定数据还要活多久”。不要看到两个地方读数据，就给两个地方都发强引用。

| 需求 | 选择 | 需要承担的约束 |
| --- | --- | --- |
| 只有背包负责销毁 | `TUniquePtr<FItem>` | 用 MoveTemp 转移所有权。借用者不能活得更久 |
| 两个面板独立持有，允许清空 | `TSharedPtr<FItem>` | 复制会延长寿命，最后一个强引用释放才销毁 |
| 函数要求调用期间一定有共享对象 | `TSharedRef<FItem>` | 不表达空值。只有确认有效后才能从可空指针转换 |
| 悬浮提示只想临时看看 | `TWeakPtr<FItem>` | 使用前 Pin，失败就关闭提示 |
| 目标是 UTexture2D | 回到[第 17 课](017-uobject-gc.md)的 UObject 引用 | UE 普通共享指针不能接管 UObject 的销毁 |

## 二、猜一猜析构日志夹在哪两行之间 · 15 分钟

下面的函数可以放到测试模块的 .cpp，在游戏线程调用一次。先把最后三行盖住。预览关闭时，谁手里还有一份强引用？

```cpp
#include "CoreMinimal.h"
#include "Templates/SharedPointer.h"

struct FBagItemLab
{
    int32 Attack = 42;
    ~FBagItemLab() { UE_LOG(LogTemp, Display, TEXT("Destroyed")); }
};

static void RunItemLab()
{
    TSharedPtr<FBagItemLab> Bag = MakeShared<FBagItemLab>();
    TSharedPtr<FBagItemLab> Preview = Bag;
    TWeakPtr<FBagItemLab> Tip = Bag;
    Bag.Reset();
    {
        TSharedPtr<FBagItemLab> Read = Tip.Pin();
        Preview.Reset();
        if (Read)
            UE_LOG(LogTemp, Display, TEXT("Attack=%d"), Read->Attack);
    }
    UE_LOG(LogTemp, Display, TEXT("CanPin=%d"), Tip.Pin().IsValid());
}
```

按完整语句结束后的状态数，省去构造过程中的临时对象。

| 刚执行完 | 强持有者 | 强引用数 |
| --- | --- | ---: |
| 创建 Tip | Bag、Preview | 2 |
| Bag.Reset | Preview | 1 |
| Read = Tip.Pin | Preview、Read | 2 |
| Preview.Reset | Read | 1 |
| 离开内层花括号 | 无 | 0 |

因此预期先打印 **Attack=42**，随后 **Destroyed**，最后 **CanPin=0**。Pin 成功得到的局部变量会保活目标。若先把 Preview 清空再 Pin，这次连 Attack 那行都不应出现。试着只交换这两句。

**为什么不先 IsValid 再取裸指针？** 检查只是某一时刻的判断。把 Pin 的返回值保存在局部变量里，才能明确覆盖整段使用期。不要把临时 Pin 结果的 Get() 留给下一帧。

## 三、读源码时盯住两次归零 · 15 分钟

进入 `Engine/Source/Runtime/Core/Public/Templates`。用 Rider 跳转定义，建议用带调试符号、少优化的测试构建。在模板内断点太多时，从 RunItemLab 单步进入。

1. 在 `SharedPointer.h` 看 TSharedPtr 的复制构造。对比 Bag.Get() 与 Preview.Get()，两次解引用指向同一份数据。继续跟内部的共享引用计数对象，找复制增加计数的位置。
2. 在同一文件找 `TWeakPtr::Pin`，跟到从弱引用构造共享引用的分支。重点看原强计数已经为零时会走哪里。失效的观察者不能把原对象重新造出来。
3. 到 `SharedPointerInternals.h` 搜 `ReleaseSharedReference`、`DestroyObject` 和 `ReleaseWeakReference`。第一次停在 FBagItemLab 析构处，第二次沿 Tip 离开函数时的弱引用释放路径跟进。不同分支的符号与内联位置以本地定义为准。

```mermaid
flowchart TD
    A["最后一个强引用退出"] --> B["调用对象析构"]
    B --> C{"还有弱观察者？"}
    C -->|有| D["保留控制信息，Pin 失败"]
    D --> E["最后一个弱引用退出"]
    C -->|无| F["可释放控制信息"]
    E --> F
```

这里分开的是对象寿命与控制信息寿命。MakeShared 可以合并分配，析构发生时整块存储未必立刻归还。不要用进程内存数字判定析构有没有执行。

## 四、把一个看似省事的缓存改坏，再修好 · 20 分钟

假设背包行是普通 C++ 对象 Row，它持有一个刷新函数。为让函数随时取得 Row，你在函数里按值捕获了共享指针。

```cpp
struct FRowLab { TFunction<void()> Refresh; };
TSharedPtr<FRowLab> Row = MakeShared<FRowLab>();
TWeakPtr<FRowLab> Watch = Row;
Row->Refresh = [Row]() { UE_LOG(LogTemp, Display, TEXT("Refresh")); };
Row.Reset();
```

外部只剩 Watch，为什么它仍然可以 Pin？沿着 Row → Refresh → 闭包里的 Row 走一圈。外部变量退出时，闭包自己仍持有对象。实验完用 `if (auto Rescue = Watch.Pin()) { Rescue->Refresh = nullptr; }` 拆掉这条边。别把这段故障代码直接留在项目中。

重新创建 Row 和 Watch，把绑定改成下面这样。先调用一次 Refresh，再清空外部 Row，检查 Watch.Pin()。

```cpp
Row->Refresh = [Watch]()
{
    if (auto Current = Watch.Pin())
        UE_LOG(LogTemp, Display, TEXT("Row is alive"));
};
```

在[交互实验](../../demos/advanced/019-smart-pointer-ownership.html)先后关闭背包和预览，再重置，先 Pin 再关两边。第三轮加入自引用，看看为什么两个窗口都关了，析构还没发生。

## 五、回到加载句柄 · 5 分钟

第 18 课清空 Pending 只会放掉调用方持有的那份共享所有权。其他持有者、加载任务的取消、控件内持有的纹理要分别追踪。即使选用线程安全的引用计数模式，多个线程同时修改 Attack 也仍需同步。

**验收题**　若希望预览保留强化前的 42，而背包变成 50，应该共享同一个可变对象吗？先写出预览的业务承诺，再选快照或共同持有。

[Epic 智能指针库](https://dev.epicgames.com/documentation/unreal-engine/smart-pointers-in-unreal-engine) · [共享指针](https://dev.epicgames.com/documentation/unreal-engine/shared-pointers-in-unreal-engine) · [弱指针](https://dev.epicgames.com/documentation/unreal-engine/weak-pointers-in-unreal-engine)

---

将 HTML 下载到本地浏览器打开。网页为教学模型，已验证交互逻辑。源码以 UE 5.8 为阅读目标，官方链接可能展示其他版本。C++ 片段未在项目中编译，真机结果待验证。

[继续第 20 课 · 委托和 Lambda](020-delegate-lambda-lifetime.md)
