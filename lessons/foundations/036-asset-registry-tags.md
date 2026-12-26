# 第 36 课 · 只找传说装备，得把每件配置都加载一次吗？

[目录](../README.md) · [上一课](035-primary-asset-id.md) · [离线实验](../../demos/advanced/036-asset-registry-tags.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

活动页要展示品质不低于 4 的装备。第 35 课能拿到 ID，但名字里没有品质。你可以循环加载所有配置，再逐个检查 Rarity。代价是玩家还没选中第一件，你已经创建了许多用不到的对象。

假设目录里有四项。第四项的品质暂时未知。下图的筛选结果里，未知和品质不够用了不同颜色。为什么值得分开？

![已登记的四件展示配置](../../assets/advanced/036-asset-registry-tags.svg)

## 一、先画一张小卡片 · 10 分钟

想象图书馆把作者和出版年份写到目录卡上。只想找某年出版的书，查卡片比翻完整本书方便。但每多一个可检索字段，目录本身也会变大，还要保证卡片随原书更新。

UE 的 Asset Registry 保存资产元数据。FAssetData 是查询时拿到的记录。这里用整数 Rarity 做筛选，展示网格仍是配置里的软引用。只把经常用于发现和筛选的字段放进索引，不要把整段本地化说明或每个玩家实时变化的强化值复制进去。

| 问题 | 从哪里回答 |
| --- | --- |
| 哪些配置已被主资产管理器识别 | 第 35 课的 ID 列表 |
| 已识别配置的品质是多少 | FAssetData 上的标签 |
| 玩家有没有这把剑 | 玩家背包实例 |
| 预览使用哪个运行时对象 | 选中后单独请求加载 |

## 二、在资产上增加一个能被检索的属性 · 10 分钟

延续第 35 课的 UBagPrimaryLab。在 public 区域加入下面的成员，编译后重新打开练习资产。

~~~cpp
UPROPERTY(EditAnywhere, BlueprintReadOnly, AssetRegistrySearchable,
          Category="Catalog", meta=(ClampMin="1", ClampMax="5"))
int32 Rarity = 1;
~~~

为 DA_Twin 设 5，DA_Hammer 设 3。保存，确认扫描目录覆盖二者。新增标志不会自动替每一份旧文件重写磁盘元数据。要验证重启后的表现，先保存相关资产，再关掉资产编辑器，用新的编辑器进程或独立游戏重新查询。

这里的 1 是配置默认值。标签缺失意味着没有读到可靠的值。把它也当成 1，就会把漏保存的传说装备悄悄藏起来。

## 三、写一个只读名单的探针 · 15 分钟

在测试模块 .cpp 引入下面的头文件。调用时机与上一课一样，等主资产注册完成。这个版本用 Asset Manager 取已经扫描过的记录，没有主动调用 GetAsset。

~~~cpp
#include "CoreMinimal.h"
#include "Engine/AssetManager.h"
#include "AssetRegistry/AssetData.h"

static void AuditRarityLab(int32 MinRarity)
{
    UAssetManager& M = UAssetManager::Get();
    TArray<FPrimaryAssetId> Ids;
    M.GetPrimaryAssetIdList(FPrimaryAssetType(TEXT("BagShowcaseLab")), Ids);
    const FName Tag(TEXT("Rarity"));
    for (const auto& Id : Ids)
    {
        FAssetData Info;
        if (!M.GetPrimaryAssetData(Id, Info))
        {
            UE_LOG(LogTemp, Warning, TEXT("No record %s"), *Id.ToString());
            continue;
        }
        int32 Value = 0;
        if (!Info.GetTagValue(Tag, Value) || Value < 1 || Value > 5)
        {
            UE_LOG(LogTemp, Warning, TEXT("Check Rarity %s"), *Id.ToString());
            continue;
        }
        UE_LOG(LogTemp, Display, TEXT("%s rarity=%d selected=%d"),
            *Id.ToString(), Value, Value >= MinRarity);
    }
}
~~~

调用 AuditRarityLab(4)，预期两项都有数值，仅 DA_Twin 通过。再把读取标签的名字临时改为 RarityMissing。两条都应进入待检查分支。这个对照验证读取失败处理，不能替代一次真实打包后的标签保留测试。

如果要直接通过 IAssetRegistry 做更广的查询，先在对应模块 Build.cs 加入 AssetRegistry 依赖。用 FARFilter 指定包目录和类，按需要决定是否递归。目录查询可能找到未被 Asset Manager 注册的配置，两张名单的来源不同。

## 四、从筛选断点走到资产注册表 · 15 分钟

按这个顺序查源码，目标是知道哪一步可能加载对象。

1. 在 Engine/Source/Runtime/Engine/Private/AssetManager.cpp 搜 GetPrimaryAssetData。跟一个有效 ID，检查它怎样定位资产记录。再用错误类型的 ID 调同一接口。
2. 在 Runtime/CoreUObject/Public/AssetRegistry/AssetData.h 查 GetTagValue，观察标签不存在时的返回值。再查 GetAsset 的说明和调用路径。未加载时，这个便利函数可能触发实际加载，所以不要为了打印名字而对每项调用它。
3. 在 Runtime/AssetRegistry/Public/AssetRegistry/IAssetRegistry.h 查 GetAssets。对比先按目录和类缩小范围，再读取整数阈值的方案。精确标签值过滤与“大于等于 4”有不同语义。
4. 从 UObject 的 GetAssetRegistryTags 相关重载和资产保存流程回查元数据如何生成。若自定义实现覆盖了父类行为，检查是否保留了父类贡献的标签。

## 五、给每一条消失的记录一个理由 · 15 分钟

打开[交互实验](../../demos/advanced/036-asset-registry-tags.html)。阈值从 3 调到 5，再给最后一条补上品质 5。蓝色表示已知但未通过，橙色表示未知。记录通过数与未知数。网页额外使用了两份模拟记录，方便看边界。

~~~mermaid
flowchart TD
    A["活动页找不到一件装备"] --> B{"主资产 ID 列表中有它吗？"}
    B -->|否| C["查第 35 课的扫描规则"]
    B -->|是| D{"记录和品质标签有效吗？"}
    D -->|否| E["查保存、Cook 和标签过滤"]
    D -->|是| F["查阈值、玩家状态和 UI 筛选"]
~~~

分别在编辑器和 Development 包记录同一 ID、路径、标签是否存在及数值。若只有手机缺标签，确认安装的是同一批 Cook 产物，并查看项目对运行时注册表标签的裁剪设置。不要立即把所有配置改为同步加载。

**验收题**　有 100 条记录，合格 12 条、不合格 85 条，剩下 3 条怎么办？数量必须能对上。给未知项单独留出诊断信息。下一课让列表只加载小图，进入详情才加载网格。

## 资料与验证范围

[Asset Registry](https://dev.epicgames.com/documentation/unreal-engine/asset-registry-in-unreal-engine) · [获取主资产记录](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/GetPrimaryAssetData) · [读取标签](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/FAssetData/GetTagValue)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 列表只要图标，怎样让预览网格晚一点加载？](037-asset-bundles.md) · [返回目录](../README.md)
