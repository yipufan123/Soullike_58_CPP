// Fill out your copyright notice in the Description page of Project Settings.


#include "Soullike_58_CPP/Public/Core/SoulslikePlayerController.h"

#include "ASC/SoulslikeAbilitySystemComponent.h"
#include "Core/SoulslikePlayerState.h"

ASoulslikePlayerController::ASoulslikePlayerController()
{
	
}

void ASoulslikePlayerController::BeginPlay()
{
	Super::BeginPlay();
}

void ASoulslikePlayerController::PostProcessInput(const float DeltaTime, const bool bGamePaused)
{
	if (ASoulslikePlayerState* PS = GetPlayerState<ASoulslikePlayerState>())
	{
		if (USoulslikeAbilitySystemComponent* ASC = Cast<USoulslikeAbilitySystemComponent>(PS->GetAbilitySystemComponent()))
		{
			ASC->ProcessAbilityInput(DeltaTime,bGamePaused);
		}
	}
	Super::PostProcessInput(DeltaTime, bGamePaused);
}
