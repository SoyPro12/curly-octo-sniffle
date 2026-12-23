# Fab-catalogus

Alle 206 packs in Jonas' Fab-bibliotheek. Gelezen op 15 dec 2026 (202 packs) en op 16 dec 2026 via de FabToolset vergeleken met de bibliotheek zelf: drie packs van 15 dec ontbraken en staan er nu bij. Op 23 dec 2026 kwam AnimGen Example erbij. Alles is al van Jonas, er valt niets meer te betalen. Er is nog niets aan het project toegevoegd. Twee plugins die Jonas op 23 dec 2026 wilde toevoegen maar die niet in de bibliotheek staan, vind je onderaan bij [Bekeken, niet in de bibliotheek](#bekeken-niet-in-de-bibliotheek).

> **Kijk hier eerst.**
> Voor animaties kijk je eerst in Epic's Game Animation Sample (GASP, geen Fab-pack van Jonas' bibliotheek maar de vaste eerste bron sinds 18 dec 2026), daarna hier.
>
> Kijk in deze lijst voor je een personage, animatie, effect, omgeving of systeem maakt of koopt. Staat er iets bruikbaars in, gebruik dat dan of neem het als referentie. Een pack toevoegen aan het project vraagt Jonas' ja.

Bron van deze lijst: `docs/fab-catalogus.md` in de repo, met een kopie in de Obsidian-vault (Game/Techniek/Fab-catalogus).

## Zo lees je de lijst

- **Gebruiken**: past nu al bij het ontwerp.
- **Referentie**: code of systeem om naar te kijken. Onze eigen C++ blijft de basis.
- **Misschien**: hangt af van een keuze die nog open is (visuele stijl, andere klassen) of komt pas later.
- **Niet relevant**: past niet bij het project of is te zwaar.
- **UE**: de engineversies die Fab vermeldt. Bijna geen pack noemt 5.9. Gewone assets (meshes, textures, animaties, Niagara) kan je migreren; C++-plugins moet je voor 5.9 opnieuw compileren. De FabToolset installeert een code-plugin alleen als Fab er een build voor 5.9 van heeft: een build voor 5.8 of ouder weigert hij (gezien op 23 dec 2026 bij AnimGen Example).
- **VRAM** (de laptop heeft 4 GB): *licht* is geen probleem; *midden (4K)* betekent textures op 2048 zetten; *zwaar* betekent Nanite of 8K, liever niet.
- **Licentie**: de Fab Standard License geldt voor alles, ook voor commercieel gebruik. Epic- en Twinmotion-content mag je alleen in Unreal gebruiken. Geen enkel pack staat als AI-gegenereerd gemarkeerd.
- Quixel Megascans (gratis via Fab) staan niet in deze lijst. Ze zijn vaak 4K tot 8K, dus let daar op met 4 GB VRAM.

## Gebruiken (16)

