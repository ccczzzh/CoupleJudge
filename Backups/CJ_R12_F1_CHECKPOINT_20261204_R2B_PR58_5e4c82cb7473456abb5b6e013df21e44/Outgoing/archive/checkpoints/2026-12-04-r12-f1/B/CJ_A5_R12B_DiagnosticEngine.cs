// Isolated source candidate. No filesystem, native calls, logging or execution entry point.
using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Runtime.CompilerServices;

namespace CoupleJudge.A5.R12B
{
    public enum FailureStage { Unknown, Platform, RootMapping, RootOpen, FileSystem,
        InputValidation, ComponentOpen, AttributeQuery, IdentityQuery, SizeQuery,
        PolicyCheck, HandleRelease, Other }
    public enum ComponentRole { Unknown, Root, Ancestor, Terminal }
    public enum CodeDomain { Win32, NtStatus, HResult }
    public enum DiagnosticKind { Unknown, ConflictingEvidence, ObjectNameNotFound,
        PathNotFound, AccessDenied, SharingViolation, LockViolation, Unsupported,
        InvalidParameter, InvalidName, InvalidHandle, DirectoryTypeMismatch,
        FileTypeMismatch, ReparseEncountered, ReparseResolutionFailed, InvalidEvidence }

    // These are observations, not assertions of underlying root cause or security acceptance.
    public sealed class FailureContext
    {
        public FailureStage Stage { get; private set; }
        public ComponentRole Role { get; private set; }
        public int? ComponentIndex { get; private set; }
        public string ComponentName { get; private set; } // private evidence; never resolve as a path
        public string Operation { get; private set; }
        public FailureContext(FailureStage stage, ComponentRole role, int? index,
            string name, string operation)
        { Stage = stage; Role = role; ComponentIndex = index; ComponentName = name; Operation = operation; }
    }

    public sealed class RawCode
    {
        public CodeDomain Domain { get; private set; }
        public uint Bits { get; private set; }
        public string Origin { get; private set; }
        public string Hex { get { return "0x" + Bits.ToString("X8", System.Globalization.CultureInfo.InvariantCulture); } }
        public RawCode(CodeDomain domain, uint bits, string origin)
        { Domain = domain; Bits = bits; Origin = origin; }
    }

    public sealed class ExceptionNode
    {
        public int Id { get; private set; }
        public int? ParentId { get; private set; }
        public string TypeName { get; private set; }
        public string Message { get; private set; }
        public string StackTrace { get; private set; }
        public RawCode HResult { get; private set; }
        public RawCode NativeError { get; private set; }
        public bool Leaf { get; private set; }
        internal ExceptionNode(int id, int? parent, string type, string message,
            string stack, RawCode hr, RawCode native, bool leaf)
        { Id = id; ParentId = parent; TypeName = type; Message = message; StackTrace = stack;
            HResult = hr; NativeError = native; Leaf = leaf; }
    }

    public sealed class DiagnosticResult
    {
        public FailureContext Context { get; private set; }
        public ReadOnlyCollection<RawCode> ReportedCodes { get; private set; }
        public ReadOnlyCollection<ExceptionNode> ExceptionNodes { get; private set; }
        public ReadOnlyCollection<string> EvidenceIssues { get; private set; }
        public DiagnosticKind Kind { get; private set; }
        public bool EvidenceIncomplete { get; private set; }
        public bool HasUnknownSignal { get; private set; }
        // A classification never authorizes access, retries, recovery or release.
        public bool Blocked { get { return true; } }
        public bool RootCauseProven { get { return false; } }
        internal DiagnosticResult(FailureContext context, List<RawCode> codes,
            List<ExceptionNode> nodes, List<string> issues, DiagnosticKind kind, bool incomplete, bool unknown)
        { Context = context; ReportedCodes = codes.AsReadOnly(); ExceptionNodes = nodes.AsReadOnly();
            EvidenceIssues = issues.AsReadOnly(); Kind = kind; EvidenceIncomplete = incomplete;
            HasUnknownSignal = unknown; }
    }

