# 第 20 课 · 背包开了三次，为什么一次更新响三次？

[基础课目录](../README.md) · [上一课](019-smart-pointer-ownership.md) · [离线实验](../../demos/advanced/020-delegate-lambda-lifetime.html)

UE5 C++ 基础 · 约 65 分钟 · 2026-12-24 新编

背包打开、关闭，重复三轮。点一次强化，界面刷新三次。有人准备给按钮加防抖。等一下，先在发事件和收事件的地方各记一笔。

## 一、先查哪一侧重复了 · 10 分钟

教学日志里，B 是广播序号，Cell 是格子实例编号，Bind 是我们自己在每次注册时分配的流水号。

~~~text
Send    B=8 Item=101
Receive B=8 Cell=4 Bind=1
Receive B=8 Cell=4 Bind=2
Receive B=8 Cell=4 Bind=3
~~~

三个回调的 B 相同，格子也相同，只有注册编号不同。现在给按钮加防抖，一次点击仍会触发三次刷新。若实际记录是 B=8、9、10，方向就变了，应先检查发送方。若三个 Cell 各不相同，可能是几个预览同时在听。

![三次打开后分别注册三条和一条的时序](../../assets/advanced/020-delegate-lambda-lifetime.svg)

## 二、为什么引入委托 · 10 分钟

第一版模型直接调用 Bag.Refresh()，很容易调试。加上装备预览、红点、任务提示后，模型开始知道每个界面什么时候在场。有个界面消失，模型又得决定该不该调它。

换个分工。模型只发布“物品 101 发生变化”。需要更新的界面自己登记，退出时撤销。发布者少了对具体界面的依赖，代价是一次 Broadcast 背后可能有多个接收者。调试时必须能回答谁订阅了几次。

| 希望表达什么 | 选择 | 需要注意 |
| --- | --- | --- |
| 一个处理者计算结果 | 原生单播 Delegate | 调用前确认绑定或定义缺省结果 |
| 多个观察者收到同一事件 | 原生多播 Delegate | 不依赖回调执行顺序，不通过返回值汇总结果 |
| 蓝图也要订阅 | 动态多播委托和 BlueprintAssignable 属性 | 需要反射支持，API 和本课原生 Lambda 例子有区别 |

## 三、用一个最小实验复现重复绑定 · 10 分钟

把这段放在测试模块 .cpp。只需要 CoreMinimal.h。先预判两个广播各打印几次，再单步执行。

```cpp
DECLARE_MULTICAST_DELEGATE_OneParam(FOnLabItemChanged, int32);

static void RunDelegateLab()
{
    FOnLabItemChanged Changed;
    TArray<FDelegateHandle> Handles;
    for (int32 Index = 1; Index <= 3; ++Index)
    {
        Handles.Add(Changed.AddLambda([Index](int32 ItemId)
        {
            UE_LOG(LogTemp, Display, TEXT("Bind=%d Item=%d"), Index, ItemId);
        }));
    }
    Changed.Broadcast(101);
    Changed.Remove(Handles[0]);
    Changed.Remove(Handles[1]);
    Changed.Broadcast(102);
}
```

第一次应该看到三条 101，不要求顺序。第二次只剩 Bind=3。Index 按值捕获，闭包保留注册那一刻的值。若写成按引用捕获，循环变量在广播之前就已结束生命周期，读取它会产生未定义行为。不要运行故意悬空的版本。

假如只保存最后一次 Add 返回的句柄，前两次登记依旧存在。覆盖 FDelegateHandle 变量不会自动向发布者发送 Remove。直接 Clear 虽然能清空这次实验，也会误删真实项目里别人的登记。

## 四、让注册时间与格子使用时间一致 · 15 分钟

假设物品模型是一个可被共享的普通 C++ 对象，格子是池化 UUserWidget。将下面模型放在类外，沿用上面的委托声明。

```cpp
struct FBagSignals
{
    FOnLabItemChanged Changed;
};
```

以下为格子类成员片段。模型由外部系统持有。这里选择 AddUObject，目标是原生 UObject 成员函数，无需把它写成 UFUNCTION。

