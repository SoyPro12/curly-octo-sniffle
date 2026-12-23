#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "RRPoseSearchToolsLibrary.generated.h"

class UPoseSearchDatabase;

/**
 * Editorhulp voor Python-scripts (Tools/EditorScripts/gasp_motion_matching.py). De lijst met animaties van een
 * Pose Search-database is in UE 5.9 niet vanuit Python te lezen of te zetten (UPROPERTY zonder EditAnywhere); deze
 * functies doen dat in C++, met alle instellingen per animatie (spiegelen, samplingbereik, uitgeschakeld) erbij.
 */
UCLASS()
class URRPoseSearchToolsLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Vervangt de animaties van Target door die van alle Sources, in volgorde, met elke animatie vervangen volgens
	 * Remap (bron -> geretargete kopie). Een animatie die niet in Remap staat, komt niet in Target en staat in Missing.
	 * Geeft het aantal animaties in Target terug.
	 */
	UFUNCTION(BlueprintCallable, Category = "RR|PoseSearch")
	static int32 RebuildDatabase(UPoseSearchDatabase* Target, const TArray<UPoseSearchDatabase*>& Sources,
		const TMap<UObject*, UObject*>& Remap, TArray<FString>& Missing);

	/** Eén regel per animatie: pad, aan/uit, spiegeloptie en samplingbereik. Om te vergelijken met de bron. */
	UFUNCTION(BlueprintCallable, Category = "RR|PoseSearch")
	static TArray<FString> DescribeDatabase(const UPoseSearchDatabase* Database);
};
