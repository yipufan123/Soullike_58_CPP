// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "AbilitySystemComponent.h"
#include "SoulslikeCombatAttributeSet.generated.h"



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
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikeCombatAttributeSet, AttackPower)
	
	//防御力
	UPROPERTY(BlueprintReadOnly,Category="Attributes")
	FGameplayAttributeData Defense;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikeCombatAttributeSet, Defense)
};
