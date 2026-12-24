#!/bin/bash
# ue.sh <script.py> [extra vlaggen]: draait een script uit scripts/metahuman in MHProef als commandlet (zonder venster)
W="C:/Users/Gebruiker/Claude projects/LV01-personage"; S=$1; shift; LOG="$W/metahuman/tripo_v1/v2/tussenstappen/log_${S%.py}.txt"
"/d/Programma's/Unreal Engine/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$W/unreal/MHProef/MHProef.uproject" -run=pythonscript -script="$W/scripts/metahuman/$S" -unattended -nosplash -nosound -stdout "$@" > "$LOG" 2>&1
echo "exit $?"; grep -aE "Traceback|Error:|Fatal|Assertion|Ran out|MetaHuman.*Warning" "$LOG" | cut -c1-300 | tail -15
