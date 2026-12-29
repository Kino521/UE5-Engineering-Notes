# Pak 分包实战 11 · 把补丁发到手机上，怎样证明能升级也能回退？

[← EX10](EX10-iostore-patch.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [结课记录 →](build-lab/RECORD.md)

**串起离线首启、跨版本更新、故障恢复和发布验收**　｜　约 90 分钟，构建等待另计

## 01　最后一次问，登录页到底应该显示几

发行把两台手机放在桌上。甲昨天没参加测试，停在 1.0。乙昨晚已经领到 1.1。今天都装了 1.2，甲的登录页显示 1，乙显示 2。测试问哪台坏了。

先别急着说“数字大的那台是新的”。翻开 [EX08](EX08-generate-patch.md) 的目标表。**1.2 有意把文本恢复成 1，却仍然保留活动新增内容。** 一个读到 1 的客户端可能是 1.0，也可能是 1.2。我们需要一份能区分这两种情况的验收合同。

| 发布集合 | 新开文本 | 活动独有标记 | 活动地图 | 旧入口 |
| --- | --- | --- | --- | --- |
| 1.0 | Version=1 | 不存在 | 基线大厅可用，活动未开 | 旧入口可读 |
| 1.1 | Version=2 | `T_Seal11` | 金色标记、地图回报 11 | 关闭 |
| 1.2 | Version=1 | `T_Seal12` | 青色标记、地图回报 12 | 关闭 |

这里把文本实验扩展成游戏工程。`T_Seal12` 是新建的真实贴图，使用从未加载过的独有路径。旧入口关闭由业务规则判定，传统文件删除另查 `Old.txt`。两者没有自动绑定关系。没有活动内容的合法离线大厅，只验收 0 组的承诺，不把可选活动缺席误判成启动失败。

![从已确认版本试用候选，探针通过后提交，故障路径回到上一个完整版本。](EX11-design.svg)

## 02　先造一套你能说清楚的包

1. 新建可控的 Android Development 小工程，固定一个设备、引擎版本、包标识、ABI 和纹理目标，例如 Android ASTC。启动地图为 `L_Start`。放置大厅平面和边框，活动的 `L_Test` 放一张能清楚辨认颜色与图案的平面。让地图上的测试 Actor 在 BeginPlay 输出自己的固定编号。
2. 保留 EX02 的 `Content/PakLab/Text/Version.txt`，只把 Text 目录作为 UFS 普通文件。它比[第 133 课](133-android-patch-rollback.md)多一级 `Text/`，下面的读取路径同步改变。地图、贴图走 Cook。活动入口不硬引用活动地图和海报原图。用 EX05 的规则保证候选资产确实参与 Cook。
3. 搭建 EX07 的交付计划。0 随安装，1001 是活动，1003 是它依赖的公共内容。查两轮实际归属。若活动文件已经随安装完整到达，就不能用这一轮证明按需下载。先制作只含必需内容的受支持安装组合。
4. 建立独立的 Android 1.0 基线，留存完整构建与版本表。分别从这份基线制作 1.1 和 1.2 的候选。保持二进制和项目序列化约定兼容。**不要把 EX08 的 Windows 文本包当 Android 资产补丁。** 若目标平台未走差异包分支，可用独立完整活动组练习版本切换，并在报告里写清本次验证的是全组替换。
5. 先在隔离副本里验证每套完整制品。传统 Pak 查所有分卷与同路径覆盖，IoStore 查基线加候选所需的整组元数据和分区。每次只激活一个合法组合。客户端尚无受控装载点时，先用独立构建做三组冷启动对照，下载与自动回滚两栏保持待验。

## 03　把版本选择放在第一次读取之前

想象你把“选包”放在大厅 Actor 的 BeginPlay。此时地图、默认对象和一部分 UI 已经开始加载。你能够证明没有人读过旧海报吗？

从 `Source/Runtime/PakFile/Private/IPlatformFilePak.cpp` 的 `GetPakFolders`、`MountAllPakFiles` 和 `Mount` 反向看调用者。在项目实际启动入口记录第一次扫描、第一次包查询与第一次业务读取。若自动扫描早于版本选择，先把候选、旧补丁和下载中的文件置于自动扫描范围外。只有发布状态选中的完整集合才能进入本轮。首屏之前就需要替换的内容要求更早的受控启动流程。

对仅在大厅之后进入的独立活动，可以把首次活动请求推迟到安装和确认完成。若内容已经载入，回到[第 134 课](134-pak-unmount-lifecycle.md)查异步请求、持有者和流送。无法证明能安全切换时，采用隔离保存、下次启动选择的方式。

### 写一条能推翻自己的日志

把这个探针放在测试 Actor 的 .cpp。由上层在已选集合准备好后调用，传入候选发布表中的预期文本。它只校验文本，`Build` 是预期发布标识，不能用这个入参证明实际来源。

~~~cpp
#include "CoreMinimal.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

static bool ProbeEX11(const FString& Build, const FString& Expected)
{
    const FString Name = FPaths::ProjectContentDir() / TEXT("PakLab/Text/Version.txt");
    TArray<uint8> Bytes;
    const bool bRead = FFileHelper::LoadFileToArray(Bytes, *Name);
    const FTCHARToUTF8 Want(*Expected);
    const bool bMatch = bRead && Bytes.Num() == 9 && Want.Length() == 9
        && FMemory::Memcmp(Bytes.GetData(), Want.Get(), 9) == 0;
    UE_LOG(LogTemp, Display, TEXT("PakLab build=%s read=%d size=%d textOK=%d"),
        *Build, bRead, Bytes.Num(), bMatch);
    return bMatch;
}
~~~

随后用标记的 Soft Object Reference 走 Blueprint 的 Async Load Asset。Completed 时核对本轮请求编号、对象有效性和实际对象路径。进入 `L_Test`，记录地图 BeginPlay 编号，再观察画面和后续流送。若 1.2 错取了 1.0，文本会通过，独有标记会失败。这正是安排第二项检查的理由。

## 04　谁有资格宣布版本生效

[实验台](build-lab/lab.py) 的 `python lab.py release` 把持久化记录当成一张每次可原子替换的小卡片。下面是**项目策略**，要由项目实现。下载插件不代替它。

| 写入点 | 此时允许做什么 | 在这里中断并重新启动 |
| --- | --- | --- |
| confirmed=1.0 | 继续用上一套，下载进入隔离目录 | 半包不可见 |
| pending=1.2 | 已验证完整集合、目标平台和兼容基线 | 可以准备试用，不能直接认定成功 |
| trial=1.2 | 先耐久记录试用，再首次使用候选 | 未确认的试用应隔离，回到上一套已确认组合 |
| confirmed=1.2 | 文本、独有资源、地图和业务都通过，再整体提交状态 | 重新读取记录，离线重启核对 1.2 |

真实设备还要处理状态落盘失败、空间不足、进程终止和跨版本存档兼容。回退需要保留上一套完整数据并确保仍获准使用。若之前确认的是 1.1，试用 1.2 失败应恢复 1.1 对应的组合。不能总把“回退”写死成出厂版本。失败 UI 要给出能继续使用大厅的路径。

## 05　让甲乙两台手机做相同的动作

用 Android 打包输出配套的安装方式安装自己的测试程序。先开一个单独的 PowerShell 窗口采集探针，包名按练习工程填写。下列命令不清空设备日志。若日志未出现在相应输出，先用开发包确认日志设置和设备选择。

~~~powershell
adb devices
$serial = 'REPLACE_WITH_SERIAL'
adb -s $serial logcat -v threadtime | Select-String 'PakLab|LogPakFile|LogIoStore|LogChunkDownloader'
~~~

把 `REPLACE_WITH_SERIAL` 换成设备列表里的实际序列号。分别给甲路径 1.0 → 1.2、乙路径 1.0 → 1.1 → 1.2、丙路径 1.1 → 1.2 试用失败建独立记录。只有一台机器时，用可恢复的隔离测试环境依次执行，不能让上一轮缓存混进“新装”组。

- 甲与乙均应得到文本 1、`T_Seal12`、地图编号 12。乙若得到 2，先查 1.1 的容器有没有进入本轮挂载集合。新读正确而画面旧，去查对象与回调。
- 丙在试用记录已经落盘、确认之前停止自建测试进程，重启后预期回到文本 2、`T_Seal11`、地图编号 11。再做一次缺少一卷的试验，要求在允许激活前就拒绝。
- 最后在确认完成后断网重启。已承诺可离线进入的内容应继续可用。若候选只存在下载器临时缓存，需要另做持久可用性验证。

## 06　这次真的可以交卷了吗

打开[发布验收记录](build-lab/RECORD.md)。为每一项填入同一轮的构建标识、清单、安装文件、挂载或容器来源、探针和重启结果。没有自动状态机时只能报告手工恢复。没有真机结果时保留待验。

回到最初那个下午。发行问“版本改好了吗”。现在你可以先回答哪一份基线、哪一组候选、哪条升级路径，再用独立证据说明这次玩家能看到什么、失败后能回到哪里。那九个字节仍然有用，只是你已经知道它们证明不到哪一步。

---

**Epic 资料**　[Android 打包与纹理格式 · 5.9](https://dev.epicgames.com/documentation/unreal-engine/packaging-android-projects-in-unreal-engine?lang=en-US) · [缓存与挂载的边界 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ChunkDownloader/FChunkDownloader) · [平台适用性 · 5.9](https://dev.epicgames.com/documentation/unreal-engine/how-to-create-a-patch-in-unreal-engine?lang=en-US)

源码相对 `Engine/`，实现细节取自本地 UE 5.7.4 分支静态阅读。链接标注查阅时的文档版本。[验证范围与复现实验](build-lab/README.md)

[← EX10](EX10-iostore-patch.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [结课记录 →](build-lab/RECORD.md)
