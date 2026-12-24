# 第 18 课 · 快速滑动背包，为什么图标会显示错位？

[基础课目录](../README.md) · [上一课](017-uobject-gc.md) · [下载交互实验](../../demos/advanced/018-async-icon.html)

UE5 C++ 基础 · 约 65 分钟 · 2026-12-24 新编

你在手机上快速划过一排装备。手指停下，格子写着“盾”，图标先是盾，过了一瞬间又变成剑。资源文件没错，控件也没有销毁。昨天学的弱指针为什么救不了它？

## 把故障慢放 · 10 分钟

列表为了节约创建控件的开销，可以把同一个格子交给不同装备使用。假设剑首次访问要等存储读取，盾恰好已经在缓存中。下面是手工构造的时间线，数字用来推演先后关系。

![旧请求晚到覆盖了新图](../../assets/advanced/018-async-icon.svg)

拿纸写下两列，左边是当前绑定，右边是显示图标。每次回调都直接写图标，第 90 ms 右边会变成什么？再加上 `if (WeakCell.IsValid())` 试一次。格子一直都活着，所以两次检查都会成功。

## 为什么要给每次绑定发一个编号 · 10 分钟

最简单的修复是同步加载，等剑显示完了才允许绑定盾。这样延迟会落在滚动操作上。我们想保留异步加载的好处，同时给回调一个办法判断“我还负责这个格子吗”。

比较物品 ID 能解决剑换盾。再试剑 → 盾 → 剑，第一把剑的旧请求和第三次绑定的 ID 相同，皮肤、品质或选中状态却可能已经变了。给每次绑定分配递增编号，回调带着发起那一刻的副本回来。只允许当前编号提交显示结果。

```mermaid
flowchart TD
    A["加载完成，回到游戏线程"] --> B{"格子仍有效？"}
    B -->|否| X["放弃本次显示"]
    B -->|是| C{"绑定编号仍相同？"}
    C -->|否| X
    C -->|是| D{"纹理已取得？"}
    D -->|是| E["保存强引用并设置图片"]
    D -->|否| F["保留占位图并记录路径"]
```

## 读一次真实接口 · 15 分钟

在 Engine/Source/Runtime/Engine 下打开 Classes/Engine/StreamableManager.h 和 Private/StreamableManager.cpp。不同分支可能把重载和委托适配放在头文件中。

1. 从项目的 `UAssetManager::GetStreamableManager()` 跳转到 `RequestAsyncLoad`。看你选中的重载怎样接收 FSoftObjectPath 和完成委托。记录目标路径，已经加载的资产也要纳入测试。
2. 在完成委托内观察 `Source.Get()`。软引用记录目标，Get 用来取当前解析出的对象。它可能为空。不要在失败分支里偷偷补一次同步加载，否则滚动卡顿会回来。
3. 进入 `FStreamableHandle::CancelHandle` 和 `ReleaseHandle`。取消未完成请求与释放保活责任有不同语义。追踪完成委托与取消委托各走哪条分支。不要依赖取消去撤销已经写入界面的结果，也不要假定共享的底层 I/O 一定停止。

## 最小实现 · 15 分钟

下面是 UUserWidget 派生类的成员片段，类名示例为 UBagCell。项目需要 UMG，头文件按需包含 Engine/AssetManager.h、Engine/StreamableManager.h、Engine/Texture2D.h 和 Components/Image.h，生成头保持最后。蓝图子类中准备同名 Image 控件 Icon。所有绑定、释放与 UI 写入都在游戏线程处理。

