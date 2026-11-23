#!/usr/bin/env bash
# NASReplayLab experiment runner.
# Usage: run_experiment.sh <TEST_ID> [RUN_SECS]
#
# Brings up srsEPC -> srsENB -> srsUE over ZeroMQ loopback, waits for a NAS
# attach, holds the session, then stops the stack (UE -> ENB -> EPC)
# to avoid the S1 shutdown race. All evidence is archived under logs/<TEST_ID>/.
#
# This script changes NO protocol behaviour. Any replay behaviour is controlled
# entirely by the srsEPC build and its environment and is disabled by
# default. Environment knobs honoured (all optional):
#   EPC_CONF ENB_CONF UE_CONF   - override config files
#   ATTACH_TIMEOUT              - seconds to wait for attach (default 30)
set -u
umask 077
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ ${1:-} == --help || ${1:-} == -h ]]; then
  echo 'Usage: run_experiment.sh TEST_ID [RUN_SECS]'
  echo 'Run in a private checkout with local subscriber configuration and a new test ID.'
  exit 0
fi
if [[ $# -lt 1 || $# -gt 2 || ! $1 =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ ||
      ! ${2:-6} =~ ^[0-9]+$ || ! ${ATTACH_TIMEOUT:-30} =~ ^[1-9][0-9]{0,5}$ ]]; then
  echo 'Invalid arguments. See --help.' >&2
  exit 2
fi

# srsEPC's SP-GW must create the SGi TUN (needs CAP_NET_ADMIN), and this host has
# no passwordless sudo. Re-exec the whole stack inside a rootless user+network
# namespace: we become root *inside* an isolated namespace (TUN creation allowed),
# while nothing on the host is modified. All three apps share this namespace so
# they still reach each other over 127.0.0.0/8 and ZMQ loopback.
if [ "${NRL_NS:-0}" != "1" ]; then
  export NRL_NS=1
  exec unshare -rn bash "${BASH_SOURCE[0]}" "$@"
fi
ip link set lo up || exit 2

source "${HERE}/env.sh" || exit 2
cd "$LAB_ROOT" || exit 2

TEST_ID="${1:?usage: run_experiment.sh <TEST_ID> [RUN_SECS]}"
RUN_SECS="${2:-6}"
ATTACH_TIMEOUT="${ATTACH_TIMEOUT:-30}"

# Tag all NASReplayLab instrumentation lines (UE) with this run's test id.
export NRL_TESTID="${TEST_ID}"

EPC_CONF="${EPC_CONF:-${CONFIGS}/epc.conf}"
ENB_CONF="${ENB_CONF:-${CONFIGS}/enb.conf}"
UE_CONF="${UE_CONF:-${CONFIGS}/ue.conf}"

for binary in "$SRSEPC" "$SRSENB" "$SRSUE"; do
  [[ -x "$binary" ]] || { printf 'Missing executable: %s\n' "$binary" >&2; exit 2; }
done
for config in "$EPC_CONF" "$ENB_CONF" "$UE_CONF"; do
  [[ -r "$config" ]] || { printf 'Unreadable config: %s\n' "$config" >&2; exit 2; }
done
if grep -q REPLACE_WITH_LOCAL_VALUE "$UE_CONF"; then
  echo 'Set UE_CONF to a private config with local subscriber values.' >&2
  exit 2
fi
mkdir -p "$LOGS" "$CAPTURES" || exit 2
exec 9>>"$LOGS/.runner.lock" || exit 2
flock -n 9 || { echo 'Another runner holds this workspace lock.' >&2; exit 2; }
for output in "$LOGS"/{ue,epc,enb}.log "$CAPTURES"/{ue_nas,epc,enb_s1ap}.pcap; do
  if [[ -e "$output" || -L "$output" ]]; then
    printf 'Existing raw output: %s. Use a fresh private copy.\n' "$output" >&2
    exit 2
  fi
done
RUNDIR="${LOGS}/${TEST_ID}"
mkdir -- "$RUNDIR" || exit 2

# srsUE persists its NAS security context to ./.ctxt (CWD) on stop and reloads it
# on start unless force_imsi_attach=true (see docs/architecture.md). For clean,
# independent experiments we start from NO stored context by default so every run
# performs a full IMSI attach + authentication + SMC. Set NRL_FRESH=0 to preserve
# a context across runs.
CTXT_FILE="${LAB_ROOT}/.ctxt"
if [ "${NRL_FRESH:-1}" = "1" ]; then
  if [[ -e "$CTXT_FILE" || -L "$CTXT_FILE" ]]; then
    mv -- "$CTXT_FILE" "$RUNDIR/.ctxt" || exit 2
  fi
fi
EPC_CON="${RUNDIR}/epc.console"
ENB_CON="${RUNDIR}/enb.console"
UE_CON="${RUNDIR}/ue.console"
META="${RUNDIR}/metadata.txt"

