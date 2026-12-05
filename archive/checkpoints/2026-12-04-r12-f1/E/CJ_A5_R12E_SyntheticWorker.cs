using System;
using System.IO;
using System.Collections.Generic;
using CoupleJudge.A5.R12B;
using CoupleJudge.A5.R12C;
using CoupleJudge.A5.R12D;
namespace CoupleJudge.A5.R12E;
// In-memory only, no path arguments, Main or process launch.
internal sealed class MemoryStore : IEvidenceStore, IOuterJournalStore
{
    private readonly Dictionary<string,byte[]> files=new(StringComparer.Ordinal);
    internal string Fault;
    private sealed class Sink : MemoryStream {
        private readonly Action<byte[]> commit;
        internal Sink(Action<byte[]> commit) { this.commit=commit; }
        protected override void Dispose(bool disposing) { if(disposing) commit(ToArray()); base.Dispose(disposing); }
    }
    public Stream CreateNew(string name) {
        if(Fault=="create" || !files.TryAdd(name,Array.Empty<byte>())) throw new IOException("CREATE_FAILED");
        return new Sink(b=>files[name]=b);
    }
    public void FlushToDisk(Stream stream) { if(Fault=="flush") throw new IOException("FLUSH_FAILED"); }
    public void Flush(Stream stream) => FlushToDisk(stream);
    public void PublishNoReplace(string temporary,string final) {
        if(Fault=="publish" || !files.TryAdd(final,files[temporary])) throw new IOException("PUBLISH_FAILED");
        files.Remove(temporary);
    }
    public Stream OpenRead(string name) {
        if(Fault=="read") throw new IOException("READ_FAILED");
        return new MemoryStream(Snapshot(name),false);
    }
    internal byte[] Snapshot(string name) => (byte[])files[name].Clone();
}
internal static class SyntheticWorker
{
    internal static readonly DateTimeOffset Utc=new(2026,12,4,0,0,0,TimeSpan.Zero);
    internal static EvidenceInput Input(RunIds ids, bool complete=true, uint code=5, bool conflict=false) {
        var d=DiagnosticEngine.Classify(new FailureContext(FailureStage.ComponentOpen,ComponentRole.Terminal,0,"synthetic-leaf","synthetic-open"),
            new RawCode(CodeDomain.Win32,code,"synthetic-api"), conflict?new RawCode(CodeDomain.NtStatus,0xC0000043,"synthetic-nt"):null,null,null);
        return new EvidenceInput(ids.ReportId,Utc,d,Array.Empty<DiagnosticResult>(),complete);
    }
    internal static Receipt Run(RunIds ids, MemoryStore store, EvidenceInput input) {
        if(ids==null || !ids.Valid || input.ReportId!=ids.ReportId) throw new ArgumentException("RUN_ID_MISMATCH");
        return WorkerReceipt.From(ids,EvidencePersistence.Save(input,ids.AttemptId,store));
    }
    // Only for known synthetic input: require exact independently constructed C envelope, not merely valid headers.
    internal static bool ExactSyntheticEvidence(EvidenceInput expected,byte[] actual) {
        if(actual==null || actual.Length>EvidenceCodec.MaxEnvelopeBytes) return false;
        var bytes=EvidenceCodec.Envelope(EvidenceCodec.Payload(expected));
        return System.Security.Cryptography.CryptographicOperations.FixedTimeEquals(bytes,actual);
    }
}
