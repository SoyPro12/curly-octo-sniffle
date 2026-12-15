#include "Combat/RRInputBuffer.h"

const TCHAR* LexToString(ERRCombatInput Input)
{
	switch (Input)
	{
	case ERRCombatInput::Attack:
		return TEXT("aanval");
	case ERRCombatInput::None:
	default:
		return TEXT("niets");
	}
}

void FRRInputBuffer::Record(ERRCombatInput NewInput, double NewTime)
{
	Input = NewInput;
	Time = NewTime;
}

ERRCombatInput FRRInputBuffer::Peek(double Now, double MaxAge) const
{
	return Now - Time <= MaxAge ? Input : ERRCombatInput::None;
}

ERRCombatInput FRRInputBuffer::Consume(double Now, double MaxAge)
{
	const ERRCombatInput Result = Peek(Now, MaxAge);
	Clear();
	return Result;
}

void FRRInputBuffer::Clear()
{
	Input = ERRCombatInput::None;
	Time = 0.0;
}
