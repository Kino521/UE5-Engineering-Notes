# 第 103 课 · 验证全绿，怎么证明它真的扫到了四份资产？

[目录](../README.md) · [上一课](102-asset-data-validation.md) · [离线实验](../../demos/advanced/103-editor-python-inventory.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 102 课修正了两份非法资产。构建报告随后变绿，但它只打印了“错误数 0”。如果有人把目录改了一个字母，或者刚好少同步一个插件，错误数也可能是 0。先给这份报告补一张名单。

![相同数量不保证相同集合](../../assets/advanced/103-editor-python-inventory.svg)

## 一、比数量更有用的是集合 · 10 分钟

预期 A、B、C、D，实际 A、B、D、E。总数都是四，C 却从检查范围消失了。先用两次集合差得到 missing 和 extra。若 C 是有计划地改名为 E，再看版本控制记录决定是否更新基线。

这节课只查 /Game/BagLab/Items 下已保存的资产。为了审计范围，连非物品类型和重定向器也先列出。不要把注册表候选名单等同于验证器实际运行名单，后者还要在第 102 课的验证入口记录。

## 二、跑一份只读清单 · 20 分钟

下载 [bag_inventory.py](../../demos/advanced/bag_inventory.py)。启用 Python Editor Script Plugin 和 Editor Scripting Utilities，确保包含物品类的模块可加载。先在完整启动的编辑器里运行脚本，再用同一个工程和已保存的资产在命令行执行。示例使用 Windows。

~~~bat
UnrealEditor-Cmd.exe "D:\Lab\BagGame.uproject" -run=pythonscript -script="D:\Lab\bag_inventory.py" -unattended
~~~

脚本调用的核心接口如下。参数是虚拟包目录，不是磁盘上的 Content 文件夹，也不是带对象名的完整引用。

~~~python
registry = unreal.AssetRegistryHelpers.get_asset_registry()
registry.wait_for_completion()
assets = registry.get_assets_by_path(
    "/Game/BagLab/Items", recursive=True, include_only_on_disk_assets=True)
~~~

脚本把 package_name 和 asset_name 成对排序后逐行输出 BAG103_ITEM，末尾输出 BAG103_END 和数量。这样不依赖扫描顺序，也不需要为列名字加载每个对象。对本课固定测试目录，None、空结果和重复键都视为异常。通用工具若允许空目录，应改为显式配置该策略。

## 三、沿 Python 包装层进入注册表 · 15 分钟

在 Runtime/AssetRegistry 下按符号搜 IAssetRegistry::GetAssetsByPath、WaitForCompletion，观察递归标记和仅磁盘资产标记。把一个测试资产移到子目录，先关闭递归再打开。再创建一个未保存的临时资产，比较编辑器内存视图和磁盘视图。

Epic 的 Python API 对 wait_for_completion 有启动时序说明。若早于 OnPostEngineInit 且相关插件类尚未加载，等待返回也可能没有收全目标。遇到编辑器和命令行不一致，比较模块加载时点、挂载根及注册表状态，别直接用固定 sleep 掩盖。

~~~mermaid
flowchart TD
 A[读取预期名单] --> B[比较注册表候选]
 B --> C{有缺失或意外项吗}
 C -->|有| D[检查目录和同步版本]
 C -->|无| E[比较验证器实际处理名单]
 E --> F{每项都有结论吗}
 F -->|否| G[检查类型过滤或中途退出]
 F -->|是| H[汇总验证结果]
~~~

## 四、用两种故障验收 · 20 分钟

打开[交互实验](../../demos/advanced/103-editor-python-inventory.html)，先用四份完整名单，再让 C 被 E 替换。最后让程序在输出结束标记前中断。即便已经打印四行，缺少结束标记也不能直接当成一次完整运行。

实操保留原始输出，提取两个前缀，检查末尾数量与记录数一致，再同预期集合比较。将一个测试资产移到扫描范围外时留意旧目录可能产生重定向器，必要时加入资产类型列做第二轮分析。脚本只报告注册表条目，不执行内容校验。

离线检查使用模拟注册表覆盖排序、空集合、无结果和重复项，尚未验证具体项目的编辑器启动时序。下一课把跨资产检查做成有明确退出码的 C++ Commandlet。

## 资料与验证范围

[编辑器 Python](https://dev.epicgames.com/documentation/unreal-engine/scripting-the-unreal-editor-using-python) · [Python 注册表 API](https://dev.epicgames.com/documentation/unreal-engine/python-api/class/AssetRegistry?application_version=5.8) · [资产注册表](https://dev.epicgames.com/documentation/unreal-engine/asset-registry-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 两份物品都合法，为什么组合起来就出错？](104-audit-commandlet.md) · [返回目录](../README.md)
