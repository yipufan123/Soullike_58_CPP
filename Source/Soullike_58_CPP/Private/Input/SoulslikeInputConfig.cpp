// Fill out your copyright notice in the Description page of Project Settings.
#include "Input/SoulslikeInputConfig.h"
#include "InputAction.h"



const UInputAction* USoulslikeInputConfig::FindNativeInputActionForTag(const FGameplayTag& InputTag,
	bool bLogNotFound) const
{

	for (const FSoulslikeInputAction& InputAction : NativeInputActions)
	{
		if (InputAction.InputAction && InputAction.InputTag.MatchesTagExact(InputTag))
		{
			return InputAction.InputAction;
		}
	}
	
	if (bLogNotFound)
	{
		UE_LOG(LogTemp, Error, TEXT("Can't find NativeInputAction for InputTag [%s] on InputConfig [%s]."),*InputTag.ToString(), *GetNameSafe(this));
	}
	return nullptr;
}

const UInputAction* USoulslikeInputConfig::FindAbilityInputActionForTag(const FGameplayTag& InputTag,
	bool bLogNotFound) const
{
	for (const FSoulslikeInputAction& InputAction : AbilityInputActions)
	{
		if (InputAction.InputAction && InputAction.InputTag.MatchesTagExact(InputTag))
		{
			return InputAction.InputAction;
		}
	}
	
	if (bLogNotFound)
	{
		UE_LOG(LogTemp, Error, TEXT("Can't find NativeInputAction for InputTag [%s] on InputConfig [%s]."),*InputTag.ToString(), *GetNameSafe(this));
	}
	return nullptr;
}
