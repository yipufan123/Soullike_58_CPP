// Fill out your copyright notice in the Description page of Project Settings.


#include "ASC/Abilities/SoulslikeTestAbility.h"


#include "ASC/SoulslikeAbilitySystemComponent.h"
#include "ASC/Effects/SoulslikeDamageEffect.h"
#include "Character/SoulslikeEnemy.h"
#include "Combat/SoulslikeWeaponTraceComponent.h"

USoulslikeTestAbility::USoulslikeTestAbility()
{
	ActivationPolicy = ESoulslikeAbilityActivationPolicy::OnInputTriggered;
}

void USoulslikeTestAbility::ActivateAbility(const FGameplayAbilitySpecHandle Handle,
                                            const FGameplayAbilityActorInfo* ActorInfo, const FGameplayAbilityActivationInfo ActivationInfo,
                                            const FGameplayEventData* TriggerEventData)
{
	Super::ActivateAbility(Handle, ActorInfo, ActivationInfo, TriggerEventData);
	
	if (!CommitAbility(Handle, ActorInfo, ActivationInfo))
	{
		EndAbility(Handle, ActorInfo,ActivationInfo,false,true);
		return;
	}
	
	
	if (UAbilitySystemComponent* ASC = GetAbilitySystemComponentFromActorInfo())
	{
		FGameplayEffectContextHandle ContextHandle = ASC->MakeEffectContext();
		ContextHandle.AddSourceObject(GetAvatarActorFromActorInfo());
		
		FGameplayEffectSpecHandle SpecHandle = ASC->MakeOutgoingSpec(USoulslikeDamageEffect::StaticClass(),1.f ,ContextHandle);
		if (SpecHandle.IsValid())
		{
			ASC->ApplyGameplayEffectSpecToSelf(*SpecHandle.Data.Get());
		}
	}
	
	UE_LOG(LogTemp, Warning, TEXT("TestAbility is activated by caller %s"),*GetNameSafe(GetAvatarActorFromActorInfo()));
	EndAbility(Handle, ActorInfo,ActivationInfo,false,false);
}
