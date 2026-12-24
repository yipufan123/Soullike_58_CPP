// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "Abilities/GameplayAbility.h"
#include "SoulslikeGameplayAbility.generated.h"


UENUM(BlueprintType)
enum class ESoulslikeAbilityActivationPolicy:uint8 
{
	OnInputTriggered UMETA(DisplayName="On Input Triggered"),
	WhileInputActive UMETA(DisplayName="While Input Active")
};



/**
 * 
 */
UCLASS(Abstract)
class SOULLIKE_58_CPP_API USoulslikeGameplayAbility : public UGameplayAbility
{
	GENERATED_BODY()
public:
	USoulslikeGameplayAbility();
	
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly,Category = "Soulslike|Ability")
	ESoulslikeAbilityActivationPolicy ActivationPolicy = ESoulslikeAbilityActivationPolicy::OnInputTriggered;
	
	ESoulslikeAbilityActivationPolicy GetActivationPolicy() const { return ActivationPolicy; }
};
