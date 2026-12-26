# 第 40 课 · 编辑器里能预览，为什么 Android 手机上只有占位图？

[目录](../README.md) · [上一课](039-preload-handle.md) · [离线实验](../../demos/advanced/040-asset-delivery-audit.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

手机能列出 DA_Twin 的名称和品质，点开详情却只剩占位图。有人想给整个 Content 目录加 Always Cook。先做个预测：如果网格早就进了活动分片，而设备只安装了首包，这个改动会解决什么？

本课把前五课串成一次故障调查。下图假设网格已经完成目标平台 Cook，但对应分片还没交付给手机。橙色表示本轮最早发现的失败，紫色表示尚不能判断。

![从配置到手机的五份证据](../../assets/advanced/040-asset-delivery-audit.svg)

## 一、先拿到两个名字 · 10 分钟

请测试同事只复现一把剑。记录实际的主资产 ID 和网格对象路径。资产名、行名和最后一段文件名都不能代替完整路径。

~~~text
请求代次 42
主资产   BagShowcaseLab:DA_Twin
分组     Preview
网格     /Game/BagLab/Meshes/SM_Twin.SM_Twin
包名     /Game/BagLab/Meshes/SM_Twin
~~~

先在同一台设备上读取第 35 课的 ID 列表，再查第 36 课的品质标签。二者成功，只说明配置能被发现。网格是另一份数据，必须单独取证。还要把构建号、平台纹理格式、是否使用 IoStore、基础包版本和活动包版本放在日志旁边。

## 二、给每个阶段留一条证据 · 15 分钟

| 阶段 | 采集什么 | 发现失败后先做什么 |
| --- | --- | --- |
| 登记与路径 | ID 能否解析，PreviewMesh 路径与分组是否正确 | 回查目录、基类、资产保存和分组元数据 |
| 目标平台 Cook | 本轮 Cook 的包记录或对应平台产物 | 检查选包依据、平台排除与 Cook 规则 |
| 制包与交付 | 包落在哪个容器，设备是否有兼容的完整文件组且可访问 | 区分没有制包、没有下载、没有挂载 |
| 运行时加载 | 本次请求回调、目标对象类型与有效性 | 对照加载日志找失败依赖、版本或路径 |
| 界面应用 | 同一代次的组件和网格赋值记录 | 查复用、可见性和后续覆盖 |

先收集同一条请求上的证据。不要拿 Windows 的 Cook 结果解释 Android，也不要把昨天的设备包与今天的编辑器内容放在一列。

## 三、在隔离工程做 A、B、恢复 A · 15 分钟

先建立一份可用基线。使用第 35–37 课的展示资产，在支持的 Android Development 目标上完整打包。保留构建日志、输出目录和设备日志。若目标使用分片，确保练习分片可通过项目已有的测试安装流程启用或停用。

1. A 组使用全部必要分片，确认能加载目标网格并显示。若起点就失败，先用表格定位，不要同时调整多项设置。
2. B 组保持相同构建，只让测试安装流程暂不提供目标可选分片。不要修改签名内容，不删除唯一安装副本。若当前项目没有可选交付机制，改用一份指向不存在的测试路径做加载失败对照，并明确记录这次没有验证分片缺失。
3. 恢复 A，在新进程中重新进入相同界面。只要 B 失败而 A 两次都通过，就值得沿差异继续查。若 B 也通过，检查是否已有其他容器提供同一网格、缓存未清或该资源被重复分配。

传统 Pak 可以参考[第 131 课](../packaging/131-pak-list-audit.md)的清单方式。启用 IoStore 时，按[第 132 课](../packaging/132-pak-iostore-zen-loader.md)核对容器包数据。不要因为 UnrealPak 的普通文件列表里搜不到 uasset，就断言这份网格没有 Cook。

## 四、从配置枚举走到真机对象 · 15 分钟

在 Engine/Source/Runtime/Engine/Classes/Engine/AssetManagerTypes.h 找 EPrimaryAssetCookRule。对比 Unknown、AlwaysCook、NeverCook 和 Development、Production 相关枚举。Unknown 表示这条规则未直接决定是否 Cook，仍要沿引用和其他构建规则调查。注意部分旧名字是别名，按当前版本值和注释判断。

接着在 Private/AssetManager.cpp 查 GetPackageCookRule、GetPackageChunkIds 和实际覆盖点。前者关注是否纳入，后者关注归属，具体构建流程还会处理依赖。调试目标是运行 Cook 的进程。把筛选条件放在网格的包名上，不要只停在 DA_Twin。

最后在游戏线程中，用以下片段记录加载完成后的状态。第 37 课的配置头文件需要已编译。传入的 Current 是当前面板的实际代次，不能把请求时的两份副本当成两个值。

~~~cpp
#include "BagPrimaryLab.h"

static void AuditPreviewLab(const UBagPrimaryLab* Data,
                            int32 Ticket, int32 Current)
{
    check(IsInGameThread());
    if (!IsValid(Data))
    {
        UE_LOG(LogTemp, Warning, TEXT("Ticket=%d Config missing"), Ticket);
        return;
    }
    const auto Path = Data->PreviewMesh.ToSoftObjectPath();
    UStaticMesh* Mesh = Data->PreviewMesh.Get();
    UE_LOG(LogTemp, Display,
        TEXT("Ticket=%d Current=%d Path=%s Resolved=%d"),
        Ticket, Current, *Path.ToString(), IsValid(Mesh));
    if (Ticket != Current || !IsValid(Mesh)) return;
    // 在此处接入当前预览组件，并另记赋值结果。
}
~~~

这个探针不发起加载。若路径正确、Resolved=1、代次也匹配，就去查目标组件是否使用了正确的网格。即使赋值成功，镜头距离、组件可见性和材质也能造成空白。避免把所有空白图都归到资源交付。

## 五、现场答题 · 10 分钟

打开[交互实验](../../demos/advanced/040-asset-delivery-audit.html)，选择第一处证据不通过的位置。每次先说出下一条需要的日志，再看提示。顺序是诊断步骤，并不代表引擎逐行调用栈。模型一次只注入一种问题。

- 资产注册表有记录，安装清单无对应分片。先查交付，暂时不要改对象生命周期。
- 配套文件齐全，但回调中网格无效。先检查实际提交的路径和加载失败原因，不能仅靠文件存在断定加载正确。
- 网格有效，Ticket=42，Current=43。丢弃旧回复符合预期。去查第 43 次请求是否正常发出。

**交付一份复盘**　写下构建与设备、最早缺失的证据、只改变了哪一个条件、恢复基线是否成功。没有设备时保留空白，不把网页推演当作测试报告。下一段课程进入模块和构建系统，从添加一个头文件之后出现的编译与链接问题讲起。

## 资料与验证范围

[主资产 Cook 规则](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/EPrimaryAssetCookRule) · [准备分片](https://dev.epicgames.com/documentation/unreal-engine/preparing-assets-for-chunking-in-unreal-engine) · [包的分片 ID](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager/GetPackageChunkIds)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 只搬了一个评分函数，为什么工程就编不过了？](041-module-boundary.md) · [返回目录](../README.md)