    public static class DiagnosticEngine
    {
        public const int MaxExceptionNodes = 128;
        public const int MaxExceptionDepth = 32;
        // Explicit code inputs must be from the *failed* operation; never a stale last-error.
        // Caller supplies at most 3 raw code observations (one per domain). No native conversion.
        public static DiagnosticResult Classify(FailureContext context, RawCode win32,
            RawCode ntstatus, RawCode hresult, Exception exception)
        {
            var raw = new List<RawCode>();
            var nodes = new List<ExceptionNode>();
            var issues = new List<string>();
            var known = new HashSet<DiagnosticKind>();
            bool unknown = false, incomplete = false, invalid = false;
            if (!ValidContext(context)) { invalid = true; issues.Add("INVALID_CONTEXT"); }
            AddExplicit(win32, CodeDomain.Win32, raw, known, issues, ref unknown, ref invalid);
            AddExplicit(ntstatus, CodeDomain.NtStatus, raw, known, issues, ref unknown, ref invalid);
            AddExplicit(hresult, CodeDomain.HResult, raw, known, issues, ref unknown, ref invalid);
            if (exception != null)
            {
                var active = new HashSet<Exception>(new ReferenceComparer());
                Visit(exception, null, 0, active, nodes, known, issues, ref unknown, ref incomplete);
            }
            DiagnosticKind kind = DiagnosticKind.Unknown;
            if (invalid) kind = DiagnosticKind.InvalidEvidence;
            else if (known.Count > 1) kind = DiagnosticKind.ConflictingEvidence;
            else if (!incomplete && !unknown && known.Count == 1)
                foreach (var k in known) kind = k;
            else if (raw.Count == 0 && nodes.Count == 0) issues.Add("NO_FAILURE_CODE_OR_EXCEPTION");
            if (unknown) issues.Add("UNMAPPED_OR_UNCERTAIN_SIGNAL");
            return new DiagnosticResult(context, raw, nodes, issues, kind, incomplete, unknown);
        }

        private static bool ValidContext(FailureContext c)
        {
            if (c == null || !Enum.IsDefined(typeof(FailureStage), c.Stage) ||
                !Enum.IsDefined(typeof(ComponentRole), c.Role) ||
                String.IsNullOrWhiteSpace(c.Operation)) return false;
            // Unknown location is allowed but must not be fabricated; root has no child index.
            if (c.Role == ComponentRole.Unknown || c.Role == ComponentRole.Root)
                return !c.ComponentIndex.HasValue && c.ComponentName == null;
            return c.ComponentIndex.HasValue && c.ComponentIndex.Value >= 0 && c.ComponentName != null;
        }

        private static void AddExplicit(RawCode code, CodeDomain expected, List<RawCode> raw,
            HashSet<DiagnosticKind> known, List<string> issues, ref bool unknown, ref bool invalid)
        {
            if (code == null) return;
            raw.Add(code); // retain even malformed or contradictory raw input
            if (code.Domain != expected || String.IsNullOrWhiteSpace(code.Origin))
            { invalid = true; issues.Add("INVALID_CODE_PROVENANCE_OR_DOMAIN"); return; }
            AddSignal(code, known, ref unknown);
        }

        private static void AddSignal(RawCode code, HashSet<DiagnosticKind> known, ref bool unknown)
        {
            var k = Map(code.Domain, code.Bits);
            if (k == DiagnosticKind.Unknown) unknown = true;
            else known.Add(k);
        }

        private static void Visit(Exception e, int? parent, int depth, HashSet<Exception> active,
            List<ExceptionNode> nodes, HashSet<DiagnosticKind> known, List<string> issues,
            ref bool unknown, ref bool incomplete)
        {
            if (depth >= MaxExceptionDepth || nodes.Count >= MaxExceptionNodes || !active.Add(e))
            { incomplete = true; issues.Add("EXCEPTION_GRAPH_LIMIT_OR_CYCLE"); return; }
            try
            {
                var aggregate = e as AggregateException;
                // AggregateException.InnerException duplicates its first child. Traverse only the list.
                IList<Exception> children = aggregate != null
                    ? (IList<Exception>)aggregate.InnerExceptions
                    : (e.InnerException == null ? new Exception[0] : new[] { e.InnerException });
                int id = nodes.Count;
                var hr = new RawCode(CodeDomain.HResult, unchecked((uint)e.HResult), "exception.HResult");
                var win = e as Win32Exception;
                RawCode native = win == null ? null : new RawCode(CodeDomain.Win32,
                    unchecked((uint)win.NativeErrorCode), "Win32Exception.NativeErrorCode");
                string message = null, stack = null;
                // Custom exception getters may throw. Retain codes and mark incomplete.
                try { message = e.Message; } catch (Exception) { incomplete = true; issues.Add("MESSAGE_CAPTURE_FAILED"); }
                try { stack = e.StackTrace; } catch (Exception) { incomplete = true; issues.Add("STACK_CAPTURE_FAILED"); }
                nodes.Add(new ExceptionNode(id, parent, e.GetType().FullName, message, stack, hr, native, children.Count == 0));
                if (native != null)
                {
                    AddSignal(native, known, ref unknown);
                    // NativeErrorCode is authoritative for this exception; generic HResult is retained only.
                    // If it also encodes a Win32 error or known NT status, do not hide disagreement.
                    if (IsWin32HResult(hr.Bits) || (hr.Bits & 0xF0000000u) == 0xD0000000u)
                        AddSignal(hr, known, ref unknown);
                }
                else if (children.Count == 0) AddSignal(hr, known, ref unknown);
                else if (hr.Bits != 0x80131500u && hr.Bits != 0x80131604u && hr.Bits != 0x80131509u && hr.Bits != 0x80004005u)
                    AddSignal(hr, known, ref unknown);
                // Non-specific wrapper HRESULT is retained but not treated as the failure cause.
                for (int i = 0; i < children.Count; i++)
                {
                    if (nodes.Count >= MaxExceptionNodes || depth + 1 >= MaxExceptionDepth)
                    { incomplete = true; issues.Add("EXCEPTION_CHILD_LIMIT"); break; }
                    Visit(children[i], id, depth + 1, active, nodes, known, issues, ref unknown, ref incomplete);
                }
            }
            finally { active.Remove(e); }
        }