```cpp
UPROPERTY(meta=(BindWidget)) TObjectPtr<UImage> Icon;
UPROPERTY(Transient) TObjectPtr<UTexture2D> Displayed;
TSharedPtr<FStreamableHandle> Pending;
uint64 Generation = 0;

void ClearBinding()
{
    ++Generation;  // 先让旧结果失效
    auto Old = MoveTemp(Pending);
    if (Icon) Icon->SetBrushFromTexture(nullptr);
    Displayed = nullptr;
    if (Old) Old->CancelHandle();
}

void BindIcon(TSoftObjectPtr<UTexture2D> Source)
{
    ClearBinding();
    if (Source.IsNull() || !Icon) return;
    const uint64 Ticket = Generation;
    TWeakObjectPtr<UBagCell> WeakCell(this);
    Pending = UAssetManager::GetStreamableManager().RequestAsyncLoad(
        Source.ToSoftObjectPath(),
        FStreamableDelegate::CreateLambda([WeakCell, Ticket, Source]()
        {
            UBagCell* Cell = WeakCell.Get();
            if (!Cell || Cell->Generation != Ticket || !Cell->Icon) return;
            if (UTexture2D* Loaded = Source.Get())
            {
                Cell->Displayed = Loaded;
                Cell->Icon->SetBrushFromTexture(Loaded);
            }
            else
            {
                UE_LOG(LogTemp, Warning, TEXT("Missing %s"),
                    *Source.ToSoftObjectPath().ToString());
            }
            Cell->Pending.Reset();
        }));
    if (!Pending)
        UE_LOG(LogTemp, Warning, TEXT("Request failed %s"),
            *Source.ToSoftObjectPath().ToString());
}
```

接入列表时，在收到新数据时调用 BindIcon，在条目释放和控件退出时调用 ClearBinding。这里清空图片作为占位，正式项目可使用常驻小图。若封装层允许同步回调或重入，需要在接收返回句柄前再次核对代次。示例使用默认非托管句柄，不适用于由管理器长期持有的托管句柄。

**回头看第 17 课**　Pending 是管理普通 C++ 句柄的共享指针。Displayed 是 GC 可见的纹理引用。把加载结果保存好再放开请求句柄，才能明确谁负责后续显示。若过期回调先执行 Pending.Reset() 再检查编号，就可能误清新请求。

## 在手机上怎样复现 · 15 分钟

先用离线实验手动指定完成次序。进项目后把数据绑定、实际加载与提交图片拆开。在测试构建用两个定时器模拟结果，先提交盾，再提交剑。延迟期间用可达对象上的反射属性保存试验纹理，避免把 GC 干扰混进这个实验。刻意保留两次模拟回调，以免真实取消逻辑提前过滤掉反例。

| 对照 | 只改变什么 | 需要观察的结果 |
| --- | --- | --- |
| A | 只检查弱指针 | 同一格子两次都有效，晚到的剑覆盖盾 |
| B | 增加编号检查 | 盾保留，旧结果被拒绝 |
| C | 加载途中释放条目，控件留在池中 | 即使没有下次绑定，也不能再写入旧图 |
| D | 当前路径加载失败 | 显示占位，记录路径，不能沿用上一件装备 |

随后恢复真实加载，在 Development 包中分别第一次进入和第二次进入背包，记录 Cell、Ticket、当前 Generation、路径和是否应用。若只有 Android 失败，先核对目标包是否 Cook 并随对应分片交付。若回调命中正确且图仍错，下一处断点放在最终设置 Brush 的调用者，检查有没有第二个写入来源。

**复盘**　一个控件活着，一个请求成功，一张图可以显示。这是三个独立判断。你能在日志中为每个判断指出一条证据吗？

[异步资产加载](https://dev.epicgames.com/documentation/unreal-engine/asynchronous-asset-loading-in-unreal-engine) · [RequestAsyncLoad](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStreamableManager/RequestAsyncLoad) · [FStreamableHandle](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStreamableHandle)

---

**动手复盘**　将上方 HTML 下载至本地浏览器打开。先让盾返回，再让剑返回。打开编号检查，重复同一顺序。 图示与网页为教学模型。源码以 UE 5.8 为阅读目标，官方链接可能默认展示新版。尚未在定制分支编译或完成设备验证。

[继续第 19 课 · 智能指针与所有权](019-smart-pointer-ownership.md) · [返回目录](../README.md)
