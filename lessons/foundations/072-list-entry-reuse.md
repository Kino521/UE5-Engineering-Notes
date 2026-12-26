# 第 72 课 · 滚动背包后，药水怎么戴上了头盔的红点？

[目录](../README.md) · [上一课](071-list-view-items.md) · [离线实验](../../demos/advanced/072-list-entry-reuse.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

头盔是新物品，药水已经看过。把头盔滚出屏幕，药水先带着红点出现，半秒后连图标也变成了头盔。断点显示药水的数据没有任何错误。先把网络和异步加载关掉，如果红点还在，就知道至少有两个问题。

![同一行先后接收旧状态和迟到图标](../../assets/advanced/072-list-entry-reuse.svg)

## 一、画一张事件账单 · 10 分钟

| 时点 | 行控件 W7 的任务 | 容易遗留的状态 |
|---|---|---|
| t0 | 绑定头盔 A，发起图标请求 | 红点打开 |
| t1 | A 离开可视范围 | 旧委托、未完成请求 |
| t2 | 绑定药水 B | 只写了显示红点的分支 |
| t3 | A 的图标到达 | W7 仍然存活 |

红点在 t2 就已经出错，应该完整覆盖显示状态。图标在 t3 才错，要检查完成事件属于哪次绑定。只在 NativeConstruct 写初值覆盖不了这两条路径。

## 二、把每次绑定当作完整交接 · 20 分钟

行类 UBagEntry 继承 UUserWidget 和 IUserObjectListEntry。包含 Blueprint/IUserObjectListEntry.h。给上课的 UBagRowItem 增加 bool bIsNew = false。行中声明 TWeakObjectPtr<UBagRowItem> Current、uint64 Revision = 0，以及绑定的 Badge 和 Icon。以下 ResetPresentation 是项目函数，负责换回占位图、清空文本、停止旧动画并移除数据订阅。

~~~cpp
void UBagEntry::NativeOnListItemObjectSet(UObject* Object)
{
    ++Revision;
    ResetPresentation();
    Current = Cast<UBagRowItem>(Object);
    const auto* Row = Current.Get();
    Badge->SetVisibility(Row && Row->bIsNew
        ? ESlateVisibility::HitTestInvisible
        : ESlateVisibility::Collapsed);
    IUserObjectListEntry::NativeOnListItemObjectSet(Object);
}

void UBagEntry::NativeOnEntryReleased()
{
    ++Revision;
    ResetPresentation();
    Current.Reset();
    IUserListEntry::NativeOnEntryReleased();
}
~~~

假设必需的 BindWidget 控件均已绑定。两个接口基类调用负责把事件路由给蓝图。团队要约定哪一侧绘制红点，避免蓝图在 C++ 设置后又改回去。ResetPresentation 应可重复执行，不能要求必然先收到释放事件才允许下一次绑定。

## 三、把异步结果交给正确的那一轮 · 20 分钟

在绑定成功时保存 Revision 和当前物品身份。下面是回到游戏线程的回调体，Weak 为 TWeakObjectPtr<UBagEntry>，Ticket 和 ExpectedId 都按值捕获，Texture 为已加载并保证本次调用有效的 UTexture2D 指针。

~~~cpp
auto* Entry = Weak.Get();
if (!Entry || Entry->Revision != Ticket) return;
const auto* Item = Entry->Current.Get();
if (!Item || Item->InstanceId != ExpectedId || !IsValid(Texture)) return;
Entry->Icon->SetBrushFromTexture(Texture, false);
~~~

为什么还要编号？把滚动改成 A、B、A，最后一次 A 已换成强化版图标。旧请求和新请求的物品 ID 一样，编号却不同。同一绑定内若再次请求其他图标，还要推进图标自己的请求号。取消过期加载可以节约部分工作，接收检查仍然保留。

## 四、在源码中区分归还和销毁 · 15 分钟

从 Runtime/UMG/Public/Blueprint/IUserListEntry.h 和 IUserObjectListEntry.h 找接口，再到 Private/Components/ListViewBase.cpp 搜 RegenerateAllEntries。记录 NativeOnEntryReleased、NativeOnListItemObjectSet 和 NativeDestruct 的次数。全量重新生成可以释放并重新分配行，不要求每个 UWidget 都销毁重建。

打开[交互实验](../../demos/advanced/072-list-entry-reuse.html)，先绑定 B，关闭复位和回调检查，再逐个开启。最后改为再次绑定 A，观察仅比较 ID 的漏洞。实际验证用固定延迟的测试回调，记录行路径、目标 ID、发起编号、当前编号。验收时药水不能带红点，过期请求不能替换当前图标。

若同一瓶药水数量从 7 变到 6，既没滚动也没换行，谁通知文字刷新？

## 资料与验证范围

[绑定回调](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/IUserObjectListEntry?application_version=5.8) · [释放回调](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/IUserListEntry?application_version=5.8) · [重新生成](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UListViewBase/RegenerateAllEntries)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 数量从 7 变成 6，为什么 RequestRefresh 没改文字？](073-list-item-notify.md) · [返回目录](../README.md)
