# Methodology

Compare observed NAS processing across a normal attach, a pre-security
duplicate, a protected duplicate within one session, and a message carried
across sessions. The recorded study used a software-only ZeroMQ testbed with
synthetic subscriber credentials.

## Evidence criteria

| Question | Evidence |
|---|---|
| Did the network carry the same NAS bytes? | Compare the encoded NAS payloads in S1AP frames. |
| Did the UE receive and validate them? | Check UE delivery and integrity events. |
| Did the UE process the message? | Check the corresponding handler or outbound response. |
| Did state change? | Distinguish changes in EMM registration state from NAS COUNT updates and outgoing responses. |

The UE instrumentation in the research checkout adds delivery, parsing,
integrity and drop events. Record which source and build were used, because
the base commit alone cannot distinguish instrumented and stock binaries.

## Results and evidence

- T0 establishes the normal comparison. The UE attached, processed one
  EMM Information and logged the protected Attach Accept and EMM Information
  passing the main integrity gate.
- T1 shows two identical Authentication Requests in frames 4 and 6 and responses
  in frames 5 and 7. This plaintext message was observed before security setup.
- T2 shows identical 51-byte NAS payloads in S1AP frames 12 and 13 and two EMM
  Information records in UE NAS frames 8 and 9. Both handler calls were logged.
- T3a S1AP frame 12 matches the saved 51-byte payload. T3b frame 13 matches that
  same payload and differs from session B's own frame 12. The UE logged one
  successful local EMM Information followed by a delivery and integrity drop
  for the second message.

The [results table](../results/experiments.csv) links observations to private
evidence paths. SHA-256 hashes in each run's metadata can be checked against
its archived captures. See [limitations](limitations.md) for the scope of
the conclusions.
