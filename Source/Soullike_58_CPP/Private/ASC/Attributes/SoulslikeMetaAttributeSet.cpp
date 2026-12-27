// Fill out your copyright notice in the Description page of Project Settings.


#include "ASC/Attributes/SoulslikeMetaAttributeSet.h"

#include "GameplayEffectExtension.h"
#include "ASC/Attributes/SoulslikeVitalAttributeSet.h"

USoulslikeMetaAttributeSet::USoulslikeMetaAttributeSet()
{
	InitInComingDamage(0.f);
	InitInComingPoiseDamage(0.f);
	InitHealing(0.f);
}

void USoulslikeMetaAttributeSet::PostGameplayEffectExecute(const struct FGameplayEffectModCallbackData& Data)
{
	Super::PostGameplayEffectExecute(Data);
	
	UAbilitySystemComponent* ASC = GetOwningAbilitySystemComponent();
	if (!ASC) return;
	
	
	
	if (Data.EvaluatedData.Attribute == GetInComingDamageAttribute())
	{
		const float Damage = GetInComingDamage();
		SetInComingDamage(0.f);
		
		if (Damage>0.f)
		{
			//查看原组件中是否有VitalAttributeSet
			if (const USoulslikeVitalAttributeSet* VitalAttributes = ASC->GetSet<USoulslikeVitalAttributeSet>())
			{
				float NewHealth = FMath::Clamp(VitalAttributes->GetHealth()-Damage,0.f,VitalAttributes->GetMaxHealth());
				ASC->SetNumericAttributeBase(USoulslikeVitalAttributeSet::GetHealthAttribute(), NewHealth);
				UE_LOG(LogTemp, Log,
				   TEXT("[Soulslike] %s took %.1f damage, Health=%.1f/%.1f"),
				   *GetNameSafe(ASC->GetAvatarActor()),
				   Damage,
				   NewHealth,
				   VitalAttributes->GetMaxHealth());
				
			}
		}
	}
	
	else if (Data.EvaluatedData.Attribute == GetInComingPoiseDamageAttribute())
	{
		const float PoiseDamage = GetInComingPoiseDamage();
		SetInComingPoiseDamage(0.f);

		if (PoiseDamage > 0.f)
		{
			if (const USoulslikeVitalAttributeSet* Vital =
				ASC->GetSet<USoulslikeVitalAttributeSet>())
			{
				const float NewPoise =
					FMath::Clamp(Vital->GetPoise() - PoiseDamage, 0.f, Vital->GetMaxPoise());

				ASC->SetNumericAttributeBase(
					USoulslikeVitalAttributeSet::GetPoiseAttribute(),
					NewPoise);

				UE_LOG(LogTemp, Log,
					TEXT("[Soulslike] %s poise -%.1f, Poise=%.1f/%.1f"),
					*GetNameSafe(ASC->GetAvatarActor()),
					PoiseDamage,
					NewPoise,
					Vital->GetMaxPoise());
			}
		}
	}
	
	
}
