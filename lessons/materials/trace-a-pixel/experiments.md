# UE5 材质第一课 · 实验包

[返回第一课](README.md) · [下载完整实验包](pixel-lab.zip?raw=true)

直接看 [第一课](README.md)。保持子目录和讲义在一起，所有图片可以离线看。要验证结论，可以选以下任意一项。

## 一分钟，读三个像素

打开 [测量结果](pixels/results.txt)。先看最上面的 A、B 两行，再看 base- 这一组。A 和 B 的基础颜色、粗糙度两个视图分别逐像素相同。成片里的 RGB 已包含显示变换，少量变化也可能来自采样噪声。

| 代码 | PNG 主文件名 | 长灯 | 粗糙度 | 额外图案 |
| --- | --- | --- | --- | --- |
| A | badge-on | 开 | 0.10 | 无 |
| B | badge-off | 关 | 0.10 | 无 |
| C | matte-on | 开 | 0.70 | 无 |
| D | fake-off | 关 | 0.10 | 画入白斑 |

这四组都保留 07。文件名前加 `base-` 就是单独输出的车漆底色，加 `rough-` 就是原始粗糙度转成灰度。P 取在车头 (345, 320)，Q 取在号码白底 (724, 356)，R 取在数字 0 的笔画 (706, 382)。坐标从左上零点开始。Q 在 512 × 512 贴图中落在 (270, 84)，R 在 (154, 169)。P 不在贴图覆盖范围内。

在本文件所在目录运行 [measure.py](pixels/measure.py) 可重新取数并逐像素核对。需要 Python 3 和 Pillow。后一条命令只读取图片。

```shell
python -m pip install Pillow
python pixels/measure.py
```

## 五分钟，顺着着色器往回读

打开 [Badge.hlsl](shaders/Badge.hlsl)，关注 MODE。然后在四份 SPIR-V 汇编里分别搜索 `OpImageSample`。

| MODE | 处理 | 本次指令条数 | 完整输出 |
| --- | --- | --- | --- |
| 0 | 静态关闭 | 0 | [static_off.spvasm](shaders/static_off.spvasm) |
| 1 | 运行时参数 | 1 | [runtime.spvasm](shaders/runtime.spvasm) |
| 2 | 字面值零 | 0 | [literal_zero.spvasm](shaders/literal_zero.spvasm) |
| 3 | 始终显示 | 1 | [always_on.spvasm](shaders/always_on.spvasm) |

本次编译由 Linux 上的 libshaderc.so.1 执行，输入 HLSL 片元程序，优化级别为 performance，生成 SPIR-V 1.0。这里检查的是编译后程序的结构。没有把动态参数传进显卡执行，也没有测 GPU 时间。

已有兼容的 [Shaderc](https://github.com/google/shaderc) 动态库时，复制一份 shaders 目录再运行 [inspect_shader.py](shaders/inspect_shader.py)。脚本会在副本中重新生成四个同名文件。也可以把库文件绝对路径作为脚本的第一个参数。换编译器后可能会得到不同的优化结果和中间编号。

```shell
python shaders/inspect_shader.py
```

## 选做，重新渲染同一辆车

用 Blender 4.3.2 的后台新进程运行 [scene.py](pixels/scene.py)。它会从空场景重新建车、灯和机位，只在新建的 pixels/new_renders 子目录中输出一张图。使用 `--factory-startup` 可避免载入个人场景。脚本拒绝覆盖同名渲染，重复运行前可移动已生成的文件。

```shell
blender --background --factory-startup --python-exit-code 1 --python pixels/scene.py -- base-badge-on
blender --background --factory-startup --python-exit-code 1 --python pixels/scene.py -- badge-on
```

最后的参数是上表中的文件名去掉 .png，可以加 `base-` 或 `rough-` 前缀。场景用 [T_07.png](images/T_07.png) 叠号码，用 [T_WhiteMark.png](images/T_WhiteMark.png) 模拟错误做法。终端还会打印 P、Q、R 在模型上对应的位置。成片用 Cycles、种子 42、最多 116 个采样并经过 AgX，诊断图把属性接到发光输出，使用 8 个采样，基础颜色用 Standard，粗糙度用 Raw。诊断图只用于隔离属性，和 UE 的 GBuffer 存储格式不同。跨版本或设备重新渲染时，允许少量数值差异。

## 放回 UE 验证

第 11 节给出接线与观察位置。请先固定机位和曝光，再逐项改变灯光和实例参数。本课没有随附 UE 工程，UE 部分按公开文档编写，未在 UE 中运行。
