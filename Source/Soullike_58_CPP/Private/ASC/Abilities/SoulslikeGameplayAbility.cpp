// Fill out your copyright notice in the Description page of Project Settings.


#include "ASC/Abilities/SoulslikeGameplayAbility.h"

USoulslikeGameplayAbility::USoulslikeGameplayAbility()
{
	InstancingPolicy = EGameplayAbilityInstancingPolicy::InstancedPerActor;
	NetExecutionPolicy = EGameplayAbilityNetExecutionPolicy::LocalOnly;
}
