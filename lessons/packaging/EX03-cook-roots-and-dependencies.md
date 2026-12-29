# Pak 分包实战 03 · 编辑器里能看到海报，为什么 Cook 没带走它？

[← EX02](EX02-uat-to-unrealpak.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX04 →](EX04-asset-manager-chunk-ids.md)

**沿请求来源与依赖，区分漏 Cook 和漏交付**　｜　约 75 分钟，构建等待另计

## 01　试着把整个 Content 文件夹寄给玩家

在 EX01 的大厅里，`M_Lobby` 采样 `T_Frame`。活动海报 `T_Poster` 只等服务器通知才展示。打包机上，三者都可以双击打开。你要是把整个项目目录寄出去，昨天废弃的七版海报也会跟着走。

改一下设计。让策划给一张“从哪里出发”的名单。先写启动地图 `L_Start`。打开它，发现平面要用大厅材质。打开材质，又发现要用边框。走到没有新东西为止。你刚刚手工做了一次**从入口沿依赖收集候选包**。

![大厅引用边框，服务器下发的字符串没有在本例中形成指向海报的资产边。](EX03-design.svg)

现在把服务器上明天才会下发的字符串 `/Game/PakLab/Event/T_Poster.T_Poster` 放到纸旁。刚才哪一步能看见它？如果这个字符串从未序列化到项目里，又没有目录或资产规则把海报列为入口，构建机无法靠这条未来消息找到海报。

这也解释了一件常见的怪事。美术打开全量测试地图后打包，海报“自己好了”。先查那张地图有没有进入此次 Cook 输入，以及它是否引入了海报。单凭编辑器里刚打开过什么，推不出正式构建的结果。

## 02　先把容易混淆的三件事分开

| 证据 | 能回答的事 | 下一步还缺什么 |
| --- | --- | --- |
| 编辑器 Asset Registry 找到它 | 项目知道这份资源 | 本轮请求及目标平台保存 |
| 已进入 Cook 请求 | 有一个理由让 Cooker 处理它 | 有无过滤、错误、仅开发记录或保存失败 |
| 目标平台成功产出 | 有可供后续使用的数据 | 分组、部署和本次进程加载 |

Cook 还要把编辑器数据转成目标运行时能用的形式。Windows 成功不能替 Android ASTC 证明这一点。编辑器里的软对象属性能留下可追踪的软引用，是否收集与设置和处理路径有关。普通运行时拼接字符串、序列化软引用、材质对纹理的硬依赖，三者不要混在一次实验里。

先在 `build-lab` 目录运行 `python lab.py cook`。这是一个只沿已经声明的边遍历的小模型。它带着一张“来路表”走图，连环引用也会停。把海报加入入口后看它的第一条来路，想一想如果同时存在两条来路，删掉一条会怎样。

## 03　去源码找“谁把我加进来的”

在 `UnrealEditor-Cmd` 对应的 Cook 进程里调试。先选定 **包名** `/Game/PakLab/Event/T_Poster`，不要带对象名后缀。调试器无法安全求值时，用已有日志和局部变量筛选，避免在每次循环里转字符串。

1. 打开 `Source/Editor/UnrealEd/Private/CookOnTheFlyServer.cpp`，从 `StartCookByTheBook` 附近追 `CollectFilesToCook`。并排记下传入的 `CookMaps`、配置的 `MapsToCook`、手工目录和 `DirectoriesToAlwaysCook`。本地分支里，前面已经选到地图时，配置的后备地图列表可以不会被使用。先看实际命令行。
2. 仍在这次收集里，观察 `FilesInPath` 和 `Instigators`。小心名字的表示形式，传入时可能是文件名，归一化后才方便按长包名筛。跟进 `Source/Runtime/Engine/Private/AssetManager.cpp` 的 `UAssetManager::ModifyCook`，比较前后的请求集合和 `PackagesToNeverCook`。把新增请求的来源记下来。
3. 起始名单里没有 `T_Frame` 很正常。看后续依赖发现时的来源记录，沿引用回到 `M_Lobby`。用 Reference Viewer 对照边的方向与类型，别把“引用了谁”和“被谁引用”看反。一个来源只证明这条路存在，不能穷尽所有路。
4. 到 `CookByTheBookFinishedInternal` 内的 `Generator.FinalizeChunkIDs` 调用处，看目标平台的 `CookedPackageNames`。把它和忽略/开发记录、保存错误分开。该函数在 [5.8 文档](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/FAssetRegistryGenerator/FinalizeChunkIDs?application_version=5.8) 的参数与本地版本有差异，按集合的含义找，不照搬形参位置。

### 为什么“全 Cook 一次”能掩盖错误

如果所有目录都成为入口，你在本轮已经失去判断这张贴图是从地图、Label 还是目录进来的机会。全量收集可以作诊断对照。要验证真正的依赖，必须再把宽泛入口撤回，独立构建复验。

## 04　一张海报，三个构建

使用 EX01 的练习项目副本。**先隔离海报**。把它复制成 `/Game/CookProbe/T_Poster`，位于所有演示 Label 目录和常驻目录之外。以下只查这个完整包名。关掉 Cook everything，确认启动地图、默认对象和其他 Label 不引用副本。保留原活动海报，别把它误算为成功。

| 轮次 | 唯一变化 | 先写下预测 | 看见相反结果该查哪儿 |
| --- | --- | --- | --- |
| A | 只在测试服务器文本里记副本路径 | 副本没有已知入口 | 总目录规则、默认地图、其他管理者 |
| B | 在 Packaging → Additional Asset Directories to Cook 加入 `/Game/CookProbe` | 目录给了它明确请求 | 挂载根、Never Cook、平台限制、保存失败 |
| A′ | 取消新增目录，用独立输出再打一次 | 回到基线 | 旧 Cook 残留，或者无意保存了新引用 |

三次都保留命令行、地图集合、来源、目标平台已 Cook 集合、最终清单。用 Project Launcher 的固定配置完整构建，或从日志复制同一条项目命令。传统散文件输出可以查 `Saved/Cooked/<平台>/`。启用 Zen 存储后，换用对应存储的查询、Cook 日志与注册表证据，不能仅凭磁盘上没找到 `.uasset` 判定失败。

再加一轮独立练习。关闭目录入口，改用能被 Asset Manager 扫描的 PrimaryAssetLabel 显式指向副本，设置 **Always Cook**。核对扫描类型是否为编辑器专用、规则是否真的进入 `ModifyCook` 的收集路径。这一步验证“要不要处理”。把它放进哪个 Chunk，下一课再验证。

## 05　留一个会让人误判的反例

海报进了 Cook，离线启动依旧看不到它。你想把 `AlwaysCook` 改得更强。停一下，先要 **这次设备上已安装集合**。一个完全合格的活动资源可以已经为 Android 生成，却只随玩家尚未下载的活动包交付。

复盘时把一句“包里没有”改写成第一次缺证据的那一步。能说清哪个集合里没有哪个完整包名，下一位同事才知道该打开 Cooker、AutomationTool 还是客户端。

---

**Epic 资料**　[Cook 规则枚举 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/EPrimaryAssetCookRule) · [Cook 命令与选项 · 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/cooking-content-in-unreal-engine)

源码相对 `Engine/`，实现细节取自本地 UE 5.7.4 分支静态阅读。链接标注查阅时的文档版本。[验证范围与复现实验](build-lab/README.md)

[← EX02](EX02-uat-to-unrealpak.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX04 →](EX04-asset-manager-chunk-ids.md)
