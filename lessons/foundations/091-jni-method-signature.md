# 第 91 课 · Java 方法明明存在，JNI 为什么找不到？

[目录](../README.md) · [上一课](090-android-native-entry.md) · [离线实验](../../demos/advanced/091-jni-method-signature.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

Android 插件新增一个函数，给背包查询某分类是否可用。Java 编译通过，C++ 编译也通过，运行时却报 NoSuchMethodError。两边编译器各自都没见过另一侧写的字符串。我们用一个不依赖 Activity 的小类，先把这个契约单独测出来。

![方法描述符和查找方式是两项条件](../../assets/advanced/091-jni-method-signature.svg)

## 一、把声明翻译成虚拟机能查的键 · 15 分钟

在测试工程的 Java 源集准备一个小类。若使用 UE 生成工程，持久接入应放回受版本管理的插件源或库，在生成目录只做临时验证。

~~~java
package com.example.baglab;

public final class BagRules {
    public static boolean supports(int category, String channel) {
        return category == 7 && "lab".equals(channel);
    }
}
~~~

方法名是 supports。参数按声明顺序排在括号里，返回类型紧随其后。int 为 I，long 为 J，boolean 为 Z，String 为 Ljava/lang/String;。所以完整描述符是 (ILjava/lang/String;)Z。对象类型结尾的分号不能漏。static 不写进描述符，它决定选择哪一族查询和调用接口。

在包含编译结果的目录运行下面的 JDK 命令，替换实际 classpath。javap 检查的是这份 class 文件，若最终构建经过代码缩减，还需对照最终 DEX 和映射文件。

~~~text
javap -classpath classes -s com.example.baglab.BagRules
~~~

## 二、把“业务返回 false”和“调用失败”分开 · 20 分钟

示例假设调用者已在当前线程拿到有效 JNIEnv、正确类加载器解析的 jclass 与有效的 jstring。限定 Android 编译，包含 jni.h。它用于 Java 调入原生代码的上下文，异常留给上层 Java 调用者处理。

~~~cpp
static bool TrySupports(JNIEnv* Env, jclass Rules, jstring Channel,
                        bool& OutSupported)
{
    if (!Env || !Rules || !Channel || Env->ExceptionCheck()) return false;
    jmethodID Method = Env->GetStaticMethodID(
        Rules, "supports", "(ILjava/lang/String;)Z");
    if (Env->ExceptionCheck() || !Method) return false;
    const jboolean Value = Env->CallStaticBooleanMethod(
        Rules, Method, static_cast<jint>(7), Channel);
    if (Env->ExceptionCheck()) return false;
    OutSupported = Value == JNI_TRUE;
    return true;
}
~~~

返回值表示调用是否成功，成功时才读 OutSupported。若存在待处理异常，调用者应及时返回 Java，不要继续查下一个方法。若从原生游戏线程主动发起，没有 Java 调用者接收异常，则需要按项目桥接层的错误策略记录并处理，不能留下未处理异常继续执行普通 JNI 调用。

## 三、到 UE 封装里检查四个参数 · 15 分钟

到 Runtime/Launch/Private/Android 搜 FJavaWrapper::FindMethod、FindStaticMethod 和现有调用点。若分支使用其他封装，直接搜 GetStaticMethodID。顺着类对象来源检查它来自哪个类加载器。原生附加线程上的 FindClass 可能找不到应用类，优先沿用项目已有的应用类查找路径。

| 现象 | 第一处检查 |
|---|---|
| 类根本找不到 | 完整类名、所在构建变体、类加载器 |
| 类找到但方法 ID 为空 | 方法名、参数、返回类型、静态性 |
| 只在缩减版本失败 | 最终 DEX 中类与方法的保留和改名 |
| 方法执行后出现异常 | Java 异常栈与实际输入 |

不要在每帧查找方法。若缓存 jclass，要为缓存建立正确的全局引用和释放时机。jmethodID 本身不是 jobject，不能把它当局部引用删除。

## 四、只在离线模型里改错描述符 · 15 分钟

打开[交互实验](../../demos/advanced/091-jni-method-signature.html)，把第一个参数从 int 改成 long，或把返回值改成 int。再只切换静态查询方式，观察描述符完全正确也可能失败。最后用 lab 和其他字符串各测一次业务结果。

项目验证先用正确签名跑两组正常参数，再做符号和最终包检查。不要拿错类型的调用接口搭配成功查询的 ID 试运行。下一课处理更隐蔽的错误，方法找到了，回调却发生在另一条线程。

## 资料与验证范围

[Android JNI 指南](https://developer.android.com/ndk/guides/jni-tips) · [JNI 类型](https://docs.oracle.com/en/java/javase/20/docs/specs/jni/types.html) · [JNI 函数](https://docs.oracle.com/en/java/javase/20/docs/specs/jni/functions.html)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · Android 回调到了，为什么不能直接改背包？](092-jni-thread-handoff.md) · [返回目录](../README.md)
