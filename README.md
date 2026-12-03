# NASReplayLab

NASReplayLab studies LTE attach signaling and how one srsRAN 4G UE build processes
recorded duplicate downlink NAS messages in a software-only testbed.

## LTE NAS and the simulated network

Non-Access Stratum (NAS) is the signaling exchanged between an LTE device
(the UE) and the core network's Mobility Management Entity (MME). It handles
network registration, authentication, security setup and session management.

The lab runs srsUE, srsENB and srsEPC. ZeroMQ carries simulated radio samples over
loopback between the UE and eNodeB. The eNodeB relays NAS signaling to and from
the EPC over S1AP. See [architecture](docs/architecture.md).

## Build and reproduce normal attach

Use srsRAN 4G base commit `cc8f48a78464c4f1ac70201073279296caa827fd` with
ZeroMQ enabled. The [setup guide](docs/setup.md) covers build dependencies,
local subscriber configuration and the isolated attach run.

## Analyze and visualize a capture

After completing the normal attach in the setup guide, run the following from
the repository root with Python 3, TShark and Matplotlib. Choose new output
filenames on subsequent runs.

```bash
python3 scripts/analyze_nas.py --input captures/enb_s1ap.pcap --output results/attach_analysis.csv
python3 scripts/visualize_nas.py --input results/attach_analysis.csv --output results/attach_analysis.png
```

The analyzer uses TShark's decoded EMM and ESM fields and S1AP procedure context.
It writes frame numbers, capture-relative timestamps, direction, message labels
and type codes. It supports the recorded network capture and srsRAN's DLT 150
S1AP captures. Raw captures and logs stay private.

## Verified normal attach

The figure shows the logical signaling through the eNodeB. The left column is
the time in milliseconds from the Attach Request and the right column is the
S1AP frame number. Messages that share a frame are an EMM message with an
embedded ESM message.

![Normal LTE NAS attach sequence](results/normal_attach_sequence.png)

See the [decoded messages](results/normal_attach_messages.csv) and
[baseline run summary](results/baseline-results.csv).

## Recorded replay study

| Test | Recorded observation |
|---|---|
| T0 | Normal attach completed and the UE processed one EMM Information message. |
| T1 | Two identical plaintext Authentication Requests arrived before NAS security setup. The UE sent two Authentication Responses. |
| T2 | S1AP frames 12 and 13 held identical 51-byte protected EMM Information payloads. Both appeared in the UE capture, both passed integrity verification, and the handler ran twice. The duplicate's integrity event logged a receive count change from 3 to 2. |
| T3 | The 51-byte payload captured in session A was present in session B. The UE delivered it to the integrity gate and logged an integrity failure and drop before message dispatch. |

See [methodology](docs/methodology.md) and the [experiment results](results/experiments.csv).
Evidence paths in the tables identify private archives. This release contains
the normal-attach analysis and historical research summaries.

## Limitations and references

These observations apply to the tested srsRAN build and configuration. The
experiments used ZeroMQ loopback, null NAS ciphering and one representative
record per condition. The observations do not establish an exploitable
vulnerability or behavior in commercial networks. See [limitations](docs/limitations.md).

References include 3GPP TS 24.301 for EPS NAS, the pinned srsRAN 4G base commit
above, and LTEInspector (NDSS 2018) as background for the experimental approach.

The UE instrumentation patch is based on srsRAN 4G source marked
AGPL-3.0-or-later, copyright Software Radio Systems Limited.
[Upstream license text](patches/LICENSE.srsRAN).

## License

The original NASReplayLab scripts, documentation, and results are available
under the [MIT License](LICENSE). The srsRAN-derived configuration templates
and UE instrumentation patch retain their upstream
[AGPL-3.0-or-later terms](patches/LICENSE.srsRAN) and attribution.
