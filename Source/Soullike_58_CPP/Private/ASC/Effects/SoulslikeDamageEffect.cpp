// Fill out your copyright notice in the Description page of Project Settings.


#include "ASC/Effects/SoulslikeDamageEffect.h"

#include "ASC/Execution/SoulslikeDamageExecution.h"

USoulslikeDamageEffect::USoulslikeDamageEffect()
{
	DurationPolicy = EGameplayEffectDurationType::Instant;
	
	FGameplayEffectExecutionDefinition& Execution = Executions.AddDefaulted_GetRef();
	Execution.CalculationClass = USoulslikeDamageExecution::StaticClass();
}
