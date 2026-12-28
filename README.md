# IBIS Library Viewer for circuitRF

Inspect a buffer model before you use it. This independent circuitRF panel follows an IBIS pin to its selectable models, paired signals and AMI platform declarations. It can display the parameters in the matching AMI text file. **No model binaries are bundled, opened or executed.**

[Download v0.1.0](https://github.com/nguyen-ammonite/circuitrf-ibis-viewer/releases/download/v0.1.0/circuitrf-ibis-viewer-0.1.0.zip) · [Release notes and checksum](https://github.com/nguyen-ammonite/circuitrf-ibis-viewer/releases/tag/v0.1.0) · [Example sources](examples/provenance.json)

## Install

Use **circuitRF 1.11.8 or later**, plugin API 5 and **Python 3.11 or later**. The viewer uses the Python standard library.

1. In **Settings → Plugins**, paste `https://github.com/nguyen-ammonite/circuitrf-ibis-viewer` and select **Install**. Choose `v0.1.0`. For a local install, extract the release ZIP into a new folder and select **Install from Folder…**. Choose the directory containing `plugin.json`.
2. Open **Tools → Plugins → IBIS Library Viewer**. Verify the ID `nguyen-ammonite.ibis-viewer`, version and launch command. Plugins run with your account's permissions. Choose **Allow** only after reviewing the code and trusting its source.
3. If the host finds an older Python, start circuitRF from a terminal with a supported Python environment activated. No change to the system default is required.

## Try the receiver example

Leave **IBIS file** empty and choose **Differential Rx**. In **Signal / model**, choose the pair starting with `1p`. Select an **AMI platform**, click **Read parameter text** and open **Parameters**. The example has 17 model-specific parameters in addition to its reserved parameters.

The bundled AMI examples declare version 5.1. The status `Text only / AMI_VERSION` is expected. You can inspect their trees, but they do not pass the viewer's stricter metadata checks. No simulation is performed.

| Example | What to look for |
| --- | --- |
| Differential Rx | Three pairs, platform declarations and receiver parameter lists |
| Differential Tx | Three pairs and four model-specific transmitter parameters |
| Drive strength | Two alternatives for the same output pin |
| Single I/O | A single-ended bidirectional buffer with no AMI declaration |

## Inspect a local model

1. Choose an `.ibs` file. **Find signal** filters the component, pin, signal, selector or model. A page holds up to 120 choices.
2. Select a signal. **Selected model** shows the electrical roles for each leg. **AMI declarations** lists the declared filenames and platforms, if present. **Issues** shows parser diagnostics.
3. Choose a platform first. Then explicitly choose its `.ami` file in **Parameter text** and press **Read parameter text**. The filename must exactly match the declaration and the file must be in the same folder. A matching name and location alone cannot establish that the pair or direction is correct.

The readout shows the first 12 hex digits of each SHA-256 digest after a parameter read. Switching sources, signals, search pages or declarations can clear dependent selections. If the same path contains different parameter text on the next read, the viewer clears the table. Review the change, leave the parameter field empty, press **Refresh**, then select the file again.

## Scope and data handling

- The viewer accepts regular local ASCII files up to 1 MiB each. Symbolic links, hard-linked files, Windows reparse points and network share paths are unsupported. Files named in a declaration are never followed automatically.
- Parsing covers a subset of IBIS 4.x to 7.2 and AMI parameter syntax. Some valid files may be partially displayed or rejected. Long cell values may be shortened. Check **Issues** and the source files before relying on a selection.
- This is a text inspection tool. It does not certify IBIS compliance, check the electrical model, produce waveforms, place components or run a solver. It makes no network or host calls.
- To remove the installed copy, close the panel, select it in **Settings → Plugins** and choose **Uninstall**. A linked development copy can be removed with **Unlink**.

## Examples and licences

The viewer code and documentation use the [MIT licence](LICENSE). The upstream fixtures retain their original terms and notices.

- [ibisami](https://github.com/capn-freako/ibisami/tree/74555dd7445b38790d777f23491a39d16bfdc4df/example) provides two differential IBIS cards and two AMI texts under [BSD-3-Clause](examples/ibisami/LICENSE).
- [ibis-si](https://github.com/2AMLogic/ibis-si/tree/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures) provides the single-ended and selector fixtures under [MIT](examples/ibis-si/LICENSE).

The [provenance record](examples/provenance.json) lists the original URLs and file digests. The examples are test data. They do not represent a qualified device.
