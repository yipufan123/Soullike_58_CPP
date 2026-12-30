// Fill out your copyright notice in the Description page of Project Settings.


#include "ASC/Abilities/GA_MontageAction.h"

#include "Abilities/Tasks/AbilityTask_PlayMontageAndWait.h"
#include "ASC/SoulslikeAbilitySystemComponent.h"
#include "ASC/Attributes/SoulslikeVitalAttributeSet.h"
#include "GameplayTags/SoulslikeGameplayTags.h"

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
	

	SetStaminaLockApplied(true);
	
		
	if (USoulslikeAbilitySystemComponent* ASC =Cast<USoulslikeAbilitySystemComponent>(GetAbilitySystemComponentFromActorInfo()))
	{
		if (const USoulslikeVitalAttributeSet* Vital =
			ASC->GetSet<USoulslikeVitalAttributeSet>())
		{
			UE_LOG(LogTemp, Log,
				TEXT("[Soulslike] Montage action committed, Stamina=%.1f/%.1f"),
				Vital->GetStamina(), Vital->GetMaxStamina());
		}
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

void UGA_MontageAction::EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo, bool bReplicateEndAbility, bool bWasCancelled)
{
	SetStaminaLockApplied(false);
	Super::EndAbility(Handle, ActorInfo, ActivationInfo, bReplicateEndAbility, bWasCancelled);
}

void UGA_MontageAction::SetStaminaLockApplied(bool bLock)
{
	UAbilitySystemComponent* ASC = GetAbilitySystemComponentFromActorInfo();
	if (!ASC)
	{
		return;
	}
	
	if (bLock && !bStaminaLockApplied)
	{
		ASC->AddLooseGameplayTag(SoulslikeGameplayTags::State_Stamina_Lock.GetTag());
		bStaminaLockApplied = true;
	}else if (!bLock && bStaminaLockApplied)
	{
		ASC->RemoveLooseGameplayTag(SoulslikeGameplayTags::State_Stamina_Lock.GetTag());
		bStaminaLockApplied = false;
	}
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
