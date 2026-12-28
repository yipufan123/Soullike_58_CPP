// Fill out your copyright notice in the Description page of Project Settings.


#include "AnimNotifies/ANS_WeaponTrace.h"

#include "Character/SoulslikeCharacterBase.h"
#include "Combat/SoulslikeWeaponTraceComponent.h"

void UANS_WeaponTrace::NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration,
                                   const FAnimNotifyEventReference& EventReference)
{
	Super::NotifyBegin(MeshComp, Animation, TotalDuration, EventReference);
	if (!MeshComp)
	{
		return;
	}
	if (ASoulslikeCharacterBase* Character =
	 Cast<ASoulslikeCharacterBase>(MeshComp->GetOwner()))
	{
		if (USoulslikeWeaponTraceComponent* WeaponTrace =
			Character->GetWeaponTraceComponent())
		{
			WeaponTrace->StartTracing();
		}
	}
}

void UANS_WeaponTrace::NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation,
	const FAnimNotifyEventReference& EventReference)
{
	Super::NotifyEnd(MeshComp, Animation, EventReference);
	
	if (!MeshComp)
	{
		return;
	}
	
	if (ASoulslikeCharacterBase* Character =
	 Cast<ASoulslikeCharacterBase>(MeshComp->GetOwner()))
	{
		if (USoulslikeWeaponTraceComponent* WeaponTrace =
			Character->GetWeaponTraceComponent())
		{
			WeaponTrace->StopTracing();
		}
	}
}

FString UANS_WeaponTrace::GetNotifyName_Implementation() const
{
	return TEXT("WeaponTrace");
}
