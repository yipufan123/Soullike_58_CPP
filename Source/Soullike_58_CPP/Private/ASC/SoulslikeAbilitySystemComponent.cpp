// Fill out your copyright notice in the Description page of Project Settings.


#include "Soullike_58_CPP/Public/ASC/SoulslikeAbilitySystemComponent.h"

#include "ASC/Abilities/SoulslikeGameplayAbility.h"


USoulslikeAbilitySystemComponent::USoulslikeAbilitySystemComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}


//根据InputTag进行激活能力
bool USoulslikeAbilitySystemComponent::TryActivateAbilityByInputTag(const FGameplayTag& InputTag)
{
	if (!InputTag.IsValid())
	{
		return false;	
	}
	
	for (const FGameplayAbilitySpec& Spec:GetActivatableAbilities())
	{
		if (!Spec.Ability || !Spec.IsActive())
		{
			continue;
		}
		USoulslikeGameplayAbility* SoulslikeAbility = Cast<USoulslikeGameplayAbility>(Spec.Ability);
		if (SoulslikeAbility && SoulslikeAbility->InputTag.MatchesTagExact(InputTag))
		{
			return TryActivateAbility(Spec.Handle);			
		}
	}
	
	return false;
}


void USoulslikeAbilitySystemComponent::AbilityInputTagPressed(const FGameplayTag& TargetTag)
{
	TryActivateAbilityByInputTag(TargetTag);
}

