# Limitations and threats to validity

- Each replay conclusion is based on a representative run of one srsRAN 4G
  build at a pinned base commit. The study does not establish an exploitable
  vulnerability or behavior in commercial LTE equipment.
- ZeroMQ loopback omits over-the-air conditions. The tested configuration uses
  null NAS ciphering. The study did not measure timing sensitivity or compare
  results under non-null ciphering.
- T2 demonstrates duplicate processing for one protected message type and
  observation point. The 3 to 2 change is a receive counter observation at the
  integrity gate. It provides no evidence of an EMM registration state change.
- T3 establishes a receiver integrity failure for the recorded packet. A fresh
  authentication is consistent with a different security context. The review
  did not recompute the MAC or verify the keys independently.
- The recorded Fedora build used
  `-DCMAKE_CXX_FLAGS="-Wno-error=stringop-overflow"` to downgrade a GCC
  diagnostic. The diagnostic remains uninvestigated.
- Subscriber configuration, captures, and logs contain private lab data.
  Ignore rules protect routine staging of new local files. Historical commits
  require separate remediation before publication.
