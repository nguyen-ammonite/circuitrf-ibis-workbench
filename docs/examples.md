# Four worked examples

[User guide](index.md) · [MCP and CLI](automation.md) · [Source records](sources.md)

Keep **IBIS file** empty. Each link below opens the source lines at the exact revision used by v0.1.1. These files are teaching examples. No executable model is needed.

## Differential Rx

**Question**   Does a signal named `Tx_1_P` have to be a transmitter?

1. Choose **Differential Rx** and `Example_Rx  1p+/1n-  example_rx`. Check the [six pins and three differential pairs](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ibs#L37-L48).
2. In **Selected model**, both legs show `Input`, `Rx` and `1.8` in **Typ V**. The names are `Tx_1_P` and `Tx_1_N`. The [model declaration](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ibs#L50-L51) determines the direction. The [voltage range](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ibs#L66) supplies the typical voltage.
3. Choose one of the [four platform declarations](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ibs#L58-L62). All refer to `example_rx.ami`. Click **Read parameter text** and open **Parameters**.
4. Find [dfe_mode](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ami#L57-L63). It is an integer input. Its values and labels map as follows.

| Value | Label | Interpretation |
| --- | --- | --- |
| `0` | Off | Default shown in the viewer |
| `1` | Manual | Second list entry |
| `2` | Adaptive | Third list entry |

Try searching for `Tx_2_N`. The catalog keeps its partner `2p` on the same row. [Reproduce this with MCP](automation.md).

## Differential Tx

Choose **Differential Tx** and `Example_Tx  1p+/1n-  example_tx`. Both legs show `Output`, `Tx` and `1.8` in **Typ V**. Check the [pins, pairs and output type](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ibs#L42-L56) and the [platforms and supply](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ibs#L64-L72).

Read [tx_tap_units](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ami#L38-L43). The **Values** column shows `27, 6, 27`. For this range the entries are typical, minimum and maximum. The display default is `27`.

The [reserved parameters](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ami#L12-L23) include a GetWave flag and conflicting prose about the model's capabilities. Reading declarations alone cannot establish runtime support.

| Example | IBIS | AMI | Reserved rows | Model rows | Total |
| --- | --- | --- | ---: | ---: | ---: |
| Differential Rx | [7.1](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ibs#L3) | [5.1](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_rx.ami#L6-L11) | 3 | 17 | 20 |
| Differential Tx | [5.1](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ibs#L1) | [5.1](https://github.com/capn-freako/ibisami/blob/74555dd7445b38790d777f23491a39d16bfdc4df/example/example_tx.ami#L6-L11) | 3 | 4 | 7 |

Both files show `Text only / AMI_VERSION`. The AMI version and the IBIS version are separate declarations.

## Drive strength

The [source pin and package](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/board.ibs#L12-L17) give A1 a resistance of 0.002 ohm, inductance of 2 nH and capacitance of 5 pF. Open [Package RLC](index.md#package-rlc) to see which values come from the pin. Changing models does not duplicate its three rows.

Choose **Drive strength**. In component `Port A`, [pin A1](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/board.ibs#L16-L18) refers to [selector SetA](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/board.ibs#L27-L29). Switch **Signal / model** between the two choices and compare **Selected model**.

| Chosen model | Type | Mode | Typ V | First listed |
| --- | --- | --- | --- | --- |
| [TxFast](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/board.ibs#L30-L42) | I/O | Tx, Rx | 3.3 | TxFast |
| [TxSlow](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/board.ibs#L43-L52) | Output | Tx | -- | TxFast |

**First listed** reports source order. The two dashes mean there is no typical voltage shown in this field. Do not substitute zero.

## Single I/O

Choose **Single I/O** and `Driver  A  Linear`. The [pin and buffer](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/linear.ibs#L11-L14) give one single-ended signal, `OUT`. The type is `I/O` and the mode is `Tx, Rx`. The [typical voltage](https://github.com/2AMLogic/ibis-si/blob/050072a724ebab563d5c14dee40f1b325083824c/ibis-si/tests/fixtures/linear.ibs#L21) is 3.3 V.

This example and **Drive strength** have no AMI declarations. The electrical model tables remain in the source file. Version 0.1.1 does not solve them.
