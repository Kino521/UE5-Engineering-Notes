# 雪山集市 · 从一张海报到四个 Pak

[EX02 · 首次安装](../EX02-uat-to-unrealpak.md) · [EX08 · 返场补丁](../EX08-generate-patch.md) · [项目记录表](RECORD.md)

![最初的夜景和雪花，开幕的日出和礼盒，返场的夜景和礼盒](../fair-poster.svg)

## 手边没有 UE，先试玩

[下载互动练习](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/poster-lab.html)，用浏览器打开。点「活动返场」，切换新老玩家。两人都有礼盒，但老玩家可能拿到上周的金色海报。这里的下载、挂载、奖励和首包大小都是模拟的。

## 有 UnrealPak，亲手做一份返场补丁

保留整个 `build-lab` 目录，特别是里面的 `art` 文件夹里的[夜景图](art/night.svg)等素材。下面的命令在这个目录里执行，使用 Python 3.9 以上的标准库。把路径换成本机的 UnrealPak。

~~~powershell
python real_pak.py "D:\UE\Engine\Binaries\Win64\UnrealPak.exe"
~~~

[real_pak.py](real_pak.py) 每次会建一个新的 `PakLab-…` 目录。可加 `--out` 指定已有的父目录。这里用普通 SVG 图片，无需项目和服务器。原图以 LF 换行写入实验目录，始终用相同的包内名字。后三个补丁分别与原包比较。

| 这次要做什么 | 生成的文件 | 能从中解出什么 | 另有删除记录 | 实测字节 |
| --- | --- | --- | --- | ---: |
| 先发原包 | `base.pak` | 夜景、边框、雪花 | 无 | 13,545 |
| 做个对照，只换日出 | `poster_P.pak` | 日出 | 无 | 12,839 |
| 正式开幕 | `fair_P.pak` | 日出、礼盒 | 雪花 | 13,290 |
| 周末返场 | `encore_P.pak` | 礼盒 | 雪花 | **828** |

这是在 Windows 上使用本地 UE 5.7.4 的 UnrealPak 和 Python 3.10.11 得到的记录。未要求压缩、加密或签名。脚本检查了工具退出码、两份清单、解出文件的名字和每个文件的字节。文件大小只记录这一次的数值。

打开输出目录，按下面的顺序查一遍。

1. `encore_P.rsp` 里有 `Poster.svg`。它写的是希望游戏最后能用的文件。
2. `encore_P-list.stdout.txt` 中没有海报。翻 `encore_P-build.stdout.txt`，搜索 `Poster.svg`，能找到与原包相同、略过写入的提示。
3. 对照 `encore_P-list.stdout.txt` 和 `encore_P-live.stdout.txt`。后者加了 `-ExcludeDeleted`，不再显示雪花。礼盒在两份清单里都能看见。
4. 去 `encore_P-extracted` 找礼盒。夜景图在 `base-extracted`，日出图在 `fair_P-extracted`。两张图都叫 `Poster.svg`。

[EX08](../EX08-generate-patch.md) 里还有单独重做返场补丁的命令。这里实测重做仍为 828 字节。[EX09](../EX09-chunkdownloader.md) 的 PowerShell 示例已用开幕包生成五列下载清单。没有向服务器上传测试文件。

## 想改规则，在小模型里先算一次

~~~powershell
python lab.py patch
python lab.py
python -m unittest -v
~~~

[lab.py](lab.py) 不带参数时执行八个例子。它从同目录的 `real_pak.py` 读取图片定义，不启动打包工具。运行 [test_lab.py](test_lab.py) 中的测试可检查原始条件下的预期结果。

| 参数 | 可以试什么 | 看哪里 |
| --- | --- | --- |
| `cook` | 单独把海报加入起始名单 | 哪些资源从大厅地图就能找到 |
| `chunks` | 给印章加上大厅的 0 号 | 两个子组的编号是否还保留 |
| `volumes` | 把雪景从 7 改成 11 | 单件超过预算时会发生什么 |
| `layout` | 让 1003 又依赖 1001 | 两边互相等待时，计划应当报错 |
| `patch` | 让开幕补丁继续参与查找 | 返场时夜景为什么变成了日出 |
| `manifest` | 填错组号或把 Tab 换成空格 | 是找不到活动，还是读不懂清单 |
| `io` | 保留数据块 ID，替换内容 | 哪些块发生了变化 |
| `release` | 试用返场时中断 | 下次是否恢复开幕组合 |

模型里，组的祖先关系来自输入，拆卷不计压缩。`overlay` 按传入顺序覆盖同名条目，省略挂载根、同优先级冲突和跨组移动。`check_manifest` 只认课堂里的 Windows 五列样本。`Record` 模拟整条记录替换，正式项目还要为每次试用分配独立编号，处理旧回调、持久化与恢复失败。

## 最后回到练习项目

**实验环境**　先用可独立打包的新工程和 Windows Development。项目名示例为 PakLab。所有改动使用工程副本，每轮使用独立归档。传统路径先启用 Use Pak File，关闭 Use Io Store，选择兼容的散文件 Cook 输出。若分支启用了 Zen Store，检查 `bUseZenStore` 的实际生效值与 UAT 日志，改用该分支支持的传统输出配置并做全新 Cook。不要拿旧的 Zen 清单继续暂存。目标要求 IoStore 时保留平台要求，改走 EX10 对照。

| 阶段 | 固定条件 | 留下什么供下一课使用 |
| --- | --- | --- |
| EX02–03 | 固定地图，改一次海报的 Cook 入口 | 海报路径、本轮命令、CookedPackages、来源 |
| EX04–06 | 开 Generate Chunks，检查强制关闭设置、目标平台和标签扫描 | 管理者、分配前后、每组清单、UAT 响应文件与物理卷 |
| EX07–08 | 保留可重建的原包，开幕与返场分别跟它比 | 两份差异、完整目标和空改动对照 |
| EX09–10 | 下载清单与容器清单分开，平台与存储模式匹配 | 文件身份、版本、映射、I/O 数据与挂载结果 |
| EX11 | Android 独立基线，测试设备、包标识、文化和纹理目标固定 | [逐批次验收表](RECORD.md) |

**源码口径**　本文系列对照 Epic 5.8 公开 API 与本地 5.7.4 分支中的 AutomationTool、Cooker、AssetManager、PakFileUtilities、ChunkDownloader 及 IoStoreUtilities。文中实现分支、文件名与变量来自静态阅读，不代表每个版本都有同样行为。部分流程采用 Epic 5.9 文档补充，按查阅时的版本标记。可变链接打开后请核对页面版本。图均为自绘机制示意。

**已验证的范围**　浏览器端用桌面和窄屏布局走通了首包、断网、错号、挂载、领奖和返场操作。执行了八个模型、22 项单元测试、四个传统 Pak 的构建和解包对照。未执行完整 UE 项目的 UAT/Cook、编辑器标签组合、C++ 编译、插件联网、IoStore 实包和 Android 真机测试。原图是普通文件，实测字节数不能用来预测手机贴图的大小。

[回到第一节](../EX02-uat-to-unrealpak.md) · [去做 Android 验收](../EX11-android-release-lab.md)
