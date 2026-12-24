// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "AbilitySystemComponent.h"
#include "SoulslikePrimaryAttributeSet.generated.h"

/**
 * 
 */


UCLASS()
class SOULLIKE_58_CPP_API USoulslikePrimaryAttributeSet : public UAttributeSet
{
	GENERATED_BODY()
	USoulslikePrimaryAttributeSet();
public:
	
	//体力
	UPROPERTY(BlueprintReadOnly, Category = "Attributes")
	FGameplayAttributeData Vigor;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikePrimaryAttributeSet, Vigor)

	//集中力
	UPROPERTY(BlueprintReadOnly, Category = "Attributes")
	FGameplayAttributeData Mind;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikePrimaryAttributeSet, Mind)

	//耐力
	UPROPERTY(BlueprintReadOnly, Category = "Attributes")
	FGameplayAttributeData Endurance;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikePrimaryAttributeSet, Endurance)

	//力量
	UPROPERTY(BlueprintReadOnly, Category = "Attributes")
	FGameplayAttributeData Strength;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikePrimaryAttributeSet, Strength)

	//敏捷
	UPROPERTY(BlueprintReadOnly, Category = "Attributes")
	FGameplayAttributeData Dexterity;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikePrimaryAttributeSet, Dexterity)

	//智力
	UPROPERTY(BlueprintReadOnly, Category = "Attributes")
	FGameplayAttributeData Intelligence;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikePrimaryAttributeSet, Intelligence)

	//信仰
	UPROPERTY(BlueprintReadOnly, Category = "Attributes")
	FGameplayAttributeData Faith;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikePrimaryAttributeSet, Faith)

	//感应
	UPROPERTY(BlueprintReadOnly, Category = "Attributes")
	FGameplayAttributeData Arcane;
	ATTRIBUTE_ACCESSORS_BASIC(USoulslikePrimaryAttributeSet, Arcane)
};
