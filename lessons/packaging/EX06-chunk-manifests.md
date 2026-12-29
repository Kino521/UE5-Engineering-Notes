# Pak 分包实战 06 · 明明只分了一组，为什么磁盘上有两个 Pak？

[← EX05](EX05-primary-asset-label-rules.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX07 →](EX07-delivery-layout.md)

**从 ChunkManifest 到响应文件，检查去重、拆卷和规则覆盖**　｜　约 85 分钟，构建等待另计

## 01　同事发来两张截图

一张来自 Asset Audit，海报的 Chunk 是 1001。另一张来自归档目录，两个文件名都带 1001，其中一个还带 `_s1`。同事怀疑重复打包，想把第二个文件删掉。

请先做件便宜的事。在纸上写下三张已 Cook 的卡片，大小依次为 6、4、7 MiB，交付组都是 1001。运输上限设为 10 MiB，按这个顺序放。第一卷放得下两张，第二卷只放第三张。现在有两卷，**哪一张重复了？**

![同一组清单可以拆成多个物理文件，跨组重复要按完整目标路径核查。](EX06-design.svg)

只有查明同一个内容条目实际出现在哪些卷里，才能回答这个问题。一个组可以拆成多卷，同一条目也可能分配给多个组。这两件事可以同时发生。

## 02　从细到粗收集四份证据

| 纸上记号 | 真正交给下游的东西 | 去哪里找 |
| --- | --- | --- |
| R，规则结果 | Package 的候选编号 | EX04 返回数组，Asset Audit 作辅助 |
| M，Cook 清单 | 分组列表及每组对应的条目 | 本轮 Metadata 下的 `ChunkManifest/pakchunklist.txt` 及它引用的文件 |
| S，暂存与写包输入 | 可供某个容器使用的源文件与目标名 | UAT 日志里的 `PakList_*.txt`、命令文件或 IoStore 对应输入 |
| P，成品 | 各物理容器实际包含的数据 | 传统包用 `-List`，IoStore 走 [EX10](EX10-iostore-patch.md) |

先把这四格写在纸上。R 是包名，M 可能是无扩展名的 Cook 路径，S 有源、目标两列，P 可能只显示相对名。**同一行要先统一身份，不能拿四份原始文本直接做差集。** 例如 `Shared/T_Frame` 的导出文件和主体文件是配套数据。两个不同目录下的同名贴图也应分别计数。

## 03　为什么引擎还要再整理一遍

### 第一次整理发生在 Cooker

打开 `Source/Editor/UnrealEd/Private/Commandlets/AssetRegistryGenerator.cpp`。从 `FinalizeChunkIDs` 进入 `FixupPackageDependenciesForChunks`，观察 `ChunkManifests`、`FinalChunkManifests` 和 `UnassignedPackageSet`（本地变量拼写按源码搜索）。已经 Cook 却尚无分配的包有进入 0 组的回退路径。这不能让根本没 Cook 的包重生。

假如玩家安装 1001 前**必有** 0，且两个组都有边框，把子组里的副本拿掉仍满足使用要求。看 `SubtractParentChunkPackagesFromChildChunks` 的父级累计集合，并和 EX04 的 `RemoveRedundantChunks` 对照。一个处理包的候选 ID，另一个在清单上处理父子重复。两个可独立安装的兄弟组之间，不能按这个理由随手删一份。还要核对实际的依赖图和跳过解析的配置。

从 `SaveManifests` 进入 `GenerateStreamingInstallManifest`。找 `PakChunkMaxChunkSize`、`SubChunkIndex`、`CurrentPakSize`。这份实现使用可取得的包数据大小估算，依序尝试放入，超出就留到下一卷。一个条目大到空卷也放不下时有错误分支。**不能指望设置上限就自动把一张巨型贴图切开。** 压缩、索引、对齐和估算缺失还会让成品字节与预算不同。

### 用一对父子组验证，不靠文件名猜

以下仅用于本地 5.7.4 结构的隔离练习，放在测试项目 `Config/DefaultEngine.ini`。开始前确认没有重复父级定义，且发行流程确实保证先装 1003。其他版本先查类所在模块、配置域与加载后的 `DependencyArray`，特别是 5.8 的类路径差异。

