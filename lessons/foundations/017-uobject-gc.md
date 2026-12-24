# 第 17 课 · 关掉背包，谁还在留着图标？

[基础课目录](../README.md) · [上一课](../rendering/016-streaming-virtual-texturing-tile-pool.md) · [下载交互实验](../../demos/advanced/017-uobject-gc.html)

UE5 C++ 基础 · 约 65 分钟 · 2026-12-24 新编

上节课我们缩小了纹理缓存。今天测试又提了一个问题，背包关掉十秒，里面那把剑的图标还在内存里。你准备去改纹理池吗？

先把问题缩小。假如图标只是一个没有 GPU 资源的普通 UObject，关掉背包之后，它凭什么消失？

## 先试试自己管理生死 · 10 分钟

你写了一个背包，打开时创建图标，关闭时释放。第一版跑得很好。后来同事加了装备预览，两边共用同一份图标。现在背包一关，预览怎么办？

可以约定“最后一个使用者离开时释放”。可当面板和数据互相保存对方的引用时，简单的强引用计数会留下一个环。换个问法，从游戏还在使用的对象出发，沿着引擎知道的强引用走，还能走到这张图吗？

![背包关闭前后对比](../../assets/advanced/017-uobject-gc.svg)

试着用手指遮住图中的背包那一行。只要预览到图标的路径还通，图标就有继续存在的理由。再遮住预览那一行，只剩调试器想观察它。你愿意让调试器改变实验结果吗？

## 写成员变量之前，先决定要承担什么责任 · 10 分钟

| 想做的事 | 在可达 UObject 中怎样表达 | 付出的代价 |
| --- | --- | --- |
| 界面存在期间保留图标 | `UPROPERTY(Transient) TObjectPtr<UTexture2D> Icon;` | 必须明确什么时候断开引用 |
| 日志里观察原对象 | `TWeakObjectPtr<UTexture2D> Probe;` | 每次使用前重新 Get 并检查 |
| 保存下次加载的目标 | `UPROPERTY(EditDefaultsOnly) TSoftObjectPtr<UTexture2D> Source;` | 有路径仍可能没有已加载实例 |
| 在当前函数里临时使用 | 经有效性检查的局部裸指针 | 不能据此保证跨帧存活 |

这里的 Transient 用来表达不随常规持久化保存。GC 仍能看到这个反射属性。单写一个普通 C++ 成员，哪怕它的类型叫 TObjectPtr，也不能据此认定收集器会遍历它。普通 C++ 管理器若要报告引用，可另查 FGCObject。

## 跟着一条强引用读源码 · 15 分钟

在 Rider 的引擎源码范围中按表内符号查定义。先从游戏代码中的两个成员开始，带着它们的名字进引擎。

| 在 Engine/Source/Runtime 下查找 | 阅读时只回答一个问题 |
| --- | --- |
| CoreUObject/Public/UObject/ObjectPtr.h 中的 TObjectPtr | 成员赋值时保存的对象引用与原始地址怎么区分？ |
| CoreUObject/Private/UObject/GarbageCollection.cpp 中的 CollectGarbage | 从手动触发进入哪条可达性分析路径？沿当前版本实现跟进 |
| CoreUObject/Public/UObject/WeakObjectPtr.h 中的 FWeakObjectPtr | 找到 ObjectIndex 与 ObjectSerialNumber，为什么只有槽位下标还不够？ |

假设对象表的 42 号槽位原来是剑，回收后被盾复用。只记 42 的观察者可能会把盾当成剑。序列号可以区分同一槽位的两次使用。这个例子解释检查身份的意义，实际 Get 还要判断对象状态。无需强迫引擎复用指定槽位。

```mermaid
flowchart TD
    R["可达的测试 Actor"] --> A["背包属性"]
    R --> B["预览属性"]
    A --> I["同一个临时 UObject"]
    B --> I
    W["弱观察者"] -.-> I
```

图中实线代表本实验可遍历的强引用，虚线只观察。真实引擎还涉及根集合、原生引用报告、集群与增量处理。关掉控件、对象失去可达性、内存释放和 GPU 资源回收要分别观察。

## 上机做一次双持有者实验 · 25 分钟

创建一个空白 C++ Actor，放到测试地图。把下面片段放进类的 public 区域。用临时 UObject 替代纹理，排除编辑器缩略图、资产缓存和渲染线程。保留 Actor 本身，不要在实验中销毁它。

```cpp
UPROPERTY(Transient) TObjectPtr<UObject> Bag;
UPROPERTY(Transient) TObjectPtr<UObject> Preview;
TWeakObjectPtr<UObject> Probe;

UFUNCTION(BlueprintCallable, Category="GCLab")
void StartProbe()
{
    Bag = NewObject<UObject>(GetTransientPackage());
    Preview = Bag;
    Probe = Bag.Get();
}

UFUNCTION(BlueprintCallable, Category="GCLab")
void DropOwner(bool bDropPreview)
{
    if (bDropPreview) Preview = nullptr;
    else Bag = nullptr;
}

UFUNCTION(BlueprintCallable, Category="GCLab")
void InspectProbe()
{
    UE_LOG(LogTemp, Display, TEXT("Bag=%d Preview=%d Alive=%d"),
        Bag.Get() != nullptr, Preview.Get() != nullptr, Probe.IsValid());
}
```

在关卡蓝图引用这个 Actor，BeginPlay 调 StartProbe。按键 1 调 DropOwner(false)，按键 2 调 DropOwner(true)，按键 3 调 InspectProbe。PIE 中让游戏视口获得焦点。每轮只做一个动作，在开发控制台执行 `obj gc`，等本轮 GC 完成后再按 3。若该分支没有这条命令，使用蓝图 Collect Garbage 节点，在后续帧检查，别把同帧日志当成完成信号。

| 操作 | Bag | Preview | 预期 Alive |
| --- | --- | --- | --- |
| 刚启动 | 1 | 1 | 1 |
| 按 1，再 GC | 0 | 1 | 1 |
| 再按 2，再 GC | 0 | 0 | 无其他强引用时为 0 |

如果最后仍为 1，先确认没有重复调用 StartProbe，再确认收集确实执行了。最后检查是否另有对象保存引用。不要为了让日志好看直接重置 Probe，那会把观察结果抹掉。

## 回到手机上的背包 · 5 分钟

在背包的图片 Brush、预览控件、缓存管理器分别查谁还保存纹理。只断开一个持有者再测。若弱观察已经失效而显存曲线仍平，下一步改查纹理池和渲染资源的释放时机。强制 GC 会影响帧时间，只用于隔离实验。

**复盘**　如果把 Probe 改成反射强引用，最后一行为什么可能永远是 1？下一课再加一个难题，格子还活着，但它已经换成了另一件装备。

[对象指针与 GC](https://dev.epicgames.com/documentation/unreal-engine/object-pointers-in-unreal-engine) · [UObject 生命周期](https://dev.epicgames.com/documentation/unreal-engine/unreal-object-handling-in-unreal-engine) · [TWeakObjectPtr](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Core/TWeakObjectPtr_1)

---

**动手复盘**　将上方 HTML 下载至本地浏览器打开。先关背包并模拟 GC，再关预览并模拟 GC。试试把操作顺序反过来。 图示与网页为教学模型。源码以 UE 5.8 为阅读目标，官方链接可能默认展示新版。尚未在定制分支编译或完成设备验证。

[继续第 18 课 · 异步加载与列表复用](018-async-icon.md)
