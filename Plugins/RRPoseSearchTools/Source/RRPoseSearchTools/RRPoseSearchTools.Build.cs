using UnrealBuildTool;

public class RRPoseSearchTools : ModuleRules
{
	public RRPoseSearchTools(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PrivateDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"PoseSearch"
		});
	}
}
