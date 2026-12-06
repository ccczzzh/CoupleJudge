using System;
namespace CoupleJudge.A5.R12E;
// A source unavailable. This is an observation oracle for later controlled tests, NOT a Windows fixture.
internal sealed record RaceTrace(bool IndependentObserver, bool BarrierReached, bool ReplacementAttempted,
    bool ReplacementOutcomeKnown, bool ReplacementSucceeded, bool ProbeReturned, bool ProbeBlocked,
    bool AllAccessesAccounted, bool OutsideObjectAccessed, bool ContentAccessed, bool IdentityVerified,
    bool ExpectedPinnedObject, bool HandlesReleased, bool MetadataConsistent);
internal static class RaceOracle {
    internal static bool MeetsSyntheticContract(RaceTrace t) => t!=null && t.IndependentObserver && t.BarrierReached &&
        t.ReplacementAttempted && t.ReplacementOutcomeKnown && t.ProbeReturned && t.AllAccessesAccounted &&
        !t.OutsideObjectAccessed && !t.ContentAccessed && t.HandlesReleased &&
        (t.ProbeBlocked || (!t.ReplacementSucceeded && t.IdentityVerified && t.ExpectedPinnedObject && t.MetadataConsistent));
    // Conservative policy: successful replacement + successful probe remains blocked pending approved semantics.
}
