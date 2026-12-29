# Using the catalog from MCP and the CLI

[User guide](index.md) · [Worked examples](examples.md) · [Sources](sources.md)

IBIS Workbench 0.1.1 uses the [MCP server in circuitRF](https://potatobeanradio.github.io/circuitRF/reference/mcp-server.html). No separate server, account or model API key is required by the plugin. A client can discover the plugin, get its manifest and run a single catalog query. Reading AMI parameter rows requires a selection in the interactive panel.

## Before the first call

Install the [release](https://github.com/nguyen-ammonite/circuitrf-ibis-workbench/releases/tag/v0.1.1) and open **Tools → Plugins → IBIS Workbench**. Check the version, origin and command before allowing it. Only the person running circuitRF can grant permission in the application. A denied or missing grant cannot be fixed with another tool call.

Use the installed circuitRF executable as the server command. Supply `serve`, `--root` and the absolute path to a dedicated, empty working directory as its arguments. Keep the server's standard input open until each reply arrives. The server root sets the scope of host operations. It does not sandbox the plugin process.

The examples below show the `params` object of each MCP `tools/call` request, after initialization. The tool name is `plugin`. Start with the bundled examples and a fresh output directory. Keep private files and credentials out of client prompts and logs.

## Discover the installed panel

```json
{"name":"plugin","arguments":{"action":"list"}}
```

```json
{"name":"plugin","arguments":{"action":"describe","id":"nguyen-ammonite.ibis-viewer"}}
```

Look for version `0.1.1`, `headless: true` and `permitted: "allowed"`. A successful description alone does not prove the panel can run. In the 0.1.0 tests, a missing first-run decision produced `plugin.permission.needs-user` in the tested host.

## Find a pair by its negative leg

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

In the response, check `isError` and `structuredContent.status` first. Read the reported `outputs` for this request. For the receiver query, look for `readouts.json`, `issues.csv`, `catalog.csv` and `package.csv`. The package table contains both pins, each with three rows. The catalog contains the following row.

```csv
Component,P / SE,Signal,N,Signal N,Model,Model N,Direction
Example_Rx,2p,Tx_2_P,2n,Tx_2_N,example_rx,example_rx,Rx
```

The source [pin list and pairing](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ibs#L37-L48) explain why a negative-leg search returns both pins. `AMI_DECLARATION_ONLY` in the issues table means a declaration was seen. It does not establish that a library is present.

## Package RLC

Use the same `plugin` call with `example=Drive strength` and a new output directory. Inspect the `package` view in the current result. It follows the same search and page as `catalog` and needs no saved selection. The two A1 model choices yield three rows in total.

```text
circuitRF plugin run nguyen-ammonite.ibis-viewer --set "example=Drive strength" -o package-check --json
```

Match rows by `Component`, `Pin` and `Term`. Inspect `Unit` and `Source` before reading `Typ`. For this card expect 0.002 ohm from `[Package]` and 2 nH and 5 pF from `[Pin]`. Treat `--` as unavailable, including both corners of a pin override. A successful request can contain unresolved rows. Read each row’s source, the messages and the outputs from that call.

## Run the same query in a terminal

Use the [circuitRF command line](https://potatobeanradio.github.io/circuitRF/reference/cli.html) after allowing the plugin. Replace `circuitRF` with the path to your executable if it is not on your path.

```text
circuitRF plugin run nguyen-ammonite.ibis-viewer --set "example=Differential Rx" --set "search=Tx_2_N" -o rx-cli --json
```

In the 0.1.0 tests on Windows with circuitRF 1.11.8, the CLI and MCP produced byte-identical files for the entire receiver catalog, the negative-leg search and `example=Drive strength` with `search=txslow`.

## Earlier host checks in 0.1.0

| Request | Result with circuitRF 1.11.8 |
| --- | --- |
| Four unfiltered examples | Rx 3, Tx 3, Drive strength 2, Single I/O 1 |
| `search=txslow` on Drive strength | One row with pin `A1` and model `TxSlow` |
| A search with no match | Successful query with zero catalog rows |
| A search longer than 64 characters | Rejected with a search error |
| A fresh run with `pick=2` and `entry=2` | Both reset to `1`. No AMI parameter table is produced. |
| CLI `--action readparams` on a fresh selection | Requests a new selection. The process can exit successfully without any parameter rows. |

Each run begins with a new selection state. Do not treat a successful process exit or a file left over from a previous call as proof of a parameter read. Use a separate output folder per call and check the current response. For AMI parameters, use the [interactive steps](index.md).

The checks covered 14 run requests in one MCP session, including one intentional rejection. They used only bundled files or exact copies of them. They do not demonstrate simulation, binary execution or compatibility with every MCP client.
