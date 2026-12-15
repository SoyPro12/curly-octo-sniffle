using UnrealBuildTool;

public class RobotRogueliteTarget : TargetRules
{
	public RobotRogueliteTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.V8;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
		ExtraModuleNames.Add("RobotRoguelite");
	}
}
