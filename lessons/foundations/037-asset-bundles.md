# 第 37 课 · 列表只要图标，怎样让预览网格晚一点加载？

[目录](../README.md) · [上一课](036-asset-registry-tags.md) · [离线实验](../../demos/advanced/037-asset-bundles.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 36 课筛出了传奇武器。玩家只是滑过列表，你已经开始加载每把武器的三维模型。你可以在代码里手写两份路径清单，可美术换了一把剑，谁负责提醒你把旧路径换掉？

今天让展示配置自己声明“列表用哪些资源，预览还需要哪些资源”。图里的方块表示明确请求的目标，不代表最终内存占用。

![分组请求与实际可用对象](../../assets/advanced/037-asset-bundles.svg)

## 一、让使用场景决定分组 · 10 分钟

先把 DA_Twin 画成一张表。玩家打开背包列表时，只看二维图标。点开详情时列表还在背景，所以图标和网格都需要。若是全屏展示，关闭列表后可以只保留模型需求。

| 使用阶段 | 主资产 | 需要的 Bundle | 交给界面的目标 |
| --- | --- | --- | --- |
| 仅筛选 | 读取注册信息 | 无加载请求 | ID、品质 |
| 显示列表 | DA_Twin | List | 小图标 |
| 侧边预览 | DA_Twin | List、Preview | 小图标和网格 |

第一行没有发起加载。它和“调用 LoadPrimaryAsset 但传空的 Bundle 列表”不同，后者仍在请求主资产本身。

## 二、把两份清单写回配置 · 15 分钟

打开第 35 课的 BagPrimaryLab.h。在生成头之前加上 Engine/Texture2D.h。保留第 36 课的 Rarity，把原来的 PreviewMesh 声明替换成下面两项，不要重复定义同名成员。

~~~cpp
UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Preview",
          meta=(AssetBundles="List"))
TSoftObjectPtr<UTexture2D> Icon;

UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Preview",
          meta=(AssetBundles="Preview"))
TSoftObjectPtr<UStaticMesh> PreviewMesh;
~~~

给 DA_Twin 分配一张独立的小图和一个独立网格。保存并重新加载工程。UPrimaryDataAsset 的保存流程可以从带有这些元数据的软引用生成分组信息。对修改前已存在的资产，要确认重新保存后登记的信息已更新。

为什么坚持用软引用？若同一配置另有一个直接持有该网格的硬引用，主资产本身加载时就可能把网格带进来。把其中一个字段分组，无法抵消另一条依赖。

## 三、先验证两个独立的冷启动场景 · 15 分钟

在 UE 蓝图中查找 Async Load Primary Asset 或对应版本的异步主资产加载节点。在练习 Actor 的 BeginPlay 中，从第 35 课的列表按 ID 选中 DA_Twin，给 Load Bundles 的 Name 数组填 List。完成后检查返回对象，转换为 BagPrimaryLab，分别查看两个软引用已有的对象，不要补同步加载。

第二轮重启独立游戏进程，数组填 List 与 Preview。这样先排除上一轮已驻留的影响。下面的 C++ 探针可以在两轮完成后使用。它单独观察当前状态，不负责发起请求。

~~~cpp
#include "BagPrimaryLab.h"
#include "Engine/AssetManager.h"

static void ReportLoadedLab(const FPrimaryAssetId& Id)
{
    UAssetManager& M = UAssetManager::Get();
    const UBagPrimaryLab* Config =
        Cast<UBagPrimaryLab>(M.GetPrimaryAssetObject(Id));
    if (!Config)
    {
        UE_LOG(LogTemp, Warning, TEXT("Missing %s"), *Id.ToString());
        return;
    }
    UE_LOG(LogTemp, Display, TEXT("Icon=%d Mesh=%d MeshPath=%s"),
        Config->Icon.IsValid(), Config->PreviewMesh.IsValid(),
        *Config->PreviewMesh.ToSoftObjectPath().ToString());
}
~~~

第二轮要验证两个目标都可用。第一轮若网格已经有效，不能直接判定 List 也包含网格。另一个界面、编辑器缩略图、场景引用或缓存都可能保留同一对象。要证明是谁请求的，必须沿提交的路径列表查。

## 四、在源码里追三个集合 · 15 分钟

从 Engine/Source/Runtime/Engine 下开始。公开接口有多种重载，选择与本地分支相符的一条。

1. 找 UPrimaryDataAsset 的 UpdateAssetBundleData 与保存流程，再搜 InitializeAssetBundlesFromMetadata。看传入的是哪个对象，收集出的两个名字和路径是否与属性相符。
2. 在 Private/AssetManager.cpp 的 LoadPrimaryAsset 或 LoadPrimaryAssets 入口记录主资产 ID 与传入的 Bundle 数组。跟进分组解析，观察实际要送往加载器的目标。若 API 版本提供 GetPrimaryAssetLoadList，可用它辅助对照。
3. 转到 StreamableManager.cpp 的 RequestAsyncLoad，比较最后的路径集合。不要预设请求数量等于磁盘读取次数。实际依赖、资源缓存和底层合批都会改变结果。

~~~mermaid
flowchart TD
    A["主资产 ID 与分组名"] --> B["从已登记的分组解析软路径"]
    B --> C["请求主资产和选定目标"]
    C --> D{"完成后对象可用？"}
    D -->|是| E["核对面板代次并显示"]
    D -->|否| F["查路径、注册信息与制品"]
~~~

## 五、用一个反例分清 Bundle 和 Chunk · 10 分钟

打开[交互实验](../../demos/advanced/037-asset-bundles.html)。先只选 List，再让另一个场景硬引用预览网格。此时界面能看到模型已存在，明确请求集合却没有变化。最后试两个分组都关闭，观察主资产本身。

Bundle 描述运行时希望一起加载什么。Chunk 规则描述构建时如何组织交付。即使把网格加入 Preview，手机没有安装存放该网格的活动分片时，单凭分组名也无法把文件变出来。反过来，文件已安装也不等于它已加载到内存。

**验收**　分别写下“请求了哪些路径”“哪些对象已有效”“目标内容是否在本机”三行记录。下一课把列表和详情同时打开，再关闭其中一个，看看谁有权撤掉分组。

## 资料与验证范围

[Asset Bundles](https://dev.epicgames.com/documentation/unreal-engine/asset-management-in-unreal-engine) · [UPrimaryDataAsset](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UPrimaryDataAsset) · [异步资源加载](https://dev.epicgames.com/documentation/unreal-engine/asynchronous-asset-loading-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 关掉详情页，为什么商店预览也没了？](038-shared-bundle-state.md) · [返回目录](../README.md)
