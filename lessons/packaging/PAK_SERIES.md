# Pak 源码研读 · 从读文件到给手游发活动补丁

[课程总目录](../README.md) · [学习进度](../../PROGRESS.md) · [第 125 课](125-platform-file.md) · [直接试玩雪山集市](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/poster-lab.html)

想看游戏如何找到同名文件，从第 125 课开始。想自己给游戏做一次限时活动，从 [EX02](EX02-uat-to-unrealpak.md) 开始。两条路线在 [EX08](EX08-generate-patch.md) 碰到同一个问题，补丁里没放海报，游戏从哪里读图？

## 一 · 从字节到挂载

| 课程 | 亲手解决的问题 |
| --- | --- |
| [125 · 让业务照常打开文件](125-platform-file.md) | 谁负责把文件名变成一段字节？ |
| [126 · 让容器自己描述内容](126-pak-format-index.md) | 读者先去文件尾，再回来取正文 |
| [127 · 让新包参与查询](127-pak-platform-file-mount.md) | 谁把下载好的包交给读者？ |

## 二 · 选择文件与读取数据

| 课程 | 亲手解决的问题 |
| --- | --- |
| [128 · 处理同名覆盖与删除](128-mount-point-path-pak-order.md) | 同一个请求，两个完全不同的相对名 |
| [129 · 控制一次读取的代价](129-pak-file-read-compression.md) | 只移动 1 KiB，解码量为什么翻倍？ |

## 三 · 从发布验收到地图加载

| 课程 | 亲手解决的问题 |
| --- | --- |
| [130 · 决定哪些内容可以使用](130-pak-encryption-signing.md) | 三个独立判断，谁能批准上线？ |
| [131 · 把构建验收自动化](131-pak-list-audit.md) | 路径都在，为什么验收仍会出错？ |
| [132 · 从读取字节追到加载对象](132-pak-iostore-zen-loader.md) | 加载地图要等哪一段？ |

## 四 · 在手机上切换版本

| 课程 | 亲手解决的问题 |
| --- | --- |
| [133 · 在崩溃后恢复版本](133-android-patch-rollback.md) | 在哪一次写入之后才算更新成功？ |
| [134 · 让旧资源安全退出](134-pak-unmount-lifecycle.md) | 最后到达的回调，应该更新谁？ |

## 分包加课 · 从共享贴图开始

[EX01 八课目录](EX01-shared-asset-chunk-rules.md) · [配套视频](EX01-shared-asset-chunk-rules.md#配套视频) · [源码位置](EX01-shared-asset-chunk-rules.md#源码位置)

| 课程 | 亲手解决的问题 |
| --- | --- |
| [EX01-01　假如让你设计一个游戏分包系统](EX01/01-design.md) | 同一张图放一份还是两份？用断网首启和下载量选方案。 |
| [EX01-02　为什么 UE 需要 Asset Manager 和 Asset Registry](EX01/02-manager-and-registry.md) | 能搜到贴图，为什么还不知道该随哪个活动发？ |
| [EX01-03　PrimaryAssetLabel 怎么创建、保存和读取](EX01/03-primary-asset-label.md) | 在两个标签里手选同一张图。跟着 Save 看路径和组号如何记下来。 |
| [EX01-04　UE 如何建立资源之间的管理关系](EX01/04-management-database.md) | 拿着金框，为什么能查到两张需求单？动手取消一次勾选。 |
| [EX01-05　从 Cook 入口追踪分包源码](EX01/05-cook-to-manifest.md) | 海报根本没做出来，还是做出来去了 0？找对 Cook 进程和断点。 |
| [EX01-06　GetPackageChunkIds 逐行源码分析](EX01/06-get-package-chunk-ids.md) | 沿着一个数组单步，看两个函数怎样把名字变成组号。 |
| [EX01-07　共享资源、优先级和父子分包规则](EX01/07-shared-rules.md) | 保持图片不动，改一个编号，再改变前置关系，比较三种结果。 |
| [EX01-08　完整 UE 工程打包与结果验证](EX01/08-package-and-verify.md) | 打两次包，查明细和成品，最后让缺活动包的大厅真正跑起来。 |

## 五 · 给雪山集市打包、分包和更新

![开幕从蓝色改成金色，返场改回蓝色并保留礼盒](fair-poster.svg)

[下载「雪山集市」互动练习](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/poster-lab.html) · [从 EX02 开始](EX02-uat-to-unrealpak.md) · [用 UnrealPak 打一次真包](build-lab/README.md)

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

[离线模型](build-lab/lab.py) · [真实 UnrealPak 脚本](build-lab/real_pak.py) · [项目验收表](build-lab/RECORD.md)

Win64 上已用普通 SVG 文件生成四个传统 Pak 并检查解包结果。八组离线模型和 22 项单元测试通过。本地 UE 5.7.4 分支用于源码对照。项目 Cook、IoStore 实包、插件联网和 Android 真机需单独验证。

## 第 125–134 课的配套练习

在本目录用 Python 3 运行 [pak_walk.py](pak_walk.py)。只用标准库，六个测试分别验证游标、索引、半包、根目录、覆盖与旧数据、跨块边界。练习使用区分大小写的简单前缀和内存副本，省略真实 Pak 的格式版本、加密、删除记录、并发与 IoStore。

~~~bash
python pak_walk.py
python pak_walk.py Lab.test_128_path
~~~

把 test_128_path 里的挂载根从 Content/UI/ 改成 Content/，先别改断言。这时游戏会命中另一份同名文件，原来的断言会失败。能解释这次失败，就能把“修好了路径”与“调高了顺序”区分开。

## 真实项目如何选断点

| 现场现象 | 第一个观察点 | 看到什么就换方向 |
| --- | --- | --- |
| 包已下载，海报仍旧 | 127 的独有文件 + 128 的相对查询键 | 重读正文已经更新，去 134 查 UI 持有者 |
| 活动包太大 | EX01 的管理者集合和产物清单 | 分组合理却卡顿，去 129 看解码和 132 看加载轨迹 |
| 清单齐，地图加载失败 | 132 的包元数据及容器组合 | 仅更新后首次启动失败，去 133 看候选与确认记录 |

[131 清单工具](131-tool/pak_audit.py) · [132 双构建记录](132-lab-record.md) · [133 故障记录](133-lab-record.md) · [134 生命周期记录](134-lab-record.md)

第 125–134 课按 UE 5.8 公开接口与源码路径组织阅读。配图为教学示意，私有实现、实际调用顺序及定制分支差异需用本地源码和断点核对。Python 模型与清单工具的合成测试不能替代 UE 构建、性能采样或 Android 真机实验。

## 第 125–134 课共用的实验记录

每次固定构建版本、设备、测试文件与测试轮次。先记录预测，再改变一个条件。若某项不可测，写明原因。不要把预测填进实测列。

| 轮次 | 唯一改动 | 预期 | 实际来源或调用栈 | 字节、耗时或业务结果 | 哪个判断被推翻 |
| --- | --- | --- | --- | --- | --- |
| A 基线 | 无 | | | | |
| B 对照 | | | | | |
| A 恢复 | 恢复原值 | | | | |

结课时拿到“新版没有生效”的报告，能否给出第一条应采集的证据，再说出什么结果会让你换一个排查方向？例如重新读取已经拿到了夜景图，界面却还在显示日出，就该看看控件还拿着哪张贴图。