| Pack | Soort | UE | VRAM | Waarvoor |
|---|---|---|---|---|
| [Military Mercenary Bandit](https://www.fab.com/listings/c726acc3-9849-4af9-8d30-cc7b0f62e6a7) | Personage | 4.27 tot 5.8 | midden (4K) | Basisvijand (mens); 10k verts, UE4-skelet, eigen animaties nodig |
| [Sci-fi Mech](https://www.fab.com/listings/3884fd1c-4d79-4d60-8c62-eb7f1313afb4) | Personage | 5.2 tot 5.8 | midden (4K) | Zware robotvijand of mini-baas; retargeter naar Manny; materiaalvoorbeeld voor het pak |
| [Zombie Movement and Modular Interaction Animations](https://www.fab.com/listings/0ab8b490-0903-479e-ba78-41a5324a559f) | Animaties | 4.26 tot 5.7 | licht | Gebroken gang op level 1: hinken, kruipen, traag; Epic-skelet |
| [Big Niagara Bundle](https://www.fab.com/listings/a835824a-07b3-44a7-a2e6-b1e166ad9a2e) | VFX | 4.27 tot 5.9 | licht | 150 effecten: impacts, explosies, energie |
| [Blink and Dash VFX](https://www.fab.com/listings/56a0da7b-7819-4dee-bf47-109051c2023a) | VFX | 4.25 tot 5.8 | licht | Warp-trail bij Motion Warping, dash en dodge |
| [Mega Magic VFX Bundle](https://www.fab.com/listings/d0b1351a-acbf-4da6-ab4e-32fc934a255f) | VFX | 4.27 tot 5.8 | licht | 61 effecten: handstralen, energie, magiër |
| [Mixed Magic - Spell VFX Pack](https://www.fab.com/listings/da3e48f2-d703-4233-b667-d3f57a4c787a) | VFX | 4.26 tot 5.8 | licht | Handstralen, bliksem en impacts; later de magiër |
| [Niagara Mega VFX Pack vol. 1](https://www.fab.com/listings/3d5c8cec-592b-4ab2-876d-47fe566284ee) | VFX | 4.25 tot 5.9 | licht | Aanvals-, straal- en projectiel-effecten; impacts en handstralen |
| [Rocket Thruster Exhaust FX](https://www.fab.com/listings/5856e437-bb4a-4215-ae6d-6c93b429a37e) | VFX | 4.27 tot 5.8 | licht | Stuwraketten in voeten en handen; dash en salto |
| [4 IN 1 Modular Research Facility](https://www.fab.com/listings/d4bebb05-37be-45d1-809c-1b02e17b297a) | Omgeving | 4.26 tot 5.5 | midden (4K) | Onderzoekslab, het verhaal van de robotmens; 797 meshes, geen LODs |
| [Big Star Station](https://www.fab.com/listings/9cff72cf-bd72-4f4b-bab0-ec556a25e37d) | Omgeving | 5.0 tot 5.8 | midden (4K) | Sci-fi interieur voor latere levels; 4K voor grote assets |
| [Engine Hall](https://www.fab.com/listings/9bdca455-6c4a-4e9f-b1db-e0dbcf536e28) | Omgeving | 4.19 tot 5.6 | midden (4K) | Compacte industriële arena met geanimeerde machines, vonken en stoom |
| [Gladiator Arena Environment Kit](https://www.fab.com/listings/6e5e3935-5150-472b-86b5-69e8e141a421) | Omgeving | 5.0 tot 5.7 | midden (4K) | Arena met demolevel; LODs, meestal 2K, geen Nanite |
| [Modular Sci-Fi Treatment Station Environment](https://www.fab.com/listings/d8ac4186-78f7-43c7-b21c-04b4dc0901a2) | Omgeving | 4.26 tot 5.5 | midden (4K) | Industriële sci-fi-arena; geen LODs, deels 4K |
| [Storage House Set](https://www.fab.com/listings/c20d8785-cee6-4c07-9ee7-6ed8d990fb84) | Props | 4.15 tot 5.8 | licht | Kratten, vaten en opslag als opvulling voor industriële arena's; LODs, 2K |
| [Creating Portal To Another Reality](https://www.fab.com/listings/3690a740-4091-4742-9700-ecf3bc7e5fe6) | Systeem | 4.18 tot 5.6 | n.v.t. | Het portaal na de laatste golf (fase 6) |

## Referentie (12)

| Pack | Soort | UE | VRAM | Waarvoor |
|---|---|---|---|---|
| [Advanced AI Spawn System](https://www.fab.com/listings/7f630cee-a5e1-4ab6-85cd-c111c57eda8f) | Systeem | 4.18 tot 5.8 | n.v.t. | Spawn-zones voor golven (fase 6) |
| [Basic Multiplayer Melee Combat System](https://www.fab.com/listings/e698b056-4edd-4ba3-ba59-0dcf914a6402) | Systeem | 5.4 tot 5.8 | n.v.t. | Hit-reacties en melee-opbouw; Paragon-animaties als placeholder |
| [Easy Combo Buffering](https://www.fab.com/listings/be3fdfd2-34bf-4c1c-8873-21f941c6511b) | Systeem | 5.0 tot 5.6 | n.v.t. | Input buffer en combo-branching (fase 2) |
| [Endless Random Worlds](https://www.fab.com/listings/0778da4f-661d-4db3-b228-50b424ebbe02) | Systeem | 4.24 tot 5.6 | n.v.t. | Idee voor willekeurige levelvolgorde; wij gebruiken vaste arena's |
| [Flexible Combat System - Basic](https://www.fab.com/listings/40d402ad-0b0d-42c5-ab14-fffe458f6308) | Systeem | 4.27 tot 5.6 | n.v.t. | 50 combat-animaties (combo's, assassinations) als bron voor tijdelijke aanvallen; systeem zelf niet overnemen |
| [Hyper Outliner and Symbol System V5](https://www.fab.com/listings/640d4c6c-4142-419f-804e-91a8efd61e84) | Systeem | 5.0 tot 5.8 | n.v.t. | Omlijning van het gekozen doelwit en van aanvallers (fase 3-4) |
| [Parry Attack System](https://www.fab.com/listings/7c04e7a9-98ae-40d7-951c-e013ee0c2de5) | Systeem | 5.0 tot 5.6 | n.v.t. | Counters en finishers (fase 4); score 3,4 |
| [Ultimate Character](https://www.fab.com/listings/d00ce006-e6cc-4413-b7b7-bae0f70fc2cf) | Systeem | 4.20 tot 5.4 | n.v.t. | Lock-on camera en combo's; tot 5.4 |
| [Universal Camera](https://www.fab.com/listings/5a3a096c-787f-4cb5-9d1c-98d847ec5d76) | Systeem | 4.26 tot 5.6 | n.v.t. | Combatcamera: zoom bij takedowns, lock-on |
| [Did it hit - Trace Detection Plugin](https://www.fab.com/listings/2c6d8470-b6b9-43c8-b607-b9fce26d7df4) | Plugin | 4.25 tot 5.8 | n.v.t. | Hitdetectie (fase 2); C++ met bron, voor 5.9 zelf compileren |
| [NPC Optimizator](https://www.fab.com/listings/8ecf84fa-0b4e-4e00-a696-638e1ee7b6ec) | Plugin | 4.25 tot 5.7 | n.v.t. | Pas als veel vijanden de framerate drukken; eerst Animation Budget Allocator proberen |
| [Survivors Roguelike - Multiplayer Game Template](https://www.fab.com/listings/9662b194-6662-4a8b-b81a-b8506e28d413) | Template | 5.0 tot 5.8 | n.v.t. | Level-ups en upgrade-keuze als data; geen freeflow |

## Misschien (41)

| Pack | Soort | UE | VRAM | Waarvoor |
|---|---|---|---|---|
| [Ancient Golem](https://www.fab.com/library/assets/a094da38-9453-4221-8ed0-c27f649c5971) | Personage | onbekend | licht | Eindbaas-kandidaat bij fantasy-stijl; 60k verts |
| [Armored Stone Golem - Dark Fantasy Boss](https://www.fab.com/listings/e40713f0-ebea-4f4d-ad9b-b577db4432d5) | Personage | 5.1 tot 5.8 | midden (4K) | Eindbaas-kandidaat bij fantasy-stijl; Epic-skelet, geanimeerd, geen LODs |
| [Elf Arden - Stylized Elven Warrior](https://www.fab.com/listings/53b68688-f8c0-4bc3-8612-7dce8df63b87) | Personage | 4.18 tot 5.8 | zwaar (Nanite) | Gestileerde krijger; kandidaat-klasse bij een gestileerde stijl |
| [Fantasy Characters (Pack)](https://www.fab.com/listings/f5816915-86d9-4bef-b8f3-921408ae240b) | Personage | 4.18 tot 5.8 | licht | Fantasy-personages (deels Epic-skelet); alleen bij fantasy-stijl |
| [Goblin warrior. Modular](https://www.fab.com/listings/0c7313ce-2bf8-4987-848b-6b38dbc38ee5) | Personage | 4.27 tot 5.7 | midden (4K) | Fantasy-vijanden (6), Epic-skelet |
| [MetaHumans](https://www.fab.com/listings/0281d63e-71f7-4e07-a344-5fa721ac4d35) | Personage | 4.26 tot 5.7 | licht | Menselijk gezicht voor level 1; zwaar voor 4 GB |
| [Primitive Characters (Pack)](https://www.fab.com/listings/3ce14ea2-e944-46b1-afec-e10c50e7fa96) | Personage | 4.18 tot 5.8 | licht | Primitieve krijgers (tot 139k verts); alleen bij fantasy-stijl |
| [Skeleton Guard (Modular)](https://www.fab.com/listings/e6d40511-9e66-4fd9-be1c-7032099c0d75) | Personage | 4.18 tot 5.8 | midden (4K) | Fantasy-vijand; 112k tris |
| [Skeleton Knight Modular](https://www.fab.com/listings/fc3a309a-a3eb-46de-bebe-dcb40dc31e48) | Personage | 4.20 tot 5.7 | licht | Fantasy-vijand of ridder-tegenstander; Epic-skelet |
| [Stylized Character Kit: Casual 01](https://www.fab.com/library/assets/e72de6ae-c774-4db5-a1ed-55b0d124f069) | Personage | UE4 (2020) | licht | Modulaire slots (hoofd, torso, armen, benen) als testpop voor het onderdelen-systeem (fase 7) |
| [Stylized Fantasy Characters](https://www.fab.com/listings/4d1e4ac0-a02b-4a6b-8562-db759bc395c7) | Personage | 5.4 tot 5.7 | licht | Gestileerde fantasy-personages; alleen bij een gestileerde stijl |
| [Undead Pack](https://www.fab.com/listings/c25845ff-9f3f-49f8-a846-583ac91ca534) | Personage | 5.0 tot 5.7 | midden (4K) | Fantasy-vijanden met 65 animaties; Epic-skelet |
| [Windwalker Echo](https://www.fab.com/listings/36a9d7fb-6769-4e45-a0b3-950890da82c1) | Personage | 4.27 tot 5.2 | zwaar (8K) | Kandidaat voor de ninja: openen in 5.2, migreren, textures op 2K, hair cards |
| [Character Body FX Vol. 1](https://www.fab.com/listings/56cc477e-948c-45ce-95d5-d456d16037bc) | VFX | 4.27 tot 5.8 | licht | Magiër (Light Orbs, Crystals, Fire), baas-transformatie, klonen (Pixels); niet de robotmens |
| [Brutalist Architecture Office](https://www.fab.com/listings/d9fe96a1-12e0-441f-897d-87311d8fbaea) | Omgeving | 4.26 tot 5.9 | zwaar (Nanite) | Betonnen arena-look; Nanite, dus zwaar |
| [Clouds & Skies](https://www.fab.com/listings/f0d9a8bc-9f01-477e-a547-e4bc25075191) | Omgeving | 4.19 tot 5.9 | midden (4K) | Lichte skybox (wolken op meshes), past bij baked lighting |
| [Deep Elder Caves](https://www.fab.com/listings/1c5fb915-5e6e-483d-bfaa-d6813c130b47) | Omgeving | 4.17 tot 5.8 | midden (4K) | Grot-arena; LODs, meestal 4K |
| [Dragon Temple](https://www.fab.com/listings/c3ffed9e-6d8c-48c6-8c4f-af060d5e1e3b) | Omgeving | 5.1 tot 5.9 | zwaar (Nanite) | Eindbaas-arena bij fantasy-stijl; tot 381k vertices, geen LODs |
| [Modular Desert Town](https://www.fab.com/listings/bc2bc646-7382-455d-a56f-9e22b48575bb) | Omgeving | 5.0 tot 5.9 | midden (4K) | Lichte woestijnarena (108-2506 vertices) |
| [Modular Japanese Architecture Pack](https://www.fab.com/listings/ce2f58c7-2d54-4756-8cea-3597b1c8329c) | Omgeving | 4.18 tot 5.8 | zwaar (Nanite) | Dojo-arena voor ninja-levels; LODs aanwezig |
| [Modular Post Apocalyptic Desert Environment](https://www.fab.com/listings/be5ed72e-f542-41f4-b747-bdb343eef609) | Omgeving | 5.1 tot 5.8 | zwaar (Nanite) | Woestijn- of ruïne-arena voor latere levels; Nanite, dus zwaar |
| [Modular Sci-Fi village](https://www.fab.com/listings/19a89859-a7aa-4b53-a62c-a1d95c3b6e3b) | Omgeving | 4.19 tot 5.4 | licht | Sci-fi buitenarena; bomen tot 88k vertices |
| [Palace Hall](https://www.fab.com/listings/cdb046ae-b27a-45f9-86ab-1daf2327fd8b) | Omgeving | 4.19 tot 5.9 | licht | Paleiszaal voor de oude koning of de eindbaas; licht |
| [Safe House](https://www.fab.com/listings/0c106ab4-e1cd-40c2-8731-b7940e52b4b6) | Omgeving | 4.26 tot 5.7 | licht | Hub tussen runs (post-apocalyptisch onderkomen); LODs |
| [Shanty Town Slums](https://www.fab.com/listings/e48591fa-1233-4dd6-993b-23b18faf56f2) | Omgeving | 5.0 tot 5.6 | licht | Sloppenwijk-arena, past bij het gebroken begin |
| [Temple Of The Gods](https://www.fab.com/listings/5727bde4-38b6-48dc-8da1-2630c15ec07e) | Omgeving | 5.0 tot 5.9 | zwaar (Nanite) | Tempelhal voor de oude koning of een baas; Nanite |
| [Western Desert Town w/ Construction Tool](https://www.fab.com/listings/25801d3c-ff86-42d4-9b94-b6254b58a792) | Omgeving | 5.0 tot 5.8 | midden (4K) | Western-arena voor de gunslinger; LODs aanwezig |
| [High-Tech Pack 1](https://www.fab.com/listings/cbc64c25-a7d5-4fa2-bd63-0959cd45e0ec) | Props | 5.0 tot 5.6 | midden (4K) | Schermen, camera's, drone als decor in een lab-arena; Twinmotion, alleen voor Unreal |
| [EP Master Materials](https://www.fab.com/listings/81d10513-8e9b-4313-9d6e-3b7e973752fa) | Materiaal | 4.20 tot 5.9 | zwaar (Nanite) | Master materials als basis voor metaal en verf van het pak |
| [Stylized Materials Pack](https://www.fab.com/listings/bb829b8f-d04f-4a9f-881d-1225f45c452e) | Materiaal | 5.0 tot 5.3 | licht | Post-process voor een gestileerde look; Epic |
| [Advanced CRT TV - VCR - VHS Effects](https://www.fab.com/listings/9e92ed72-dd27-4079-a982-83bf2928034b) | Post-process | 4.19 tot 5.8 | licht | Glitch- en CRT-effect voor de HUD of schermen in de arena |
| [Art of Shader - Film And Special Effects](https://www.fab.com/listings/a494f18d-6db0-4b51-8525-bfeaf6efb749) | Post-process | 4.25 tot 5.9 | licht | 50 post-process-effecten, bv. HUD-blik op level 10 of schade-glitch |
| [Advanced Photo Mode](https://www.fab.com/listings/b955ab23-f61e-44a6-8554-e730bc3af7f5) | Systeem | 4.25 tot 5.8 | n.v.t. | Fotomodus, later |
| [Comic Book Cutscene](https://www.fab.com/listings/7dcad8dc-43ee-435c-b23a-b051e4e15592) | Systeem | 5.0 tot 5.9 | n.v.t. | Verhaal tussen levels in stripstijl (later) |
| [Dunpix Ultimate Weapon Customization + Futuristic Set](https://www.fab.com/listings/b4773e74-37b7-437f-a876-358a58ebd12e) | Systeem | 5.1 tot 5.6 | n.v.t. | Futuristische wapens voor de gunslinger; onderdelen-idee voor upgrades |
| [MetaHuman Plugin](https://www.fab.com/listings/055a6486-ad17-4590-aa1e-261d47f7f041) | Plugin | 5.0 tot 5.5 | n.v.t. | Mesh to MetaHuman: menselijk gezicht van de robotmens; zwaar voor 4 GB |
| [Stats & Achievements Integration](https://www.fab.com/listings/c7c895bc-d525-4bb0-b462-7e0a107052d0) | Plugin | 4.25 tot 5.8 | n.v.t. | Steam-achievements, later |
| [AnimGen Example](https://www.fab.com/listings/df37eb46-09bf-4604-9307-cdc39c769790) | Plugin | 5.8 | niet nagekeken | Epics voorbeeld bij de experimentele AnimGen-plugin: een spelerpersonage dat wandelt en met een pistool richt (opnieuw te trainen) en een NPC die in veel stijlen wandelt (voorgetraind). Kandidaat voor de gang per robotniveau; er zitten geen gevechten in. Code-plugin zonder build voor 5.9: Fab weigert de installatie (23 dec 2026). De AnimGen-plugin zelf zit wel in 5.9, zie [`specs/animatieplugins-proef.md`](specs/animatieplugins-proef.md) |
| [Sci-Fi Modular Hover Vehicles](https://www.fab.com/listings/41a20200-0cbe-485d-afba-7a10323cbead) | Voertuigen | 4.27 tot 5.4 | licht | Decor voor sci-fi-arena of ombouwen tot vliegende drone-vijand |
| [Unreal Learning Kit](https://www.fab.com/listings/1a2b1d97-bc88-4c3f-98b8-22369b5c3170) | Leerproject | 4.26 tot 5.4 | n.v.t. | Geanimeerd personage (tag Robotic), mobiel geoptimaliseerd; nakijken als testpop |
| [Modular Subway Tunnels](https://www.fab.com/listings/99cf1f16-23a4-4a61-9e66-bd86ccfa44c2) | Omgeving | 4.19 tot 5.8 | niet nagekeken | Ondergrondse arena uit modulaire stukken: tunnels, gangen, kamers, hermetische deuren, leidingen. Hangt af van de visuele stijl |

## Niet relevant (137)

| Pack | Soort | Waarom niet |
|---|---|---|
| [Adventure Character](https://www.fab.com/listings/deecb264-3b8e-47f1-b4a1-563865f5cd88) | Personage | Avonturier |
| [ASC Teuthisan](https://www.fab.com/listings/932b69b8-cc42-4586-be9b-d327d8195736) | Personage | Monster van 809k vertices; te zwaar |
| [City Sample Crowds](https://www.fab.com/listings/903037e9-e1ac-4f41-96e8-1683c6fa7ad4) | Personage | Stadsmenigten; Epic, alleen voor Unreal |
| [FOREST ANIMALS PACK](https://www.fab.com/listings/7097a489-67e6-47f7-a85d-55ad2674277a) | Personage | Bosdieren |
| [Pirate](https://www.fab.com/listings/28e5a659-25eb-4c9d-ba03-532a3b10c01b) | Personage | Piraat |
| [Stylized Fantasy Creatures Bundle](https://www.fab.com/listings/8e208ab4-667d-4a86-870a-f0c3e9b0e080) | Personage | Gestileerde dieren |
| [MoCap Online Free Animation Pack](https://www.fab.com/listings/64c53af0-dcb7-4483-9d65-5cbc84bd9a93) | Animaties | Alleen idles en wandelen; Jonas: niet gebruiken |
| [Celebrations All In One Bundle (VFX)](https://www.fab.com/listings/7917aa8f-1e38-44cc-90d7-9c69da3c87b4) | VFX | Feestdag-effecten; textures tot 16K |
| [[VP] Temples of Cambodia](https://www.fab.com/listings/9211e1d8-16e7-4429-a1b3-e4ceb02018ab) | Omgeving | Nanite |
| [Abandoned Cathedral](https://www.fab.com/listings/65a30aeb-8d8f-41c7-af2b-b1bc3db929c3) | Omgeving | Tot 3,37M polygonen per mesh; te zwaar |
| [Ancient Constructions and Platforms](https://www.fab.com/listings/96b9fca5-9bcd-4456-923c-3077ea4ac044) | Omgeving | Azteekse platformen |
| [Ancient Temple Ruins - Modular Environment](https://www.fab.com/listings/460311fc-fd70-4660-ac6f-1d5aac245f5c) | Omgeving | Volledig Nanite en Lumen; te zwaar |
| [Archviz Interior vol.3](https://www.fab.com/listings/6c2fd1c6-248f-4d98-b55d-70cc19b298a7) | Omgeving | Archviz |
| [Bank Building / Interior](https://www.fab.com/listings/c05d68b9-f099-4cc6-ae27-89a7a8be9a07) | Omgeving | Bank |
| [Big Office](https://www.fab.com/listings/b2dee859-c670-4d95-871b-4bfd54d57fd9) | Omgeving | Kantoor |
| [Cave Ruins](https://www.fab.com/listings/c437d905-5078-4e59-88ed-d585ef20050b) | Omgeving | Grotruïne |
| [City Environment Megapack vol 02](https://www.fab.com/listings/b46926e1-fe3c-4c20-83f0-8be8ee5e8de5) | Omgeving | Steden (1138 textures) |
| [City Sample Buildings](https://www.fab.com/listings/008fe959-5511-428e-93bd-f99b1179f6d5) | Omgeving | 8K-textures en Nanite |
| [CLOTHING AND SHOE STORES](https://www.fab.com/library/assets/c27d7c96-f90f-4e25-88cc-053776a047df) | Omgeving | Winkels |
| [Corals](https://www.fab.com/listings/d7c84b42-5cdf-41f3-8326-975910e06a1b) | Omgeving | Koralen |
| [Countryside: Windmills & Barns](https://www.fab.com/listings/d2921f94-205f-40ac-853f-403c0f4b2b7b) | Omgeving | Platteland |
| [Dreamscape: Stylized Environment Tower](https://www.fab.com/listings/c4e83f22-369a-4f5c-8f86-d53ccd716ae6) | Omgeving | Gestileerde open wereld |
| [Environments Bundle 6 Maps (Cyberpunk)](https://www.fab.com/listings/ab189c8c-d208-47e0-b9d2-196639815f33) | Omgeving | Cyberpunk-sfeer, maar tot 5M vertices en Nanite |
| [European Village](https://www.fab.com/listings/c31422c0-8980-47dd-a884-206d3eeada46) | Omgeving | Dorp |
| [Fantasy Bundle Environment Kit 3 in 1](https://www.fab.com/listings/3d336b6d-8a8b-4cc6-95d1-b46380855a05) | Omgeving | Fantasy-omgevingen |
| [Fantasy Interior Environment](https://www.fab.com/listings/90a2bb2b-7e0f-4e7a-9df6-508df7461c5c) | Omgeving | Bibliotheek |
| [Gaea (KitBash3D)](https://www.fab.com/listings/906d1e98-423a-4516-9715-c950adc88d6f) | Omgeving | 7,8M polygonen, geen LODs |
| [Greek Island](https://www.fab.com/listings/4c35232f-2c32-4db3-ad09-884af7ebf160) | Omgeving | Grieks eiland |
| [House On A Hill](https://www.fab.com/listings/92f85d39-8e3a-4241-a0d6-e636052b6618) | Omgeving | Gestileerd huis |
| [Isometric World : Sky Temple](https://www.fab.com/listings/57bff667-e233-43db-b8e0-d29b9fbdafde) | Omgeving | Isometrische tempel |
| [Ithris Cemetery](https://www.fab.com/listings/ee1872f9-1876-4fad-8f1b-b7bf1cd27abd) | Omgeving | Kerkhof |
| [Loft Office (Modular)](https://www.fab.com/listings/c06d2cad-0d69-4b0d-8f54-b670f7ab2b6c) | Omgeving | Kantoor-interieur |
| [Lookout Tower](https://www.fab.com/listings/3340d712-649b-4788-bfc1-8137c1db4afa) | Omgeving | Uitkijktoren |
| [Low Poly Town](https://www.fab.com/listings/33330547-e825-45b8-9aac-cfa0e8266eab) | Omgeving | Low-poly stad |
| [Low Poly Viking Top-Down Interiors](https://www.fab.com/listings/c6738085-bf6e-4320-9dce-04e92b2cae42) | Omgeving | Top-down |
| [Low Poly Viking World](https://www.fab.com/listings/08a8b02e-54ab-4fbf-ba29-f289e384963f) | Omgeving | Viking-wereld |
| [LUSH: Stylized Environment Set](https://www.fab.com/listings/e21be178-aab6-45cc-b8dc-77009236d5a1) | Omgeving | Gestileerde natuur |
| [MAE Oak Forest](https://www.fab.com/listings/21c3786d-bc4a-472f-bace-70e40b2f01dc) | Omgeving | Bos |
| [Medieval War Camp](https://www.fab.com/listings/b95f77f7-00d8-4264-b8b1-27aa945b6055) | Omgeving | Legerkamp |
| [Mediterranean Coast](https://www.fab.com/listings/778cd12e-d8bf-49aa-8ac8-e66d2f41ad6e) | Omgeving | Kust |
| [Mediterranean Rustic Interior](https://www.fab.com/listings/896520e3-ebf0-4a3c-a4ef-7aa0aa552cf8) | Omgeving | Interieur |
| [Military Airport](https://www.fab.com/listings/f2b46d19-096f-410c-a181-de69b0af3221) | Omgeving | Militaire luchthaven |
| [Modern House](https://www.fab.com/listings/68663fac-fd16-4c89-8592-ba9c6991c6ea) | Omgeving | Huis |
| [Modular Asian Medieval City](https://www.fab.com/listings/cebef7c2-a093-42e0-a3ce-dcd7c06317da) | Omgeving | Aziatische stad |
| [Modular Bakery Shop](https://www.fab.com/listings/5fba4db8-6ecd-48c4-b484-139dda439d5f) | Omgeving | Bakkerij-interieur |
| [Modular Building Set](https://www.fab.com/listings/474a0598-ed86-40b6-baa1-c801d96ef4ab) | Omgeving | Stadsgebouwen |
| [Modular Church/Cathedral](https://www.fab.com/listings/28a1f46f-9ca7-4a1d-8047-33181de0d0ad) | Omgeving | Kerk |
| [Modular Gothic Temple](https://www.fab.com/listings/ff09356c-6a85-4569-9974-c1e77a25e16e) | Omgeving | Gotische tempel |
| [Modular Gothic/Fantasy Environment](https://www.fab.com/listings/92987f7a-6ff7-4884-962b-4c41dddd4cc1) | Omgeving | Gotisch |
| [Modular Houses](https://www.fab.com/listings/16766851-c573-4b0b-97d6-889e09638d4a) | Omgeving | Middeleeuwse huizen |
| [Modular Medieval Town](https://www.fab.com/listings/7564ffa6-ab7b-4f1a-a551-0b7983cedc41) | Omgeving | Middeleeuwse stad |
| [Modular Medieval Town with Interior](https://www.fab.com/listings/9a10f51b-8844-45c9-89c5-7d4d43d75761) | Omgeving | Middeleeuwse stad |
| [Modular Sci-Fi Rocky Swampy Planet](https://www.fab.com/listings/9190e4a3-1f44-4715-a3a4-342846002b2c) | Omgeving | Nanite en 4K |
| [Modular Victorian House](https://www.fab.com/listings/b2760e03-30d9-42fb-be3f-857c21e3acc4) | Omgeving | Victoriaans huis |
| [Modular Viking Village](https://www.fab.com/listings/a72879ea-577a-4125-bde8-25fdd51060cf) | Omgeving | Vikingdorp |
| [Mountain (Ancient Mountain, Shrine)](https://www.fab.com/listings/05571320-3950-409f-a77f-e3ee4b36b5b5) | Omgeving | Berg |
| [Museum Environment Kit](https://www.fab.com/listings/32aca4d1-84c0-4ad9-950c-9dde7995dca8) | Omgeving | Museum |
| [OLD OFFICE Interior (MODULAR)](https://www.fab.com/library/assets/9ecbc0c1-3f22-48eb-aab2-9842f05471b3) | Omgeving | Oud kantoor |
| [Opera House Kit](https://www.fab.com/listings/69c389ae-15ad-4eb8-9424-4daba6f11027) | Omgeving | Operahuis |
| [Pirate Island](https://www.fab.com/listings/3074f764-da0c-4b18-8687-1c246fe361f4) | Omgeving | Piratenland |
| [Pirate Stilt Village Island Modular Pack](https://www.fab.com/listings/c267d4e2-deb0-46cf-a36f-7ac66e7758a2) | Omgeving | Piratendorp |
| [PLATFORMER - Stylized Cube World Vol.1](https://www.fab.com/listings/07924fb1-9117-4b6f-9d3e-ac4f0c91e615) | Omgeving | Platformer |
| [Procedural Biomes](https://www.fab.com/listings/4f985bab-2930-4cd9-b0a0-29c5fc2ec1f2) | Omgeving | Grote landschappen |
| [Science Fiction Valley Town](https://www.fab.com/listings/2e7272b6-6aea-4ab4-a478-112f0cac2635) | Omgeving | Open vallei met Nanite |
| [Scifi Jungle Biome](https://www.fab.com/listings/6997ac35-3f01-4915-9427-40ccb33babe6) | Omgeving | Open wereld met Nanite; te zwaar |
| [SICKA MANSION](https://www.fab.com/listings/a9141c51-b4f0-4260-a762-326446710d8a) | Omgeving | Victoriaans landhuis |
| [SimPoly Town](https://www.fab.com/listings/86ae3f9f-8893-4393-93d4-de934681b2a3) | Omgeving | Low-poly stad |
| [Stylized - Clay Forest Village Pack](https://www.fab.com/listings/d2b0d6d6-c154-4bad-a579-1d9a1befd28b) | Omgeving | Kleidorp |
| [Stylized - Dynamic Nature](https://www.fab.com/listings/02b51107-1836-4e46-a035-5f29702dda8e) | Omgeving | Gestileerde natuur |
| [Stylized - Nanite Dungeon Pack](https://www.fab.com/listings/4054be18-eaae-4a9b-b4e9-fd63fbc83ee9) | Omgeving | Tot 508k polygonen |
| [Stylized Landscape 5 Biomes](https://www.fab.com/listings/fbda9e5c-00fe-4667-a2df-5849182512c8) | Omgeving | Landschappen |
| [Stylized Modular Crystal Mine](https://www.fab.com/listings/fa9ea4d7-ab8c-498b-aab5-42af7c7cb8f2) | Omgeving | Gestileerde mijn |
| [Stylized Paris Street](https://www.fab.com/listings/abbaf1ea-b98b-4e96-8ee8-daeb241a1377) | Omgeving | Parijs |
| [Stylized winter city environment](https://www.fab.com/listings/bbd58268-82bc-40f0-a3d1-51c597d46173) | Omgeving | Gestileerde winterstad |
| [Sunset - Modular Medieval Brick Buildings](https://www.fab.com/listings/3b168493-061b-45fa-9693-0c7334a9b6c1) | Omgeving | Middeleeuwse gebouwen |
| [The Bazaar](https://www.fab.com/listings/cff79d2c-4b55-45a2-80fc-960193a6dfd4) | Omgeving | Bazaar |
| [Tokyo Stylized Environment](https://www.fab.com/listings/9eec7a8a-b17c-4b89-a0d9-369a6ed5ac8c) | Omgeving | Gestileerd Tokio |
| [Triplex House Villa](https://www.fab.com/listings/df99cbf6-8b73-42bf-a50e-8fa4244f8fa7) | Omgeving | Villa |
| [UCreate - Gothic Cathedral Asset Pack](https://www.fab.com/listings/aa08c781-83d6-493c-ac4c-48f177fb66a6) | Omgeving | Kathedraal |
| [Ultimate Farming](https://www.fab.com/listings/b0041daf-350c-44b3-a23c-c58254f1d59d) | Omgeving | Boerderij |
| [Underwater World](https://www.fab.com/listings/e2cdf1ba-c517-4b8e-b5ce-0828bbc44eab) | Omgeving | Onderwater |
| [Vegetation Vol 1 - Forest Automaterial](https://www.fab.com/listings/80d9e1a0-a756-43d3-b2f9-f82c5f94620c) | Omgeving | Bos en landschap |
| [Venice - fast building](https://www.fab.com/listings/a6123fc7-2fa6-4350-a9cf-503a71e5e991) | Omgeving | Venetië |
| [Vintage Room](https://www.fab.com/listings/881f6a80-ab70-4147-a513-55633fbd5f08) | Omgeving | Retro-interieur |
| [Vista Modern House Environment](https://www.fab.com/listings/4ecb37a3-3e25-4f5d-8078-1e9c0064669f) | Omgeving | Modern huis |
| [Watermills / Nature Environment](https://www.fab.com/listings/a2ab9a3c-4862-421a-8f58-47463695c6ba) | Omgeving | Natuur |
| [(Nanite) Medieval Food & Dining Kit](https://www.fab.com/listings/a694f62c-fe40-4227-b556-d9e17652e69e) | Props | Eten |
| [(Nanite) Medieval Village Kit](https://www.fab.com/listings/f9df4890-75d6-4f7e-a0b2-6774ba87c641) | Props | Dorp-props |
| [[Nanite] Medieval Harbor Kit](https://www.fab.com/listings/eac56686-c7c5-47a6-8a98-9bc8ad321643) | Props | Haven |
| [[Nanite] Medieval War Camp Kit](https://www.fab.com/listings/3cc08b13-9cb1-46a5-9bd2-47d743ee82b9) | Props | Tot 950k vertices |
| [Blacksmith Props](https://www.fab.com/listings/c027408e-d8b4-41ce-9939-0b937a8aa373) | Props | Smidse |
| [Grocery store props collection](https://www.fab.com/listings/309d1733-ed82-4b57-b3fc-70ec26dc0641) | Props | Supermarkt |
| [Halloween Pumpkins](https://www.fab.com/listings/ac69ab8c-c468-4db2-8fc2-45d69a3200c1) | Props | Pompoenen |
| [Hospitality Pack](https://www.fab.com/listings/41c42d68-9b1b-4692-92c3-a02f12e97a07) | Props | Horeca |
| [MEDA Furniture Pack](https://www.fab.com/listings/d37882c7-e3ab-4577-aeb5-a3d58817827e) | Props | Meubels |
| [Medieval Castle Kit](https://www.fab.com/listings/8da1c211-3eca-4c8e-93a3-22796f3b0b87) | Props | Kasteel-props |
| [Medieval Market & Shop Kit](https://www.fab.com/listings/2f726e37-8d89-4ef5-a205-48c37d943323) | Props | Markt |
| [Musical Pack 1](https://www.fab.com/listings/de07eb26-cd88-415b-9c5f-f80ef7b6fb63) | Props | Muziekinstrumenten |
| [Scanlabz Interior Volume 1](https://www.fab.com/listings/b1e63bea-3983-408f-ae3d-6788b2e33b5c) | Props | Interieur-props |
| [Sports Equipment Pack 1](https://www.fab.com/library/assets/30db8327-4691-4778-9058-dd6f25e2c402) | Props | Fitnesstoestellen; alleen voor Unreal |
| [Stylized Fantasy Pottery & Vessels](https://www.fab.com/listings/945147b9-e00a-4962-b5ea-be85d66dfed0) | Props | Gestileerde potten |
| [Ultimate Ship Package](https://www.fab.com/listings/cf6e51d6-4ccd-4cf4-8d34-ddb2500f6b8d) | Props | Schepen |
| [Wooden props environment pack](https://www.fab.com/listings/9abd498a-249f-44f9-871a-8fa35cdf0a2a) | Props | Middeleeuwse houten props |
| [Cartoon Water Shader](https://www.fab.com/listings/23869931-3e46-4c42-b541-9f6057f12d13) | Materiaal | Gestileerd water |
| [Rain - Water Drop - Flow Material & FX](https://www.fab.com/listings/d6acc01f-872b-4cf0-a599-a132a4f526f0) | Materiaal | Regen op oppervlakken |
| [Advanced Locomotion System V4](https://www.fab.com/listings/ef9651a4-fb55-4866-a2d9-1b38b028f9c7) | Systeem | Oud; botst met contextuele animaties |
| [Adventurer's Inventory Kit](https://www.fab.com/listings/9c88eecb-7907-4632-94cc-1e773a6722fb) | Systeem | Inventaris |
| [Defender: Animated Dialogue System](https://www.fab.com/listings/a1d1d4a5-e414-48f9-9302-5327286c1fb8) | Systeem | Dialogen |
| [Dynamic Volumetric Sky](https://www.fab.com/listings/42582516-7bd9-498c-8904-0bb871f846a3) | Systeem | Dynamische lucht; botst met baked lighting |
| [Gathering Resources - Advanced System](https://www.fab.com/listings/7e9ba7bc-f06f-4b1d-be0f-0775013dd3b8) | Systeem | Grondstoffen |
| [Interaction System](https://www.fab.com/listings/58d4e561-af8b-41e6-8797-22f40326ad51) | Systeem | Knoppen en deuren |
| [Newtonian Falling and Momentum Damage System](https://www.fab.com/listings/3a02cb1e-5f50-4adc-993e-216fc7351177) | Systeem | Valschade |
| [Open World RPG Toolkit](https://www.fab.com/listings/f135b7f8-d58d-4904-8d27-46f977321c27) | Systeem | Open-wereld-RPG |
| [Pawnshop System](https://www.fab.com/listings/f7909880-ea94-4c0a-b56a-e3ad736cef8e) | Systeem | Handel en inventaris |
| [Physical Interaction System](https://www.fab.com/listings/2365e7ba-5d8d-4f0e-904f-84ba15d23421) | Systeem | Deuren en lades |
| [Replicated Building System](https://www.fab.com/listings/d5b5645f-0da0-4125-addc-5027fb0a4d4e) | Systeem | Bouwen |
| [Replicated Grab System](https://www.fab.com/listings/a9d62d71-8976-4055-99f6-3eef67e9d1db) | Systeem | Oppakken |
| [Ultimate FPS Puzzle Kit](https://www.fab.com/library/assets/3a0f2595-3bb4-4a86-ad30-eaf3779041b5) | Systeem | First-person puzzels |
| [Advanced Flock System (Fish AI)](https://www.fab.com/listings/70626312-656b-4037-8e69-4cba921d04d4) | Plugin | Vissen |
| [Clouds Lighting System](https://www.fab.com/listings/c672c642-f081-4c21-b80d-d2333ca01010) | Plugin | Dynamische wolkenbelichting |
| [Crowd Simulation System Pro](https://www.fab.com/listings/6212ccdd-1352-44e8-a545-7646042f0887) | Plugin | Voetgangers, geen vechtende vijanden |
| [DLC in Blueprints](https://www.fab.com/listings/600aea4e-c67c-43a3-8312-c11f02df52fb) | Plugin | DLC-controle |
| [Landscaping](https://www.fab.com/library/assets/48fc2466-277b-487c-94b0-5c05a3ff40bb) | Plugin | GIS-landschappen; wordt niet meer onderhouden |
| [Line Of Sight. Dynamic mesh.](https://www.fab.com/listings/1111ac95-0e43-4b97-af03-2193e206d1be) | Plugin | Zichtkegel (stealth) |
| [MySQL and MariaDB Integration](https://www.fab.com/listings/1454a193-0e4b-49f9-a9af-591b37a0f18a) | Plugin | Database-koppeling |
| [Quest Editor Plugin](https://www.fab.com/listings/0fac6d97-ed85-4f38-86ae-bea5e828f045) | Plugin | Quests |
| [World Director NPC PRO](https://www.fab.com/listings/7ac4ef3c-ccfc-484a-aeec-5a672ff30130) | Plugin | Massale NPC-simulatie |
| [Advanced Asymmetrical Multiplayer Template](https://www.fab.com/listings/eefbe324-dcb6-43ff-a447-c41f016dbf17) | Template | Multiplayer-horror |
| [Moore's RPG Template](https://www.fab.com/listings/9a175ace-6bdf-4b84-8b47-755876cbe3e8) | Template | RPG |
| [Renovation simulator](https://www.fab.com/library/assets/6326bcbd-7412-4a0c-91e7-0d15d696ef39) | Template | Renovatiesimulator |
| [The Immersive Template](https://www.fab.com/listings/0d1d783c-811f-41bf-91c2-d309137cbd04) | Template | First-person template |
| [Stylized Truck Pack](https://www.fab.com/listings/a8cdd6a7-643e-4f7c-9287-dc4e5aaa4abd) | Voertuigen | Bestuurbare truck |
| [Control Rig Mannequin UE4](https://www.fab.com/listings/d22afd7b-a960-4e3f-99ad-49c3cb3e3ef1) | Leerproject | Oud (UE4) |
| [MetaHuman Lighting](https://www.fab.com/listings/52f008f2-bfd2-4db1-b9f5-94c5b1512b8a) | Leerproject | Belichtingsvoorbeelden |
| [Unreal Futures: Careers in Advertising](https://www.fab.com/listings/aad96195-19d6-445f-b227-ceea98b6ee57) | Leerproject | Cursusmateriaal reclame |
| [NPC Eyes Sight System PRO](https://www.fab.com/listings/6b54716a-dd21-414d-b78f-384068de14b7) | Plugin | Zicht voor NPC's met licht en schaduw, voor stealth. Het ontwerp heeft geen stealth, en de code-plugin heeft geen build voor 5.9 |
| [Toy Maker's Workshop Environment](https://www.fab.com/listings/c8189b81-15f5-466a-b70d-e0958b0f6209) | Omgeving | Rustieke speelgoedwerkplaats in hout |

## Bekeken, niet in de bibliotheek

Plugins die Jonas wilde toevoegen maar die niet in zijn bibliotheek staan. Verslag van de proef van 23 dec 2026: [`specs/animatieplugins-proef.md`](specs/animatieplugins-proef.md).

| Pack | Soort | UE | Prijs | Stand |
|---|---|---|---|---|
| [Cascadeur LiveLink](https://www.fab.com/listings/0a9ede1f-a442-49b8-9e29-fddc6992c803) | Plugin | 5.5 tot 5.8 | Gratis | Stuurt een animatie uit Cascadeur live naar Unreal. Nog geen build voor 5.9, en Live Link vraagt in Cascadeur zelf het betaalde Indie-plan. Jonas wacht voorlopig met Cascadeur (23 dec 2026) |
| [Root Motion Normalizer](https://www.fab.com/listings/aa6bc0ee-f7b1-4d94-9520-7c7bed1b9305) | Plugin | 5.8 | Gratis | Geeft animaties zonder root-bot (Mixamo) echte root motion. In België niet beschikbaar, valt af. De IK Retargeter van 5.9 en een Blender-script doen hetzelfde, getest op 23 dec 2026 |
