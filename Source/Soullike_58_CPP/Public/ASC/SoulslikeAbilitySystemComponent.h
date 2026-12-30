// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "AbilitySystemComponent.h"
#include "SoulslikeAbilitySystemComponent.generated.h"


class USoulslikeGameplayAbility;

UCLASS(ClassGroup=(Custom), meta=(BlueprintSpawnableComponent))
class SOULLIKE_58_CPP_API USoulslikeAbilitySystemComponent : public UAbilitySystemComponent
{
	GENERATED_BODY()

public:
	USoulslikeAbilitySystemComponent();
	
	
	UFUNCTION(BlueprintCallable,Category = "Soulslike|AbilitySystem")
	void AbilityInputTagPressed(const FGameplayTag& InputTag);
	
	void AbilityInputTagReleased(const FGameplayTag& InputTag);
	
	void ProcessAbilityInput(float DeltaTime,bool bGamePaused);
	void ClearAbilityInput();
	
	FGameplayAbilitySpecHandle GiveAbilityWithInputTag(TSubclassOf<USoulslikeGameplayAbility> AbilityClass,const FGameplayTag& InputTag,int32 Level =1,UObject* SourceObject = nullptr);
protected:
	TArray<FGameplayAbilitySpecHandle> InputPressedSpecHandles;
	TArray<FGameplayAbilitySpecHandle> InputReleasedSpecHandles;
	TArray<FGameplayAbilitySpecHandle> InputHeldSpecHandles;
};
