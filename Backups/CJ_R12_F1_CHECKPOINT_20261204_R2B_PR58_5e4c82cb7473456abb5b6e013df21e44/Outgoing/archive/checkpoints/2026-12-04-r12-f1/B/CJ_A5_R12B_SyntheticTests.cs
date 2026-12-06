// Test candidate only. Do not compile or invoke until separately authorized.
using System;
using System.Collections.Generic;
using System.ComponentModel;
using CoupleJudge.A5.R12B;

namespace CoupleJudge.A5.R12B.Tests
{
    public static class SyntheticTests
    {
        private sealed class HrException : Exception
        {
            public HrException(uint hr, string text, Exception inner = null) : base(text, inner)
            { HResult = unchecked((int)hr); }
        }
        private sealed class BadMessage : Exception
        {
            public BadMessage() { HResult = unchecked((int)0x80070005u); }
            public override string Message { get { throw new InvalidOperationException("synthetic getter"); } }
        }
        private static FailureContext C = new FailureContext(FailureStage.ComponentOpen,
            ComponentRole.Terminal, 2, "synthetic.bin", "synthetic-open");
        private static RawCode W(uint v) { return new RawCode(CodeDomain.Win32, v, "synthetic-win32"); }
        private static RawCode N(uint v) { return new RawCode(CodeDomain.NtStatus, v, "synthetic-nt"); }
        private static RawCode H(uint v) { return new RawCode(CodeDomain.HResult, v, "synthetic-hr"); }
        private static DiagnosticResult R(RawCode w = null, RawCode n = null, RawCode h = null, Exception e = null)
        { return DiagnosticEngine.Classify(C, w, n, h, e); }
        private static void Require(bool condition) { if (!condition) throw new Exception("assertion failed"); }
        private static void Check(DiagnosticResult r, DiagnosticKind k)
        { Require(r.Kind == k && r.Blocked && !r.RootCauseProven); }
        // Returns one result per case; no console, filesystem, subprocess or external framework.
        public static IDictionary<string, string> RunAll()
        {
            var results = new Dictionary<string, string>();
            Action<string, Action> run = (id, test) => {
                try { test(); results.Add(id, "PASS"); }
                catch (Exception ex) { results.Add(id, "FAIL: " + ex.ToString()); }
            };
            run("B01", () => Check(R(w: W(2)), DiagnosticKind.ObjectNameNotFound));
            run("B02", () => Check(R(w: W(3)), DiagnosticKind.PathNotFound));
            run("B03", () => Check(R(w: W(5)), DiagnosticKind.AccessDenied));
            run("B04", () => Check(R(w: W(32)), DiagnosticKind.SharingViolation));
            run("B05", () => Check(R(w: W(33)), DiagnosticKind.LockViolation));
            run("B06", () => Check(R(w: W(50)), DiagnosticKind.Unsupported));
            run("B07", () => Check(R(w: W(87)), DiagnosticKind.InvalidParameter));
            run("B08", () => Check(R(w: W(267)), DiagnosticKind.InvalidName));
            run("B09", () => Check(R(n: N(0xC0000034u)), DiagnosticKind.ObjectNameNotFound));
            run("B10", () => Check(R(n: N(0xC000003Au)), DiagnosticKind.PathNotFound));
            run("B11", () => Check(R(n: N(0xC0000103u)), DiagnosticKind.DirectoryTypeMismatch));
            run("B12", () => Check(R(n: N(0xC00000BAu)), DiagnosticKind.FileTypeMismatch));
            run("B13", () => Check(R(n: N(0xC000050Bu)), DiagnosticKind.ReparseEncountered));
            run("B14", () => Check(R(n: N(0xC0000280u)), DiagnosticKind.ReparseResolutionFailed));
            run("B15", () => Check(R(h: H(0x80070005u)), DiagnosticKind.AccessDenied));
            run("B16", () => Check(R(h: H(0xD0000043u)), DiagnosticKind.SharingViolation));
            run("B17", () => Check(R(h: H(0x80040005u)), DiagnosticKind.Unknown));
            run("B18", () => { var r = R(w: W(5), n: N(0xC0000022u), h: H(0x80070005u)); Check(r, DiagnosticKind.AccessDenied); Require(r.ReportedCodes.Count == 3 && r.ReportedCodes[1].Hex == "0xC0000022"); });
            run("B19", () => Check(R(w: W(5), n: N(0xC0000043u)), DiagnosticKind.ConflictingEvidence));
            run("B20", () => { var r = R(w: W(5), n: N(0xDEADBEEFu)); Check(r, DiagnosticKind.Unknown); Require(r.HasUnknownSignal && r.ReportedCodes[1].Bits == 0xDEADBEEFu); });
            run("B21", () => Check(R(w: W(0)), DiagnosticKind.Unknown));
            run("B22", () => Check(R(n: N(0x00000103u)), DiagnosticKind.Unknown));
            run("B23", () => Check(R(), DiagnosticKind.Unknown));
            run("B24", () => { var r = R(e: new Win32Exception(5, "synthetic denied")); Check(r, DiagnosticKind.AccessDenied); Require(r.ExceptionNodes[0].NativeError.Bits == 5 && r.ExceptionNodes[0].Message == "synthetic denied"); });
            run("B25", () => { var r = R(e: new Exception("outer", new HrException(0x80070003u, "inner"))); Check(r, DiagnosticKind.PathNotFound); Require(r.ExceptionNodes.Count == 2 && r.ExceptionNodes[1].ParentId == 0 && r.ExceptionNodes[0].Message == "outer"); });
            run("B26", () => { var r = R(e: new AggregateException(new HrException(0x80070005u,"a"),new HrException(0x80070020u,"b"))); Check(r, DiagnosticKind.ConflictingEvidence); Require(r.ExceptionNodes.Count == 3 && r.ExceptionNodes[2].ParentId == 0); });
            run("B27", () => Check(R(e: new AggregateException(new HrException(0x80070005u,"a"),new Exception("unknown"))), DiagnosticKind.Unknown));
            run("B28", () => Check(R(e: new Exception("Access denied / file not found")), DiagnosticKind.Unknown));
            run("B29", () => { Exception e = new HrException(0x80070005u,"leaf"); for (int i=0;i<40;i++) e=new Exception("wrapper",e); var r=R(e:e); Check(r,DiagnosticKind.Unknown); Require(r.EvidenceIncomplete && r.ExceptionNodes.Count == DiagnosticEngine.MaxExceptionDepth); });
            run("B30", () => { var es = new List<Exception>(); for(int i=0;i<140;i++) es.Add(new HrException(0x80070005u,"leaf")); var r=R(e:new AggregateException(es)); Check(r,DiagnosticKind.Unknown); Require(r.EvidenceIncomplete && r.ExceptionNodes.Count == DiagnosticEngine.MaxExceptionNodes); });
            run("B31", () => { var r=DiagnosticEngine.Classify(new FailureContext(FailureStage.ComponentOpen,ComponentRole.Ancestor,1,"synthetic-parent","synthetic-open"),W(2),null,null,null); Check(r,DiagnosticKind.ObjectNameNotFound); Require(r.Context.Role==ComponentRole.Ancestor && r.Context.ComponentIndex==1 && r.Context.ComponentName=="synthetic-parent"); });
            run("B32", () => { var r=DiagnosticEngine.Classify(new FailureContext(FailureStage.Unknown,ComponentRole.Unknown,null,null,"unknown"),W(2),null,null,null); Check(r,DiagnosticKind.ObjectNameNotFound); Require(r.Context.ComponentIndex==null && r.Context.Role==ComponentRole.Unknown); });
            run("B33", () => Check(DiagnosticEngine.Classify(new FailureContext(FailureStage.ComponentOpen,ComponentRole.Root,0,"wrong","test"),W(2),null,null,null),DiagnosticKind.InvalidEvidence));
            run("B34", () => { var r=R(w:N(0xC0000022u)); Check(r,DiagnosticKind.InvalidEvidence); Require(r.ReportedCodes[0].Domain==CodeDomain.NtStatus); });
            run("B35", () => { var r=R(w:new RawCode(CodeDomain.Win32,5,"")); Check(r,DiagnosticKind.InvalidEvidence); Require(r.ReportedCodes.Count==1); });
            run("B36", () => { var r=R(e:new BadMessage()); Check(r,DiagnosticKind.Unknown); Require(r.EvidenceIncomplete && r.ExceptionNodes[0].HResult.Bits==0x80070005u); });
            run("B37", () => { var r=R(e:new HrException(0x80070005u,"outer",new HrException(0x80070020u,"inner"))); Check(r,DiagnosticKind.ConflictingEvidence); });
            run("B38", () => { var leaf=new HrException(0x80070005u,"shared"); var r=R(e:new AggregateException(leaf,leaf)); Check(r,DiagnosticKind.AccessDenied); Require(r.ExceptionNodes.Count==3 && !r.EvidenceIncomplete); });
            run("B39", () => Check(R(w:W(0x80070005u)),DiagnosticKind.Unknown));
            run("B40", () => { var r=R(e:new HrException(0x80040005u,"outer",new HrException(0x80070005u,"inner"))); Check(r,DiagnosticKind.Unknown); Require(r.ExceptionNodes.Count==2 && r.HasUnknownSignal); });
            run("B41", () => Check(R(w: W(6)), DiagnosticKind.InvalidHandle));
            run("B42", () => Check(R(w: W(123)), DiagnosticKind.InvalidName));
            run("B43", () => Check(R(n: N(0xC0000008u)), DiagnosticKind.InvalidHandle));
            run("B44", () => Check(R(n: N(0xC000000Du)), DiagnosticKind.InvalidParameter));
            run("B45", () => Check(R(n: N(0xC0000033u)), DiagnosticKind.InvalidName));
            run("B46", () => Check(R(n: N(0xC0000054u)), DiagnosticKind.LockViolation));
            run("B47", () => Check(R(n: N(0xC00000BBu)), DiagnosticKind.Unsupported));
            return results;
        }
    }
}
