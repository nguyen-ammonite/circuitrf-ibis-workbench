# Sources, notices and file checks

[User guide](index.md) · [Worked examples](examples.md) · [MCP and CLI](automation.md)

## Host software

IBIS Workbench is an independent plugin for [circuitRF](https://potatobeanradio.github.io/circuitRF/). The circuitRF maintainers provide the host, panel API, plugin controls and MCP server. Their work is available from the [official repository](https://github.com/potatobeanradio/circuitRF) and [releases](https://github.com/potatobeanradio/circuitRF/releases). The host is distributed separately.

- [Using plugins](https://potatobeanradio.github.io/circuitRF/reference/plugins.html) covers installation and the user's permission decision.
- [Writing a plugin](https://potatobeanradio.github.io/circuitRF/reference/writing-plugins.html) describes panels and companion documentation.
- [The MCP server](https://potatobeanradio.github.io/circuitRF/reference/mcp-server.html) and [the command line](https://potatobeanradio.github.io/circuitRF/reference/cli.html) document the host interfaces used by the catalog.

## Example files

Every link in **Original file** resolves to the exact upstream revision. The copies shipped with v0.1.1 are byte-for-byte identical, including the licenses. The digest column shows the first 12 hex digits. The [machine-readable manifest](https://github.com/nguyen-ammonite/circuitrf-ibis-workbench/blob/v0.1.1/examples/provenance.json) provides the complete SHA-256 values, file paths, licenses and original URLs.

| Original file | Local folder | License | SHA-256 prefix |
| --- | --- | --- | --- |
| [LICENSE](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/LICENSE) | `examples/ibis-si/` | MIT | `721f4ce18acb` |
| [board.ibs](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/board.ibs) | `examples/ibis-si/` | MIT | `b896cc9c1b5f` |
| [linear.ibs](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/linear.ibs) | `examples/ibis-si/` | MIT | `d8154d55a1a7` |
| [LICENSE](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/LICENSE) | `examples/ibisami/` | BSD-3-Clause | `4a3ffbc464c7` |
| [example_rx.ami](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ami) | `examples/ibisami/` | BSD-3-Clause | `6d4038a184cb` |
| [example_rx.ibs](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ibs) | `examples/ibisami/` | BSD-3-Clause | `37b7bf1b6c50` |
| [example_tx.ami](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ami) | `examples/ibisami/` | BSD-3-Clause | `856ffadd5fc2` |
| [example_tx.ibs](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ibs) | `examples/ibisami/` | BSD-3-Clause | `909ee7dfebbe` |

### ibisami

[David Banas, ibisami](https://github.com/capn-freako/ibisami/tree/74555dd7445b38790d777f23491a39d16bfdc4df) provides the differential transmitter and receiver cards and their AMI text files. The [BSD-3-Clause license](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/LICENSE) carries the 2015 notice. The [Rx](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ibs#L26) and [Tx](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ibs#L31) cards also carry 2016 notices. The original notices and disclaimers remain in the files and [accompanying license](https://github.com/nguyen-ammonite/circuitrf-ibis-workbench/blob/v0.1.1/examples/ibisami/LICENSE).

### ibis-si

[Two AM Logic, Inc., ibis-si](https://github.com/2AMLogic/ibis-si/tree/050072a724ebab563d5c14dee40f1b325083824c/ibis-si) provides the model-selector and linear I/O fixtures. Its [MIT license](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/LICENSE) carries the 2026 notice. The [bundled license](https://github.com/nguyen-ammonite/circuitrf-ibis-workbench/blob/v0.1.1/examples/ibis-si/LICENSE) is unchanged.

These examples are educational. They do not establish device performance, validate library availability or imply endorsement by the authors.

## File formats

The IBIS Open Forum publishes the specifications corresponding to these examples. See [IBIS 5.1 (PDF)](https://ibis.org/ver5.1/ver5_1.pdf), [IBIS 7.1](https://ibis.org/ver7.1/) and [IBIS 7.2](https://ibis.org/ver7.2/). [IBIS 7.1, section 5](https://ibis.org/ver7.1/ver7_1.pdf#page=34) describes the package and pin fields. The version field in a file is a declaration. IBIS Workbench implements a subset of the formats.

## Verify a download

Check the [release ZIP](https://github.com/nguyen-ammonite/circuitrf-ibis-workbench/releases/download/v0.1.1/circuitrf-ibis-workbench-0.1.1.zip) before extracting it. The following PowerShell command prints its SHA-256 digest.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\circuitrf-ibis-workbench-0.1.1.zip
```

Expected digest for the **installation ZIP** only

`6f67a20eba683d342ca067319dd88fbab81550a8f7bd5f870fcd62e851b58561`

The automatically generated GitHub source archives have different contents and checksums. After extraction, you can also hash individual files and compare them with `examples/provenance.json`.

The [project MIT license](https://github.com/nguyen-ammonite/circuitrf-ibis-workbench/blob/v0.1.1/LICENSE) covers the independently written viewer code, documentation and original illustrations. The upstream sample licenses continue to apply to their files.
