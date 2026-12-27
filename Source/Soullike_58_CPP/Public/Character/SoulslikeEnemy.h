// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "SoulslikeCharacterBase.h"
#include "SoulslikeEnemy.generated.h"

class USoulslikeAbilitySystemComponent;
class USoulslikeVitalAttributeSet;
class USoulslikePrimaryAttributeSet;
class USoulslikeCombatAttributeSet;
class USoulslikeMetaAttributeSet;
class UStaticMeshComponent;
UCLASS()
class SOULLIKE_58_CPP_API ASoulslikeEnemy : public ASoulslikeCharacterBase
{
	GENERATED_BODY()

public:
	// Sets default values for this character's properties
	ASoulslikeEnemy();
	
	
	virtual void PostInitializeComponents() override;
	virtual void BeginPlay() override;
	
	
	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const  override;
	
	
	void  InitializeAbilitySystem();
	
protected:
	UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Visual")
	TObjectPtr<UStaticMeshComponent> PlaceholderMesh;
	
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
	
	
	bool bAbilitySystemInitialized=false;
};
