// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "AbilitySystemComponent.h"
#include "SoulslikeMetaAttributeSet.generated.h"


/**
 * 
 */
UCLASS()
class SOULLIKE_58_CPP_API USoulslikeMetaAttributeSet : public UAttributeSet
{
	GENERATED_BODY()
	USoulslikeMetaAttributeSet();
public:
	
	//本次受到的伤害值
	UPROPERTY(BlueprintReadOnly,Category = "Attributes")
	FGameplayAttributeData InComingDamage;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikeMetaAttributeSet,InComingDamage)
	
	//本次受到的削韧值
	UPROPERTY(BlueprintReadOnly,Category = "Attributes")
	FGameplayAttributeData InComingPoiseDamage;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikeMetaAttributeSet,InComingPoiseDamage)
	
	//本次治疗回复量
	UPROPERTY(BlueprintReadOnly,Category = "Attributes")
	FGameplayAttributeData Healing;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikeMetaAttributeSet,Healing)
	
	
	virtual void PostGameplayEffectExecute(const struct FGameplayEffectModCallbackData& Data) override;
};
