"""PR105 Hosted Synthetic Proof branch candidate, NOT installed in migrations/env.py.

The existing local B4 entry and 0009/0010 files are untouched. Future integration must
supply verified proof, a private helper stream and a live connection only after separate
approval. Here we expose the branch body for independent review; offline tests use fakes.
"""
from authorization import Hold, need
from targets import HostedSyntheticProof

def run_hosted_branch(*, context, connection, target_metadata, raw, key, target, lease,
                      source_sha, backend_sha256, phase, namespace, now, current_revision, proof_guard):
    """Invoke the existing Alembic context machinery, never direct upgrade/stamp.
    The verified CLI launcher must restrict the requested revision to this phase.
    current_revision is read by that launcher from the verified session, not from a grant.
    This callable has no command-line entry or database connection factory.
    """
    need(context.is_offline_mode() is False,"offline SQL generation not authorized")
    need((phase=="0009" and current_revision is None)
         or (phase=="0010" and current_revision=="0009_g01_unlink_lifecycle"),
         "wrong migration phase or pre-revision")
    need(type(proof_guard) is HostedSyntheticProof,"single-use helper guard required")
    proof_guard.verify_and_mark(connection,raw=raw,key=key,target=target,lease=lease,
                          source_sha=source_sha,backend_sha256=backend_sha256,
                          phase=phase,namespace=namespace,now=now)
    try:
        # Same transaction/metadata configuration as PR105 MySQL branch.
        context.configure(connection=connection,target_metadata=target_metadata,compare_type=True,
                          render_as_batch=False,transactional_ddl=False)
        with context.begin_transaction():
            context.run_migrations()
    finally:
        # Never leave the synthetic acceptance marker on a reused session.
        connection.info.pop("b4_3b2_synthetic",None)

def activate_live(*args,**kwargs):
    raise Hold("OFFLINE CANDIDATE ONLY; no Alembic CLI entry, live SQL or migration authorization")
