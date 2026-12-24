// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameplayTags.h"
#include "SoulslikeCharacterBase.h"
#include "InputActionValue.h"
#include "SoulslikePlayerCharacter.generated.h"

class UCameraComponent;
class USpringArmComponent;
class USoulslikeInputConfig;
class UInputMappingContext;

UCLASS()
class SOULLIKE_58_CPP_API ASoulslikePlayerCharacter : public ASoulslikeCharacterBase
{
	GENERATED_BODY()

public:
	ASoulslikePlayerCharacter();
	virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;
protected:

	virtual void BeginPlay() override;
	virtual void PossessedBy(AController* NewController) override;
	
	void InitAbilitySystem();
	void AddInputMappingContext();
	
	void Input_Move(const FInputActionValue& Value);
	void Input_LookMouse(const FInputActionValue& Value);
	void Input_AbilityInputTagPressed(FGameplayTag InputTag);
	void Input_AbilityInputTagReleased(FGameplayTag InputTag);
	
	
	UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category= "Camera")
	TObjectPtr<USpringArmComponent> CameraBoom;
	
	UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category= "Camera")
	TObjectPtr<UCameraComponent> FollowCamera;
	
	
	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TObjectPtr<USoulslikeInputConfig> InputConfig;

	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TObjectPtr<UInputMappingContext> GameplayMappingContext;
public:
	
	virtual void Tick(float DeltaTime) override;
	
	void Attack();
private:
	bool bMappingContextAdded = false;
	TArray<uint32> InputBindHandles;
};


