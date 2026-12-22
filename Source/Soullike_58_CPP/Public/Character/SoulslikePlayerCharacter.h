// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "SoulslikeCharacterBase.h"
#include "SoulslikePlayerCharacter.generated.h"

class UCameraComponent;
class USpringArmComponent;

UCLASS()
class SOULLIKE_58_CPP_API ASoulslikePlayerCharacter : public ASoulslikeCharacterBase
{
	GENERATED_BODY()

public:
	ASoulslikePlayerCharacter();

protected:
	void InitAbilitySystem();
	virtual void BeginPlay() override;
	virtual void PossessedBy(AController* NewController) override;
public:
	
	virtual void Tick(float DeltaTime) override;
	virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;
	
	UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category= "Camera")
	TObjectPtr<USpringArmComponent> CameraBoom;
	
	UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category= "Camera")
	TObjectPtr<UCameraComponent> FollowCamera;
};
