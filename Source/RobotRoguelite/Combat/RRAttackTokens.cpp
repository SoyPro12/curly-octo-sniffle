#include "Combat/RRAttackTokens.h"

bool FRRAttackTokenPool::TryAcquire(uint32 Id, double Now)
{
	if (Holds(Id))
	{
		return true;
	}

	if (NumHeld() >= Settings.MaxTokens)
	{
		return false;
	}

	if (LastGrantTime.IsSet() && Now - LastGrantTime.GetValue() < Settings.MinTimeBetweenGrants)
	{
		return false;
	}

	if (const double* ReleaseTime = ReleaseTimes.Find(Id); ReleaseTime && Now - *ReleaseTime < Settings.HolderCooldown)
	{
		return false;
	}

	Holders.Add(Id);
	LastGrantTime = Now;
	return true;
}

void FRRAttackTokenPool::Release(uint32 Id, double Now)
{
	// Alleen wie een token had, krijgt een cooldown: een vijand mag altijd teruggeven, ook als hij niet aan het aanvallen was.
	if (Holders.Remove(Id) > 0)
	{
		ReleaseTimes.Add(Id, Now);
	}
}

void FRRAttackTokenPool::Forget(uint32 Id)
{
	Holders.Remove(Id);
	ReleaseTimes.Remove(Id);
}
