"""Maakt de assets van de UAF-proef: een spelerspersonage dat Unreal Animation Framework gebruikt in plaats van de Animation Blueprint.

Draai dit in de Unreal Editor (Tools > Execute Python Script, of het Python-commando in de Output Log).
Het script is herhaalbaar: wat al bestaat, wordt bijgewerkt in plaats van opnieuw gemaakt.
Alles landt in /Game/UAFProef, los van de assets van de game. De map weggooien haalt de proef weer weg.

Wat het doet:
  1. Shared Variables SV_UAFProef: de invoervariabele Speed, die de spelcode elke frame zet.
  2. Anim tree AT_UAFProef: de blend space voor staan, wandelen en lopen (gestuurd door Speed),
     met daarboven een montageslot (DefaultSlot).
  3. UAF-systeem S_UAFProef: draait de anim tree elke frame en schrijft de pose naar de mesh.
  4. Blueprint BP_UAFProefCharacter: een kopie van BP_ThirdPersonCharacter met een UAF-component en een component
     dat de loopsnelheid doorgeeft. De Animation Blueprint van de mesh staat uit.

De C++-klasse van dat laatste component zit in de module RobotRogueliteUAFProef: bouw het project eerst.
"""

import unreal

FOLDER = "/Game/UAFProef"
SHARED_VARIABLES_NAME = "SV_UAFProef"
ANIM_TREE_NAME = "AT_UAFProef"
SYSTEM_NAME = "S_UAFProef"
CHARACTER_NAME = "BP_UAFProefCharacter"

SOURCE_CHARACTER = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
# Blend space van de template: as X is de looprichting, as Y de snelheid (0 tot 600 cm/s).
LOCOMOTION_BLEND_SPACE = "/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run"

# Moet gelijk zijn aan SpeedVariableName op het RRUAFProefLocomotionComponent.
SPEED_VARIABLE = "Speed"

# De slot waarin AM_Attack_01 speelt. Montages van de template gebruiken de standaardslot.
MONTAGE_SLOT = "DefaultSlot"

LOCOMOTION_NODE = "Locomotion"
SLOT_NODE = "MontageSlot"
RUN_NODE = "RunAnimNode_v2"
WRITE_NODE = "UAFWriteSystemOutput"
TICK_EVENT_NODE = "RigUnit_AnimNextPrePhysicsEvent"
UAF_COMPONENT_NAME = "UAF"
LOCOMOTION_COMPONENT_NAME = "UAFLocomotion"

asset_library = unreal.EditorAssetLibrary
COMPILED = unreal.AnimNextRigVMAssetState.COMPILED_WITH_SUCCESS


def load(path):
    asset = asset_library.load_asset(path)
    if asset is None:
        raise RuntimeError(f"Asset ontbreekt: {path}")
    return asset


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def setup_shared_variables():
    path = f"{FOLDER}/{SHARED_VARIABLES_NAME}"
    shared = asset_library.load_asset(path) if asset_library.does_asset_exist(path) else None
    if shared is None:
        shared = unreal.UAFRigVMAssetLibrary.create_asset(unreal.UAFSharedVariablesFactory.static_class(), SHARED_VARIABLES_NAME, FOLDER)
        require(shared is not None, f"Kon {path} niet maken")
        unreal.log(f"Gemaakt: {path}")

    # Scope Input: alleen zulke variabelen kan spelcode van buiten UAF zetten. Een anim tree mag ze zelf niet declareren.
    if SPEED_VARIABLE not in [str(variable.name) for variable in shared.get_variables()]:
        shared.add_variable(SPEED_VARIABLE, unreal.PropertyBagPropertyType.FLOAT, default_value="0.0", scope=unreal.UAFVariableScope.INPUT)

    shared.recompile_vm()
    require(shared.get_compilation_state() == COMPILED, f"{SHARED_VARIABLES_NAME} compileert niet")
    asset_library.save_loaded_asset(shared, only_if_is_dirty=False)
    return shared


