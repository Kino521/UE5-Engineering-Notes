# EX11　返场那天，老玩家看到的怎么还是金色？

周末，雪山集市返场。两位玩家都说自己更新完了，还各发了一张截图。

小林今天刚装游戏，看见蓝色夜景。阿杰上周领过礼盒，今天看到的还是金色日出。两个人用的手机型号相同，连点进集市的时间都差不多。

![返场当天，新玩家看到夜景。老玩家同时启用开幕补丁时看到日出。停用开幕补丁后，两人都看到夜景和礼盒。](fair-phones.svg)

[下载试玩，选「03 活动返场」](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/poster-lab.html)。先当小林，再切到阿杰。最后点「停用开幕补丁，重新进场」。注意，海报变了，右上角的礼盒还在。

## 只看颜色，能宣布修好了吗？

不能。还有一种情况也能看到蓝色。手机根本没用上返场补丁，只打开了最初的原包。

| 画面 | 在这场活动里意味着什么 |
| --- | --- |
| 蓝色夜景和雪花 | 这是最初的画面。要查返场的礼盒有没有装好 |
| 金色日出和礼盒 | 和开幕画面一样。先查上周的包还在不在读，再查是否复用旧贴图 |
| 蓝色夜景和礼盒 | 两处外观都对了。再进摊位，确认能操作、领取状态正确 |

阿杰修好以后，不该因为重装资源就能再领一次同批奖励。活动资源、游戏内的领取记录要分别核对。测试时让服务器返回这个账号的真实领取状态。

## 给阿杰的手机做一次故障测试

先假设上周的开幕活动仍允许使用。把它的整套资源留好。这次下载放到游戏不会自己扫描的地方，等文件齐了，再安排下一次启动试用。

**就在第一次试进集市时，让测试程序中断。** 下一次启动，如果游戏只记得「下载完成」，就可能每次都选中那份一打开就崩的资源。

![先记录正在试用，确认海报、礼盒与进场都正常后再认定成功。中断则恢复上一套确认过的内容。](EX11-design.svg)

在这个练习里，游戏会先记下「准备试用返场」。只有集市真的能玩，才改成「返场可用」。重启时如果只看到试用记录，就先恢复上次确认过的组合。若开幕活动已经下线，退回能用的大厅，停掉活动入口，别让过期活动重新发奖。

## 最后用三条路径验收

1. **新玩家。** 原包直接加返场补丁。重启，检查蓝色夜景、礼盒和摊位。
2. **老玩家。** 先参加开幕，再更新到返场。结果要和新玩家相同。若画面还旧，查第一次读海报时命中哪个包。读到的已是夜景，就去查界面还拿着哪个对象。
3. **更新被打断的玩家。** 分别试下载一半、缺一卷、试用中断。大厅仍要能用。修复后再进场，同一次奖励只能到账一次。

[打开真机记录表](build-lab/RECORD.md)把结果分开记。网页能演示为什么会出现两张海报，真实工程里是哪一次读取出了问题，还要靠设备上的证据。

<details>
<summary>在 Android 练习工程里做出这三种画面</summary>

1. 用自建的 Android Development 工程，固定引擎、设备、应用标识、ABI、纹理格式和地图集。比如选择 Android ASTC。启动地图 `L_Start` 只展示边框和小图，活动地图 `L_Fair` 展示大图、奖品标识和可以点击的摊位。
2. 大厅不要通过默认 Brush、类默认对象或预加载列表直接拿活动大图。用 EX05 的标签让活动地图和专用贴图进入 Cook。按 EX07 分好大厅 0、集市 1001、公共内容 1003。检查实际归属和首包安装内容。首次进大厅就已经装有整个集市的样本，不能用来验证按需下载。
3. 在 Android 上独立保留最初那套活动资源。先在测试环境验证蓝色海报和雪花。再分别基于它生成开幕、返场内容。大图沿用同一路径，奖品标识分别用 `T_Snow`、`T_Gift`。入口在完成安装后再请求活动资产。EX08 的 Windows SVG 包只用于观察写包行为。
4. 每套先验证一次完整构建，再核对分包。传统 Pak 看所有分卷和同路径覆盖。IoStore 看原容器、候选容器、索引和数据分区。目标平台若需要全组替换，就按全组做实验并写进记录。没有实现受控启动流程时可以先做三个独立构建，下载和回退留作待验。

</details>

<details>
<summary>从 UE 第一次找海报的位置往回查，分清拿错文件和显示旧对象</summary>

