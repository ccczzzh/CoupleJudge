// In-memory authenticated receipt candidate. No pipe, OS transport, key provisioning or logging.
using System;
using System.IO;
using System.Text;
using System.Security.Cryptography;
using CoupleJudge.A5.R12C;
using CoupleJudge.A5.R12D;
namespace CoupleJudge.A5.R12E;
internal sealed class PrivateReceipt : IDisposable
{
    private readonly byte[] key, challenge;
    private readonly RunIds ids;
    private readonly object sync = new();
    private bool used, disposed;
    internal PrivateReceipt(RunIds ids, byte[] key, byte[] challenge) {
        if (ids==null || !ids.Valid || key?.Length!=32 || challenge?.Length!=32) throw new ArgumentException("INVALID_SESSION");
        this.ids=ids; this.key=(byte[])key.Clone(); this.challenge=(byte[])challenge.Clone();
    }
    private static void Text(BinaryWriter w,string s) {
        if (s==null) { w.Write(-1); return; }
        if (s.Length>4096) throw new InvalidDataException("RECEIPT_FIELD_LIMIT");
        // Preserve UTF-16 code units without lossy encoding.
        w.Write(s.Length); foreach(char c in s) w.Write((ushort)c);
    }
    private byte[] Mac(Receipt r) {
        if (r==null || r.Ids!=ids) throw new InvalidDataException("RUN_IDS");
        using var m=new MemoryStream(); using var w=new BinaryWriter(m,Encoding.UTF8,true);
        Text(w,"CJ.A5.R12E.Receipt.v1"); w.Write(challenge);
        w.Write(ids.RunId.ToByteArray()); w.Write(ids.ReportId.ToByteArray()); w.Write(ids.AttemptId.ToByteArray());
        w.Write((int)r.Status); w.Write((int)r.Stage); w.Write(r.CaptureComplete); w.Write(r.PublishAttempted); w.Write(r.PublishReturned);
        Text(w,r.FinalName); Text(w,r.ExpectedHash); Text(w,r.PrivateFailure); Text(w,r.PrivateCloseFailure); w.Flush();
        return HMACSHA256.HashData(key,m.ToArray());
    }
    internal byte[] SignSynthetic(Receipt receipt) { lock(sync) { if(disposed || used) throw new InvalidOperationException("SESSION_CLOSED"); return Mac(receipt); } }
    // First verification attempt consumes the challenge even on invalid input. No retry.
    // Does not establish process identity or the confidentiality of the channel; those remain external gates.
    internal bool VerifyOnce(Receipt receipt, byte[] tag, byte[] independentReadback) {
        lock(sync) {
            if (disposed || used) return false; used=true;
            try {
                if(tag?.Length!=32 || independentReadback==null || independentReadback.Length>EvidenceCodec.MaxEnvelopeBytes) return false;
                var tagCopy=(byte[])tag.Clone(); var bytes=(byte[])independentReadback.Clone();
                return CryptographicOperations.FixedTimeEquals(Mac(receipt),tagCopy) &&
                    receipt.ExpectedHash!=null && receipt.ExpectedHash.Length==64 && EvidenceCodec.VerifyEnvelope(bytes,receipt.ExpectedHash);
            } catch(Exception e) when(e is ArgumentException || e is InvalidDataException || e is FormatException) { return false; }
        }
    }
    public void Dispose() { lock(sync) { if(!disposed) { CryptographicOperations.ZeroMemory(key); disposed=true; used=true; } } }
}
