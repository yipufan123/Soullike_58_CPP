#include "Soullike_58_CPP/Public/GameplayTags/SoulslikeGameplayTags.h"


namespace SoulslikeGameplayTags
{
	UE_DEFINE_GAMEPLAY_TAG(Ability_Test, "Ability.Test");
	UE_DEFINE_GAMEPLAY_TAG(Ability_Attack_Light, "Ability.Attack.Light");
	UE_DEFINE_GAMEPLAY_TAG(Ability_Dodge, "Ability.Dodge");
	UE_DEFINE_GAMEPLAY_TAG(Ability_Guard, "Ability.Guard");
	UE_DEFINE_GAMEPLAY_TAG(Ability_Interact, "Ability.Interact");

	UE_DEFINE_GAMEPLAY_TAG(State_Dead, "State.Dead");
	UE_DEFINE_GAMEPLAY_TAG(State_Invincible, "State.Invincible");
	UE_DEFINE_GAMEPLAY_TAG(State_HyperArmor, "State.HyperArmor");
	UE_DEFINE_GAMEPLAY_TAG(State_PoiseBroken, "State.PoiseBroken");
	UE_DEFINE_GAMEPLAY_TAG(State_Attacking, "State.Attacking");
	UE_DEFINE_GAMEPLAY_TAG(State_Guarding, "State.Guarding");
	UE_DEFINE_GAMEPLAY_TAG(State_Guard_Perfect, "State.Guard.Perfect");
	UE_DEFINE_GAMEPLAY_TAG(State_Stamina_Lock, "State.Stamina.Lock");
	UE_DEFINE_GAMEPLAY_TAG(State_Resting, "State.Resting");

	UE_DEFINE_GAMEPLAY_TAG(Event_InputBuffer_Open, "Event.InputBuffer.Open");
	UE_DEFINE_GAMEPLAY_TAG(Event_InputBuffer_Close, "Event.InputBuffer.Close");
	UE_DEFINE_GAMEPLAY_TAG(Event_InputBuffer_Consume, "Event.InputBuffer.Consume");
	UE_DEFINE_GAMEPLAY_TAG(Event_Combo_Window, "Event.Combo.Window");
	UE_DEFINE_GAMEPLAY_TAG(Event_Hit_Received, "Event.Hit.Received");
	UE_DEFINE_GAMEPLAY_TAG(Event_Death, "Event.Death");
	
	
	UE_DEFINE_GAMEPLAY_TAG(InputTag_Move, "InputTag.Move");
	UE_DEFINE_GAMEPLAY_TAG(InputTag_Look_Mouse, "InputTag.Look.Mouse");
	UE_DEFINE_GAMEPLAY_TAG(InputTag_Ability_Test, "InputTag.Ability.Test");
	UE_DEFINE_GAMEPLAY_TAG(InputTag_Ability_Attack_Light, "InputTag.Ability.Attack.Light");
	UE_DEFINE_GAMEPLAY_TAG(InputTag_Ability_Dodge, "InputTag.Ability.Dodge");
	UE_DEFINE_GAMEPLAY_TAG(InputTag_Ability_Guard, "InputTag.Ability.Guard");
	UE_DEFINE_GAMEPLAY_TAG(InputTag_Interact, "InputTag.Interact");
}
