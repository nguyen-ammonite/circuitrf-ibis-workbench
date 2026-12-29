# IBIS Workbench user guide

**Version 0.1.1 · Pin and package inspection**

Use this panel to identify a pin, compare its model choices and inspect the matching AMI parameter text. The viewer reads a subset of IBIS 4.x through 7.2 and AMI syntax. It does not certify compliance or compute electrical behavior.

[Four worked examples](examples.md) · [MCP and CLI](automation.md) · [Sources and licenses](sources.md) · [中文指南](zh-CN.md)

## Install and open

Use [circuitRF](https://potatobeanradio.github.io/circuitRF/) 1.11.8 or later with plugin API 5 and Python 3.11 or later. There are no third-party Python packages to install.

1. In **Settings → Plugins**, enter `https://github.com/nguyen-ammonite/circuitrf-ibis-workbench` and choose **Install**, then `v0.1.1`. For an offline install, extract the [release ZIP](https://github.com/nguyen-ammonite/circuitrf-ibis-workbench/releases/download/v0.1.1/circuitrf-ibis-workbench-0.1.1.zip) in an empty folder. Use **Install from Folder…** and choose the directory containing `plugin.json`.
2. Open **Tools → Plugins → IBIS Workbench**. Review the author, source, version, ID `nguyen-ammonite.ibis-viewer` and launch command. Plugins can access your files with your account's permissions. Allow only a version you trust.
3. If circuitRF finds an older interpreter, start the host in a terminal session where Python 3.11 or newer is first on the path. The system default can stay as it is.

**Upgrading from 0.1.0?** Choose **IBIS Workbench** in the menu. Existing commands can keep the ID `nguyen-ammonite.ibis-viewer`. Review the new version when circuitRF asks for permission.

## Package RLC

Open **Package RLC** without picking a model. The rows cover the current **Signals** page. A matching differential pair contributes both pins. Multiple models for a pin share its three rows. Search or turn the page to change the set.

| Field | What to check |
| --- | --- |
| Component and Pin | Together they identify a physical pin. |
| Term and Unit | R in ohms, L in nH, C in pF. |
| Typ, Min, Max | A zero is a declared value. `--` means unavailable. |
| Source and Line | Follow the one-based line in the original IBIS file. An unresolved term shows a reason. |

A per-pin number supplies the typical value for that term. The panel leaves its two corners empty. An omitted set of pin fields or an explicit `NA` uses the corresponding `[Package]` declaration. An invalid pin value cannot silently select a default. Column headings determine the order. Uppercase `M` and lowercase `m` have different scale factors.

Keep the **Source** column visible. Duplicate or missing package sections leave the pins unresolved. A detailed package model suppresses this simple table’s values for its component. The presence of an interconnect model group suppresses them for the whole file. These conservative limits avoid claiming a lumped equivalent. A warning counts unresolved terms on this page. The status line may also describe the current model or AMI action.

See the [Drive strength example](examples.md#drive-strength) and the [IBIS Open Forum specification, section 5](https://ibis.org/ver7.1/ver7_1.pdf#page=34). This table reports file declarations. It does not check package topology, apply die or pin measurement locations, add die capacitance, or build a circuit.

## Follow a receiver pair

Leave **IBIS file** empty and choose **Differential Rx**. In **Signal / model** select `Example_Rx  1p+/1n-  example_rx`. In **AMI platform** choose any declaration. Click **Read parameter text**, then open **Parameters**. The example supplies its own matching file.

![Differential receiver walkthrough showing the input pair, a platform and the dfe_mode parameter.](images/viewer.svg)

The drawing shows three rows from [the receiver example](examples.md). In the full table, 17 model-specific rows and three reserved rows make 20. The two bundled AMI files declare version 5.1. The panel can display the text, while its strict AMI version check accepts only 7.1 and 7.2. `Text only / AMI_VERSION` is expected.

## Inspect a local file

| Control | What to check |
| --- | --- |
| **IBIS file** | Select a regular local `.ibs` file. Clear it to return to the examples. |
| **Find signal** | Filter by component, pin, signal, selector or model name. A page holds up to 120 choices. |
| **Signals** | Check both pin names before assigning polarity. Use **Signal / model** to select a row. |
| **Selected model** | Compare each leg's electrical type and direction. Review the first-listed model when a selector has alternatives. |
| **AMI declarations** | Read the platform and filenames declared by the IBIS card. A filename alone says nothing about whether a library exists or runs. |
| **Parameter text** | Choose the declared `.ami` file explicitly after selecting the platform. Its name must match exactly and it must be in the same directory as the card. |
| **Parameters** | Click **Read parameter text** to see the declared usage, type, format and values. The panel does not edit or execute them. |
| **Issues** | Check parser messages even if the catalog contains rows. Some valid files may be partially displayed or rejected. |

## When a selection disappears

Changing the source, search, page, signal or declaration can invalidate a selection. Select the signal again, then the platform. For a local file, select the matching `.ami` again. Location and filename checks alone cannot establish the correct model direction.

After a parameter read, the panel shows the first 12 hexadecimal digits of each SHA-256 digest. If a file changes at the same path, the next read can clear the table. Check the files, clear **Parameter text**, press **Refresh** and select the file again. Some long cell values are shortened for display.

## File boundaries

The viewer accepts local ASCII files up to 1 MiB each. Network shares, symbolic links, hard links and Windows reparse points are unsupported. Use a trusted local folder. The viewer never loads model executables and does not contact a network service. If you connect an external agent, its own data handling applies to any information you share with it.

To remove a copy, close the panel, select it under **Settings → Plugins** and choose **Uninstall**. For a linked development folder use **Unlink**. See the host's [plugin guide](https://potatobeanradio.github.io/circuitRF/reference/plugins.html).
