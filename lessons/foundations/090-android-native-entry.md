# 第 90 课 · 已经进了 JNI_OnLoad，为什么游戏还没开始？

[目录](../README.md) · [上一课](089-android-launch-activity.md) · [离线实验](../../demos/advanced/090-android-native-entry.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 89 课确认游戏页面已经创建。调试器接着停在 JNI_OnLoad，你按继续，屏幕却一直是黑的。这个断点究竟证明了多少？先把“库被虚拟机加载”“页面连接原生层”“引擎开始跑帧”画成三个不同的观测点。

![最后一个确认点决定下一处断点](../../assets/advanced/090-android-native-entry.svg)

## 一、先确认 GameActivity 指的是哪个类 · 15 分钟

查看本次构建生成的游戏页面，记下完整包名、父类和父类的父类。项目里叫 GameActivity 的 Java 文件与 Google 游戏开发套件中的 GameActivity 名字相似，不能据此推断用了同一套桥接代码。

| 看到的证据 | 应追的入口 |
|---|---|
| 继承 android.app.NativeActivity | 清单的 android.app.lib_name、android.app.func_name 及父类 onCreate |
| 继承 Google GameActivity | 查项目依赖的库版本、Java 类和配套 native glue |
| 自定义普通 Activity | 搜静态加载、native 方法声明及实际调用者 |

对于 NativeActivity 路径，未另行指定入口函数时默认使用 ANativeActivity_onCreate。某些项目会提前通过 Java 加载库。JNI_OnLoad 是虚拟机加载 JNI 库时可调用的初始化钩子，不能把所有原生装载路径和所有 Activity 创建都等同于一次 JNI_OnLoad。

## 二、为什么需要中间那层 glue · 15 分钟

Activity 在 Android 的 UI 线程接收系统回调。游戏循环却需要持续处理输入、推进世界和发起渲染。如果直接让 UI 回调长时间停在游戏循环中，系统的其他事件就很难得到及时响应。

~~~mermaid
flowchart TD
 A[确认生成页面继承关系] --> B{使用 NativeActivity 吗}
 B -->|是| C[核对原生入口和 glue]
 B -->|否| D[查实际 Java 与原生桥接]
 C --> E[定位游戏侧线程入口]
 D --> E
 F[窗口和生命周期事件] --> G[事件交接或启动条件]
 E --> G
 G --> H[检查引擎初始化与首帧]
~~~

使用 native_app_glue 的典型路径会把事件交给游戏侧处理。实际线程数量、同步信号和入口名需要在当前分支确认。图表示调查路线，不承诺所有分支按同一函数顺序执行。

## 三、在 UE 源码中找四个停靠点 · 20 分钟

在 Runtime/Launch/Private/Android 下从 AndroidJNI.cpp 和 LaunchAndroid.cpp 开始。若分支移动了文件，全文搜下列符号。

1. JNI_OnLoad。检查所在模块和调用栈。进断点后还要确认函数正常返回，初始化中途失败也会进这个断点。
2. ANativeActivity_onCreate 或该分支注册的替代函数。若使用胶水库，继续查 android_main 及其线程调用者。记录线程 ID，确认哪一段离开了 UI 线程。
3. AndroidMain 或平台等价入口。在进入引擎前找等待条件、窗口事件和启动参数准备。遇到等待时查对应的信号发送者。
4. FEngineLoop::PreInit、Init、Tick。记录首次进入和返回。首次 Tick 并不证明第一张游戏画面已经显示。

可在日志系统已就绪的位置用以下片段，早期加载点优先用原生调试器断点。包含 HAL/PlatformTLS.h。

~~~cpp
UE_LOG(LogTemp, Display, TEXT("BagBoot stage=%s tid=%u"),
    TEXT("AfterEngineInit"), FPlatformTLS::GetCurrentThreadId());
~~~

同一轮采集让调试器显示所有线程的调用栈。若一端等待 Java 消息，另一端又在等游戏线程完成，先画出等待关系。不要为了“跑过去”直接去掉同步条件。

## 四、缩小黑屏范围 · 15 分钟

[交互实验](../../demos/advanced/090-android-native-entry.html)给出一个采用显式 JNI 加载和原生桥接的假想分支。改变最后一个确认完成的阶段。对比“库初始化完成”和“首个游戏 Tick 已完成”两条路径，列出仍然未知的事实。

用带符号的 Development 构建记录一次正常启动，保留 PID、线程、阶段和时间。再用 Home 后返回对照，观察哪些阶段没有重做。若原生入口已到，但某个 Java 方法查询失败，下一课从 JNI 方法描述符入手。

## 资料与验证范围

[NativeActivity](https://developer.android.com/reference/android/app/NativeActivity) · [NDK 基础](https://developer.android.com/ndk/guides/concepts) · [Google GameActivity](https://developer.android.com/games/agdk/game-activity/get-started) · [JNI 指南](https://developer.android.com/ndk/guides/jni-tips)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · Java 方法明明存在，JNI 为什么找不到？](091-jni-method-signature.md) · [返回目录](../README.md)
