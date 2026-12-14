"""Findings (BLS Req 15; merge stage S2.1): the rule registry and the findings ledger.

`rules` holds Req 15's rule registry and each stage's block effect. `ledger` holds
`ledger/finding` and `ledger/finding_policy`, which `bls-stats findings list|ack` read and
write.
"""
