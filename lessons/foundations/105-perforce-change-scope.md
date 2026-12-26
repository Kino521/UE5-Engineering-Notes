# 第 105 课 · 只检查这次 P4 改动，为什么还是漏了重复 ID？

[目录](../README.md) · [上一课](104-audit-commandlet.md) · [离线实验](../../demos/advanced/105-perforce-change-scope.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

仓库里已有 DA_Potion 的 ID 为 PotionSmall。这次只新增 DA_Reward，也填了 PotionSmall。你把变更列表里唯一的资产交给第 104 课的检查器，集合里只有一项，当然找不到重复。增量检查节省了时间，也把证据删掉了一半。

![只有新增项时，看不见旧资产](../../assets/advanced/105-perforce-change-scope.svg)

## 一、先说清“我的改动”是哪份内容 · 15 分钟

以下只读命令使用虚构变更号 12345，三种状态分别举例。先运行 p4 info 确认服务端和客户端工作区，分享记录前隐藏内部地址和账户。

| 目标 | 命令 | 看到的是什么 |
|---|---|---|
| 本工作区待提交的打开项 | p4 opened -c 12345 | 当前客户端打开的文件和操作 |
| 已搁置的版本 | p4 describe -s -S 12345 | 服务端 shelf 上的文件摘要 |
| 已提交的变更 | p4 describe -s 12345 | 已提交文件和操作，省略内容差异 |

搁置后继续修改，工作区与 shelf 即使路径相同，字节也可能不同。opened 不能证明未打开的本地文件没有变化。命令报权限错误或客户端不匹配时，结论是范围未知，不能用空列表代表没有改动。

## 二、从 depot 文件名走到 UE 包名 · 15 分钟

假设测试项目的内容根在 //Lab/Main/BagGame/Content/，里面有 BagLab/Items/DA_Reward.uasset。用 p4 where 检查实际映射，再从项目内容根转换为 /Game/BagLab/Items/DA_Reward。插件内容通常另有挂载根，不能把所有 Content 后缀一律接到 /Game。

在 Runtime/CoreUObject 下找 FPackageName::TryConvertFilenameToLongPackageName，查看挂载根与文件名转换。再到引擎 PerforceSourceControl 插件搜索 FPerforceSourceControlProvider 和更新状态的实现，比较 UE 显示的本地文件名和 P4 depot 路径。对删除项要从基线找旧 ID，当前磁盘可能已经没有这个文件。

~~~mermaid
flowchart TD
 A[目标变更与基线] --> B{操作类型}
 B -->|新增或修改| C[读取新包与新 ID]
 B -->|删除| D[移除基线旧记录]
 B -->|移动| E[关联旧路径和新路径]
 C --> F[生成候选全局索引]
 D --> F
 E --> F
 F --> G[按 ID 查冲突并报告两条路径]
~~~

## 三、决定哪些检查可以省 · 20 分钟

第 102 课的 MaxStack 只读当前字段，规则本身没改时可以优先检查变动物品。ID 唯一性依赖域内所有物品。最简单可靠的方案仍是把第 104 课的 Commandlet 跑在包含本次变化的完整测试目录。

需要加速时，维护一份与确定基线绑定的包名到 ID 索引。下面是集合更新伪代码，先处理所有旧值，再写入新值，避免同时交换两个 ID 时产生临时冲突。

~~~text
candidate = copy(index_at_base)
for change in changes:
    if change.has_old_path: candidate.remove(change.old_path)
for change in changes:
    if change.has_new_path: candidate[change.new_path] = read_id(change)
report_all_groups_with_multiple_paths(candidate)
~~~

新增没有旧值，修改一般有同一路径的旧值，移动可能还留下重定向器。若缺少基线、操作配对失败、挂载根变更、规则代码改变或索引版本不符，回退全量。读取失败必须显式报告。只有变更号和清单，尚不足以证明测试进程读到的就是那份内容。

## 四、用冲突对照验证 · 15 分钟

打开[交互实验](../../demos/advanced/105-perforce-change-scope.html)，让已有 A 和新增 B 共用 ID。比较只看 B、合入基线和删除 A 后再检查。接着关闭基线可信标志，检查模型是否拒绝给出绿色结论。

隔离测试中准备两个资产，一个属于基线，另一个模拟新增。保留扫描清单、两个 ID 和验证输出。再把新增资产改成不同 ID，重新跑全量验证。下一课把这份范围证据与自动化测试报告一起交给流水线。

## 资料与验证范围

[UE 版本控制](https://dev.epicgames.com/documentation/unreal-engine/source-control-in-unreal-engine) · [P4 打开项](https://help.perforce.com/helix-core/server-apps/cmdref/current/Content/CmdRef/p4_opened.html) · [P4 变更摘要](https://help.perforce.com/helix-core/server-apps/cmdref/current/Content/CmdRef/p4_describe.html)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 流水线亮了绿灯，为什么一条测试都没跑？](106-ci-buildgraph.md) · [返回目录](../README.md)
