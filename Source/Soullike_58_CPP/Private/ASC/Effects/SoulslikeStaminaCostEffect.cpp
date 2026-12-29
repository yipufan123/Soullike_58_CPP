// Fill out your copyright notice in the Description page of Project Settings.


#include "ASC/Effects/SoulslikeStaminaCostEffect.h"

#include "ASC/Attributes/SoulslikeVitalAttributeSet.h"

USoulslikeStaminaCostEffect::USoulslikeStaminaCostEffect()
{
	DurationPolicy = EGameplayEffectDurationType::Instant;
	
	FGameplayModifierInfo& Modifier = Modifiers.AddDefaulted_GetRef();
	Modifier.Attribute = USoulslikeVitalAttributeSet::GetStaminaAttribute();
	Modifier.ModifierOp = EGameplayModOp::Additive;
	Modifier.ModifierMagnitude =
	 FGameplayEffectModifierMagnitude(FScalableFloat(-10.f));
}
