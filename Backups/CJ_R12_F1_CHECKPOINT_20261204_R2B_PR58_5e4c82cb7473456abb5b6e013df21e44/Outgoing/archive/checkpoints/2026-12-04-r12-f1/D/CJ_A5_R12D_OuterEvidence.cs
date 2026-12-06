using System;
using System.IO;
using System.Text.Json;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using CoupleJudge.A5.R12C;

namespace CoupleJudge.A5.R12D
{
    // Independent of C serialization/persistence; C failure is a fact, not a fabricated C diagnostic.
    internal interface IOuterJournalStore
    {
        Stream CreateNew(string basename);
        void Flush(Stream stream);
        Stream OpenRead(string basename);
    }
    internal sealed record JournalResult(bool Verified, string Stage, string ExpectedHash, string PrivateFailure);
    internal static class OuterJournal
    {
        private static bool Recoverable(Exception e) => !(e is OutOfMemoryException || e is StackOverflowException || e is AccessViolationException);
        private static string Error(Exception e) => e.GetType().FullName + ":0x" + unchecked((uint)e.HResult).ToString("X8");
        private static void Pipe(Utf8JsonWriter w, string name, PipeCapture p)
        {
            w.WritePropertyName(name); if (p == null) { w.WriteNullValue(); return; }
            if (p.Prefix == null || p.Prefix.Length > 262144 || (p.Failure?.Length ?? 0) > 4096) throw new InvalidDataException("PIPE_LIMIT");
            w.WriteStartObject(); w.WriteBase64String("prefix", p.Prefix); w.WriteBoolean("eof", p.Eof); w.WriteBoolean("overflow", p.Overflow);
            w.WriteString("failure", p.Failure); w.WriteEndObject();
        }
        internal static byte[] Encode(RunIds ids, Observation o, EvidenceObservation evidence, DateTimeOffset utc)
        {
            if (ids == null || !ids.Valid || o == null || utc.Offset != TimeSpan.Zero || (o.Failure?.Length ?? 0) > 4096) throw new ArgumentException("INVALID_OUTER_INPUT");
            using var ms = new MemoryStream(); using (var w = new Utf8JsonWriter(ms))
            {
                w.WriteStartObject(); w.WriteString("schema", "CJ.A5.R12D.OuterJournal.v1"); w.WriteString("scope", "SYNTHETIC_ONLY");
                w.WriteString("runId", ids.RunId.ToString("N")); w.WriteString("reportId", ids.ReportId.ToString("N")); w.WriteString("attemptId", ids.AttemptId.ToString("N"));
                w.WriteString("utc", utc.ToString("O", System.Globalization.CultureInfo.InvariantCulture));
                w.WriteString("end", o.End.ToString()); w.WriteBoolean("startAttempted", o.StartAttempted);
                w.WritePropertyName("pid"); if (o.Pid.HasValue) w.WriteNumberValue(o.Pid.Value); else w.WriteNullValue();
                w.WritePropertyName("exitCode"); if (o.ExitCode.HasValue) w.WriteNumberValue(o.ExitCode.Value); else w.WriteNullValue();
                w.WritePropertyName("elapsedMs"); if (o.ElapsedMilliseconds.HasValue) w.WriteNumberValue(o.ElapsedMilliseconds.Value); else w.WriteNullValue();
                w.WriteBoolean("identityVerified", o.IdentityVerified); w.WriteBoolean("containmentVerified", o.ContainmentVerified);
                w.WriteBoolean("treeEmptyVerified", o.TreeEmptyVerified); w.WriteBoolean("terminationRequested", o.TerminationRequested);
                w.WriteString("failure", o.Failure); Pipe(w, "stdout", o.Stdout); Pipe(w, "stderr", o.Stderr);
                w.WriteBoolean("cReceiptPresent", evidence?.Receipt != null); w.WriteBoolean("cChannelBound", evidence?.PrivateChannelBound == true);
                w.WriteBoolean("cEvidenceEligible", Decision.EvidenceOk(ids, evidence));
                var r = evidence?.Receipt;
                w.WritePropertyName("cReceipt");
                if (r == null) w.WriteNullValue(); else
                {
                    if ((r.FinalName?.Length ?? 0) > 256 || (r.ExpectedHash?.Length ?? 0) > 128 || (r.PrivateFailure?.Length ?? 0) > 4096 || (r.PrivateCloseFailure?.Length ?? 0) > 4096) throw new InvalidDataException("RECEIPT_LIMIT");
                    w.WriteStartObject(); w.WriteString("runId", r.Ids?.RunId.ToString("N")); w.WriteString("reportId", r.Ids?.ReportId.ToString("N")); w.WriteString("attemptId", r.Ids?.AttemptId.ToString("N"));
                    w.WriteString("status", r.Status.ToString()); w.WriteString("stage", r.Stage.ToString()); w.WriteBoolean("captureComplete", r.CaptureComplete);
                    w.WriteBoolean("publishAttempted", r.PublishAttempted); w.WriteBoolean("publishReturned", r.PublishReturned); w.WriteString("finalName", r.FinalName); w.WriteString("expectedHash", r.ExpectedHash); w.WriteString("privateFailure", r.PrivateFailure); w.WriteString("privateCloseFailure", r.PrivateCloseFailure); w.WriteEndObject();
                }
                w.WriteBoolean("releaseBlocked", true); w.WriteEndObject(); w.Flush();
            }
            if (ms.Length > 1024 * 1024) throw new InvalidDataException("JOURNAL_LIMIT"); return ms.ToArray();
        }
        // No overwriting, retries, deletion, or cleanup of failed/partial journal. No durability claim.
        internal static JournalResult Save(RunIds ids, Observation o, EvidenceObservation e, DateTimeOffset utc, IOuterJournalStore store)
        {
            string stage = "ENCODE", hash = null, error = null; Stream stream = null;
            try
            {
                byte[] bytes = Encode(ids, o, e, utc); hash = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
                string name = "outer-" + ids.RunId.ToString("N") + "-" + ids.AttemptId.ToString("N") + ".json";
                stage = "CREATE"; stream = store.CreateNew(name); stage = "WRITE"; stream.Write(bytes);
                stage = "FLUSH"; store.Flush(stream); stage = "CLOSE"; var first = stream; stream = null; first.Dispose();
                stage = "OPEN_READBACK"; stream = store.OpenRead(name); stage = "READBACK";
                byte[] actual = new byte[bytes.Length]; stream.ReadExactly(actual);
                if (stream.ReadByte() != -1 || !CryptographicOperations.FixedTimeEquals(actual, bytes)) throw new InvalidDataException("JOURNAL_MISMATCH");
                stage = "CLOSE_READBACK"; var second = stream; stream = null; second.Dispose();
                return new JournalResult(true, "READBACK_VERIFIED", hash, null);
            }
            catch (Exception ex) when (Recoverable(ex)) { error = Error(ex); }
            finally { if (stream != null) try { stream.Dispose(); } catch (Exception ex) when (Recoverable(ex)) { error = (error ?? "") + "|CLOSE:" + Error(ex); } }
            return new JournalResult(false, stage, hash, error);
        }
    }
    internal sealed record FinalObservation(JournalResult Journal, Verdict Decision);
    internal static class Finalizer
    {
        // Run even when C receipt is missing. Caller must supply exclusive stable snapshots and private store.
        internal static FinalObservation Record(RunIds ids, Observation o, EvidenceObservation e, DateTimeOffset utc, IOuterJournalStore store)
        {
            var journal = OuterJournal.Save(ids, o, e, utc, store);
            return new FinalObservation(journal, Decision.Evaluate(ids, o, e, journal.Verified));
        }
    }
    // Only a freshly provisioned, separately ACL-isolated trusted root. No directory creation or ACL mutation.
    // Advisory path checks, not a containment proof. No production caller supplied.
    internal sealed class SyntheticOuterJournalStore : IOuterJournalStore
    {
        private readonly string root;
        internal SyntheticOuterJournalStore(string path)
        {
            if (path == null || !Path.IsPathFullyQualified(path)) throw new ArgumentException("ABSOLUTE_ROOT_REQUIRED");
            root = Path.TrimEndingDirectorySeparator(Path.GetFullPath(path));
            if (OperatingSystem.IsWindows() && !Regex.IsMatch(root, @"\A[A-EG-Z]:\\", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)) throw new ArgumentException("LOCAL_NON_F_ROOT_REQUIRED");
            if (!Regex.IsMatch(Path.GetFileName(root), @"\ACJ_R12D_OUTER_[0-9a-f]{32}\z")) throw new ArgumentException("OUTER_ROOT_REQUIRED");
        }
        private string Child(string name)
        {
            if (name == null || !Regex.IsMatch(name, @"\Aouter-[0-9a-f]{32}-[0-9a-f]{32}\.json\z")) throw new ArgumentException("INVALID_NAME");
            if ((File.GetAttributes(root) & (FileAttributes.Directory | FileAttributes.ReparsePoint)) != FileAttributes.Directory) throw new IOException("ROOT_TYPE");
            return Path.Combine(root, name);
        }
        public Stream CreateNew(string name) => new FileStream(Child(name), FileMode.CreateNew, FileAccess.Write, FileShare.None);
        public void Flush(Stream stream) => ((FileStream)stream).Flush(true);
        public Stream OpenRead(string name) => new FileStream(Child(name), FileMode.Open, FileAccess.Read, FileShare.Read);
    }
}
