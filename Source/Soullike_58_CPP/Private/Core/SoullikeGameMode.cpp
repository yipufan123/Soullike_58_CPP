// Fill out your copyright notice in the Description page of Project Settings.


#include "Soullike_58_CPP/Public/Core/SoullikeGameMode.h"

#include "Soullike_58_CPP/Public/Core/SoullikePlayerController.h"
#include "Soullike_58_CPP/Public/Core/SoullikePlayerState.h"

ASoullikeGameMode::ASoullikeGameMode()
{
	//设置playerStateClass
	PlayerStateClass = ASoullikePlayerState::StaticClass();
	//设置playerControllerClass类型
	PlayerControllerClass = ASoullikePlayerController::StaticClass();
}

void ASoullikeGameMode::StartPlay()
{
	Super::StartPlay();
}
