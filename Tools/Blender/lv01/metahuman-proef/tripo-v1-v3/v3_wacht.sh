#!/bin/bash
# v3_wacht.sh <seconden>: wacht tot de aanmelding bij Epic lukt, mislukt of verloopt. Leest alleen het log.
T="/c/Users/Gebruiker/Claude projects/LV01-personage/metahuman/tripo_v1/v3/tussenstappen"; L="$T/log_v3_editor.txt"
for i in $(seq 1 $1); do
 X=$(tail -n +2900 "$L" | grep -aE "LogMetaHumanServiceClient|LogMetaHumanCharacterEditor: (Error|Warning)|LogEOSAuth: (Login|User|.*Success)|expired|EULA|corrective|InvalidUser|Fatal error|ErrorCode=\[errors" | grep -av "authorization_pending")
 [ -n "$X" ] && break; tail -n +16 "$T/uit_v3_rig.txt" | grep -aqE "FOUT|KLAAR|rig terug" && break
 tasklist | grep -qi "UnrealEditor.exe" || { echo "editor weg"; break; }; sleep 3; done
date; echo "$X" | sed -E 's/(token|Token)=[^ ]+/\1=<weg>/g' | cut -c1-330 | tail -15; tail -4 "$T/uit_v3_rig.txt"; tail -2 "$L" | cut -c1-200