~~~ini
[/Script/UnrealEd.ChunkDependencyInfo]
+DependencyArray=(ChunkID=1001,ParentChunkID=1003)
~~~

先让同一测试资产进入 1001、1003 的候选集合。A 轮两个组独立，B 轮只增加上述关系。全新启动 Cooker，核对 1001 的祖先、EX04 的去冗余前后、最终两份 M 和 P。若 1003 没有被分配这张图，单加这条配置不能帮你搬过去。若 B 轮确实只在父组交付，下一步就要验证客户端是否真的先取得父组。

### 第二次整理发生在 AutomationTool

切到 `Source/Programs/AutomationTool/Scripts/CopyBuildToStagingDirectory.Automation.cs`。在 `CreatePaksUsingChunkManifests` 看一次 `StagingFile` 的处理。

1. `GetChunkManifestPath` 从本轮部署上下文定位元数据。读 `pakchunklist.txt`，再读各子清单。启用不同存储后，读者可能从包存储取文件。优先沿本轮日志定位。
2. 搜索 `FileNameToChunks` 和 `StripPackageExtension`。看原路径、去扩展名路径与斜杠变体匹配了哪些分组。记下 `PakList`。
3. 在 `ApplyPakFileRules` 前后各停一次。查当前平台生效的 Pak 规则、排除和覆盖，尤其是 `DefaultPakFileRules.ini`。未命中的普通暂存文件还可能进入默认组，按需文件等分支另看。
4. 在 `ResponseFile.TryAdd` 和 `bForceOneChunkPerFile` 处观察。设置说明写明单组模式预期采用请求中的低编号。此处实际动作是加入后停止继续枚举，要核对当次候选的产生和遍历顺序。它无法替你决定两个活动能否独立安装。

## 04　让证据告诉你该改哪里

在 `build-lab` 运行 `python lab.py volumes`。把第三张卡片从 7 改成 11，先预测会出现第三卷还是失败。再试一次让单张恰好等于上限。

引擎对照用 EX04 的隔离印章。固定传统 Pak、开启 Generate Chunks，确认没有 Generate No Chunks 覆盖。保存整个 A 批次，再一次只改一个条件。

| 实验 | 改动 | 期待捕捉的第一个差异 |
| --- | --- | --- |
| A → B | Max Chunk Size 从不限制改到可容纳每个单包、却容不下全组的字节数 | M 是否多出子清单，R 是否不变 |
| A → C | 恢复原上限，仅让第二个独立标签显式选中印章 | R 是否新增第二个候选 |
| C → D | 确认 C 仍有两份后，仅开启 Force One Chunk Per File | S 与 P 里剩哪组，单独安装另一组会不会缺图 |

若目标中另有更大的单包，会提前触发构建错误。使用小型专用练习项目，先量完整基线。查看归档时用[第 131 课工具](131-tool/pak_audit.py)或逐包 `-List`，按完整挂载路径归并。同路径同内容算候选冗余，同路径不同内容先查版本覆盖，删除记录不能算一个可用副本。

## 05　收回那封“请删第二卷”的邮件

把回复改成一张可检验的表。每行记录组号、卷名、完整目标名、内容是否相同、从哪些安装组合能读到。若第二卷只装了第三张卡片，删掉它会让用户少拿一张图。若真有重复，两组是否必须能独立下载，才决定我们下一步怎么做。

---

**Epic 资料**　[清单生成器 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/FAssetRegistryGenerator?application_version=5.8) · [父子 Chunk 与去重 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/UChunkDependencyInfo?lang=en-US) · [打包设置 · 5.9](https://dev.epicgames.com/documentation/unreal-engine/project-section-of-the-unreal-engine-project-settings?lang=en-US)

源码相对 `Engine/`，实现细节取自本地 UE 5.7.4 分支静态阅读。链接标注查阅时的文档版本。[验证范围与复现实验](build-lab/README.md)

[← EX05](EX05-primary-asset-label-rules.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX07 →](EX07-delivery-layout.md)
