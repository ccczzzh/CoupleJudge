// Isolated source candidate, .NET 8 proposal. No entry point; do not execute on Windows yet.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using CoupleJudge.A5.R12B;

namespace CoupleJudge.A5.R12C
{
    internal enum PersistStage { Serialize, CreateTemp, WriteTemp, FlushTemp, CloseTemp,
        Publish, OpenReadback, Readback, CloseReadback, Verify, Complete }
    internal enum PersistStatus { NotVerified, ReadbackVerified }

    // This record is private. No supplied strings are ever used as filenames.
    internal sealed class EvidenceInput
    {
        internal readonly Guid ReportId;
        internal readonly DateTimeOffset ObservedUtc;
        internal readonly DiagnosticResult Primary;
        internal readonly IReadOnlyList<DiagnosticResult> Cleanup;
        internal readonly bool ProducerComplete;
        internal EvidenceInput(Guid reportId, DateTimeOffset observedUtc, DiagnosticResult primary,
            IReadOnlyList<DiagnosticResult> cleanup, bool producerComplete)
        {
            if (reportId == Guid.Empty || observedUtc.Offset != TimeSpan.Zero || primary == null || cleanup == null || cleanup.Count > 16)
                throw new ArgumentException("INVALID_INPUT");
            var copy = new List<DiagnosticResult>();
            foreach (var item in cleanup) { if (item == null || copy.Count >= 16) throw new ArgumentException("INVALID_CLEANUP"); copy.Add(item); }
            ReportId = reportId; ObservedUtc = observedUtc; Primary = primary;
            Cleanup = copy.AsReadOnly(); ProducerComplete = producerComplete;
        }
        internal bool CaptureComplete
        {
            get
            {
                if (!ProducerComplete || Primary.EvidenceIncomplete) return false;
                foreach (var item in Cleanup) if (item.EvidenceIncomplete) return false;
                return true;
            }
        }
    }

