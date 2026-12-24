// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "SoulslikePlayerController.generated.h"

/**
 * 
 */
UCLASS()
class SOULLIKE_58_CPP_API ASoulslikePlayerController : public APlayerController
{
	GENERATED_BODY()
	
	ASoulslikePlayerController();
protected:
	virtual void BeginPlay() override;
	
	virtual void PostProcessInput(const float DeltaTime, const bool bGamePaused) override;
};
