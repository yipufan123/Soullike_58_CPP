// Fill out your copyright notice in the Description page of Project Settings.


#include "Soullike_58_CPP/Public/Core/SoulslikePlayerState.h"

#include "ASC/SoulslikeAbilitySystemComponent.h"
#include "ASC/Abilities/SoulslikeTestAbility.h"
#include "ASC/Attributes/SoulslikeCombatAttributeSet.h"
#include "ASC/Attributes/SoulslikePrimaryAttributeSet.h"
#include "ASC/Attributes/SoulslikeVitalAttributeSet.h"
#include "ASC/Attributes/SoulslikeMetaAttributeSet.h"
#include "GameplayTags/SoulslikeGameplayTags.h"

ASoulslikePlayerState::ASoulslikePlayerState()
{
	AbilitySystemComponent = CreateDefaultSubobject<USoulslikeAbilitySystemComponent>(TEXT("AbilitySystemComponent"));
	
	VitalAttributes = CreateDefaultSubobject<USoulslikeVitalAttributeSet>(TEXT("VitalAttributes"));
	PrimaryAttributes = CreateDefaultSubobject<USoulslikePrimaryAttributeSet>(TEXT("PrimaryAttributes"));
	CombatAttributes = CreateDefaultSubobject<USoulslikeCombatAttributeSet>(TEXT("CombatAttributes"));
	MetaAttributes = CreateDefaultSubobject<USoulslikeMetaAttributeSet>(TEXT("MetaAttributes"));	
}


//为某个pawn初始化Ability
void ASoulslikePlayerState::InitializeAbilityForPawn(APawn* Pawn)
{
	if (!AbilitySystemComponent || !Pawn)
	{
		return;
	}
	AbilitySystemComponent->InitAbilityActorInfo(this,Pawn);
	if (bInitialAbilityGranted)
	{
		return;
	}
	
	bInitialAbilityGranted = true;
	FGameplayAbilitySpec Spec(USoulslikeTestAbility::StaticClass(),1.f,INDEX_NONE);
	Spec.GetDynamicSpecSourceTags().AddTag(SoulslikeGameplayTags::InputTag_Ability_Test.GetTag());
	
	AbilitySystemComponent->GiveAbility(Spec);
	
	UE_LOG(LogTemp, Log, TEXT("[Soulslike] Initial test ability granted: %s"),
	 *GetNameSafe(USoulslikeTestAbility::StaticClass()));
}

void ASoulslikePlayerState::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	
	if (!AbilitySystemComponent)
	{
		return;
	}
	
	if (!AbilitySystemComponent->GetSet<USoulslikeVitalAttributeSet>())
	{
		AbilitySystemComponent->AddAttributeSetSubobject(VitalAttributes.Get());
	}

	if (!AbilitySystemComponent->GetSet<USoulslikePrimaryAttributeSet>())
	{
		AbilitySystemComponent->AddAttributeSetSubobject(PrimaryAttributes.Get());
	}
	
	if (!AbilitySystemComponent->GetSet<USoulslikeCombatAttributeSet>())
	{
		AbilitySystemComponent->AddAttributeSetSubobject(CombatAttributes.Get());
	}
	
	if (!AbilitySystemComponent->GetSet<USoulslikeMetaAttributeSet>())
	{
		AbilitySystemComponent->AddAttributeSetSubobject(MetaAttributes.Get());
	}

	if (const USoulslikeVitalAttributeSet* Vital =
		AbilitySystemComponent->GetSet<USoulslikeVitalAttributeSet>())
	{
		UE_LOG(LogTemp, Log,
			TEXT("[Soulslike] GAS registered on PlayerState: ASC=%s Health=%.1f/%.1f Stamina=%.1f/%.1f Poise=%.1f/%.1f"),
			*GetNameSafe(AbilitySystemComponent),
			Vital->GetHealth(), Vital->GetMaxHealth(),
			Vital->GetStamina(), Vital->GetMaxStamina(),
			Vital->GetPoise(), Vital->GetMaxPoise());
	}
	
}
