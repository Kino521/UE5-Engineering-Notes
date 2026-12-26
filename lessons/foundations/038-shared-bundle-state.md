# 第 38 课 · 关掉详情页，为什么商店预览也没了？

[目录](../README.md) · [上一课](037-asset-bundles.md) · [离线实验](../../demos/advanced/038-shared-bundle-state.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

背包列表要小图，装备详情和商城试穿都要同一把剑的网格。关闭详情时有一行代码移除了 Preview，测试发现商店偶尔也要重新加载。删掉卸载逻辑后，连续逛几十件装备，内存又慢慢上涨。

图里两个窗口都在使用 Preview。你能从分组名 Preview 里看出有几个窗口在用它吗？

![一个主资产，三个使用者](../../assets/advanced/038-shared-bundle-state.svg)

## 一、先写谁还需要什么 · 10 分钟

我们只讨论一个主资产 DA_Twin。给每个窗口一次打开分配一个独立的使用者 ID。相同类型的两个窗口也不能共用一个 ID。表里用中文简称代替实际编号。

| 时刻 | 列表 | 详情 | 商店 | 合并后的需求 |
| --- | --- | --- | --- | --- |
| 打开列表 | List | 空 | 空 | List |
| 打开详情 | List | Preview | 空 | List、Preview |
| 打开商店 | List | Preview | Preview | List、Preview |
| 关闭详情 | List | 空 | Preview | List、Preview |
| 再关商店 | List | 空 | 空 | List |

第三、四行的用户发生变化，资源需求却没有变化。只在合并结果变化时请求调整，就能少做两次无效操作。这个使用者登记表是项目层设计，不能假设引擎自动知道哪些窗口正在用资源。

## 二、先用一段同步的纯逻辑算清楚 · 15 分钟

下面的结构只负责收集需求。约定所有操作都在游戏线程，每个主资产 ID 对应一份 FShowNeedsLab。即便同一窗口重复登记，集合也不应该多出一份。

~~~cpp
#include "CoreMinimal.h"

struct FShowNeedsLab
{
    TMap<int32, TSet<FName>> ByWindow;

    TSet<FName> Desired() const
    {
        TSet<FName> Result;
        for (const auto& Pair : ByWindow)
            for (const FName Bundle : Pair.Value)
                Result.Add(Bundle);
        return Result;
    }
};

static void CheckShowNeedsLab()
{
    FShowNeedsLab Needs;
    const FName List(TEXT("List"));
    const FName Preview(TEXT("Preview"));
    Needs.ByWindow.FindOrAdd(1).Add(List);
    Needs.ByWindow.FindOrAdd(2).Add(Preview);
    Needs.ByWindow.FindOrAdd(3).Add(Preview);
    Needs.ByWindow.Remove(2);
    check(Needs.Desired().Contains(Preview));
    Needs.ByWindow.Remove(3);
    check(!Needs.Desired().Contains(Preview));
    check(Needs.Desired().Contains(List));
}
~~~

窗口若从两个组改为只需要一个，应该用新集合替换旧集合，不能只追加。每个窗口结束时撤销自己的记录。若复用同一个格子 ID，晚来的关闭通知可能误删下一次绑定，因此实际令牌还要区分打开代次。

## 三、已发请求，玩家又关了窗口 · 15 分钟

现在考虑一个更棘手的时序。已加载 List，打开详情，发出添加 Preview 的请求。在网格返回之前详情就关了。此刻若只比较已完成的 List 与最新需求 List，会得出“不用做事”。等旧请求完成，管理器却可能还留着 Preview。

把三份状态分开保存。Desired 是所有窗口当前的需求，Applied 是已确认的加载状态，InFlight 是本次正在请求的目标。教学方案让同一个主资产一次只提交一笔变更，后续变化合并到 Desired。

~~~text
窗口需求变化：重新计算 Desired
若已有请求在途：只记录变化，暂不发第二笔
若还没有加载主资产且有人需要：首次加载
否则：新增 = Desired 去掉 Applied，移除 = Applied 去掉 Desired
发起前登记请求编号和目标，允许完成回调在调用期间触发
完成后：核对请求编号，检查实际结果，刷新 Applied，清除在途状态
若成功且最新需求又变了：再做一次差量计算
若失败：保留可用界面，记录原因，等待明确重试条件
~~~

没有窗口与有窗口只要主资产、不需要任何 Bundle 是两种不同状态。可以同时检查 ByWindow.Num()，不要仅凭 Desired 为空就卸载整个主资产。若系统外还有其他使用者，先让它们接入同一协调策略。

## 四、查清引擎承诺到哪里 · 15 分钟

在 Engine/Source/Runtime/Engine/Classes/Engine/AssetManager.h 找 ChangeBundleStateForPrimaryAssets，再进入 Private/AssetManager.cpp。把上一课的 ID 放进 AssetsToChange，调试时逐个观察下列参数。

- AddBundles 和 RemoveBundles 只放这次差异。例子中关商店后只移除 Preview。
- bRemoveAllBundles 会扩大移除范围。共享列表还需要 List 时，不能随手把它打开。
- 对照本地重载的完成委托和返回句柄。Epic 的接口说明指出无需工作时可返回空句柄且仍调用完成委托。不要一看到空句柄就再执行一遍完成逻辑。
- 搜 GetPrimaryAssetHandle 或当前分支的状态查询入口，区分正在改变的请求和已生效状态。记录目标集合、请求编号、回调时最新需求，避免把请求发出当成状态确认。

最后进入 UnloadPrimaryAssets。管理器放掉自己的加载责任之后，其他控件的 Brush、组件和独立句柄仍可能持有对象。商店是否马上丢图不能仅凭这行代码判断。要分别观察对象是否仍有效、管理器是否仍持有，以及下一次打开是否重新请求。

## 五、验收三个关闭顺序 · 10 分钟

打开[交互实验](../../demos/advanced/038-shared-bundle-state.html)。默认三个窗口全开，分别关闭详情和商店。再让列表也关闭。网页只模拟合并层，异步行为按上面的时序独立验证。

| 对照 | 必须满足的结果 |
| --- | --- |
| 先关详情，再关商店 | 第二次关闭之后才允许移除 Preview |
| 先关列表，商店仍开 | 允许移除 List，保留 Preview |
| 详情在首次加载完成前退出 | 过期结果不写入旧 UI，管理状态最终按最新需求调整 |

**复盘**　若商城在玩家刚滑到某件装备时只想“先准备一下”，它真的应该拥有一次长期加载吗？下一课比较预加载与正式使用的寿命。

## 资料与验证范围

[Bundle 状态变更](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/ChangeBundleStateForPrimaryAsset-) · [移除主资产加载](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/UnloadPrimaryAssets) · [资产管理概览](https://dev.epicgames.com/documentation/unreal-engine/asset-management-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 商店还没点开，值得提前加载下一把剑吗？](039-preload-handle.md) · [返回目录](../README.md)
