# 第 54 课 · 点了取消，为什么重开游戏还是 30 帧？

[目录](../README.md) · [上一课](053-developer-settings.md) · [离线实验](../../demos/advanced/054-game-user-settings.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

假设默认是 60 帧，拖到 30，点取消，菜单又显示 60。第二天重开却变成了 30。先别查手机温度。我们连玩家最后一次确认的值都还没弄清，拿帧时间去解释菜单只会越查越远。

![取消操作能影响哪一层？](../../assets/advanced/054-game-user-settings.svg)

## 一、先给“当前值”取三个名字 · 10 分钟

| 名字 | 谁持有 | 何时变化 |
|---|---|---|
| Draft | 当前面板 | 拖动滑块 |
| Requested | UGameUserSettings 对象 | 调用 setter 或加载配置 |
| Persisted | 本机用户配置 | 成功保存之后 |

另外还有实测帧率。33 毫秒一帧，可能是限制在 30，也可能是 GPU 恰好跑了这么久。仅凭这条数据，没法判断玩家有没有按过应用。

最容易写出的错误是每次 OnValueChanged 都调用 ApplySettings，取消时只重设控件。ApplySettings 包含保存动作，重设控件已经晚了。即使只调用 setter，共享对象上的未确认值也可能被别的页面顺带保存。

## 二、把取消做成不需要撤销的操作 · 15 分钟

~~~mermaid
flowchart TD
 A[打开面板并复制设置] --> B[修改本地草稿]
 B --> C{怎样退出}
 C -->|取消| D[丢弃草稿]
 C -->|应用| E[写入设置对象]
 E --> F[应用并请求保存]
 D --> G[下次打开重新取值]
 F --> G
~~~

下面放进面板控制器。包含 GameFramework/GameUserSettings.h，DraftLimit 是成员变量。在初始化控件时避免触发自动提交。样例只提供不限、30、60 三档。

~~~cpp
void UBagOptions::OpenOptions()
{
    if (auto* S = UGameUserSettings::GetGameUserSettings())
        DraftLimit = S->GetFrameRateLimit();
}

void UBagOptions::CommitOptions()
{
    auto* S = UGameUserSettings::GetGameUserSettings();
    if (!S) return;
    if (DraftLimit != 0.f && DraftLimit != 30.f && DraftLimit != 60.f)
        return;
    S->SetFrameRateLimit(DraftLimit);
    S->ApplySettings(true);
}
~~~

取消直接关闭并丢弃草稿。0 解除这一路帧率限制，其他约束仍有可能生效。若读到其他合法档位，例如 45，界面显示自定义并允许保留原值。不要在打开时悄悄舍入再写回。

## 三、断点看清一次提交做了多少事 · 20 分钟

去 Runtime/Engine/Private/GameUserSettings.cpp（若目录有变按符号定位），从 UGameUserSettings::ApplySettings 往下读。

1. 在 SetFrameRateLimit 停住，单步观察成员值。此刻先查配置文件修改时间，再继续。
2. 在 ApplyNonResolutionSettings 追 GetEffectiveFrameRateLimit 和更新限帧的代码。记录用户请求、实际传给限帧逻辑的值。平台或项目派生类可能重写策略。
3. 在 SaveSettings 记录调用栈和 GGameUserSettingsIni。ApplySettings 的布尔参数控制命令行覆盖检查，传 false 也不能用来做免保存预览。一次应用涉及其他设置，因此应协调多个页面的草稿。

分辨率有单独的确认与回退逻辑，不要把 RevertVideoMode 当成所有选项的撤销栈。真要实时预览，需保存基线，明确哪些运行时状态在取消、超时和面板销毁时要恢复。

## 四、冷启动验收 · 20 分钟

打开[交互实验](../../demos/advanced/054-game-user-settings.html)，把草稿调到 30。对比“拖动就应用”和“仅确认才应用”，两组都按取消。再把设备能力降到 24，看两组的观测值能否区分保存结果。

在独立 Development 游戏中先保存 60，退出再启动。记录打开、拖动、取消、重开、冷启动五个时点的 Draft、GetFrameRateLimit、配置文件中的 FrameRateLimit。重做一次，把取消换成应用。应用接口没有返回磁盘写入成功的布尔值，冷启动回读这一步不能省。

Android 上额外记录刷新率、帧节奏策略和 CPU/GPU 帧时间。若冷启动回读 60 而实测只有 30，先保留“偏好保存成功”的证据，再追限帧和性能。换账号后还沿用这台设备的画质可能合理，但换账号后背包也沿用就出事了。下一课给背包单独选存储位置。

## 资料与验证范围

[游戏用户设置](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UGameUserSettings) · [应用及保存](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UGameUserSettings/ApplySettings)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 背包关掉再打开，究竟要保存什么？](055-save-game-slot.md) · [返回目录](../README.md)
