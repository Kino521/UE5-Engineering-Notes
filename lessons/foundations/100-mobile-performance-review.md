# 第 100 课 · 优化了三周，怎么证明这版背包真的更顺？

[目录](../README.md) · [上一课](099-android-thermal.md) · [离线实验](../../demos/advanced/100-mobile-performance-review.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

A 版背包有一次很长的首开停顿。B 版把图标请求拆开，首开立刻出现格子，玩家却抱怨滚动时接连卡了几下。两张截图都说自己更快。今天不继续改渲染代码，先决定这次优化要交付给玩家什么。

![帧率提高时也要检查连续慢帧](../../assets/advanced/100-mobile-performance-review.svg)

## 一、给一次操作标出三个终点 · 15 分钟

| 时点 | 证据 | 可能掩盖的问题 |
|---|---|---|
| 首批数据准备好 | Bag.RowsReady | UI 尚未绘制 |
| 首次可交互 | 按键已能正确选择物品 | 图标仍是占位图 |
| 可见行内容完整 | 当前可见 Item 的图标绑定已核对 | 其他行滚入可能卡顿 |

沿 FEngineLoop::Tick、UListViewBase 条目生成和第 72 课的图标回调查调用位置。给同一轮次设置开包、可交互、可见内容完整三个标记。首次呈现需要设备侧证据。若只采到引擎事件，应按实际观测点命名结果。

## 二、先把比较条件写进报告 · 15 分钟

固定一台设备、同一份物品数据、相同显示模式与目标帧率。核对第 82 课的 Profile 和第 88 课的实际安装版本。进行多轮配对，交替先跑 A 和先跑 B，记录起始热状态。冷开和热开独立统计，滚动使用同样的手势脚本和时长。保留每一轮，不能只交最快的一次。

~~~mermaid
flowchart TD
 A[拿到两组记录] --> B{条件可比吗}
 B -->|否| C[记录差异并重新配对]
 B -->|是| D{功能与内容正确吗}
 D -->|否| E[先修复复用或加载错误]
 D -->|是| F[比较分阶段指标]
 F --> G{存在超出约定的退化吗}
 G -->|是| H[按时间点回查轨道]
 G -->|否| I[保留基线和证据]
~~~

## 三、把第 78 课的口径写成工具 · 20 分钟

下载同目录配套的 [bag_frame_report.py](../../demos/advanced/bag_frame_report.py)。只需 Python 3.9 或更新版本和标准库。每个文件仅放同一次连续采样的一段数据，列名固定为 frame,ms。下面是手工构造的演示输入，保存为 sample.csv。

~~~csv
frame,ms
120,12
121,42
122,42
123,12
~~~

~~~text
python3 bag_frame_report.py --self-test
python3 bag_frame_report.py sample.csv --fps 60
~~~

预期 4 帧、37.04 FPS、P99 为 42 ms、最长连续超预算 2 帧。删掉第 121 帧再跑，工具应拒绝这段不连续数据。脚本先按原始顺序统计连续超预算，再排序取最近秩。帧号要保留源记录的序号，不能在删掉慢帧后重编号。四帧只用于验算，不能代表长期分布。

它不直接解析 .utrace，也不会判断 Game Frame 与设备呈现时间能否混用。导出时先统一单位并选定一条轨道。缺号、重复帧、非正或非有限耗时会报错。无效批次保存原因后再补采。

## 四、用反例审查结论 · 15 分钟

打开[交互实验](../../demos/advanced/100-mobile-performance-review.html)。基线和候选各有 100 帧，普通帧 12 ms、慢帧 42 ms。基线有五个分散的慢帧，候选只有三个，却挤在一起。候选平均 FPS 提高，最长连续卡顿反而加重。本例约定不允许最长连续慢帧增长，且超预算总数不能增加。实际项目需在开测前约定容差和样本量。

再对照首屏可交互、图标完整、十轮关闭后的内存增量和热态表现。将功能结论、性能结论、缺测项分开写，附原始文件名、构建和复现步骤。离线工具只验证统计逻辑，不能代替真机对照。

最后想一想，每次手改规则都要重新跑十分钟手机，哪些错误其实可以在提交代码之前就发现？下一课从 UE 自动化测试开始。

## 资料与验证范围

[Timing Insights](https://dev.epicgames.com/documentation/unreal-engine/timing-insights-in-unreal-engine) · [Android 性能工具](https://dev.epicgames.com/documentation/unreal-engine/profile-android-projects-with-platformnative-tools) · [自动化测试入口](https://dev.epicgames.com/documentation/unreal-engine/write-cplusplus-tests-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 一瓶药能不能堆到 99，为什么要等打包后才发现？](101-automation-rule-test.md) · [返回目录](../README.md)
