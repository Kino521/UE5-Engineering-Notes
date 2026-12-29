# EX01　雪山集市分包课 · 一张金框，手机要下几份？

玩家第一次进大厅就要看见头像金框。第二天打开雪山集市，奖励格子也要画同一张金框。海报很大，最好等玩家真要进集市再给他。**如果今晚集市的包没下载完，明早登录大厅，头像框还在吗？**

[从第 1 课开始](EX01/01-design.md)　·　[亲手改两张单](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/EX01/04-lab.html)　·　[对照两个函数](EX01/06-get-package-chunk-ids.md)　·　[直接做打包实验](EX01/08-package-and-verify.md)

![大厅与集市使用相同金框。大厅先到，集市可以晚到。](EX01-frame.svg)

## 八节课，跟着金框走

| 课程 | 学完亲手回答的问题 |
| --- | --- |
| [EX01-01　假如让你设计一个游戏分包系统](EX01/01-design.md) | 同一张图放一份还是两份？用断网首启和下载量选方案。 |
| [EX01-02　为什么 UE 需要 Asset Manager 和 Asset Registry](EX01/02-manager-and-registry.md) | 能搜到贴图，为什么还不知道该随哪个活动发？ |
| [EX01-03　PrimaryAssetLabel 怎么创建、保存和读取](EX01/03-primary-asset-label.md) | 在两个标签里手选同一张图。跟着 Save 看路径和组号如何记下来。 |
| [EX01-04　UE 如何建立资源之间的管理关系](EX01/04-management-database.md) | 拿着金框，为什么能查到两张需求单？动手取消一次勾选。 |
| [EX01-05　从 Cook 入口追踪分包源码](EX01/05-cook-to-manifest.md) | 海报根本没做出来，还是做出来去了 0？找对 Cook 进程和断点。 |
| [EX01-06　GetPackageChunkIds 逐行源码分析](EX01/06-get-package-chunk-ids.md) | 沿着一个数组单步，看两个函数怎样把名字变成组号。 |
| [EX01-07　共享资源、优先级和父子分包规则](EX01/07-shared-rules.md) | 保持图片不动，改一个编号，再改变前置关系，比较三种结果。 |
| [EX01-08　完整 UE 工程打包与结果验证](EX01/08-package-and-verify.md) | 打两次包，查明细和成品，最后让缺活动包的大厅真正跑起来。 |

第一次学，建议分三次完成。先读 1–3，在编辑器里建两张图和两张标签。再读 4–6，顺着金框从登记走到返回。最后读 7–8，改变一个条件，用生成的文件验证预测。

## 想想孩子上学要带几把尺子

数学课和美术课都要直尺。上午那把一直留在书包里，下午就不用再带一把。可是两个可以单独报名的周末班，谁也不能假定孩子已经从另一个班领过尺子。[第 1 课](EX01/01-design.md) 用这两个条件来决定谁该带金框。

## 跟着金框走一遍源码

如果你在第一个函数和第二个函数之间卡住，先把自己想成打包员。你在桌上放了一张空白装箱单，手里拿着一只金框。

| 你问的话 | UE 此时做的事 | 你手里多了什么 |
| --- | --- | --- |
| 谁订过它？ | `GetPackageChunkIds` 通过 `GetPackageManagers` 查管理者 | 大厅和集市两个名字，纸上还没有组号 |
| 这两张单分别发往哪组？ | `GetPrimaryAssetSetChunkIds` 查各自的规则 | 暂时记下 `[0, 1001]` |
| 集市开门时，谁一定已经把金框送到？ | `RemoveRedundantChunks` 发现当前名单里有前置组 0 | 划掉金框的 1001，剩 `[0]` |
| 交回哪张单？ | 调用者接着读 `TargetChunks`，它在函数里叫 `OutChunkList` | 还是原来那张纸。函数另用 `true` 表示找到有效规则 |

换成海报重新算。没人给 0 订海报，所以集市的 1001 必须留。两个界面可以画同一张金框，集市包也没有凭空消失。

## 为什么 UE 要把这件事拆成两个函数？

拿着贴图包名时要先查管理者。已经拿到管理者集合时，可以直接算编号。两个入口的实际调用点在 [第 6 课](EX01/06-get-package-chunk-ids.md)。

## 在 UE 里做一遍

### 不装 UE 也能单步看

- **还没装 UE**　下载 [第 4 课的需求单实验](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/EX01/04-lab.html) 和 [第 6 课的数组单步演示](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/ex01-chunk-walk.html)，用浏览器打开。GitHub 如显示源代码，可点 **Download raw file**。两个演示都能离线操作。

### 在编辑器里验证

- **有编辑器**　先照 [详情面板示意](EX01/03-primary-asset-label.md) 填标签，再到 [打包设置](EX01/05-cook-to-manifest.md)。做 [两次构建与 UI 验收](EX01/08-package-and-verify.md) 时，先核对组号，再接界面，避免首次加载影响对照结果。
- **想看 C++**　[独立样例](build-lab/ex01_chunk.cpp) 的编译与运行步骤在 [第 6 课](EX01/06-get-package-chunk-ids.md)。有带符号的引擎可从 [第 5 课](EX01/05-cook-to-manifest.md) 的调用者断进去。

## 源码位置

<details>
<summary>展开查看从编辑器到打包清单的源码文件、行号和调用理由</summary>

下面以本地 UE 5.7.4 分支为准。路径从 `Engine/Source/` 开始。先看表中加粗的三个位置，其余等遇到具体问题再查。行号只用于定位这份分支，其他引擎可以搜函数名。

