// Fill out your copyright notice in the Description page of Project Settings.


#include "Combat/SoulslikeWeaponTraceComponent.h"

#include "AbilitySystemComponent.h"
#include "AbilitySystemBlueprintLibrary.h"
#include "AbilitySystemInterface.h"
#include "ASC/Effects/SoulslikeDamageEffect.h"


// Sets default values for this component's properties
USoulslikeWeaponTraceComponent::USoulslikeWeaponTraceComponent()
{
	// Set this component to be initialized when the game starts, and to be ticked every frame.  You can turn these features
	// off to improve performance if you don't need them.
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	
}

void USoulslikeWeaponTraceComponent::StartTracing()
{
	bTracing = true;
	HitActors.Reset();
	SetComponentTickEnabled(true);
	PerformTrace();
}

void USoulslikeWeaponTraceComponent::StopTracing()
{
	bTracing = false;
	SetComponentTickEnabled(false);
}


// Called when the game starts
void USoulslikeWeaponTraceComponent::BeginPlay()
{
	Super::BeginPlay();
}

void USoulslikeWeaponTraceComponent::TickComponent(float DeltaTime, enum ELevelTick TickType,
	FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	
	if (bTracing)
	{
		PerformTrace();
	}
}

void USoulslikeWeaponTraceComponent::PerformTrace()
{
	UWorld* World = GetWorld();
	AActor* Owner = GetOwner();
	
	if (!World || !Owner)
	{
		return;
	}
	const FVector Start = Owner->GetActorLocation() +FVector(0,0,TraceHeightOffset);
	const FVector End = Start + Owner->GetActorForwardVector()*TraceDistance;
	
	FCollisionQueryParams QueryParams(
		SCENE_QUERY_STAT(SoulslikeWeaponTrace), false, Owner);
	QueryParams.AddIgnoredActor(Owner);

	FCollisionObjectQueryParams ObjectParams;
	ObjectParams.AddObjectTypesToQuery(ECC_Pawn);
	
	TArray<FHitResult> Hits;
	World->SweepMultiByObjectType(Hits,Start,End,FQuat::Identity,ObjectParams,FCollisionShape::MakeSphere(TraceRadius),QueryParams);
	
	
	for (const FHitResult& Hit : Hits)
	{
		AActor* HitActor = Hit.GetActor();
		if (!HitActor)
		{
			continue;
		}
		
		TWeakObjectPtr<AActor> WeakActor(HitActor);
		
		if (HitActors.Contains(WeakActor))
		{
			continue;
		}
		
		if (UAbilitySystemComponent* ASC = UAbilitySystemBlueprintLibrary::GetAbilitySystemComponent(HitActor))
		{
			if (ApplyDamageToTarget(ASC))
			{
				HitActors.Add(WeakActor);
			}
		}
		
	}
	
}


//应用伤害
bool USoulslikeWeaponTraceComponent::ApplyDamageToTarget(UAbilitySystemComponent* TargetASC)
{
	AActor* Owner = GetOwner();
	if (!Owner || !TargetASC)
	{
		return false;
	}
	
	const IAbilitySystemInterface* SourceASCInterface = Cast<IAbilitySystemInterface>(Owner);
	if (!SourceASCInterface){return false;}
	
	UAbilitySystemComponent* SourceASC = SourceASCInterface->GetAbilitySystemComponent();
	if (!SourceASC) {return false;}
	
	FGameplayEffectContextHandle ContextHandle = SourceASC -> MakeEffectContext();
	ContextHandle.AddSourceObject(Owner);
	
	FGameplayEffectSpecHandle Spec = SourceASC->MakeOutgoingSpec(
		USoulslikeDamageEffect::StaticClass(), 1.f, ContextHandle);
	if (!Spec.IsValid() || !Spec.Data.IsValid())
	{
		return false;
	}

	SourceASC->ApplyGameplayEffectSpecToTarget(*Spec.Data.Get(), TargetASC);
	UE_LOG(LogTemp, Log,
	 TEXT("[Soulslike] WeaponTrace hit %s"),
	 *GetNameSafe(TargetASC->GetAvatarActor()));
	return true;
}


