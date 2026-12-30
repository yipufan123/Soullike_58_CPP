// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "SoulslikeGameplayAbility.h"
#include "GA_MontageAction.generated.h"


class UAnimMontage;
/**
 * 
 */
UCLASS()
class SOULLIKE_58_CPP_API UGA_MontageAction : public USoulslikeGameplayAbility
{
	GENERATED_BODY()
public:
	UGA_MontageAction();
	virtual void ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo, 
		const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData) override;
	
	virtual void EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo, 
		const FGameplayAbilityActivationInfo ActivationInfo, bool bReplicateEndAbility, bool bWasCancelled) override;

	void SetStaminaLockApplied(bool bLock);
protected:
	UFUNCTION()
	void OnMontageCompleted();
	
	UFUNCTION()
	void OnMontageCancelled();
	
	UFUNCTION()
	void OnMontageInterrupted();
	
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Soulslike|Animation")
	TObjectPtr<UAnimMontage> Montage;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Soulslike|Animation")
	float PlayRate = 1.f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Soulslike|Animation")
	FName StartSection = NAME_None;
	
	bool bStaminaLockApplied = false;
};
