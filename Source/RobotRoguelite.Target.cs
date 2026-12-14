using UnrealBuildTool;

public class RobotRogueliteTarget : TargetRules
{
	public RobotRogueliteTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("RobotRoguelite");
	}
}
