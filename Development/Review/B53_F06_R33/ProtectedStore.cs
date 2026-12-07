using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.AccessControl;
using System.Security.Principal;
using Microsoft.Win32.SafeHandles;

namespace B53.R33;

// The installation is provisioned offline. Its only mutable child is ledger.
// Hold each ancestor against rename/delete and reject reparse or hardlink aliases.
internal sealed class ProtectedStore : IDisposable
{
    internal const string Root = @"C:\Program Files\BTWN\R33";
    internal const string Ledger = Root + @"\ledger";
    internal const string FaultLedger = Root + @"\audit-fault";
    private const string SystemSid="S-1-5-18", AdminSid="S-1-5-32-544";
    private const string Installer="S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464";
    private readonly Dictionary<string,SafeFileHandle> held = new(StringComparer.OrdinalIgnoreCase);

    [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]
    private static extern SafeFileHandle CreateFileW(string path,uint access,uint share,IntPtr sa,uint mode,uint flags,IntPtr template);
    [StructLayout(LayoutKind.Sequential)]
    private struct Info { public uint attr; public longDummy creation,access,write; public uint volume,high,low,links,indexHigh,indexLow; }
    [StructLayout(LayoutKind.Sequential)] private struct longDummy { public uint lo,hi; }
    [DllImport("kernel32",SetLastError=true)]
    private static extern bool GetFileInformationByHandle(SafeFileHandle h,out Info info);
    [DllImport("advapi32")] private static extern uint GetSecurityInfo(SafeFileHandle h,int kind,uint flags,
        out IntPtr owner,out IntPtr group,out IntPtr dacl,out IntPtr sacl,out IntPtr descriptor);
    [DllImport("advapi32")] private static extern uint GetSecurityDescriptorLength(IntPtr descriptor);
    [DllImport("kernel32")] private static extern IntPtr LocalFree(IntPtr p);

    internal static void CheckAcl(RawSecurityDescriptor descriptor,string ledgerSid,bool ancestor)
    {
        bool Trusted(SecurityIdentifier id) => id != null &&
            (id.Value==SystemSid || id.Value==AdminSid || id.Value==Installer || id.Value==ledgerSid);
        if (!Trusted(descriptor.Owner) || descriptor.DiscretionaryAcl==null)
            throw new UnauthorizedAccessException("storage owner or null DACL");
        // Ancestors may grant creation of siblings, never replacement of held children.
        int mutation = unchecked((int)0x500D0150) | (ancestor ? 0 : 0x06);
        foreach (GenericAce ace in descriptor.DiscretionaryAcl)
        {
            if ((ace.AceFlags & AceFlags.InheritOnly)!=0 && ledgerSid==null) continue;
            if (ace is not CommonAce rule || rule.IsCallback) throw new UnauthorizedAccessException("unsupported ACL");
            if (rule.AceQualifier==AceQualifier.AccessAllowed && !Trusted(rule.SecurityIdentifier) &&
                (rule.AccessMask & mutation)!=0) throw new UnauthorizedAccessException("untrusted storage writer");
        }
    }
    private SafeFileHandle Hold(string path,bool directory,string ledgerSid=null)
    {
        if (held.TryGetValue(path,out var existing)) return existing;
        var parent=Directory.GetParent(path);
        if (parent!=null) Hold(parent.FullName,true);
        var h=CreateFileW(path,directory?0x20080u:0x80020000u,directory?3u:1u,IntPtr.Zero,3,0x02200000,IntPtr.Zero);
        try
        {
            if (h.IsInvalid || !GetFileInformationByHandle(h,out var info)) throw new Win32Exception();
            if ((info.attr&0x400)!=0 || ((info.attr&16)!=0)!=directory || (!directory && info.links!=1))
                throw new UnauthorizedAccessException("storage alias");
            uint err=GetSecurityInfo(h,1,5,out _,out _,out _,out _,out var sd);
            if (err!=0) throw new Win32Exception((int)err);
            try {
                var data=new byte[GetSecurityDescriptorLength(sd)];
                Marshal.Copy(sd,data,0,data.Length);
                CheckAcl(new RawSecurityDescriptor(data,0),ledgerSid,directory && !path.StartsWith(Root,StringComparison.OrdinalIgnoreCase));
            } finally { LocalFree(sd); }
            held.Add(path,h);
            return h;
        } catch { h.Dispose(); throw; }
    }
    internal void HoldLedger(string issuerSid) => Hold(Ledger,true,issuerSid);
    internal void HoldFaultLedger(string issuerSid) => Hold(FaultLedger,true,issuerSid);
    internal static void CheckPackageNames(IEnumerable<string> names)
    {
        var expected=new HashSet<string>(StringComparer.OrdinalIgnoreCase) {
            "policy.json","manifest.json","manifest.sig","approval.json","objects","ledger","audit-fault",
            "issuer.exe","observer.exe","controller.exe"
        };
        foreach(string name in names) if(!expected.Remove(name)) throw new InvalidDataException("unbound package sidecar");
        if(expected.Count!=0) throw new InvalidDataException("incomplete package");
    }
    internal void CheckPackage()
    {
        Hold(Root,true);
        // Exactly one protected directory level. Deny private DLLs, runtime
        // config, .local redirects and other unmeasured neighbors of the images.
        CheckPackageNames(Directory.EnumerateFileSystemEntries(Root).Select(Path.GetFileName));
    }
    internal byte[] Read(string relative,int limit=4*1024*1024)
    {
        string path=Path.GetFullPath(Path.Combine(Root,relative));
        if (!path.StartsWith(Root+"\\",StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("package path");
        var file=Hold(path,false);
        long size=RandomAccess.GetLength(file);
        if (size<1 || size>limit) throw new InvalidDataException("package size");
        byte[] bytes=new byte[(int)size];
        int used=0;
        while (used<bytes.Length) {
            int read=RandomAccess.Read(file,bytes.AsSpan(used),used);
            if (read==0) throw new EndOfStreamException();
            used+=read;
        }
        return bytes;
    }
    internal string FileHash(string name)
    {
        return ExternalToolHash(Path.Combine(Root,name));
    }
    internal string ExternalToolHash(string path)
    {
        var handle=Hold(path,false);
        using var stream=new FileStream(new SafeFileHandle(handle.DangerousGetHandle(),false),FileAccess.Read);
        stream.Position=0;
        return Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(stream));
    }
    public void Dispose() { foreach(var h in held.Values.Reverse()) h.Dispose(); }
}
