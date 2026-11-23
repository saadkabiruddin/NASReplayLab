#!/usr/bin/env bash
# Shared paths for the runner. Source from Bash.
export LAB_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export SRS_ROOT="${SRS_ROOT:-$(dirname "$LAB_ROOT")/srsRAN_4G}"
export CONFIGS="${LAB_ROOT}/configs"
export CAPTURES="${LAB_ROOT}/captures"
export LOGS="${LAB_ROOT}/logs"
export RESULTS="${LAB_ROOT}/results"

# The recorded Fedora build installed its RF library under /usr/local/lib64.
export LD_LIBRARY_PATH="/usr/local/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
_build="${SRS_ROOT}/build"
export SRSEPC="${SRSEPC:-${_build}/srsepc/src/srsepc}"
export SRSENB="${SRSENB:-${_build}/srsenb/src/srsenb}"
export SRSUE="${SRSUE:-${_build}/srsue/src/srsue}"

GIT_COMMIT="$(git -C "$SRS_ROOT" rev-parse HEAD)" || return 1
export GIT_COMMIT
