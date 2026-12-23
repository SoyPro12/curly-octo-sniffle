using UnrealBuildTool;

public class RobotRogueliteTests : ModuleRules
{
	public RobotRogueliteTests(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PrivateDependencyModuleNames.AddRange(new string[] {
			"AIModule",
			"Core",
			"CoreUObject",
			"Engine",
			"EnhancedInput",
			"MotionWarping",
			"RobotRoguelite",
			"RobotRogueliteUAFProef",
			"UAF",
			"UMG"
		});
	}
}