| 你做了什么 | 源码文件和位置 | 这一站记住什么 |
| --- | --- | --- |
| 你把图填进 Explicit Assets | `Runtime/Engine/Classes/Engine/PrimaryAssetLabel.h` 第 43–44 行 | `ExplicitAssets` 保存手选的软引用，属性上有 `AssetBundles` 标记 |
| 你填了组号和优先级 | `Runtime/Engine/Classes/Engine/AssetManagerTypes.h` 第 66–87 行 | `FPrimaryAssetRules` 把组号、优先级、是否递归和 Cook 规则放到一起 |
| 保存或重新加载标签 | `Runtime/Engine/Private/DataAsset.cpp` 第 30、44、112 行，`Runtime/Engine/Private/PrimaryAssetLabel.cpp` 第 33、35、95 行 | 父类读取带标记的属性，子类还可以按目录选图，并用 `SetPrimaryAssetRules` 登记这张标签的规则 |
| 管理器收集配对 | `Runtime/Engine/Private/AssetManager.cpp` 第 4430、4480–4508、4535–4561 行 | `UpdateManagementDatabase` 从标签取出包名，调用 `SetManageReferences`。本例关了递归，仍会保留手选的直接关系 |
| 记录关系和反向来源 | `Runtime/AssetRegistry/Private/AssetRegistry.cpp` 第 10279–10281 行 | 一次登记支持从标签找图，也能从图找回管理者 |
| Cook 准备列分组清单 | `Editor/UnrealEd/Private/CookOnTheFlyServer.cpp` 第 9909、9914 行 | `CookByTheBookFinishedInternal` 先调用 `FinalizeChunkIDs` 算组号，随后 `SaveManifests` 保存清单 |
| **调用者拿着金框来问** | `Editor/UnrealEd/Private/Commandlets/AssetRegistryGenerator.cpp` 第 1880 行调用，第 929、968–978 行处理 | 逐个处理包。先收集已有的编号，再把 `TargetChunks` 传进去 |
| **第一个函数查管理者** | `Runtime/Engine/Private/AssetManager.cpp` 第 5095–5122 行，反查在第 4097–4098 行 | `GetPackageChunkIds` 保留已有编号，查询资产注册表里的 `Manage` 关系，拿到 `ManagersSet` |
| **第二个函数读组号** | 同一文件第 5130–5162 行 | `GetPrimaryAssetSetChunkIds` 逐个读有效规则，加入没见过的号，再按父子关系去重 |
| 子组里那一份为什么消失了 | `Editor/UnrealEd/Private/Commandlets/ChunkDependencyInfo.cpp` 第 93–102、146–159 行 | 默认补齐父组关系。`RemoveRedundantChunks` 只有在数组里已经有祖先编号时才去掉相应子组 |
| 写进清单，再检查一次 | `AssetRegistryGenerator.cpp` 第 2497–2512、2655–2680、1115 行 | `AddPackageToManifest` 登记包，后续整理未分配的条目、父子组副本和最终清单 |

这些位置跨越了保存资产、准备管理关系、Cook 和写清单几个时刻。调试器不会从保存按钮一路单步走到最后一行。

</details>

## 配套视频

以下按 Epic 官方公开课的章节选段。主讲分组背景的 [Asset Manager Explained](https://dev.epicgames.com/community/learning/livestreams/Lbo/asset-manager-explained-inside-unreal) 和实操课 ChunkDownloader Explained 录于 2021 年，界面与 UE5 会有差异。每节正文都写了看完要回到编辑器或源码里查什么。视频讲概念和工具，5.7.4 的具体实现按本系列断点核对。

| 课次 | 直接跳到对应片段 |
| --- | --- |
| 01 | [先看运行效果 1:21:23](https://www.youtube.com/watch?v=h3A8qVb2VFk&t=4883s) · [理解 Chunk 31:19](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=1879s) |
| 02 | [资产注册表 02:50](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=170s) · [设计缘由 04:14](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=254s) |
| 03 | [分块实操 16:15](https://www.youtube.com/watch?v=h3A8qVb2VFk&t=975s) · [中文图文菜单](https://dev.epicgames.com/documentation/unreal-engine/preparing-assets-for-chunking-in-unreal-engine?lang=zh-CN) |
| 04 | [组织资产集合 19:10](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=1150s) · [调试工具 38:08](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=2288s) |
| 05 | [Cook 与打包 29:23](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=1763s) |
| 06 | [C++ 调用背景 16:58](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=1018s) · [分组规则 33:46](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=2026s) |
| 07 | [可选内容的标签与插件方案](https://www.youtube.com/watch?v=xqlS6iNGhL8) · [设置 Cook 规则 33:46](https://www.youtube.com/watch?v=9MGHBU5eNu0&t=2026s) |
| 08 | [检查文件大小 27:39](https://www.youtube.com/watch?v=h3A8qVb2VFk&t=1659s) · [中文视频 · 第 3 集资产审计](https://www.bilibili.com/video/BV1R24y1P7Nv/?p=3) |

**验证范围**　独立教学程序和普通 SVG 的 UnrealPak 实验与 UE 工程实验分开记录。自动 Cook、UMG 冷启动和真机行为未完成实测，见 [第 8 课](EX01/08-package-and-verify.md)。示例约定基础组先安装，客户端或发行平台还要实际保证这一点。

[第 125 课 · 文件从哪里读](125-platform-file.md) · [Pak 完整路线](PAK_SERIES.md) · [下一站 EX02 · 从 UAT 到 UnrealPak](EX02-uat-to-unrealpak.md)
