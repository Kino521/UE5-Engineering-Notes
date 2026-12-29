# Pak · 从打开一个文件到发布一次更新

[第 125 课 · 从零发明 Pak](125-platform-file.md)　｜　[完整路线与十课主线](PAK_SERIES.md)　｜　[构建实验台](build-lab/README.md)

手机上明明更新到了 1.2，为什么版本号显示 1？先在第 125–134 课弄清读取、覆盖和生命周期，再从写包的方向追一遍。EX08 有一份实际生成的补丁，恰好能解释这个现象。

| 现在想做什么 | 从这里开始 |
| --- | --- |
| 读懂 Pak 索引、挂载和同名覆盖 | [125 · 第一版容器](125-platform-file.md) → [128 · 两个 Version.txt](128-mount-point-path-pak-order.md) |
| 区分读文件和加载资产 | [132 · Pak 与 IoStore](132-pak-iostore-zen-loader.md) |
| 了解恢复版本和资源退役 | [133 · 回退](133-android-patch-rollback.md) → [134 · 卸载](134-pak-unmount-lifecycle.md) |
| 追踪打包和分组 | [EX01 · 一张共享边框](EX01-shared-asset-chunk-rules.md) → [EX02 · 从 UAT 到 UnrealPak](EX02-uat-to-unrealpak.md) |
| 马上动手 | [复现一个字节的补丁](build-lab/README.md) · [填写发布验收表](build-lab/RECORD.md) |

## 构建、分包和补丁生成

![同一份基线分别生成 1.1 和 1.2 补丁](EX08-design.svg)

| 图文课 | 在实验里要观察什么 |
| --- | --- |
| [EX02 · 按下打包，谁把这 9 个字节写进了 Pak？](EX02-uat-to-unrealpak.md) | 从 UAT 找到源文件、目标路径和 UnrealPak 响应文件 |
| [EX03 · 编辑器里能看到海报，为什么 Cook 没带走它？](EX03-cook-roots-and-dependencies.md) | 沿请求来源与依赖，区分漏 Cook 和漏交付 |
| [EX04 · 同一张贴图，谁给它写上了两个 Chunk ID？](EX04-asset-manager-chunk-ids.md) | 从 PackageName 追到管理者、已有归属和候选 Chunk |
| [EX05 · 把 Priority 调到 100，为什么还会重复？](EX05-primary-asset-label-rules.md) | 拆开目录选择、依赖递归、Priority 与 CookRule 冲突 |
| [EX06 · 明明只分了一组，为什么磁盘上有两个 Pak？](EX06-chunk-manifests.md) | 从 ChunkManifest 到响应文件，检查去重、拆卷和规则覆盖 |
| [EX07 · 首包要再小 8 MiB，代价由谁来付？](EX07-delivery-layout.md) | 根据离线首屏和玩家路径选择公共包、地图包与活动包 |
| [EX08 · 只改了一个字节，补丁怎么有 484 字节？](EX08-generate-patch.md) | 保存 Release，生成差异包，解释删除记录和同基线更新 |
| [EX09 · 下载进度已经 100%，为什么活动按钮还不能点？](EX09-chunkdownloader.md) | 制作下载清单，区分缓存、挂载、加载与业务确认 |
| [EX10 · Pak 清单里没有海报，补丁究竟改了什么？](EX10-iostore-patch.md) | 对照传统 Pak 与 IoStore 的构建输入、数据寻址和差异 |
| [EX11 · 把补丁发到手机上，怎样证明能升级也能回退？](EX11-android-release-lab.md) | 串起离线首启、跨版本更新、故障恢复和发布验收 |

[课程总目录](../README.md) · [进度与验证范围](../../PROGRESS.md)
