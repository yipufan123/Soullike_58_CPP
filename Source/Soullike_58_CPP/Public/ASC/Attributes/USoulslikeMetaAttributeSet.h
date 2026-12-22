// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "AbilitySystemComponent.h"
#include "USoulslikeMetaAttributeSet.generated.h"


#define ATTRIBUTE_ACCESSORS(ClassName,PropertyName) \
	GAMEPLAYATTRIBUTE_VALUE_GETTER(PropertyName) \
	GAMEPLAYATTRIBUTE_VALUE_SETTER(PropertyName) \
	GAMEPLAYATTRIBUTE_VALUE_INITTER(PropertyName) \
	GAMEPLAYATTRIBUTE_PROPERTY_GETTER(ClassName,PropertyName)
/**
 * 
 */
UCLASS()
class SOULLIKE_58_CPP_API UUSoulslikeMetaAttributeSet : public UAttributeSet
{
	GENERATED_BODY()
	UUSoulslikeMetaAttributeSet();
public:
	
	//本次受到的伤害值
	UPROPERTY(BlueprintReadOnly,Category = "Attributes")
	FGameplayAttributeData InComingDamage;
	ATTRIBUTE_ACCESSORS(UUSoulslikeMetaAttributeSet,InComingDamage)
	
	//本次受到的削韧值
	UPROPERTY(BlueprintReadOnly,Category = "Attributes")
	FGameplayAttributeData InComingPoiseDamage;
	ATTRIBUTE_ACCESSORS(UUSoulslikeMetaAttributeSet,InComingPoiseDamage)
	
	//本次治疗回复量
	UPROPERTY(BlueprintReadOnly,Category = "Attributes")
	FGameplayAttributeData Healing;
	ATTRIBUTE_ACCESSORS(UUSoulslikeMetaAttributeSet,Healing)
	
};