cleanup() {
  # UE -> ENB -> EPC, SIGTERM then SIGKILL.
  for p in "${UE_PID:-}" "${ENB_PID:-}" "${EPC_PID:-}"; do
    [[ -n "$p" ]] || continue
    kill -TERM "$p" 2>/dev/null
    for _ in $(seq 1 12); do kill -0 "$p" 2>/dev/null || break; sleep 0.5; done
    kill -KILL "$p" 2>/dev/null
    wait "$p" 2>/dev/null || true
  done
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "== NASReplayLab run ${TEST_ID} =="
echo "git commit : ${GIT_COMMIT}"
echo "start (UTC): $(date -u +%FT%TZ)"

# --- EPC ---
stdbuf -oL -eL "${SRSEPC}" "${EPC_CONF}" >"${EPC_CON}" 2>&1 &
EPC_PID=$!
sleep 2
if ! kill -0 "${EPC_PID}" 2>/dev/null; then echo "EPC died on startup"; exit 2; fi

# --- ENB (wait for S1 setup) ---
stdbuf -oL -eL "${SRSENB}" "${ENB_CONF}" >"${ENB_CON}" 2>&1 &
ENB_PID=$!
for _ in $(seq 1 20); do
  grep -q "S1 setup response\|Received S1SetupResponse\|S1 Setup Response" "${ENB_CON}" 2>/dev/null && break
  kill -0 "${ENB_PID}" 2>/dev/null || { echo "ENB died on startup"; exit 2; }
  sleep 0.5
done

# --- UE --- (run with CWD = LAB_ROOT so .ctxt lands at a known path)
( cd "${LAB_ROOT}" && exec stdbuf -oL -eL "${SRSUE}" "${UE_CONF}" ) </dev/null >"${UE_CON}" 2>&1 &
UE_PID=$!

ATTACH_OK=0
for _ in $(seq 1 $((ATTACH_TIMEOUT*2))); do
  if grep -q "Network attach successful" "${UE_CON}" 2>/dev/null; then ATTACH_OK=1; break; fi
  kill -0 "${UE_PID}" 2>/dev/null || break
  sleep 0.5
done

if [ "${ATTACH_OK}" = "1" ]; then
  echo "ATTACH: SUCCESS"
else
  echo "ATTACH: FAILED/TIMEOUT"
fi

# Hold the session so post-attach DL NAS (e.g. EMM Information) is exchanged.
sleep "${RUN_SECS}"

echo "stop (UTC) : $(date -u +%FT%TZ)"
cleanup
trap - EXIT INT TERM
sleep 1

# --- archive evidence ---
cp "${UE_CONF}" "${RUNDIR}/ue.conf.snapshot" || exit 2
cp "${ENB_CONF}" "${RUNDIR}/enb.conf.snapshot" || exit 2
cp "${EPC_CONF}" "${RUNDIR}/epc.conf.snapshot" || exit 2
for f in ue.log epc.log enb.log; do
  if [[ -f "$LOGS/$f" ]]; then cp -- "$LOGS/$f" "$RUNDIR/$f" || exit 2; fi
done
for f in ue_nas.pcap epc.pcap enb_s1ap.pcap; do
  if [[ -f "$CAPTURES/$f" ]]; then cp -- "$CAPTURES/$f" "$RUNDIR/$f" || exit 2; fi
done
# Archive the resulting NAS context, but SCRUB k_asme: stock srsUE writes the
# secret K_ASME into the private .ctxt file (see limitations.md).
if [ -f "${CTXT_FILE}" ]; then
  sed 's/^k_asme=.*/k_asme=<redacted-by-NASReplayLab>/' "${CTXT_FILE}" > "${RUNDIR}/ctxt.after.redacted" || exit 2
fi
# Keep the raw archive private and write a separate filtered copy.
if [[ -f "$RUNDIR/ue.log" ]]; then
  "$HERE/scrub_secrets.sh" "$RUNDIR/ue.log" > "$RUNDIR/ue.log.redacted" || exit 2
fi

{
  echo "test_id=${TEST_ID}"
  echo "git_commit=${GIT_COMMIT}"
  echo "attach_ok=${ATTACH_OK}"
  echo "os=$(uname -sr)"
  echo "date_utc=$(date -u +%FT%TZ)"
  echo "epc_conf=${EPC_CONF}"
  echo "enb_conf=${ENB_CONF}"
  echo "ue_conf=${UE_CONF}"
  echo "--- sha256 of captured evidence ---"
  for f in "${RUNDIR}"/*.pcap; do
    if [[ -f "$f" ]]; then sha256sum "$f" || exit 2; fi
  done
} > "${META}" || exit 2

echo "evidence: ${RUNDIR}"
[ "${ATTACH_OK}" = "1" ] && exit 0 || exit 1
