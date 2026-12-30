// Fill out your copyright notice in the Description page of Project Settings.


#include "Soullike_58_CPP/Public/Core/SoulslikePlayerState.h"

#include "ASC/SoulslikeAbilitySystemComponent.h"
#include "ASC/Abilities/SoulslikeTestAbility.h"
#include "ASC/Attributes/SoulslikeCombatAttributeSet.h"
#include "ASC/Attributes/SoulslikePrimaryAttributeSet.h"
#include "ASC/Attributes/SoulslikeVitalAttributeSet.h"
#include "ASC/Attributes/SoulslikeMetaAttributeSet.h"
#include "ASC/Effects/SoulslikeStaminaRegenEffect.h"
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
	
	
	//施加回复体力值的GE
	FGameplayEffectContextHandle StaminaRegenContextHandle = AbilitySystemComponent->MakeEffectContext();
	StaminaRegenContextHandle.AddSourceObject(this);
	
	FGameplayEffectSpecHandle RegenSpecHandle = AbilitySystemComponent->MakeOutgoingSpec(USoulslikeStaminaRegenEffect::StaticClass(),1.f,StaminaRegenContextHandle);
	
	if (RegenSpecHandle.IsValid())
	{
		AbilitySystemComponent->ApplyGameplayEffectSpecToSelf(*RegenSpecHandle.Data.Get());
		UE_LOG(LogTemp, Log, TEXT("[Soulslike] Stamina regen effect applied"));
	}
	
	
	bInitialAbilityGranted = true;
	// FGameplayAbilitySpec Spec(USoulslikeTestAbility::StaticClass(),1.f,INDEX_NONE);
	// Spec.GetDynamicSpecSourceTags().AddTag(SoulslikeGameplayTags::InputTag_Ability_Test.GetTag());
	
	GrantAbilityByPath(TEXT("/Game/Blueprints/ASC/Abilities/BP_GA_LightAttack.BP_GA_LightAttack_C"),SoulslikeGameplayTags::InputTag_Ability_Attack_Light.GetTag());
	GrantAbilityByPath(TEXT("/Game/Blueprints/ASC/Abilities/BP_GA_Dodge.BP_GA_Dodge_C"),SoulslikeGameplayTags::InputTag_Ability_Dodge.GetTag());
	AbilitySystemComponent->GiveAbilityWithInputTag(USoulslikeTestAbility::StaticClass(),SoulslikeGameplayTags::InputTag_Ability_Test.GetTag());
}

void ASoulslikePlayerState::GrantAbilityByPath(const TCHAR* BlueprintPath, const FGameplayTag& InputTag)
{
	
	UClass* AbilityClass = StaticLoadClass(USoulslikeGameplayAbility::StaticClass(), nullptr,
	BlueprintPath);
	
	if (!AbilityClass)
	{
		UE_LOG(LogTemp, Warning,
	   TEXT("[Soulslike] Failed to load ability: %s"),
	   BlueprintPath);
		return;
	}
	
	AbilitySystemComponent->GiveAbilityWithInputTag(
	AbilityClass,
	InputTag,
	1,
	this);

	UE_LOG(LogTemp, Log,
		TEXT("[Soulslike] Ability granted: %s / %s"),
		*GetNameSafe(AbilityClass),
		*InputTag.ToString());
	
	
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
