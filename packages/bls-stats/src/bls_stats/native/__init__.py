"""The native parse: archived vintages to tagged, in-scope rows (BLS Reqs 3–6; merge stage S2.1).

`tags` holds the closed vocabularies and loads the per-program code→tag tables; `labstat` and
`qcew` parse a program's data files; `parse` opens one archived vintage, parses it and runs the
closed-vocabulary and `own_code` checks. Nothing here writes a store table: the native change
log is stage S2.2's.
"""
