"""Fase 4 bekijken zonder dat iemand speelt: start Play in Editor, zet de speler bij de vijanden en bewaart schermafdrukken.

De tests zeggen dat de regels kloppen; dit script laat zien hoe het eruitziet. Het wijzigt en bewaart niets.

Wat het doet:
  1. Start Play in Editor in het level.
  2. Zet de speler op de begane grond, voor de drie vijanden, met de camera naar hen toe.
  3. Wacht tot een vijand aankondigt en bewaart dan een schermafdruk met de waarschuwing erop.
  4. Laat die eerste aanval landen en bewaart een schermafdruk rond de treffer.
  5. Countert de tweede aankondiging (ARRPlayerCharacter::DoCounter) en bewaart een schermafdruk van de counter.
  6. Stopt Play in Editor, schrijft een rapport en sluit de editor.

Draaien (met beeld, dus niet als commandlet en zonder -nullrhi; niet tegelijk met een build, een testrun of een
andere editor):

    UnrealEditor.exe <project> -ExecutePythonScript=<repo>/Tools/EditorScripts/fase4_kijken.py -unattended -nosplash -nosound

De schermafdrukken komen in Saved/Screenshots/WindowsEditor (de engine kiest de naam) en worden daarna gekopieerd naar
de map uit RR_KIJKEN_OUT (standaard Saved/Fase4Kijken), met het rapport rapport.json ernaast.
RR_KIJKEN_BLIJF=1 laat de editor open na afloop.

Een schermafdruk met de widget erop kan alleen via "Shot showui": die legt het hele editorvenster vast. HighResShot
toont alleen de scène, zonder UMG. LevelEditorSubsystem speelt altijd in de viewport van de editor, niet in een eigen
venster.

Eerste run (23 dec 2026, laptop): 55 s van start tot afsluiten, 54 beelden per seconde tijdens het gevecht.
"""

import glob
import json
import math
import os
import shutil
import time
import traceback

import unreal

LEVEL = "/Game/ThirdPerson/Lvl_ThirdPerson"
# Afstanden (cm) van het midden van de vijanden waarop de speler mag staan, van ver naar dichtbij: de eerste plek met
# de vloer op de hoogte van de vijanden wint.
PLAYER_DISTANCES = [700.0, 600.0, 500.0, 400.0]
# Hoogste verschil (cm) tussen de vloer onder de speler en die onder de vijanden.
MAX_FLOOR_DIFFERENCE = 5.0
CAMERA_PITCH = -12.0
# Seconden na het begin van een aankondiging waarop de schermafdruk van de waarschuwing genomen wordt.
WARNING_SHOT_DELAY = 0.3
# Seconden na het begin van de tweede aankondiging waarop de speler countert, en daarna tot de schermafdruk.
COUNTER_PRESS_DELAY = 0.35
COUNTER_SHOT_DELAY = 0.4
# Na zoveel seconden spelen stopt het script, wat er ook gebeurd is.
TIMEOUT = 60.0
# Tijd (s) tussen twee schermafdrukken: de engine verwerkt er één per frame en schrijft ze in de achtergrond weg.
SHOT_SPACING = 0.5

OUT_DIR = os.environ.get("RR_KIJKEN_OUT") or os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "Fase4Kijken"
)
SCREENSHOT_DIR = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "Screenshots", "WindowsEditor"
)
STAY_OPEN = os.environ.get("RR_KIJKEN_BLIJF") == "1"

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

# -ExecutePythonScript sluit de editor zodra het script terugkeert. Dit script werkt verder vanuit een callback per
# frame, dus de editor moet open blijven tot het klaar is. Met -unattended houdt de editor zich ook niet in als zijn
# venster niet vooraan staat (UEditorEngine::ShouldThrottleCPUUsage).
unreal.EditorPythonScripting.set_keep_python_script_alive(True)


