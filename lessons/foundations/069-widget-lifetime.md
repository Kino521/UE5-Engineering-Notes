# 第 69 课 · 背包开关三次，为什么刷新回调来了三遍？

[目录](../README.md) · [上一课](068-input-trigger-events.md) · [离线实验](../../demos/advanced/069-widget-lifetime.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

输入日志显示只触发了一次，库存也只减少一瓶，面板却连续播放三次刷新动画。如果继续调 Hold 阈值，方向就错了。给每次刷新加上控件路径，先分清是同一个面板收到三次，还是三个旧面板各收到一次。

![给最后一次广播统计接收者](../../assets/advanced/069-widget-lifetime.svg)

## 一、先把“打开”说准确 · 15 分钟

同事说“关掉背包”，可能只做了 SetVisibility，也可能 RemoveFromParent 后保留引用，还可能每次打开都创建新的 Widget。它们的订阅策略不同。

| 操作 | 需要观察的事实 |
|---|---|
| CreateWidget | 运行时实例是否已执行初始化 |
| 加入父控件 | 底层 Slate 是否发生构建 |
| 仅设为 Collapsed | 实例仍可能订阅并处理背包变化 |
| RemoveFromParent | 从层级移除，持有者可能仍缓存实例 |
| 再次添加 | 同一 UObject 可能再次经历 Construct |

OnInitialized 用于正常运行时非模板实例的一次性初始化。Construct 关联底层 Slate 控件，可能触发多次。业务上的“每次可见”最好由明确的打开和关闭入口控制，不要假定一次开关必然对应一次 Construct 和 Destruct。

## 二、固定按钮和外部数据分开绑定 · 20 分钟

在 BagPanel.h 的 UUserWidget 派生类中声明 UPROPERTY(meta=(BindWidget)) TObjectPtr<UButton> CloseButton 和 UFUNCTION() void HandleClose()。UMG 蓝图中同名按钮勾选为变量，模块依赖 UMG。cpp 包含 Components/Button.h。

~~~cpp
void UBagPanel::NativeOnInitialized()
{
    Super::NativeOnInitialized();
    if (CloseButton)
        CloseButton->OnClicked.AddUniqueDynamic(this, &UBagPanel::HandleClose);
}
~~~

按钮和这个控件实例一起存在。若在 NativeDestruct 把一次性绑定删掉，却只在 NativeOnInitialized 里添加，那么复用实例时按钮可能失效。

外部数据源寿命更长。假设 UBagModel 有一个无参原生多播委托 OnChanged，面板持有 TWeakObjectPtr<UBagModel> Observed 和 FDelegateHandle ChangedHandle。模型由其他对象拥有。

~~~cpp
void UBagPanel::StopObserving()
{
    if (UBagModel* M = Observed.Get())
        M->OnChanged.Remove(ChangedHandle);
    ChangedHandle.Reset();
    Observed.Reset();
}

void UBagPanel::Observe(UBagModel* M)
{
    StopObserving();
    if (!IsValid(M)) return;
    Observed = M;
    ChangedHandle = M->OnChanged.AddUObject(this, &UBagPanel::Refresh);
    Refresh();
}
~~~

打开时 Observe，关闭时先 StopObserving 再隐藏或移除。在 NativeDestruct 调用 StopObserving 兜底，再调用 Super。重新打开必须再次 Observe。Refresh 主动拉取当前状态，补上面板隐藏期间错过的变化。若关闭由快捷键和按钮共同发起，两条路径都经过同一个关闭函数。

## 三、沿源码找重复次数 · 15 分钟

在 Runtime/UMG/Private/UserWidget.cpp 查 UUserWidget::Initialize、NativeOnInitialized、NativeConstruct、NativeDestruct。再到 Slate 包装层搜索 SObjectWidget::ResetWidget，比较移除、释放和 GC 的不同断点。用同一控件路径记录四个计数，不要在设计器预览路径推断运行时频率。

再给 Observe、StopObserving 和 Refresh 打印模型路径、面板路径和一次广播编号。若同一路径重复收到同一次广播，查是否累积 AddUObject。若路径不同，查旧面板是否仍被 UI 管理器缓存。弱绑定并不会阻止仍然活着的隐藏面板响应。

## 四、做一个能区分两种错误的测试 · 15 分钟

[交互实验](../../demos/advanced/069-widget-lifetime.html)只统计最后一次广播，不计打开时主动 Refresh。先复用一个面板，连续打开三次且不解绑。再切换成每次新建并缓存旧面板。虽然都是三次回调，接收实例数却不同。

项目中分别跑十轮隐藏显示和移除再添加。每次关闭后广播一次，打开后再广播一次。验收为关闭时零次，打开时一次，按钮始终能关闭。若按钮能被鼠标点击，手柄按确认却没反应，下一课查的是焦点去了哪里。

## 资料与验证范围

[一次性初始化](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UUserWidget/OnInitialized) · [控件构建](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UUserWidget/Construct) · [按钮](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UButton)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 鼠标能点，为什么手柄确认键没反应？](070-ui-input-focus.md) · [返回目录](../README.md)
