#include "RRPoseSearchToolsLibrary.h"

#include "Modules/ModuleManager.h"
#include "PoseSearch/PoseSearchDatabase.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, RRPoseSearchTools)

int32 URRPoseSearchToolsLibrary::RebuildDatabase(UPoseSearchDatabase* Target, const TArray<UPoseSearchDatabase*>& Sources,
	const TMap<UObject*, UObject*>& Remap, TArray<FString>& Missing)
{
	Missing.Reset();
	if (!Target)
	{
		return 0;
	}

	TArray<FPoseSearchDatabaseAnimationAsset> Entries;
	for (const UPoseSearchDatabase* Source : Sources)
	{
		if (!Source)
		{
			continue;
		}
		for (int32 Index = 0; Index < Source->GetNumAnimationAssets(); ++Index)
		{
			const FPoseSearchDatabaseAnimationAsset* Entry = Source->GetDatabaseAnimationAsset(Index);
			if (!Entry)
			{
				continue;
			}
			UObject* const* Replacement = Remap.Find(Entry->AnimAsset.Get());
			if (!Replacement || !*Replacement)
			{
				Missing.Add(GetPathNameSafe(Entry->AnimAsset.Get()));
				continue;
			}
			FPoseSearchDatabaseAnimationAsset Copy = *Entry;
			Copy.AnimAsset = *Replacement;
			Entries.Add(Copy);
		}
	}

	Target->Modify();
	for (int32 Index = Target->GetNumAnimationAssets() - 1; Index >= 0; --Index)
	{
		Target->RemoveAnimationAssetAt(Index);
	}
	for (const FPoseSearchDatabaseAnimationAsset& Entry : Entries)
	{
		Target->AddAnimationAsset(Entry);
	}
	Target->MarkPackageDirty();
	return Target->GetNumAnimationAssets();
}

TArray<FString> URRPoseSearchToolsLibrary::DescribeDatabase(const UPoseSearchDatabase* Database)
{
	TArray<FString> Lines;
	if (!Database)
	{
		return Lines;
	}
	const UEnum* MirrorEnum = StaticEnum<EPoseSearchMirrorOption>();
	for (int32 Index = 0; Index < Database->GetNumAnimationAssets(); ++Index)
	{
		if (const FPoseSearchDatabaseAnimationAsset* Entry = Database->GetDatabaseAnimationAsset(Index))
		{
			Lines.Add(FString::Printf(TEXT("%s|%d|%s|%.3f-%.3f"), *GetNameSafe(Entry->AnimAsset.Get()), Entry->bEnabled ? 1 : 0,
				*MirrorEnum->GetNameStringByValue(static_cast<int64>(Entry->MirrorOption)),
				Entry->SamplingRange.Min, Entry->SamplingRange.Max));
		}
	}
	return Lines;
}