class Watcher:
    def __init__(self):
        self.state = "load"
        self.clock = 0.0  # seconden sinds de start van het script
        self.state_since = 0.0
        self.play_start = None
        self.report = {"events": [], "shots": [], "problems": []}
        self.shots_before = set(glob.glob(os.path.join(SCREENSHOT_DIR, "*.png")))
        self.pending_shots = []  # (tijdstip, label)
        self.last_shot = -SHOT_SPACING
        self.warnings_seen = 0
        self.window_was_open = False
        self.warning_start = None
        self.counter_pressed_at = None
        self.health_at_start = None
        self.handle = None
        self.ticks_in_state = 0
        self.fight_ticks = 0
        self.fight_end = 0.0

    # --- hulpjes ---------------------------------------------------------------------------------------------------

    def log(self, text, **values):
        entry = {"t": round(self.clock, 2), "wat": text}
        entry.update(values)
        self.report["events"].append(entry)
        unreal.log(f"[fase4_kijken] {self.clock:6.2f} s  {text}  {values if values else ''}")

    def go(self, state):
        self.state = state
        self.state_since = self.clock
        self.ticks_in_state = 0

    def shot(self, label, delay=0.0):
        self.pending_shots.append((self.clock + delay, label))

    def world(self):
        return editor.get_game_world()

    def player(self):
        return unreal.GameplayStatics.get_player_pawn(self.world(), 0)

    def enemies(self):
        return list(unreal.GameplayStatics.get_all_actors_of_class(self.world(), unreal.RREnemyCharacter))

    @staticmethod
    def combat(actor):
        return actor.get_component_by_class(unreal.RRCombatComponent)

    @staticmethod
    def health(actor):
        component = actor.get_component_by_class(unreal.RRHealthComponent)
        return round(component.get_health(), 1) if component else None

    def floor_under(self, location):
        """Hoogte van de vloer onder een plek, of None."""
        start = unreal.Vector(location.x, location.y, location.z + 400.0)
        end = unreal.Vector(location.x, location.y, location.z - 1000.0)
        hit = unreal.SystemLibrary.line_trace_single(
            self.world(), start, end, unreal.TraceTypeQuery.ECC_VISIBILITY, False, self.enemies() + [self.player()],
            unreal.DrawDebugTrace.NONE, True,
        )
        if hit is None:
            return None
        values = hit.to_tuple()
        # to_tuple: (blocking_hit, initial_overlap, time, distance, location, impact_point, ...)
        return values[5].z if values[0] else None

    # --- de stappen ------------------------------------------------------------------------------------------------

    def place_player(self):
        player = self.player()
        enemies = self.enemies()
        if not enemies:
            raise RuntimeError("Geen vijanden in de spelwereld: draai fase4_assets.py")
        locations = [enemy.get_actor_location() for enemy in enemies]
        center = unreal.Vector(
            sum(location.x for location in locations) / len(locations),
            sum(location.y for location in locations) / len(locations),
            sum(location.z for location in locations) / len(locations),
        )
        enemy_floor = self.floor_under(center)
        start = player.get_actor_location()
        length = math.hypot(start.x - center.x, start.y - center.y)
        toward = unreal.Vector((start.x - center.x) / length, (start.y - center.y) / length, 0.0)
        half_height = player.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()
        for distance in PLAYER_DISTANCES:
            spot = center + toward * distance
            floor = self.floor_under(spot)
            if floor is None or enemy_floor is None or abs(floor - enemy_floor) > MAX_FLOOR_DIFFERENCE:
                continue
            location = unreal.Vector(spot.x, spot.y, floor + half_height + 2.0)
            player.set_actor_location(location, False, True)
            yaw = math.degrees(math.atan2(-toward.y, -toward.x))
            player.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), True)
            player.get_controller().set_control_rotation(unreal.Rotator(roll=0.0, pitch=CAMERA_PITCH, yaw=yaw))
            self.health_at_start = self.health(player)
            self.log(
                "speler geplaatst",
                afstand_tot_midden=distance,
                vloer=round(floor, 1),
                vloer_vijanden=round(enemy_floor, 1),
                vijanden=[[round(v, 0) for v in e.get_actor_location().to_tuple()] for e in enemies],
                speler=[round(v, 0) for v in location.to_tuple()],
                levenspunten=self.health_at_start,
            )
            return
        raise RuntimeError("Geen vlakke plek voor de speler bij de vijanden: pas PLAYER_DISTANCES aan")

    def watch_fight(self):
        player = self.player()
        open_enemies = [enemy for enemy in self.enemies() if self.combat(enemy) and self.combat(enemy).is_counter_window_open()]
        is_open = bool(open_enemies)
        if is_open and not self.window_was_open:
            self.warnings_seen += 1
            self.warning_start = self.clock
            enemy = open_enemies[0]
            widget = enemy.get_component_by_class(unreal.WidgetComponent)
            distance = (enemy.get_actor_location() - player.get_actor_location()).length()
            self.log(
                f"aankondiging {self.warnings_seen}",
                vijand=enemy.get_actor_label(),
                afstand=round(distance, 0),
                tegelijk_open=len(open_enemies),
                widget_zichtbaar=bool(widget and widget.is_visible()),
                widgetklasse=str(widget.get_editor_property("widget_class").get_name()) if widget and widget.get_editor_property("widget_class") else None,
            )
            if self.warnings_seen == 1:
                self.shot("waarschuwing", WARNING_SHOT_DELAY)
            if len(open_enemies) > 1:
                self.report["problems"].append(f"{len(open_enemies)} vijanden kondigen tegelijk aan op {self.clock:.2f} s")
        if not is_open and self.window_was_open:
            self.log(f"waarschuwing {self.warnings_seen} weg", duur=round(self.clock - self.warning_start, 2), levenspunten=self.health(player))
            if self.warnings_seen == 1:
                self.shot("na_de_waarschuwing", 0.1)
        self.window_was_open = is_open

        # De eerste aanval landt: schermafdruk zodra de levenspunten zakken.
        health = self.health(player)
        if self.health_at_start is not None and health is not None and health < self.health_at_start and "treffer" not in self.report:
            self.report["treffer"] = {"t": round(self.clock, 2), "levenspunten": health, "sinds_aankondiging": round(self.clock - (self.warning_start or self.clock), 2)}
            self.log("speler geraakt", levenspunten=health)
            self.shot("treffer", 0.05)

        # De tweede aankondiging: counteren.
        if self.warnings_seen >= 2 and is_open and self.counter_pressed_at is None and self.clock - self.warning_start >= COUNTER_PRESS_DELAY:
            before = [self.health(enemy) for enemy in self.enemies()]
            player.do_counter()
            self.counter_pressed_at = self.clock
            self.log("counter gedrukt", vijanden_voor=before, sinds_aankondiging=round(self.clock - self.warning_start, 2))
            self.shot("counter", COUNTER_SHOT_DELAY)
        if self.counter_pressed_at is not None and self.clock - self.counter_pressed_at > 2.0:
            self.log("na de counter", vijanden=[self.health(enemy) for enemy in self.enemies()], levenspunten=self.health(player))
            self.shot("na_de_counter")
            self.go("finish")

    def take_due_shots(self):
        if not self.pending_shots or self.clock - self.last_shot < SHOT_SPACING:
            return
        due = [item for item in self.pending_shots if item[0] <= self.clock]
        if not due:
            return
        item = min(due)
        self.pending_shots.remove(item)
        self.last_shot = self.clock
        unreal.SystemLibrary.execute_console_command(self.world(), "Shot showui")
        self.report["shots"].append({"t": round(self.clock, 2), "label": item[1]})
        self.log(f"schermafdruk {item[1]}")

    def collect_shots(self):
        os.makedirs(OUT_DIR, exist_ok=True)
        new_files = sorted(set(glob.glob(os.path.join(SCREENSHOT_DIR, "*.png"))) - self.shots_before, key=os.path.getmtime)
        for index, shot in enumerate(self.report["shots"]):
            if index >= len(new_files):
                self.report["problems"].append(f"Geen bestand voor schermafdruk {shot['label']}")
                continue
            target = os.path.join(OUT_DIR, f"{index + 1:02d}_{shot['label']}.png")
            shutil.copyfile(new_files[index], target)
            shot["bestand"] = target
        if self.play_start is not None and self.fight_ticks:
            self.report["beelden_per_seconde"] = round(self.fight_ticks / max(self.fight_end - self.play_start, 0.001), 1)
        with open(os.path.join(OUT_DIR, "rapport.json"), "w", encoding="utf-8") as handle:
            json.dump(self.report, handle, indent=2, ensure_ascii=False)

    # --- de lus ----------------------------------------------------------------------------------------------------

    def tick(self, delta):
        self.clock += delta
        self.ticks_in_state += 1
        try:
            self.step()
        except Exception:  # noqa: BLE001 - elke fout moet in het rapport en de editor moet sluiten
            self.report["problems"].append(traceback.format_exc())
            unreal.log_error(traceback.format_exc())
            self.go("stop_play" if self.state not in ("stop_play", "write", "quit", "done") else "quit")

    def step(self):
        if self.state == "load":
            # Een paar frames wachten tot de editor klaar is met opstarten.
            if self.ticks_in_state < 30:
                return
            current = editor.get_editor_world()
            if current is None or current.get_outermost().get_name() != LEVEL:
                if not level_editor.load_level(LEVEL):
                    raise RuntimeError(f"Kon {LEVEL} niet openen")
            self.go("start_play")
        elif self.state == "start_play":
            if self.ticks_in_state < 30:
                return
            level_editor.editor_request_begin_play()
            self.log("Play in Editor gevraagd")
            self.go("wait_world")
        elif self.state == "wait_world":
            if self.clock - self.state_since > 60.0:
                raise RuntimeError("Play in Editor startte niet binnen 60 s")
            if self.world() is None or self.player() is None or self.ticks_in_state < 60:
                return
            self.place_player()
            self.play_start = self.clock
            self.shot("vijanden", 1.0)
            self.go("fight")
        elif self.state == "fight":
            self.fight_ticks += 1
            self.fight_end = self.clock
            self.take_due_shots()
            self.watch_fight()
            if self.state == "fight" and self.clock - self.play_start > TIMEOUT:
                self.report["problems"].append(f"Na {TIMEOUT:.0f} s gestopt: {self.warnings_seen} aankondigingen gezien")
                self.go("finish")
        elif self.state == "finish":
            self.take_due_shots()
            if not self.pending_shots and self.clock - self.last_shot > 1.0:
                self.go("stop_play")
        elif self.state == "stop_play":
            if level_editor.is_in_play_in_editor():
                level_editor.editor_request_end_play()
            self.go("write")
        elif self.state == "write":
            # De schermafdrukken worden in de achtergrond geschreven: even wachten voor ze gekopieerd worden.
            if self.clock - self.state_since < 3.0 or level_editor.is_in_play_in_editor():
                return
            self.collect_shots()
            self.log("klaar", map=OUT_DIR)
            self.go("quit")
        elif self.state == "quit":
            self.go("done")
            unreal.unregister_slate_post_tick_callback(self.handle)
            if not STAY_OPEN:
                # De editor sluit nu zelf (EditorPythonExecuter).
                unreal.EditorPythonScripting.set_keep_python_script_alive(False)


watcher = Watcher()
watcher.handle = unreal.register_slate_post_tick_callback(watcher.tick)
unreal.log(f"[fase4_kijken] gestart om {time.strftime('%H:%M:%S')}; schermafdrukken naar {OUT_DIR}")
