// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "AbilitySystemComponent.h"
#include "SoulslikeVitalAttributeSet.generated.h"


#define ATTRIBUTE_ACCESSORS(ClassName, PropertyName) \
 	GAMEPLAYATTRIBUTE_PROPERTY_GETTER(ClassName, PropertyName) \
 	GAMEPLAYATTRIBUTE_VALUE_GETTER(PropertyName) \
 	GAMEPLAYATTRIBUTE_VALUE_SETTER(PropertyName) \
 	GAMEPLAYATTRIBUTE_VALUE_INITTER(PropertyName)

/**
 * 
 */
UCLASS()
class SOULLIKE_58_CPP_API USoulslikeVitalAttributeSet : public UAttributeSet
{
	GENERATED_BODY()
	USoulslikeVitalAttributeSet();
protected:
	//生命值
	UPROPERTY(BlueprintReadOnly,Category="Health")
	FGameplayAttributeData Health;
	ATTRIBUTE_ACCESSORS(USoulslikeVitalAttributeSet, Health)
	
	UPROPERTY(BlueprintReadOnly,Category="MaxHealth")
	FGameplayAttributeData MaxHealth;
	ATTRIBUTE_ACCESSORS(USoulslikeVitalAttributeSet, MaxHealth)
	
	//体力值
	UPROPERTY(BlueprintReadOnly,Category="Stamina")
	FGameplayAttributeData Stamina;
	ATTRIBUTE_ACCESSORS(USoulslikeVitalAttributeSet, Stamina)
	
	UPROPERTY(BlueprintReadOnly,Category="MaxStamina")
	FGameplayAttributeData MaxStamina;
	ATTRIBUTE_ACCESSORS(USoulslikeVitalAttributeSet, MaxStamina)
	
	//韧性
	UPROPERTY(BlueprintReadOnly,Category = "Poise")
	FGameplayAttributeData Poise;
	ATTRIBUTE_ACCESSORS(USoulslikeVitalAttributeSet, Poise)
	
	UPROPERTY(BlueprintReadOnly,Category="MaxPoise")
	FGameplayAttributeData MaxPoise;
	ATTRIBUTE_ACCESSORS(USoulslikeVitalAttributeSet, MaxPoise)

	virtual void PreAttributeBaseChange(const FGameplayAttribute& Attribute, float& NewValue) const override;
};
