// Fill out your copyright notice in the Description page of Project Settings.


#include "ASC/Abilities/SoulslikeTestAbility.h"

#include "EngineUtils.h"
#include "ASC/SoulslikeAbilitySystemComponent.h"
#include "ASC/Effects/SoulslikeDamageEffect.h"
#include "Character/SoulslikeEnemy.h"
#include "GameplayTags/SoulslikeGameplayTags.h"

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
	
	
	AActor* Avatar = GetAvatarActorFromActorInfo();
	UWorld* World = Avatar ? Avatar->GetWorld() : nullptr;;
	if (World)
	{
		ASoulslikeEnemy* TargetEnemy = nullptr;
		float BestDistSq = TNumericLimits<float>::Max();
		
		//从世界中找到最近的Enemy类
		for (TActorIterator<ASoulslikeEnemy> It(World); It; ++It)
		{
			ASoulslikeEnemy* Enemy = *It;
			if (!Enemy)
			{
				continue;
			}

			const float DistSq = FVector::DistSquared(
				Avatar->GetActorLocation(),
				Enemy->GetActorLocation());

			if (DistSq < BestDistSq)
			{
				BestDistSq = DistSq;
				TargetEnemy = Enemy;
			}
		}
		
		//如果敌人存在
		if (TargetEnemy)
		{
			USoulslikeAbilitySystemComponent* SourceASC = Cast<USoulslikeAbilitySystemComponent>(GetAbilitySystemComponentFromActorInfo());	
			UAbilitySystemComponent* TargetASC = TargetEnemy->GetAbilitySystemComponent();
			
			if (SourceASC && TargetASC)
			{
				FGameplayEffectContextHandle ContextHandle= SourceASC->MakeEffectContext();
				ContextHandle.AddSourceObject(Avatar);
				
				FGameplayEffectSpecHandle SpecHandle = SourceASC->MakeOutgoingSpec(USoulslikeDamageEffect::StaticClass(), 1.f,ContextHandle);
				if (SpecHandle.IsValid())
				{
					SourceASC->ApplyGameplayEffectSpecToTarget(*SpecHandle.Data.Get(),TargetASC);
				}
	
			}
		}
	}
	
	
	UE_LOG(LogTemp, Warning, TEXT("TestAbility is activated by caller %s"),*GetNameSafe(GetAvatarActorFromActorInfo()));
	EndAbility(Handle, ActorInfo,ActivationInfo,false,false);
}