    internal static class EvidenceCodec
    {
        internal const string Schema = "CJ.A5.R12C.BDiagnostic.v1";
        internal const string EnvelopeSchema = "CJ.A5.R12C.Envelope.v1";
        internal const int MaxPayloadBytes = 4 * 1024 * 1024;
        internal const int MaxEnvelopeBytes = 6 * 1024 * 1024;
        private const int MaxStringUnits = 65536;
        private const int MaxTotalStringUnits = 262144;
        private sealed class Budget { internal int Units; }
        internal static string Hash(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
        private static string EnumName<T>(T value) where T : struct, Enum => value.ToString();

        // Preserve even unpaired UTF-16 surrogates; normal JSON text for valid strings, tagged
        // base64 little-endian UTF-16 code units otherwise. No lossy replacement or truncation.
        private static void Text(Utf8JsonWriter w, string key, string value, Budget b)
        {
            w.WritePropertyName(key);
            if (value == null) { w.WriteNullValue(); return; }
            if (value.Length > MaxStringUnits || value.Length > MaxTotalStringUnits - b.Units)
                throw new InvalidDataException("STRING_BUDGET_EXCEEDED");
            b.Units += value.Length;
            bool valid = true;
            for (int i = 0; i < value.Length; i++)
            {
                if (char.IsHighSurrogate(value[i])) { if (i + 1 < value.Length && char.IsLowSurrogate(value[i + 1])) i++; else { valid = false; break; } }
                else if (char.IsLowSurrogate(value[i])) { valid = false; break; }
            }
            if (valid) { w.WriteStringValue(value); return; }
            var raw = new byte[value.Length * 2];
            for (int i = 0; i < value.Length; i++) { raw[i * 2] = (byte)(value[i] & 255); raw[i * 2 + 1] = (byte)(value[i] >> 8); }
            w.WriteStartObject(); w.WriteString("encoding", "utf16le-code-units-base64");
            w.WriteBase64String("data", raw); w.WriteEndObject();
        }
        private static void NumberOrNull(Utf8JsonWriter w, string key, int? n)
        { if (n.HasValue) w.WriteNumber(key, n.Value); else w.WriteNull(key); }
        private static void Code(Utf8JsonWriter w, RawCode c, Budget b)
        {
            if (c == null) { w.WriteNullValue(); return; }
            w.WriteStartObject(); w.WriteString("domain", EnumName(c.Domain)); w.WriteNumber("domainValue", (int)c.Domain);
            w.WriteNumber("bits", c.Bits); w.WriteString("hex", c.Hex); Text(w, "origin", c.Origin, b); w.WriteEndObject();
        }
        private static void Diagnostic(Utf8JsonWriter w, DiagnosticResult d, Budget b)
        {
            if (d.ReportedCodes.Count > 3 || d.ExceptionNodes.Count > 128 || d.EvidenceIssues.Count > 512)
                throw new InvalidDataException("DIAGNOSTIC_COUNT_LIMIT");
            w.WriteStartObject(); w.WriteString("kind", EnumName(d.Kind)); w.WriteNumber("kindValue", (int)d.Kind);
            w.WriteBoolean("blocked", d.Blocked); w.WriteBoolean("rootCauseProven", d.RootCauseProven);
            w.WriteBoolean("evidenceIncomplete", d.EvidenceIncomplete); w.WriteBoolean("hasUnknownSignal", d.HasUnknownSignal);
            w.WritePropertyName("context");
            if (d.Context == null) w.WriteNullValue();
            else
            {
                var c = d.Context;
                w.WriteStartObject(); w.WriteString("stage", EnumName(c.Stage)); w.WriteNumber("stageValue", (int)c.Stage);
                w.WriteString("role", EnumName(c.Role)); w.WriteNumber("roleValue", (int)c.Role);
                NumberOrNull(w, "componentIndex", c.ComponentIndex); Text(w, "componentName", c.ComponentName, b);
                Text(w, "operation", c.Operation, b); w.WriteEndObject();
            }
            w.WriteStartArray("reportedCodes"); foreach (var code in d.ReportedCodes) Code(w, code, b); w.WriteEndArray();
            w.WriteStartArray("exceptionNodes");
            foreach (var n in d.ExceptionNodes)
            {
                w.WriteStartObject(); w.WriteNumber("id", n.Id); NumberOrNull(w, "parentId", n.ParentId);
                Text(w, "typeName", n.TypeName, b); Text(w, "message", n.Message, b); Text(w, "stackTrace", n.StackTrace, b);
                w.WritePropertyName("hresult"); Code(w, n.HResult, b); w.WritePropertyName("nativeError"); Code(w, n.NativeError, b);
                w.WriteBoolean("leaf", n.Leaf); w.WriteEndObject();
            }
            w.WriteEndArray(); w.WriteStartArray("evidenceIssues");
            foreach (var issue in d.EvidenceIssues) { w.WriteStartObject(); Text(w, "value", issue, b); w.WriteEndObject(); }
            w.WriteEndArray(); w.WriteEndObject();
        }
        internal static byte[] Payload(EvidenceInput input)
        {
            var b = new Budget(); using var ms = new MemoryStream();
            using (var w = new Utf8JsonWriter(ms))
            {
                w.WriteStartObject(); w.WriteString("schema", Schema); w.WriteString("reportId", input.ReportId.ToString("N"));
                w.WriteString("observedUtc", input.ObservedUtc.ToString("O", CultureInfo.InvariantCulture));
                w.WriteString("scope", "SYNTHETIC_ONLY"); w.WriteBoolean("producerComplete", input.ProducerComplete);
                w.WriteBoolean("captureComplete", input.CaptureComplete); w.WriteBoolean("blocked", true); w.WriteBoolean("rootCauseProven", false);
                w.WritePropertyName("primary"); Diagnostic(w, input.Primary, b);
                w.WriteStartArray("cleanup"); foreach (var item in input.Cleanup) Diagnostic(w, item, b); w.WriteEndArray();
                w.WriteEndObject(); w.Flush();
            }
            if (ms.Length > MaxPayloadBytes) throw new InvalidDataException("PAYLOAD_LIMIT");
            return ms.ToArray();
        }
        internal static byte[] Envelope(byte[] payload)
        {
            if (payload == null || payload.Length == 0 || payload.Length > MaxPayloadBytes) throw new InvalidDataException("PAYLOAD_LIMIT");
            using var ms = new MemoryStream();
            using (var w = new Utf8JsonWriter(ms))
            {
                w.WriteStartObject(); w.WriteString("schema", EnvelopeSchema); w.WriteString("payloadSha256", Hash(payload));
                w.WriteBase64String("payloadBase64", payload); w.WriteEndObject(); w.Flush();
            }
            if (ms.Length > MaxEnvelopeBytes) throw new InvalidDataException("ENVELOPE_LIMIT");
            return ms.ToArray();
        }
        // Integrity only. Not authentication, authorization, or full payload schema validation.
        internal static bool VerifyEnvelope(byte[] envelope, string expectedEnvelopeSha256 = null)
        {
            if (envelope == null || envelope.Length == 0 || envelope.Length > MaxEnvelopeBytes) return false;
            if (expectedEnvelopeSha256 != null && !String.Equals(Hash(envelope), expectedEnvelopeSha256, StringComparison.Ordinal)) return false;
            try
            {
                using var doc = JsonDocument.Parse(envelope, new JsonDocumentOptions { MaxDepth = 4 });
                if (doc.RootElement.ValueKind != JsonValueKind.Object) return false;
                var keys = new HashSet<string>(StringComparer.Ordinal);
                foreach (var p in doc.RootElement.EnumerateObject())
                    if (!keys.Add(p.Name) || (p.Name != "schema" && p.Name != "payloadSha256" && p.Name != "payloadBase64") || p.Value.ValueKind != JsonValueKind.String) return false;
                if (keys.Count != 3 || doc.RootElement.GetProperty("schema").GetString() != EnvelopeSchema) return false;
                var s = doc.RootElement.GetProperty("payloadBase64").GetString();
                var payload = Convert.FromBase64String(s);
                return payload.Length > 0 && payload.Length <= MaxPayloadBytes && Convert.ToBase64String(payload) == s &&
                    String.Equals(Hash(payload), doc.RootElement.GetProperty("payloadSha256").GetString(), StringComparison.Ordinal);
            }
            catch (JsonException) { return false; }
            catch (FormatException) { return false; }
            catch (InvalidOperationException) { return false; }
            catch (ArgumentException) { return false; }
        }
    }

