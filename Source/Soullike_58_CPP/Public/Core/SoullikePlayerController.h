// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "SoullikePlayerController.generated.h"

/**
 * 
 */
UCLASS()
class SOULLIKE_58_CPP_API ASoullikePlayerController : public APlayerController
{
	GENERATED_BODY()
	
	ASoullikePlayerController();
protected:
	virtual void BeginPlay() override;
};
