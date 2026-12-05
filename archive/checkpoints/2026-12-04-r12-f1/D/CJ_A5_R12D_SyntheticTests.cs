// Source candidate only. No real process, filesystem, Windows API or test entry point.
using System;
using System.IO;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Diagnostics;
using System.Collections.Generic;
using CoupleJudge.A5.R12C;

namespace CoupleJudge.A5.R12D
{
    internal static class SyntheticTests
    {
        private static readonly RunIds Ids = new RunIds(new Guid("10000000-0000-0000-0000-000000000001"), new Guid("20000000-0000-0000-0000-000000000002"), new Guid("30000000-0000-0000-0000-000000000003"));
        private static readonly DateTimeOffset Utc = new DateTimeOffset(2026, 12, 4, 0, 0, 0, TimeSpan.Zero);
        private static PipeCapture Pipe() => new PipeCapture(new byte[] { 1 }, true, false, null);
        private static Observation Good() => new Observation(EndKind.Exited, true, 123, 0, true, true, true, false, Pipe(), Pipe(), null);
        private static EvidenceObservation Evidence(string report = null, bool complete = true, bool bound = true)
        {
            // Synthetic minimal payload, not a full B diagnostic; D only validates selected C header fields.
            string json = "{\"schema\":\"" + EvidenceCodec.Schema + "\",\"reportId\":\"" + (report ?? Ids.ReportId.ToString("N")) + "\",\"scope\":\"SYNTHETIC_ONLY\",\"producerComplete\":true,\"captureComplete\":" + (complete ? "true" : "false") + ",\"blocked\":true,\"rootCauseProven\":false,\"primary\":{},\"cleanup\":[]}";
            var bytes = EvidenceCodec.Envelope(Encoding.UTF8.GetBytes(json));
            return new EvidenceObservation(new Receipt(Ids, PersistStatus.ReadbackVerified, PersistStage.Complete, true, true, true, "report-" + Ids.ReportId.ToString("N") + ".json", EvidenceCodec.Hash(bytes)), bytes, bound);
        }
        private static void Assert(bool ok, string id) { if (!ok) throw new InvalidOperationException(id); }
        private static void Block(string id, Observation o, EvidenceObservation e, bool journal = true)
        { var v = Decision.Evaluate(Ids, o, e, journal); Assert(!v.FurtherReviewEligible && v.ReleaseBlocked && v.PublicSummary == "RELEASE_BLOCKED", id); }
        internal static async Task RunAllAsync()
        {
            var g = Good(); var e = Evidence();
            Assert(Decision.Evaluate(Ids, g, e, true).FurtherReviewEligible && Decision.Evaluate(Ids, g, e, true).ReleaseBlocked, "D01");
            Block("D02", g with { ExitCode = 1 }, e);
            Block("D03", g with { ExitCode = null }, e);
            Block("D04", g with { End = EndKind.Timeout }, e);
            Block("D05", g with { End = EndKind.Cancelled }, e);
            Block("D06", g with { End = EndKind.StartUncertain }, e);
            Block("D07", g with { IdentityVerified = false }, e);
            Block("D08", g with { ContainmentVerified = false }, e);
            Block("D09", g with { TreeEmptyVerified = false }, e);
            Block("D10", g with { TerminationRequested = true }, e);
            Block("D11", g with { Stdout = Pipe() with { Eof = false } }, e);
            Block("D12", g with { Stderr = Pipe() with { Overflow = true } }, e);
            Block("D13", g with { Failure = "PRIVATE_SENTINEL" }, e);
            Block("D14", g, null);
            Block("D15", g, e with { PrivateChannelBound = false });
            Block("D16", g, e with { Receipt = e.Receipt with { Ids = Ids with { AttemptId = Guid.Empty } } });
            Block("D17", g, e with { Receipt = e.Receipt with { Status = PersistStatus.NotVerified } });
            Block("D18", g, e with { Receipt = e.Receipt with { Stage = PersistStage.Verify } });
            Block("D19", g, e with { Receipt = e.Receipt with { CaptureComplete = false } });
            Block("D20", g, e with { Receipt = e.Receipt with { PublishReturned = false } });
            Block("D21", g, e with { Receipt = e.Receipt with { FinalName = "foreign.json" } });
            Block("D22", g, e with { IndependentReadback = new byte[] { 1, 2 } });
            Block("D23", g, Evidence(Guid.Empty.ToString("N")));
            Block("D24", g, Evidence(complete: false));
            Block("D25", g, e, false);
            Assert(!new Limits(OutputBytes: 0).Valid && !(Ids with { RunId = Ids.ReportId }).Valid, "D26");
            var alarm = new TaskCompletionSource<EndKind>();
            var p = await Supervisor.DrainAsync(new MemoryStream(new byte[] { 1, 2, 3 }), 3, alarm, default);
            Assert(p.Eof && !p.Overflow && p.Prefix.Length == 3 && !alarm.Task.IsCompleted, "D27");
            alarm = new TaskCompletionSource<EndKind>();
            p = await Supervisor.DrainAsync(new MemoryStream(new byte[] { 1, 2, 3, 4 }), 3, alarm, default);
            Assert(!p.Eof && p.Overflow && p.Prefix.Length == 3 && alarm.Task.Result == EndKind.OutputLimit, "D28");
            alarm = new TaskCompletionSource<EndKind>();
            using var disposed = new MemoryStream(); disposed.Dispose();
            p = await Supervisor.DrainAsync(disposed, 3, alarm, default);
            Assert(p.Failure != null && alarm.Task.Result == EndKind.TransportFailure, "D29");
            var store = new MemoryJournal();
            Assert(OuterJournal.Save(Ids, g, null, Utc, store).Verified, "D30");
            Assert(!OuterJournal.Save(Ids, g, e, Utc, store).Verified && store.Count == 1, "D31");
            Assert(!OuterJournal.Save(Ids, g, e, Utc, new MemoryJournal { FailFlush = true }).Verified, "D32");
            Assert(!OuterJournal.Save(Ids, g, e, Utc, new MemoryJournal { Corrupt = true }).Verified, "D33");
            var json = Encoding.UTF8.GetString(OuterJournal.Encode(Ids, g with { Failure = "PRIVATE_SENTINEL" }, null, Utc));
            Assert(json.Contains("PRIVATE_SENTINEL") && json.Contains("\"cReceiptPresent\":false") && Decision.Evaluate(Ids, g, null, true).PublicSummary == "RELEASE_BLOCKED", "D34");
            var spec = new ProcessStartInfo(); var limits = new Limits(TimeoutMs: 5000);
            var boundary = new FakeBoundary();
            var o = await Supervisor.RunCoreAsync(Ids, limits, spec, "fake", boundary, default);
            Assert(Decision.ProcessOk(o) && boundary.Starts == 1 && o.Stdout.Prefix[0] == 1 && o.Stderr.Prefix[0] == 2, "D35");
            boundary = new FakeBoundary { ThrowStart = true };
            o = await Supervisor.RunCoreAsync(Ids, limits, spec, "fake", boundary, default);
            Assert(o.End == EndKind.StartUncertain && boundary.Recoveries == 1 && !Decision.ProcessOk(o), "D36");
            boundary = new FakeBoundary { Session = new FakeSession { Empty = false } };
            o = await Supervisor.RunCoreAsync(Ids, limits, spec, "fake", boundary, default);
            Assert(o.TerminationRequested && boundary.Session.Kills == 1 && !o.TreeEmptyVerified && !Decision.ProcessOk(o), "D37");
            boundary = new FakeBoundary { Session = new FakeSession { WaitForever = true } };
            o = await Supervisor.RunCoreAsync(Ids, new Limits(TimeoutMs: 20, CleanupMs: 5000), spec, "fake", boundary, default);
            Assert(o.End == EndKind.Timeout && o.TerminationRequested && !Decision.ProcessOk(o), "D38");
            using var cancelled = new CancellationTokenSource(); cancelled.Cancel(); boundary = new FakeBoundary();
            o = await Supervisor.RunCoreAsync(Ids, limits, spec, "fake", boundary, cancelled.Token);
            Assert(!o.StartAttempted && boundary.Starts == 0, "D39");
            boundary = new FakeBoundary { Session = new FakeSession { DisposeFails = true } };
            o = await Supervisor.RunCoreAsync(Ids, limits, spec, "fake", boundary, default);
            Assert(o.Failure != null && !Decision.ProcessOk(o), "D40");
            // Build() is intentionally not invoked; the pinned-image check reads only a memory stream.
            string syntheticRoot = Path.Combine(OperatingSystem.IsWindows() ? @"C:\" : "/", "CJ_R12D_SYNTHETIC_" + Ids.RunId.ToString("N"));
            var image = new byte[] { 3, 4, 5 };
            var imageSpec = new LaunchSpec(syntheticRoot, EvidenceCodec.Hash(image));
            Assert(imageSpec.CheckPinnedImage(new MemoryStream(image)), "D41");
            Assert(!imageSpec.CheckPinnedImage(new MemoryStream(new byte[] { 3, 4, 6 })), "D42");
            var final = Finalizer.Record(Ids, g, null, Utc, new MemoryJournal());
            Assert(final.Journal.Verified && !final.Decision.FurtherReviewEligible, "D43");
            Block("D44", g, e with { Receipt = e.Receipt with { PrivateFailure = "SIMULATED_FAILURE" } });
            final = Finalizer.Record(Ids, g, e, Utc, new MemoryJournal { FailFlush = true });
            Assert(!final.Journal.Verified && !final.Decision.FurtherReviewEligible, "D45");
        }
        private sealed class MemoryJournal : IOuterJournalStore
        {
            private readonly Dictionary<string, MemoryStream> files = new Dictionary<string, MemoryStream>();
            internal int Count => files.Count;
            internal bool FailFlush, Corrupt;
            public Stream CreateNew(string name) { var s = new MemoryStream(); files.Add(name, s); return s; }
            public void Flush(Stream s) { if (FailFlush) throw new IOException("SIMULATED"); }
            public Stream OpenRead(string name) { var b = files[name].ToArray(); if (Corrupt && b.Length > 0) b[0] ^= 1; return new MemoryStream(b); }
        }
        private sealed class FakeBoundary : IIsolatedProcessBoundary
        {
            internal int Starts, Recoveries; internal bool ThrowStart;
            internal FakeSession Session = new FakeSession();
            public Task<IProcessSession> StartContainedAsync(ProcessStartInfo spec, string hash, Limits limits, CancellationToken token)
            { Starts++; if (ThrowStart) throw new IOException("SIMULATED_START"); return Task.FromResult<IProcessSession>(Session); }
            public Task<bool> RecoverUncertainStartAsync(RunIds ids, CancellationToken token) { Recoveries++; return Task.FromResult(true); }
        }
        private sealed class FakeSession : IProcessSession
        {
            internal bool Empty = true, WaitForever, DisposeFails; internal int Kills;
            public int Pid => 123; public bool IdentityVerified => true; public bool ContainmentVerified => true;
            public Stream Stdout { get; } = new MemoryStream(new byte[] { 1 }); public Stream Stderr { get; } = new MemoryStream(new byte[] { 2 });
            public async Task<int> WaitForExitCodeAsync(CancellationToken token) { if (WaitForever) await Task.Delay(Timeout.Infinite, token); return 0; }
            public Task RequestTreeTerminationAsync(CancellationToken token) { Kills++; return Task.CompletedTask; }
            public Task<bool> VerifyTreeEmptyAsync(CancellationToken token) => Task.FromResult(Empty);
            public ValueTask DisposeAsync() { Stdout.Dispose(); Stderr.Dispose(); if (DisposeFails) throw new IOException("SIMULATED_DISPOSE"); return ValueTask.CompletedTask; }
        }
    }
}
