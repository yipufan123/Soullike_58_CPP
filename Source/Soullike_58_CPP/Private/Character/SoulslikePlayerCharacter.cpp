// Fill out your copyright notice in the Description page of Project Settings.


#include "Character/SoulslikePlayerCharacter.h"

#include "EnhancedInputSubsystems.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Core/SoulslikePlayerState.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameplayTags/SoulslikeGameplayTags.h"
#include "Input/SoulslikeInputComponent.h"
#include "ASC/SoulslikeAbilitySystemComponent.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/PlayerController.h"
#include "Input/SoulslikeInputConfig.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "UObject/ConstructorHelpers.h"


// Sets default values
ASoulslikePlayerCharacter::ASoulslikePlayerCharacter()
{
	PrimaryActorTick.bCanEverTick = false;
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;
	
	GetCapsuleComponent()->InitCapsuleSize(42.f,88.f);
	
	
	if (UCharacterMovementComponent* Movement = GetCharacterMovement())
	{
		Movement->bOrientRotationToMovement = true;
		Movement->RotationRate = FRotator(0.f, 500.f, 0.f);
		Movement->MaxWalkSpeed = 500.f;
	}
	
	//弹簧臂
	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("SpringArmComp"));
	CameraBoom->SetupAttachment(GetRootComponent());
	CameraBoom->TargetArmLength = 450.f;
	CameraBoom->bUsePawnControlRotation = true;
	
	//摄像机
	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;
	
	
	static ConstructorHelpers::FObjectFinder<USoulslikeInputConfig> InputConfigFinder(
	TEXT("/Game/Data/DA_InputConfig.DA_InputConfig"));
	if (InputConfigFinder.Succeeded())
	{
		InputConfig = InputConfigFinder.Object;
	}

	static ConstructorHelpers::FObjectFinder<UInputMappingContext> MappingContextFinder(
		TEXT("/Game/SoulslikeFramework/Input/IMC_Gameplay.IMC_Gameplay"));
	if (MappingContextFinder.Succeeded())
	{
		GameplayMappingContext = MappingContextFinder.Object;
	}
}


void ASoulslikePlayerCharacter::InitAbilitySystem()
{
	if (ASoulslikePlayerState* PS = Cast<ASoulslikePlayerState>(GetPlayerState()))
	{
		PS->InitializeAbilityForPawn(this);
	}
}



// Called when the game starts or when spawned
void ASoulslikePlayerCharacter::BeginPlay()
{
	Super::BeginPlay();
	
	AddInputMappingContext();
	InitAbilitySystem();
}

void ASoulslikePlayerCharacter::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);
	
	AddInputMappingContext();
	InitAbilitySystem();
}

// Called every frame
void ASoulslikePlayerCharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
}

// Called to bind functionality to input
void ASoulslikePlayerCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	
	USoulslikeInputComponent* SoulslikeInputComponent = Cast<USoulslikeInputComponent>(PlayerInputComponent);
	if (!SoulslikeInputComponent)
	{
		UE_LOG(LogTemp, Error, TEXT("[Soulslike] InputComponent is not USoulslikeInputComponent"));
		return;
	}

	if (!InputConfig)
	{
		UE_LOG(LogTemp, Error, TEXT("[Soulslike] InputConfig is null"));
		return;
	}
	SoulslikeInputComponent->BindNativeAction(
	InputConfig,
	SoulslikeGameplayTags::InputTag_Move.GetTag(),
	ETriggerEvent::Triggered,
	this,
	&ASoulslikePlayerCharacter::Input_Move,
	false);

	SoulslikeInputComponent->BindNativeAction(
		InputConfig,
		SoulslikeGameplayTags::InputTag_Look_Mouse.GetTag(),
		ETriggerEvent::Triggered,
		this,
		&ASoulslikePlayerCharacter::Input_LookMouse,
		false);

	SoulslikeInputComponent->BindAbilityActions(
		InputConfig,
		this,
		&ASoulslikePlayerCharacter::Input_AbilityInputTagPressed,
		&ASoulslikePlayerCharacter::Input_AbilityInputTagReleased,
		InputBindHandles);
}


//添加输入映射上下文
void ASoulslikePlayerCharacter::AddInputMappingContext()
{
	if (bMappingContextAdded || !GameplayMappingContext)
	{
		return;
	}
	
	if (APlayerController* PC =Cast<APlayerController>(GetController()))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			Subsystem->AddMappingContext(GameplayMappingContext,0);
			bMappingContextAdded = true;
		}
	}
}

void ASoulslikePlayerCharacter::Attack()
{

}


void ASoulslikePlayerCharacter::Input_Move(const FInputActionValue& Value)
{
	if (!Controller)
	{
		return;
	}

	const FVector2D Direction = Value.Get<FVector2D>();
	const FRotator YawRotation(0.f, Controller->GetControlRotation().Yaw, 0.f);
	const FVector Forward = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::X);
	const FVector Right = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::Y);

	AddMovementInput(Forward, Direction.Y);
	AddMovementInput(Right, Direction.X);
}

void ASoulslikePlayerCharacter::Input_LookMouse(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

void ASoulslikePlayerCharacter::Input_AbilityInputTagPressed(FGameplayTag InputTag)
{
	if (ASoulslikePlayerState* PS = Cast<ASoulslikePlayerState>(GetPlayerState()))
	{
		if (USoulslikeAbilitySystemComponent* ASC =
			Cast<USoulslikeAbilitySystemComponent>(PS->GetAbilitySystemComponent()))
		{
			UE_LOG(LogTemp, Log, TEXT("[Soulslike] Ability input pressed: %s"), *InputTag.ToString());
			ASC->AbilityInputTagPressed(InputTag);
		}
	}
}

void ASoulslikePlayerCharacter::Input_AbilityInputTagReleased(FGameplayTag InputTag)
{
	if (ASoulslikePlayerState* PS = Cast<ASoulslikePlayerState>(GetPlayerState()))
	{
		if (USoulslikeAbilitySystemComponent* ASC =
			Cast<USoulslikeAbilitySystemComponent>(PS->GetAbilitySystemComponent()))
		{
			ASC->AbilityInputTagReleased(InputTag);
		}
	}
}
