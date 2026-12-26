# 第 34 课 · 三把传奇武器需要专属展示，要给全表加字段吗？

[目录](../README.md) · [上一课](033-table-icon-loading.md) · [离线实验](../../demos/advanced/034-data-asset-boundary.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

背包里有一百件装备，其中三把传奇武器需要专属展示。策划要配置预览网格、镜头距离和数段说明。你准备给表格加三列，负责活动的同事却说，其中两把共用一套展示，月底只想改一次镜头参数。

先画出“谁需要一起改”。下面的数字是独立维护的配置份数，不代表对象大小或磁盘占用。

![按需求共享预览配置](../../assets/advanced/034-data-asset-boundary.svg)

## 一、先问一件比选类型更重要的事 · 10 分钟

两把剑今天用相同镜头距离，明天改其中一把时，另一把该不该跟着变？

若答案是应该，保存两份 180 会让同步依赖人工记忆。更自然的表达是两把剑都指向同一份展示配置。若答案是不应该，它们只是恰巧数值相同，共享反而会引发意外联动。

| 想一起变化的单位 | 适合先尝试的表达 | 成本 |
| --- | --- | --- |
| 所有装备都有的一排数值 | Data Table 的行 | 批量编辑方便，结构调整影响整张表 |
| 可跨装备复用的一组展示参数 | 独立 Data Asset | 可单独引用与调整，增加资产管理工作 |
| 一把武器当前的强化和耐久 | 运行时实例数据 | 需要独立保存和同步，不能回写共享模板 |

若展示字段很少且都要批量平衡，另一张展示表加行名关联也合理。选择独立资产的理由，是这组配置有自己的引用关系和编辑节奏。

## 二、先实现能在编辑器里调的一份配置 · 15 分钟

在游戏模块中建立 BagShowcaseLab.h，下面示例按同模块使用编写。一个类定义字段，内容浏览器中的不同资产保存不同取值。

~~~cpp
#pragma once
#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Engine/StaticMesh.h"
#include "BagShowcaseLab.generated.h"

UCLASS(BlueprintType)
class UBagShowcaseLab : public UDataAsset
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Preview")
    TSoftObjectPtr<UStaticMesh> PreviewMesh;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Preview",
              meta=(ClampMin="10.0", Units="cm"))
    float DistanceCm = 180.0f;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Preview")
    TArray<FText> Pages;
};
~~~

在内容浏览器创建 Data Asset，常见入口是 Miscellaneous → Data Asset。在类选择器中选择 BagShowcaseLab。创建 DA_TwinBlade 和 DA_Hammer。前者设 180 cm，后者设 240 cm。分别选网格，给第一份加两页说明。保存。

角色预览逻辑需要自己读取 DistanceCm 并应用到镜头。编辑器出现一个属性不会自动移动相机。ClampMin 也不能替代运行时校验。比如资源由外部工具生成时，仍应检查距离是否有限、是否在项目允许的范围内。

## 三、把表和资产接起来 · 15 分钟

在练习行头文件中，先于生成头包含 BagShowcaseLab.h。给第 32 课的行结构添加以下成员。请在练习副本操作，结构调整前保留原始 CSV。

~~~cpp
UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Preview")
TSoftObjectPtr<UBagShowcaseLab> Showcase;
~~~

先在编辑器内给两把剑选择 DA_TwinBlade，第三件选择 DA_Hammer。普通装备留空。若 CSV 是唯一权威来源，后续也要把关联写回导入数据。先导出样本学会项目实际的路径格式，再重导入检查，否则手工关联可能被覆盖。

~~~mermaid
flowchart TD
    A["剑 101"] --> D["双剑展示配置"]
    B["剑 105"] --> D
    C["锤 109"] --> E["战锤展示配置"]
    D --> M["按需加载双剑网格"]
    E --> N["按需加载战锤网格"]
~~~

这里有两层软引用。第一个请求完成只说明展示配置可以读取。网格还要从 PreviewMesh 解析或独立加载。切换装备时两次回调都要核对详情页代次。普通装备没有配置时可直接进入通用展示，路径非空却加载失败时另记错误。

**一个常见错误**　玩家拖动镜头后直接改 DA_TwinBlade 的 DistanceCm。另一个窗口接下来读到的也是新值。把资产视作只读模板，进入详情时把默认距离复制到该面板自己的 CurrentDistanceCm。拖动只改局部状态。

## 四、源码跟读 · 15 分钟

从 Engine/Source/Runtime/Engine/Classes/Engine/DataAsset.h 找 UDataAsset 和 UPrimaryDataAsset。用自己创建的两份资产观察下面三个差别。

1. **类与实例**。分别打印两个资产的 GetClass()->GetName() 和 GetPathName()。类型相同，资产路径不同。打开同一份共享配置的两个已加载引用，确认它们是否指向同一个对象。
2. **引用与加载**。从表的 Showcase.ToSoftObjectPath() 记录配置路径。加载完成后再记录 PreviewMesh.ToSoftObjectPath()。在 StreamableManager.cpp 的实际请求入口检查是否两次都提交了正确的路径。已有缓存时不要求一定发生两次磁盘读取。
3. **主资产身份**。跳到 UPrimaryDataAsset 的 GetPrimaryAssetId 实现。对照普通 UDataAsset 的继承路径，观察默认 ID 怎样形成。若将来要按类型枚举、按资源组加载或用主资产规则治理 Cook，才需要进一步设计识别和扫描。改父类本身不能保证交付到手机。

## 五、做一次改动影响试验 · 10 分钟

打开[交互实验](../../demos/advanced/034-data-asset-boundary.html)。调整传奇装备数量和每份配置服务的装备数。模型按连续分组合并，最后一组可能不满。观察维护份数和第一组改动范围怎样一起变化。

在编辑器中只改 DA_TwinBlade 的距离，关闭并重新打开三件装备详情，确认两把剑一起变化，锤保持 240。再复制双剑配置，只有第二把剑指向副本。改原件，验证第二把剑独立。最后在一个窗口拖动镜头，另一个窗口应保持原值。

**验收题**　活动同事希望开服前列出全部传奇展示，却不加载所有预览网格。你现在有资产路径，下一课要解决的是怎样让 Asset Manager 发现这些配置并给它们稳定的查询入口。

## 资料与验证范围

[Data Assets](https://dev.epicgames.com/documentation/unreal-engine/data-assets-in-unreal-engine) · [资产管理](https://dev.epicgames.com/documentation/unreal-engine/asset-management-in-unreal-engine) · [UPrimaryDataAsset](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UPrimaryDataAsset)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 内容浏览器里有两把武器，为什么主资产列表为空？](035-primary-asset-id.md) · [返回目录](../README.md)
