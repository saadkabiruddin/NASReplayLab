# Normal attach setup

## Build

Install a C++ toolchain, CMake, ZeroMQ development headers, and the build
dependencies listed in the pinned srsRAN 4G checkout. Use a clean checkout of
base commit `cc8f48a78464c4f1ac70201073279296caa827fd` for the normal baseline.

```bash
export SRS_ROOT=/path/to/srsRAN_4G
cmake -S "$SRS_ROOT" -B "$SRS_ROOT/build" -DENABLE_ZEROMQ=ON
cmake --build "$SRS_ROOT/build" -j
```

The runner defaults to a sibling srsRAN_4G checkout and its build-tree binaries.
Set `SRS_ROOT` for another location. Set `SRSUE`, `SRSENB` and `SRSEPC` to use
specific built executables. The recorded Fedora build needed the compiler flag
described in [limitations](limitations.md).

## Configure a private lab copy

Use a fresh private copy of the lab files. Retain existing captures, contexts
and logs in their original workspace. The runner uses Linux `unshare`, `ip`
and `flock`, and needs a host that permits unprivileged user and network
namespaces and TUN creation in the namespace.

Copy `configs/ue.conf` to `configs/ue.conf.local`. Fill the placeholder IMSI,
key and OPc for a dedicated synthetic lab subscriber and use a synthetic IMEI. Use the pinned
srsEPC source's `srsepc/user_db.csv.example` as the format for
`configs/user_db.csv`. Add the matching Milenage record and keep both local files
private. The UE and EPC must agree on the IMSI, key and OPc.

## Run and inspect

From the private lab root, with stock srsRAN binaries for a normal baseline:

```bash
UE_CONF=configs/ue.conf.local ./scripts/run_experiment.sh baseline-local 5
python3 scripts/analyze_nas.py --input captures/enb_s1ap.pcap --output results/local_attach.csv
python3 scripts/visualize_nas.py --input results/local_attach.csv --output results/local_attach.png
```

Check for `Network attach successful` in the UE console. The run archives its
console, logs, captures, config snapshots and metadata under
`logs/baseline-local/`. The root-level raw outputs and archive remain private.
Use a fresh private copy for another run if those output paths already exist.

The filter in `scripts/scrub_secrets.sh` reads one file and writes a copy to
standard output. It recognizes selected stock UE key formats. Treat its output
as private because authentication material and identifiers can appear in other
formats and files. Keep raw captures and subscriber configuration out of Git.
