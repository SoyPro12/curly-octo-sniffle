---
type: vault-update
project: Robot Roguelite
datum: 2026-12-17
onderwerp: Kimodo prompten en vechtreferentie
---

# Vault-update: Kimodo prompten en vechtreferentie (17 dec 2026)

Geschreven op de desktop, waar de vault niet staat. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand.

## Logboek.md (nieuwe ingang)

**17 dec 2026: richtlijn voor Kimodo-prompts en een vechtreferentie.** Jonas vroeg om te leren hoe je Kimodo het best prompt. De officiële documentatie van NVIDIA, het technisch rapport, de voorbeelden van de demo, de gids van Epic in de plugin en een steekproef van 3900 rijen uit de openbare trainingsannotaties zijn gelezen. Het resultaat staat in `docs/referenties/kimodo-prompting.md`, met de project-skill `kimodo-prompt`. De kern: één Engelse zin die begint met "A person", 8 tot 20 woorden, met beginhouding, actie, manier, lichaamskant en eindhouding, zoals de trainingsdata geschreven is. De regels voor aanvallen zijn afleidingen en nog niet gemeten: het model staat niet op de desktop en de download van ongeveer 16 GB wacht op Jonas' ja. Dezelfde dag gaf Jonas een video met de vechtscènes van Iron Man op als referentie, met 2:37 tot 3:02 als favoriet. De bewegingen staan beschreven in `docs/referenties/vechtreferentie-iron-man.md`, zonder beelden.

## Nieuwe notitie: Techniek/Kimodo prompten.md

Neem `docs/referenties/kimodo-prompting.md` over als notitie, met deze links:

- [[Robot Roguelite]] (hub)
- [[Kimodo-proef]] of de notitie waar het verslag van 16 dec 2026 staat
- [[Vechtreferentie Iron Man]]
- [[Hulpmiddelen]]

## Nieuwe notitie: Ontwerp/Vechtreferentie Iron Man.md

Neem `docs/referenties/vechtreferentie-iron-man.md` over als notitie, met deze links:

- [[Robot Roguelite]] (hub)
- [[Kimodo prompten]]
- de notitie over het combatsysteem en die over uiterlijk en stijl van de robotmens

## Robot Roguelite.md (hub)

- Twee nieuwe links: [[Kimodo prompten]] en [[Vechtreferentie Iron Man]].
- Open punt voor Jonas: mag het Kimodo-model op de desktop gedownload worden (ongeveer 16 GB) om het testplan uit de richtlijn te draaien? Zonder die proef blijven de regels voor aanvallen ongemeten.

## Ontwerp: uiterlijk en stijl van de robotmens (aanvulling)

Voor beweging en ritme is er sinds 17 dec 2026 een referentie: de video met de vechtscènes van Iron Man, met het gevecht rug aan rug uit Iron Man 2 als favoriet van Jonas. De beweging is inspiratie, het ontwerp blijft eigen.

## Techniek: animatie (aanvulling)

- Bij Guided Animation: hoe je de beschrijving schrijft, staat in [[Kimodo prompten]].
- Bevinding uit de trainingsannotaties: sommige woorden betekenen daar iets anders. "Duck" is een danspas en "block" gaat over geluid. Zoek een woord op voor je erop bouwt.
- Negen bewegingen uit de vechtreferentie staan klaar als testgevallen voor Kimodo, waaronder de rechtse hoek die doordraait en de reeks bukken, opspringen en neerkomen. Dat sluit aan op de openingsaanval en de rechtse hoek van fase 3.

## Beslissingen.md

17 dec 2026: Jonas kiest de video "Iron Man - Fight Moves Compilation HD" als referentie voor vechtanimaties, met het fragment van 2:37 tot 3:02 als beste stuk.
