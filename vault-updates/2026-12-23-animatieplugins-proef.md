---
type: vault-update
project: Robot Roguelite
datum: 2026-12-23
onderwerp: Proef met drie animatieplugins uit Fab op UE 5.9
---

# Vault-update: drie animatieplugins uit Fab (23 dec 2026)

Geschreven op de desktop, waar de vault niet staat. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand.

## Logboek.md (nieuwe ingang)

**23 dec 2026: drie animatieplugins uit Fab getest, los van de game.** Jonas wilde Cascadeur LiveLink, AnimGen Example en Root Motion Normalizer toevoegen. Geen van de drie is op UE 5.9 te installeren: Cascadeur LiveLink bestaat voor 5.5 tot 5.8, AnimGen Example alleen voor 5.8 (Fab weigert die build in een 5.9-editor), en Root Motion Normalizer is in België niet beschikbaar. In een apart testproject op de desktop (`C:\Users\Gebruiker\Claude projects\animatie-plugins-proef`) is getest wat ze moesten opleveren. De AnimGen-plugin van de engine werkt op 5.9: een auto-encoder en een controller zijn in het klein getraind op 26 animaties van de mannequin. Root motion uit het bekken halen kan met de IK Retargeter van 5.9 of met een Blender-script; beide geven op twee clips de juiste afstand (544,3 en 450 cm). Een animatie die als FBX langs Blender gaat, komt in 5.9 op 0,002 cm na gelijk terug op Manny. Cascadeur staat op de desktop maar is nooit gestart; het gratis plan exporteert geen FBX en heeft geen Live Link. Het Game-project is niet aangeraakt. Verslag: `docs/specs/animatieplugins-proef.md`.

## Beslissingen.md (nieuwe ingangen)

- **23 dec 2026: wachten met Cascadeur.** Jonas installeert geen UE 5.8 om de LiveLink-plugin nu al te proberen en neemt voorlopig geen betaald plan. De vraag komt terug als we Cascadeur nodig hebben.
- **23 dec 2026: Root Motion Normalizer valt af.** Het is in België niet te krijgen, en de IK Retargeter van 5.9 of een Blender-script doet hetzelfde.

## Open vragen (nieuwe notitie)

**Neemt Jonas een betaald plan van Cascadeur?** Het gratis plan exporteert alleen `.casc`, heeft geen Live Link met Unreal en mag niet commercieel gebruikt worden. Indie kost 19 dollar per maand, of 8 per maand bij jaarbetaling (gelezen op 23 dec 2026), en geeft FBX-export, Live Link en commercieel gebruik tot 100.000 dollar omzet per jaar. Zonder Indie komt er niets uit Cascadeur in de game, ook niet als de plugin er voor 5.9 is. Stand: Jonas wacht ermee (23 dec 2026).

## Techniek/Fab-catalogus (kopie bijwerken)

- 206 packs in plaats van 205: AnimGen Example staat sinds 23 dec 2026 in de bibliotheek, onder Misschien (41).
- Nieuwe sectie onderaan, "Bekeken, niet in de bibliotheek", met Cascadeur LiveLink en Root Motion Normalizer.
- Bij de uitleg van de kolom UE: de FabToolset installeert een code-plugin alleen als Fab er een build voor 5.9 van heeft.

Neem de tekst over uit `docs/fab-catalogus.md`.

## Techniek/Hulpmiddelen (aanvulling)

- Cascadeur: versie 2026.3.2 staat op de desktop. Wat het gratis plan niet kan en wat Indie kost, staat hierboven. De LiveLink-plugin bestaat alleen voor UE 5.5 tot 5.8.
- Mixamo: de animaties hebben geen root-bot. De retargeter van 5.9 maakt root motion uit het bekken (op Root Motion, met Rotate With Pelvis en Maintain Offset From Pelvis uit), of een Blender-script doet het.
- Engine-plugins: AnimGen (experimenteel) erbij als kandidaat voor de gang per robotniveau in fase 7. Niet aangezet in het Game-project.

## Techniek/Animatie (aanvulling)

- AnimGen is iets anders dan Guided Animation (Kimodo). Kimodo maakt in de editor een animatie die als gewone Anim Sequence speelt. AnimGen traint een netwerk op eigen animaties, en dat netwerk bepaalt tijdens het spelen elk frame de houding. Of dat op de laptop draait, is niet getest.
- Root motion voor animaties zonder root-bot: lees het personage eerst apart in, in ruststand, en zet de animaties daarna op dat skelet. Zet na het retargeten Enable Root Motion aan op de animatie.
- Sinds 5.9 zet `IKRetargetBatchOperation.auto_generate_retarget_assets` (experimenteel) de IK Rigs en de retargeter vanuit Python op.

Bron: `docs/specs/animatieplugins-proef.md`, `docs/hulpmiddelen.md` en `docs/projectomschrijving.md` (sectie Animatie en Open vragen).
