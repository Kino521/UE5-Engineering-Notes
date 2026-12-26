# 第 58 课 · 连续捡了三瓶药，为什么最后只存下一瓶？

[目录](../README.md) · [上一课](057-save-migration.md) · [离线实验](../../demos/advanced/058-save-queue.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

背包原有 6 瓶，三次拾取产生 7、8、9 三份快照。假设一个存储后端允许并发覆盖同一槽，完成顺序是 8、9、7。界面只接受最新回调，显示已保存 9。重启却读到了 7。回调过滤能管住界面，谁管住已经发出去的写入？

![三次拾取，按完成顺序观察槽位](../../assets/advanced/058-save-queue.svg)

## 一、先决定哪些工作可以省 · 10 分钟

三份数据若都是完整背包，9 已包含前两次拾取。7 正在写时可以把等待中的 8 替换为 9。如果数据是三条“加 1”的事件，丢掉中间一条就少一瓶。只有较新状态完整包含较旧状态时，才适合这样合并。

这里用 Rev 表示本次会话中递增的内容修订号。第 57 课的 SchemaVersion 只说明数据格式。同格式下可以连续保存一万次。同一玩家、同一目标槽由一个队列负责，平台若要求更严格的全局串行，还要在上一层协调。

## 二、在游戏线程维护一个小状态机 · 20 分钟

~~~mermaid
stateDiagram-v2
 [*] --> Idle
 Idle --> Writing: 有待写快照
 Writing --> Writing: 新变化只替换等待项
 Writing --> Idle: 成功且没有等待项
 Writing --> Writing: 成功后发最新等待项
 Writing --> Backoff: 失败并保留最新内容
 Backoff --> Backoff: 合并新变化
 Backoff --> Writing: 到达重试时间
~~~

打开 Runtime/Engine/Private/GameplayStatics.cpp，追 AsyncSaveGameToSlot 的序列化点和保存委托。平台开始写之后，忽略回调不会撤回这批字节。把唯一的发起点集中到 Pump，所有状态变化只发生在游戏线程。

~~~cpp
// 伪代码。Pending、InFlight 各自持有一份不可变快照及其 Rev。
OnChanged(snapshot):
    Pending = snapshot
    Pump()

Pump():
    if InFlight or not Pending or WaitingRetry: return
    InFlight = TakeAndClear(Pending)
    token = ++Attempt
    StartAsyncWrite(InFlight, token, OnSaved)

OnSaved(token, ok):
    if not InFlight or token != Attempt: return
    if ok:
        ConfirmedRev = InFlight.Rev
    else:
        if not Pending: Pending = InFlight
        WaitingRetry = true
    Clear(InFlight)
    if ok: Pump()
    else: ScheduleBoundedRetry()

OnRetry():
    WaitingRetry = false
    Pump()
~~~

先占用 InFlight 再调用异步接口，防止快速失败时回调看见空状态。Attempt 区分同一修订的不同尝试。若使用 UObject 快照，确保队列的引用受 GC 跟踪。不能把同一个正在修改的背包指针同时放进两个格子。

## 三、用白板手推一次失败 · 15 分钟

| 操作 | 写入中 | 等待 | 已确认数量 |
|---|---|---|---|
| 初始 | 空 | 空 | 6 |
| 提交 7 | 7 | 空 | 6 |
| 提交 8 后再提交 9 | 7 | 9 | 6 |
| 7 成功 | 9 | 空 | 7 |
| 9 失败 | 空 | 9 | 7 |
| 等待期又捡到 10 | 空 | 10 | 7 |
| 重试 10 成功 | 空 | 空 | 10 |

失败期间保留较新的等待项。达到重试上限时保留未保存提示，允许显式重试。只有确认修订追上当前修订才显示全部已保存。表中的已确认值只代表收到过成功报告，写失败后原槽是否完好还取决于存储实现。

## 四、故障注入与恢复 · 20 分钟

打开[交互实验](../../demos/advanced/058-save-queue.html)，让第一笔耗时从 80 降到 10。三次变化分别在 0、5、10 ms，后两笔耗时 20、30 ms。同一时刻模型先接收变化再处理完成。对比最终值和完成时间，串行会付出什么代价？

在项目里给写入入口包一层测试替身，手动触发完成委托。断言第一次完成前只发出 7，随后只发 9。依次测试失败、重复回调和等待期间产生新快照。再用实际平台槽独立跑一次冷启动回读。模拟并发乱序只是反例，不代表 UE 所有平台都允许这种重叠。

如果必须抵抗进程中断，可在两个独立测试槽间轮换。写入非当前槽，存下跨重启递增的修订号，回读检查结构和业务约束。启动时从可完整验证的候选中选择最新的一份。模拟最新槽不可读时验证回退。双槽仍可能同时损坏，不能当作平台原子性保证。

最后一个问题，背包面板关了，甚至切了地图，队列还得等回调。它应该由哪个对象持有？下一课从 GameInstance 的生存期来判断。

## 资料与验证范围

[异步写入委托](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UGameplayStatics/AsyncSaveGameToSlot?application_version=5.8) · [存档系统](https://dev.epicgames.com/documentation/unreal-engine/saving-and-loading-your-game-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 背包关了，谁来等存档写完？](059-game-instance.md) · [返回目录](../README.md)
