// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "AbilitySystemComponent.h"
#include "SoulslikeAbilitySystemComponent.generated.h"


UCLASS(ClassGroup=(Custom), meta=(BlueprintSpawnableComponent))
class SOULLIKE_58_CPP_API USoulslikeAbilitySystemComponent : public UAbilitySystemComponent
{
	GENERATED_BODY()

public:
	USoulslikeAbilitySystemComponent();
	
	bool TryActivateAbilityByInputTag(const FGameplayTag& InputTag);
	
	UFUNCTION(BlueprintCallable,Category = "Soulslike|AbilitySystem")
	void AbilityInputTagPressed(const FGameplayTag& InputTag);
};
