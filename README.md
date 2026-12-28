![IBIS Workbench for circuitRF. Version 0.1.0 includes the Library Viewer and an MCP catalog.](docs/images/cover.png)

**[Download v0.1.0](https://github.com/nguyen-ammonite/circuitrf-ibis-workbench/releases/download/v0.1.0/circuitrf-ibis-viewer-0.1.0.zip)** &nbsp; · &nbsp; [Release notes and checksum](https://github.com/nguyen-ammonite/circuitrf-ibis-workbench/releases/tag/v0.1.0) &nbsp; · &nbsp; [User guide](docs/index.md) &nbsp; · &nbsp; [MCP examples](docs/automation.md) &nbsp; · &nbsp; [中文指南](docs/zh-CN.md)

# IBIS Workbench for circuitRF

Which model drives this pin? What is the other half of the pair? What does the receiver's DFE setting mean?

**Library Viewer**, the first module of IBIS Workbench, answers those questions inside [circuitRF](https://potatobeanradio.github.io/circuitRF/). Follow a signal through an IBIS file, compare model choices and inspect the declared AMI parameters. A local MCP client can list and filter the same signal catalog.

This independent plugin inspects text. Version 0.1.0 does not edit the source, place a component, simulate a buffer or run AMI code. **No model binaries are included or loaded.**

## Try a differential receiver

1. In [circuitRF](https://github.com/potatobeanradio/circuitRF/releases), open **Settings → Plugins**. Paste `https://github.com/nguyen-ammonite/circuitrf-ibis-workbench`, choose **Install** and select `v0.1.0`. Alternatively, extract the [release ZIP](https://github.com/nguyen-ammonite/circuitrf-ibis-workbench/releases/download/v0.1.0/circuitrf-ibis-viewer-0.1.0.zip) and use **Install from Folder…** on the folder containing `plugin.json`.
2. Open **Tools → Plugins → IBIS Library Viewer**. Verify `nguyen-ammonite.ibis-viewer`, version `0.1.0` and the launch command. Plugins run with your account's permissions. Allow only code you have reviewed and trust.
3. Leave **IBIS file** empty. Select **Differential Rx**, the `1p+/1n-` pair and an **AMI platform**. Click **Read parameter text** and open **Parameters**.

[![Differential Rx walkthrough. Pins 1p and 1n, the receiver model and its dfe_mode settings.](https://raw.githubusercontent.com/nguyen-ammonite/circuitrf-ibis-workbench/85b27ca2e803755025b47220ccaf7fdf542c25d8/docs/images/viewer.png)](https://raw.githubusercontent.com/nguyen-ammonite/circuitrf-ibis-workbench/85b27ca2e803755025b47220ccaf7fdf542c25d8/docs/images/viewer.png)

[Open full size](https://raw.githubusercontent.com/nguyen-ammonite/circuitrf-ibis-workbench/85b27ca2e803755025b47220ccaf7fdf542c25d8/docs/images/viewer.png) · [Dark version](https://raw.githubusercontent.com/nguyen-ammonite/circuitrf-ibis-workbench/85b27ca2e803755025b47220ccaf7fdf542c25d8/docs/images/viewer-dark.png) · [All 20 parameters in the source](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ami)

*Illustrated guide using the [receiver pin table](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ibs#L37-L51) and [parameter declaration](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ami#L57-L63). The table shows three of the 20 rows.*

Look for `dfe_mode`. Its default `0` means **Off**, `1` means **Manual** and `2` means **Adaptive**. Both bundled AMI files declare version 5.1, so `Text only / AMI_VERSION` is expected. [How to read the result](docs/examples.md)

**Requirements** &nbsp; circuitRF 1.11.8 or later · Plugin API 5 · Python 3.11 or later · Standard library only. The repository is now called `circuitrf-ibis-workbench`. The original menu name, ZIP filename and plugin ID in v0.1.0 are unchanged.

## Explore the four examples

Each filename links to the original file at the exact revision included in the release.

| Example | Try this | Original files | Source and terms |
| --- | --- | --- | --- |
| Differential Rx | Verify the direction of the `Tx_1_P` signal | [example_rx.ibs](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ibs) · [example_rx.ami](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ami) | [ibisami](https://github.com/capn-freako/ibisami) · [BSD-3-Clause](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/LICENSE) |
| Differential Tx | Read the three `tx_tap_units` range entries | [example_tx.ibs](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ibs) · [example_tx.ami](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ami) | [ibisami](https://github.com/capn-freako/ibisami) · [BSD-3-Clause](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/LICENSE) |
| Drive strength | Compare `TxFast` and `TxSlow` on pin `A1` | [board.ibs](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/board.ibs) | [ibis-si](https://github.com/2AMLogic/ibis-si) · [MIT](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/LICENSE) |
| Single I/O | Find the bidirectional `Linear` model | [linear.ibs](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/linear.ibs) | [ibis-si](https://github.com/2AMLogic/ibis-si) · [MIT](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/LICENSE) |

Thanks to David Banas and Two AM Logic, Inc. for making these fixtures available. The files are examples and carry no device qualification. [Credits and file checks](docs/sources.md) · [Full SHA-256 manifest](examples/provenance.json)

## Use the catalog from an agent

After you allow the plugin in circuitRF, its built-in MCP server can return a filtered catalog. For example, the following call finds the second pair by its negative-leg signal.

```json
{
  "name": "plugin",
  "arguments": {
    "action": "run",
    "id": "nguyen-ammonite.ibis-viewer",
    "set": ["example=Differential Rx", "search=Tx_2_N"],
    "output": "rx-pair-2"
  }
}
```

Expect `2p`, `2n`, `example_rx` and `Rx` in `catalog.csv`. Use a fresh output folder. A single run has no previous panel selection, so read AMI parameter rows interactively. [MCP setup, CLI equivalent and verified limits](docs/automation.md)

## Project and host

IBIS Workbench is independently maintained by [nguyen-ammonite](https://github.com/nguyen-ammonite). Its code, artwork and documentation use the [MIT license](LICENSE). The sample files retain their [original notices](docs/sources.md).

We thank the circuitRF team for the open plugin interface and the documentation that made this panel possible. [circuitRF homepage](https://potatobeanradio.github.io/circuitRF/) · [Source repository](https://github.com/potatobeanradio/circuitRF) · [Using plugins](https://potatobeanradio.github.io/circuitRF/reference/plugins.html) · [Writing a plugin](https://potatobeanradio.github.io/circuitRF/reference/writing-plugins.html) · [MCP server](https://potatobeanradio.github.io/circuitRF/reference/mcp-server.html)
