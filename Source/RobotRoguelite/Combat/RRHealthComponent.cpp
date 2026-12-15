#include "Combat/RRHealthComponent.h"

URRHealthComponent::URRHealthComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

float URRHealthComponent::ApplyHealthChange(AActor* Instigator, float Delta)
{
	if (!FMath::IsFinite(Delta) || FMath::IsNearlyZero(Delta) || IsDefeated())
	{
		return 0.f;
	}

	const float OldHealth = GetHealth();
	DamageTaken = FMath::Clamp(DamageTaken - Delta, 0.f, MaxHealth);

	// Teruglezen uit de opgeslagen toestand, zodat de melding na afronding precies overeenkomt met GetHealth().
	const float NewHealth = GetHealth();
	const float AppliedDelta = NewHealth - OldHealth;
	if (FMath::IsNearlyZero(AppliedDelta))
	{
		return 0.f;
	}

	OnHealthChanged.Broadcast(this, Instigator, NewHealth, AppliedDelta);

	// Alleen de aanroep die zelf op nul kwam, meldt de nederlaag: een geneste aanroep vanuit een luisteraar deed dat al.
	// Zette een luisteraar het doelwit meteen terug (een "tweede leven"), dan is er geen nederlaag.
	if (NewHealth <= 0.f && IsDefeated())
	{
		OnDefeated.Broadcast(this, Instigator);
	}
	return AppliedDelta;
}

float URRHealthComponent::GetHealthFraction() const
{
	// SetMaxHealth houdt het maximum op minstens 1, maar ClampMin begrenst alleen het invoerveld in de editor. Een default
	// die via een script op nul of minder staat, geeft hier 0, net zoals IsDefeated() dan true geeft.
	const float Max = GetMaxHealth();
	return Max > 0.f ? FMath::Clamp(GetHealth() / Max, 0.f, 1.f) : 0.f;
}

void URRHealthComponent::ResetHealth()
{
	const float Restored = DamageTaken;
	if (FMath::IsNearlyZero(Restored))
	{
		return;
	}

	DamageTaken = 0.f;
	OnHealthChanged.Broadcast(this, nullptr, GetHealth(), Restored);
}

void URRHealthComponent::SetMaxHealth(float NewMaxHealth)
{
	if (!FMath::IsFinite(NewMaxHealth))
	{
		return;
	}

	const float OldMaxHealth = MaxHealth;
	const float OldHealth = GetHealth();
	MaxHealth = FMath::Max(1.f, NewMaxHealth);
	DamageTaken = MaxHealth - FMath::Clamp(OldHealth, 0.f, MaxHealth);

	if (MaxHealth != OldMaxHealth)
	{
		OnMaxHealthChanged.Broadcast(this, MaxHealth);
	}
	const float AppliedDelta = GetHealth() - OldHealth;
	if (!FMath::IsNearlyZero(AppliedDelta))
	{
		OnHealthChanged.Broadcast(this, nullptr, GetHealth(), AppliedDelta);
	}
}
