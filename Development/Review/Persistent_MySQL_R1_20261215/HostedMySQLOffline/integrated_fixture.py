"""Compose staged source and session evidence with the already gated Engine fixture."""
from authorization import Hold, need
from engine_lifecycle import Transcript, run_offline_engine
from source_staging import stage_source
from sql_session_capture import ReadOnlySessionCapture
from trusted_helper import phase_command

def run_staged_fixture(*, source, expected_source_sha256, transcript,
                       phase_receipt, query_factory, **inputs):
    """No live endpoint: Engine I/O is a transcript, SQL rows are injected fixtures.

    The staged byte snapshot goes to the existing recipe. The real local Helper
    proof paths remain unchanged; injected SQL evidence must agree with the
    already pinned synthetic phase receipt before it can progress.
    """
    try:
        need(type(transcript) is Transcript and not transcript.closed and transcript.pos==0
             and transcript.mutation_recipe is not None, "sealed fixture transcript required")
        payload=stage_source(source, expected_sha256=expected_source_sha256,
                             recipe=transcript.mutation_recipe)

        def verify_phase(target, phase, ipc):
            command=phase_command(target,phase)
            receipt=phase_receipt(target,phase,ipc)
            before,after=(ReadOnlySessionCapture().capture(target,phase,command,position,ipc,
                           query_factory(target,phase,position))
                          for position in ("before","after"))
            need(before["session"]==after["session"], "phase SQL session drift")
            from trusted_helper import bound_session
            need(all(observed==bound_session(target,receipt[position],ipc)
                     for position,observed in (("before",before),("after",after))),
                 "fixture SQL receipt drift")
            return receipt

        return run_offline_engine(transcript=transcript, phase_receipt=verify_phase,
                                  backend_bytes=payload,backend_sha256=expected_source_sha256,**inputs)
    except BaseException:
        if type(transcript) is Transcript:
            transcript.close()
        raise

def activate_live(*args, **kwargs):
    raise Hold("No live integrated Engine/SQL/CLI authority")
