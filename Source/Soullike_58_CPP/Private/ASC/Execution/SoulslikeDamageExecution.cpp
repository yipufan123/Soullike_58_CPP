// Fill out your copyright notice in the Description page of Project Settings.


#include "ASC/Execution/SoulslikeDamageExecution.h"

#include "ASC/Attributes/SoulslikeCombatAttributeSet.h"
#include "ASC/Attributes/SoulslikeMetaAttributeSet.h"
#include "GameplayTags/SoulslikeGameplayTags.h"

struct FSoulslikeDamageStatics
{
	
	DECLARE_ATTRIBUTE_CAPTUREDEF(AttackPower);
	DECLARE_ATTRIBUTE_CAPTUREDEF(Defense);
	FSoulslikeDamageStatics()
	{
		DEFINE_ATTRIBUTE_CAPTUREDEF(USoulslikeCombatAttributeSet,AttackPower,Source,false);
		DEFINE_ATTRIBUTE_CAPTUREDEF(USoulslikeCombatAttributeSet,Defense,Target,false);
	};
};

static const FSoulslikeDamageStatics& DamageStatics()
{
	static FSoulslikeDamageStatics DStatics;
	return DStatics;
}

USoulslikeDamageExecution::USoulslikeDamageExecution()
{
	RelevantAttributesToCapture.Add(DamageStatics().AttackPowerDef);
	RelevantAttributesToCapture.Add(DamageStatics().DefenseDef);
}

void USoulslikeDamageExecution::Execute_Implementation(const FGameplayEffectCustomExecutionParameters& ExecutionParams,
	FGameplayEffectCustomExecutionOutput& OutExecutionOutput) const
{
	const FGameplayEffectSpec& Spec = ExecutionParams.GetOwningSpec();
	
	FAggregatorEvaluateParameters EvaluateParams;
	EvaluateParams.SourceTags = Spec.CapturedSourceTags.GetAggregatedTags();
	EvaluateParams.TargetTags = Spec.CapturedTargetTags.GetAggregatedTags();
	
	UAbilitySystemComponent* TargetASC = ExecutionParams.GetTargetAbilitySystemComponent();

	if (TargetASC &&
		TargetASC->HasMatchingGameplayTag(SoulslikeGameplayTags::State_Invincible.GetTag()))
	{
		UE_LOG(LogTemp, Log,
			TEXT("[Soulslike] %s is invincible, damage ignored"),
			*GetNameSafe(TargetASC->GetAvatarActor()));
		return;
	}
	float AttackPower = 0.f;
	float DefensePower = 0.f;
	
	ExecutionParams.AttemptCalculateCapturedAttributeMagnitude(DamageStatics().AttackPowerDef,EvaluateParams,AttackPower);
	ExecutionParams.AttemptCalculateCapturedAttributeMagnitude(DamageStatics().DefenseDef,EvaluateParams,DefensePower);
	
	const float Damage = AttackPower / (1.f + DefensePower / 100.f);
	const float PoiseDamage = Damage * 0.5f;
	
	
	OutExecutionOutput.AddOutputModifier(
	FGameplayModifierEvaluatedData(
		USoulslikeMetaAttributeSet::GetInComingDamageAttribute(),
		EGameplayModOp::Additive,
		Damage));

	OutExecutionOutput.AddOutputModifier(
		FGameplayModifierEvaluatedData(
			USoulslikeMetaAttributeSet::GetInComingPoiseDamageAttribute(),
			EGameplayModOp::Additive,
			PoiseDamage));
	
}