    // Storage is a capability supplied by a trusted synthetic harness; no general path input to Save.
    internal interface IEvidenceStore
    {
        Stream CreateNew(string name);
        void FlushToDisk(Stream stream);
        void PublishNoReplace(string temporary, string final);
        Stream OpenRead(string name);
    }
    internal sealed class PersistenceResult
    {
        internal PersistStatus Status { get; set; }
        internal PersistStage Stage { get; set; }
        internal string TemporaryName { get; set; }
        internal string FinalName { get; set; }
        internal string ExpectedEnvelopeSha256 { get; set; }
        internal bool PublishAttempted { get; set; }
        internal bool PublishReturned { get; set; }
        internal bool CaptureComplete { get; set; }
        internal Exception PrivateFailure { get; set; }
        internal Exception PrivateCloseFailure { get; set; }
        // An unverified result does NOT imply either file is absent. No cleanup/retry on failure.
        internal bool Blocked => true;
        internal string PublicSummary() => Status == PersistStatus.ReadbackVerified
            ? "PERSISTENCE_READBACK_VERIFIED;RELEASE_BLOCKED" : "PERSISTENCE_NOT_VERIFIED;RELEASE_BLOCKED";
    }
    internal static class EvidencePersistence
    {
        private static bool Recoverable(Exception e) => !(e is OutOfMemoryException || e is StackOverflowException || e is AccessViolationException);
        private static void Close(ref Stream stream, PersistenceResult result)
        {
            if (stream == null) return;
            var current = stream; stream = null;
            try { current.Dispose(); }
            catch (Exception e) when (Recoverable(e)) { result.PrivateCloseFailure = e; throw; }
        }
        internal static PersistenceResult Save(EvidenceInput input, Guid attemptId, IEvidenceStore store)
        {
            var r = new PersistenceResult { Stage = PersistStage.Serialize, Status = PersistStatus.NotVerified };
            Stream stream = null;
            try
            {
                if (input == null || store == null || attemptId == Guid.Empty) throw new ArgumentException("INVALID_SAVE_ARGUMENT");
                r.CaptureComplete = input.CaptureComplete;
                r.FinalName = "report-" + input.ReportId.ToString("N") + ".json";
                r.TemporaryName = "report-" + input.ReportId.ToString("N") + "-" + attemptId.ToString("N") + ".partial";
                var expected = EvidenceCodec.Envelope(EvidenceCodec.Payload(input));
                r.ExpectedEnvelopeSha256 = EvidenceCodec.Hash(expected);
                r.Stage = PersistStage.CreateTemp; stream = store.CreateNew(r.TemporaryName);
                r.Stage = PersistStage.WriteTemp; stream.Write(expected, 0, expected.Length);
                r.Stage = PersistStage.FlushTemp; store.FlushToDisk(stream);
                r.Stage = PersistStage.CloseTemp; Close(ref stream, r);
                r.Stage = PersistStage.Publish; r.PublishAttempted = true;
                store.PublishNoReplace(r.TemporaryName, r.FinalName); r.PublishReturned = true;
                r.Stage = PersistStage.OpenReadback; stream = store.OpenRead(r.FinalName);
                r.Stage = PersistStage.Readback;
                var actual = new byte[expected.Length]; int offset = 0;
                while (offset < actual.Length)
                {
                    int count = stream.Read(actual, offset, actual.Length - offset);
                    if (count <= 0 || count > actual.Length - offset) throw new InvalidDataException("READBACK_LENGTH_MISMATCH");
                    offset += count;
                }
                if (stream.ReadByte() != -1) throw new InvalidDataException("READBACK_TRAILING_BYTES");
                r.Stage = PersistStage.CloseReadback; Close(ref stream, r);
                r.Stage = PersistStage.Verify;
                if (!CryptographicOperations.FixedTimeEquals(expected, actual) || !EvidenceCodec.VerifyEnvelope(actual, r.ExpectedEnvelopeSha256))
                    throw new InvalidDataException("READBACK_INTEGRITY_MISMATCH");
                r.Stage = PersistStage.Complete; r.Status = PersistStatus.ReadbackVerified;
            }
            catch (Exception e) when (Recoverable(e)) { r.PrivateFailure = e; }
            finally
            {
                if (stream != null)
                {
                    try { Close(ref stream, r); }
                    catch (Exception e) when (Recoverable(e)) { r.PrivateCloseFailure = e; }
                }
            }
            return r;
        }
    }
}
