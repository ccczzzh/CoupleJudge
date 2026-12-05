// CoupleJudge A.5 Batch02 R1.2-A / candidate 1.0 / 2026-12-04
// SYNTHETIC ONLY. No historical file interface, no fixture creation, no execution entry point.
// Target: Windows x64, local NTFS E:; compile/review/test pending.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.Win32.SafeHandles;

namespace CJ.A5.R12A
{
    public enum FixtureCase { Normal, Empty, MissingParent, MissingLeaf, WrongLeafType,
        AncestorReparse, LeafReparse, WrongParentType, SizeMismatch, AncestorRace, LeafRace }

    public sealed class ProbeResult
    {
        public string Status { get; internal set; }
        public string Stage { get; internal set; }
        public string FailedComponent { get; internal set; }
        public int OpenedComponents { get; internal set; }
        public long? ObservedSize { get; internal set; }
        public long ExpectedSize { get; internal set; }
        public uint? NtStatus { get; internal set; }
        public int? Win32Code { get; internal set; }
        public string Scope { get { return "SYNTHETIC_ONLY"; } }
        public string HistoricalRootCause { get { return "UNKNOWN"; } }
        public string NamespaceGuarantee { get { return "NOT_RUNTIME_VERIFIED"; } }
    }

    public static class HandleMetadata
    {
        private const uint READ_ATTRIBUTES = 0x80, TRAVERSE = 0x20, SYNCHRONIZE = 0x100000;
        private const uint SHARE_READ = 1, FILE_OPEN = 1, FILE_OPENED = 1;
        private const uint SYNC_NONALERT = 0x20, OPEN_REPARSE_POINT = 0x00200000, OPEN_NO_RECALL = 0x00400000;
        private const uint OBJ_CASE_INSENSITIVE = 0x40, OBJ_DONT_REPARSE = 0x1000;
        private const uint ATTR_DIRECTORY = 0x10, ATTR_REPARSE = 0x400, ATTR_OFFLINE = 0x1000;
        private const uint ATTR_RECALL_ON_OPEN = 0x40000, ATTR_RECALL_ON_DATA_ACCESS = 0x400000;
        private const uint FILE_TYPE_DISK = 1, VOLUME_NAME_NT = 2, FILE_NAME_NORMALIZED = 0;
        private const int FileStandardInfo = 1, FileAttributeTagInfo = 9, FileIdInfo = 18;
        private static readonly string[] ProjectPrefix = { "Code", "Unity Hub", "Code", "CoupleJudge", "Testing", "Runs" };

        // Type-neutral opens: check actual type on handle before descent. No FILE_READ_DATA,
        // FILE_LIST_DIRECTORY, write, delete, generic access, or backup intent. TRAVERSE only
        // for expected directories, never used to execute anything. Omit share-write/delete;
        // do NOT infer a namespace lock solely from these share flags.
        [StructLayout(LayoutKind.Sequential)] private struct UnicodeString
        { public ushort Length, MaximumLength; public IntPtr Buffer; }
        [StructLayout(LayoutKind.Sequential)] private struct ObjectAttributes
        { public uint Length; public IntPtr RootDirectory, ObjectName; public uint Attributes; public IntPtr SecurityDescriptor, SecurityQualityOfService; }
        [StructLayout(LayoutKind.Sequential)] private struct IoStatusBlock
        { public IntPtr StatusOrPointer; public UIntPtr Information; }
        [StructLayout(LayoutKind.Sequential)] private struct AttributeTag
        { public uint Attributes, Tag; }
        [StructLayout(LayoutKind.Sequential)] private struct StandardInfo
        { public long AllocationSize, EndOfFile; public uint NumberOfLinks; public byte DeletePending, Directory; }
        [StructLayout(LayoutKind.Sequential)] private struct IdInfo
        { public ulong VolumeSerial, IdLow, IdHigh; }

