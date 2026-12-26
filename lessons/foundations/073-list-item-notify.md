# 第 73 课 · 数量从 7 变成 6，为什么 RequestRefresh 没改文字？

[目录](../README.md) · [上一课](072-list-entry-reuse.md) · [离线实验](../../demos/advanced/073-list-item-notify.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

点击使用药水，日志打印 Count=6，屏幕上仍是 7。你调用 RequestRefresh，下一帧还是 7。把这一行滚出屏幕再滚回来，6 又出现了。这个现象给了一条很有价值的线索，重新绑定时能读到正确数据，问题出在两次绑定之间。

![同一个 Item 只改变数量](../../assets/advanced/073-list-item-notify.svg)

## 一、列表需要知道什么 · 10 分钟

翻到 UListViewBase::RequestRefresh 的接口说明。它安排列表在下一次更新时刷新，关注列表项和展示条目的对应关系。已有 Item 内部某个字段发生变化，需要项目自己把变化传到行。

| 变化 | 合理入口 | 为什么 |
|---|---|---|
| 数量 7 变 6，顺序不变 | Item 通知已绑定行 | 对象身份未变 |
| 数量归零，规则要求移除 | 从列表移除 Item | 成员变了 |
| 按数量排序，7 变 6 导致换位 | 更新字段并重排数据源 | 字段和顺序都变了 |
| 新一批搜索结果到来 | 更新展示集合 | 可见集合可能不同 |

## 二、让数据在变动时说话 · 20 分钟

给 UBagRowItem 添加下面的成员。把原先公开的 Count 移到 private，所有写入口通过 SetCount。本例使用原生无参多播，UI 只在收到变化后读取当前值。

~~~cpp
public:
    DECLARE_MULTICAST_DELEGATE(FOnCountChanged);
    FOnCountChanged OnCountChanged;

    int32 GetCount() const { return Count; }
    void SetCount(int32 Value)
    {
        if (Value < 0 || Count == Value) return;
        Count = Value;
        OnCountChanged.Broadcast();
    }
private:
    UPROPERTY() int32 Count = 1;
~~~

给 UBagEntry 新增 FDelegateHandle CountHandle 和 UTextBlock 类型的绑定控件 CountText。在上课设置 Current 之后调用 BindCount。cpp 包含 Components/TextBlock.h。

~~~cpp
void UBagEntry::BindCount()
{
    if (auto* Row = Current.Get())
    {
        CountHandle = Row->OnCountChanged.AddUObject(
            this, &UBagEntry::RefreshCount);
        RefreshCount();
    }
}

void UBagEntry::RefreshCount()
{
    if (const auto* Row = Current.Get())
        CountText->SetText(FText::AsNumber(Row->GetCount()));
}
~~~

在 ResetPresentation 的最前面，仍能取得旧 Current 时执行以下清理。绑定只从前一课的交接入口进入一次。

~~~cpp
if (auto* Old = Current.Get())
    Old->OnCountChanged.Remove(CountHandle);
CountHandle.Reset();
CountText->SetText(FText::GetEmpty());
~~~

首绑立即读一次，解决离屏期间无人监听的问题。解绑解决旧 Item 广播打扰新行的问题。若 UI 仍不动，比较修改端和绑定端的对象路径，两个实例即使 ID 相同也没有共享委托。

## 三、拿全量重建当诊断对照 · 15 分钟

从 Runtime/UMG/Private/Components/ListViewBase.cpp 跟踪 RequestRefresh 和 RegenerateAllEntries，再到 Slate 的 SListView 查条目生成路径。给绑定、释放、RefreshCount 分别计数。只改一个可见 Item，保持列表大小和滚动位置不变。

~~~mermaid
flowchart TD
 A[修改 Count] --> B{值发生变化吗}
 B -->|否| C[停止]
 B -->|是| D[广播数据变化]
 D --> E{当前有行订阅吗}
 E -->|有| F[只更新该行文字]
 E -->|无| G[下次绑定时读新值]
 D --> H{影响排序吗}
 H -->|是| I[重新排列列表]
~~~

如果全量重建能治好，说明重新绑定路径能刷新，先检查字段通知。全量重建可能同时引起图标请求、动画复位和焦点变化，记录这些副作用。

## 四、离屏变化也要测 · 20 分钟

打开[交互实验](../../demos/advanced/073-list-item-notify.html)，假设十行可见，分别修改一条可见数据和一条离屏数据。比较三种方案的文字写入次数。实验固定列表关系不变，实际刷新可能因其他原因触发额外绑定。

在项目里依次做 7 到 6、6 到 6、离屏时 6 到 5、重新滚回。预期第一步可见行刷新一次，第二步无广播，第三步不要求创建行，第四步首绑显示 5。最后打开按数量排序，把换位纳入验收。即使只改一个 TextBlock，父布局为什么也可能重新计算？

## 资料与验证范围

[刷新契约](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UListViewBase/RequestRefresh) · [重新生成条目](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UListViewBase/RegenerateAllEntries) · [UMG 优化](https://dev.epicgames.com/documentation/unreal-engine/optimization-guidelines-for-umg-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 只改一个数字，为什么旁边的图标也动了？](074-slate-invalidation.md) · [返回目录](../README.md)
