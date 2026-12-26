# 第 39 课 · 商店还没点开，值得提前加载下一把剑吗？

[目录](../README.md) · [上一课](038-shared-bundle-state.md) · [离线实验](../../demos/advanced/039-preload-handle.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

每次点开武器都要等模型出现。你打算在玩家滑到第一把剑时，先准备下一把。第一次试验很顺，第二次却发现玩家已经滑到第十把，前面九把仍然有加载记录。

“曾经加载过”和“现在仍被谁持有”是两个问题。图中紫色表示临时预取，绿色表示正式展示。假设一次只看一把，向后预取两把。

![商店中的六件装备](../../assets/advanced/039-preload-handle.svg)

## 一、区分猜测和承诺 · 10 分钟

商店猜玩家可能点开一件装备，所以愿意临时花一点内存。这件事有明确的结束条件，物品划出预取范围。玩家真的点开详情以后，展示应由详情的业务生命周期保证，不能再依赖列表下一次滑到了哪里。

| 行为 | 在本课的职责 | 结束时观察什么 |
| --- | --- | --- |
| PreloadPrimaryAssets | 给可能会用的内容保留一个活跃句柄 | 临时需求结束，释放对应预取 |
| LoadPrimaryAsset | 正式加载主资产和所需分组 | 由第 38 课的协调逻辑统一收回需求 |
| 给预览组件设置网格 | 组件实际使用对象 | 控件退出后是否清除了引用 |

预加载不等于管理器已把这项登记成正式加载。不能指望只调用 UnloadPrimaryAsset 或调整正式分组，就替你释放独立预加载句柄。

## 二、把长列表缩成一个移动窗口 · 10 分钟

固定顺序 A、B、C、D、E。每次只预取后面两件。为了便于单独回收，先采用“一个预取目标一份句柄”的练习策略。

| 当前查看 | 临时预取 | 和上一轮相比 |
| --- | --- | --- |
| A | B、C | 新增 B、C |
| B | C、D | B 转正式，保留 C，新增 D |
| E | 空 | 清理 C、D，列表已到末尾 |

如果把 B、C 合成一份预加载请求，两个目标共用一份句柄。只想把 B 移出窗口时，就需要考虑如何继续保留 C。批量提交可以降低调用次数，拆开则容易精确回收。没有必要在第一次实验就同时改变分组、窗口和批量大小。

## 三、把句柄装进明确的拥有者 · 15 分钟

下面是游戏线程使用的练习片段，展示预取句柄保存与退出。为适应不同分支的加载参数重载，提交调用放在下一节单独定位。这里只接收独占管理的预取句柄，请不要把多个系统共用的正式加载句柄交给它。

~~~cpp
#include "CoreMinimal.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"

struct FPreviewWindowLab
{
    TMap<FPrimaryAssetId, TSharedPtr<FStreamableHandle>> Warm;

    void Keep(const FPrimaryAssetId& Id, TSharedPtr<FStreamableHandle> H)
    {
        check(IsInGameThread());
        if (!H || !H->IsActive()) return;
        Warm.Add(Id, MoveTemp(H));
    }

    void Drop(const FPrimaryAssetId& Id)
    {
        check(IsInGameThread());
        TSharedPtr<FStreamableHandle> Old;
        if (Warm.RemoveAndCopyValue(Id, Old) && Old && Old->IsActive())
            Old->ReleaseHandle();
    }
};
~~~

调用 Keep 之前先判断该目标是否已有活跃请求，避免同一 ID 反复提交。这个结构假设每个 ID 固定预取 Preview 一组。若同时还有其他分组，缓存键与拥有权协议也要改变。一个活动句柄说明请求仍有管理关系，不能证明网格已可显示。

**回到第 19 课**　复制 TSharedPtr 会延长句柄对象的寿命。显式 ReleaseHandle 作用在同一个句柄上，其他持有该句柄副本的调用方也会受影响。若加载尚未完成，释放行为可能延后。想取消未完成请求时另查 CancelHandle 的通知约定，别把“停止关心结果”当成“底层读取瞬间停止”。

## 四、跟进引擎的两条不同路径 · 15 分钟

打开 Engine/Source/Runtime/Engine/Classes/Engine/AssetManager.h。在本地分支选择 PreloadPrimaryAssets 的一个重载，按下面的参数表填入，不混用不同版本的完成委托与参数结构。

| 参数 | 练习值 |
| --- | --- |
| AssetsToLoad | 只含 DA_Twin 主资产 ID 的数组 |
| LoadBundles | 仅 Preview |
| bLoadRecursive | 第一轮 false |
| 完成通知 | 记录 ID、请求代次、网格是否已解析 |
| 返回的非空活动句柄 | 交给对应窗口的 Keep |

在 Private/AssetManager.cpp 追踪 PreloadPrimaryAssets 怎样收集路径，再与 LoadPrimaryAssets 的管理状态写入位置对比。检查 bLoadRecursive 为真时对其他主资产的 Bundle 引用怎样展开。它处理的是分组关系，不能理解成替你加载项目里任意深度的所有软引用。

在 Private/StreamableManager.cpp 搜 ReleaseHandle。分别让释放发生在请求完成前和完成后。记录释放意图、实际完成通知、下一次点击是否重新提交。若详情要接管，先建立并验证正式请求，再移除对应预取。旧的预取回调不得重新修改新的详情页。

## 五、做一次可判输赢的对照 · 15 分钟

打开[交互实验](../../demos/advanced/039-preload-handle.html)。选择窗口 0、1、2，先连续前进一格，再模拟从第 1 件跳到第 5 件。网页只表示“下一件是否落在已选预取集合中”，不保证异步资源已就绪。

在目标设备固定操作序列，记录三个数量。N 为实际打开详情次数，H 为打开时目标已由预取准备完毕的次数，W 为预取完成但离开窗口前始终未用的目标数。N 大于零时报告 H/N，同时报告 W、峰值内存、点击到模型可见的 P95。把预取尚未完成的点击单独记下，不要把仅仅提交过也算进 H。

**复盘**　如果预取打开后命中率很高，但玩家第一次点开仍然空白，检查移动端是否真的安装了 Preview 对应的资源。下一课沿着配置、Cook、交付和运行时加载四个环节逐个找证据。

## 资料与验证范围

[预加载的句柄契约](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/PreloadPrimaryAssets?application_version=5.8) · [释放句柄](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStreamableHandle/ReleaseHandle) · [资产管理](https://dev.epicgames.com/documentation/unreal-engine/asset-management-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 编辑器里能预览，为什么 Android 手机上只有占位图？](040-asset-delivery-audit.md) · [返回目录](../README.md)
