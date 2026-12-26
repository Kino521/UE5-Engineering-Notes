# 第 71 课 · 三千件物品，要创建三千个背包控件吗？

[目录](../README.md) · [上一课](070-ui-input-focus.md) · [离线实验](../../demos/advanced/071-list-view-items.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 70 课把焦点放到一个固定按钮。现在要把背包扩到三千件物品，屏幕只能显示十行。最直观的写法是循环创建三千个控件，把它们塞进 ScrollBox。玩家还没滚动，三千行文本、按钮和图标就都开始初始化了。

![同一个展示槽可以代表不同物品](../../assets/advanced/071-list-view-items.svg)

## 一、把数据和展示拆开计数 · 10 分钟

打开 Runtime/UMG/Public/Components/ListView.h，先读 UListView 的类注释。Item 是列表中的数据对象，Entry 是临时代表它的行控件。虚拟化让屏幕附近的条目按需获得展示控件，离开的控件可以复用。

| 必须长期保存 | 当前行可以暂存 | 不能当作物品身份 |
|---|---|---|
| 物品实例 ID、数量 | 当前文字、按钮高亮 | 排序后的下标 |
| 已选择的物品 ID | 对应 Item 的弱引用 | 某个 Entry 的地址 |

十行可见不保证刚好十个控件。部分可见行、布局和池中闲置对象都会影响观测。虚拟化削减的是展示对象，三千个 Item 和它们直接引用的资源仍有成本。

## 二、搭一个能在断点里认出来的列表 · 20 分钟

在 BagRowItem.h 中包含 CoreMinimal.h、UObject/Object.h 和最后的 BagRowItem.generated.h。使用独立的实例 ID，允许两把同类型的剑有不同耐久。

~~~cpp
UCLASS()
class UBagRowItem : public UObject
{
    GENERATED_BODY()
public:
    UPROPERTY() int32 InstanceId = 0;
    UPROPERTY() int32 Count = 1;
};
~~~

在第 69 课面板中用 BindWidget 关联名为 ItemsView 的 UListView。cpp 包含 Components/ListView.h 和上面的头文件。准备一个继承 UUserWidget 并实现 IUserObjectListEntry 的行蓝图，设为列表的 Entry Widget Class，在 On List Item Object Set 中显示 InstanceId。若蓝图需要直接读取字段，给字段加 BlueprintReadOnly 和 Category，或提供读取函数。

~~~cpp
TArray<UObject*> Rows;
Rows.Reserve(3000);
for (int32 I = 0; I < 3000; ++I)
{
    auto* Item = NewObject<UBagRowItem>(this);
    Item->InstanceId = 10000 + I;
    Rows.Add(Item);
}
ItemsView->SetListItems(Rows);
~~~

只在准备测试数据时执行一次。给列表明确的可视高度，让它负责自己的滚动。若还要在过滤后保留全部数据，在模型中用 UPROPERTY 数组持有完整集合。不要只依赖 Outer 来保证对象存活。

## 三、跟踪一次滚动 · 15 分钟

在 UListView::SetListItems、UListViewBase 的条目生成路径和 FUserWidgetPool::GetOrCreateInstance 下断点。向下滚动两屏，在行的绑定回调打印路径和 InstanceId。比较“创建了多少不同控件”和“收到多少次绑定”，两者很快就会不同。

~~~mermaid
flowchart TD
 A[完整 Item 集合] --> B[当前可视范围]
 B --> C{有可用行控件吗}
 C -->|有| D[从池中复用]
 C -->|无| E[创建行控件]
 D --> F[绑定当前 Item]
 E --> F
 F --> G[滚出后释放绑定]
 G --> D
~~~

若发现一次生成了接近三千个行控件，先查看列表分配到的实际高度、外层滚动容器和行的期望尺寸。若行数正常但首开仍慢，再查数据创建和图标加载是否仍然覆盖全量。

## 四、用一次排序揭穿错误身份 · 20 分钟

打开[交互实验](../../demos/advanced/071-list-view-items.html)，记住第一行 ID，改变起始下标，再反转整个列表。实验固定用第一个展示槽显示窗口首项，真实池不承诺相同复用顺序。

在项目里选中 ID 10200，排序后按 ID 找回对应 Item，再调用 ScrollItemIntoView。若要操作具体控件，等条目生成后核对它仍代表这个 Item。对比滚动前后 GetEntryWidgetFromItem 的结果，屏幕外查不到控件不等于物品丢失。

最后给第一件物品显示一枚红色角标，其他物品没有。快速往下滚，若别的物品也染上红点，下一课就在绑定和释放两个时点抓它。

## 资料与验证范围

[列表虚拟化](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UListView?application_version=5.8) · [对象条目接口](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/IUserObjectListEntry) · [控件池](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/FUserWidgetPool)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 滚动背包后，药水怎么戴上了头盔的红点？](072-list-entry-reuse.md) · [返回目录](../README.md)
