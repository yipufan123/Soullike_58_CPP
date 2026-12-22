// Fill out your copyright notice in the Description page of Project Settings.


#include "Soullike_58_CPP/Public/Core/SoulslikeGameMode.h"

#include "Character/SoulslikePlayerCharacter.h"
#include "Soullike_58_CPP/Public/Core/SoulslikePlayerController.h"
#include "Soullike_58_CPP/Public/Core/SoulslikePlayerState.h"

ASoulslikeGameMode::ASoulslikeGameMode()
{
	//设置playerStateClass
	PlayerStateClass = ASoulslikePlayerState::StaticClass();
	//设置playerControllerClass类型
	PlayerControllerClass = ASoulslikePlayerController::StaticClass();
	//设置DefaultPawn
	DefaultPawnClass = ASoulslikePlayerCharacter::StaticClass();
}

void ASoulslikeGameMode::StartPlay()
{
	Super::StartPlay();
}
