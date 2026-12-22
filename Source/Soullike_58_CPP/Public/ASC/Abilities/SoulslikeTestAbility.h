// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "SoulslikeGameplayAbility.h"
#include "SoulslikeTestAbility.generated.h"

/**
 * 
 */
UCLASS()
class SOULLIKE_58_CPP_API USoulslikeTestAbility : public USoulslikeGameplayAbility
{
	GENERATED_BODY()
	
	USoulslikeTestAbility();
public:
	
	virtual void ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo, 
		const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData) override;
};
