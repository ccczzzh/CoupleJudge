using System;
using System.Threading.Tasks;

namespace B53.R33;
internal static class RoleMain
{
    public static async Task<int> Main(string[] args)
    {
        try {
#if issuer
            if (args.Length != 0) throw new ArgumentException("issuer arguments");
            await WindowsGrantSession.AuthorizeChild();
#elif observer || controller
            if (args.Length != 1 || !Guid.TryParseExact(args[0], "N", out var instance) || instance == Guid.Empty)
                throw new ArgumentException("launch instance");
#if observer
            await WindowsGrantSession.RunObserver(instance);
#else
            await WindowsGrantSession.RunController(instance);
#endif
#else
            throw new InvalidOperationException("no compiled role");
#endif
            return 0;
        } catch (Exception error) {
            Console.Error.WriteLine(error.GetType().Name + ": " + error.Message);
            return 1;
        }
    }
}
