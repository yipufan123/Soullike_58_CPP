// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "AbilitySystemComponent.h"
#include "SoulslikeCombatAttributeSet.generated.h"



#define ATTRIBUTE_ACCESSORS(ClassName, PropertyName) \
		GAMEPLAYATTRIBUTE_PROPERTY_GETTER(ClassName, PropertyName) \
		GAMEPLAYATTRIBUTE_VALUE_GETTER(PropertyName) \
		GAMEPLAYATTRIBUTE_VALUE_SETTER(PropertyName) \
		GAMEPLAYATTRIBUTE_VALUE_INITTER(PropertyName)

/**
 * 
 */
UCLASS()
class SOULLIKE_58_CPP_API USoulslikeCombatAttributeSet : public UAttributeSet
{
	GENERATED_BODY()
	USoulslikeCombatAttributeSet();
public:
	
	//攻击力
	UPROPERTY(BlueprintReadOnly,Category="Attributes")
	FGameplayAttributeData AttackPower;
	ATTRIBUTE_ACCESSORS(USoulslikeCombatAttributeSet, AttackPower)
	
	//防御力
	UPROPERTY(BlueprintReadOnly,Category="Attributes")
	FGameplayAttributeData Defense;
	ATTRIBUTE_ACCESSORS(USoulslikeCombatAttributeSet, Defense)
};
