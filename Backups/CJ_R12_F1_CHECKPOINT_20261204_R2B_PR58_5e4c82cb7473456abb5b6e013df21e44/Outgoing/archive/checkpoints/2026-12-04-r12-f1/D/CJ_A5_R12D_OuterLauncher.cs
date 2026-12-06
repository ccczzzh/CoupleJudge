// Source-only candidate. No Main, no installed OS boundary, no historical entry point.
using System;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using CoupleJudge.A5.R12C;

namespace CoupleJudge.A5.R12D
{
    internal enum EndKind { NotStarted, StartUncertain, Exited, Timeout, Cancelled, OutputLimit, TransportFailure, Unknown }
    internal sealed record RunIds(Guid RunId, Guid ReportId, Guid AttemptId)
    {
        internal bool Valid => RunId != Guid.Empty && ReportId != Guid.Empty && AttemptId != Guid.Empty &&
            RunId != ReportId && RunId != AttemptId && ReportId != AttemptId;
    }
    internal sealed record Limits(int TimeoutMs = 30000, int CleanupMs = 5000, int OutputBytes = 65536,
        long MemoryBytes = 268435456, int MaxProcesses = 4)
    {
        internal bool Valid => TimeoutMs >= 1 && TimeoutMs <= 120000 && CleanupMs >= 1 && CleanupMs <= 10000 &&
            OutputBytes >= 1 && OutputBytes <= 262144 && MemoryBytes >= 16777216 && MemoryBytes <= 536870912 && MaxProcesses >= 1 && MaxProcesses <= 4;
    }
    internal sealed record PipeCapture(byte[] Prefix, bool Eof, bool Overflow, string Failure);
    internal sealed record Observation(EndKind End, bool StartAttempted, int? Pid, int? ExitCode,
        bool IdentityVerified, bool ContainmentVerified, bool TreeEmptyVerified, bool TerminationRequested,
        PipeCapture Stdout, PipeCapture Stderr, string Failure, long? ElapsedMilliseconds = null);
    internal sealed record Receipt(RunIds Ids, PersistStatus Status, PersistStage Stage, bool CaptureComplete,
        bool PublishAttempted, bool PublishReturned, string FinalName, string ExpectedHash, string PrivateFailure = null, string PrivateCloseFailure = null);
    // Worker-side projection only; transport not implemented. A trusted private channel must bind to this run.
    internal static class WorkerReceipt
    {
        internal static Receipt From(RunIds ids, PersistenceResult result) => new Receipt(ids, result.Status, result.Stage,
            result.CaptureComplete, result.PublishAttempted, result.PublishReturned, result.FinalName, result.ExpectedEnvelopeSha256,
            Error(result.PrivateFailure), Error(result.PrivateCloseFailure));
        private static string Error(Exception e) => e == null ? null : e.GetType().FullName + ":0x" + unchecked((uint)e.HResult).ToString("X8");
    }
    internal sealed record EvidenceObservation(Receipt Receipt, byte[] IndependentReadback, bool PrivateChannelBound);
    internal sealed record Verdict(bool ProcessEligible, bool EvidenceEligible, bool FurtherReviewEligible, string Reason)
    {
        internal bool ReleaseBlocked => true;
        internal string PublicSummary => "RELEASE_BLOCKED";
    }
    internal static class Decision
    {
        private static bool PipeOk(PipeCapture p) => p != null && p.Prefix != null && p.Eof && !p.Overflow && p.Failure == null;
        internal static bool ProcessOk(Observation o) => o != null && o.End == EndKind.Exited && o.StartAttempted &&
            o.Pid > 0 && o.ExitCode == 0 && o.IdentityVerified && o.ContainmentVerified && o.TreeEmptyVerified &&
            !o.TerminationRequested && o.Failure == null && PipeOk(o.Stdout) && PipeOk(o.Stderr);
        internal static bool EvidenceOk(RunIds ids, EvidenceObservation e)
        {
            if (ids == null || !ids.Valid || e == null || !e.PrivateChannelBound || e.Receipt == null) return false;
            var r = e.Receipt;
            if (r.Ids != ids || r.Status != PersistStatus.ReadbackVerified || r.Stage != PersistStage.Complete ||
                r.PrivateFailure != null || r.PrivateCloseFailure != null || !r.CaptureComplete || !r.PublishAttempted || !r.PublishReturned || r.FinalName != "report-" + ids.ReportId.ToString("N") + ".json" ||
                r.ExpectedHash == null || r.ExpectedHash.Length != 64 || !EvidenceCodec.VerifyEnvelope(e.IndependentReadback, r.ExpectedHash)) return false;
            try
            {
                using var outer = JsonDocument.Parse(e.IndependentReadback);
                using var doc = JsonDocument.Parse(Convert.FromBase64String(outer.RootElement.GetProperty("payloadBase64").GetString()));
                var p = doc.RootElement;
                if (p.ValueKind != JsonValueKind.Object) return false;
                var seen = new System.Collections.Generic.HashSet<string>(StringComparer.Ordinal);
                foreach (var prop in p.EnumerateObject()) if (!seen.Add(prop.Name)) return false;
                return p.GetProperty("schema").GetString() == EvidenceCodec.Schema && p.GetProperty("reportId").GetString() == ids.ReportId.ToString("N") &&
                    p.GetProperty("scope").GetString() == "SYNTHETIC_ONLY" && p.GetProperty("producerComplete").GetBoolean() &&
                    p.GetProperty("captureComplete").GetBoolean() && p.GetProperty("blocked").GetBoolean() && !p.GetProperty("rootCauseProven").GetBoolean() &&
                    p.GetProperty("primary").ValueKind == JsonValueKind.Object && p.GetProperty("cleanup").ValueKind == JsonValueKind.Array;
            }
            catch (Exception ex) when (ex is JsonException || ex is InvalidOperationException || ex is FormatException || ex is System.Collections.Generic.KeyNotFoundException || ex is ArgumentException) { return false; }
        }
        internal static Verdict Evaluate(RunIds ids, Observation o, EvidenceObservation e, bool outerJournalVerified)
        {
            bool p = ProcessOk(o), c = EvidenceOk(ids, e);
            return new Verdict(p, c, p && c && outerJournalVerified,
                !p ? "PROCESS_NOT_VERIFIED" : !c ? "C_EVIDENCE_NOT_VERIFIED" : !outerJournalVerified ? "OUTER_EVIDENCE_NOT_VERIFIED" : "REVIEW_ONLY");
        }
    }
    // Boundary owns stable process identity, restricted token/filesystem, no breakaway, job and memory limits,
    // start deadline and recovery of partially started processes. No concrete boundary provided or authorized.
    internal interface IIsolatedProcessBoundary
    {
        Task<IProcessSession> StartContainedAsync(ProcessStartInfo spec, string expectedSha256, Limits limits, CancellationToken token);
        Task<bool> RecoverUncertainStartAsync(RunIds ids, CancellationToken token);
    }
    internal interface IProcessSession : IAsyncDisposable
    {
        int Pid { get; }
        bool IdentityVerified { get; }
        bool ContainmentVerified { get; }
        Stream Stdout { get; }
        Stream Stderr { get; }
        Task<int> WaitForExitCodeAsync(CancellationToken token);
        Task RequestTreeTerminationAsync(CancellationToken token);
        Task<bool> VerifyTreeEmptyAsync(CancellationToken token);
    }
    internal static class Supervisor
    {
        private static bool Recoverable(Exception e) => !(e is OutOfMemoryException || e is StackOverflowException || e is AccessViolationException);
        private static string Failure(Exception e) => e.GetType().FullName + ":0x" + unchecked((uint)e.HResult).ToString("X8");
        private static PipeCapture Missing() => new PipeCapture(Array.Empty<byte>(), false, false, "NOT_CAPTURED");
        internal static async Task<PipeCapture> DrainAsync(Stream pipe, int cap, TaskCompletionSource<EndKind> alarm, CancellationToken token)
        {
            if (cap < 1 || cap > 262144) throw new ArgumentOutOfRangeException(nameof(cap));
            using var prefix = new MemoryStream(); var buf = new byte[4096];
            try
            {
                while (true)
                {
                    int n = await pipe.ReadAsync(buf.AsMemory(), token).ConfigureAwait(false);
                    if (n == 0) return new PipeCapture(prefix.ToArray(), true, false, null);
                    if (n < 0 || n > buf.Length) throw new IOException("INVALID_READ");
                    int keep = Math.Min(n, cap - (int)prefix.Length);
                    prefix.Write(buf, 0, keep);
                    if (keep != n) { alarm.TrySetResult(EndKind.OutputLimit); return new PipeCapture(prefix.ToArray(), false, true, null); }
                }
            }
            catch (Exception e) when (Recoverable(e)) { alarm.TrySetResult(EndKind.TransportFailure); return new PipeCapture(prefix.ToArray(), false, false, Failure(e)); }
        }
        private static void Observe(Task t) { if (t != null) _ = t.ContinueWith(x => { _ = x.Exception; }, TaskContinuationOptions.OnlyOnFaulted | TaskContinuationOptions.ExecuteSynchronously); }
        // Explicitly requires a future authorized boundary; no default provider and no caller-selected command line.
        internal static async Task<Observation> RunAsync(RunIds ids, Limits limits, LaunchSpec spec,
            IIsolatedProcessBoundary boundary, CancellationToken cancel)
        {
            if (ids == null || !ids.Valid || limits == null || !limits.Valid || spec == null || boundary == null || cancel.IsCancellationRequested)
                return new Observation(EndKind.NotStarted, false, null, null, false, false, false, false, Missing(), Missing(), "PRECHECK_BLOCKED");
            ProcessStartInfo psi;
            try { psi = spec.Build(ids); }
            catch (Exception e) when (Recoverable(e)) { return new Observation(EndKind.NotStarted, false, null, null, false, false, false, false, Missing(), Missing(), Failure(e)); }
            return await RunCoreAsync(ids, limits, psi, spec.ExpectedSha256, boundary, cancel).ConfigureAwait(false);
        }
        // Synthetic in-memory test seam; no concrete OS boundary supplied.
        internal static async Task<Observation> RunCoreAsync(RunIds ids, Limits limits, ProcessStartInfo psi, string expectedHash, IIsolatedProcessBoundary boundary, CancellationToken cancel)
        {
            if (ids == null || !ids.Valid || limits == null || !limits.Valid || psi == null || boundary == null || cancel.IsCancellationRequested)
                return new Observation(EndKind.NotStarted, false, null, null, false, false, false, false, Missing(), Missing(), "PRECHECK_BLOCKED");
            var stopwatch = Stopwatch.StartNew();
            using var deadline = new CancellationTokenSource(limits.TimeoutMs);
            using var runToken = CancellationTokenSource.CreateLinkedTokenSource(cancel, deadline.Token);
            var token = runToken.Token;
            IProcessSession session = null; Task<IProcessSession> start = null;
            Task<PipeCapture> stdout = null, stderr = null; Task<int> exit = null;
            var alarm = new TaskCompletionSource<EndKind>(TaskCreationOptions.RunContinuationsAsynchronously);
            EndKind end = EndKind.StartUncertain; int? pid = null, code = null;
            bool identity = false, contained = false, empty = false, terminate = false, attempted = false;
            Task combined = null;
            string failure = null;
            try
            {
                token.ThrowIfCancellationRequested();
                attempted = true;
                start = boundary.StartContainedAsync(psi, expectedHash, limits, token);
                session = await start.WaitAsync(token).ConfigureAwait(false);
                if (session == null) throw new IOException("NO_SESSION");
                pid = session.Pid; identity = session.IdentityVerified; contained = session.ContainmentVerified;
                if (pid <= 0 || !identity || !contained) throw new IOException("UNVERIFIED_SESSION");
                stdout = DrainAsync(session.Stdout, limits.OutputBytes, alarm, token);
                stderr = DrainAsync(session.Stderr, limits.OutputBytes, alarm, token);
                exit = session.WaitForExitCodeAsync(token);
                combined = Task.WhenAll((Task)stdout, stderr, exit);
                var first = await Task.WhenAny(combined, alarm.Task).WaitAsync(token).ConfigureAwait(false);
                if (first == alarm.Task) end = await alarm.Task.ConfigureAwait(false);
                else { await combined.ConfigureAwait(false); end = alarm.Task.IsCompletedSuccessfully ? alarm.Task.Result : EndKind.Exited; }
                Observe(combined);
                if (exit.IsCompletedSuccessfully) code = exit.Result;
                if (token.IsCancellationRequested) end = cancel.IsCancellationRequested ? EndKind.Cancelled : EndKind.Timeout;
                if (end == EndKind.Exited) empty = await session.VerifyTreeEmptyAsync(token).WaitAsync(token).ConfigureAwait(false);
            }
            catch (Exception e) when (Recoverable(e))
            {
                failure = Failure(e); end = session == null ? EndKind.StartUncertain : cancel.IsCancellationRequested ? EndKind.Cancelled : deadline.IsCancellationRequested ? EndKind.Timeout : EndKind.TransportFailure;
            }
            finally
            {
                using var cleanup = new CancellationTokenSource(limits.CleanupMs);
                if (session == null && attempted)
                {
                    // Recovery is boundary-owned; a late successful Start must not escape the boundary.
                    try { empty = await boundary.RecoverUncertainStartAsync(ids, cleanup.Token).WaitAsync(cleanup.Token).ConfigureAwait(false); }
                    catch (Exception e) when (Recoverable(e)) { failure = (failure ?? "") + "|RECOVERY:" + Failure(e); }
                    Observe(start);
                }
                if (session != null)
                {
                    if (end != EndKind.Exited || !empty)
                    {
                        terminate = true; empty = false;
                        try { await session.RequestTreeTerminationAsync(cleanup.Token).WaitAsync(cleanup.Token).ConfigureAwait(false);
                            empty = await session.VerifyTreeEmptyAsync(cleanup.Token).WaitAsync(cleanup.Token).ConfigureAwait(false); }
                        catch (Exception e) when (Recoverable(e)) { failure = (failure ?? "") + "|TERMINATION:" + Failure(e); }
                    }
                    try { runToken.Cancel(); } catch (Exception e) when (Recoverable(e)) { failure = (failure ?? "") + "|CANCEL:" + Failure(e); }
                    try { await session.DisposeAsync().AsTask().WaitAsync(cleanup.Token).ConfigureAwait(false); }
                    catch (Exception e) when (Recoverable(e)) { failure = (failure ?? "") + "|DISPOSE:" + Failure(e); }
                }
                Observe(stdout); Observe(stderr); Observe(exit); Observe(combined);
            }
            if (exit != null && exit.IsCompletedSuccessfully) code = exit.Result;
            if (end == EndKind.Exited && cancel.IsCancellationRequested) end = EndKind.Cancelled;
            if (end == EndKind.Exited && deadline.IsCancellationRequested) end = EndKind.Timeout;
            return new Observation(end, attempted, pid, code, identity, contained, empty, terminate,
                stdout != null && stdout.IsCompletedSuccessfully ? stdout.Result : Missing(),
                stderr != null && stderr.IsCompletedSuccessfully ? stderr.Result : Missing(), failure, stopwatch.ElapsedMilliseconds);
        }
    }
}
