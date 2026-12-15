using UnrealBuildTool;

// Alles wat de UAF-proef aan C++ nodig heeft. Staat apart zodat de gamemodule niets van UAF weet:
// wie de proef weghaalt, verwijdert deze module, de map /Game/UAFProef en de regel in het .uproject.
public class RobotRogueliteUAFProef : ModuleRules
{
	public RobotRogueliteUAFProef(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine"
		});

		PrivateDependencyModuleNames.AddRange(new string[] {
			"RenderCore",
			"RHI",
			"UAF"
		});

		// De testmodule include't de headers van deze module rechtstreeks.
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
