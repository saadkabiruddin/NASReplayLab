# Architecture

The lab uses srsRAN 4G at base commit
`cc8f48a78464c4f1ac70201073279296caa827fd`. The original research checkout had local
changes in `srsepc/src/mme/s1ap_nas_transport.cc` and
`srsue/src/stack/upper/nas.cc`. A binary's base commit string alone cannot
identify whether those patches were built into it.

## Signaling path

The MME packs downlink NAS in S1AP. The eNodeB receives it over SCTP and places
the NAS payload in an RRC message. The UE receives RRC signaling over the
simulated radio and passes the NAS PDU to its NAS layer. Attach Accept can
arrive in S1AP Initial Context Setup. Uplink NAS follows the reverse path.

## Receiver evidence

In the protected-message path, UE `nas::write_pdu` calls
`nas_base::integrity_check` before dispatch. The check uses a candidate receive
COUNT reconstructed from local state and the received sequence number, and
compares the computed MAC with the received MAC. On success it records the
candidate COUNT. In T2 that update accounts for the observed 3 to 2 change
before the second handler invocation. The EMM Information handler advances
the receive counter during processing, so the logged transition describes
the integrity event rather than the final counter for the run.

T3's session-B log reports equal candidate and received counts in the MAC
comparison, followed by an integrity drop before dispatch. That trace establishes
the receiver's reason for the drop. The review did not independently recompute
the MAC or isolate all inputs that differed between the two sessions.

The UE's capture records protected downlink NAS after successful validation
and decryption in this path. Use the S1AP capture and UE log together when
checking delivery of a packet that failed integrity.
