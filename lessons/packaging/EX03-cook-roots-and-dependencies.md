# EX03　编辑器里有海报，装到手机怎么就没了？

大厅按钮有图了。你又做了件看起来很顺手的事，把大海报的路径交给运营，等活动开放时再由服务器发给游戏。

编辑器里粘上这条路径，能打开海报。装到测试机，点进集市却只剩一个空框。

**先把时间拨回昨晚打包的时候。当时谁知道今天要用这张图？**

## 大厅边框和集市海报，差在哪儿？

UE 知道启动时要打开大厅地图。地图用了一份材质，材质又用到了边框。它顺着这些引用能找到边框。

海报呢？上节课刚把它从大厅里拿掉。假设活动页也只等服务器发路径，没有任何地图、标签或目录规则提到它。昨晚打包的时候，今天这条消息还没来。UE 又怎么知道该为手机处理这张图？

![地图用材质，材质用边框。只有服务器知道的海报需要另外告诉打包机。](EX03-design.svg)

## 只改一个地方，再试一次

复制一张海报到 `/Game/CookProbe/T_Poster`。让练习项目里其他资源都不引用这个副本。到 Project Settings → Packaging 的 **Additional Asset Directories to Cook** 加上 `/Game/CookProbe`，用独立目录重新完整打包。

这次 UE 在做手机资源时就知道要处理它了。先查 Cook 结果里有没有这张图。再查最后发给手机的包里有没有它。如果两处都有，才轮到检查下载、挂载和游戏收到的路径。

这个目录设置回答了「要不要做这张图」。**大图应该等玩家点活动才下载，放进哪一包？** 还得另设规则。要是把它和大厅一起发下去，上一课省下的 19.8 MB 又回来了。

<details>
<summary>在工程里做一次加目录、撤目录的对照</summary>

使用 EX01 的练习项目副本。**先隔离海报**。把它复制成 `/Game/CookProbe/T_Poster`，位于所有演示 Label 目录和常驻目录之外。以下只查这个完整包名。关掉 Cook everything，确认启动地图、默认对象和其他 Label 不引用副本。保留原活动海报，别把它误算为成功。

| 轮次 | 唯一变化 | 先写下预测 | 看见相反结果该查哪儿 |
| --- | --- | --- | --- |
| A | 只有服务器的活动表里填了副本路径 | 副本没有已知入口 | 总目录规则、默认地图、其他管理者 |
| B | 在 Packaging → Additional Asset Directories to Cook 加入 `/Game/CookProbe` | 目录给了它明确请求 | 挂载根、Never Cook、平台限制、保存失败 |
| A′ | 取消新增目录，用独立输出再打一次 | 回到基线 | 旧 Cook 残留，或者无意保存了新引用 |

三次都保留命令行、地图集合、来源、目标平台已 Cook 集合、最终清单。用 Project Launcher 的固定配置完整构建，或从日志复制同一条项目命令。传统散文件输出可以查 `Saved/Cooked/<平台>/`。启用 Zen 存储后，换用对应存储的查询、Cook 日志与注册表证据，不能仅凭磁盘上没找到 `.uasset` 判定失败。

再加一轮独立练习。关闭目录入口，改用能被 Asset Manager 扫描的 PrimaryAssetLabel 显式指向副本，设置 **Always Cook**。核对扫描类型是否为编辑器专用、规则是否真的进入 `ModifyCook` 的收集路径。这一步验证“要不要处理”。把它放进哪个 Chunk，下一课再验证。

</details>

<details>
<summary>想知道是谁把图加进 Cook 名单的？从这里打断点</summary>

在 `UnrealEditor-Cmd` 对应的 Cook 进程里调试。先选定 **包名** `/Game/CookProbe/T_Poster`，不要带对象名后缀。调试器无法安全求值时，用已有日志和局部变量筛选，避免在每次循环里转字符串。

1. 打开 `Source/Editor/UnrealEd/Private/CookOnTheFlyServer.cpp`，从 `StartCookByTheBook` 附近追 `CollectFilesToCook`。并排记下传入的 `CookMaps`、配置的 `MapsToCook`、手工目录和 `DirectoriesToAlwaysCook`。本地分支里，如果前面已经选好了地图，UE 可能不会再读取后备地图列表。先看实际命令行。
2. 仍在这次收集里，观察 `FilesInPath` 和 `Instigators`。小心名字的表示形式，传入时可能是文件名，归一化后才方便按长包名筛。跟进 `Source/Runtime/Engine/Private/AssetManager.cpp` 的 `UAssetManager::ModifyCook`，比较前后的请求集合和 `PackagesToNeverCook`。把新增请求的来源记下来。
3. 起始名单里没有 `T_Frame` 很正常。看后续依赖发现时的来源记录，沿引用回到 `M_Lobby`。用 Reference Viewer 对照边的方向与类型，别把“引用了谁”和“被谁引用”看反。一个来源只证明这条路存在，不能穷尽所有路。
4. 到 `CookByTheBookFinishedInternal` 内的 `Generator.FinalizeChunkIDs` 调用处，看目标平台的 `CookedPackageNames`。把它和忽略/开发记录、保存错误分开。该函数在 [5.8 文档](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/FAssetRegistryGenerator/FinalizeChunkIDs?application_version=5.8) 的参数与本地版本有差异，按集合的含义找，不照搬形参位置。

### 为什么“全 Cook 一次”能掩盖错误

如果所有目录都成为入口，你在本轮已经失去判断这张贴图是从地图、Label 还是目录进来的机会。全量收集可以作诊断对照。要验证真正的依赖，必须再把宽泛入口撤回，独立构建复验。

</details>

---

**Epic 资料**　[Cook 规则枚举 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/EPrimaryAssetCookRule) · [Cook 命令与选项 · 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/cooking-content-in-unreal-engine)

源码路径从 `Engine/` 算起。按本地 UE 5.7.4 分支核对，其他分支可按函数名搜索。[验证范围与复现实验](build-lab/README.md)

[← EX02](EX02-uat-to-unrealpak.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX04 →](EX04-asset-manager-chunk-ids.md)
