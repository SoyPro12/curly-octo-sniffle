using UnrealBuildTool;

public class RobotRoguelite : ModuleRules
{
	public RobotRoguelite(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"MotionWarping",
			"PoseSearch",
			"AnimationWarpingRuntime",
			"UMG"
		});

		PrivateDependencyModuleNames.AddRange(new string[] {
			"AIModule",
			"Slate",
			"SlateCore"
		});

		// Bestanden staan per domein in een submap en includen elkaar met het pad vanaf de modulemap,
		// bijvoorbeeld "Combat/RRCombatComponent.h".
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
