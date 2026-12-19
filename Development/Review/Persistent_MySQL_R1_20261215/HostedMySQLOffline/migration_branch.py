"""PR105 Hosted Synthetic Proof branch candidate, NOT installed in migrations/env.py.

The existing local B4 entry and 0009/0010 files are untouched. Future integration must
supply verified proof, a private helper stream and a live connection only after separate
approval. The callable is disabled until that integration is reviewed and authorized.
"""
from authorization import Hold

def run_hosted_branch(*, context, connection, target_metadata, raw, key, target, lease,
                      source_sha, backend_sha256, phase, namespace, now, current_revision, proof_guard):
    """Block every caller until a trusted controller and exact CLI revision gate exist."""
    raise Hold("MIGRATION HOLD: trusted consumed capability and actual revision binding not integrated")

def activate_live(*args,**kwargs):
    raise Hold("OFFLINE CANDIDATE ONLY; no Alembic CLI entry, live SQL or migration authorization")
