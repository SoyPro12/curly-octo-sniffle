using UnrealBuildTool;

public class RobotRogueliteTests : ModuleRules
{
	public RobotRogueliteTests(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PrivateDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"ImageCore",
			"MotionWarping",
			"PoseSearch",
			"RobotRoguelite",
			"RenderCore",
			"RHI",
			"RobotRogueliteUAFProef",
			"UAF"
		});
	}
}
