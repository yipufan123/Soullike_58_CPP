// Fill out your copyright notice in the Description page of Project Settings.


#include "Soullike_58_CPP/Public/ASC/SoulslikeAbilitySystemComponent.h"


USoulslikeAbilitySystemComponent::USoulslikeAbilitySystemComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}


//待修改 有问题的方法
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
		
		if (Spec.DynamicAbilityTags.HasTagExact(InputTag))
		{
			FGameplayAbilitySpecHandle SpecHandle= Spec.Ability->GetCurrentAbilitySpecHandle();
			TryActivateAbility(SpecHandle);			
			return true;
		}
	}
	
	return false;
}


void USoulslikeAbilitySystemComponent::AbilityInputTagPressed(const FGameplayTag& TargetTag)
{
	TryActivateAbilityByInputTag(TargetTag);
}

