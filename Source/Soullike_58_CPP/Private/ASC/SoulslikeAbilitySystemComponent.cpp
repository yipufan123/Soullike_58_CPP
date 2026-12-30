// Fill out your copyright notice in the Description page of Project Settings.


#include "Soullike_58_CPP/Public/ASC/SoulslikeAbilitySystemComponent.h"

#include "ASC/Abilities/SoulslikeGameplayAbility.h"


USoulslikeAbilitySystemComponent::USoulslikeAbilitySystemComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void USoulslikeAbilitySystemComponent::AbilityInputTagPressed(const FGameplayTag& InputTag)
{
	//TryActivateAbilityByInputTag(TargetTag);
	if (!InputTag.IsValid())
	{
		return;
	}
	
	for (const FGameplayAbilitySpec& Spec :GetActivatableAbilities())
	{
		if (Spec.Ability && Spec.GetDynamicSpecSourceTags().HasTagExact(InputTag))
		{
			InputPressedSpecHandles.AddUnique(Spec.Handle);
			InputHeldSpecHandles.AddUnique(Spec.Handle);
		}
	}
}

void USoulslikeAbilitySystemComponent::AbilityInputTagReleased(const FGameplayTag& InputTag)
{
	//TryActivateAbilityByInputTag(TargetTag);
	if (!InputTag.IsValid())
	{
		return;
	}
	
	for (const FGameplayAbilitySpec& Spec :GetActivatableAbilities())
	{
		if (Spec.Ability && Spec.GetDynamicSpecSourceTags().HasTagExact(InputTag))
		{
			InputReleasedSpecHandles.AddUnique(Spec.Handle);
			InputHeldSpecHandles.Remove(Spec.Handle);
		}
	}
}

void USoulslikeAbilitySystemComponent::ProcessAbilityInput(float DeltaTime, bool bGamePaused)
{
	(void)DeltaTime;
    if (bGamePaused)
    {
        return;
    }

    TArray<FGameplayAbilitySpecHandle> AbilitiesToActivate;
    AbilitiesToActivate.Reset();

    // 按住输入持续激活的类型，例如后续的格挡
    for (const FGameplayAbilitySpecHandle& SpecHandle : InputHeldSpecHandles)
    {
        if (const FGameplayAbilitySpec* AbilitySpec = FindAbilitySpecFromHandle(SpecHandle))
        {
            if (AbilitySpec->Ability && !AbilitySpec->IsActive())
            {
                const USoulslikeGameplayAbility* AbilityCDO =
                    Cast<USoulslikeGameplayAbility>(AbilitySpec->Ability);

                if (AbilityCDO &&
                    AbilityCDO->GetActivationPolicy() == ESoulslikeAbilityActivationPolicy::WhileInputActive)
                {
                    AbilitiesToActivate.AddUnique(AbilitySpec->Handle);
                }
            }
        }
    }

    // 本次按下
    for (const FGameplayAbilitySpecHandle& SpecHandle : InputPressedSpecHandles)
    {
        if (FGameplayAbilitySpec* AbilitySpec = FindAbilitySpecFromHandle(SpecHandle))
        {
            if (AbilitySpec->Ability)
            {
                AbilitySpec->InputPressed = true;

                if (AbilitySpec->IsActive())
                {
                    AbilitySpecInputPressed(*AbilitySpec);
                }
                else
                {
                    const USoulslikeGameplayAbility* AbilityCDO =
                        Cast<USoulslikeGameplayAbility>(AbilitySpec->Ability);

                    if (AbilityCDO &&
                        AbilityCDO->GetActivationPolicy() == ESoulslikeAbilityActivationPolicy::OnInputTriggered)
                    {
                        AbilitiesToActivate.AddUnique(AbilitySpec->Handle);
                    }
                }
            }
        }
    }

    for (const FGameplayAbilitySpecHandle& SpecHandle : AbilitiesToActivate)
    {
        TryActivateAbility(SpecHandle);
    }

    // 本次松开
    for (const FGameplayAbilitySpecHandle& SpecHandle : InputReleasedSpecHandles)
    {
        if (FGameplayAbilitySpec* AbilitySpec = FindAbilitySpecFromHandle(SpecHandle))
        {
            if (AbilitySpec->Ability)
            {
                AbilitySpec->InputPressed = false;

                if (AbilitySpec->IsActive())
                {
                    AbilitySpecInputReleased(*AbilitySpec);
                }
            }
        }
    }

    InputPressedSpecHandles.Reset();
    InputReleasedSpecHandles.Reset();
}

void USoulslikeAbilitySystemComponent::ClearAbilityInput()
{
	InputPressedSpecHandles.Reset();
	InputReleasedSpecHandles.Reset();
	InputHeldSpecHandles.Reset();
}

FGameplayAbilitySpecHandle USoulslikeAbilitySystemComponent::GiveAbilityWithInputTag(TSubclassOf<USoulslikeGameplayAbility> AbilityClass,
	const FGameplayTag& InputTag, int32 Level, UObject* SourceObject)
{
	if (!AbilityClass)
	{
		return FGameplayAbilitySpecHandle();
	}
	
	FGameplayAbilitySpec AbilityHandle(AbilityClass,Level,INDEX_NONE,SourceObject);
	
	if (InputTag.IsValid())
	{
		AbilityHandle.GetDynamicSpecSourceTags().AddTag(InputTag);
	}
	
	return GiveAbility(AbilityHandle);
}

