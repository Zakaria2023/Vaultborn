#include "Core/VBDevLibrary.h"

#include "Materials/Material.h"
#include "Materials/MaterialExpression.h"

int32 UVBDevLibrary::ReleaseMaterialGraph(UMaterial* Material)
{
	int32 Released = 0;
#if WITH_EDITOR
	if (Material)
	{
		for (UMaterialExpression* Expression : Material->GetExpressions())
		{
			if (Expression && Expression->IsRooted())
			{
				Expression->RemoveFromRoot();
				++Released;
			}
		}
	}
#endif
	return Released;
}
