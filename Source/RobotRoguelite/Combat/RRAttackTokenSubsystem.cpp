#include "Combat/RRAttackTokenSubsystem.h"

#include "Engine/World.h"
#include "GameFramework/Actor.h"

bool URRAttackTokenSubsystem::RequestToken(AActor* Holder)
{
	ForgetDestroyedHolders();

	if (!IsValid(Holder))
	{
		return false;
	}

	uint32& HolderId = HolderIds.FindOrAdd(Holder);
	if (HolderId == 0)
	{
		HolderId = NextHolderId++;
	}
	return Pool.TryAcquire(HolderId, GetWorldRef().GetTimeSeconds());
}

void URRAttackTokenSubsystem::ReleaseToken(AActor* Holder)
{
	if (const uint32* HolderId = HolderIds.Find(Holder))
	{
		Pool.Release(*HolderId, GetWorldRef().GetTimeSeconds());
	}
}

bool URRAttackTokenSubsystem::HasToken(const AActor* Holder) const
{
	// Zoals GetNumTokensHeld: een vernietigde houder telt meteen niet meer mee.
	const uint32* HolderId = IsValid(Holder) ? HolderIds.Find(Holder) : nullptr;
	return HolderId && Pool.Holds(*HolderId);
}

void URRAttackTokenSubsystem::SetSettings(const FRRAttackTokenSettings& NewSettings)
{
	Pool.SetSettings(NewSettings);
}

int32 URRAttackTokenSubsystem::GetNumTokensHeld() const
{
	// Niet Pool.NumHeld(): een vernietigde houder blijft in de pot tot de volgende aanvraag, maar telt hier al niet meer mee.
	int32 NumHeld = 0;
	for (const TPair<TObjectKey<AActor>, uint32>& Holder : HolderIds)
	{
		if (Holder.Key.ResolveObjectPtr() && Pool.Holds(Holder.Value))
		{
			++NumHeld;
		}
	}
	return NumHeld;
}

bool URRAttackTokenSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	// Alleen waar gespeeld wordt, niet in de editorwereld.
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void URRAttackTokenSubsystem::ForgetDestroyedHolders()
{
	for (auto Holder = HolderIds.CreateIterator(); Holder; ++Holder)
	{
		if (!Holder.Key().ResolveObjectPtr())
		{
			Pool.Forget(Holder.Value());
			Holder.RemoveCurrent();
		}
	}
}
