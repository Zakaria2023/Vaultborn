// Vaultborn - default input bindings built in code.

#include "Character/VBInputConfig.h"

#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "InputCoreTypes.h"

namespace VBInput
{
	static UInputAction* MakeAction(UObject* Outer, const TCHAR* Name, EInputActionValueType Type)
	{
		UInputAction* Action = NewObject<UInputAction>(Outer, FName(Name));
		Action->ValueType = Type;
		return Action;
	}

	static UInputModifierNegate* Negate(UObject* Outer, bool bX, bool bY)
	{
		UInputModifierNegate* Mod = NewObject<UInputModifierNegate>(Outer);
		Mod->bX = bX;
		Mod->bY = bY;
		Mod->bZ = false;
		return Mod;
	}

	static UInputModifierSwizzleAxis* SwizzleYX(UObject* Outer)
	{
		UInputModifierSwizzleAxis* Mod = NewObject<UInputModifierSwizzleAxis>(Outer);
		Mod->Order = EInputAxisSwizzle::YXZ;
		return Mod;
	}

	static UInputModifierDeadZone* DeadZone(UObject* Outer, float Lower)
	{
		UInputModifierDeadZone* Mod = NewObject<UInputModifierDeadZone>(Outer);
		Mod->LowerThreshold = Lower;
		Mod->Type = EDeadZoneType::Radial;
		return Mod;
	}

	static UInputModifierScalar* Scalar(UObject* Outer, float X, float Y)
	{
		UInputModifierScalar* Mod = NewObject<UInputModifierScalar>(Outer);
		Mod->Scalar = FVector(X, Y, 1.0);
		return Mod;
	}
}

UVBInputConfig* UVBInputConfig::CreateDefault(UObject* Outer)
{
	using namespace VBInput;

	UVBInputConfig* Config = NewObject<UVBInputConfig>(Outer, TEXT("VBDefaultInputConfig"));
	UInputMappingContext* Ctx = NewObject<UInputMappingContext>(Config, TEXT("IMC_VBDefault"));
	Config->MappingContext = Ctx;

	Config->Move = MakeAction(Config, TEXT("IA_Move"), EInputActionValueType::Axis2D);
	Config->Look = MakeAction(Config, TEXT("IA_Look"), EInputActionValueType::Axis2D);
	Config->LookGamepad = MakeAction(Config, TEXT("IA_LookGamepad"), EInputActionValueType::Axis2D);
	Config->Jump = MakeAction(Config, TEXT("IA_Jump"), EInputActionValueType::Boolean);
	Config->Sprint = MakeAction(Config, TEXT("IA_Sprint"), EInputActionValueType::Boolean);
	Config->SprintToggle = MakeAction(Config, TEXT("IA_SprintToggle"), EInputActionValueType::Boolean);
	Config->SlowWalk = MakeAction(Config, TEXT("IA_SlowWalk"), EInputActionValueType::Boolean);
	Config->Dodge = MakeAction(Config, TEXT("IA_Dodge"), EInputActionValueType::Boolean);
	Config->DrawWeapon = MakeAction(Config, TEXT("IA_DrawWeapon"), EInputActionValueType::Boolean);
	Config->WeaponForm = MakeAction(Config, TEXT("IA_WeaponForm"), EInputActionValueType::Boolean);

	// Move: WASD -> 2D (X = right, Y = forward), plus left stick.
	Ctx->MapKey(Config->Move, EKeys::W).Modifiers.Add(SwizzleYX(Ctx));
	{
		FEnhancedActionKeyMapping& S = Ctx->MapKey(Config->Move, EKeys::S);
		S.Modifiers.Add(SwizzleYX(Ctx));
		S.Modifiers.Add(Negate(Ctx, false, true));
	}
	Ctx->MapKey(Config->Move, EKeys::A).Modifiers.Add(Negate(Ctx, true, false));
	Ctx->MapKey(Config->Move, EKeys::D);
	Ctx->MapKey(Config->Move, EKeys::Gamepad_Left2D).Modifiers.Add(DeadZone(Ctx, 0.2f));

	// Look: mouse (Y inverted so moving the mouse up looks up), gamepad right stick at a fixed turn rate.
	Ctx->MapKey(Config->Look, EKeys::Mouse2D).Modifiers.Add(Negate(Ctx, false, true));
	{
		FEnhancedActionKeyMapping& Pad = Ctx->MapKey(Config->LookGamepad, EKeys::Gamepad_Right2D);
		Pad.Modifiers.Add(DeadZone(Ctx, 0.15f));
		Pad.Modifiers.Add(Negate(Ctx, false, true));
		Pad.Modifiers.Add(Scalar(Ctx, 80.f, 55.f));   // see AVBCharacter::LookGamepad for the resulting turn rate
		Pad.Modifiers.Add(NewObject<UInputModifierScaleByDeltaTime>(Ctx));
	}

	// Buttons (see GDD "Default controls").
	Ctx->MapKey(Config->Jump, EKeys::SpaceBar);
	Ctx->MapKey(Config->Jump, EKeys::Gamepad_FaceButton_Bottom);
	Ctx->MapKey(Config->Dodge, EKeys::LeftControl);
	Ctx->MapKey(Config->Dodge, EKeys::Gamepad_FaceButton_Right);
	Ctx->MapKey(Config->Sprint, EKeys::LeftShift);
	Ctx->MapKey(Config->SprintToggle, EKeys::Gamepad_LeftThumbstick);
	Ctx->MapKey(Config->SlowWalk, EKeys::LeftAlt);
	Ctx->MapKey(Config->DrawWeapon, EKeys::R);
	Ctx->MapKey(Config->DrawWeapon, EKeys::Gamepad_DPad_Up);
	Ctx->MapKey(Config->WeaponForm, EKeys::F);
	Ctx->MapKey(Config->WeaponForm, EKeys::Gamepad_LeftShoulder);

	return Config;
}
