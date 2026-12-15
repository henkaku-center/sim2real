# Query OE from the current design

**Which diagram applies?** The [November 10 reference carrier](../manifest/circuit-annotations.json)
supersedes the October GPIO7 wiring example. `hub.OE` has no external wire or
added pull-up in this design. GPIO7 is a firmware assignment, not a connection
to OE. A student's own board may differ.

```sh
python3 tools/circuit.py query hub.OE
python3 tools/circuit.py query s3.GPIO7
python3 tools/circuit.py path hub.OE s3.GPIO7
python3 tools/circuit.py path hub.OE hub.SCL
python3 tools/circuit.py query hub.VCC
python3 tools/circuit.py query hub.V+
python3 tools/circuit.py query hub.GND
uv run python tools/check_design.py
```

Example from the reference carrier, **logical paths, not a board view**:

```text
s3.3V3 ── logic_VCC (3V3) ── hub.VCC (A4)   logic supply
s3.5V  ── output_5V (5V)  ── hub.V+  (A3)   servo supply
s3.GND ── output_ground   ── hub.GND (A8)   common return
hub.OE (A7)  [no external path]  hub.SCL (A6)   I²C clock
```

Use the printed labels to orient the actual module. The two supply nets even
share the same red overlay; colour alone cannot tell you which is which.

External connections and explicit no-connect evidence belong to the current
routing records and `manifest/circuit-annotations.json`. Firmware assignments
are a separate graph layer. Query those records rather than inferring wires,
pull-ups, module bias or physical acceptance from prose.

Earlier OE wiring proposals are retained in Git history, not as current build
requirements. The graph is displayed through coloured conductors and temporary
obstruction transparency in the existing build guide's final wiring step.
