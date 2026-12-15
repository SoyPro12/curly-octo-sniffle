#include "Combat/RRHealthTestListener.h"

#include "Combat/RRHealthComponent.h"

void URRHealthTestListener::Listen(URRHealthComponent& Health)
{
	Health.OnHealthChanged.AddDynamic(this, &URRHealthTestListener::HandleHealthChanged);
	Health.OnMaxHealthChanged.AddDynamic(this, &URRHealthTestListener::HandleMaxHealthChanged);
	Health.OnDefeated.AddDynamic(this, &URRHealthTestListener::HandleDefeated);
}

void URRHealthTestListener::HandleHealthChanged(URRHealthComponent* HealthComponent, AActor* Instigator, float NewHealth, float Delta)
{
	++ChangedCount;
	LastNewHealth = NewHealth;
	LastDelta = Delta;
	LastInstigator = Instigator;

	if (FollowUpDamage > 0.f && ChangedCount == 1)
	{
		HealthComponent->ApplyHealthChange(Instigator, -FollowUpDamage);
	}
	if (bResetWhenEmptied && NewHealth <= 0.f)
	{
		HealthComponent->ResetHealth();
	}
}

void URRHealthTestListener::HandleMaxHealthChanged(URRHealthComponent* HealthComponent, float NewMaxHealth)
{
	++MaxChangedCount;
	LastMaxHealth = NewMaxHealth;
}

void URRHealthTestListener::HandleDefeated(URRHealthComponent* HealthComponent, AActor* Instigator)
{
	++DefeatedCount;
	DefeatedBy = Instigator;
}
