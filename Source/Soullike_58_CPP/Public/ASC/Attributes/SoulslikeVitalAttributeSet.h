// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "AbilitySystemComponent.h"
#include "SoulslikeVitalAttributeSet.generated.h"


/**
 * 
 */
UCLASS()
class SOULLIKE_58_CPP_API USoulslikeVitalAttributeSet : public UAttributeSet
{
	GENERATED_BODY()
	USoulslikeVitalAttributeSet();
public:
	//生命值
	UPROPERTY(BlueprintReadOnly,Category="Health")
	FGameplayAttributeData Health;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikeVitalAttributeSet, Health)
	
	UPROPERTY(BlueprintReadOnly,Category="MaxHealth")
	FGameplayAttributeData MaxHealth;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikeVitalAttributeSet, MaxHealth)
	
	//体力值
	UPROPERTY(BlueprintReadOnly,Category="Stamina")
	FGameplayAttributeData Stamina;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikeVitalAttributeSet, Stamina)
	
	UPROPERTY(BlueprintReadOnly,Category="MaxStamina")
	FGameplayAttributeData MaxStamina;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikeVitalAttributeSet, MaxStamina)
	
	//韧性
	UPROPERTY(BlueprintReadOnly,Category = "Poise")
	FGameplayAttributeData Poise;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikeVitalAttributeSet, Poise)
	
	UPROPERTY(BlueprintReadOnly,Category="MaxPoise")
	FGameplayAttributeData MaxPoise;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikeVitalAttributeSet, MaxPoise)

	virtual void PreAttributeBaseChange(const FGameplayAttribute& Attribute, float& NewValue) const override;
};
