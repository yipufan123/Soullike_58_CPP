// Fill out your copyright notice in the Description page of Project Settings.


#include "Character/SoulslikeCharacterBase.h"

#include "Combat/SoulslikeWeaponTraceComponent.h"
#include "Core/SoulslikePlayerState.h"


ASoulslikeCharacterBase::ASoulslikeCharacterBase()
{
	PrimaryActorTick.bCanEverTick = true;
	
	WeaponTraceComponent = CreateDefaultSubobject<USoulslikeWeaponTraceComponent>("WeaponTraceComponent");
}

UAbilitySystemComponent* ASoulslikeCharacterBase::GetAbilitySystemComponent() const
{

	if (APlayerState* PS = GetPlayerState())
	{
		if (const IAbilitySystemInterface* Interface = Cast<IAbilitySystemInterface>(PS))
		{
			return Interface->GetAbilitySystemComponent();
		}
	}
	
	return nullptr;
}


