// Fill out your copyright notice in the Description page of Project Settings.


#include "Character/SoulslikeEnemy.h"
#include "ASC/Attributes/SoulslikeCombatAttributeSet.h"
#include "ASC/Attributes/SoulslikePrimaryAttributeSet.h"
#include "ASC/Attributes/SoulslikeVitalAttributeSet.h"
#include "ASC/Attributes/SoulslikeMetaAttributeSet.h"
#include "ASC/SoulslikeAbilitySystemComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/StaticMeshComponent.h"


// Sets default values
ASoulslikeEnemy::ASoulslikeEnemy()
{
	// Set this character to call Tick() every frame.  You can turn this off to improve performance if you don't need it.
	PrimaryActorTick.bCanEverTick = false;
	
	AbilitySystemComponent = CreateDefaultSubobject<USoulslikeAbilitySystemComponent>(TEXT("AbilitySystemComponent"));
	
	VitalAttributes = CreateDefaultSubobject<USoulslikeVitalAttributeSet>(TEXT("VitalAttributes"));
	PrimaryAttributes = CreateDefaultSubobject<USoulslikePrimaryAttributeSet>(TEXT("PrimaryAttributes"));
	CombatAttributes = CreateDefaultSubobject<USoulslikeCombatAttributeSet>(TEXT("CombatAttributes"));
	MetaAttributes = CreateDefaultSubobject<USoulslikeMetaAttributeSet>(TEXT("MetaAttributes"));
	
	GetCapsuleComponent()->InitCapsuleSize(32.f,88.f);
	
	//初始化staticMeshComponent
	PlaceholderMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PlaceholderMesh"));
	PlaceholderMesh->SetupAttachment(GetCapsuleComponent());
	PlaceholderMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	
	
	//设置移动
	if (UCharacterMovementComponent* Movement = GetCharacterMovement())
	{
		Movement->GravityScale = 0.f;
		Movement->MaxWalkSpeed = 0.f;
	}
	
	
}

void ASoulslikeEnemy::PostInitializeComponents()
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
			TEXT("[Soulslike] Enemy attributes registered: %s Health=%.1f/%.1f Stamina=%.1f/%.1f Poise=%.1f/%.1f"),
			*GetNameSafe(this),
			Vital->GetHealth(), Vital->GetMaxHealth(),
			Vital->GetStamina(), Vital->GetMaxStamina(),
			Vital->GetPoise(), Vital->GetMaxPoise());
	}
}

void ASoulslikeEnemy::BeginPlay()
{
	Super::BeginPlay();
	InitializeAbilitySystem();
}

UAbilitySystemComponent* ASoulslikeEnemy::GetAbilitySystemComponent() const
{
	return AbilitySystemComponent;
}

void ASoulslikeEnemy::InitializeAbilitySystem()
{
	if (!AbilitySystemComponent || bAbilitySystemInitialized)
	{
		return;
	}
	
	AbilitySystemComponent->InitAbilityActorInfo(this, this);
	bAbilitySystemInitialized = true;

	if (const USoulslikeVitalAttributeSet* Vital =
		AbilitySystemComponent->GetSet<USoulslikeVitalAttributeSet>())
	{
		UE_LOG(LogTemp, Log,
			TEXT("[Soulslike] Enemy GAS initialized: %s Health=%.1f/%.1f Stamina=%.1f/%.1f Poise=%.1f/%.1f"),
			*GetNameSafe(this),
			Vital->GetHealth(), Vital->GetMaxHealth(),
			Vital->GetStamina(), Vital->GetMaxStamina(),
			Vital->GetPoise(), Vital->GetMaxPoise());
	}
}