def setup_anim_tree(shared):
    path = f"{FOLDER}/{ANIM_TREE_NAME}"
    tree = asset_library.load_asset(path) if asset_library.does_asset_exist(path) else None
    if tree is None:
        tree = unreal.UAFAnimTreeLibrary.create_anim_tree_asset(FOLDER, ANIM_TREE_NAME)
        require(tree is not None, f"Kon {path} niet maken")
        unreal.log(f"Gemaakt: {path}")

    controller = tree.get_anim_tree_controller()

    # Begin telkens met een lege boom, zodat het script herhaalbaar is.
    existing = controller.get_node_names()
    if existing:
        controller.remove_nodes(existing)

    blend_space = unreal.BindableObject()
    blend_space.set_editor_property("object_class", unreal.BlendSpace)
    blend_space.set_editor_property("constant_value", load(LOCOMOTION_BLEND_SPACE))
    locomotion = unreal.UAFBlendSpacePlayerNodeDesc()
    locomotion.set_editor_property("blend_space", blend_space)
    locomotion.set_editor_property("y_axis_sample_point", shared.make_variable_binding(SPEED_VARIABLE).get_value())
    slot = unreal.UAFMontageSlotNodeDesc()
    slot.set_editor_property("slot_name", MONTAGE_SLOT)

    controller.open_undo_bracket("UAF-proef: anim tree opbouwen")
    controller.add_node(locomotion, unreal.Vector2D(0, 0), LOCOMOTION_NODE)
    controller.add_node(slot, unreal.Vector2D(0, 0), SLOT_NODE)
    require(controller.add_link(f"{LOCOMOTION_NODE}.Pose", f"{SLOT_NODE}.Input"), "De blend space kon niet aan de montageslot gekoppeld worden")
    require(controller.set_output_pose(SLOT_NODE), "De montageslot kon niet de uitvoer van de boom worden")
    controller.close_undo_bracket()
    controller.layout_graph()

    require(controller.compile() and tree.get_compilation_state() == COMPILED, f"{ANIM_TREE_NAME} compileert niet")
    asset_library.save_loaded_asset(tree, only_if_is_dirty=False)
    return tree


def setup_system(tree, shared):
    path = f"{FOLDER}/{SYSTEM_NAME}"
    system = asset_library.load_asset(path) if asset_library.does_asset_exist(path) else None
    if system is None:
        system = unreal.UAFRigVMAssetLibrary.create_asset(unreal.UAFSystemFactory.static_class(), SYSTEM_NAME, FOLDER)
        require(system is not None, f"Kon {path} niet maken")
        unreal.log(f"Gemaakt: {path}")

    graph = system.get_default_model()
    controller = system.get_or_create_controller(graph)
    node_names = [node.get_name() for node in graph.get_nodes()]
    require(TICK_EVENT_NODE in node_names, f"{SYSTEM_NAME} heeft geen PrePhysics-event")

    unit_node = "/Script/RigVMDeveloper.RigVMUnitNode"
    if RUN_NODE not in node_names:
        controller.add_unit_node_of_class("/Script/UAFAnimNode.RigUnit_RunAnimNode_v2", unit_node, "Execute", unreal.Vector2D(300, 0), RUN_NODE)
    if WRITE_NODE not in node_names:
        controller.add_unit_node_of_class("/Script/UAF.RigUnit_UAFWriteSystemOutput", unit_node, "Execute", unreal.Vector2D(700, 0), WRITE_NODE)

    # De node draait de anim tree. Zijn pin krijgt de boom als tekst, zoals het details-paneel die bewaart.
    tree_node = unreal.UAFAnimTreeNodeDesc()
    tree_node.set_editor_property("anim_tree", tree)
    anim_node = unreal.UAFAnimNodeDescEx()
    anim_node.set_editor_property("base_node", tree_node)
    require(controller.set_pin_default_value(f"{RUN_NODE}.AnimNode", anim_node.export_text(), True, True, False), "De anim tree kon niet aan het systeem gekoppeld worden")

    # Elke frame, voor de physics: de boom draaien en de pose naar de mesh schrijven.
    controller.add_link(f"{TICK_EVENT_NODE}.ExecuteContext", f"{RUN_NODE}.ExecuteContext")
    controller.add_link(f"{RUN_NODE}.ExecuteContext", f"{WRITE_NODE}.ExecuteContext")
    controller.add_link(f"{RUN_NODE}.Result", f"{WRITE_NODE}.Value")

    # Het systeem moet het Shared Variables-asset zelf kennen. Zonder deze koppeling neemt UAF de snelheid wel aan,
    # maar leest de anim tree altijd de standaardwaarde.
    try:
        system.add_shared_variables(shared)
    except RuntimeError:
        pass  # De koppeling stond er al.

    system.recompile_vm()
    require(system.get_compilation_state() == COMPILED, f"{SYSTEM_NAME} compileert niet")
    asset_library.save_loaded_asset(system, only_if_is_dirty=False)
    return system


