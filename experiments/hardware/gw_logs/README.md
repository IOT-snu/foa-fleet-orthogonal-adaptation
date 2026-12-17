# Gateway runs (ESP32 gateway, ESP8266 devices)

Every run of the final firmware is one zip in `five_node_v2/`, `<kind>_b<block>[_retryN].zip`, holding `gateway.log` (the gateway's serial output),
`events.txt` (the laptop's timeline), `result_*.json` the analysis, `run.json` the settings. Every packet is
logged, so `firmware/esp32_gateway/gw_replay.c` reproduces a run offline.

| Run | Boards | Result |
|---|---|---|
| `five_node_v2/` (zips uploaded as sent) | 5 | `drift_control_b1` to `b3`, `freeze_shaped_b1` to `b3`, `poison_b1` to `b3` (young arm), `poison_old_b1_retry2`, `poison_old_b2`, `poison_old_b3` (old arm, padding from 87 min after learning; block 1 is the second attempt), `detect_graded_b1`, `detect_graded_b2_retry2` (five floods on node 0; no block 3), `bench_b1_retry4`, `bench_b2`, `bench_b3` (benchmark build, no boards; b3 has no rows, see below); no dropped lines. Three-block summary: no-attack alarms FOA 0.8, 3.8, 1.8% (static 3.2, 14.9, 9.1%); freeze decoys change node 0's later alarms by 0.0 points for all six rules; slow poisoning: FOA, FOA without peers and static not compromised in 3 of 3 blocks, RTTAD-style, gate and FOA v1 compromised in 3 of 3. Old arm: FOA and FOA without peers compromised in 1 of 3 (block 1; blocks 2 and 3 held at 100%), static 0 of 3, RTTAD-style, gate and FOA v1 3 of 3. Graded floods (145 B at 1/s and 3/s, 400 B at 5/s, 800 B at 20/s, 1400 B at 200/s, 2 min each): every rule alarms in the first 10 s cycle of every flood; on the weakest flood in block 2 FOA alarms on 67.9% of cycles against 20.5% for the RTTAD-style update, which learns it; after the 800 B and 1400 B floods every rule stays alarmed 20 to over 30 min because the slowest feature statistic (half-life 100 s) still holds the flood; in block 1 node 3 stopped sending 1.2 min after the 400 B flood and stayed silent (all rules alarm on it). Benchmark: FOA 4.1, 7.6, 16.3 ms per cycle for 3, 5, 10 devices, six rules 18.7, 32.4, 67.0 ms; 20 devices fail to initialise (out of memory) in all 6 attempts; b1 lost two rows to corrupted serial lines; b3 stopped at once because the runner read a `BENCH,done` left over from b2 (fixed in `gw_experiment.py`). Figures: `python tools/make_hw_figures.py` |

Earlier runs (three-board runs with the v1 gateway firmware, and unzipped copies of four of the zips) are in
`archive/legacy/`; nothing in the report uses them.