        [DllImport("ntdll.dll", ExactSpelling=true)] private static extern int NtCreateFile(
            out IntPtr handle, uint access, ref ObjectAttributes oa, out IoStatusBlock iosb,
            IntPtr allocationSize, uint attributes, uint share, uint disposition, uint options,
            IntPtr eaBuffer, uint eaLength);
        [DllImport("ntdll.dll", ExactSpelling=true)] private static extern uint RtlNtStatusToDosError(int status);
        [DllImport("kernel32.dll", ExactSpelling=true, CharSet=CharSet.Unicode, SetLastError=true)]
        private static extern uint QueryDosDeviceW(string name, [Out] char[] target, int max);
        [DllImport("kernel32.dll", ExactSpelling=true, SetLastError=true)]
        private static extern uint GetFileType(SafeFileHandle handle);
        [DllImport("kernel32.dll", ExactSpelling=true, CharSet=CharSet.Unicode, SetLastError=true)]
        private static extern uint GetFinalPathNameByHandleW(SafeFileHandle handle, StringBuilder path, uint length, uint flags);
        [DllImport("kernel32.dll", ExactSpelling=true, CharSet=CharSet.Unicode, SetLastError=true)]
        [return:MarshalAs(UnmanagedType.Bool)] private static extern bool GetVolumeInformationByHandleW(
            SafeFileHandle handle, IntPtr volumeName, uint volumeNameSize, out uint volumeSerial,
            out uint maxComponentLength, out uint flags, StringBuilder fsName, uint fsNameSize);
        [DllImport("kernel32.dll", EntryPoint="GetFileInformationByHandleEx", ExactSpelling=true, SetLastError=true)]
        [return:MarshalAs(UnmanagedType.Bool)] private static extern bool GetTag(SafeFileHandle handle, int kind, out AttributeTag info, uint size);
        [DllImport("kernel32.dll", EntryPoint="GetFileInformationByHandleEx", ExactSpelling=true, SetLastError=true)]
        [return:MarshalAs(UnmanagedType.Bool)] private static extern bool GetStandard(SafeFileHandle handle, int kind, out StandardInfo info, uint size);
        [DllImport("kernel32.dll", EntryPoint="GetFileInformationByHandleEx", ExactSpelling=true, SetLastError=true)]
        [return:MarshalAs(UnmanagedType.Bool)] private static extern bool GetId(SafeFileHandle handle, int kind, out IdInfo info, uint size);

