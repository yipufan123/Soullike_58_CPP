// Fill out your copyright notice in the Description page of Project Settings.


#include "ASC/Abilities/GA_MontageAction.h"

#include "Abilities/Tasks/AbilityTask_PlayMontageAndWait.h"

UGA_MontageAction::UGA_MontageAction()
{
	ActivationPolicy = ESoulslikeAbilityActivationPolicy::OnInputTriggered;
}

void UGA_MontageAction::ActivateAbility(const FGameplayAbilitySpecHandle Handle,
                                         const FGameplayAbilityActorInfo* ActorInfo, const FGameplayAbilityActivationInfo ActivationInfo,
                                         const FGameplayEventData* TriggerEventData)
{
	Super::ActivateAbility(Handle, ActorInfo, ActivationInfo, TriggerEventData);
	
	
	if (!CommitAbility(Handle, ActorInfo, ActivationInfo))
	{
		EndAbility(Handle, ActorInfo, ActivationInfo, false, true);
		return;
	}

	if (!Montage)
	{
		UE_LOG(LogTemp, Warning, TEXT("[Soulslike] GA_MontageAction: Montage is null"));
		EndAbility(Handle, ActorInfo, ActivationInfo, false, true);
		return;
	}
	
	UAbilityTask_PlayMontageAndWait* MontageTask = UAbilityTask_PlayMontageAndWait::CreatePlayMontageAndWaitProxy(
																this,
																NAME_None,
																Montage,
																PlayRate,
																StartSection,
																true);
	
	if (!MontageTask)
	{
		EndAbility(Handle, ActorInfo, ActivationInfo, false, true);
		return;
	}
	
	MontageTask->OnCancelled.AddDynamic(this,&UGA_MontageAction::OnMontageCancelled);
	MontageTask->OnCompleted.AddDynamic(this,&UGA_MontageAction::OnMontageCompleted);
	MontageTask->OnInterrupted.AddDynamic(this,&UGA_MontageAction::OnMontageInterrupted);
	UE_LOG(LogTemp, Log, TEXT("[Soulslike] Montage action started: %s"), *GetNameSafe(Montage));
	MontageTask->ReadyForActivation();
}

void UGA_MontageAction::OnMontageCompleted()
{
	EndAbility(
	 GetCurrentAbilitySpecHandle(),
	 GetCurrentActorInfo(),
	 GetCurrentActivationInfo(),
	 false,
	 false);
}

void UGA_MontageAction::OnMontageCancelled()
{
	EndAbility(
	GetCurrentAbilitySpecHandle(),
	GetCurrentActorInfo(),
	GetCurrentActivationInfo(),
	false,
	true);
}

void UGA_MontageAction::OnMontageInterrupted()
{
	EndAbility(
	GetCurrentAbilitySpecHandle(),
	GetCurrentActorInfo(),
	GetCurrentActivationInfo(),
	false,
	true);
}
