// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "SoulslikeInputConfig.h"
#include "EnhancedInputComponent.h"
#include "SoulslikeInputComponent.generated.h"


struct FSoulslikeInputAction;
class USoulslikeInputConfig;
struct FGameplayAbilitySpecHandle;

UCLASS(ClassGroup=(Soulslike), meta=(BlueprintSpawnableComponent))
class SOULLIKE_58_CPP_API USoulslikeInputComponent : public UEnhancedInputComponent
{
	GENERATED_BODY()

public:
	// Sets default values for this component's properties
	USoulslikeInputComponent(const FObjectInitializer& ObjectInitializer);
	

	
	
	template<class UserClass,typename FuncType>
	void BindNativeAction(const USoulslikeInputConfig* InputConfig,
		const FGameplayTag& InputTag,
		ETriggerEvent TriggerEvent,
		UserClass* Object,FuncType Func,bool bLogIfNotFound =true);
	
	
	template<class UserClass, typename PressedFuncType, typename ReleasedFuncType>
	void BindAbilityActions(
		const USoulslikeInputConfig* InputConfig,
		UserClass* Object,
		PressedFuncType PressedFunc,
		ReleasedFuncType ReleasedFunc,
		TArray<uint32>& BindHandles);
	
	void RemoveBinds(TArray<uint32>& BindHandles);
};

template <class UserClass, typename FuncType>
void USoulslikeInputComponent::BindNativeAction(const USoulslikeInputConfig* InputConfig, const FGameplayTag& InputTag,
	ETriggerEvent TriggerEvent, UserClass* Object, FuncType Func, bool bLogIfNotFound)
{
	if (!InputConfig)
	{
		return;
	}

	if (const UInputAction* InputAction = InputConfig->FindNativeInputActionForTag(InputTag, bLogIfNotFound))
	{
		BindAction(InputAction, TriggerEvent, Object, Func);
	}
}

template <class UserClass, typename PressedFuncType, typename ReleasedFuncType>
void USoulslikeInputComponent::BindAbilityActions(const USoulslikeInputConfig* InputConfig, UserClass* Object,
	PressedFuncType PressedFunc, ReleasedFuncType ReleasedFunc, TArray<uint32>& BindHandles)
{
	if (!InputConfig)
	{
		return;
	}
	
	for (const FSoulslikeInputAction& Action : InputConfig->AbilityInputActions)
	{
		if (!Action.InputAction || !Action.InputTag.IsValid())
		{
			continue;
		}
		
		if (PressedFunc)
		{
			BindHandles.Add(BindAction(Action.InputAction.Get(),ETriggerEvent::Triggered,Object,PressedFunc,Action.InputTag).GetHandle());
		}
		
		if (ReleasedFunc)
		{
			BindHandles.Add(BindAction(Action.InputAction.Get(),ETriggerEvent::Completed,Object,ReleasedFunc,Action.InputTag).GetHandle());
		}
	}
}
