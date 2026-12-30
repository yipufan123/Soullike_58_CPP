// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerState.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemInterface.h"
#include "GameplayTagContainer.h"
#include "ASC/SoulslikeAbilitySystemComponent.h"
#include "SoulslikePlayerState.generated.h"


class USoulslikeMetaAttributeSet;
class USoulslikeVitalAttributeSet;
class USoulslikeCombatAttributeSet;
class USoulslikePrimaryAttributeSet;
/**
 * 
 */
UCLASS()
class SOULLIKE_58_CPP_API ASoulslikePlayerState : public APlayerState,public IAbilitySystemInterface
{
	GENERATED_BODY()
	
	ASoulslikePlayerState();
public:
	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override {return AbilitySystemComponent;};
	
	virtual void PostInitializeComponents() override;
	
	
	void InitializeAbilityForPawn(APawn* Pawn);
	
	void GrantAbilityByPath(const TCHAR* BlueprintPath,const FGameplayTag& InputTag);
protected:
	//begin ASC组件
	UPROPERTY(VisibleAnywhere,Category = "Soulslike")
	TObjectPtr<USoulslikeAbilitySystemComponent> AbilitySystemComponent;
	//end ASC组件
	
	//VitalAttributeSet
	UPROPERTY(VisibleAnywhere,Category = "Soulslike")
	TObjectPtr<USoulslikeVitalAttributeSet> VitalAttributes;
	
	//PrimaryAttributes
	UPROPERTY(VisibleAnywhere,Category = "Soulslike")
	TObjectPtr<USoulslikePrimaryAttributeSet> PrimaryAttributes;
	
	//CombatAttributes
	UPROPERTY(VisibleAnywhere,Category = "Soulslike")
	TObjectPtr<USoulslikeCombatAttributeSet> CombatAttributes;
	
	//MetaAttributes
	UPROPERTY(VisibleAnywhere,Category = "Soulslike")
	TObjectPtr<USoulslikeMetaAttributeSet> MetaAttributes;
	
	//Ability有没有被初始化
	bool bInitialAbilityGranted = false;
	
	
};