        private sealed class Stop : Exception
        {
            public readonly string Code;
            public readonly uint? Nt;
            public readonly int? Win32;
            public Stop(string code, uint? nt=null, int? win32=null) { Code=code; Nt=nt; Win32=win32; }
        }
        private static void Require(bool condition, string code) { if (!condition) throw new Stop(code); }
        private static Stop Win32Failure(string code) { return new Stop(code, null, Marshal.GetLastWin32Error()); }
        private static string OpenError(int status, int win32, bool dir)
        {
            uint s=unchecked((uint)status);
            if (s==0xC000050B || s==0xC0000279 || s==0xC0000280) return "REPARSE_BLOCKED";
            if (s==0xC0000103 || s==0xC00000BA) return "WRONG_OBJECT_TYPE";
            if (win32==2 || win32==3) return dir ? "MISSING_PARENT" : "MISSING_LEAF";
            if (win32==5) return "ACCESS_DENIED";
            if (win32==32 || win32==33) return "SHARING_OR_LOCK_CONFLICT";
            return "NATIVE_OPEN_FAILED";
        }
        private static string MapE()
        {
            char[] buf = new char[4096];
            uint n=QueryDosDeviceW("E:",buf,buf.Length);
            if(n==0) throw Win32Failure("E_MAPPING_QUERY_FAILED");
            Require(n<=buf.Length,"E_MAPPING_LENGTH_INVALID");
            int z=Array.IndexOf(buf,'\0');
            Require(z>0,"E_MAPPING_FORMAT_INVALID");
            string target=new string(buf,0,z);
            // Only the current mapping (first string); reject SUBST/UNC/device aliases.
            Require(Regex.IsMatch(target,@"\A\\Device\\HarddiskVolume[1-9][0-9]*\z",RegexOptions.CultureInvariant),"E_MAPPING_UNSUPPORTED");
            return target;
        }
        private static void CheckSingle(string s)
        {
            Require(s!=null && Regex.IsMatch(s,@"\A[A-Za-z0-9][A-Za-z0-9_. -]{0,127}\z",RegexOptions.CultureInvariant)
                && !s.EndsWith(".",StringComparison.Ordinal) && !s.EndsWith(" ",StringComparison.Ordinal)
                && s!="." && s!="..", "INVALID_COMPONENT");
            string stem=s.Split('.')[0].ToUpperInvariant();
            Require(!Regex.IsMatch(stem,@"\A(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])\z",RegexOptions.CultureInvariant),"DEVICE_NAME_BLOCKED");
        }
        private static SafeFileHandle NativeOpen(SafeFileHandle parent, string name, bool dir, bool isRoot)
        {
            if(isRoot) Require(parent==null && Regex.IsMatch(name,@"\A\\Device\\HarddiskVolume[1-9][0-9]*\\\z",RegexOptions.CultureInvariant),"ROOT_NAME_INVALID");
            else { Require(parent!=null && !parent.IsInvalid && !parent.IsClosed,"PARENT_HANDLE_INVALID"); CheckSingle(name); }
            IntPtr str=IntPtr.Zero, us=IntPtr.Zero; bool held=false;
            try {
                if(parent!=null) parent.DangerousAddRef(ref held);
                str=Marshal.StringToHGlobalUni(name);
                int bytes=checked(name.Length*2);
                var u=new UnicodeString{Length=checked((ushort)bytes),MaximumLength=checked((ushort)(bytes+2)),Buffer=str};
                us=Marshal.AllocHGlobal(Marshal.SizeOf<UnicodeString>());
                Marshal.StructureToPtr(u,us,false);
                var oa=new ObjectAttributes{Length=(uint)Marshal.SizeOf<ObjectAttributes>(),RootDirectory=parent==null?IntPtr.Zero:parent.DangerousGetHandle(),ObjectName=us,Attributes=OBJ_CASE_INSENSITIVE|OBJ_DONT_REPARSE};
                IntPtr raw; IoStatusBlock io;
                int status=NtCreateFile(out raw,READ_ATTRIBUTES|SYNCHRONIZE|(dir?TRAVERSE:0u),ref oa,out io,IntPtr.Zero,0,SHARE_READ,FILE_OPEN,SYNC_NONALERT|OPEN_REPARSE_POINT|OPEN_NO_RECALL,IntPtr.Zero,0);
                if(status!=0) {
                    if(status>=0 && raw!=IntPtr.Zero && raw!=new IntPtr(-1)) new SafeFileHandle(raw,true).Dispose();
                    int win=unchecked((int)RtlNtStatusToDosError(status));
                    throw new Stop(OpenError(status,win,dir),unchecked((uint)status),win);
                }
                var h=new SafeFileHandle(raw,true);
                if(h.IsInvalid || io.Information.ToUInt64()!=FILE_OPENED) { h.Dispose(); throw new Stop("NATIVE_OPEN_RESULT_INVALID"); }
                return h;
            } finally {
                if(us!=IntPtr.Zero) Marshal.FreeHGlobal(us);
                if(str!=IntPtr.Zero) Marshal.FreeHGlobal(str);
                if(held) parent.DangerousRelease();
            }
        }
        private static string NormalizedName(SafeFileHandle h)
        {
            var b=new StringBuilder(4096);
            uint n=GetFinalPathNameByHandleW(h,b,(uint)b.Capacity,VOLUME_NAME_NT|FILE_NAME_NORMALIZED);
            if(n==0) throw Win32Failure("HANDLE_NAME_QUERY_FAILED");
            Require(n<b.Capacity,"HANDLE_NAME_TOO_LONG");
            return b.ToString();
        }
        private static IdInfo Identity(SafeFileHandle h)
        {
            IdInfo id;
            if(!GetId(h,FileIdInfo,out id,(uint)Marshal.SizeOf<IdInfo>())) throw Win32Failure("HANDLE_ID_QUERY_FAILED");
            Require(id.IdLow!=0 || id.IdHigh!=0,"HANDLE_ID_INVALID");
            return id;
        }
        private static bool Same(IdInfo a, IdInfo b) { return a.VolumeSerial==b.VolumeSerial && a.IdLow==b.IdLow && a.IdHigh==b.IdHigh; }
        private static void TagGuard(SafeFileHandle h, bool dir)
        {
            Require(GetFileType(h)==FILE_TYPE_DISK,"NON_DISK_HANDLE");
            AttributeTag tag;
            if(!GetTag(h,FileAttributeTagInfo,out tag,(uint)Marshal.SizeOf<AttributeTag>())) throw Win32Failure("HANDLE_ATTRIBUTE_QUERY_FAILED");
            Require((tag.Attributes&ATTR_REPARSE)==0 && tag.Tag==0,"REPARSE_BLOCKED");
            Require((tag.Attributes&(ATTR_OFFLINE|ATTR_RECALL_ON_OPEN|ATTR_RECALL_ON_DATA_ACCESS))==0,"OFFLINE_OR_RECALL_BLOCKED");
            Require(((tag.Attributes&ATTR_DIRECTORY)!=0)==dir,"WRONG_OBJECT_TYPE");
        }
        private static StandardInfo StandardGuard(SafeFileHandle h,bool dir)
        {
            StandardInfo std;
            if(!GetStandard(h,FileStandardInfo,out std,(uint)Marshal.SizeOf<StandardInfo>())) throw Win32Failure("HANDLE_STANDARD_QUERY_FAILED");
            Require(std.Directory==(dir?1:0) && std.DeletePending==0,"WRONG_TYPE_OR_DELETE_PENDING");
            Require(std.EndOfFile>=0 && std.NumberOfLinks>0,"INVALID_STANDARD_METADATA");
            // Do not publish a size for multiply linked files. The standard query itself is metadata.
            if(!dir) Require(std.NumberOfLinks==1,"MULTIPLE_LINKS_BLOCKED");
            return std;
        }
        private static void NameGuard(SafeFileHandle h,string expected)
        {
            Require(String.Equals(NormalizedName(h),expected,StringComparison.OrdinalIgnoreCase),"HANDLE_NAMESPACE_NAME_MISMATCH");
        }
        private static void RootGuard(SafeFileHandle h,string device)
        {
            TagGuard(h,true); StandardGuard(h,true);
            NameGuard(h,device+"\\");
            var fs=new StringBuilder(32); uint serial, max, flags;
            if(!GetVolumeInformationByHandleW(h,IntPtr.Zero,0,out serial,out max,out flags,fs,(uint)fs.Capacity)) throw Win32Failure("VOLUME_INFO_FAILED");
            Require(fs.ToString()=="NTFS","NON_NTFS_BLOCKED");
            Require(MapE()==device,"E_MAPPING_CHANGED");
        }
        private static string CaseName(FixtureCase c)
        {
            switch(c) {
                case FixtureCase.Normal:return "Normal"; case FixtureCase.Empty:return "Empty";
                case FixtureCase.MissingParent:return "MissingParent"; case FixtureCase.MissingLeaf:return "MissingLeaf";
                case FixtureCase.WrongLeafType:return "WrongLeafType"; case FixtureCase.AncestorReparse:return "AncestorReparse";
                case FixtureCase.LeafReparse:return "LeafReparse"; case FixtureCase.WrongParentType:return "WrongParentType";
                case FixtureCase.SizeMismatch:return "SizeMismatch"; case FixtureCase.AncestorRace:return "AncestorRace";
                case FixtureCase.LeafRace:return "LeafRace"; default:throw new Stop("INVALID_FIXTURE_CASE");
            }
        }
        // No arbitrary path argument. Fixed synthetic namespace and fixed leaf only.
        // Caller must NOT invoke until separately approved fixture builder and launcher exist.
        public static ProbeResult ProbeSynthetic(Guid fixtureId, FixtureCase scenario)
        {
            var r=new ProbeResult{Status="BLOCKED",Stage="PREFLIGHT",ExpectedSize=scenario==FixtureCase.Empty?0:16};
            var handles=new List<SafeFileHandle>(); var ids=new List<IdInfo>(); var expectedNames=new List<string>();
            try {
                Require(RuntimeInformation.IsOSPlatform(OSPlatform.Windows) && RuntimeInformation.ProcessArchitecture==Architecture.X64,"UNSUPPORTED_PLATFORM");
                Require(fixtureId!=Guid.Empty,"INVALID_FIXTURE_ID");
                Require(Marshal.SizeOf<UnicodeString>()==16 && Marshal.SizeOf<ObjectAttributes>()==48 && Marshal.SizeOf<IoStatusBlock>()==16 && Marshal.SizeOf<StandardInfo>()==24 && Marshal.SizeOf<IdInfo>()==24 && Marshal.SizeOf<AttributeTag>()==8,"ABI_LAYOUT_MISMATCH");
                string testCase=CaseName(scenario);
                var names=new List<string>(ProjectPrefix){"CJ_A5_R12A_FIXTURE_"+fixtureId.ToString("N"),testCase,"leaf.dat"};
                foreach(string name in names) CheckSingle(name);
                r.Stage="ROOT_OPEN"; r.FailedComponent="E:";
                string device=MapE(); var root=NativeOpen(null,device+"\\",true,true); handles.Add(root);
                RootGuard(root,device); ids.Add(Identity(root)); expectedNames.Add(device+"\\");
                for(int i=0;i<names.Count;i++) {
                    bool dir=i<names.Count-1; r.FailedComponent=names[i]; r.Stage="RELATIVE_OPEN";
                    // Revalidate the retained parent handle, not a reopened pathname.
                    // These checks improve diagnosis but are NOT a proof of namespace locking.
                    var parent=handles[handles.Count-1];
                    r.Stage="PARENT_HANDLE_GUARD"; r.FailedComponent=i==0?"E:":names[i-1];
                    TagGuard(parent,true); StandardGuard(parent,true);
                    NameGuard(parent,expectedNames[expectedNames.Count-1]);
                    Require(Same(Identity(parent),ids[ids.Count-1]),"PARENT_HANDLE_ID_CHANGED");
                    r.Stage="RELATIVE_OPEN"; r.FailedComponent=names[i];
                    var child=NativeOpen(parent,names[i],dir,false); handles.Add(child);
                    string expectedName=expectedNames[expectedNames.Count-1].TrimEnd('\\')+"\\"+names[i];
                    expectedNames.Add(expectedName);
                    r.Stage="HANDLE_ATTRIBUTE"; TagGuard(child,dir);
                    r.Stage="HANDLE_STANDARD"; StandardGuard(child,dir);
                    r.Stage="HANDLE_NAME"; NameGuard(child,expectedName);
                    r.Stage="HANDLE_ID"; var id=Identity(child); Require(id.VolumeSerial==ids[0].VolumeSerial,"VOLUME_CHANGED"); ids.Add(id);
                    r.OpenedComponents++;
                }
                r.Stage="LEAF_METADATA"; r.FailedComponent="leaf.dat"; var leaf=handles[handles.Count-1];
                var metadata=StandardGuard(leaf,false); TagGuard(leaf,false);
                // All metadata queries use the already opened objects. Rechecks catch some
                // changes; they are NOT evidence of complete namespace immutability.
                r.Stage="HELD_CHAIN_POSTCHECK";
                for(int i=0;i<handles.Count;i++) {
                    r.FailedComponent=i==0?"E:":names[i-1]; bool dir=i<handles.Count-1;
                    TagGuard(handles[i],dir); StandardGuard(handles[i],dir); NameGuard(handles[i],expectedNames[i]);
                    Require(Same(Identity(handles[i]),ids[i]),"HANDLE_ID_CHANGED");
                }
                Require(MapE()==device,"E_MAPPING_CHANGED");
                r.Stage="LEAF_METADATA_POSTCHECK"; r.FailedComponent="leaf.dat";
                var after=StandardGuard(leaf,false); TagGuard(leaf,false);
                Require(metadata.EndOfFile==after.EndOfFile,"SIZE_CHANGED_DURING_OBSERVATION");
                r.ObservedSize=after.EndOfFile;
                r.Status=after.EndOfFile==r.ExpectedSize?"SYNTHETIC_HANDLE_OBSERVATION":"SIZE_MISMATCH_METADATA_ONLY";
                r.Stage="COMPLETE"; r.FailedComponent=null;
            } catch(Stop ex) { r.Status=ex.Code; r.NtStatus=ex.Nt; r.Win32Code=ex.Win32; }
              catch(Exception) { r.Status="UNCLASSIFIED_MANAGED_FAILURE"; }
            finally { for(int i=handles.Count-1;i>=0;i--) handles[i].Dispose(); }
            return r;
        }
    }
}
