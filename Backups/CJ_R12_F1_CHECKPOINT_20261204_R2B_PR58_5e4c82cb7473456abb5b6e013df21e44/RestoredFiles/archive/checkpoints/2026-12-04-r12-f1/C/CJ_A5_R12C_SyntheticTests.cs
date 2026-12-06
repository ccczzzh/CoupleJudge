// In-memory synthetic fixtures only. No entry point; not executed in this phase.
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Text.Json;
using CoupleJudge.A5.R12B;

namespace CoupleJudge.A5.R12C
{
    internal static class SyntheticTests
    {
        private static readonly Guid Id = Guid.Parse("11111111-1111-1111-1111-111111111111");
        private static readonly Guid Attempt = Guid.Parse("22222222-2222-2222-2222-222222222222");
        private static readonly DateTimeOffset Time = new DateTimeOffset(2026, 12, 4, 0, 0, 0, TimeSpan.Zero);
        private static DiagnosticResult Diagnostic(string name = "SYNTHETIC_SECRET", Exception e = null, uint bits = 5)
            => DiagnosticEngine.Classify(new FailureContext(FailureStage.ComponentOpen, ComponentRole.Terminal, 1, name, "synthetic-operation"),
                new RawCode(CodeDomain.Win32, bits, "synthetic-origin"), null, null, e);
        private static EvidenceInput Input(DiagnosticResult primary = null, bool complete = true, params DiagnosticResult[] cleanup)
            => new EvidenceInput(Id, Time, primary ?? Diagnostic(), cleanup, complete);
        private static void Assert(bool x) { if (!x) throw new Exception("SYNTHETIC_ASSERTION_FAILED"); }
        private static void Throws(Action a) { bool caught = false; try { a(); } catch (ArgumentException) { caught = true; } Assert(caught); }
        private static JsonDocument Payload(EvidenceInput i) => JsonDocument.Parse(EvidenceCodec.Payload(i));
        private static PersistenceResult Save(FakeStore s, EvidenceInput i = null, Guid? attempt = null)
            => EvidencePersistence.Save(i ?? Input(), attempt ?? Attempt, s);
        private sealed class FakeStore : IEvidenceStore
        {
            internal readonly Dictionary<string, byte[]> Files = new Dictionary<string, byte[]>();
            internal string Fault;
            internal bool AlsoCloseFault;
            internal int Creates, Publishes, Reads;
            internal byte[] ReadOverride;
            public Stream CreateNew(string name)
            {
                Creates++; if (Fault == "create" || Files.ContainsKey(name)) throw new IOException("create failure");
                Files.Add(name, Array.Empty<byte>());
                return new FakeStream(this, name, false, null);
            }
            public void FlushToDisk(Stream s) { if (Fault == "flush") throw new IOException("flush failure"); }
            public void PublishNoReplace(string t, string f)
            {
                Publishes++;
                if (Fault == "publish" || Files.ContainsKey(f)) throw new IOException("publish failure");
                Files.Add(f, Files[t]); Files.Remove(t);
                if (Fault == "publishAfter") throw new IOException("publish outcome uncertain");
            }
            public Stream OpenRead(string name)
            {
                Reads++; if (Fault == "openRead") throw new IOException("open failure");
                return new FakeStream(this, name, true, ReadOverride ?? Files[name]);
            }
        }
        private sealed class FakeStream : MemoryStream
        {
            private readonly FakeStore s; private readonly string name; private readonly bool reading;
            internal FakeStream(FakeStore store, string n, bool r, byte[] data) { s = store; name = n; reading = r; if (r) { base.Write(data, 0, data.Length); Position = 0; } }
            public override void Write(byte[] buffer, int offset, int count)
            {
                int n = s.Fault == "write" ? count / 2 : count;
                base.Write(buffer, offset, n); s.Files[name] = ToArray();
                if (s.Fault == "write") throw new IOException("partial write");
            }
            public override int Read(byte[] buffer, int offset, int count)
            {
                if (s.Fault == "read") throw new IOException("read failure");
                return base.Read(buffer, offset, s.Fault == "shortChunks" ? Math.Min(7, count) : count);
            }
            protected override void Dispose(bool disposing)
            {
                base.Dispose(disposing);
                if (disposing && (s.AlsoCloseFault || s.Fault == (reading ? "closeRead" : "closeWrite"))) throw new IOException("close failure");
            }
        }
        private static void Failure(string fault, PersistStage stage, bool publish, bool returned)
        {
            var s = new FakeStore { Fault = fault }; var r = Save(s);
            Assert(r.Status == PersistStatus.NotVerified && r.Stage == stage && r.Blocked && r.PrivateFailure != null && r.PublishAttempted == publish && r.PublishReturned == returned);
            if (!publish) Assert(s.Publishes == 0 && s.Reads == 0);
        }
        private static byte[] ValidEnvelope() => EvidenceCodec.Envelope(EvidenceCodec.Payload(Input()));
        private static void Tamper(string property, string replacement)
        {
            using var j = JsonDocument.Parse(ValidEnvelope());
            var old = j.RootElement.GetProperty(property).GetString();
            var s = Encoding.UTF8.GetString(ValidEnvelope()).Replace(old, replacement, StringComparison.Ordinal);
            Assert(!EvidenceCodec.VerifyEnvelope(Encoding.UTF8.GetBytes(s)));
        }
        // Test registration only. No Main, no automatic execution. Caller must obtain authorization.
        internal static IReadOnlyDictionary<string, Action> Cases() => new Dictionary<string, Action>
        {
            ["C01"] = () => { var i = Input(); Assert(EvidenceCodec.Payload(i).AsSpan().SequenceEqual(EvidenceCodec.Payload(i))); },
            ["C02"] = () => { var b = ValidEnvelope(); Assert(EvidenceCodec.VerifyEnvelope(b, EvidenceCodec.Hash(b))); },
            ["C03"] = () => Tamper("payloadSha256", new string('0', 64)),
            ["C04"] = () => Tamper("payloadBase64", "!!!!"),
            ["C05"] = () => Assert(!EvidenceCodec.VerifyEnvelope(ValidEnvelope(), new string('0', 64))),
            ["C06"] = () => { var s = Encoding.UTF8.GetString(ValidEnvelope()); Assert(!EvidenceCodec.VerifyEnvelope(Encoding.UTF8.GetBytes(s.Insert(1, "\"schema\":\"duplicate\",")))); },
            ["C07"] = () => { var s = Encoding.UTF8.GetString(ValidEnvelope()); Assert(!EvidenceCodec.VerifyEnvelope(Encoding.UTF8.GetBytes(s.Insert(1, "\"extra\":\"x\",")))); },
            ["C08"] = () => { using var j = Payload(Input(Diagnostic(bits: 0xFFFFFFFF))); var c = j.RootElement.GetProperty("primary").GetProperty("reportedCodes")[0]; Assert(c.GetProperty("bits").GetUInt32() == uint.MaxValue && c.GetProperty("hex").GetString() == "0xFFFFFFFF"); },
            ["C09"] = () => { using var j = Payload(Input(Diagnostic("\uD800"))); var c = j.RootElement.GetProperty("primary").GetProperty("context").GetProperty("componentName"); Assert(c.GetProperty("data").GetString() == "ANg="); },
            ["C10"] = () => { using var j = Payload(Input(Diagnostic("line\n\"雪"))); Assert(j.RootElement.GetProperty("primary").GetProperty("context").GetProperty("componentName").GetString() == "line\n\"雪"); },
            ["C11"] = () => { using var j = Payload(Input(Diagnostic(null))); Assert(j.RootElement.GetProperty("primary").GetProperty("context").GetProperty("componentName").ValueKind == JsonValueKind.Null); },
            ["C12"] = () => { using var j = Payload(Input(Diagnostic(e: new AggregateException(new IOException("first"), new Exception("second"))))); var nodes = j.RootElement.GetProperty("primary").GetProperty("exceptionNodes"); Assert(nodes.GetArrayLength() == 3 && nodes[1].GetProperty("parentId").GetInt32() == 0 && nodes[2].GetProperty("message").GetString() == "second"); },
            ["C13"] = () => { using var j = Payload(Input(Diagnostic(), false, Diagnostic("cleanup", bits: 32))); Assert(!j.RootElement.GetProperty("captureComplete").GetBoolean() && j.RootElement.GetProperty("cleanup").GetArrayLength() == 1 && j.RootElement.GetProperty("blocked").GetBoolean()); },
            ["C14"] = () => { var s = new FakeStore(); var r = Save(s, Input(Diagnostic(new string('x', 65537)))); Assert(r.Stage == PersistStage.Serialize && r.Status == PersistStatus.NotVerified && s.Creates == 0); },
            ["C15"] = () => Throws(() => new EvidenceInput(Guid.Empty, Time, Diagnostic(), Array.Empty<DiagnosticResult>(), true)),
            ["C16"] = () => Throws(() => new EvidenceInput(Id, Time.ToOffset(TimeSpan.FromHours(1)), Diagnostic(), Array.Empty<DiagnosticResult>(), true)),
            ["C17"] = () => { var s = new FakeStore(); var r = Save(s, attempt: Guid.Empty); Assert(r.Stage == PersistStage.Serialize && s.Creates == 0 && r.Status == PersistStatus.NotVerified); },
            ["C18"] = () => { var s = new FakeStore(); var r = Save(s); Assert(r.Status == PersistStatus.ReadbackVerified && r.Blocked && s.Files.Count == 1 && s.Files.ContainsKey(r.FinalName) && !s.Files.ContainsKey(r.TemporaryName)); },
            ["C19"] = () => { var s = new FakeStore(); var r = Save(s); var old = (byte[])s.Files[r.FinalName].Clone(); var second = Save(s, Input(Diagnostic("different"))); Assert(second.Status == PersistStatus.NotVerified && second.Stage == PersistStage.Publish && s.Files[r.FinalName].AsSpan().SequenceEqual(old) && s.Files.ContainsKey(second.TemporaryName)); },
            ["C20"] = () => { var s = new FakeStore { Fault = "write" }; var r = Save(s); var old = (byte[])s.Files[r.TemporaryName].Clone(); s.Fault = null; var second = Save(s); Assert(second.Stage == PersistStage.CreateTemp && s.Files[r.TemporaryName].AsSpan().SequenceEqual(old) && s.Publishes == 0); },
            ["C21"] = () => Failure("create", PersistStage.CreateTemp, false, false),
            ["C22"] = () => { var s = new FakeStore { Fault = "write" }; var r = Save(s); Assert(r.Stage == PersistStage.WriteTemp && r.Status == PersistStatus.NotVerified && s.Files[r.TemporaryName].Length > 0 && s.Publishes == 0); },
            ["C23"] = () => Failure("flush", PersistStage.FlushTemp, false, false),
            ["C24"] = () => Failure("closeWrite", PersistStage.CloseTemp, false, false),
            ["C25"] = () => Failure("publish", PersistStage.Publish, true, false),
            ["C26"] = () => { var s = new FakeStore { Fault = "publishAfter" }; var r = Save(s); Assert(r.Status == PersistStatus.NotVerified && r.PublishAttempted && !r.PublishReturned && s.Files.ContainsKey(r.FinalName)); },
            ["C27"] = () => Failure("openRead", PersistStage.OpenReadback, true, true),
            ["C28"] = () => Failure("read", PersistStage.Readback, true, true),
            ["C29"] = () => { var s = new FakeStore { ReadOverride = new byte[1] }; Assert(Save(s).Stage == PersistStage.Readback); },
            ["C30"] = () => { var b = ValidEnvelope(); Array.Resize(ref b, b.Length + 1); var s = new FakeStore { ReadOverride = b }; Assert(Save(s).Stage == PersistStage.Readback); },
            ["C31"] = () => { var b = ValidEnvelope(); b[0] ^= 1; var s = new FakeStore { ReadOverride = b }; var r = Save(s); Assert(r.Stage == PersistStage.Verify && r.Status == PersistStatus.NotVerified); },
            ["C32"] = () => Failure("closeRead", PersistStage.CloseReadback, true, true),
            ["C33"] = () => { var s = new FakeStore { Fault = "shortChunks" }; Assert(Save(s).Status == PersistStatus.ReadbackVerified); },
            ["C34"] = () => { var s = new FakeStore { Fault = "write", AlsoCloseFault = true }; var r = Save(s); Assert(r.Stage == PersistStage.WriteTemp && r.PrivateFailure.Message == "partial write" && r.PrivateCloseFailure.Message == "close failure"); },
            ["C35"] = () => { var r = Save(new FakeStore()); Assert(r.PublicSummary() == "PERSISTENCE_READBACK_VERIFIED;RELEASE_BLOCKED" && !r.PublicSummary().Contains("SYNTHETIC_SECRET")); },
            ["C36"] = () => { var r = Save(new FakeStore { Fault = "write" }); Assert(r.PublicSummary() == "PERSISTENCE_NOT_VERIFIED;RELEASE_BLOCKED" && !r.PublicSummary().Contains("partial write")); },
            ["C37"] = () => { var r = Save(new FakeStore(), Input(complete: false)); Assert(!r.CaptureComplete && r.Status == PersistStatus.ReadbackVerified && r.Blocked); },
            ["C38"] = () => { var list = new List<DiagnosticResult> { Diagnostic("cleanup") }; var input = new EvidenceInput(Id, Time, Diagnostic(), list, true); list.Clear(); Assert(input.Cleanup.Count == 1); },
            ["C39"] = () => { using var j = Payload(Input(Diagnostic(bits: 0xDEADBEEF))); Assert(j.RootElement.GetProperty("primary").GetProperty("hasUnknownSignal").GetBoolean()); },
            ["C40"] = () => Assert(!EvidenceCodec.VerifyEnvelope(new byte[EvidenceCodec.MaxEnvelopeBytes + 1]))
        };
    }
}
