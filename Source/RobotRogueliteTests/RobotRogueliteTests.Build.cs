using UnrealBuildTool;

public class RobotRogueliteTests : ModuleRules
{
	public RobotRogueliteTests(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PrivateDependencyModuleNames.AddRange(new string[] {
			"AIModule",
			"AssetRegistry",
			"Core",
			"CoreUObject",
			"Engine",
			"EngineSettings",
			"EnhancedInput",
			"ImageCore",
			"InputCore",
			"MotionWarping",
			"PoseSearch",
			"RobotRoguelite",
			"RenderCore",
			"RHI",
			"RobotRogueliteUAFProef",
			"UAF",
			"UMG"
		});
	}
}
