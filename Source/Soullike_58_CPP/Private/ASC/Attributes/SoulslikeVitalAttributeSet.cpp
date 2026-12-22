// Fill out your copyright notice in the Description page of Project Settings.


#include "Soullike_58_CPP/Public/ASC/Attributes/SoulslikeVitalAttributeSet.h"


USoulslikeVitalAttributeSet::USoulslikeVitalAttributeSet()
{
	InitHealth(100.f);
	InitMaxHealth(100.f);
	InitPoise(50.f);
	InitMaxPoise(50.f);
	InitStamina(100.f);
	InitMaxStamina(100.f);
}

void USoulslikeVitalAttributeSet::PreAttributeBaseChange(const FGameplayAttribute& Attribute, float& NewValue) const
{
	Super::PreAttributeBaseChange(Attribute, NewValue);
	
	
	//如果是生命值
	if (Attribute == GetMaxHealthAttribute())
	{
		NewValue = FMath::Max(0.f, NewValue);
	}
	else if (Attribute == GetHealthAttribute())
	{
		NewValue = FMath::Clamp(NewValue, 0.f, GetMaxHealth());
	}
	else if (Attribute == GetMaxStaminaAttribute())
	{
		NewValue = FMath::Max(0.f, NewValue);
	}
	else if (Attribute == GetStaminaAttribute())
	{
		NewValue = FMath::Clamp(NewValue, 0.f, GetMaxStamina());
	}
	else if (Attribute == GetMaxPoiseAttribute())
	{
		NewValue = FMath::Max(0.f, NewValue);
	}
	else if (Attribute == GetPoiseAttribute())
	{
		NewValue = FMath::Clamp(NewValue, 0.f, GetMaxPoise());
	}
}