        private sealed class ReferenceComparer : IEqualityComparer<Exception>
        {
            public bool Equals(Exception x, Exception y) { return Object.ReferenceEquals(x, y); }
            public int GetHashCode(Exception e) { return RuntimeHelpers.GetHashCode(e); }
        }
        private static bool IsWin32HResult(uint v) { return (v & 0xFFFF0000u) == 0x80070000u && (v & 0xFFFFu) != 0; }
        // Restricted mapping table; unlisted codes remain unknown. No low-word guessing.
        public static DiagnosticKind Map(CodeDomain domain, uint bits)
        {
            if (domain == CodeDomain.HResult)
            {
                if (IsWin32HResult(bits)) return Map(CodeDomain.Win32, bits & 0xFFFFu);
                // Only failure-severity NTSTATUS encoded via HRESULT_FROM_NT is recognized.
                if ((bits & 0xF0000000u) == 0xD0000000u) return Map(CodeDomain.NtStatus, bits & ~0x10000000u);
                return DiagnosticKind.Unknown;
            }
            if (domain == CodeDomain.Win32)
            {
                switch (bits)
                {
                    case 2: return DiagnosticKind.ObjectNameNotFound;
                    case 3: return DiagnosticKind.PathNotFound;
                    case 5: return DiagnosticKind.AccessDenied;
                    case 6: return DiagnosticKind.InvalidHandle;
                    case 32: return DiagnosticKind.SharingViolation;
                    case 33: return DiagnosticKind.LockViolation;
                    case 50: return DiagnosticKind.Unsupported;
                    case 87: return DiagnosticKind.InvalidParameter;
                    case 123: return DiagnosticKind.InvalidName;
                    // ERROR_DIRECTORY means invalid directory name, not proven wrong object type.
                    case 267: return DiagnosticKind.InvalidName;
                    default: return DiagnosticKind.Unknown;
                }
            }
            if (domain == CodeDomain.NtStatus)
            {
                switch (bits)
                {
                    case 0xC0000008u: return DiagnosticKind.InvalidHandle;
                    case 0xC000000Du: return DiagnosticKind.InvalidParameter;
                    case 0xC0000022u: return DiagnosticKind.AccessDenied;
                    case 0xC0000033u: return DiagnosticKind.InvalidName;
                    case 0xC0000034u: return DiagnosticKind.ObjectNameNotFound;
                    case 0xC000003Au: return DiagnosticKind.PathNotFound;
                    case 0xC0000043u: return DiagnosticKind.SharingViolation;
                    case 0xC0000054u: return DiagnosticKind.LockViolation;
                    case 0xC00000BBu: return DiagnosticKind.Unsupported;
                    case 0xC00000BAu: return DiagnosticKind.FileTypeMismatch; // FILE_IS_A_DIRECTORY
                    case 0xC0000103u: return DiagnosticKind.DirectoryTypeMismatch; // NOT_A_DIRECTORY
                    case 0xC0000280u: return DiagnosticKind.ReparseResolutionFailed;
                    case 0xC000050Bu: return DiagnosticKind.ReparseEncountered;
                    default: return DiagnosticKind.Unknown;
                }
            }
            return DiagnosticKind.Unknown;
        }
    }
}
