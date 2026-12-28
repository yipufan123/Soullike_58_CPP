// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "SoulslikeWeaponTraceComponent.generated.h"


class UAbilitySystemComponent;

UCLASS(ClassGroup=(Custom), meta=(BlueprintSpawnableComponent))
class SOULLIKE_58_CPP_API USoulslikeWeaponTraceComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	// Sets default values for this component's properties
	USoulslikeWeaponTraceComponent();
	
	
	bool IsTracing() const {return bTracing;}
		
	UFUNCTION(BlueprintCallable,Category = "Soulslike|Combat")
	void StartTracing();
	UFUNCTION(BlueprintCallable,Category = "Soulslike|Combat")
	void StopTracing();
	
	//扫掠半径
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly,Category = "Soulslike|Combat")
	float TraceRadius = 35.f;
	//扫掠距离
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly,Category = "Soulslike|Combat")
	float TraceDistance = 150.f;
	//
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly,Category = "Soulslike|Combat")
	float TraceHeightOffset = 50.f;
protected:
	// Called when the game starts
	virtual void BeginPlay() override;
	
	virtual void TickComponent(float DeltaTime, enum ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:	
	void PerformTrace();
	bool ApplyDamageToTarget(UAbilitySystemComponent* TargetASC);
	
	bool bTracing = false;
	TArray<TWeakObjectPtr<AActor>> HitActors;
};
