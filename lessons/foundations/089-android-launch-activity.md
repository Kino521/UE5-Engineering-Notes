# 第 89 课 · 点下桌面图标，第一段游戏代码在哪里？

[目录](../README.md) · [上一课](088-android-bundle-splits.md) · [离线实验](../../demos/advanced/089-android-launch-activity.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 88 课确认客户端已安装。现在点击桌面图标，先出现启动画面，过了两秒才看到熟悉的游戏日志。有人说这两秒都花在加载地图上。先找出桌面实际启动了哪个组件，再判断那时引擎有没有走到地图加载。

![一次桌面请求会新建几个对象？](../../assets/advanced/089-android-launch-activity.svg)

## 一、先查最终入口 · 15 分钟

用本次 APK 的最终清单和测试机的组件解析结果交叉检查。示例包名是占位符。命令针对单台已授权测试设备，第二条需要系统提供对应的 package 子命令。

~~~text
apkanalyzer manifest print BagLab.apk
adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -p com.example.baglab
~~~

在同一个 intent-filter 下查 MAIN 与 LAUNCHER，再向上找到 activity 或 activity-alias。遇到别名继续看 targetActivity。若有多个入口，记下具体点击的是哪一个。启动画面可能是系统提供的，也可能来自单独的 Activity，仅凭画面不能确认 Java 类名。

## 二、进程和页面分别计数 · 15 分钟

Android 创建应用进程时会建立对应的 Application。在常规冷启动路径中，Application.onCreate 先于该进程中的 Activity 创建。ContentProvider 有特殊的初始化顺序，多进程应用还可能出现多个 Application 实例。不要把某条初始化日志出现两次直接判成同一对象被调用两次。

~~~mermaid
flowchart TD
 A[桌面启动请求] --> B{目标进程还在吗}
 B -->|否| C[创建进程及应用对象]
 C --> D[创建入口 Activity]
 B -->|是| E{任务与实例能否复用}
 E -->|否| D
 E -->|是| F[恢复已有任务或分发新意图]
 D --> G{入口是否为中转页面}
 G -->|是| H[继续启动游戏页面]
 G -->|否| I[检查游戏页面初始化]
 H --> I
~~~

Home 后点图标可能只是把任务带回前台。是否执行 onNewIntent 与启动模式、标志和任务栈有关。重新创建 Activity 也不必然重启进程，不能只用 onCreate 次数给冷启动计时。

## 三、从生成文件反查 UE 模板 · 20 分钟

从第 87 课的实际 Gradle 工程中找到最终入口类，查看 extends、onCreate、startActivity、finish 和静态初始化块。再到 Engine/Build/Android 下搜对应的 Java 模板，在 UEDeployAndroid 和 UPL 中追插入点。项目分支可能有自定义启动页，以最终清单和生成类为准。

在实验分支的 Activity 成员方法中加入以下日志。从 onCreate、onStart、onResume、onNewIntent 分别调用，保留原有 super 调用，不要记录 Intent 中可能包含的用户信息。

~~~java
private void tracePage(String stage) {
    android.util.Log.i("BagBoot", stage
        + " page=" + getClass().getSimpleName()
        + " pid=" + android.os.Process.myPid()
        + " tid=" + android.os.Process.myTid()
        + " instance=" + System.identityHashCode(this)
        + " ms=" + android.os.SystemClock.elapsedRealtime());
}
~~~

用 adb logcat -v threadtime BagBoot:I "*:S" 看标记。对象身份散列只作短时辅助，不保证全局唯一。需要跨进程对齐时再给每次实验一个轮次号。首次 Activity 日志之前的时间不能靠这个方法直接量到。

## 四、把三条路径分开验收 · 15 分钟

打开[交互实验](../../demos/advanced/089-android-launch-activity.html)，比较进程已结束、同进程新建页面、复用现有任务。再打开中转页，观察同一次启动为什么可能有两条页面创建日志。

在设备上分别采集已确认进程不存在后的启动、按 Home 后返回、同进程重建页面。若配置变化由应用自行处理，旋转不一定触发重建，先以日志确认路径。记录 PID、页面身份、首次游戏原生日志和首屏时点。下一课从游戏页面追到原生入口，找出库装载与引擎启动之间的边界。

## 资料与验证范围

[应用对象](https://developer.android.com/reference/android/app/Application) · [任务栈](https://developer.android.com/guide/components/activities/tasks-and-back-stack) · [Activity 生命周期](https://developer.android.com/guide/components/activities/activity-lifecycle) · [UE 插件语言](https://dev.epicgames.com/documentation/unreal-engine/using-the-unreal-plugin-language-for-mobile-projects-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 已经进了 JNI_OnLoad，为什么游戏还没开始？](090-android-native-entry.md) · [返回目录](../README.md)