想象你把“选包”放在大厅 Actor 的 BeginPlay。此时地图、默认对象和一部分 UI 已经开始加载。你能够证明没有人读过旧海报吗？

从 `Source/Runtime/PakFile/Private/IPlatformFilePak.cpp` 的 `GetPakFolders`、`MountAllPakFiles` 和 `Mount` 反向看调用者。在项目实际启动入口记录第一次扫描、第一次包查询与第一次业务读取。若自动扫描早于这次选包，就把待试用的补丁、旧补丁和没下完的文件放到自动扫描范围外。只有发布状态选中的完整集合才能进入本轮。首屏之前就需要替换的内容要求更早的受控启动流程。

对仅在大厅之后进入的独立活动，可以把首次活动请求推迟到安装和确认完成。若内容已经载入，回到[第 134 课](134-pak-unmount-lifecycle.md)查异步请求、持有者和流送。无法证明能安全切换时，采用隔离保存、下次启动选择的方式。

在测试项目的活动控件中用 **Async Load Asset** 加载对应的贴图软引用。完成时先确认请求仍属于当前这次进场，再把实际 Image 和回调返回的贴图传给下面的诊断函数。它检查界面此刻是不是拿着刚加载的对象，适用于 Brush 直接使用贴图的例子。示例未在工程中编译。

~~~cpp
#include "Components/Image.h"
#include "Engine/Texture2D.h"

static void InspectFairPoster(UImage* Image, UTexture2D* Loaded)
{
    if (!IsValid(Image) || !IsValid(Loaded))
    {
        UE_LOG(LogTemp, Warning, TEXT("PakLab poster or widget missing"));
        return;
    }
    const UObject* Shown = Image->GetBrush().GetResourceObject();
    UE_LOG(LogTemp, Display, TEXT("PakLab loaded=%s shown=%s same=%d"),
        *Loaded->GetPathName(), *GetPathNameSafe(Shown), Shown == Loaded);
}
~~~

如果这里打印 `same=1`，也只能说明两个指针相同。开幕和返场的海报路径可以完全一样，加载系统还可能复用了已经存在的对象。冷启动后把首次命中的文件或 I/O 来源、礼盒对象、地图 BeginPlay、最终画面和交互结果放在一起看。项目若给 Brush 绑定的是材质，就要追到材质的纹理参数。

</details>

<details>
<summary>用 adb 看首次启动，再模拟一次试用中断</summary>

用 Android 打包输出配套的安装方式安装自己的测试程序。先开一个单独的 PowerShell 窗口看测试日志。下列命令不清空设备日志。若日志未出现在相应输出，先用开发包确认日志设置和设备选择。

~~~powershell
adb devices
$serial = 'REPLACE_WITH_SERIAL'
adb -s $serial logcat -v threadtime | Select-String 'PakLab|LogPakFile|LogIoStore|LogChunkDownloader'
~~~

把 `REPLACE_WITH_SERIAL` 换成设备列表里的实际序列号。分别记录新玩家、老玩家和中断重启三轮。确认后再做一次断网重启，只要求项目承诺能离线用的内容可用。

在 [build-lab](build-lab/README.md) 下运行 `python lab.py release` 可以先模拟这组选择。

| 游戏记录了什么 | 下次启动该做什么 |
| --- | --- |
| `confirmed=fair` | 沿用已验证的开幕组合 |
| `pending=encore` | 已核对完整性和兼容性，先记下即将试用 |
| `trial=encore`，没有确认 | 隔离这次试用，恢复仍允许使用的上次组合 |
| `confirmed=encore` | 用返场组合冷启动，核对离线内容 |

这是项目自己实现的策略。正式工程需要能可靠写入和恢复的记录、足够空间、独立的每次试用编号、可恢复的上一套制品，以及对存档和服务器兼容性的检查。下载器可能清理旧缓存，不能把唯一的回退副本放在那里。

</details>

---

**Epic 资料**　[Android 打包与纹理格式 · 5.9](https://dev.epicgames.com/documentation/unreal-engine/packaging-android-projects-in-unreal-engine?lang=en-US) · [缓存与挂载的边界 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ChunkDownloader/FChunkDownloader) · [平台适用性 · 5.9](https://dev.epicgames.com/documentation/unreal-engine/how-to-create-a-patch-in-unreal-engine?lang=en-US)

源码路径从 `Engine/` 算起。按本地 UE 5.7.4 分支核对，其他分支可按函数名搜索。[验证范围与复现实验](build-lab/README.md)

[← EX10](EX10-iostore-patch.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [结课记录 →](build-lab/RECORD.md)
