# UE5 的 Pak 怎么打？给手游做一次「雪山集市」

玩家刚进大厅，集市还没开，游戏就多下了 20 MB。你把大图移出首包，再进大厅一看，活动按钮空了。

[下载「雪山集市」互动练习](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/poster-lab.html) · [从 EX02 开始](EX02-uat-to-unrealpak.md) · [用 UnrealPak 打一次真包](build-lab/README.md)

![同一个大厅，三种打包方案。用独立小图既能离线显示，也不用先下整张海报。](fair-lobby.svg)

## 先玩三分钟

用浏览器打开下载好的 [poster-lab.html](poster-lab.html)。图片都在里面，可以离线玩。如果 GitHub 显示源码，点右上角的 **Download raw file**。

1. **第一次安装。** 先试 B 再试 C。让首包不超过 41 MB，还要让玩家断网时也能看到集市入口。
2. **开幕领奖。** 点进集市。试一次下载到一半断网，恢复后点右上角礼盒，领 100 枚雪币。
3. **周末返场。** 在新老玩家的手机之间来回切换。两人都装了返场补丁，为什么一个看见夜景，一个看见日出？

![返场当天，老玩家多启用了一份补丁，拿到的海报就变了。](fair-phones.svg)

## 想弄明白哪一步，就从哪一课读

第一次接触分包，先读 [EX01 · 雪山集市分包八课](EX01-shared-asset-chunk-rules.md)。从 [设计两份需求单](EX01/01-design.md) 开始，亲手试试 [金框归谁管](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/EX01/04-lab.html)，再 [逐行追两个函数](EX01/06-get-package-chunk-ids.md)，最后 [打两次包并做大厅验收](EX01/08-package-and-verify.md)。每课都附有[配套视频](EX01-shared-asset-chunk-rules.md#配套视频)。

第 125 课问游戏怎么读到文件。EX02 从同一个问题往回找，看看谁把文件装进去。

| 你在游戏里碰到的问题 | 打开讲义能做什么 |
| --- | --- |
| [EX02 · 大厅里一个小按钮，怎么让玩家多下了 20 MB？](EX02-uat-to-unrealpak.md) | 把大厅缩略图和活动大图分开，再跟 UAT 看海报怎么写进 Pak |
| [EX03 · 编辑器里有海报，装到手机怎么就没了？](EX03-cook-roots-and-dependencies.md) | 查出哪条引用让海报进入 Cook，补上服务器才知道的图 |
| [EX04 · 集市和雪道都用同一枚印章，谁来带？](EX04-asset-manager-chunk-ids.md) | 用两条独立玩法追踪同一枚印章的 Chunk ID |
| [EX05 · 优先级调到 100，怎么还打了两份？](EX05-primary-asset-label-rules.md) | 分清标签按目录、手动选择和沿引用找资源的区别 |
| [EX06 · 只开一个活动，为什么要下两个 Pak？](EX06-chunk-manifests.md) | 查清单与分卷，区分下了两遍和还缺一卷 |
| [EX07 · 八兆的开场动画，值得单独打包吗？](EX07-delivery-layout.md) | 算四类玩家的下载量，检查公共包由谁先下载 |
| [EX08 · 返场换回夜景，补丁里怎么没有海报？](EX08-generate-patch.md) | 用 UnrealPak 做出开幕、返场两份补丁，核对海报和删除记录 |
| [EX09 · 进度条满了，为什么还领不到雪币？](EX09-chunkdownloader.md) | 在下载中断、编号填错、未挂载时保住大厅 |
| [EX10 · 游戏里有海报，翻遍 Pak 怎么找不到？](EX10-iostore-patch.md) | 打开 IoStore 清单，核对哪些数据块变了 |
| [EX11 · 返场那天，老玩家看到的怎么还是金色？](EX11-android-release-lab.md) | 对照新装、老玩家更新和试用中断，检查海报与奖励 |

## 想接着读源码

[第 125 课 · 游戏怎么读到文件](125-platform-file.md) · [EX01 · 共享边框](EX01-shared-asset-chunk-rules.md) · [Pak 完整路线](PAK_SERIES.md) · [Android 验收表](build-lab/RECORD.md)

互动页里的安装大小、网络和奖励是教学模拟。EX08 的四个 Pak 来自本地 UE 5.7.4 工具实际建包、列清单和解包的结果。完整 UE 工程和 Android 真机实验留有单独的验收表。

[课程总目录](../README.md) · [进度与验证范围](../../PROGRESS.md)
