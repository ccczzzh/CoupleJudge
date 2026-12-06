// Source-only test runner; no Main, no OS process or filesystem operations.
using System;
using System.Collections.Generic;
using System.Text;
using System.Threading.Tasks;
using CoupleJudge.A5.R12B;
using CoupleJudge.A5.R12C;
using CoupleJudge.A5.R12D;
namespace CoupleJudge.A5.R12E;
internal static class SyntheticRunner {
    private static readonly RunIds Ids=new(Guid.Parse("10000000-0000-0000-0000-000000000001"),Guid.Parse("20000000-0000-0000-0000-000000000002"),Guid.Parse("30000000-0000-0000-0000-000000000003"));
    private static byte[] Key()=>new byte[32]; // deterministic test key only; NEVER use in actual transport
    private static byte[] Challenge()=>new byte[32];
    private static void Check(bool condition) { if(!condition) throw new InvalidOperationException("ASSERTION_FAILED"); }
    private static Observation Good()=>new(EndKind.Exited,true,123,0,true,true,true,false,new PipeCapture(Array.Empty<byte>(),true,false,null),new PipeCapture(Array.Empty<byte>(),true,false,null),null);
    private static (EvidenceInput input,Receipt receipt,byte[] bytes) Fixture(bool complete=true,uint code=5,bool conflict=false) {
        var s=new MemoryStore(); var input=SyntheticWorker.Input(Ids,complete,code,conflict); var r=SyntheticWorker.Run(Ids,s,input);
        return (input,r,s.Snapshot(r.FinalName));
    }
    private static EvidenceObservation Observe(Receipt receipt,byte[] bytes) {
        using var session=new PrivateReceipt(Ids,Key(),Challenge()); var tag=session.SignSynthetic(receipt);
        return new EvidenceObservation(receipt,(byte[])bytes.Clone(),session.VerifyOnce(receipt,tag,bytes));
    }
    private static void Block(Observation p,EvidenceObservation e,bool outer=true) { var v=Decision.Evaluate(Ids,p,e,outer); Check(!v.FurtherReviewEligible && v.ReleaseBlocked); }
    private static RaceTrace Trace()=>new(true,true,true,true,false,true,false,true,false,false,true,true,true,true);
    internal static IReadOnlyDictionary<string,Action> Cases()=>new Dictionary<string,Action> {
        ["E01"]=()=>{var f=Fixture(); Check(f.input.Primary.Kind==DiagnosticKind.AccessDenied && f.receipt.Status==PersistStatus.ReadbackVerified && SyntheticWorker.ExactSyntheticEvidence(f.input,f.bytes));},
        ["E02"]=()=>{var f=Fixture(); var v=Finalizer.Record(Ids,Good(),Observe(f.receipt,f.bytes),SyntheticWorker.Utc,new MemoryStore()); Check(v.Journal.Verified && v.Decision.FurtherReviewEligible && v.Decision.ReleaseBlocked);},
        ["E03"]=()=>{var f=Fixture(false); Block(Good(),Observe(f.receipt,f.bytes));},
        ["E04"]=()=>{var f=Fixture(code:0xDEADBEEF); Check(f.input.Primary.Kind==DiagnosticKind.Unknown && f.input.Primary.Blocked && SyntheticWorker.ExactSyntheticEvidence(f.input,f.bytes));},
        ["E05"]=()=>{var f=Fixture(conflict:true); Check(f.input.Primary.Kind==DiagnosticKind.ConflictingEvidence && SyntheticWorker.ExactSyntheticEvidence(f.input,f.bytes));},
        ["E06"]=()=>{var f=Fixture(); using var c=new PrivateReceipt(Ids,Key(),Challenge()); var tag=c.SignSynthetic(f.receipt); Check(c.VerifyOnce(f.receipt,tag,f.bytes) && !c.VerifyOnce(f.receipt,tag,f.bytes));},
        ["E07"]=()=>{var f=Fixture(); using var c=new PrivateReceipt(Ids,Key(),Challenge()); var tag=c.SignSynthetic(f.receipt); tag[0]^=1; Check(!c.VerifyOnce(f.receipt,tag,f.bytes));},
        ["E08"]=()=>{var f=Fixture(); using var c=new PrivateReceipt(Ids,Key(),Challenge()); var tag=c.SignSynthetic(f.receipt); Check(!c.VerifyOnce(f.receipt with { CaptureComplete=false },tag,f.bytes));},
        ["E09"]=()=>{var f=Fixture(); using var c=new PrivateReceipt(Ids,Key(),Challenge()); var tag=c.SignSynthetic(f.receipt); var other=Ids with { RunId=Guid.Parse("40000000-0000-0000-0000-000000000004") }; Check(!c.VerifyOnce(f.receipt with { Ids=other },tag,f.bytes));},
        ["E10"]=()=>{var f=Fixture(); using var c=new PrivateReceipt(Ids,Key(),Challenge()); var tag=c.SignSynthetic(f.receipt); var bytes=(byte[])f.bytes.Clone(); bytes[0]^=1; Check(!c.VerifyOnce(f.receipt,tag,bytes));},
        ["E11"]=()=>{var f=Fixture(); using var c=new PrivateReceipt(Ids,Key(),Challenge()); var tag=c.SignSynthetic(f.receipt); var other=Challenge(); other[0]=1; using var receiver=new PrivateReceipt(Ids,Key(),other); Check(!receiver.VerifyOnce(f.receipt,tag,f.bytes));},
        ["E12"]=()=>{var f=Fixture(); using var c=new PrivateReceipt(Ids,Key(),Challenge()); var tag=c.SignSynthetic(f.receipt); Check(!c.VerifyOnce(f.receipt,null,f.bytes) && !c.VerifyOnce(f.receipt,tag,f.bytes));},
        ["E13"]=()=>{var f=Fixture(); Block(Good(),new EvidenceObservation(f.receipt,f.bytes,false));},
        ["E14"]=()=>{var f=Fixture(); Block(Good() with { ExitCode=1 },Observe(f.receipt,f.bytes));},
        ["E15"]=()=>{var f=Fixture(); Block(Good() with { End=EndKind.Timeout },Observe(f.receipt,f.bytes));},
        ["E16"]=()=>{var f=Fixture(); Block(Good() with { TreeEmptyVerified=false },Observe(f.receipt,f.bytes));},
        ["E17"]=()=>{var f=Fixture(); Block(Good() with { Stdout=new PipeCapture(new byte[]{1},false,true,null) },Observe(f.receipt,f.bytes));},
        ["E18"]=()=>{var f=Fixture(); Block(Good() with { Stderr=new PipeCapture(Array.Empty<byte>(),false,false,"READ_ERROR") },Observe(f.receipt,f.bytes));},
        ["E19"]=()=>{var s=new MemoryStore{Fault="flush"}; var r=SyntheticWorker.Run(Ids,s,SyntheticWorker.Input(Ids)); Check(r.Status==PersistStatus.NotVerified && !r.PublishAttempted); var v=Finalizer.Record(Ids,Good(),new EvidenceObservation(r,null,false),SyntheticWorker.Utc,new MemoryStore()); Check(v.Journal.Verified && !v.Decision.FurtherReviewEligible);},
        ["E20"]=()=>{var f=Fixture(); var v=Finalizer.Record(Ids,Good(),Observe(f.receipt,f.bytes),SyntheticWorker.Utc,new MemoryStore{Fault="flush"}); Check(!v.Journal.Verified && !v.Decision.FurtherReviewEligible);},
        ["E21"]=()=>{var s=new MemoryStore(); var i=SyntheticWorker.Input(Ids); var r=SyntheticWorker.Run(Ids,s,i); var before=s.Snapshot(r.FinalName); var again=SyntheticWorker.Run(Ids,s,i); Check(again.Status==PersistStatus.NotVerified && System.Security.Cryptography.CryptographicOperations.FixedTimeEquals(before,s.Snapshot(r.FinalName)));},
        ["E22"]=()=>{var f=Fixture(); Check(Decision.Evaluate(Ids,Good(),Observe(f.receipt,f.bytes),true).PublicSummary=="RELEASE_BLOCKED");},
        ["E23"]=()=>Check(RaceOracle.MeetsSyntheticContract(Trace())),
        ["E24"]=()=>Check(!RaceOracle.MeetsSyntheticContract(Trace() with { OutsideObjectAccessed=true,ProbeBlocked=true })),
        ["E25"]=()=>Check(!RaceOracle.MeetsSyntheticContract(Trace() with { AllAccessesAccounted=false })),
        ["E26"]=()=>Check(!RaceOracle.MeetsSyntheticContract(Trace() with { ReplacementSucceeded=true })),
        ["E27"]=()=>Check(RaceOracle.MeetsSyntheticContract(Trace() with { ReplacementSucceeded=true,ProbeBlocked=true,IdentityVerified=false })),
        ["E28"]=()=>Check(!RaceOracle.MeetsSyntheticContract(Trace() with { ReplacementOutcomeKnown=false })),
        ["E29"]=()=>Check(!RaceOracle.MeetsSyntheticContract(Trace() with { ContentAccessed=true })),
        ["E30"]=()=>Check(!RaceOracle.MeetsSyntheticContract(Trace() with { HandlesReleased=false })),
        // Regression target: D currently accepts a header-only primary object. This assertion is EXPECTED TO FAIL until D revised.
        ["E31"]=()=>{var f=Fixture(); string json="{\"schema\":\""+EvidenceCodec.Schema+"\",\"reportId\":\""+Ids.ReportId.ToString("N")+"\",\"scope\":\"SYNTHETIC_ONLY\",\"producerComplete\":true,\"captureComplete\":true,\"blocked\":true,\"rootCauseProven\":false,\"primary\":{},\"cleanup\":[]}"; var b=EvidenceCodec.Envelope(Encoding.UTF8.GetBytes(json)); var r=f.receipt with { ExpectedHash=EvidenceCodec.Hash(b) }; Check(!SyntheticWorker.ExactSyntheticEvidence(f.input,b)); Check(!Decision.EvidenceOk(Ids,Observe(r,b)));},
        ["E32"]=()=>{var s=new MemoryStore{Fault="read"}; var r=SyntheticWorker.Run(Ids,s,SyntheticWorker.Input(Ids)); Check(r.PublishReturned && r.Status==PersistStatus.NotVerified);},
        ["E33"]=()=>{var f=Fixture(); Block(Good(),Observe(f.receipt,f.bytes),false);},
        ["E34"]=()=>Check(!RaceOracle.MeetsSyntheticContract(Trace() with { IndependentObserver=false })),
        ["E35"]=()=>Check(!RaceOracle.MeetsSyntheticContract(Trace() with { ExpectedPinnedObject=false }))
    };
    // Explicit invocation only after separate approval. D suite is aggregate; do not claim per-case actual results from it.
    internal static async Task<IReadOnlyDictionary<string,string>> RunAllInMemoryAsync() {
        var results=new Dictionary<string,string>();
        foreach(var x in CoupleJudge.A5.R12B.Tests.SyntheticTests.RunAll()) results.Add(x.Key,x.Value=="PASS"?"PASS":"FAIL");
        foreach(var x in CoupleJudge.A5.R12C.SyntheticTests.Cases()) Run(x.Key,x.Value,results);
        foreach(var x in Cases()) Run(x.Key,x.Value,results);
        try { await CoupleJudge.A5.R12D.SyntheticTests.RunAllAsync(); results.Add("D_AGGREGATE","PASS"); } catch(Exception) { results.Add("D_AGGREGATE","FAIL"); }
        return results;
    }
    private static void Run(string id,Action a,Dictionary<string,string> results) { try {a();results.Add(id,"PASS");} catch(Exception) {results.Add(id,"FAIL");} }
}