def ensure_component(blueprint, component_class, name):
    """Geeft het component van die klasse op de Blueprint terug, en voegt het toe als het ontbreekt."""
    subobjects = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)

    def find():
        handles = subobjects.k2_gather_subobject_data_for_blueprint(blueprint)
        for handle in handles:
            template = unreal.SubobjectDataBlueprintFunctionLibrary.get_associated_object(subobjects.k2_find_subobject_data_from_handle(handle))
            if isinstance(template, component_class):
                return template, handles
        return None, handles

    template, handles = find()
    if template is None:
        params = unreal.AddNewSubobjectParams()
        params.set_editor_property("parent_handle", handles[0])
        params.set_editor_property("new_class", component_class)
        params.set_editor_property("blueprint_context", blueprint)
        new_handle, fail_reason = subobjects.add_new_subobject(params)
        require(not str(fail_reason), f"Kon geen {component_class.__name__} toevoegen: {fail_reason}")
        subobjects.rename_subobject(new_handle, unreal.Text(name))
        template, _ = find()
    require(template is not None, f"{component_class.__name__} ontbreekt op het proefpersonage")
    return template


def setup_character(system, shared):
    path = f"{FOLDER}/{CHARACTER_NAME}"
    if not asset_library.does_asset_exist(path):
        require(asset_library.duplicate_asset(SOURCE_CHARACTER, path) is not None, f"Kon {SOURCE_CHARACTER} niet kopiëren naar {path}")
        unreal.log(f"Gemaakt: {path}")
    blueprint = load(path)

    require(hasattr(unreal, "RRUAFProefLocomotionComponent"), "De module RobotRogueliteUAFProef is niet geladen: bouw het project eerst")

    uaf_component = ensure_component(blueprint, unreal.UAFComponent, UAF_COMPONENT_NAME)

    # De component bewaart zijn systeem als instanced struct. Die struct is niet rechtstreeks in Python te maken,
    # dus hij komt binnen als tekst, in de vorm waarin de editor hem zelf wegschrijft.
    asset_data = unreal.InstancedStruct()
    asset_data.import_text(f"/Script/UAF.UAFSystemFactoryAsset_System(System=\"/Script/UAF.UAFSystem'{system.get_path_name()}'\")")
    uaf_component.set_editor_property("asset_data", asset_data)

    # Geeft de loopsnelheid door aan de variabele waar de blend space naar luistert.
    locomotion_component = ensure_component(blueprint, unreal.RRUAFProefLocomotionComponent, LOCOMOTION_COMPONENT_NAME)
    locomotion_component.set_editor_property("speed_variable_name", SPEED_VARIABLE)
    locomotion_component.set_editor_property("speed_variable_provider", shared)

    # UAF schrijft alleen naar een mesh waarvan de eigen animatie uit staat. De Animation Blueprint draait dan niet meer.
    defaults = unreal.get_default_object(blueprint.generated_class())
    defaults.get_editor_property("mesh").set_editor_property("enable_animation", False)

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    asset_library.save_loaded_asset(blueprint, only_if_is_dirty=False)
    return blueprint


def main():
    shared = setup_shared_variables()
    tree = setup_anim_tree(shared)
    system = setup_system(tree, shared)
    setup_character(system, shared)
    unreal.log("Assets van de UAF-proef staan klaar in " + FOLDER)


main()
