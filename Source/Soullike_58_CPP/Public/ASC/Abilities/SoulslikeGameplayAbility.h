// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "Abilities/GameplayAbility.h"
#include "SoulslikeGameplayAbility.generated.h"

/**
 * 
 */
UCLASS(Abstract)
class SOULLIKE_58_CPP_API USoulslikeGameplayAbility : public UGameplayAbility
{
	GENERATED_BODY()
public:
	USoulslikeGameplayAbility();
	
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly,Category = "Soulslike|Input")
	FGameplayTag InputTag;
	
	
	FGameplayTag GetInputTag() const {return InputTag;}
};
