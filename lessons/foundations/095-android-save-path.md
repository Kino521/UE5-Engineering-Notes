# 第 95 课 · 手机里找不到存档，游戏怎么还能读到？

[目录](../README.md) · [上一课](094-application-lifecycle.md) · [离线实验](../../demos/advanced/095-android-save-path.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 94 课里，进程重新启动后玩家的药水数量恢复了。你拿文件管理器去熟悉的目录找，却没有发现那份存档。先把“游戏能读”“外部工具能看见”“文件真的在这个位置”分成三个问题。

![应用回读与外部可见性分别验证](../../assets/advanced/095-android-save-path.svg)

## 一、同一份数据有几种地址 · 15 分钟

| 层次 | 示例 | 谁解释它 |
|---|---|---|
| 档案标识 | Lab_ProfileA_01、用户 0 | 游戏和平台存档系统 |
| 引擎文件名 | ProjectSavedDir 下的测试文件 | 文件管理器与平台文件层 |
| Android 目录 | filesDir、getExternalFilesDir(null) | 当前应用和 Android 系统 |
| 调试工具视图 | 手机文件管理器能列出的目录 | 工具所属进程及其权限 |

应用专属的外部目录也有访问限制。外部并不保证任意文件管理器都能浏览。内部和外部应用专属文件通常随卸载移除，缓存目录还可能更早被系统清理。为了验证跨进程持久化，先只做退出重启，不要把卸载重装混在同一组里。

## 二、先写一个可以独立核对的标记 · 20 分钟

在 Development 包的调试按钮中放下面的函数。包含 Misc/Paths.h、Misc/FileHelper.h、HAL/FileManager.h。实验只写专用测试子目录。第一次传 true，彻底结束测试进程后再次启动，只传 false。

~~~cpp
static void ProbeBagFile(bool bWrite)
{
    const FString Dir = FPaths::Combine(
        FPaths::ProjectSavedDir(), TEXT("BagLab95"));
    const FString Path = FPaths::Combine(Dir, TEXT("probe.txt"));
    if (bWrite)
    {
        IFileManager::Get().MakeDirectory(*Dir, true);
        if (!FFileHelper::SaveStringToFile(TEXT("round-95"), *Path))
        {
            UE_LOG(LogTemp, Warning, TEXT("probe write failed"));
            return;
        }
    }
    FString Value;
    const bool bRead = FFileHelper::LoadFileToString(Value, *Path);
    UE_LOG(LogTemp, Display, TEXT("logical=%s read=%d match=%d"),
        *Path, bRead, bRead && Value == TEXT("round-95"));
}
~~~

每轮可以换一个测试值，避免旧文件碰巧匹配。这里打印的是传给 UE 的路径。即使调用 ConvertRelativePathToFull，也不能单凭字符串证明底层 Android 文件实现最后打开的物理地址。日志中的设备路径在对外分享前做脱敏。

## 三、沿两条路径分别追 · 15 分钟

普通文件从 Runtime/Core 下的 FFileHelper::SaveStringToFile、IFileManager::CreateFileWriter 追到当前 IPlatformFile 的 OpenWrite。观察每层收到和传出的文件名。Android 平台实现可从 AndroidFile.cpp 及分支实际的平台文件类开始查。

存档路径沿 UGameplayStatics::SaveGameToSlot 到 SaveDataToSlot，观察实际 ISaveGameSystem 类型。若走 Runtime/Engine/Public/SaveGameSystem.h 中的 FGenericSaveGameSystem，再跟 GetSaveGamePath。若平台实现接管了存档，不要强行套用普通文件路径。

~~~mermaid
flowchart TD
 A[冷启动读档] --> B{专用标记能读吗}
 B -->|不能| C[检查写入结果和应用目录]
 B -->|能| D{槽位读回正确吗}
 D -->|不能| E[核对档案与平台存档实现]
 D -->|能| F[检查外部工具的观察范围]
~~~

## 四、同一台机器做两轮 · 15 分钟

在生成 Activity 的测试代码中比较 getFilesDir() 和 getExternalFilesDir(null)，后者要判空。在 UE 的 Android 设置里核对 Use ExternalFilesDir for UnrealGame Files，沿生成配置和原生初始化查本次构建实际采用的目录。不要硬编码 /sdcard 或假定不同包名共用路径。

打开[交互实验](../../demos/advanced/095-android-save-path.html)，依次改变测试文件、槽位和工具可见性。它只给出下一步排查方向。实际验收还要保存包名、构建类型、进程轮次、写入返回值和冷启动结果。如果下一次连 read 日志都没看到，如何证明是读失败还是日志被过滤了？

## 资料与验证范围

[UE 存档实现](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FGenericSaveGameSystem) · [Android 设置](https://dev.epicgames.com/documentation/unreal-engine/android-settings-in-the-unreal-engine-project-settings) · [应用专属存储](https://developer.android.com/training/data-storage/app-specific) · [文件写入](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FFileHelper/SaveStringToFile)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 没有看到那条 UE_LOG，就能判定函数没执行吗？](096-android-logcat.md) · [返回目录](../README.md)
