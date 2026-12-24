"""Start de editor van MHProef met venster en laat daarin v3_ue_los.py lopen."""
import subprocess
W="C:/Users/Gebruiker/Claude projects/LV01-personage"; X="D:/Programma's/Unreal Engine/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe"
c='"%s" "%s/unreal/MHProef/MHProef.uproject" /Game/Proef/L_Leeg -EnablePlugins=GeometryScripting -nosplash -nosound -windowed -ResX=1280 -ResY=800 -abslog="%s/metahuman/tripo_v1/v3/tussenstappen/log_v3_unreal.txt" -ExecCmds="py exec(open(\'%s/scripts/metahuman/v3_ue_los.py\').read())"'%(X,W,W,W)
p=subprocess.Popen(c); print("pid",p.pid,flush=True); print("exit",p.wait())