```cpp
TWeakPtr<FBagSignals> Source;
FDelegateHandle Binding;
int32 BoundItem = INDEX_NONE;

void StopListening()
{
    if (auto Old = Source.Pin())
    {
        if (Binding.IsValid())
            Old->Changed.Remove(Binding);
    }
    Binding.Reset();
    Source.Reset();
    BoundItem = INDEX_NONE;
}

void ListenTo(const TSharedRef<FBagSignals>& Model, int32 Item)
{
    StopListening();
    Source = Model;
    BoundItem = Item;
    Binding = Model->Changed.AddUObject(this, &UBagCell::OnItemChanged);
}

void OnItemChanged(int32 Item)
{
    if (Item != BoundItem) return;
    UE_LOG(LogTemp, Display, TEXT("Refresh item %d"), Item);
}
```

为什么 Source 和 Binding 要一起记住？如果先把 Source 改成新模型，再执行 Remove，你就在新发布者的列表里查旧登记。即使编号仍有效，也无法说明它此刻仍在某个列表里。

池化格子接到新数据时调用 ListenTo，条目释放时调用 StopListening，控件退出时再调用一次作为兜底。接入 UListView 时在实现 IUserObjectListEntry 的类里查 NativeOnListItemObjectSet 和 NativeOnEntryReleased，并保留接口要求的基类行为。隐藏控件不保证销毁，弱绑定也不会根据可见性自动退订。

## 五、换成 Lambda，哪些东西要捕获 · 10 分钟

如果需要保存本次绑定的物品编号，可以用下面的片段**替换** ListenTo 末尾的 AddUObject。不要把两种写法同时注册。

```cpp
Binding = Model->Changed.AddWeakLambda(this, [this, Item](int32 ChangedId)
{
    if (ChangedId == Item && BoundItem == Item)
        OnItemChanged(ChangedId);
});
```

AddWeakLambda 关联的是传入的 UObject。它不能替捕获的其他裸指针判断寿命，也不能判断仍然活着的同一格子是否已经重复订阅。若在回调中再启动异步加载，已发出去的请求还要用[第 18 课](018-async-icon.md)的代次规则单独判断。

在 `Engine/Source/Runtime/Core/Public/Delegates` 从 `DelegateSignatureImpl.inl` 查 AddUObject、AddWeakLambda 和 Broadcast。跟着 Add 返回值去看委托实例如何获得句柄，再跟 Remove 看它在哪一个调用列表上操作。查 DelegateInstancesImpl.h 中匹配当前绑定方式的实例，比较目标有效性检查和实际执行点。模板可能被内联，可先从上面的 RunDelegateLab 单步进入。

```mermaid
flowchart TD
    A["一次强化"] --> B["发布者 Broadcast"]
    B --> C{"目标对象还有效？"}
    C -->|否| D["弱绑定跳过"]
    C -->|是| E{"当前条目关心这个物品？"}
    E -->|是| F["更新界面"]
    E -->|否| G["忽略本次事件"]
```

## 六、在背包里验收 · 10 分钟

打开[离线实验](../../demos/advanced/020-delegate-lambda-lifetime.html)，连续开关三次再广播。此时界面已经关掉，模型仍在。接着开启配对退订，重复操作。最后打开背包不关闭，再广播。

| 现场 | 正确行为 |
| --- | --- |
| 格子释放后，旧模型广播 | 此格子收到 0 次 |
| 同一格子连续绑定同一模型三次 | 一次变化只刷新 1 次 |
| 从模型 A 切到 B，A 再广播 | 此格子收到 0 次 |
| 两个可见格子都预览同一物品 | 各刷新 1 次 |

在 Development 包里给广播和接收同时打序号。统一在游戏线程处理本例的绑定、广播和 UI 更新。若生产者在工作线程，先把必要数据和安全的对象标识交给游戏线程，再核验目标。委托本身不负责把 UI 调用切到游戏线程。

**验收题**　只把 AddLambda 换成 AddWeakLambda，重复刷新就会消失吗？想想池中的格子究竟有没有被销毁。

[Epic 多播委托](https://dev.epicgames.com/documentation/unreal-engine/multicast-delegates-in-unreal-engine) · [UE 委托概述](https://dev.epicgames.com/documentation/unreal-engine/delegates-and-lambda-functions-in-unreal-engine) · [AddWeakLambda 接口](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/Delegates/TMulticastDelega-_1/AddWeakLambda?application_version=5.5)（旧版接口参考）

---

将 HTML 下载到本地浏览器打开。网页为教学模型，已验证交互逻辑。源码以 UE 5.8 为阅读目标，官方链接可能展示其他版本。C++ 片段未在项目中编译，真机结果待验证。

[继续第 21 课 · 线程安全](021-thread-safety.md) · [返回目录](../README.md)
