// Fill out your copyright notice in the Description page of Project Settings.


#include "ASC/Effects/SoulslikeStaminaRegenEffect.h"
#include "ASC/Attributes/SoulslikeVitalAttributeSet.h"
#include "GameplayTags/SoulslikeGameplayTags.h"

USoulslikeStaminaRegenEffect::USoulslikeStaminaRegenEffect()
{
	DurationPolicy = EGameplayEffectDurationType::Infinite;
	Period = FScalableFloat(1.f);
	bExecutePeriodicEffectOnApplication =  true;
	
	FGameplayModifierInfo& ModifierInfo = Modifiers.AddDefaulted_GetRef();
	
	ModifierInfo.Attribute = USoulslikeVitalAttributeSet::GetStaminaAttribute();
	ModifierInfo.ModifierOp = EGameplayModOp::AddBase;
	ModifierInfo.ModifierMagnitude = FGameplayEffectModifierMagnitude(FScalableFloat(5.0f));
	ModifierInfo.TargetTags.IgnoreTags.AddTag(SoulslikeGameplayTags::State_Stamina_Lock.GetTag());
}
