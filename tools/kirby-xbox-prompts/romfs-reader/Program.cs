// Reads a Switch game's romfs from the person's own files and writes the files asked for to a folder.
//
//   romfs-reader <prod.keys> <base.nsp> <update.nsp or -> list|extract <out folder or -> [path filter]
//
// An NSP is a PFS0 holding NCAs and, for eShop titles, a ticket (.tik) with the title key the NCAs are
// encrypted with. The program NCA's data section is the romfs; an update's program NCA is a patch over the
// base's (BKTR), which LibHac lays over when both are given. The filter keeps paths containing it (not
// starting with "/", which Git Bash rewrites into a Windows path). Nothing is written except under <out>.

using LibHac.Common;
using LibHac.Common.Keys;
using LibHac.Fs;
using LibHac.Fs.Fsa;
using LibHac.FsSystem;
using LibHac.Spl;
using LibHac.Tools.Es;
using LibHac.Tools.Fs;
using LibHac.Tools.FsSystem;
using LibHac.Tools.FsSystem.NcaUtils;
using Path = System.IO.Path;

if (args.Length < 5 || (args[3] != "list" && args[3] != "extract"))
{
    Console.Error.WriteLine("usage: romfs-reader <prod.keys> <base.nsp> <update.nsp|-> list|extract <out|-> [filter]");
    return 2;
}

var keys = new KeySet();
ExternalKeyReader.ReadKeyFile(keys, args[0], null, null, null);

// Opens an NSP, registers its tickets' title keys, and returns its program NCA.
Nca OpenProgram(string nspPath)
{
    var pfs = new PartitionFileSystem();
    pfs.Initialize(new LocalStorage(nspPath, FileAccess.Read)).ThrowIfFailure();

    foreach (var entry in pfs.EnumerateEntries("/", "*.tik", SearchOptions.Default))
    {
        using var file = new UniqueRef<IFile>();
        pfs.OpenFile(ref file.Ref, entry.FullPath.ToU8Span(), OpenMode.Read).ThrowIfFailure();
        var ticket = new Ticket(file.Release().AsStream());
        keys.ExternalKeySet.Add(new RightsId(ticket.RightsId), new AccessKey(ticket.GetTitleKey(keys)));
    }

    Nca? program = null;
    foreach (var entry in pfs.EnumerateEntries("/", "*.nca", SearchOptions.Default))
    {
        using var file = new UniqueRef<IFile>();
        pfs.OpenFile(ref file.Ref, entry.FullPath.ToU8Span(), OpenMode.Read).ThrowIfFailure();
        var nca = new Nca(keys, file.Release().AsStorage());
        if (nca.Header.ContentType == NcaContentType.Program)
        {
            program = nca;
            Console.Error.WriteLine($"{Path.GetFileName(nspPath)}: program {nca.Header.TitleId:X16}");
        }
    }
    return program ?? throw new InvalidOperationException($"{nspPath}: no program NCA");
}

var baseNca = OpenProgram(args[1]);
IFileSystem romfs = args[2] == "-"
    ? baseNca.OpenFileSystem(NcaSectionType.Data, IntegrityCheckLevel.ErrorOnInvalid)
    : baseNca.OpenFileSystemWithPatch(OpenProgram(args[2]), NcaSectionType.Data, IntegrityCheckLevel.ErrorOnInvalid);

var filter = args.Length > 5 ? args[5] : null;
var count = 0;
foreach (var entry in romfs.EnumerateEntries("/", "*", SearchOptions.RecurseSubdirectories))
{
    if (entry.Type != DirectoryEntryType.File) continue;
    if (filter != null && !entry.FullPath.Contains(filter, StringComparison.Ordinal)) continue;
    count++;
    if (args[3] == "list")
    {
        Console.WriteLine($"{entry.Size}\t{entry.FullPath}");
        continue;
    }
    var destination = Path.Combine(args[4], entry.FullPath.TrimStart('/'));
    Directory.CreateDirectory(Path.GetDirectoryName(destination)!);
    using var source = new UniqueRef<IFile>();
    romfs.OpenFile(ref source.Ref, entry.FullPath.ToU8Span(), OpenMode.Read).ThrowIfFailure();
    using var output = File.Create(destination);
    source.Get.AsStream().CopyTo(output);
}
Console.Error.WriteLine($"{count} file(s) {(args[3] == "list" ? "listed" : "extracted")}");
return 0;
