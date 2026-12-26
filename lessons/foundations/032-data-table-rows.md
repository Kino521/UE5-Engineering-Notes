# 第 32 课 · 策划把攻击力改到 50，为什么背包仍显示 42？

[目录](../README.md) · [上一课](031-ftext-localization.md) · [离线实验](../../demos/advanced/032-data-table-rows.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 31 课的铁矿已经会切换语言。现在策划把铁剑的基础攻击从 42 调到 50。编辑器里打开数据表，行值确实是 50。背包详情依然显示 42，重开详情又对了。

先做一个决定。玩家昨天拿到的装备，应该跟着今天的平衡调整一起变吗？如果应该，生成装备时复制整份配置，这个决定就值得重新审视。

![IronSword · 基础值与最终攻击分开看](../../assets/advanced/032-data-table-rows.svg)

## 一、把一把剑拆成三份数据 · 10 分钟

| 数据 | 示例 | 谁负责改变它 |
| --- | --- | --- |
| 配置行 | IronSword，基础攻击 42，显示名铁剑 | 策划在版本更新中调整 |
| 玩家实例 | 实例 101，行名 IronSword，强化加成 8 | 游戏逻辑与持久化系统 |
| 显示结果 | 攻击 50 | 使用当前两份输入计算 |

若基础攻击更新为 50，加成仍是 8，最终应显示 58。若图中你看到的是 50，先确定那个数字来自基础攻击还是最终攻击。一条“Attack=50”日志在这里不够用，应同时记录行名、基础值、加成与显示值。

## 二、从表格列推导行结构 · 15 分钟

在练习项目中新建 BagRowLab.h。下面假设实际文件名正是这个名字。生成头写在 include 列表最后，类型放在同一游戏模块内使用。

~~~cpp
#pragma once
#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "BagRowLab.generated.h"

USTRUCT(BlueprintType)
struct FBagRowLab : public FTableRowBase
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    int32 BaseAttack = 0;

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    FText DisplayName;
};
~~~

先编译使编辑器能识别结构。下面是练习 CSV，第一列用作行名。直接导入的文本只用于演示显示，正式本地化要另验文本身份与收集结果。

~~~csv
Name,BaseAttack,DisplayName
IronSword,42,铁剑
WoodShield,3,木盾
~~~

把 UTF-8 CSV 拖入内容浏览器，选择 Data Table 和刚才的行结构，创建 DT_BagLab。打开资产核对两行、两列。若下拉列表没有结构，先查反射生成与模块加载；若列为空，查表头是否对应字段。这里不要再建一个重复的 Name 成员。

把 IronSword 改成 ironsword 再导入会引出第 30 课的名称语义。不要用只差大小写的两个行名表达两把不同武器。

## 三、让缺行和攻击值为零有不同结果 · 15 分钟

在同模块 .cpp 包含 BagRowLab.h。表资产可由练习 Actor 的反射属性指定。入口在游戏线程读取当前表，成功后只把需要的数据复制给调用者。

~~~cpp
static bool TryBaseAttackLab(const UDataTable* Table,
                             FName RowName, int32& OutBase)
{
    if (!Table || RowName.IsNone()) return false;
    const FBagRowLab* Row = Table->FindRow<FBagRowLab>(
        RowName, TEXT("BagDetails"), false);
    if (!Row || Row->BaseAttack < 0) return false;
    OutBase = Row->BaseAttack;
    return true;
}
~~~

最后一个 false 关闭该查找的缺行警告，便于做故障实验。业务调用者必须处理失败，记录表路径和行名，清空旧 UI 或显示“配置缺失”。失败时不要使用 OutBase 的旧值。合法的零攻击仍可返回 true。本练习把负数视为错误，真实规则由项目定义。

蓝图中放置 Get Data Table Row，指定 DT_BagLab，Row Name 从 IronSword 输入。把 Row Found 接到 Break BagRowLab 后显示数值，Row Not Found 接占位提示。先故意输入 MissingSword，再换回正确行名。第一轮失败时不应残留上一把武器的攻击值。

## 四、跟进指针从哪里来 · 15 分钟

进入 Engine/Source/Runtime/Engine/Classes/Engine/DataTable.h，在当前分支查找 FindRow 模板和 FDataTableRowHandle。实现位置随版本调整，沿定义追踪。

1. 在 FindRow 入口观察 RowStruct。若传了其他类型的表，当前重载如何验证请求结构？不要直接把行内存强转成另一个结构。
2. 查行名对应的内部映射或 GetRowMap。把这里与第 28 课对照，理解返回的行指针为什么由表管理。不要自行 delete，也不要把它跨重新导入、重建或卸载长期缓存。
3. 从 FDataTableRowHandle::GetRow 追踪 DataTable 和 RowName。保存定位信息允许按需重新解析，但仍要检查表与行是否存在。句柄本身不会替控件执行刷新。
4. 给详情页更新函数下断点。重新导入后再次查表，同时记录之前复制到 ViewModel 的基础值。若新查询为 50、缓存为 42，下一处断点应下在缓存更新或界面通知。

~~~mermaid
flowchart TD
    A["配置表重导入"] --> B["重新解析行名"]
    B --> C{"行仍存在？"}
    C -->|否| D["清空旧属性，提示缺失"]
    C -->|是| E["新基础值 + 玩家加成"]
    E --> F["刷新已打开的详情页"]
~~~

## 五、验收一次完整更新 · 10 分钟

打开[交互实验](../../demos/advanced/032-data-table-rows.html)。基准数据始终是 42。改变表内数值、加成与行是否存在，比较“创建时缓存”和“重新查表”。最后删除配置行。找不到行时，按当前配置计算的路径必须拒绝显示旧结果。

在编辑器的练习副本里修改 CSV 并 Reimport。分别检查原始表、新一次查询和 UI。关掉再打开详情可以用来定位问题，不能把它当成唯一刷新方案。用项目定义的数据变化通知或显式刷新路径重建显示。记录变更前后实例 ID，防止误把重建玩家装备当成刷新配置。

**手机上的边界**　编辑器重新导入 CSV 不会直接更改已经安装的 Cook 内容。若编辑器正确、手机仍旧，先检查构建批次、表是否已 Cook、设备加载了哪一版资产，再决定是否追踪缓存。涉及战斗结算时，以权威数据和版本协议为准。

**复盘**　如果现在加一列图标，每条记录都直接引用一张大纹理，打开一张表会把多少资源带进来？下一课从引用与加载成本继续。

## 资料与验证范围

[数据驱动玩法与 CSV](https://dev.epicgames.com/documentation/unreal-engine/data-driven-gameplay-elements-in-unreal-engine) · [UDataTable](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UDataTable) · [FDataTableRowHandle::GetRow](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FDataTableRowHandle/GetRow)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 只显示四个格子，为什么表里的图标都来了？](033-table-icon-loading.md) · [返回目录](../README.md)
