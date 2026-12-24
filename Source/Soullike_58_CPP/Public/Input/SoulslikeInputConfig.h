// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameplayTagContainer.h"
#include "Engine/DataAsset.h"
#include "SoulslikeInputConfig.generated.h"


class UInputAction;

USTRUCT(BlueprintType)
struct FSoulslikeInputAction
{
	GENERATED_BODY()
	
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly,Category="Input")
	TObjectPtr<UInputAction> InputAction = nullptr;
	
	
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly,Category="Input",meta=(Categories = "InputTag"))
	FGameplayTag InputTag;
};

/**
 * 
 */
UCLASS()
class SOULLIKE_58_CPP_API USoulslikeInputConfig : public UDataAsset
{
	GENERATED_BODY()
public:
	
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly,Category="Input",meta = (TitleProperty = "NativeInputActions"))
	TArray<FSoulslikeInputAction> NativeInputActions;
	
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly,Category="Input",meta = (TitleProperty = "AbilityInputActions"))
	TArray<FSoulslikeInputAction> AbilityInputActions;
	
	const UInputAction* FindNativeInputActionForTag(const FGameplayTag& InputTag,bool bLogNotFound = true) const;
	const UInputAction* FindAbilityInputActionForTag(const FGameplayTag& InputTag,bool bLogNotFound = true) const;
	
};
