# Ontwerp: de gunslinger als freeflow op afstand

Roadmapfase 9 (Gunslinger), zie [`projectomschrijving.md`](../projectomschrijving.md#klassen). Dit is een ontwerp, nog geen bouwspec: de takenlijst wordt ingevuld als fase 9 begint. Vastgelegd op 19 dec 2026.

## Doel

Jonas (19 dec 2026): de gunslinger werkt zoals het dronken zwaard van The Fanatic in Phantom Blade Zero (The Fanatic's Broken Blade). De mechaniek is die van melee, maar de slagen komen aan op afstand.

Voor de speler betekent dat: de gunslinger vecht met dezelfde freeflow als de andere klassen. De stick kiest het doelwit, X en Y lopen door een combo met hetzelfde ritme en hetzelfde combovenster, en een ontwijking gaat over in een tegenaanval. Het verschil is dat hij niet naar de vijand toe warpt. Elke "slag" is een schot of een korte salvo, gespeeld als een slag met het hele lichaam (gun kata), en raakt de vijand waar die staat.

## Het voorbeeld: The Fanatic's Broken Blade

Wat het wapen in Phantom Blade Zero doet ([Mobalytics, build-gids](https://mobalytics.gg/gamebase/guides/phantom-blade-zero-drunken-master-build), nagekeken op 19 dec 2026):

- **Nuchter** vecht je gewoon van dichtbij met het zwaard.
- **Drinken** (de invoer ingedrukt houden duurt langer en geeft meer) maakt je **tipsy**: dezelfde zwaardaanvallen worden vliegende zwaardaanvallen op afstand. Drinken vult ook je hulpbron (Sha-Chi) aan. Drink je terwijl een vijand aanvalt, dan word je onderbroken.
- De vliegende aanvallen verliezen schade over grotere afstand. De beste plek is dus middelafstand, niet zo ver mogelijk weg.
- **Dronken** (een extra knop vanuit tipsy): de aanvallen worden sterker en je ontwijkt inkomende aanvallen vanzelf terwijl je blijft aanvallen. Daar staat tegenover dat je veel minder vrij beweegt en niet zelf kunt blokken.
- Vanuit dronken ontketen je een **versterkte salvo** van vliegende zwaarden die niet te blokken is. Die zet je terug op nuchter, en de cyclus begint opnieuw.

## Hoe dat vertaalt naar de gunslinger

### De kern (Jonas' keuze)

| Freeflow-melee | Gunslinger |
|---|---|
| De stick kiest het doelwit in een kegel | Hetzelfde, maar met een groter bereik (voorstel: tot 15 m) en een zichtlijn naar het doelwit |
| Motion Warping brengt het personage naar het doelwit | Geen verplaatsing naar het doelwit. De warp draait alleen het lichaam naar het doelwit, eventueel met een korte stap of glijbeweging als voetenwerk |
| Het raakvenster van de montage bepaalt wanneer de vuist raakt | Het raakvenster bepaalt wanneer het schot vertrekt. Het schot raakt meteen (hitscan), met een spoor als effect |
| De combo is een lijst stappen in `DA_Moveset_*` | Hetzelfde: een eigen `DA_Moveset_Gunslinger`, met X voor de lichte en Y voor de zware aanval (headshot) |
| Afstand en hoek kiezen de aanval | Hetzelfde. Van dichtbij een draai met een schot onder de arm door, van ver een gestrekte arm, een vijand achter je een schot over de schouder |
| Schade hangt af van de aanval | Schade hangt ook af van de afstand: vol tot middelafstand, daarna minder (voorstel: vol tot 8 m, de helft vanaf 15 m). Zoals bij het zwaard is middelafstand de beste plek |

Zijn zwakte blijft melee van dichtbij, zoals de projectomschrijving al zei. Staat een vijand vlak bij hem, dan speelt een kolfslag of een trap. Die doet weinig schade en dient om ruimte te maken.

### De cyclus: herladen in plaats van drinken

Het zwaard dankt zijn karakter aan de cyclus nuchter, tipsy, dronken en de salvo. **Beslist door Jonas (19 dec 2026): waar het zwaard drinkt om tipsy te worden, moet de gunslinger herladen.** Pas met kogels in het magazijn vecht hij op afstand. Ook overdrive en kogelstorm komen erbij (Jonas, 19 dec 2026), zodat de hele cyclus van het zwaard terugkomt:

| Phantom Blade Zero | Gunslinger | Wat de speler doet |
|---|---|---|
| Nuchter | **Leeg**: alleen kolfslagen en trappen van dichtbij | Ruimte maken en herladen |
| Drinken | **Herladen**: ingedrukt houden laadt meer kogels. Een vijand die aanvalt, onderbreekt het | Een veilige plek zoeken, zoals bij het drinken |
| Tipsy | **Geladen**: de freeflow op afstand uit de tabel hierboven. Elke aanval kost kogels | De gewone stand |
| Dronken | **Overdrive** (schouderknop, met een volle combo-teller of een vol magazijn): sterkere schoten, en hij ontwijkt inkomende aanvallen vanzelf terwijl hij schiet. Hij beweegt trager en kan niet zelf ontwijken | Een plek kiezen en daar vasthouden |
| Versterkte salvo | **Kogelstorm**: een salvo op alle doelwitten in de kegel, niet te ontwijken of te blokken. Het magazijn is daarna leeg | De afsluiter, daarna terug naar leeg |

Wat dit oplost:

- **De open vraag "hoe weert de gunslinger aanvallen af zonder counterknop?"** Buiten overdrive ontwijkt hij met A, en de ontwijking gaat over in een tegenschot (principe 4: ontwijken gaat over in een tegenaanval). In overdrive ontwijkt hij vanzelf. Een echte counterknop is dan niet nodig.
- **De upgrade "herlaad 1 kogel bij een dodge"** past er vanzelf in: ontwijken wordt een manier om geladen te blijven zonder te stoppen voor het herladen.
- **De combo-teller**: de kogelstorm kan de speciale schot-takedown (Y+B) zijn, of ernaast bestaan. Dat ligt nog open.

Zonder overdrive en kogelstorm blijft leeg, herladen en geladen over. Dat werkt al, maar het mist de afsluiter die het ritme van opbouwen en ontladen rond maakt.

## Toets aan de principes voor beweging en gevoel

| Principe | Bij de gunslinger |
|---|---|
| Vloeiendheid boven alles | Herladen, ontwijken en schieten lopen in elkaar over. Herladen kan midden in voetenwerk, het is geen stilstand |
| Geen idle tussen aanvallen | Elke schietanimatie eindigt in de doorzwaai van de arm, met het combovenster daar |
| Het hoofd draait naar de volgende tegenstander | Belangrijker dan bij melee: hoofd en vrije arm wijzen al naar het volgende doelwit terwijl het vorige schot nog loopt |
| De heupen zetten de slag in | De zware aanval (headshot) begint in de heupen, zoals een slag. Alleen de arm heffen en schieten is geen zware aanval |
| Ontwijken gaat over in een tegenaanval | De ontwijking eindigt in een schiethouding, met het tegenschot als eerste aanval |
| Handstralen vuren 30 cm voor contact | Hier geldt het andere uiterste: er is geen contact. Alleen de kolfslag van dichtbij raakt echt |
| Atletisch met korte versnellingen | Snelle draaien en uitvallen van de arm, rustiger stukken bij herladen |
| De camera komt dichterbij bij finishers | Bij de kogelstorm en de schot-takedown |

## Grens C++ en Blueprint (eerste schets)

| Onderdeel | C++ | Blueprint en assets |
|---|---|---|
| Logica en regels | Een aanval in de moveset krijgt een soort: melee of afstand. Voor afstand: alleen draaien in de warp, een schot (line trace) vanuit een socket in het raakvenster, een zichtlijncontrole en een pure, testbare functie voor schade over afstand. Magazijn, herladen en de toestanden van de cyclus als testbare logica in een eigen component naast `URRCombatComponent` | Geen |
| Haken | Delegates voor schot, herladen, leeg en toestandswissel, voor effecten en UI | Welk effect en geluid bij welk delegate hoort |
| Data en afstelling | Velden voor bereik, schadeverval en kogels per aanval in `FRRAttackDefinition` | `DA_Moveset_Gunslinger` met de echte waarden, montages met raak- en combovensters |
| Input en UI | Functies voor herladen, overdrive en kogelstorm | Input Actions, de magazijnweergave |

`URRCombatComponent` blijft vrij van alles wat alleen een Animation Blueprint kan, zodat het ook op UAF werkt. De combat-tests komen als scenario's in `RRCombatTestScene.cpp`, zodat ze op beide personages lopen.

## Bronnen

- **Fab-catalogus** ([`../fab-catalogus.md`](../fab-catalogus.md)): Dunpix Ultimate Weapon Customization + Futuristic Set voor de wapens, Western Desert Town als arena. Er staat geen pack met pistoolaanvallen in de bibliotheek.
- **Hulpmiddelen** ([`../hulpmiddelen.md`](../hulpmiddelen.md)): de Paragon-pistoolanimaties (gratis, grote download, vraagt Jonas' ja) en GunFu Pistol Attacks (te koop, vraagt Jonas' ja).
- **Eigen animaties**: eerst nakijken wat GASP aan wapenhoudingen heeft, daarna Kimodo voor de lichaamsbeweging van gun kata (het raakvenster en het schot voegt ons script toe, zoals bij de uitval van een stoot).
- **UE 5.9** ([`../referenties/ue-5-9-release-notes.md`](../referenties/ue-5-9-release-notes.md)): een socket als warp-punt en het warp-doel vastleggen bij het begin van het warp-venster helpen bij het draaien naar een bewegend doelwit. Niagara via Python voor de sporen.

## Taken

Nog niet ingevuld. Fase 9 komt na de uitbreiding met klonen en extra klassen (fase 8). Kan eerder als Jonas dat wil: de kern (melee of afstand per aanval in de moveset) is klein en hangt alleen van fase 3 af.

## Open vragen

- [x] Hoe komt hij in de stand op afstand? Door te herladen, in plaats van te drinken (Jonas, 19 dec 2026).
- [x] Komen overdrive (automatisch ontwijken, trager bewegen) en de kogelstorm er ook bij? Ja, de hele cyclus (Jonas, 19 dec 2026).
- [ ] Is de kogelstorm de speciale schot-takedown (Y+B), of komt die er los van?
- [ ] Hoe ver reikt hij en waar ligt de beste afstand? Voorstel: kegel tot 15 m, volle schade tot 8 m.
- [ ] Twee pistolen, een revolver, of iets futuristisch dat bij de robotwereld past?
- [ ] Wordt ook de gunslinger meer robot met elk level, of is dat alleen de robotmens? (Hangt samen met de bestaande open vraag over de robotmens als klasse.)
