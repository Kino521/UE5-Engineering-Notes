# 第 96 课 · 没有看到那条 UE_LOG，就能判定函数没执行吗？

[目录](../README.md) · [上一课](095-android-save-path.md) · [离线实验](../../demos/advanced/096-android-logcat.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 95 课的写入按钮点了两次，手机能恢复数据，终端里却搜不到 probe。先检查你手里的筛子。UE 有自己的日志类别和级别，Android 还有输出标签、缓冲区、进程与显示过滤。中间任何一层都可能让终端保持安静。

![不同原因都可能得到空白终端](../../assets/advanced/096-android-logcat.svg)

## 一、用一对标记包住疑点 · 15 分钟

在同一个 cpp 中定义本地类别，把这段插在第 95 课探针所在的测试入口。测试轮次由调用方传入，避免把两个按钮事件拼成一次。

~~~cpp
DEFINE_LOG_CATEGORY_STATIC(LogBagProbe, Log, All);

static void RunProbe(int32 Round)
{
    UE_LOG(LogBagProbe, Display, TEXT("B96 round=%d stage=enter"), Round);
    ProbeBagFile(false);
    UE_LOG(LogBagProbe, Display, TEXT("B96 round=%d stage=return"), Round);
}
~~~

这里 return 只说明控制流回到了调用点，读成功仍看 probe 内部的 read 和 match。给两条外侧标记使用同一类别和级别。跑一遍后把入口换成 Verbose，比较配置变动前后能看到哪些行。

从 Runtime/Core/Public/Logging/LogMacros.h 读 UE_LOG 与 DEFINE_LOG_CATEGORY_STATIC，区分编译期裁剪、默认级别和运行时过滤。再沿 FOutputDeviceRedirector 到 Android 平台日志输出实现，观察实际传给系统的标签和消息。UE 的 LogBagProbe 可能只是消息内容的一部分。

## 二、先验证能收，再逐步减噪 · 20 分钟

只在授权的测试设备上短时采集。先列设备，再在复现前启动记录。下面的 PowerShell 命令使用独立文件名，复现完成按 Ctrl+C 结束。多设备时指定 adb -s 的目标。

~~~powershell
adb devices -l
adb logcat -b main -b system -b crash -v threadtime > .\bag96-run01.txt
~~~

接着在本地筛选上下文。仅保存排障需要的片段，原始日志可能包含其他应用、账号、路径或令牌，对外分享前脱敏。

~~~powershell
Select-String -Path .\bag96-run01.txt -Pattern 'B96|probe|FATAL EXCEPTION|Fatal signal' -Context 2,3
adb shell pidof com.example.baglab
~~~

threadtime 能同时看到时间、PID、TID、优先级和 Android 标签。先确认真实标签，再决定是否按标签过滤。启动问题不要等应用起来才查 PID；崩溃重启后旧 PID 过滤器会错过新进程。只按应用 PID 过滤也可能漏掉系统服务或崩溃转储进程提供的记录。

## 三、从缺口提出可以推翻的猜想 · 15 分钟

~~~mermaid
flowchart TD
 A[搜索同轮 B96] --> B{入口和返回都在吗}
 B -->|都在| C[查内部返回值和类别]
 B -->|只有入口| D[核对等待和异常记录]
 B -->|都不在| E[检查进程及日志输出链]
 D --> F{PID 发生变化吗}
 F -->|是| G[关联新旧进程和终止原因]
 F -->|否| H[检查线程栈与采集截止时间]
~~~

若只有返回，先检查是否从中间开始采集、循环缓冲是否覆盖旧记录。不同线程日志交错时以轮次和线程为线索。Java 的 elapsedRealtime 和 Logcat 日历时间基准不同，别直接相减。

## 四、复现一个假阴性 · 15 分钟

打开[交互实验](../../demos/advanced/096-android-logcat.html)，保持函数执行，把 PID 过滤条件改为旧进程，再分别关闭编译输出和运行时放行。三个错误都表现为空白。模型固定只看一条日志，未覆盖缓冲滚动等情况。

真机先记录 Development 基线，再重启进程制造 PID 变化，对照同一段日志的原始和过滤结果。Shipping 能否输出取决于构建和项目配置，不能用 Development 的结果代替。若 crash 缓冲区只剩库名和一串 pc 地址，下一课把它们还原到源码位置。

## 资料与验证范围

[UE 日志](https://dev.epicgames.com/documentation/unreal-engine/logging-in-unreal-engine) · [Logcat 说明](https://developer.android.com/tools/logcat) · [ADB](https://developer.android.com/tools/adb)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 崩溃栈只有 so 名和 pc，怎么回到自己的 C++？](097-android-native-symbols.md) · [返回目录](../README.md)
