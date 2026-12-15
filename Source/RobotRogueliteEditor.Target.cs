using UnrealBuildTool;

public class RobotRogueliteEditorTarget : TargetRules
{
	public RobotRogueliteEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V8;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
		ExtraModuleNames.AddRange(new string[] { "RobotRoguelite", "RobotRogueliteUAFProef", "RobotRogueliteTests" });
	}
}
