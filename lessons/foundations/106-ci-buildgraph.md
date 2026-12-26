# 第 106 课 · 流水线亮了绿灯，为什么一条测试都没跑？

[目录](../README.md) · [上一课](105-perforce-change-scope.md) · [离线实验](../../demos/advanced/106-ci-buildgraph.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

一次分支合并后，BagLab.Rules 改了名字，构建机仍然用旧筛选器。编辑器正常退出，报告目录还躺着昨天通过的 JSON。第二天大家发现药水上限回归了。哪几条证据才能把“进程结束”和“这次变更确实通过检查”连起来？

![进程退出以后再核对交付证据](../../assets/advanced/106-ci-buildgraph.svg)

## 一、先决定谁依赖谁 · 15 分钟

~~~mermaid
flowchart TD
 A[确定基线和变更快照] --> B[编译 Editor 目标]
 B --> C[运行堆叠边界测试]
 B --> D[候选清单和数据验证]
 D --> E[全局 ID 检查]
 C --> F[核验本轮结果]
 E --> F
 F -->|通过| G[允许进入打包]
 F -->|失败或缺证据| H[归档现场并停止]
~~~

图里没有依赖的分支只有在环境也能隔离时才适合并行。两个编辑器同时写同一份 Saved、同一个报告目录，可能令诊断失真。小项目先在一个工作区按顺序跑通，再分任务。

## 二、让报告属于本次执行 · 20 分钟

沿用第 101 课完整测试名。以下在 Windows 批处理环境执行，假设编辑器已编译、路径可用、Run106_01 是本轮独占的新目录，且当前版本支持该命令。实际 CI 每次用不同运行编号。

~~~bat
UnrealEditor-Cmd.exe "D:\Lab\BagGame.uproject" -unattended -nop4 ^
 -ExecCmds="Automation RunTest BagLab.Rules.StackBoundary;Quit" ^
 -ReportExportPath="D:\LabOutput\Run106_01\Rules"
~~~

先在交互环境确认完整名称，再看自动化日志是否发现了目标用例。读取这次导出的 JSON，检查目标完整路径、终态、失败条目和未运行项。不要只看某个总数，筛选器也可能误命中同名前缀的其他测试。若分支报告字段不同，先用一次明确通过和一次故意失败的结果建立解析契约。

在同一快照上运行第 103 课的清单脚本、-run=DataValidation 和 -run=BagAudit。各步骤独立保存命令、退出码、日志、开始结束时间与输入版本。上一步失败时仍要保留产生过的报告，不能把旧结果拷入当前目录补空缺。

## 三、读 BuildGraph 的依赖语义 · 15 分钟

从 Engine/Source/Programs/AutomationTool 中搜索 BuildGraph、Node、Requires 和 After。对照文末元素参考，Requires 用于声明需要的节点或输出，After 用于安排已包含节点间的顺序。若某个检查必须跑，只写 After 可能在选择目标时把检查漏掉。

下面是放在同一 Agent 下的结构片段，注释位置要替换为真实执行及核验任务。空节点不会运行测试，这段只用于阅读依赖关系。

~~~xml
<Node Name="BagRules">
    <!-- 执行并验证规则报告 -->
</Node>
<Node Name="BagContent">
    <!-- 执行清单、数据验证和全局检查 -->
</Node>
<Node Name="BagPackage" Requires="BagRules;BagContent">
    <!-- 核对快照后执行打包 -->
</Node>
~~~

若拆到不同 Agent，不能假设前一台机器的本地路径仍然存在。声明和传递制品，记录构建号与源快照。图中有依赖只能证明安排了步骤，任务自身还得在验证失败时返回失败。

## 四、演练四个假成功 · 15 分钟

打开[交互实验](../../demos/advanced/106-ci-buildgraph.html)，先把预期用例数设为 0，再切换旧报告、资产不全和测试失败。每次只改变一项，记录系统首先拦住哪一步。

项目验收再做一次反向测试。临时拼错筛选器，预期因指定用例未出现而停止。恢复名称，给测试目录加重复 ID，预期规则通过而内容检查失败。最后恢复合法样本，检查三个报告都属于当前运行。这里设计的是教学流水线，未修改任何实际构建服务器。

至此，代码和内容都能在打包前检查了。下一阶段把视线转向屏幕，从场景中一个物品模型如何交给渲染线程开始。

## 资料与验证范围

[运行自动化测试](https://dev.epicgames.com/documentation/unreal-engine/run-automation-tests-in-unreal-engine) · [BuildGraph 概览](https://dev.epicgames.com/documentation/unreal-engine/buildgraph-for-unreal-engine) · [节点与依赖](https://dev.epicgames.com/documentation/unreal-engine/buildgraph-script-elements-reference-for-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 宝箱已经移动，渲染线程为什么还要一份代理？](107-primitive-scene-proxy.md) · [返回目录](../README.md)
