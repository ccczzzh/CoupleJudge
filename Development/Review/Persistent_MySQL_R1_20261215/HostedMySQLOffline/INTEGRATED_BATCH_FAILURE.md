# Integration failure recorded before correction or retest
Initial 2/3 tests passed; positive integrated case stopped during phase 0009
on offline SQL capture Hold. Existing PR143 local IPC supplies a positive
integer helper_start; the step 8 standalone fixture used a string and
rejected the existing real local IPC interface. No Engine network,
database calls, migration or production writes occurred. Preserve the
original output. Candidate change is limited to matching the existing
typed IPC contract and replacing the affected fixture field.
