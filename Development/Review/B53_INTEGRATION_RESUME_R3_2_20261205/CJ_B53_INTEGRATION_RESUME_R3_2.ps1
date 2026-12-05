#Requires -Version 7.6.10
# R3.2 REVIEW CANDIDATE ONLY; no execution without independent exact-source approval,
# canonical adoption, Windows containment prerequisites and separate scoped authorization.
# Single controller entry, no worker mode. Reviewed observer retains outer Job Object,
# 30-minute lifetime, actual controller exit and independent evidence verification.
# Controller-only output is provisional; no real DB, Docker, product change or release.
[CmdletBinding(PositionalBinding=$false)]
param(
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedSourceSha256,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ObserverSourceSha256,
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$ReviewReference,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$ApprovedGovernanceMain,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$ApprovedRegistryBlob,
    [switch]$AuthorizeSyntheticMigration,
    [switch]$ExclusiveTrustedSession
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Write-Host "$([char]27)[1;38;2;0;160;210m===== B5.3 BACKEND INTEGRATION RESUME R3.2 =====$([char]27)[0m"
$ProjectRoot = 'E:\Code\Unity Hub\Code\CoupleJudge'
$GitExe = 'D:\Program Files\Git\cmd\git.exe'
$TechnicalBase = 'f6ff398ae7d953fe2917eb1057907285df4fb15a'
$PreviousMain = 'fa5334f3b8c70ded5f8afbbc963fde4638067831'
$PR66Main = 'a389bd9f8dda1c9eec2207bf9ad63ce4f574a652'
$R2GovernanceMain = 'a4bf3a4c2782653f5ce253fa439202e1369ab9e1'
$R2RegistryBlob = 'b40293353a72f75ea2c7a0b8a02847b91a51c291'
$PR68Main = '62fcaba2f10496a31e9fe9f76c276c8434030cd8'
$PreparationMain = '7d90f5ac682e73f10e89a32686199014c6ead4b4'
$PreparationRegistryBlob = 'b053f72de1559dd9e76077d0e09b55a36f18617b'
$GovernanceMain = $ApprovedGovernanceMain.ToLowerInvariant()
$RegistryBlob = $ApprovedRegistryBlob.ToLowerInvariant()
$ExpectedSourceSha256=$ExpectedSourceSha256.ToLowerInvariant()
$ObserverSourceSha256=$ObserverSourceSha256.ToLowerInvariant()
$CurrentRegistryVersion='NOT_VERIFIED';$CurrentRegistryCount=$null;$CurrentLLVersion='NOT_VERIFIED'
$RejectedR31SourceHash='d2fff4596e77e8328d1cf30cff5b88e8cc870bd6aae8994e70d19eb4fa3afb86'
$RejectedR31Checkpoint='9968460c597d1de3a088e7e79f4257beff251071'
$Recovered0010Checkpoint='b5fce0fda1781092158d3646d854348a51b87a6e'
$ExpectedProbeHash='9e5b2243edaf56e1cba48c34255cf45654665114bc4572d201aabdc2b7aa38e8'
$ExpectedHttpHash='cc365dc3ba19c695fb60c0ebdf7a1e4b5afba48a5b6cd672f0f57fbdffcb6982'
$ExpectedMigrationHash='dd09967070ab80e014ac78d61e71a175b243d545fd3b097c37e47e52f8d1133f'
$Expected0010Sha256='b787eb22804b64eacd6d47419ba3d46b44b36958d94360886ff888fb5d27fad1'
$OriginalR3Hash = '446e0246e81b35923a27a4d4fcd3a4830bd7875897648bf2bfd68f364838dea2'
$Candidate = Join-Path $ProjectRoot 'Development\Stage\B53_INT_d43591484b76'
$Venv = Join-Path $ProjectRoot '.venv'
$Python = Join-Path $Venv 'Scripts\python.exe'
$ExpectedPythonHash = '72b29481593c5da37c99248c82777fbfb56217ea7809b771bc760d0a9ecb179b'
# Registry 1.92, owner adoption and independent review 6205397326 at PR67.
# Exact expected identities for this scope; not independent vendor certification.
$ExpectedCfgHash = '97c01973f045303c8e0a51f494262e840f2acd6d9171fc575ba8407e83b480e8'
$ExpectedBaseExe = 'D:\Python 3\python.exe'
$ExpectedBaseHash = '85b71d8c6ec1905935f74be0c9869aae198d00e98f39df699ec66f9c5a84cecd'
$ExpectedStableDllHash = '76e7fd69a01081726308317d6e502721c2ba6792b48880dc1ef649c755788db7'
$ExpectedVersionDllHash = 'e820bf024efd2b56bb2b82791e6b6ddc7303f070f8e72cba7637482a8a906238'
$ExpectedBaseVersion = '3.13.15'
$GitHashExpected = 'c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9'
$PwshHashExpected = 'e94166ed9f376559c1359bafb08bc49e463a494c330f67644ec1d9f1ffeb5ee5'
$PriorReport = Join-Path $ProjectRoot 'Testing\Runs\CJ_B53_INTEGRATION_20261205_184119_54a399a948ab4b2caf0cdca2e372382e\FINAL_REPORT.json'
$PriorReportHash = 'c143ba5838c013e17168e011d9776ed8742666627448f420db012110ab1c4e96'
$PriorSource = Join-Path $ProjectRoot 'Testing\Scripts\CJ_B53_INTEGRATION_EXECUTE_R1.ps1'
$PriorSourceHash = 'ebc94918f13a80529d1731d321b167e36b251320bef3199ebc292ca49143ab25'
$BlockedResumeSource = Join-Path $ProjectRoot 'Testing\Scripts\CJ_B53_INTEGRATION_RESUME_R1.ps1'
$BlockedResumeSourceHash = '1fe96c3bd5bb73e322333c0bdb246f157c1d4b4abc41b803723c4bf5de2e6b20'
$BlockedResumeReport = Join-Path $ProjectRoot 'Testing\Runs\CJ_B53_INTEGRATION_RESUME_20261205_185913_cdbaf4c1f9df42c3a4299cb8d99a51a5\FINAL_REPORT.json'
$BlockedResumeReportHash = 'f4f53daf4996316e038aa12eb1723b216509f940f209035510ccbf41247e43b4'
$R2Source = Join-Path $ProjectRoot 'Testing\Scripts\CJ_B53_INTEGRATION_RESUME_R2.ps1'
$R2SourceHash = '547f7400e1fbd9d5e0feaa26c13e42892f4594985cb5431d6d3afd3048782b0c'
$R2Report = Join-Path $ProjectRoot 'Testing\Runs\CJ_B53_INTEGRATION_RESUME_20261205_192457_8b6e4abde68842bfbe18d2ac4cedf61c\FINAL_REPORT.json'
$R2ReportHash = '223f518b5bb4785fa7c87aa38702cd7d572bb41602ae9a7b577eba50f0687088'
$HttpScope='NOT_EXECUTED'; $MigrationScope='NOT_EXECUTED'
$Checks = [ordered]@{}
$GitCalls = [System.Collections.Generic.List[object]]::new()
$PythonCalls = [System.Collections.Generic.List[object]]::new()
$RunDir = $null; $OwnedRun=$false; $ReportPath = $null; $ReportHash = $null; $ReportFailure = $null
$SourceHash = $null; $Stage = 'INITIAL'; $Status = 'BLOCKED'; $Failure = $null; $ExitCode = 1
$Backend = 'NOT_EXECUTED'; $TestExit = $null; $Dependency = 'NOT_EXECUTED'
$TargetPins = @'
{"backend/app/api/decision_constraints.py":"1c141b1ed6b431d86cdbf5bc0ad182577257b85d","backend/app/api/decisions.py":"17d07d9a9e3b817c9154185a918cfc16c49e06a9","backend/app/models/decision.py":"a0daca67eb43e96efbac12c39834181e8f9d6472","backend/app/schemas/decision_constraints.py":"6d50daea25a7521bd2c89d68c408a44666dbccae","backend/app/schemas/decisions.py":"73d94f82ef5b4a27e996f473f518ab9c9673d030","backend/app/schemas/outcome_reviews.py":"3e7ee5c4c405a3823e8847a9915e520a40d526ae","backend/app/services/couple_business_write.py":"2c39ac7481900b465f28cfab44a17eb09c19fbee","backend/app/services/decision_constraints.py":"1b88e5214224ee6c4364febcce20394a0f5cb3f6","backend/app/services/decision_proposals.py":"f6b217262b7a6a9d7bc6c62e5f88f3faf4d960bf","backend/app/services/g01_business_write_safe_send_candidate.py":"eb899997fa561af4aef9d029e4cefcfce53776bd","backend/app/services/g01_couple_me_safe_send_candidate.py":"911042a0f6f3fb6d448912275083f0fd4dff7155","backend/app/services/outcome_reviews.py":"4b02cb6cbad4788afdfc424a6f87f8df1cd2f46a","backend/migrations/versions/0010_b53_edit_revision.py":"48b5d2a22859f01fe6dd09ab60ed743f55760f76","frontend/src/pages/decisions/index.tsx":"ccc4b280509eb990965817935267b5c8ed368423","frontend/src/services/api-client.ts":"76aa6032f3439f20e8e5b23493033e5b97328969","frontend/src/services/decision-api.ts":"a6367241508553cca384816e44ac30532ba7c528","frontend/src/pages/my-proposal/index.tsx":"ce61cb647f543671a096a7154b9606ce3f5fed8e","backend/tests/test_decision_proposals.py":"e48dad38ec58d7ee298d54a6be6c504fba41101c","backend/tests/test_couple_linking.py":"ae8204a5f159a66ea4d56354e5a757874d114f3a","backend/tests/test_http_concurrency_revision.py":"4f88d52a6c8c34617b15d235fbd08cb2295a5edc","backend/tests/test_step28d_expected_revision.py":"e1ea22f12545609a4f2e9c7013821fa307ee08d7","backend/tests/test_step09_api.py":"6c5c7b84f97fa49af61217fb553b5b456c47689c","backend/tests/test_step22_8_invitations.py":"60d9a975f70a3b0e8bf84f0350ad4c88a01b83cf","backend/tests/test_step13_outcome_reviews.py":"a0949bef481b887e7e4ac074b3fc92ef1134b23e"}
'@ | ConvertFrom-Json -AsHashtable

$NativeCode=@'
using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using Microsoft.Win32.SafeHandles;

// Native Windows handle and process containment. No admin rights or policy changes.
public static class B53R31Native {
    const uint READ_ATTR=0x80, READ_DATA=0x80000000, SHARE_READ=1, SHARE_WRITE=2, OPEN_EXISTING=3, CREATE_NEW=1;
    const uint BACKUP_SEMANTICS=0x02000000, OPEN_REPARSE_POINT=0x00200000, REPARSE=0x400, DIRECTORY=0x10;
    [StructLayout(LayoutKind.Sequential)] struct Info { public uint attributes; public System.Runtime.InteropServices.ComTypes.FILETIME creation,access,write; public uint volume,sizeHigh,sizeLow,links,indexHigh,indexLow; }
    [StructLayout(LayoutKind.Sequential)] struct SA { public int length; public IntPtr descriptor; [MarshalAs(UnmanagedType.Bool)] public bool inherit; }
    [StructLayout(LayoutKind.Sequential,CharSet=CharSet.Unicode)] struct SI { public int cb; public string reserved,desktop,title; public int x,y,xSize,ySize,xCount,yCount,fill,flags; public short show,reserved2; public IntPtr reservedPtr,input,output,error; }
    [StructLayout(LayoutKind.Sequential)] struct SX { public SI si; public IntPtr attrs; }
    [StructLayout(LayoutKind.Sequential)] struct PI { public IntPtr process,thread; public uint pid,tid; }
    [StructLayout(LayoutKind.Sequential)] struct BasicLimits { public long perProcess,perJob; public uint flags; public UIntPtr minWorking,maxWorking; public uint activeLimit; public UIntPtr affinity; public uint priority,scheduling; }
    [StructLayout(LayoutKind.Sequential)] struct IOCounts { public ulong a,b,c,d,e,f; }
    [StructLayout(LayoutKind.Sequential)] struct ExtendedLimits { public BasicLimits basic; public IOCounts io; public UIntPtr processMem,jobMem,peakProcess,peakJob; }
    [StructLayout(LayoutKind.Sequential)] struct Accounting { public long a,b,c,d; public uint faults,total,active,terminated; }
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,ExactSpelling=true,SetLastError=true)] static extern SafeFileHandle CreateFileW(string name,uint access,uint share,IntPtr sa,uint disposition,uint flags,IntPtr template);
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,ExactSpelling=true,SetLastError=true)] static extern SafeFileHandle CreateFileW(string name,uint access,uint share,ref SA sa,uint disposition,uint flags,IntPtr template);
    [DllImport("kernel32.dll",SetLastError=true)] static extern bool GetFileInformationByHandle(SafeFileHandle h,out Info info);
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,ExactSpelling=true,SetLastError=true)] static extern uint GetFinalPathNameByHandleW(SafeFileHandle h,StringBuilder b,uint len,uint flags);
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,ExactSpelling=true,SetLastError=true)] static extern bool CreateDirectoryW(string path,ref SA sa);
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,ExactSpelling=true,SetLastError=true)] static extern IntPtr CreateJobObjectW(IntPtr sa,string name);
    [DllImport("kernel32.dll",SetLastError=true)] static extern bool SetInformationJobObject(IntPtr job,int kind,ref ExtendedLimits info,uint size);
    [DllImport("kernel32.dll",SetLastError=true)] static extern bool QueryInformationJobObject(IntPtr job,int kind,out Accounting info,uint size,IntPtr returned);
    [DllImport("kernel32.dll",SetLastError=true)] static extern bool TerminateJobObject(IntPtr job,uint exit);
    [DllImport("kernel32.dll",SetLastError=true)] static extern bool InitializeProcThreadAttributeList(IntPtr list,int count,int flags,ref IntPtr size);
    [DllImport("kernel32.dll",SetLastError=true)] static extern bool UpdateProcThreadAttribute(IntPtr list,uint flags,IntPtr attr,IntPtr value,IntPtr size,IntPtr prev,IntPtr returned);
    [DllImport("kernel32.dll")] static extern void DeleteProcThreadAttributeList(IntPtr list);
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,ExactSpelling=true,SetLastError=true)] static extern bool CreateProcessW(string application,StringBuilder command,IntPtr pa,IntPtr ta,bool inherit,uint flags,IntPtr env,string cwd,ref SX si,out PI pi);
    [DllImport("kernel32.dll",SetLastError=true)] static extern uint WaitForSingleObject(IntPtr h,uint ms);
    [DllImport("kernel32.dll",SetLastError=true)] static extern bool GetExitCodeProcess(IntPtr h,out uint exit);
    [DllImport("kernel32.dll",SetLastError=true)] static extern bool CloseHandle(IntPtr h);
    static Exception Error(string step) { return new IOException(step+": "+new Win32Exception(Marshal.GetLastWin32Error()).Message); }
    static void Require(bool ok,string step) { if(!ok) throw Error(step); }
    static Info Identity(SafeFileHandle h) { Info i; Require(GetFileInformationByHandle(h,out i),"FILE_IDENTITY"); return i; }
    static void Check(SafeFileHandle h,string path,bool directory) {
        if(h.IsInvalid) throw Error("OPEN_OBJECT");
        Info i=Identity(h); if((i.attributes&REPARSE)!=0 || ((i.attributes&DIRECTORY)!=0)!=directory || (!directory && i.links!=1)) throw new IOException("UNEXPECTED_OBJECT_TYPE_OR_LINK");
        StringBuilder b=new StringBuilder(32768); uint n=GetFinalPathNameByHandleW(h,b,(uint)b.Capacity,0); if(n==0||n>=b.Capacity) throw Error("FINAL_PATH");
        string actual=b.ToString(); if(actual.StartsWith(@"\\?\",StringComparison.Ordinal)) actual=actual.Substring(4);
        if(!String.Equals(Path.GetFullPath(actual).TrimEnd('\\'),Path.GetFullPath(path).TrimEnd('\\'),StringComparison.OrdinalIgnoreCase)) throw new IOException("OBJECT_FINAL_PATH_MISMATCH");
    }
    public static SafeFileHandle DirectoryLock(string path) {
        var h=CreateFileW(path,READ_ATTR|1,SHARE_READ|SHARE_WRITE,IntPtr.Zero,OPEN_EXISTING,BACKUP_SEMANTICS|OPEN_REPARSE_POINT,IntPtr.Zero);
        try { Check(h,path,true); return h; } catch { h.Dispose(); throw; }
    }
    public static FileStream FileLock(string path) {
        var h=CreateFileW(path,READ_DATA,SHARE_READ,IntPtr.Zero,OPEN_EXISTING,OPEN_REPARSE_POINT,IntPtr.Zero);
        try { Check(h,path,false); return new FileStream(h,FileAccess.Read); } catch { h.Dispose(); throw; }
    }
    public static void NewDirectory(string path,byte[] descriptor) {
        IntPtr ptr=Marshal.AllocHGlobal(descriptor.Length);
        try { Marshal.Copy(descriptor,0,ptr,descriptor.Length); SA sa=new SA{length=Marshal.SizeOf<SA>(),descriptor=ptr,inherit=false}; Require(CreateDirectoryW(path,ref sa),"CREATE_NEW_OWNED_DIRECTORY"); } finally { Marshal.FreeHGlobal(ptr); }
    }
    public static string Sha256(FileStream f) { f.Position=0; using(var h=SHA256.Create()) { string s=Convert.ToHexString(h.ComputeHash(f)).ToLowerInvariant(); f.Position=0; return s; } }
    public static string GitBlob(FileStream f) { f.Position=0; using(var h=IncrementalHash.CreateHash(HashAlgorithmName.SHA1)) { h.AppendData(Encoding.ASCII.GetBytes("blob "+f.Length+"\0")); byte[] b=new byte[65536]; int n; while((n=f.Read(b,0,b.Length))>0) h.AppendData(b,0,n); f.Position=0; return Convert.ToHexString(h.GetHashAndReset()).ToLowerInvariant(); } }
    public static string ReadText(FileStream f) { f.Position=0; using(var r=new StreamReader(f,new UTF8Encoding(false,true),true,4096,true)){string s=r.ReadToEnd(); f.Position=0; return s;} }
    public static string Quote(string arg) { var b=new StringBuilder("\""); int slashes=0; foreach(char c in arg){ if(c=='\\'){slashes++;continue;} if(c=='\"'){b.Append('\\',slashes*2+1);b.Append(c);} else {b.Append('\\',slashes);b.Append(c);} slashes=0;} b.Append('\\',slashes*2);b.Append('"');return b.ToString(); }
    public sealed class Result { public bool Started; public bool TimedOut; public bool TreeEmpty; public long? ExitCode; public string PrimaryFailure; public string CleanupFailure; }
    static uint Active(IntPtr job) { Accounting a; Require(QueryInformationJobObject(job,1,out a,(uint)Marshal.SizeOf<Accounting>(),IntPtr.Zero),"JOB_ACCOUNTING"); return a.active; }
    static bool Drain(IntPtr job) { for(int i=0;i<200;i++){if(Active(job)==0)return true;System.Threading.Thread.Sleep(50);}return Active(job)==0; }
    [DllImport("kernel32.dll",SetLastError=true)] static extern bool IsProcessInJob(IntPtr process,IntPtr job,[MarshalAs(UnmanagedType.Bool)] out bool member);
    [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll",EntryPoint="QueryInformationJobObject",SetLastError=true)] static extern bool QueryCurrentLimits(IntPtr job,int kind,out ExtendedLimits info,uint size,IntPtr returned);
    public static void RequireCurrentKillOnCloseJob() {
        bool member; Require(IsProcessInJob(GetCurrentProcess(),IntPtr.Zero,out member),"CURRENT_JOB_MEMBERSHIP");
        if(!member) throw new IOException("CONTROLLER_NOT_IN_JOB");
        ExtendedLimits limits; Require(QueryCurrentLimits(IntPtr.Zero,9,out limits,(uint)Marshal.SizeOf<ExtendedLimits>(),IntPtr.Zero),"CURRENT_JOB_LIMITS");
        if((limits.basic.flags&0x2000)==0 || (limits.basic.flags&0x1800)!=0) throw new IOException("CONTROLLER_JOB_LIMITS_REJECTED");
    }
    // Atomic job assignment + explicit inherited handle list, no uncontained Process.Start interval.
    public static Result Run(string exe,string[] args,string cwd,Dictionary<string,string> env,string stdout,string stderr,uint timeout) {
        var result=new Result(); IntPtr job=IntPtr.Zero,attrs=IntPtr.Zero,jobPtr=IntPtr.Zero,handles=IntPtr.Zero,environment=IntPtr.Zero; bool initialized=false; PI pi=new PI(); SafeFileHandle so=null,se=null,si=null;
        try {
            job=CreateJobObjectW(IntPtr.Zero,null); Require(job!=IntPtr.Zero,"CREATE_JOB");
            ExtendedLimits limits=new ExtendedLimits(); limits.basic.flags=0x2000; // KILL_ON_JOB_CLOSE
            Require(SetInformationJobObject(job,9,ref limits,(uint)Marshal.SizeOf<ExtendedLimits>()),"JOB_LIMITS");
            SA sa=new SA{length=Marshal.SizeOf<SA>(),inherit=true};
            so=CreateFileW(stdout,0x40000000|READ_ATTR,SHARE_READ,ref sa,CREATE_NEW,OPEN_REPARSE_POINT,IntPtr.Zero); Check(so,stdout,false);
            se=CreateFileW(stderr,0x40000000|READ_ATTR,SHARE_READ,ref sa,CREATE_NEW,OPEN_REPARSE_POINT,IntPtr.Zero); Check(se,stderr,false);
            si=CreateFileW("NUL",READ_DATA,SHARE_READ|SHARE_WRITE,ref sa,OPEN_EXISTING,0,IntPtr.Zero); if(si.IsInvalid)throw Error("OPEN_NULL_STDIN");
            IntPtr size=IntPtr.Zero; InitializeProcThreadAttributeList(IntPtr.Zero,2,0,ref size); if(size==IntPtr.Zero)throw Error("ATTRIBUTE_SIZE"); attrs=Marshal.AllocHGlobal(size);
            Require(InitializeProcThreadAttributeList(attrs,2,0,ref size),"INIT_ATTRIBUTES");initialized=true;
            jobPtr=Marshal.AllocHGlobal(IntPtr.Size); Marshal.WriteIntPtr(jobPtr,job);
            Require(UpdateProcThreadAttribute(attrs,0,(IntPtr)0x0002000D,jobPtr,(IntPtr)IntPtr.Size,IntPtr.Zero,IntPtr.Zero),"JOB_LIST_ATTRIBUTE");
            handles=Marshal.AllocHGlobal(IntPtr.Size*3); Marshal.WriteIntPtr(handles,0,si.DangerousGetHandle());Marshal.WriteIntPtr(handles,IntPtr.Size,so.DangerousGetHandle());Marshal.WriteIntPtr(handles,IntPtr.Size*2,se.DangerousGetHandle());
            Require(UpdateProcThreadAttribute(attrs,0,(IntPtr)0x00020002,handles,(IntPtr)(IntPtr.Size*3),IntPtr.Zero,IntPtr.Zero),"HANDLE_LIST_ATTRIBUTE");
            var sorted=new SortedDictionary<string,string>(env,StringComparer.OrdinalIgnoreCase); var eb=new StringBuilder(); foreach(var kv in sorted){if(kv.Key.IndexOf('\0')>=0||kv.Value.IndexOf('\0')>=0||kv.Key.IndexOf('=')>=0)throw new IOException("INVALID_ENVIRONMENT");eb.Append(kv.Key).Append('=').Append(kv.Value).Append('\0');} eb.Append('\0');environment=Marshal.StringToHGlobalUni(eb.ToString());
            var cmd=new StringBuilder(Quote(exe));foreach(string arg in args)cmd.Append(' ').Append(Quote(arg));
            SX sx=new SX();sx.si.cb=Marshal.SizeOf<SX>();sx.si.flags=0x100;sx.si.input=si.DangerousGetHandle();sx.si.output=so.DangerousGetHandle();sx.si.error=se.DangerousGetHandle();sx.attrs=attrs;
            Require(CreateProcessW(exe,cmd,IntPtr.Zero,IntPtr.Zero,true,0x08080400,environment,cwd,ref sx,out pi),"CREATE_CONTAINED_PROCESS");result.Started=true;
            uint waited=WaitForSingleObject(pi.process,timeout); if(waited==258){result.TimedOut=true;throw new IOException("PROCESS_TIMEOUT");}if(waited!=0)throw Error("WAIT_PROCESS");
            uint exit;Require(GetExitCodeProcess(pi.process,out exit),"PROCESS_EXIT_CODE");result.ExitCode=exit;
            if(Active(job)!=0)throw new IOException("DESCENDANTS_REMAIN_AFTER_ROOT_EXIT");result.TreeEmpty=true;
        } catch(Exception e){result.PrimaryFailure=e.Message;}
        finally {
            if(job!=IntPtr.Zero){try{if(Active(job)!=0){Require(TerminateJobObject(job,1),"TERMINATE_JOB");}result.TreeEmpty=Drain(job);if(!result.TreeEmpty)throw new IOException("JOB_NOT_EMPTY");if(result.Started&&!result.ExitCode.HasValue&&WaitForSingleObject(pi.process,10000)==0){uint e;Require(GetExitCodeProcess(pi.process,out e),"CLEANUP_EXIT");result.ExitCode=e;}}catch(Exception e){result.CleanupFailure=e.Message;}finally{CloseHandle(job);}}
            if(pi.thread!=IntPtr.Zero)CloseHandle(pi.thread);if(pi.process!=IntPtr.Zero)CloseHandle(pi.process);
            if(si!=null)si.Dispose();if(so!=null)so.Dispose();if(se!=null)se.Dispose();
            if(initialized)DeleteProcThreadAttributeList(attrs);foreach(IntPtr ptr in new[]{attrs,jobPtr,handles,environment})if(ptr!=IntPtr.Zero)Marshal.FreeHGlobal(ptr);
        } return result;
    }
}
'@

$NativeHashExpected='c56cd8d9a54c05dad7f0b33e6082585658db57b476fdcae196ae312f74eeeec1'
$HeldDirs=[Collections.Generic.Dictionary[string,Microsoft.Win32.SafeHandles.SafeFileHandle]]::new([StringComparer]::OrdinalIgnoreCase)
$HeldFiles=[Collections.Generic.Dictionary[string,IO.FileStream]]::new([StringComparer]::OrdinalIgnoreCase)
$Utf8=[Text.UTF8Encoding]::new($false,$true)
function Get-BytesHash([byte[]]$Bytes) { return [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($Bytes)).ToLowerInvariant() }
function Initialize-Native {
    if (-not $IsWindows -or $PSVersionTable.PSVersion.ToString() -ne '7.6.10') {throw 'WINDOWS_POWERSHELL_VERSION_MISMATCH'}
    if ((Get-BytesHash $Utf8.GetBytes($NativeCode)) -ne $NativeHashExpected) {throw 'NATIVE_HELPER_HASH_MISMATCH'}
    if ('B53R31Native' -as [type]) {throw 'UNEXPECTED_PRELOADED_NATIVE_TYPE'}
    Add-Type -TypeDefinition $NativeCode -Language CSharp -ErrorAction Stop
}
function Lock-Directory([string]$Path) {
    $full=[IO.Path]::GetFullPath($Path)
    if ([IO.Path]::GetPathRoot($full) -notin @('C:\','D:\','E:\')) {throw 'PATH_OUTSIDE_APPROVED_DRIVES'}
    if ($HeldDirs.ContainsKey($full)) {return}
    $parent=[IO.Path]::GetDirectoryName($full)
    if ($parent) {Lock-Directory $parent}
    $HeldDirs.Add($full,[B53R31Native]::DirectoryLock($full))
}
function Lock-File([string]$Path) {
    $full=[IO.Path]::GetFullPath($Path)
    if (-not $HeldFiles.ContainsKey($full)) {
        Lock-Directory ([IO.Path]::GetDirectoryName($full))
        $HeldFiles.Add($full,[B53R31Native]::FileLock($full))
    }
    return ,$HeldFiles[$full]
}
function Get-LockedHash([string]$Path) {return [B53R31Native]::Sha256((Lock-File $Path))}
function Read-LockedText([string]$Path) {return [B53R31Native]::ReadText((Lock-File $Path))}
function Assert-ExactPath([string]$Path) {
    $full=[IO.Path]::GetFullPath($Path)
    if ($HeldDirs.ContainsKey($full) -or $HeldFiles.ContainsKey($full)) {return}
    Lock-Directory ([IO.Path]::GetDirectoryName($full))
    $item=Get-Item -LiteralPath $full -Force
    if ($item.PSIsContainer) {Lock-Directory $full} else {$null=Lock-File $full}
}
function Release-Locks {
    foreach($f in $HeldFiles.Values){$f.Dispose()};$HeldFiles.Clear()
    foreach($d in $HeldDirs.Values){$d.Dispose()};$HeldDirs.Clear()
}
function New-OwnedDirectory([string]$Path) {
    Lock-Directory ([IO.Path]::GetDirectoryName($Path))
    # Restrict new run directories to the current identity and SYSTEM. No product ACL edits.
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
    $acl=[Security.AccessControl.DirectorySecurity]::new()
    $acl.SetOwner($sid); $acl.SetAccessRuleProtection($true,$false)
    foreach($principal in @($sid,[Security.Principal.SecurityIdentifier]::new('S-1-5-18'))) {
        $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($principal,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
    }
    [B53R31Native]::NewDirectory($Path,$acl.GetSecurityDescriptorBinaryForm())
    Lock-Directory $Path
    $actual=Get-Acl -LiteralPath $Path
    if(-not $actual.AreAccessRulesProtected -or $actual.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value){throw 'OWNED_DIRECTORY_ACL_MISMATCH'}
    foreach($rule in $actual.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {if($rule.IdentityReference.Value -notin @($sid.Value,'S-1-5-18')){throw 'UNEXPECTED_RUN_DIRECTORY_PRINCIPAL'}}
}
function Save-NewBytes([string]$Path,[byte[]]$Bytes) {
    Lock-Directory ([IO.Path]::GetDirectoryName($Path))
    $f=[IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::ReadWrite,[IO.FileShare]::Read)
    try{$f.Write($Bytes,0,$Bytes.Length);$f.Flush($true);if([B53R31Native]::Sha256($f) -ne (Get-BytesHash $Bytes)){throw 'WRITE_READBACK_MISMATCH'}}finally{$f.Dispose()}
    if((Get-LockedHash $Path) -ne (Get-BytesHash $Bytes)){throw 'PERSISTED_FILE_HASH_MISMATCH'}
}
function Save-NewText([string]$Path,[string]$Text){Save-NewBytes $Path ($Utf8.GetBytes($Text))}
function Publish-Report([string]$Path,[object]$Object) {
    # A temporary file is never interpreted as final evidence. Same-directory non-overwrite publish.
    $bytes=$Utf8.GetBytes(($Object|ConvertTo-Json -Depth 20)+"`n")
    $pending=$Path+'.pending'
    Lock-Directory ([IO.Path]::GetDirectoryName($Path))
    $f=[IO.File]::Open($pending,[IO.FileMode]::CreateNew,[IO.FileAccess]::ReadWrite,[IO.FileShare]::Read)
    try{$f.Write($bytes,0,$bytes.Length);$f.Flush($true);if([B53R31Native]::Sha256($f) -ne (Get-BytesHash $bytes)){throw 'REPORT_READBACK_MISMATCH'}}finally{$f.Dispose()}
    [IO.File]::Move($pending,$Path,$false)
    $actual=Get-LockedHash $Path
    if($actual -ne (Get-BytesHash $bytes)){throw 'REPORT_PUBLICATION_MISMATCH'}
    return $actual
}
function Invoke-Contained([string]$Exe,[string[]]$Arguments,[string]$WorkingDir,[System.Collections.Generic.IDictionary[string,string]]$Environment,[string]$Stdout,[string]$Stderr,[uint32]$Timeout,[System.Collections.IDictionary]$Record){
    $null=Lock-File $Exe; Lock-Directory $WorkingDir
    $envCopy=[Collections.Generic.Dictionary[string,string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach($key in $Environment.Keys){$envCopy.Add($key,$Environment[$key])}
    $r=[B53R31Native]::Run($Exe,$Arguments,$WorkingDir,$envCopy,$Stdout,$Stderr,$Timeout)
    $Record.started=$r.Started;$Record.exit_code=$r.ExitCode;$Record.timed_out=$r.TimedOut
    $Record.tree_empty=$r.TreeEmpty;$Record.primary_failure=$r.PrimaryFailure;$Record.cleanup_failure=$r.CleanupFailure
    foreach($stream in @('stdout','stderr')){
        $path=if($stream -eq 'stdout'){$Stdout}else{$Stderr}
        try{if(Test-Path -LiteralPath $path -PathType Leaf){$f=Lock-File $path;$Record[$stream]=@{file=[IO.Path]::GetFileName($path);bytes=$f.Length;sha256=[B53R31Native]::Sha256($f)}}}catch{$Record.evidence_failure=$_.Exception.Message}
    }
    if(-not $r.Started -or -not $r.TreeEmpty -or $r.TimedOut -or $r.PrimaryFailure -or $r.CleanupFailure -or $Record.evidence_failure -or $null -eq $Record.stdout -or $null -eq $Record.stderr){throw 'CONTAINED_PROCESS_OR_EVIDENCE_FAILED'}
    return $r.ExitCode
}

function Invoke-CheckedGit {
    param([Parameter(Mandatory)][string[]]$Arguments)
    # Reuse the actual Windows-tested Git wrapper; only fixed scoped commands.
    $n = $GitCalls.Count + 1
    $prefix = Join-Path $RunDir ('git-{0:D3}' -f $n)
    $stdout = "$prefix.stdout"
    $stderr = "$prefix.stderr"
    $record = [ordered]@{ number=$n; argv=@($Arguments); full_argv=@(); started=$false; exit_code=$null; timed_out=$false; stdout=$null; stderr=$null }
    $GitCalls.Add($record)
    $psi = [System.Diagnostics.ProcessStartInfo]::new()
    $psi.FileName = $GitExe
    $psi.WorkingDirectory = $ProjectRoot
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.CreateNoWindow = $true
    $psi.Environment['GIT_TERMINAL_PROMPT'] = '0'
    $psi.Environment['GIT_OPTIONAL_LOCKS'] = '0'
    $psi.Environment['GCM_INTERACTIVE'] = 'Never'
    foreach ($key in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS')) {
        if ($psi.Environment.ContainsKey($key)) { throw 'UNEXPECTED_GIT_ENVIRONMENT_OVERRIDE' }
    }
    $psi.ArgumentList.Add('-C')
    $psi.ArgumentList.Add($ProjectRoot)
    foreach ($arg in $Arguments) { $psi.ArgumentList.Add($arg) }
    $record.evidence_failure=$null;$record.tree_empty=$false;$record.primary_failure=$null;$record.cleanup_failure=$null
    $record.full_argv=@($psi.ArgumentList)
    $exit=Invoke-Contained $GitExe (@($psi.ArgumentList)) $ProjectRoot $psi.Environment $stdout $stderr 60000 $record
    if($exit -ne 0){throw "GIT_CALL_${n}_FAILED"}
    return (Read-LockedText $stdout)
}



function Ensure-Directory {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path -PathType Container)) {
        Assert-ExactPath (Split-Path -Parent $Path)
        New-OwnedDirectory $Path
    }
    Assert-ExactPath $Path
}

function Get-DependencyClosure {
    $rows=[Collections.Generic.List[string]]::new()
    foreach($root in @($Venv,(Split-Path -Parent $ExpectedBaseExe))){
        $q=[Collections.Generic.Queue[string]]::new();$q.Enqueue($root)
        while($q.Count){$d=$q.Dequeue();Lock-Directory $d
            foreach($item in (Get-ChildItem -LiteralPath $d -Force)){
                if($item.PSIsContainer){Lock-Directory $item.FullName;$q.Enqueue($item.FullName)}else{$f=Lock-File $item.FullName;$rows.Add($item.FullName+' '+[B53R31Native]::Sha256($f))}
            }
        }
    }
    return @{count=$rows.Count;sha256=(Get-BytesHash ($Utf8.GetBytes((($rows|Sort-Object) -join "`n"))))}
}
function Assert-VenvRuntimeIdentity {
    $result=[ordered]@{}
    foreach ($f in $runtimeFiles) {
        Assert-ExactPath $f.Path
        $item=Get-Item -LiteralPath $f.Path -Force
        if ($item.PSIsContainer) {throw 'RUNTIME_FILE_NOT_REGULAR'}
        $hash=Get-LockedHash $f.Path
        if ($hash -ne $f.Hash) {throw ('RUNTIME_IDENTITY_HASH_MISMATCH: '+[IO.Path]::GetFileName($f.Path))}
        $version=if ($f.Version) {$item.VersionInfo.FileVersion} else {''}
        if ($f.Version -and $version -ne $f.Version) {throw ('RUNTIME_IDENTITY_VERSION_MISMATCH: '+[IO.Path]::GetFileName($f.Path))}
        $result[$f.Path]=[ordered]@{sha256=$hash;file_version=$version}
    }
    return $result
}
function Invoke-IsolatedPython {
    param([string]$Name,[string]$WorkingDir,[string[]]$Arguments,[string]$TempPath)
    $record = [ordered]@{name=$Name;argv=@($Arguments);full_argv=@();started=$false;exit_code=$null;timed_out=$false;stdout=$null;stderr=$null}
    $PythonCalls.Add($record)
    $null=Assert-VenvRuntimeIdentity
    $stdout=Join-Path $RunDir "$Name.stdout"; $stderr=Join-Path $RunDir "$Name.stderr"
    $psi=[System.Diagnostics.ProcessStartInfo]::new()
    $psi.FileName=$Python; $psi.WorkingDirectory=$WorkingDir
    $psi.UseShellExecute=$false; $psi.RedirectStandardOutput=$true; $psi.RedirectStandardError=$true; $psi.CreateNoWindow=$true
    $psi.Environment.Clear()
    $psi.Environment['SystemRoot']=$env:SystemRoot; $psi.Environment['WINDIR']=$env:SystemRoot
    $psi.Environment['PATH']=(Split-Path -Parent $Python)+';'+(Join-Path $env:SystemRoot 'System32')
    $psi.Environment['TEMP']=$TempPath; $psi.Environment['TMP']=$TempPath
    foreach ($arg in @('-I','-B','-X','utf8','-u')+$Arguments) { $psi.ArgumentList.Add($arg) }
    $record.evidence_failure=$null;$record.tree_empty=$false;$record.primary_failure=$null;$record.cleanup_failure=$null
    $record.full_argv=@($psi.ArgumentList)
    $exit=Invoke-Contained $Python @($psi.ArgumentList) $WorkingDir $psi.Environment $stdout $stderr 120000 $record
    $null=Assert-VenvRuntimeIdentity
    return $exit
}

function Assert-CandidateUnchanged {
    if ((Invoke-CheckedGit ($g+@('rev-parse','HEAD'))).Trim() -ne $TechnicalBase) {throw 'CANDIDATE_HEAD_CHANGED'}
    if ([IO.Path]::GetFullPath((Invoke-CheckedGit ($g+@('rev-parse','--show-toplevel'))).Trim()) -ne $Candidate) {throw 'CANDIDATE_ROOT_MISMATCH'}
    $raw=(Invoke-CheckedGit ($g+@('diff','--cached','--raw','--abbrev=40','--no-renames','--'))).Trim()
    $rows=@($raw -split '\r?\n'); $seen=@{}
    foreach ($row in $rows) {
        if ($row -notmatch '^:[0-7]{6} [0-7]{6} [0-9a-f]{40} ([0-9a-f]{40}) [AM]\t(.+)$') {throw 'CANDIDATE_INDEX_CHANGED'}
        $blob=$Matches[1];$path=$Matches[2]
        if (-not $TargetPins.ContainsKey($path) -or $seen.ContainsKey($path) -or $TargetPins[$path] -ne $blob) {throw 'CANDIDATE_INDEX_CHANGED'}
        $seen[$path]=$blob
    }
    if ($seen.Count -ne $TargetPins.Count) {throw 'CANDIDATE_INDEX_PATH_SET_CHANGED'}
    if (-not [string]::IsNullOrWhiteSpace((Invoke-CheckedGit ($g+@('diff','--no-ext-diff','--no-textconv','--name-only','--'))))) {throw 'CANDIDATE_UNSTAGED_CHANGES'}
    $flags=(Invoke-CheckedGit ($g+@('ls-files','-v','--','backend','frontend'))).Trim() -split '\r?\n'
    if (@($flags | Where-Object {$_ -notmatch '^H '}).Count -ne 0) {throw 'CANDIDATE_INDEX_FLAGS_REQUIRE_REVIEW'}
    # No shadowing untracked/ignored Python files. Nothing is deleted automatically.
    if (-not [string]::IsNullOrWhiteSpace((Invoke-CheckedGit ($g+@('ls-files','--others','--exclude-standard','--','backend'))))) {throw 'BACKEND_UNTRACKED_FILES_REQUIRE_REVIEW'}
    if (-not [string]::IsNullOrWhiteSpace((Invoke-CheckedGit ($g+@('ls-files','--others','--ignored','--exclude-standard','--','backend'))))) {throw 'BACKEND_IGNORED_FILES_REQUIRE_REVIEW'}
    Assert-BackendClosure
}
function Assert-BackendClosure {
    $expected=[Collections.Generic.Dictionary[string,string]]::new([StringComparer]::Ordinal)
    $raw=(Invoke-CheckedGit ($g+@('ls-tree','-r','--full-tree',$TechnicalBase,'--','backend'))).TrimEnd("`r","`n")
    foreach($line in ($raw -split '\r?\n')){
        if($line -notmatch '^100(644|755) blob ([a-f0-9]{40})\t(backend/[A-Za-z0-9_./-]+)$'){throw 'UNSUPPORTED_BACKEND_TREE_ENTRY'}
        $expected.Add($Matches[3],$Matches[2])
    }
    $basePaths=[string[]]@($expected.Keys);[Array]::Sort($basePaths,[StringComparer]::Ordinal)
    $baseManifest=($basePaths|ForEach-Object{$_+' '+$expected[$_]}) -join "`n"
    if($expected.Count -ne 157 -or (Get-BytesHash ($Utf8.GetBytes($baseManifest))) -ne 'f1b5ae98d15553e4c8af577f43b5457c4e59d46f63bb029c81d0f812ecb43e52'){throw 'REMOTE_TECHNICAL_BASE_MANIFEST_MISMATCH'}
    foreach($key in $TargetPins.Keys){if($key.StartsWith('backend/')){$expected[$key]=$TargetPins[$key]}}
    $wantedDirs=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    foreach($key in $expected.Keys){$parent=[IO.Path]::GetDirectoryName($key).Replace('\','/');while($parent){$null=$wantedDirs.Add($parent);$parent=[IO.Path]::GetDirectoryName($parent).Replace('\','/')}}
    $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    $queue=[Collections.Generic.Queue[string]]::new();$queue.Enqueue('backend')
    while($queue.Count){$rel=$queue.Dequeue();$dir=Join-Path $Candidate $rel;Lock-Directory $dir
        foreach($item in (Get-ChildItem -LiteralPath $dir -Force)){
            $key=$rel+'/'+$item.Name
            if($item.PSIsContainer){if(-not $wantedDirs.Contains($key)){throw 'UNEXPECTED_BACKEND_DIRECTORY'};Lock-Directory $item.FullName;$queue.Enqueue($key);continue}
            if(-not $expected.ContainsKey($key) -or -not $seen.Add($key)){throw 'UNEXPECTED_BACKEND_FILE'}
            $f=Lock-File $item.FullName
            if([B53R31Native]::GitBlob($f) -ne $expected[$key]){throw ('BACKEND_EXACT_BLOB_MISMATCH: '+$key)}
        }
    }
    if($seen.Count -ne $expected.Count){throw 'BACKEND_SOURCE_CLOSURE_INCOMPLETE'}
    $paths=[string[]]@($expected.Keys);[Array]::Sort($paths,[StringComparer]::Ordinal)
    $Checks.backend_closure=@{count=$seen.Count;scope='EXACT_REMOTE_TECHNICAL_BASE_MANIFEST_PLUS_STAGED_OVERRIDES';sha256=(Get-BytesHash ($Utf8.GetBytes((($paths|ForEach-Object{$_+' '+$expected[$_]}) -join "`n"))))}
    $script:ExpectedBackendFiles=$expected
}
function New-BackendProjection {
    # Reuse exact frozen candidate bytes. No worktree creation or patch reapplication.
    $root=Join-Path $RunDir 'backend-projection';New-OwnedDirectory $root
    $dirs=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase);$null=$dirs.Add($root)
    foreach($relative in ($ExpectedBackendFiles.Keys|Sort-Object)){
        $dest=Join-Path $root $relative
        $parent=[IO.Path]::GetDirectoryName($dest)
        $missing=[Collections.Generic.Stack[string]]::new()
        while(-not $dirs.Contains($parent)){$missing.Push($parent);$parent=[IO.Path]::GetDirectoryName($parent)}
        while($missing.Count){$d=$missing.Pop();New-OwnedDirectory $d;$null=$dirs.Add($d)}
        $source=Lock-File (Join-Path $Candidate $relative)
        $memory=[IO.MemoryStream]::new()
        try{$source.Position=0;$source.CopyTo($memory);Save-NewBytes $dest ($memory.ToArray())}finally{$memory.Dispose();$source.Position=0}
        if([B53R31Native]::GitBlob((Lock-File $dest)) -ne $ExpectedBackendFiles[$relative]){throw 'PROJECTION_EXACT_BLOB_MISMATCH'}
    }
    # Only ACLs of the new isolated projection are touched, never candidate or product ACLs.
    # Deny ordinary creation/replacement via read/execute-only protected directory DACLs.
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
    $system=[Security.Principal.SecurityIdentifier]::new('S-1-5-18')
    foreach($d in ($dirs|Sort-Object -Property Length -Descending)){
        $acl=[Security.AccessControl.DirectorySecurity]::new();$acl.SetOwner($sid);$acl.SetAccessRuleProtection($true,$false)
        foreach($principal in @($sid,$system)){$acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($principal,'ReadAndExecute','ContainerInherit,ObjectInherit','None','Allow'))}
        Set-Acl -LiteralPath $d -AclObject $acl
        $actual=Get-Acl -LiteralPath $d
        if(-not $actual.AreAccessRulesProtected -or $actual.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value){throw 'PROJECTION_ACL_MISMATCH'}
        foreach($rule in $actual.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])){
            if($rule.IdentityReference.Value -notin @($sid.Value,$system.Value) -or $rule.AccessControlType -ne 'Allow' -or ($rule.FileSystemRights -band ([Security.AccessControl.FileSystemRights]'Write,Delete,DeleteSubdirectoriesAndFiles,ChangePermissions,TakeOwnership'))){throw 'PROJECTION_MUTATION_PERMISSION_PRESENT'}
        }
    }
    $Checks.projection_acl='NEW_PROTECTED_READ_EXECUTE_ONLY_DIRECTORIES'
    return (Join-Path $root 'backend')
}
function Assert-ProjectionClosure([string]$Root){
    $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    $todoDirs=[Collections.Generic.Queue[string]]::new();$todoDirs.Enqueue('backend')
    $dirs=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    foreach($rel in $ExpectedBackendFiles.Keys){$d=[IO.Path]::GetDirectoryName($rel).Replace('\','/');while($d){$null=$dirs.Add($d);$d=[IO.Path]::GetDirectoryName($d).Replace('\','/')}}
    $rootParent=[IO.Path]::GetDirectoryName($Root)
    while($todoDirs.Count){$rel=$todoDirs.Dequeue();$path=Join-Path $rootParent $rel;Lock-Directory $path
        foreach($item in (Get-ChildItem -LiteralPath $path -Force)){
            $key=$rel+'/'+$item.Name
            if($item.PSIsContainer){if(-not $dirs.Contains($key)){throw 'PROJECTION_UNEXPECTED_DIRECTORY'};Lock-Directory $item.FullName;$todoDirs.Enqueue($key)}
            else{if(-not $ExpectedBackendFiles.ContainsKey($key) -or -not $seen.Add($key) -or [B53R31Native]::GitBlob((Lock-File $item.FullName)) -ne $ExpectedBackendFiles[$key]){throw 'PROJECTION_UNEXPECTED_OR_CHANGED_FILE'}}
        }
    }
    if($seen.Count -ne $ExpectedBackendFiles.Count){throw 'PROJECTION_FILE_SET_MISMATCH'}
    $Checks.projection_count=$seen.Count
    $Checks.projection_integrity='EXACT_MATCH'
}

function Assert-RegisteredValues([object]$Registry) {
    if($Registry.records.Count -ne $Registry.scope.total_records -or $Registry.records.Count -lt 710){throw 'APPROVED_REGISTRY_COUNT_MISMATCH'}
    $expected=[ordered]@{
        CJ_B53_INTEGRATION_RESUME_R32_SOURCE=@('SCRIPT_SHA256',$SourceHash,'Testing/Scripts/CJ_B53_INTEGRATION_RESUME_R3_2.ps1')
        CJ_B53_INTEGRATION_RESUME_R32_OBSERVER=@('SCRIPT_SHA256',$ObserverSourceSha256,'Testing/Scripts/CJ_B53_INTEGRATION_RESUME_R3_2_OBSERVER.ps1')
        CJ_B53_MIGRATION_0010_APPROVED_SOURCE=@('FILE_SHA256',$Expected0010Sha256,'backend/migrations/versions/0010_b53_edit_revision.py')
        CJ_B53_WINDOWS_GIT_EXE=@('TOOL_SHA256',$GitHashExpected,$null)
        CJ_B53_WINDOWS_PWSH_EXE=@('TOOL_SHA256',$PwshHashExpected,$null)
        CJ_B53_PROJECT_VENV_PYTHON_CANDIDATE=@('TOOL_SHA256',$ExpectedPythonHash,$null)
        CJ_B53_PROJECT_VENV_CFG_CANDIDATE=@('FILE_SHA256',$ExpectedCfgHash,$null)
        CJ_B53_PROJECT_VENV_BASE_EXE_CANDIDATE=@('TOOL_SHA256',$ExpectedBaseHash,$null)
        CJ_B53_PROJECT_VENV_BASE_STABLE_DLL_CANDIDATE=@('TOOL_SHA256',$ExpectedStableDllHash,$null)
        CJ_B53_PROJECT_VENV_BASE_VERSION_DLL_CANDIDATE=@('TOOL_SHA256',$ExpectedVersionDllHash,$null)
    }
    foreach($key in $expected.Keys){
        if(-not $Registry.records.ContainsKey($key)){throw ('APPROVED_REGISTRY_KEY_MISSING: '+$key)}
        $r=$Registry.records[$key];$want=$expected[$key]
        if($r.status -cne 'REFERENCE_CURRENT_RECHECK_REQUIRED' -or $r.type -cne $want[0] -or $r.value -cne $want[1] -or ($null -ne $want[2] -and $r.object -cne $want[2])){throw ('APPROVED_REGISTRY_PIN_MISMATCH: '+$key)}
    }
}

function Assert-GovernanceBinding {
    # Reviewed preparation baseline and later owner-approved exact canonical successor.
    # No fetch, checkout or merge; required objects must already exist locally.
    if($GovernanceMain -eq $PreparationMain){throw 'R32_CANONICAL_ADOPTION_REQUIRED'}
    $null=Invoke-CheckedGit @('merge-base','--is-ancestor',$PreparationMain,$GovernanceMain)
    $changed=@((Invoke-CheckedGit @('diff','--no-ext-diff','--no-textconv','--name-only','--no-renames',$PreparationMain,$GovernanceMain,'--')).Trim() -split '\r?\n')
    $allowed=@('TODOLIST.md','docs/BASELINE_REGISTRY.json','docs/BTWN_V1_0_Daily_Handover_2026-12-04_EOD.md','docs/LESSONS_LEARNED.md')
    if('docs/BASELINE_REGISTRY.json' -notin $changed -or @($changed|Where-Object{$_ -cnotin $allowed}).Count){throw 'UNAPPROVED_GOVERNANCE_SUCCESSOR_SCOPE'}
    if((Invoke-CheckedGit @('rev-parse',($PreparationMain+':docs/BASELINE_REGISTRY.json'))).Trim() -cne $PreparationRegistryBlob){throw 'PREPARATION_REGISTRY_MISMATCH'}
    if((Invoke-CheckedGit @('rev-parse',($GovernanceMain+':docs/BASELINE_REGISTRY.json'))).Trim() -cne $RegistryBlob){throw 'APPROVED_REGISTRY_BLOB_MISMATCH'}
    $registryText=Invoke-CheckedGit @('cat-file','blob',$RegistryBlob)
    $registryStream=Join-Path $RunDir $GitCalls[$GitCalls.Count-1].stdout.file
    if([B53R31Native]::GitBlob((Lock-File $registryStream)) -cne $RegistryBlob){throw 'REGISTRY_STREAM_BLOB_MISMATCH'}
    $registry=$registryText|ConvertFrom-Json -AsHashtable
    Assert-RegisteredValues $registry
    $ll=Invoke-CheckedGit @('cat-file','blob',($GovernanceMain+':docs/LESSONS_LEARNED.md'))
    if($ll -notmatch '(?m)^\*\*Version:\*\* ([0-9]+\.[0-9]+)\s*$'){throw 'LL_VERSION_UNREADABLE'}
    $script:CurrentLLVersion=$Matches[1];$script:CurrentRegistryVersion=[string]$registry.version;$script:CurrentRegistryCount=$registry.records.Count
    $Checks.approved_registry='EXACT_CANONICAL_ADOPTION_PINS_MATCH'
    $Checks.preparation_main=$PreparationMain
    $Checks.approved_governance_main=$GovernanceMain
    $Checks.approved_registry_blob=$RegistryBlob
}

function Assert-ExactArgv([string[]]$Actual,[string[]]$Expected) {
    if($Actual.Count -ne $Expected.Count){throw 'ARGUMENT_COUNT_MISMATCH'}
    for($i=0;$i -lt $Expected.Count;$i++){if($Actual[$i] -cne $Expected[$i]){throw 'ARGUMENT_VALUE_MISMATCH'}}
}
function Assert-CallEvidence([object]$Call,[string]$Root,[string]$Stem) {
    if($Call.started -ne $true -or $Call.tree_empty -ne $true -or $null -eq $Call.exit_code -or $Call.exit_code -ne 0 -or $Call.timed_out -or $Call.primary_failure -or $Call.cleanup_failure -or $Call.evidence_failure){throw ('CHILD_RESULT_NOT_ACCEPTABLE: '+$Stem)}
    foreach($stream in @('stdout','stderr')){
        $entry=$Call.$stream;$name=$Stem+'.'+$stream
        if($null -eq $entry -or $entry.file -cne $name -or $entry.sha256 -notmatch '^[0-9a-f]{64}$' -or $null -eq $entry.bytes){throw 'STREAM_IDENTITY_REJECTED'}
        $f=Lock-File (Join-Path $Root $name)
        if($f.Length -ne $entry.bytes -or [B53R31Native]::Sha256($f) -cne $entry.sha256){throw 'STREAM_EVIDENCE_MISMATCH'}
    }
}
function Assert-RunEvidence([string]$Root,[object[]]$GitRecords,[object[]]$PythonRecords) {
    # Expected success-path command vectors are independent of the submitted report.
    $g=@('-C',$Candidate,'-c','core.autocrlf=false','-c','core.eol=lf')
    $expected=[Collections.Generic.List[object]]::new()
    $expected.Add([string[]]@('rev-parse','--show-toplevel'))
    $expected.Add([string[]]@('config','--get','remote.origin.url'))
    $expected.Add([string[]]@('ls-remote','--exit-code','origin','refs/heads/main'))
    $expected.Add([string[]]@('merge-base','--is-ancestor',$PreparationMain,$GovernanceMain))
    $expected.Add([string[]]@('diff','--no-ext-diff','--no-textconv','--name-only','--no-renames',$PreparationMain,$GovernanceMain,'--'))
    $expected.Add([string[]]@('rev-parse',($PreparationMain+':docs/BASELINE_REGISTRY.json')))
    $expected.Add([string[]]@('rev-parse',($GovernanceMain+':docs/BASELINE_REGISTRY.json')))
    $expected.Add([string[]]@('cat-file','blob',$RegistryBlob))
    $expected.Add([string[]]@('cat-file','blob',($GovernanceMain+':docs/LESSONS_LEARNED.md')))
    $expected.Add([string[]]@('rev-parse','HEAD'))
    $expected.Add([string[]]@('branch','--show-current'))
    $expected.Add([string[]]@('status','--porcelain=v1','--untracked-files=no'))
    $expected.Add([string[]]@('worktree','list','--porcelain'))
    for($round=0;$round -lt 2;$round++){
        $expected.Add([string[]]($g+@('rev-parse','HEAD')))
        $expected.Add([string[]]($g+@('rev-parse','--show-toplevel')))
        $expected.Add([string[]]($g+@('diff','--cached','--raw','--abbrev=40','--no-renames','--')))
        $expected.Add([string[]]($g+@('diff','--no-ext-diff','--no-textconv','--name-only','--')))
        $expected.Add([string[]]($g+@('ls-files','-v','--','backend','frontend')))
        $expected.Add([string[]]($g+@('ls-files','--others','--exclude-standard','--','backend')))
        $expected.Add([string[]]($g+@('ls-files','--others','--ignored','--exclude-standard','--','backend')))
        $expected.Add([string[]]($g+@('ls-tree','-r','--full-tree',$TechnicalBase,'--','backend')))
        if($round -eq 0){
            $expected.Add([string[]]($g+@('hash-object','--no-filters','--',(Join-Path $Candidate 'backend\requirements.txt'))))
            foreach($rel in @('backend/app/main.py','backend/app/database.py','backend/app/services/g01_send_supervisor_candidate.py','backend/migrations/env.py','backend/migrations/g01_sqlite_implementation.py','backend/migrations/versions/0010_b53_edit_revision.py')){
                $expected.Add([string[]]($g+@('hash-object','--no-filters','--',(Join-Path $Candidate $rel))))
            }
        }
    }
    $expected.Add([string[]]@('rev-parse','HEAD'))
    $expected.Add([string[]]@('status','--porcelain=v1','--untracked-files=no'))
    $expected.Add([string[]]@('worktree','list','--porcelain'))
    $expected.Add([string[]]@('ls-remote','--exit-code','origin','refs/heads/main'))
    if($expected.Count -ne 40 -or $GitRecords.Count -ne $expected.Count){throw 'GIT_CALL_SET_MISMATCH'}
    for($i=0;$i -lt $expected.Count;$i++){
        $c=$GitRecords[$i];$n=$i+1
        if($c.number -ne $n){throw 'GIT_CALL_SEQUENCE_MISMATCH'}
        Assert-ExactArgv $c.argv $expected[$i]
        Assert-ExactArgv $c.full_argv (@('-C',$ProjectRoot)+$expected[$i])
        Assert-CallEvidence $c $Root ('git-{0:D3}' -f $n)
    }
    $backend=Join-Path $Root 'backend-projection\backend'
    $pExpected=@(
        @{name='venv-probe';argv=@((Join-Path $Root 'venv-probe.py'),$Venv,$ExpectedBaseExe,$Candidate)},
        @{name='pip-check';argv=@('-m','pip','check')},
        @{name='http-fail-closed';argv=@((Join-Path $Root 'http-fail-closed.py'),$backend)},
        @{name='migration-synthetic';argv=@((Join-Path $Root 'migration-synthetic.py'),$backend,$Root)}
    )
    if($PythonRecords.Count -ne 4){throw 'PYTHON_CALL_SET_MISMATCH'}
    for($i=0;$i -lt 4;$i++){
        $c=$PythonRecords[$i];$want=$pExpected[$i]
        if($c.name -cne $want.name){throw 'PYTHON_CALL_SEQUENCE_MISMATCH'}
        Assert-ExactArgv $c.argv $want.argv
        Assert-ExactArgv $c.full_argv (@('-I','-B','-X','utf8','-u')+$want.argv)
        Assert-CallEvidence $c $Root $want.name
    }
    foreach($pair in @(@('SOURCE.ps1',$SourceHash),@('native-helper.cs',$NativeHashExpected),@('venv-probe.py',$ExpectedProbeHash),@('http-fail-closed.py',$ExpectedHttpHash),@('migration-synthetic.py',$ExpectedMigrationHash))){
        if((Get-LockedHash (Join-Path $Root $pair[0])) -cne $pair[1]){throw 'INDEPENDENT_EXPECTED_HELPER_HASH_MISMATCH'}
    }
    $reg=Join-Path $Root 'git-008.stdout'
    if([B53R31Native]::GitBlob((Lock-File $reg)) -cne $RegistryBlob){throw 'REGISTRY_EVIDENCE_BLOB_MISMATCH'}
    Assert-RegisteredValues (Read-LockedText $reg|ConvertFrom-Json -AsHashtable)
    if('HTTP_NEGATIVE_CASES=3' -cnotin ((Read-LockedText (Join-Path $Root 'http-fail-closed.stdout')) -split '\r?\n')){throw 'HTTP_SUMMARY_MISMATCH'}
    foreach($line in @('PASS_SYNTHETIC_MIGRATION=migration-fresh','PASS_SYNTHETIC_MIGRATION=migration-from-0009','PASS_DEFAULT_NOTNULL_FK=migration-fresh','PASS_DEFAULT_NOTNULL_FK=migration-from-0009','MIGRATION_SCENARIOS=2','MIGRATION_SCHEMA_AND_CONSTRAINT_COVERAGE=2')){
        if($line -cnotin ((Read-LockedText (Join-Path $Root 'migration-synthetic.stdout')) -split '\r?\n')){throw 'MIGRATION_SUMMARY_MISMATCH'}
    }
}

try {
    $Stage='SOURCE_AND_REUSED_EVIDENCE'
    # The reference is recorded, not authenticated by this script. Independent review
    # must verify this exact source hash and owner authority before invoking it.
    if (-not $AuthorizeSyntheticMigration -or -not $ExclusiveTrustedSession -or [string]::IsNullOrWhiteSpace($ReviewReference)) {throw 'EXTERNAL_REVIEW_AUTHORIZATION_AND_EXCLUSIVE_SESSION_REQUIRED'}
    if (-not $IsWindows -or $PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion.ToString() -ne '7.6.10') {throw 'WINDOWS_POWERSHELL_VERSION_MISMATCH'}
    Initialize-Native
    [B53R31Native]::RequireCurrentKillOnCloseJob()
    $Checks.controller_job='KILL_ON_CLOSE_NO_BREAKAWAY_CHECKED'
    Lock-Directory $ProjectRoot; Assert-ExactPath $PSCommandPath
    if ((Split-Path -Parent $PSCommandPath) -ne (Join-Path $ProjectRoot 'Testing\Scripts') -or (Split-Path -Leaf $PSCommandPath) -ne 'CJ_B53_INTEGRATION_RESUME_R3_2.ps1') {throw 'SOURCE_LOCATION_MISMATCH'}
    $SourceHash=(Get-LockedHash $PSCommandPath)
    if ($SourceHash -ne $ExpectedSourceSha256) {throw 'SOURCE_SHA256_MISMATCH'}
    $tokens=$null;$parseErrors=$null
    $null=[System.Management.Automation.Language.Parser]::ParseFile($PSCommandPath,[ref]$tokens,[ref]$parseErrors)
    if ($parseErrors.Count -ne 0) {throw 'SOURCE_PARSER_FAILED'}
    $runs=Join-Path $ProjectRoot 'Testing\Runs'; Assert-ExactPath $runs
    $pwsh=Join-Path $PSHOME 'pwsh.exe'
    if([Environment]::ProcessPath -ne $pwsh -or (Get-LockedHash $pwsh) -ne $PwshHashExpected){throw 'REGISTERED_PWSH_IDENTITY_CHANGED'}
    $RunDir=Join-Path $runs ('CJ_B53_INTEGRATION_RESUME_R32_'+[DateTime]::UtcNow.ToString('yyyyMMdd_HHmmss')+'_'+[Guid]::NewGuid().ToString('N'))
    New-OwnedDirectory $RunDir; $OwnedRun=$true
    $sourceFile=Lock-File $PSCommandPath
    $mem=[IO.MemoryStream]::new()
    try{$sourceFile.Position=0;$sourceFile.CopyTo($mem);Save-NewBytes (Join-Path $RunDir 'SOURCE.ps1') ($mem.ToArray())}finally{$mem.Dispose();$sourceFile.Position=0}
    if((Get-LockedHash (Join-Path $RunDir 'SOURCE.ps1')) -ne $SourceHash){throw 'PRESERVED_SOURCE_MISMATCH'}
    $Checks.entrypoint='SINGLE_CONTROLLER_NO_WORKER_MODE'
    $Checks.observer_identity_is_expected_not_parent_authentication=$true
    $original=Join-Path $ProjectRoot 'Testing\Scripts\CJ_B53_INTEGRATION_RESUME_R3.ps1'
    if((Get-LockedHash $original) -ne $OriginalR3Hash){throw 'ORIGINAL_R3_HISTORY_MISMATCH'}
    Save-NewText (Join-Path $RunDir 'native-helper.cs') $NativeCode
    Assert-ExactPath $PriorReport; Assert-ExactPath $PriorSource
    if ((Get-LockedHash $PriorReport) -ne $PriorReportHash -or (Get-LockedHash $PriorSource) -ne $PriorSourceHash) {throw 'PRIOR_EVIDENCE_MISMATCH'}
    $prior=Read-LockedText $PriorReport | ConvertFrom-Json
    if ($prior.candidate -ne $Candidate -or $prior.technical_base -ne $TechnicalBase -or $prior.governance_main -ne $PreviousMain -or $prior.stage -ne 'REVIEWED_BACKEND_SQLITE' -or $prior.checks.target_blob_count -ne 24 -or $prior.checks.cumulative_patch -ne 'PASS_APPLIED_EXACT' -or $prior.checks.historical_patch -ne 'PASS_APPLIED_EXACT') {throw 'PRIOR_SCOPE_MISMATCH'}
    Assert-ExactPath $BlockedResumeSource; Assert-ExactPath $BlockedResumeReport
    if ((Get-LockedHash $BlockedResumeSource) -ne $BlockedResumeSourceHash -or (Get-LockedHash $BlockedResumeReport) -ne $BlockedResumeReportHash) {throw 'BLOCKED_RESUME_EVIDENCE_MISMATCH'}
    $blockedResume=Read-LockedText $BlockedResumeReport | ConvertFrom-Json
    if ($blockedResume.source_sha256 -ne $BlockedResumeSourceHash -or $blockedResume.governance_main -ne $PR66Main -or $blockedResume.technical_base -ne $TechnicalBase -or $blockedResume.candidate -ne $Candidate -or $blockedResume.failure -ne 'BASE_RUNTIME_NOT_PREVIOUSLY_OBSERVED' -or $blockedResume.stage -ne 'VENV_IDENTITY' -or $blockedResume.intended_exit -ne 1 -or @($blockedResume.python_calls).Count -ne 0 -or $blockedResume.checks.candidate_binding -ne 'MATCH_EXISTING_STAGED_24_PATHS_NO_REAPPLICATION') {throw 'BLOCKED_RESUME_SCOPE_MISMATCH'}
    Assert-ExactPath $R2Source; Assert-ExactPath $R2Report
    if ((Get-LockedHash $R2Source) -ne $R2SourceHash -or (Get-LockedHash $R2Report) -ne $R2ReportHash) {throw 'R2_EVIDENCE_HASH_MISMATCH'}
    $r2=Read-LockedText $R2Report | ConvertFrom-Json
    if ($r2.source_sha256 -ne $R2SourceHash -or $r2.status -ne 'PASS_SCOPED_15_DIRECT_SQLITE' -or $r2.stage -ne 'COMPLETE_SCOPED_BACKEND' -or $r2.intended_exit -ne 0 -or $r2.backend_process_exit -ne 0 -or $r2.dependency -ne 'PASS_SCOPED_IMPORTS_AND_PIP_CHECK' -or $r2.governance_main -ne $R2GovernanceMain -or $r2.registry_blob -ne $R2RegistryBlob -or $r2.technical_base -ne $TechnicalBase -or $r2.candidate -ne $Candidate -or $r2.checks.final_integrity -ne 'MATCH' -or $r2.full_backend -ne 'NOT_EXECUTED') {throw 'R2_EVIDENCE_SCOPE_MISMATCH'}
    $r2Dir=Split-Path -Parent $R2Report
    foreach ($name in @('backend-reviewed.stdout','backend-reviewed.stderr')) {
        $itemPath=Join-Path $r2Dir $name; Assert-ExactPath $itemPath
        $wanted=if($name.EndsWith('.stdout')){'0d375876fc44dafe30a71877e4a8a91760cae44949a04c62577a56a90bacb9c9'}else{'e2ac2fd4708463d7373b486b65d3bc0479452d05059ba6f4dc8ebe404ee15bf2'}
        if ((Get-LockedHash $itemPath) -ne $wanted) {throw 'R2_TEST_STREAM_HASH_MISMATCH'}
    }
    $summary=(Read-LockedText (Join-Path $r2Dir 'backend-reviewed.stdout')) -split '\r?\n'
    foreach ($line in @('TESTS_RUN=15','TESTS_FAILURES=0','TESTS_ERRORS=0','TESTS_SKIPPED=0')) {if ($line -notin $summary) {throw 'R2_TEST_SUMMARY_MISMATCH'}}
    $Checks.r2_evidence='HASH_MATCH_REPORT_SOURCE_AND_STREAMS'
    $Checks.external_review_reference=$ReviewReference
    $Checks.exclusive_trusted_session_owner_attested=$ExclusiveTrustedSession.IsPresent
    $Checks.exclusive_trusted_session_independently_verified=$false
    $Checks.prior_resume_failure='PRESERVED_CJ_LL_069_MATCH'
    $Checks.prior_preflight='REUSED_PASS_SCOPED';$Checks.prior_patch_application='REUSED_PASS_APPLIED_EXACT';$Checks.prior_97_git_calls='REUSED'
    Assert-ExactPath $GitExe; $pwsh=Join-Path $PSHOME 'pwsh.exe'; Assert-ExactPath $pwsh
    if (-not [string]::Equals([Environment]::ProcessPath,$pwsh,[StringComparison]::OrdinalIgnoreCase) -or (Get-LockedHash $pwsh) -ne $PwshHashExpected -or (Get-LockedHash $GitExe) -ne $GitHashExpected) {throw 'REGISTERED_TOOL_IDENTITY_CHANGED'}
    $Stage='CURRENT_CANDIDATE_BINDING'
    if ([IO.Path]::GetFullPath((Invoke-CheckedGit @('rev-parse','--show-toplevel')).Trim()) -ne $ProjectRoot) {throw 'REPOSITORY_ROOT_MISMATCH'}
    $origin=(Invoke-CheckedGit @('config','--get','remote.origin.url')).Trim()
    if ($origin -notin @('https://github.com/ccczzzh/CoupleJudge','https://github.com/ccczzzh/CoupleJudge.git')) {throw 'ORIGIN_MISMATCH'}
    if ((Invoke-CheckedGit @('ls-remote','--exit-code','origin','refs/heads/main')).Trim() -ne ($GovernanceMain+"`trefs/heads/main")) {throw 'REMOTE_MAIN_CHANGED'}
    Assert-GovernanceBinding
    $localMain=(Invoke-CheckedGit @('rev-parse','HEAD')).Trim()
    if ($localMain -notin @($PreviousMain,$PR66Main,$R2GovernanceMain,$PR68Main,$PreparationMain,$GovernanceMain) -or (Invoke-CheckedGit @('branch','--show-current')).Trim() -ne 'main' -or -not [string]::IsNullOrWhiteSpace((Invoke-CheckedGit @('status','--porcelain=v1','--untracked-files=no')))) {throw 'LOCAL_MAIN_STATE_CHANGED'}
    $Checks.local_main_before=$localMain; $Checks.canonical_main=$GovernanceMain; $Checks.canonical_registry_blob=$RegistryBlob
    $Checks.local_sync='NOT_NEEDED_FOR_ISOLATED_TEST_NO_MUTATION'
    Assert-ExactPath $Candidate; $g=@('-C',$Candidate,'-c','core.autocrlf=false','-c','core.eol=lf')
    $worktrees=(Invoke-CheckedGit @('worktree','list','--porcelain')).Trim()
    if ($worktrees -notmatch ('(?m)^worktree '+[regex]::Escape($Candidate.Replace('\','/'))+'\r?$')) {throw 'CANDIDATE_WORKTREE_NOT_REGISTERED'}
    Assert-CandidateUnchanged
    $Checks.candidate_binding='MATCH_EXISTING_STAGED_24_PATHS_NO_REAPPLICATION'
    $backendPath=Join-Path $Candidate 'backend'; Assert-ExactPath $backendPath
    $req=Join-Path $backendPath 'requirements.txt'; Assert-ExactPath $req
    if ((Invoke-CheckedGit ($g+@('hash-object','--no-filters','--',$req))).Trim() -ne '92f1f57f6ecf7a0d0ce5208ebd255a4dc1946ddf') {throw 'REQUIREMENTS_CHANGED'}
    $Stage='REMAINING_TEST_SOURCE_BINDING'
    $reviewedFiles=[ordered]@{
        'backend/app/main.py'='5ebc1accf1735bda4d9ac07f402cde40272edc5c';
        'backend/app/database.py'='466c320dc8c67b292382aee598dfac56676b599a';
        'backend/app/services/g01_send_supervisor_candidate.py'='b8a83bd82938890671d04d5efe94c19f24c08f1a';
        'backend/migrations/env.py'='fc741c7ef0853608597d567169eaf16b9f45c243';
        'backend/migrations/g01_sqlite_implementation.py'='1838899a2482a4ce423f167e2c7298b8bcf37a00';
        'backend/migrations/versions/0010_b53_edit_revision.py'='48b5d2a22859f01fe6dd09ab60ed743f55760f76'
    }
    foreach($path in $reviewedFiles.Keys) {
        $absolute=Join-Path $Candidate $path; Assert-ExactPath $absolute
        if ((Invoke-CheckedGit ($g+@('hash-object','--no-filters','--',$absolute))).Trim() -ne $reviewedFiles[$path]) {throw 'REVIEWED_SOURCE_BLOB_MISMATCH'}
    }
    if((Get-LockedHash (Join-Path $Candidate 'backend/migrations/versions/0010_b53_edit_revision.py')) -cne $Expected0010Sha256){throw 'MIGRATION_0010_SHA256_MISMATCH'}
    $Checks.remaining_entrypoint_blobs='MATCH'
    $Stage='VENV_IDENTITY'
    Assert-ExactPath $Python; Assert-ExactPath (Join-Path $Venv 'Lib\site-packages')
    $Checks.python_path=$Python;$Checks.python_sha256=(Get-LockedHash $Python)
    if ($Checks.python_sha256 -ne $ExpectedPythonHash) {throw 'VENV_PYTHON_HASH_MISMATCH'}
    $cfgPath=Join-Path $Venv 'pyvenv.cfg'; Assert-ExactPath $cfgPath
    $Checks.pyvenv_cfg_sha256=(Get-LockedHash $cfgPath)
    if ($Checks.pyvenv_cfg_sha256 -ne $ExpectedCfgHash) {throw 'VENV_CFG_HASH_MISMATCH'}
    $cfg=@{}; foreach ($line in ((Read-LockedText $cfgPath) -split '\r?\n')) {
        if ($line -match '^\s*([^=]+?)\s*=\s*(.*?)\s*$') { $k=$Matches[1].Trim(); if ($cfg.ContainsKey($k)) {throw 'VENV_CFG_DUPLICATE'}; $cfg[$k]=$Matches[2] }
    }
    if (-not $cfg.ContainsKey('home') -or -not $cfg.ContainsKey('include-system-site-packages') -or $cfg['include-system-site-packages'] -ne 'false') {throw 'VENV_CFG_ISOLATION_MISMATCH'}
    if (-not [IO.Path]::IsPathFullyQualified($cfg['home'])) {throw 'BASE_RUNTIME_PATH_NOT_ABSOLUTE'}
    $baseExe=[IO.Path]::GetFullPath((Join-Path $cfg['home'] 'python.exe'))
    if ([IO.Path]::GetPathRoot($baseExe) -notin @('C:\','D:\','E:\') -or $baseExe -ne $ExpectedBaseExe) {throw 'BASE_RUNTIME_PATH_MISMATCH'}
    if (-not $cfg.ContainsKey('executable') -or -not [IO.Path]::IsPathFullyQualified($cfg['executable']) -or [IO.Path]::GetFullPath($cfg['executable']) -ne $baseExe) {throw 'VENV_CFG_EXECUTABLE_MISMATCH'}
    if (-not $cfg.ContainsKey('version') -or $cfg['version'] -ne $ExpectedBaseVersion) {throw 'VENV_CFG_VERSION_MISMATCH'}
    $stableDll=Join-Path (Split-Path -Parent $baseExe) 'python3.dll'
    $versionDll=Join-Path (Split-Path -Parent $baseExe) 'python313.dll'
    $runtimeFiles=@(
        [pscustomobject]@{Path=$Python;Hash=$ExpectedPythonHash;Version=''},
        [pscustomobject]@{Path=$cfgPath;Hash=$ExpectedCfgHash;Version=''},
        [pscustomobject]@{Path=$baseExe;Hash=$ExpectedBaseHash;Version=$ExpectedBaseVersion},
        [pscustomobject]@{Path=$stableDll;Hash=$ExpectedStableDllHash;Version=$ExpectedBaseVersion},
        [pscustomobject]@{Path=$versionDll;Hash=$ExpectedVersionDllHash;Version=$ExpectedBaseVersion}
    )
    $Checks.base_runtime=Assert-VenvRuntimeIdentity
    $Checks.base_runtime_scope='OWNER_ADOPTED_PR66_PR67_FRESH_FILE_IDENTITIES_MATCH'
    $Checks.include_system_site_packages=$false
    Save-NewBytes (Join-Path $RunDir 'pyvenv.cfg') ([IO.File]::ReadAllBytes($cfgPath))
    $Checks.dependency_closure_before=Get-DependencyClosure
    $temp=Join-Path $RunDir 'synthetic-temp'; Ensure-Directory $temp
    $Stage='SEALED_BACKEND_PROJECTION'
    $backendPath=New-BackendProjection
    Assert-ProjectionClosure $backendPath
    if((Get-LockedHash (Join-Path $backendPath 'migrations/versions/0010_b53_edit_revision.py')) -cne $Expected0010Sha256){throw 'PROJECTION_0010_SHA256_MISMATCH'}
    $Stage='VENV_IMPORT_AND_DEPENDENCY_CHECK'
    $probe=@'
import importlib, importlib.metadata as md, json, os, pathlib, site, sys
p = pathlib.Path
venv, expected_base, candidate = map(lambda s: p(s).resolve(), sys.argv[1:4])
assert p(sys.executable).resolve() == (venv/'Scripts'/'python.exe').resolve(), 'venv launcher identity'
assert p(sys.prefix).resolve() == venv and p(sys.base_prefix).resolve() == expected_base.parent, 'prefix identity'
assert p(sys._base_executable).resolve() == expected_base, 'base executable identity'
assert tuple(sys.version_info[:3]) == (3,13,15), 'base version mismatch'
assert sys.flags.isolated and not site.ENABLE_USER_SITE and sys.flags.dont_write_bytecode, 'isolation flags'
assert not any(k.upper().startswith(('COUPLEJUDGE','MYSQL','POSTGRES','DATABASE','DB_','PYTHONPATH','PYTHONHOME')) for k in os.environ), 'unexpected ambient DB/Python environment'
site_root = (venv/'Lib'/'site-packages').resolve()
for entry in sys.path:
    if not entry: raise RuntimeError('empty import path')
    q=p(entry).resolve()
    assert q.is_relative_to(venv) or q.is_relative_to(expected_base.parent), 'external import path'
    if q.is_relative_to(expected_base.parent) and not q.is_relative_to(venv):
        assert 'site-packages' not in [v.lower() for v in q.parts], 'system site-packages'
expected={'sqlalchemy':'2.1.4','fastapi':'0.143.1','uvicorn':'0.54.0','httpx':'0.28.1','alembic':'1.20.0'}
for name, version in expected.items():
    assert md.version(name)==version, 'dependency metadata changed: '+name
    module=importlib.import_module(name)
    assert p(module.__file__).resolve().is_relative_to(site_root), 'dependency origin: '+name
    print('IMPORT_PASS='+name+'=='+version)
assert not any(k.startswith('app.') or k=='app' for k in sys.modules), 'unexpected product import'
print(json.dumps({'python_version':sys.version,'prefix':str(venv),'base_executable':str(expected_base),'isolated':True,'database_environment':'ABSENT','imports':expected}))
'@
    $probeFile=Join-Path $RunDir 'venv-probe.py';Save-NewText $probeFile $probe
    $Checks.venv_probe_sha256=Get-LockedHash $probeFile
    if($Checks.venv_probe_sha256 -cne $ExpectedProbeHash){throw 'PROBE_EXPECTED_HASH_MISMATCH'}
    $Dependency='FAIL_OR_INTERRUPTED'
    if ((Invoke-IsolatedPython 'venv-probe' $RunDir @($probeFile,$Venv,$baseExe,$Candidate) $temp) -ne 0) {throw 'VENV_IMPORT_OR_IDENTITY_FAILED'}
    if ((Invoke-IsolatedPython 'pip-check' $RunDir @('-m','pip','check') $temp) -ne 0) {throw 'VENV_DEPENDENCY_CONSISTENCY_FAILED'}
    $Dependency='PASS_SCOPED_IMPORTS_AND_PIP_CHECK'
    $Backend='REUSED_PASS_SCOPED_15_DIRECT_SQLITE'
    $Checks.r2_retest='NOT_RERUN_REUSED_EXACT_EVIDENCE'
    $Stage='HTTP_FAIL_CLOSED_NEGATIVE'
    $HttpScope='FAIL_OR_INTERRUPTED'
    $httpCode=@'
import pathlib, sys
backend=pathlib.Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(backend))
from fastapi.testclient import TestClient
from app.services.g01_send_supervisor_candidate import installed
from app.main import app
assert not installed(), 'Unexpected installed supervisor'
client=TestClient(app, raise_server_exceptions=True)
try:
    for method,path in [('GET','/health'),('GET','/api/v1/couples/me'),('POST','/api/v1/decisions')]:
        response=client.request(method,path)
        assert response.status_code==503, (method,path,response.status_code)
        assert response.json()=={'detail':'Unavailable'}, 'unexpected rejection body'
        assert 'no-store' in response.headers.get('cache-control','').lower(), 'missing no-store'
        print('PASS_SUPERVISOR_ABSENT_REJECTION='+method+' '+path)
finally:
    client.close()
assert not installed(), 'Supervisor unexpectedly changed'
print('HTTP_NEGATIVE_CASES=3')
'@
    $httpFile=Join-Path $RunDir 'http-fail-closed.py'
    Save-NewText $httpFile $httpCode
    $Checks.http_helper_sha256=(Get-LockedHash $httpFile)
    if($Checks.http_helper_sha256 -cne $ExpectedHttpHash){throw 'HTTP_EXPECTED_HASH_MISMATCH'}
    if ((Invoke-IsolatedPython 'http-fail-closed' $backendPath @($httpFile,$backendPath) $temp) -ne 0) {throw 'HTTP_FAIL_CLOSED_NEGATIVE_FAILED'}
    if ('HTTP_NEGATIVE_CASES=3' -notin ((Read-LockedText (Join-Path $RunDir 'http-fail-closed.stdout')) -split '\r?\n')) {throw 'HTTP_NEGATIVE_EVIDENCE_MISSING'}
    $HttpScope='PASS_SCOPED_3_SUPERVISOR_ABSENT_REJECTIONS'
    $Stage='SYNTHETIC_SQLITE_MIGRATION'
    $MigrationScope='FAIL_OR_INTERRUPTED'
    $migrationCode=@'
import ctypes, json, os, pathlib, sqlite3, stat, sys, uuid
from ctypes import wintypes
from contextlib import closing
backend=pathlib.Path(sys.argv[1]).resolve(strict=True)
run=pathlib.Path(sys.argv[2]).resolve(strict=True)
sys.path.insert(0,str(backend))
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy.engine import URL
HEAD='0010_b53_edit_revision'
PREV='0009_g01_unlink_lifecycle'
keys=('CJ_B4_CLI_RUN','CJ_B4_CLI_NONCE','CJ_B4_CLI_URL')
for key in (*keys,'DATABASE_URL','COUPLEJUDGE_DATABASE_URL','SQLALCHEMY_DATABASE_URL','COUPLEJUDGE_MIGRATION_SQLITE_PATH'):
    assert key not in os.environ, 'ambient migration configuration'

def regular_path(p):
    for part in (p,*p.parents):
        info=part.lstat()
        assert not part.is_symlink() and not (getattr(info,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT), 'reparse path'

# Windows locks for mutable synthetic SQLite object and scenario directory; allow SQLite read/write, deny delete.
k32=ctypes.WinDLL('kernel32',use_last_error=True)
k32.CreateFileW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,wintypes.LPVOID,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
k32.CreateFileW.restype=wintypes.HANDLE
k32.CloseHandle.argtypes=[wintypes.HANDLE];k32.CloseHandle.restype=wintypes.BOOL
class Info(ctypes.Structure):
    _fields_=[('attrs',wintypes.DWORD),('created',wintypes.FILETIME),('access',wintypes.FILETIME),('write',wintypes.FILETIME),('volume',wintypes.DWORD),('high',wintypes.DWORD),('low',wintypes.DWORD),('links',wintypes.DWORD),('indexhigh',wintypes.DWORD),('indexlow',wintypes.DWORD)]
k32.GetFileInformationByHandle.argtypes=[wintypes.HANDLE,ctypes.POINTER(Info)];k32.GetFileInformationByHandle.restype=wintypes.BOOL
k32.GetFinalPathNameByHandleW.argtypes=[wintypes.HANDLE,wintypes.LPWSTR,wintypes.DWORD,wintypes.DWORD];k32.GetFinalPathNameByHandleW.restype=wintypes.DWORD
INVALID=ctypes.c_void_p(-1).value

def owned_lock(path,directory=False,create=False):
    access=(0x81 if directory else (0x40000080 if create else 0x80000000))
    share=3 if directory or create else 1
    h=k32.CreateFileW(str(path),access,share,None,1 if create else 3,0x00200000|(0x02000000 if directory else 0),None)
    if h==INVALID or h is None: raise ctypes.WinError(ctypes.get_last_error())
    i=Info()
    if not k32.GetFileInformationByHandle(h,ctypes.byref(i)) or i.attrs&0x400 or bool(i.attrs&0x10)!=directory or (not directory and i.links!=1):
        k32.CloseHandle(h);raise RuntimeError('invalid synthetic object identity')
    final=ctypes.create_unicode_buffer(32768)
    n=k32.GetFinalPathNameByHandleW(h,final,len(final),0)
    if not 0<n<len(final):
        k32.CloseHandle(h);raise RuntimeError('synthetic object final path unavailable')
    actual=final.value
    if actual.startswith('\\\\?\\'): actual=actual[4:]
    if os.path.normcase(os.path.normpath(actual))!=os.path.normcase(os.path.normpath(str(path))):
        k32.CloseHandle(h);raise RuntimeError('synthetic object final path mismatch')
    return h

def config():
    return Config(str(backend/'alembic.ini'))
assert ScriptDirectory.from_config(config()).get_heads()==[HEAD], 'unexpected migration heads'

def quote_name(name):
    assert isinstance(name, str) and name and '\x00' not in name, 'invalid identifier'
    return '"'+name.replace('"','""')+'"'


def snapshot(conn, table, columns=None):
    actual=tuple(sorted(r[1] for r in conn.execute('PRAGMA table_info('+quote_name(table)+')')))
    assert actual, 'missing table'
    cols=actual if columns is None else columns
    assert set(cols)<=set(actual), 'legacy column missing'
    quoted=','.join(quote_name(c) for c in cols)
    rows=conn.execute('SELECT '+quoted+' FROM '+quote_name(table)).fetchall()
    return cols, sorted(rows,key=repr)


def ddl_tokens(sql):
    import re
    return re.findall(r"""'(?:''|[^'])*'|"(?:""|[^"])*"|`(?:``|[^`])*`|\[[^\]]*\]|[A-Za-z_][A-Za-z_0-9]*|\d+|[^\s]""", sql)


def without_edit_column(sql):
    import re
    pattern=r""",\s*(?:"edit_revision"|edit_revision)\s+INTEGER\s+(?:DEFAULT\s+(?:'1'|"1"|1)\s+NOT\s+NULL|NOT\s+NULL\s+DEFAULT\s+(?:'1'|"1"|1))(?=\s*[,\)])"""
    matches=list(re.finditer(pattern,sql,re.I))
    assert len(matches)==1, 'unexpected edit_revision DDL'
    m=matches[0]
    return sql[:m.start()]+sql[m.end():]


def schema_snapshot(conn, omit_edit=False):
    objects=conn.execute('SELECT type,name,tbl_name,sql FROM sqlite_schema ORDER BY type,name').fetchall()
    tables=[name for kind,name,_,_ in objects if kind=='table' and not name.startswith('sqlite_')]
    metadata={}
    for table in tables:
        q=quote_name(table)
        columns=sorted((tuple(r[1:]) for r in conn.execute('PRAGMA table_xinfo('+q+')')
                        if not (omit_edit and table=='decisions' and r[1]=='edit_revision')),key=repr)
        fks=sorted(conn.execute('PRAGMA foreign_key_list('+q+')').fetchall(),key=repr)
        indexes={}
        for _,name,unique,origin,partial in conn.execute('PRAGMA index_list('+q+')'):
            indexes[name]=(unique,origin,partial,tuple((r[0],*r[2:]) for r in conn.execute('PRAGMA index_xinfo('+quote_name(name)+')')))
        metadata[table]=(columns,fks,indexes)
    catalog=[]
    for kind,name,table,sql in objects:
        if omit_edit and kind=='table' and name=='decisions':
            sql=without_edit_column(sql)
        catalog.append((kind,name,table,None if sql is None else ddl_tokens(sql)))
    return catalog,metadata


def connect_checks(c):
    c.execute('PRAGMA foreign_keys=ON')
    assert c.execute('PRAGMA foreign_keys').fetchone()==(1,), 'foreign keys not enabled'


def seed_relationship(c):
    a,b,couple=[uuid.uuid4().hex for _ in range(3)]
    for uid,name in [(a,'synthetic A'),(b,'synthetic B')]:
        c.execute('INSERT INTO users(user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,?,?,?)',(uid,name,'user',1,0))
    c.execute('INSERT INTO couples(couple_id,partner_a_id,partner_b_id,status,version) VALUES (?,?,?,?,?)',(couple,a,b,'active',0))
    for uid,side in [(a,'A'),(b,'B')]:
        c.execute('INSERT INTO current_couple_memberships(user_id,couple_id,side,created_at) VALUES (?,?,?,?)',(uid,couple,side,'2026-01-01 00:00:00'))
    return a,b,couple


def insert_decision(c,case,actor,couple,title,revision=1):
    c.execute('INSERT INTO decisions(case_id,created_by,couple_id,title,description,outcome_submitted,status,outcome_revision) VALUES (?,?,?,?,?,?,?,?)',
              (case,actor,couple,title,'synthetic retained text',0,'created',revision))


def require_rejection(c,sql,params,code):
    c.execute('SAVEPOINT b53_constraint')
    try:
        try:
            c.execute(sql,params)
        except sqlite3.IntegrityError as exc:
            assert exc.sqlite_errorcode==code, 'unexpected constraint error'
        else:
            raise AssertionError('required constraint accepted invalid insert')
    finally:
        c.execute('ROLLBACK TO b53_constraint')
        c.execute('RELEASE b53_constraint')


def scenario(name, staged):
    folder=run/name
    folder.mkdir(exist_ok=False)
    regular_path(folder)
    folder_handle=owned_lock(folder,directory=True)
    db_handle=None
    db=folder/'cli_synthetic.sqlite3'
    assert not db.exists() and not db.is_symlink(), 'target must be new'
    nonce=uuid.uuid4().hex
    with (folder/'cli_test_proof.json').open('x',encoding='utf-8') as out:
        json.dump({'nonce':nonce,'backend':str(backend)},out)
    url=URL.create('sqlite+pysqlite',database=str(db))
    assert url.host is None and url.database==str(db) and not url.query
    env=dict(zip(keys,(str(folder),nonce,url.render_as_string(hide_password=False))))
    os.environ.update(env)
    proof_handle=None
    try:
        proof_handle=owned_lock(folder/'cli_test_proof.json')
        db_handle=owned_lock(db,create=True)
        if staged:
            command.upgrade(config(),PREV)
            regular_path(db)
            with closing(sqlite3.connect(db)) as c:
                connect_checks(c)
                assert c.execute('SELECT version_num FROM alembic_version').fetchall()==[(PREV,)]
                assert 'edit_revision' not in [r[1] for r in c.execute('PRAGMA table_info(decisions)')]
                a,b,couple=seed_relationship(c)
                case,case2=uuid.uuid4().hex,uuid.uuid4().hex
                insert_decision(c,case,a,couple,'synthetic B53',1)
                insert_decision(c,case2,b,couple,'synthetic B53 second',2)
                c.execute('INSERT INTO outcome_reviews(case_id,user_id,confirmation,satisfaction_score) VALUES (?,?,?,?)',(case,a,'confirmed',4))
                c.execute('INSERT INTO compromise_records(compromise_id,case_id,compromising_user_id,supported_user_id) VALUES (?,?,?,?)',(uuid.uuid4().hex,case,a,b))
                c.execute('INSERT INTO outcome_revisions(case_id,revision,old_choice,new_choice,revised_by,reason,revised_at) VALUES (?,?,?,?,?,?,?)',(case,1,'A','B',a,'synthetic reason','2026-01-01 00:00:00'))
                c.execute('INSERT INTO outcome_review_archives(case_id,revision,user_id,confirmation) VALUES (?,?,?,?)',(case,1,a,'confirmed'))
                c.commit()
                prior_schema=schema_snapshot(c)
                tables=tuple(t for t in prior_schema[1] if t!='alembic_version')
                before={table:snapshot(c,table) for table in tables}
                expected_counts={'users':2,'couples':1,'current_couple_memberships':2,'decisions':2,'outcome_reviews':1,'compromise_records':1,'outcome_revisions':1,'outcome_review_archives':1}
                assert all(len(before[t][1])==count for t,count in expected_counts.items()), 'seeded row counts'
            command.upgrade(config(),HEAD)
        else:
            command.upgrade(config(),HEAD)
        regular_path(db)
        with closing(sqlite3.connect(db)) as c:
            connect_checks(c)
            assert c.execute('SELECT version_num FROM alembic_version').fetchall()==[(HEAD,)]
            columns=[r for r in c.execute('PRAGMA table_info(decisions)') if r[1]=='edit_revision']
            assert len(columns)==1 and columns[0][2].upper()=='INTEGER' and columns[0][3]==1 and str(columns[0][4]).strip("'\"")== '1', 'edit_revision schema mismatch'
            assert not c.execute('PRAGMA foreign_key_check').fetchall(), 'foreign key violations'
            assert c.execute('PRAGMA integrity_check').fetchall()==[('ok',)], 'SQLite integrity failed'
            if staged:
                assert schema_snapshot(c,omit_edit=True)==prior_schema, 'legacy schema/constraint/index/catalog changed'
                for table,(cols,rows) in before.items():
                    assert snapshot(c,table,cols)==(cols,rows), 'legacy named-column data changed: '+table
                    if table!='decisions': assert snapshot(c,table)[0]==cols, 'related schema changed: '+table
                assert sorted(c.execute('SELECT case_id,edit_revision FROM decisions').fetchall())==sorted([(case,1),(case2,1)]), 'legacy revision backfill incorrect'
                assert set(snapshot(c,'decisions')[0])==set(before['decisions'][0])|{'edit_revision'}, 'unexpected decision schema delta'
            else:
                a,b,couple=seed_relationship(c)
            # Behavioral checks use new synthetic records and exact expected error codes.
            new_case=uuid.uuid4().hex
            insert_decision(c,new_case,a,couple,'synthetic default')
            assert c.execute('SELECT edit_revision FROM decisions WHERE case_id=?',(new_case,)).fetchall()==[(1,)], 'insert default mismatch'
            require_rejection(c,'INSERT INTO decisions(case_id,created_by,couple_id,title,outcome_submitted,status,outcome_revision,edit_revision) VALUES (?,?,?,?,?,?,?,?)',
                              (uuid.uuid4().hex,a,couple,'synthetic null',0,'created',1,None),sqlite3.SQLITE_CONSTRAINT_NOTNULL)
            require_rejection(c,'INSERT INTO decisions(case_id,created_by,couple_id,title,outcome_submitted,status,outcome_revision) VALUES (?,?,?,?,?,?,?)',
                              (uuid.uuid4().hex,uuid.uuid4().hex,couple,'synthetic invalid FK',0,'created',1),sqlite3.SQLITE_CONSTRAINT_FOREIGNKEY)
            assert not c.execute('PRAGMA foreign_key_check').fetchall(), 'post-fixture foreign key violations'
            c.rollback()
        print('PASS_SYNTHETIC_MIGRATION='+name)
        print('PASS_DEFAULT_NOTNULL_FK='+name)
    finally:
        for key in keys: os.environ.pop(key,None)
        if db_handle is not None: k32.CloseHandle(db_handle)
        if proof_handle is not None: k32.CloseHandle(proof_handle)
        k32.CloseHandle(folder_handle)

scenario('migration-fresh',False)
scenario('migration-from-0009',True)
print('MIGRATION_SCENARIOS=2')
print('MIGRATION_SCHEMA_AND_CONSTRAINT_COVERAGE=2')
'@
    $migrationFile=Join-Path $RunDir 'migration-synthetic.py'
    Save-NewText $migrationFile $migrationCode
    $Checks.migration_helper_sha256=(Get-LockedHash $migrationFile)
    if($Checks.migration_helper_sha256 -cne $ExpectedMigrationHash){throw 'MIGRATION_EXPECTED_HASH_MISMATCH'}
    if ((Invoke-IsolatedPython 'migration-synthetic' $backendPath @($migrationFile,$backendPath,$RunDir) $temp) -ne 0) {throw 'SYNTHETIC_MIGRATION_FAILED'}
    if ('MIGRATION_SCENARIOS=2' -notin ((Read-LockedText (Join-Path $RunDir 'migration-synthetic.stdout')) -split '\r?\n')) {throw 'MIGRATION_EVIDENCE_MISSING'}
    if('MIGRATION_SCHEMA_AND_CONSTRAINT_COVERAGE=2' -cnotin ((Read-LockedText (Join-Path $RunDir 'migration-synthetic.stdout')) -split '\r?\n')){throw 'MIGRATION_CONSTRAINT_EVIDENCE_MISSING'}
    $MigrationScope='PASS_SCOPED_FRESH_AND_0009_TO_0010_SCHEMA_FK_DEFAULTS'
    $Stage='FINAL_INTEGRITY'
    Assert-CandidateUnchanged
    if ((Invoke-CheckedGit @('rev-parse','HEAD')).Trim() -ne $localMain -or -not [string]::IsNullOrWhiteSpace((Invoke-CheckedGit @('status','--porcelain=v1','--untracked-files=no')))) {throw 'MAIN_TRACKED_STATE_CHANGED'}
    if ((Invoke-CheckedGit @('worktree','list','--porcelain')).Trim() -ne $worktrees) {throw 'WORKTREE_STATE_CHANGED'}
    $Checks.runtime_final=Assert-VenvRuntimeIdentity
    Assert-ProjectionClosure $backendPath
    $Checks.dependency_closure_after=Get-DependencyClosure
    if($Checks.dependency_closure_before.sha256 -ne $Checks.dependency_closure_after.sha256 -or $Checks.dependency_closure_before.count -ne $Checks.dependency_closure_after.count){throw 'DEPENDENCY_CLOSURE_CHANGED'}
    foreach($pair in @(@($PSCommandPath,$SourceHash),@((Join-Path $RunDir 'SOURCE.ps1'),$SourceHash),@((Join-Path $RunDir 'native-helper.cs'),$NativeHashExpected),@($probeFile,$Checks.venv_probe_sha256),@($httpFile,$Checks.http_helper_sha256),@($migrationFile,$Checks.migration_helper_sha256))){if((Get-LockedHash $pair[0]) -ne $pair[1]){throw 'FINAL_EXECUTABLE_EVIDENCE_MISMATCH'}}
    if((Invoke-CheckedGit @('ls-remote','--exit-code','origin','refs/heads/main')).Trim() -ne ($GovernanceMain+[char]9+'refs/heads/main')){throw 'REMOTE_MAIN_CHANGED_DURING_RUN'}
    Assert-RunEvidence $RunDir ($GitCalls.ToArray()) ($PythonCalls.ToArray())
    $Checks.complete_call_and_fixed_helper_evidence='MATCH_40_GIT_4_PYTHON'
    $Checks.final_integrity='MATCH';$Stage='COMPLETE_SCOPED_R32_CONTROLLER';$Status='SCOPED_CHILDREN_VERIFIED_PENDING_EXTERNAL_OBSERVER';$ExitCode=0
} catch { $Failure=$_.Exception.Message }
finally {
    if ($OwnedRun) {
        try {
            $ReportPath=Join-Path $RunDir 'CONTROLLER_REPORT.json'
            $report=[ordered]@{status=$Status;stage=$Stage;failure=$Failure;intended_exit=$ExitCode;source_sha256=$SourceHash;scope='R32_REUSE_15_DIRECT_SQLITE_NEGATIVE_HTTP_SYNTHETIC_SQLITE_ONLY';observer_source_sha256=$ObserverSourceSha256;preparation_main=$PreparationMain;rejected_r31_sha256=$RejectedR31SourceHash;rejected_r31_checkpoint=$RejectedR31Checkpoint;recovered_0010_checkpoint=$Recovered0010Checkpoint;actual_controller_exit='EXTERNAL_OBSERVATION_REQUIRED';mysql_migration='NOT_EXECUTED';technical_base=$TechnicalBase;governance_main=$GovernanceMain;ll_version=$CurrentLLVersion;registry_version=$CurrentRegistryVersion;registry_count=$CurrentRegistryCount;registry_blob=$RegistryBlob;prior_runtime_review=6205397326;prior_independent_review=6205310460;r32_review_reference_owner_supplied=$ReviewReference;r32_review_reference_verified_by_script=$false;owner_adoption='PR66_PR67_MERGE_SCOPED_VENV_AND_BASE';prior_report_sha256=$PriorReportHash;blocked_resume_report_sha256=$BlockedResumeReportHash;blocked_resume_source_sha256=$BlockedResumeSourceHash;candidate=$Candidate;checks=$Checks;git_calls=$GitCalls.ToArray();python_calls=$PythonCalls.ToArray();dependency=$Dependency;backend_reviewed=$Backend;backend_process_exit=$TestExit;r2_report_sha256=$R2ReportHash;http_negative=$HttpScope;sqlite_migration=$MigrationScope;supervised_http='NOT_EXECUTED';LL_RETEST='PRIOR_R2_EVIDENCE_NOT_RERUN';full_backend='NOT_EXECUTED';taro_build='NOT_EXECUTED';full_integration='BLOCKED';r1_2='PAUSED';release_gate='V1_NO_GO';limitations=@('Only scoped R3.2 tests; supervisor positive HTTP, MySQL migration, full backend, Taro and release pending; no independent review inferred; controller output remains provisional until exact reviewed observer and actual exit evidence','Base EXE, both DLLs and cfg compared with PR67 owner-adopted identities; launcher compared with PR66; installed dependency provenance not certified by file hashes or pip check','No local main sync or product modification; no install, real DB, Docker, F drive, product push or release','Trusted exclusive Windows owner session required; malicious same-user/admin ACL modification not protected; F02 native evidence mandatory','Controller job check is containment not exact-parent authentication; reviewed observer must launch controller with 30-minute deadline and verify actual exit; controller-only output never accepted')}
            $ReportHash=Publish-Report $ReportPath $report

        } catch {$ReportFailure=$_.Exception.Message;$Status='BLOCKED_REPORT_FAILURE';$ExitCode=1;try{$null=Publish-Report (Join-Path $RunDir 'CONTROLLER_REPORT_FAILURE.json') ([ordered]@{status=$Status;primary_failure=$Failure;report_failure=$ReportFailure;intended_exit=1;full_integration='BLOCKED';release_gate='V1_NO_GO'})}catch{[Console]::Error.WriteLine('CONTROLLER_FALLBACK_PERSISTENCE_FAILED: '+$_.Exception.Message)}}
    }
    try{Release-Locks}catch{$ReportFailure=$_.Exception.Message;$Status='BLOCKED_LOCK_RELEASE';$ExitCode=1;[Console]::Error.WriteLine('LOCK_RELEASE_FAILED: '+$ReportFailure)}
    Write-Host '===== R3.2 CONTROLLER RESULT =====' -ForegroundColor Cyan
    Write-Host "STATUS=$Status";Write-Host "STAGE=$Stage";Write-Host "FAILURE=$Failure";Write-Host "CANDIDATE=$Candidate"
    Write-Host "DEPENDENCY=$Dependency";Write-Host "BACKEND_REVIEWED=$Backend";Write-Host "HTTP_NEGATIVE=$HttpScope";Write-Host "SQLITE_MIGRATION=$MigrationScope";Write-Host 'SUPERVISED_HTTP=NOT_EXECUTED'
    Write-Host "RUN_DIR=$RunDir";Write-Host "REPORT_PATH=$ReportPath";Write-Host "REPORT_SHA256=$ReportHash";Write-Host "REPORT_FAILURE=$ReportFailure";Write-Host "EXIT_CODE=$ExitCode"
    Write-Host 'FULL_INTEGRATION=BLOCKED';Write-Host 'RELEASE_GATE=V1_NO_GO'
}
exit $ExitCode
