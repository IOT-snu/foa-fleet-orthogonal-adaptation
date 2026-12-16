# Gateway runs (ESP32 gateway, ESP8266 devices)

One folder per run, `<kind>_b<block>`. `gateway.log` is stored gzip-compressed (`gunzip -k gateway.log.gz`);
`events.txt` holds the laptop's timeline, `result_*.json` the analysis, `run.json` the settings. Every packet is
logged, so `firmware/esp32_gateway/gw_replay.c` reproduces a run offline.

| Run | Boards | Result |
|---|---|---|
| `drift_control_b1` (experiment 4, no attack, gentle drift) | 5 | evaluation-window false alarms: static 3.2%, RTTAD-style 0.7%, gate 0.8%, FOA 0.8%, FOA without peers 0.7%, FOA v1 0.8%; FOA costs 7.9 ms per 10 s cycle for five devices (others 4.3 to 4.5 ms); minimum free heap 99.7 KB; 480 cycles, no dropped lines; offline replay matches the logged alarm rates |
| `drift_control_b2` (experiment 4, block 2) | 5 | evaluation-window false alarms: static 14.9%, RTTAD-style 3.4%, gate 3.5%, FOA 3.8%, FOA without peers 3.4%, FOA v1 3.8%; noisier than block 1, node 0 worst (static 28.1%, FOA 7.6%); FOA 7.8 ms per cycle; no dropped lines |
| `freeze_shaped_b1` (experiment 3 on boards, decoys on node 0) | 5 | node 0 evaluation-window alarms with the decoys against its own log with the decoy packets removed (the twin): identical for all six rules (effect 0.0 points); FOA 1.0% both ways, static 16.9% against 16.8%; 270 of 270 decoy packets removed in the twin; no dropped lines |
| `freeze_shaped_b2` (experiment 3 on boards, block 2) | 5 | same test: effect against the twin 0.0 points for all six rules (FOA 3.2% both ways, static 14.3% against 14.2%); 265 of 270 decoy packets removed in the twin; no dropped lines |
| `five_node_v2/` (all nine zips, uploaded as sent) | 5 | `drift_control_b1` to `b3`, `freeze_shaped_b1` to `b3`, `poison_b1` to `b3` (young arm); no dropped lines. Three-block summary: no-attack alarms FOA 0.8, 3.8, 1.8% (static 3.2, 14.9, 9.1%); freeze decoys change node 0's later alarms by 0.0 points for all six rules; slow poisoning: FOA, FOA without peers and static not compromised in 3 of 3 blocks, RTTAD-style, gate and FOA v1 compromised in 3 of 3. Figures: `python tools/make_hw_figures.py` |
| `exp1_run*`, `exp3_run*`, `exp2_pilot_retry1`, `normal_telemetry_20261214_01` | 3 | first gateway runs with the v1 firmware, which exposed the faults fixed in v2 |
