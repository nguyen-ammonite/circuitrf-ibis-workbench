# IBIS Workbench 中文指南

[英文指南](index.md) · [四组样例](examples.md) · [MCP 与命令行](automation.md) · [出处及许可](sources.md)

IBIS Workbench 是面向 [circuitRF](https://potatobeanradio.github.io/circuitRF/) 的独立插件。0.1.1 新增封装参数表。菜单和面板已统一使用 **IBIS Workbench**，自动化命令沿用原插件标识。

## 安装与启动

需要 circuitRF 1.11.8 或更高版本、插件 API 5 和 Python 3.11 或更高版本。插件只使用 Python 标准库。

1. 打开 **Settings → Plugins**，粘贴 `https://github.com/nguyen-ammonite/circuitrf-ibis-workbench`，选择 **Install**，再选 `v0.1.1`。也可以把[安装包](https://github.com/nguyen-ammonite/circuitrf-ibis-workbench/releases/download/v0.1.1/circuitrf-ibis-workbench-0.1.1.zip)解压到空目录，用 **Install from Folder…** 选择包含 `plugin.json` 的文件夹。
2. 打开 **Tools → Plugins → IBIS Workbench**。核对标识 `nguyen-ammonite.ibis-viewer`、版本、来源和启动命令。插件以当前用户权限运行，确认可信后再允许。
3. 如果宿主找到了较旧的 Python，可以在已激活相应环境的终端里启动 circuitRF，无需修改系统默认解释器。

## 核对封装 RLC

选择 **Drive strength**，打开 **Package RLC**，无需先选模型。A1 的两个驱动选项共用同一组物理引脚参数。[原始文件第 12 至 17 行](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/board.ibs#L12-L17)按 C、R、L 排列，R 写着 `NA`。因此电阻取第 13 行的封装默认值 0.002 Ω，电感 2 nH 和电容 5 pF 取第 17 行的引脚值。

搜索和翻页会同时更新表格。差分对两脚分别列出。`0` 是明确声明的数值，`--` 表示缺失。引脚值不继承封装的最大、最小值。遇到格式错误、详细封装模型或不支持的互连模型时，请看 **Source** 栏的说明。**Line** 从 1 开始计数。这里只核对简单集总参数，不能由此判断电路可以仿真。

## 用接收端样例看懂一组差分引脚

保持 **IBIS file** 为空，选择 **Differential Rx**。在 **Signal / model** 选择包含 `1p+/1n-` 的一行，再选一个 **AMI platform**。点击 **Read parameter text**，打开 **Parameters**。

![接收端差分引脚、所选平台与 dfe_mode 三个选项的示意图](images/viewer.svg)

[原始引脚表](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ibs#L37-L51)的信号名是 `Tx_1_P` 和 `Tx_1_N`，两脚的模型类型却都是 `Input`，方向为 `Rx`。判断方向应查模型声明，单看名称容易出错。

[参数 dfe_mode](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ami#L57-L63) 是整数输入，默认 `0` 表示关闭，`1` 为手动，`2` 为自适应。图中节选了三行，实际有 17 个模型参数和 3 个保留参数。两份 AMI 样例都声明 5.1，因此看到 `Text only / AMI_VERSION` 符合预期。

| 样例 | 建议核对的内容 | 上游原件 |
| --- | --- | --- |
| Differential Rx | 三对引脚，20 行 AMI 参数 | [IBS](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ibs) · [AMI](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ami) |
| Differential Tx | 三对引脚，7 行 AMI 参数 | [IBS](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ibs) · [AMI](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ami) |
| Drive strength | 同一 A1 引脚的 TxFast 和 TxSlow | [board.ibs](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/board.ibs) |
| Single I/O | A 脚的 Linear 双向缓冲器 | [linear.ibs](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/linear.ibs) |

## 使用自己的文件

选择本机 `.ibs` 文件，通过 **Find signal** 按器件、引脚、信号、选择器或模型名筛选。每页最多 120 项。先核对正负脚、模型方向及 **Issues**，再选择平台。手动选择同目录、文件名与声明完全一致的 `.ami`，点击 **Read parameter text**。文件名相符不足以证明模型适合该方向。

两类输入均为本地 ASCII 文本，单个文件上限 1 MiB。不支持网络共享、符号链接、硬链接和 Windows 重解析点。文件改变后如表格被清空，请核对文件，清空 **Parameter text**，点 **Refresh** 后重新选择。

## 自动化范围

在宿主里允许插件后，circuitRF 的 [MCP 服务](https://potatobeanradio.github.io/circuitRF/reference/mcp-server.html)可列出插件、查询说明和筛选引脚目录。把 `Tx_2_N` 作为搜索词会返回第 2 对引脚。单次调用不能保持前一次面板选择，读取 AMI 参数仍需在图形界面完成。请为每次运行使用独立输出目录。[命令和返回样例](automation.md)

当前版本仅检查文本，不修改源文件，不放置原理图器件，不进行电气仿真，也不加载模型动态库。示例用于学习，不代表具体产品。感谢 [circuitRF 项目](https://github.com/potatobeanradio/circuitRF)、[David Banas 的 ibisami](https://github.com/capn-freako/ibisami) 和 [Two AM Logic 的 ibis-si](https://github.com/2AMLogic/ibis-si)。完整来源、文件校验值及各自许可见[引用页](sources.md)。
