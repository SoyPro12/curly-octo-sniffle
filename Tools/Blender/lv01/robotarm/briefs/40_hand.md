# Opdracht: 40_hand (hand, duim, drie vingers, afgebroken pink)

Bouw `parts/40_hand.py` volgens `parts.json` -> `40_hand`. Een knokige mechanische hand zonder handpalm: uit een smal dwarsblok vertrekken vier stangen naar de knokkels, en daaraan hangen vingers van korte roestige cilinders met tonvormige scharnieren, elk met een schroefkop opzij. Duim en drie vingers werken; van de pink is alleen een afgebroken stomp over. Beelden: `views/sheet_hand.png` (het belangrijkste), `views/voor.png`, `views/zij.png`.

Dit deel is anders dan de rest: **elk kootje is een eigen object aan zijn eigen bot.** Bouw een kootje in de segmentruimte van zijn bot (oorsprong in het gewricht, +X langs het bot, Z de scharnieras, +Y de palmkant) en zet het met `armkit.put(objs, bot)`. De lengte tot het volgende gewricht geeft `armkit.lengte(bot)`; voor een topkootje is dat de lengte tot de vingertop. De vingers staan in de bouwruimte licht gekromd, zoals in Manny's rustpose: dat komt vanzelf goed als je per bot bouwt. Wat aan de hand zelf vastzit (kogel, steel, handblok, duimsteun, middenhandstangen met hun wangen) hangt aan `hand_r`; bouw dat in `armkit.seg("hand_r")`. De plaats van elk middenhandbot en elke knokkel in het handsegment staat in `parts.json` -> `botten` -> `in_handsegment`.

Moet er zijn:
- polskogel r 0.012 om het polsgewricht en een steel r 0.006 van x 0.008 tot 0.022 (handsegment).
- handblok: x 0.022 tot 0.036, y -0.013 tot 0.004, z -0.030 tot 0.030, met gaten en twee draadbusjes op het achtervlak.
- duimsteun van het handblok naar het eerste duimgewricht, met twee wangen.
- vier middenhandstangen r 0.0045 van de oorsprong van `<vinger>_metacarpal_r` naar de oorsprong van `<vinger>_01_r`, elk eindigend in twee wangen (schijven r 0.0085 op z 0.0045 tot 0.0080 in de segmentruimte van `<vinger>_01_r`) met een pen r 0.0025.
- twaalf kootjes (duim, wijsvinger, middelvinger, ringvinger, elk drie): lip in de oorsprong (schijf r 0.0080, z -0.0038 tot 0.0038), platte hals tot x 0.0095, ronde schacht r 0.006 tot lengte - 0.0095, dan twee wangen om het volgende gewricht met pen en schroefkop. Het topkootje eindigt in een afgeronde top met een versleten rubber dop op de palmkant. De duim is 15 procent zwaarder (maten in het item).
- pinkstomp aan `pinky_01_r`: lip, hals, een afgebroken schacht tot x 0.016 met een rafelige breuk en een krom draadje. `pinky_02_r` en `pinky_03_r` krijgen niets.

Blijf vrij: binnen 0.022 van het polsgewricht alleen de kogel en de steel; de kom van de onderarm reikt tot X 0.5465. De vingers krommen naar +Y van hun segmentruimte tot een vuist (60, 80 en 55 graden verder dan rust): tussen de schachten van twee opeenvolgende kootjes mag aan de palmkant niets zitten dat dichtklapt. De hals is plat omdat de ronde schacht anders tussen de wangen klem zit.

Wat leest op een halve meter: de tonnetjes van de scharnieren met hun schroefkop, de open ruimte tussen de middenhandstangen, een vinger die net anders is dan zijn buur, de breuk van de pink. Wat faalt: vijf gelijke worstjes, scharnieren als bollen, een dichte handpalm.

Meld: aantallen (kootjes 12, middenhandstangen 4, scharnieren met pen 13, stomp 1), het aantal objecten per bot, de regel `[report]`, en de uitvoer van `tools/pose_check.py` met `POSES=bouw,hand_open,hand_greep,hand_vuist` op `--parts 40`.
