using UnrealBuildTool;

public class RobotRogueliteEditorTarget : TargetRules
{
	public RobotRogueliteEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("RobotRoguelite");
	}
}
