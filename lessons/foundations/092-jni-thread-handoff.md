# 第 92 课 · Android 回调到了，为什么不能直接改背包？

[目录](../README.md) · [上一课](091-jni-method-signature.md) · [离线实验](../../demos/advanced/092-jni-thread-handoff.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

点击领取，Android SDK 弹出页面。回调返回成功，你在 native 方法里直接修改 UMG，偶尔触发线程断言。改成把整个 lambda 扔到游戏线程以后，又碰上无效的 Java 引用。两次错误分别发生在执行位置和数据寿命上。

![同一编号最多消费一次](../../assets/advanced/092-jni-thread-handoff.svg)

## 一、先把三个执行位置画出来 · 15 分钟

~~~mermaid
sequenceDiagram
 participant G as UE 游戏线程
 participant U as Android UI 线程
 participant C as SDK 回调线程
 G->>U: 请求显示平台页面
 U->>U: 检查页面并显示
 U-->>C: SDK 返回结果
 C->>C: 提取编号和状态值
 C-->>G: 投递独立数据
 G->>G: 核对会话和请求再更新模型
~~~

图中 SDK 回调单独画一条轨道，实际可能就在 UI 线程，也可能来自工作线程，必须看 SDK 契约和日志。Android 的 UI 线程处理原生 View，UE 的游戏线程负责这里的 UObject 和 UMG 状态。两边都被叫作“主线程”并不会让它们成为同一条线程。

## 二、跨过去的最少数据是什么 · 20 分钟

考虑一个只返回请求号和状态码的 Java native 回调。下面是供已注册 JNI 函数调用的 C++ 辅助函数。包含 Async/Async.h，Android 下包含 jni.h。DeliverBagResult 是项目在游戏线程执行的路由函数，需自行实现。

~~~cpp
#if PLATFORM_ANDROID
static void DeliverBagResult(int64 RequestId, int32 Status);

static void ForwardBagResult(jlong Id, jint Code)
{
    const int64 RequestId = static_cast<int64>(Id);
    const int32 Status = static_cast<int32>(Code);
    AsyncTask(ENamedThreads::GameThread, [RequestId, Status]()
    {
        check(IsInGameThread());
        DeliverBagResult(RequestId, Status);
    });
}
#endif
~~~

在游戏线程维护一张请求表，用本进程内不重复的编号映射到弱接收者、档案代次和操作类型。回调端只投递整数。游戏线程查表，复制记录并移除该编号，再验证接收者、代次和当前业务状态。先移除可以挡住同一编号重复到达以及业务回调中的重入。账号退出时撤销该账号待处理项。真实奖励还要由权威业务结果确定。

## 三、为什么捕获指针也不行 · 15 分钟

到 Runtime/Launch/Private/Android 的 JNI 封装中查看获取 JNIEnv 的位置，再到 Runtime/Core/Public/Async/Async.h 查看 AsyncTask 的线程参数。记录 Java 回调线程 ID 和游戏线程 ID。任务入队并不会延长栈帧中局部数据的寿命。

| 需要传的内容 | 处理方式 |
|---|---|
| JNIEnv 指针 | 仅在所属线程使用，需要 JNI 时在目标线程取得对应环境 |
| 局部 jobject 或 jstring | 返回前转成独立数据，局部引用不跨线程传 |
| 借用的字符串缓冲 | 在有效期内完成转换并配对释放，确认编码 |
| 必须跨调用保留的 Java 对象 | 明确全局引用的建立、释放和页面失效条件 |

全局引用可以让旧 Activity 继续存活，却不会让旧页面重新适合显示对话框。优先保存最少的业务数据。模块退出前还要停止回调源，避免在任务系统关闭后投递。不要让游戏线程同步等 UI，而 UI 又同步等待游戏线程。

## 四、让乱序不再靠运气复现 · 15 分钟

打开[交互实验](../../demos/advanced/092-jni-thread-handoff.html)，先让同一编号到达两次，再切换档案、销毁面板。模型假设业务归属长期模型，面板销毁只影响绘制。把请求表放在游戏线程，按顺序注入旧账号成功、当前账号成功、当前账号重复成功。预期只有当前账号的一次结果被消费。

最后按 Home 后等待回调再返回。即使模型已更新，画面也可能暂时没有可绘制的 Surface。下一课把焦点和窗口有效性分开看。

## 资料与验证范围

[JNI 引用规则](https://developer.android.com/ndk/guides/jni-tips) · [Android 线程](https://developer.android.com/guide/components/processes-and-threads) · [UE 任务投递](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/AsyncTask)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 弹窗一出现就停渲染，焦点能代表前后台吗？](093-android-surface-focus.md) · [返回目录](../README.md)
