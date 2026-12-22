// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AbilitySystemInterface.h"
#include "SoulslikeCharacterBase.generated.h"

UCLASS()
class SOULLIKE_58_CPP_API ASoulslikeCharacterBase : public ACharacter,public IAbilitySystemInterface
{
	GENERATED_BODY()

public:
	ASoulslikeCharacterBase();
	
	
	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const  override;
};
