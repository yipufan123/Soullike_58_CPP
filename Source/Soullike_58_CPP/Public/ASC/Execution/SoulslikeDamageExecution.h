// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameplayEffectExecutionCalculation.h"
#include "SoulslikeDamageExecution.generated.h"

/**
 * 
 */
UCLASS()
class SOULLIKE_58_CPP_API USoulslikeDamageExecution : public UGameplayEffectExecutionCalculation
{
	GENERATED_BODY()
public:
	USoulslikeDamageExecution();
public:
	virtual void Execute_Implementation(const FGameplayEffectCustomExecutionParameters& ExecutionParams, FGameplayEffectCustomExecutionOutput& OutExecutionOutput) const override;
};
