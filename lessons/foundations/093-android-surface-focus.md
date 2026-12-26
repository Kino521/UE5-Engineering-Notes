# 第 93 课 · 弹窗一出现就停渲染，焦点能代表前后台吗？

[目录](../README.md) · [上一课](092-jni-thread-handoff.md) · [离线实验](../../demos/advanced/093-android-surface-focus.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

Android SDK 弹窗出现时，游戏收到失去焦点的通知。为了省电，你把这个回调直接接到暂停渲染。弹窗是半透明的，玩家仍能看到背包，背景动画却冻住了。另一次从桌面回来，焦点恢复了，画面仍然是黑的。

![焦点、可见性和窗口有效性](../../assets/advanced/093-android-surface-focus.svg)

## 一、三个问题要单独回答 · 15 分钟

| 观察量 | 能告诉我们什么 | 不能单独说明什么 |
|---|---|---|
| onWindowFocusChanged | 窗口是否获得焦点 | 是否进入后台、Surface 是否还在 |
| onStart、onResume、onPause、onStop | Activity 生命周期和可见性线索 | 原生渲染目标是否已就绪 |
| surfaceCreated、surfaceChanged、surfaceDestroyed | 目标表面的创建、变化和销毁 | 游戏是否应该接受用户操作 |

一个对话框可以夺走焦点，下面的界面仍可见。多窗口、系统版本和 Activity 类型都会影响回调组合。不要把某一台手机上的先后关系写成所有设备必须遵守的顺序。

## 二、把资源条件和产品策略分开 · 15 分钟

下图只描述测试项目如何决定背景动画，不用于替代引擎窗口同步。产品希望可见但失焦时降低非必要动画频率，真正不可见时暂停这类动画。

~~~mermaid
flowchart TD
 A[状态发生变化] --> B{当前表面已就绪吗}
 B -->|否| C[等待有效目标]
 B -->|是| D{页面仍可见吗}
 D -->|否| E[暂停非必要动画]
 D -->|是| F{拥有焦点吗}
 F -->|否| G[降低动画频率]
 F -->|是| H[正常更新]
~~~

表面就绪在本例中包括正确的窗口代次、有效尺寸以及渲染侧完成重建。仅仅拿到一个非空指针远远不够。SurfaceHolder.Callback 的契约要求销毁返回前使用该 Surface 的绘制线程已停止访问。引擎已有相应的跨线程交接，业务层不能靠一个布尔变量代替。

## 三、沿 UE Android 事件路径定位 · 20 分钟

在实际生成的游戏页面查 onWindowFocusChanged、onPause 和 onResume。沿父类与平台桥接找窗口事件。在 Runtime/Launch/Private/Android 搜 APP_CMD_INIT_WINDOW、APP_CMD_TERM_WINDOW、APP_CMD_GAINED_FOCUS、APP_CMD_LOST_FOCUS，再找 FAppEventManager 的事件入队和消费位置。若项目使用另一套 glue，就从当前回调注册点找等价事件。

记录事件接收线程、游戏线程消费时间、窗口代次、宽高、首次成功呈现。给每次新建的窗口分发一个调试编号，避免只比较可能复用的地址。下例是已汇总到一个线程的诊断判断，不直接操作原生窗口。

~~~cpp
enum class EBagVisualMode { Wait, Hidden, Reduced, Normal };

static EBagVisualMode ChooseMode(bool bVisible, bool bFocused,
    bool bReady, uint64 CurrentWindow, uint64 ReadyWindow)
{
    if (!bReady || CurrentWindow != ReadyWindow)
        return EBagVisualMode::Wait;
    if (!bVisible) return EBagVisualMode::Hidden;
    return bFocused ? EBagVisualMode::Normal : EBagVisualMode::Reduced;
}
~~~

若旧窗口的重建完成事件迟到，不能让它覆盖新窗口状态。事件入队时保留原始编号，消费时对照当前编号。重新获得焦点也不能让已经销毁的 Surface 重新有效。

## 四、录三条真实轨迹 · 15 分钟

在[交互实验](../../demos/advanced/093-android-surface-focus.html)把焦点关掉，保持可见和就绪。再开焦点，但让返回的是上一个窗口的完成事件。解释两种场景分别缺什么。

真机先打开不替换游戏页面的对话框，再按 Home 返回，最后做一次设备支持的分屏或窗口尺寸变化。不要事先假定这三组一定销毁 Surface。保留所有线程的原始顺序，找出第一个状态不一致的位置。若窗口已重建但业务仍暂停，下一课检查 UE 层的生命周期订阅。

## 资料与验证范围

[窗口焦点](https://developer.android.com/reference/android/app/Activity) · [Surface 回调](https://developer.android.com/reference/android/view/SurfaceHolder.Callback) · [Activity 状态](https://developer.android.com/guide/components/activities/activity-lifecycle)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 回到游戏后，为什么背包动画有时不动，有时跑两倍？](094-application-lifecycle.md) · [返回目录](../README.md)
