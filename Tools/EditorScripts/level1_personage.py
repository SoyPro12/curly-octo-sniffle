"""Zet het level 1-personage (de gebroken robotmens) in het project en laat het de bestaande animaties spelen.

Bron: `LV01-Tripo-Base-Rig.fbx`, dat Jonas op 18 dec 2026 met Tripo Studio maakte: 87 botten met de namen van de
UE5-mannequin, één mesh met één materiaal en vier ingebedde textures (4K), geen gezichtsvormen. Het bestand staat buiten
de repo, in Game references. Zoals Tripo het schrijft werkt het niet: het model is 1 m hoog, het rootbot krijgt in
Unreal schaal 100 en een draai, en het kijkt langs +X. Eerst Tools/Blender/lv01_ue_export.py draaien met de FBX als bron;
dat schrijft `SK_LV01.fbx` (180 cm, rootbot zonder schaal, kijkend langs +Y) en de vier textures naar een map, en die map
leest dit script (omgevingsvariabele RR_LV01_DIR).

Aanpak: de mannequin van de template blijft het personage dat animeert. Hij speelt de Animation Blueprint, de montages,
root motion, Motion Warping en de raakvensters zoals voorheen, maar is onzichtbaar. Het nieuwe personage hangt eraan en
neemt elke frame zijn pose over met een IK Retargeter (`Retarget Pose From Mesh`). Zo blijft de combat ongewijzigd en is
een ander uiterlijk per robotniveau later een andere mesh op dezelfde plek.

Wat het script maakt, onder /Game/Characters/Level1:
- SK_LV01 met eigen skelet en physics asset, de vier textures (op 2K voor de laptop) en MI_LV01 op M_Level1;
- IK_Mannequin en IK_LV01 (automatisch gekarakteriseerd) en RTG_Mannequin_To_LV01;
- ABP_LV01_Volger, waarvan het AnimGraph alleen de pose van de mannequin overneemt;
- BP_Level1Character, een kind van BP_ThirdPersonCharacter met het nieuwe personage zichtbaar.
De GameMode van de template krijgt BP_Level1Character als speler (RR_LV01_SET_GAMEMODE=0 laat dat achterwege).

Draaien zonder editorvenster (de editor mag het project niet open hebben):

    UnrealEditor-Cmd.exe <project> -run=pythonscript -script=<repo>/Tools/EditorScripts/level1_personage.py

Het script is herhaalbaar: wat al bestaat, wordt bijgewerkt in plaats van opnieuw gemaakt. Een verslag komt in
Saved/level1_personage.txt.
"""

import os
import stat

import unreal

SOURCE_DIR = os.environ.get(
    "RR_LV01_DIR", r"C:\Users\Gebruiker\Documents\ChatGPT\Game references\LV01-Tripo-Base-Rig")
SET_GAMEMODE = os.environ.get("RR_LV01_SET_GAMEMODE", "1") != "0"

FOLDER = "/Game/Characters/Level1"
TEX_FOLDER = FOLDER + "/Textures"
MESH = FOLDER + "/SK_LV01"
MASTER_MATERIAL = FOLDER + "/M_Level1"
MATERIAL_INSTANCE = FOLDER + "/MI_LV01"
IK_SOURCE = FOLDER + "/IK_Mannequin"
IK_TARGET = FOLDER + "/IK_LV01"
RETARGETER = FOLDER + "/RTG_Mannequin_To_LV01"
FOLLOWER_ABP = FOLDER + "/ABP_LV01_Volger"
CHARACTER = FOLDER + "/BP_Level1Character"

PLAYER_BLUEPRINT = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
DRIVER_MESH = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
GAMEMODE_BLUEPRINT = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode"
FOLLOWER_COMPONENT = "Level1Mesh"

# Textures: bestandsnaam, assetnaam, sRGB, compressie. De laptop heeft 4 GB videogeheugen: alles op 2K.
TEXTURES = [
    ("LV01-Tripo-Base-Rig_basecolor.jpg", "T_LV01_BaseColor", True, unreal.TextureCompressionSettings.TC_DEFAULT),
    ("LV01-Tripo-Base-Rig_metallic.jpg", "T_LV01_Metallic", False, unreal.TextureCompressionSettings.TC_GRAYSCALE),
    ("LV01-Tripo-Base-Rig_roughness.jpg", "T_LV01_Roughness", False, unreal.TextureCompressionSettings.TC_GRAYSCALE),
    ("LV01-Tripo-Base-Rig_normal.jpg", "T_LV01_Normal", False, unreal.TextureCompressionSettings.TC_NORMALMAP),
]
# Tripo schrijft zijn normal map zoals glTF en Blender hem lezen (OpenGL, groen omhoog). Unreal verwacht DirectX.
FLIP_NORMAL_GREEN = True

# Assets van het vorige model (pakket LV01-UE van 17 dec): het script ruimt ze op zodra niets er nog naar verwijst.
OLD_FOLLOWER_ABP = FOLDER + "/ABP_LV01_lo_Volger"
OLD_ASSETS = [
    OLD_FOLLOWER_ABP,
    FOLDER + "/SK_LV01_lo", FOLDER + "/SK_LV01_lo_Skeleton", FOLDER + "/SK_LV01_lo_PhysicsAsset",
    FOLDER + "/MI_LV01_lo", TEX_FOLDER + "/T_LV01_lo_BaseColor", TEX_FOLDER + "/T_LV01_lo_Metallic",
    TEX_FOLDER + "/T_LV01_lo_Roughness", TEX_FOLDER + "/T_LV01_lo_Normal",
]
MAX_TEXTURE_SIZE = 2048

report = []
saved = []


def log(*parts):
    line = " ".join(str(p) for p in parts)
    report.append(line)
    unreal.log(f"[level1] {line}")


def write_report():
    path = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
                        "level1_personage.txt")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(report) + "\n")


def make_writable(package_name):
    """Git LFS zet .uasset na een commit op alleen-lezen (lockable). Bewaren faalt dan."""
    content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    for extension in (".uasset", ".umap"):
        path = os.path.join(content_dir, package_name[len("/Game/"):] + extension)
        if os.path.exists(path):
            os.chmod(path, os.stat(path).st_mode | stat.S_IWRITE)


def save(asset):
    package = asset.get_outermost().get_name()
    make_writable(package)
    if not unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError(f"Bewaren mislukt: {package}")
    saved.append(package)


def load(path):
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if asset is None:
        raise RuntimeError(f"Asset ontbreekt: {path}")
    return asset


def exists(path):
    return unreal.EditorAssetLibrary.does_asset_exist(path)


def import_file(filename, destination, name, options=None):
    task = unreal.AssetImportTask()
    task.filename = os.path.join(SOURCE_DIR, filename)
    task.destination_path = destination
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = False
    if options is not None:
        task.options = options
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    paths = list(task.imported_object_paths)
    log("import", filename, "->", paths)
    return paths


# ---------------------------------------------------------------- mesh


def import_mesh():
    # Deze opties zijn EditAnywhere maar niet allemaal BlueprintReadWrite: zet ze met set_editor_property.
    options = unreal.FbxImportUI()
    options.set_editor_properties({
        "import_mesh": True,
        "import_as_skeletal": True,
        "mesh_type_to_import": unreal.FBXImportType.FBXIT_SKELETAL_MESH,
        "import_animations": False,
        "import_materials": False,
        "import_textures": False,
        "create_physics_asset": True,
    })
    data = options.get_editor_property("skeletal_mesh_import_data")
    data.set_editor_properties({
        "import_morph_targets": True,
        # Bij een herimport krijgt ook het skelet de referentiepose van de nieuwe FBX.
        "update_skeleton_reference_pose": True,
        "convert_scene": True,
        "import_uniform_scale": 1.0,
    })
    options.set_editor_property("skeletal_mesh_import_data", data)
    subsystem = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    import_file("SK_LV01.fbx", FOLDER, "SK_LV01", options)

    mesh = load(MESH)
    root = subsystem.get_reference_pose_bone_transform(mesh, "root")
    log("rootbot", root)
    if abs(root.scale3d.x - 1.0) > 0.01:
        raise RuntimeError("Het rootbot heeft schaal %.2f: exporteer de FBX eerst met Tools/Blender/lv01_ue_export.py"
                           % root.scale3d.x)
    skeleton = mesh.get_editor_property("skeleton")
    subsystem = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    bones = list(subsystem.list_bones(mesh)) if hasattr(subsystem, "list_bones") else []
    morphs = list(mesh.get_all_morph_target_names())
    bounds = mesh.get_bounds()
    log("mesh", mesh.get_path_name(), "skelet", skeleton.get_path_name() if skeleton else None)
    log("botten", len(bones), "morphs", len(morphs), sorted(str(m) for m in morphs))
    log("bounds origin", bounds.origin, "extent", bounds.box_extent)
    physics = mesh.get_editor_property("physics_asset")
    if physics is None:
        # De mannequin draagt de botsingen; deze physics asset is er voor ragdoll en een latere hitreactie.
        try:
            unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).create_physics_asset(mesh)
        except Exception as error:
            log("physics asset maken mislukt", repr(error))
        physics = mesh.get_editor_property("physics_asset")
    log("physics", physics.get_path_name() if physics else None)
    # Het skelet en de physics asset zijn eigen pakketten: ook bewaren, anders verwijst de mesh naar niets.
    save(skeleton)
    if physics is not None:
        save(physics)
    return mesh


# ---------------------------------------------------------------- textures en materiaal


def import_textures():
    textures = {}
    for filename, name, srgb, compression in TEXTURES:
        import_file(filename, TEX_FOLDER, name)
        texture = load(f"{TEX_FOLDER}/{name}")
        texture.set_editor_property("srgb", srgb)
        texture.set_editor_property("compression_settings", compression)
        texture.set_editor_property("max_texture_size", MAX_TEXTURE_SIZE)
        if compression == unreal.TextureCompressionSettings.TC_NORMALMAP:
            texture.set_editor_property("flip_green_channel", FLIP_NORMAL_GREEN)
            texture.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP)
        else:
            texture.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
        save(texture)
        textures[name] = texture
        log("texture", name, "srgb", srgb, "compressie", compression)
    return textures


def build_master_material(textures):
    lib = unreal.MaterialEditingLibrary
    if exists(MASTER_MATERIAL):
        material = load(MASTER_MATERIAL)
        lib.delete_all_material_expressions(material)
    else:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "M_Level1", FOLDER, unreal.Material, unreal.MaterialFactoryNew())

    def sampler(name, x, y, sampler_type):
        node = lib.create_material_expression(material, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
        node.set_editor_property("parameter_name", name)
        # Een standaardtexture die bij het samplertype past. Met die van de engine (een kleurtexture) compileert een
        # Normal- of Grayscale-sampler niet, en toont het spel het rastermateriaal.
        node.set_editor_property("texture", textures["T_LV01_" + name])
        node.set_editor_property("sampler_type", sampler_type)
        return node

    base = sampler("BaseColor", -600, -300, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    metal = sampler("Metallic", -600, 0, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    rough = sampler("Roughness", -600, 250, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    normal = sampler("Normal", -600, 500, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    lib.connect_material_property(base, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    lib.connect_material_property(metal, "R", unreal.MaterialProperty.MP_METALLIC)
    lib.connect_material_property(rough, "R", unreal.MaterialProperty.MP_ROUGHNESS)
    lib.connect_material_property(normal, "RGB", unreal.MaterialProperty.MP_NORMAL)
    material.set_editor_property("used_with_skeletal_mesh", True)
    material.set_editor_property("used_with_morph_targets", True)
    lib.recompile_material(material)
    save(material)
    log("mastermateriaal", lib.get_statistics(material))
    return material


def build_material_instance(master, textures):
    lib = unreal.MaterialEditingLibrary
    if exists(MATERIAL_INSTANCE):
        instance = load(MATERIAL_INSTANCE)
    else:
        instance = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "MI_LV01", FOLDER, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    lib.set_material_instance_parent(instance, master)
    for parameter, name in (("BaseColor", "T_LV01_BaseColor"), ("Metallic", "T_LV01_Metallic"),
                            ("Roughness", "T_LV01_Roughness"), ("Normal", "T_LV01_Normal")):
        lib.set_material_instance_texture_parameter_value(instance, parameter, textures[name])
    lib.update_material_instance(instance)
    save(instance)
    return instance


def assign_material(mesh, instance):
    materials = mesh.get_editor_property("materials")
    log("materiaalslots", len(materials), [str(m.material_slot_name) for m in materials])
    # De elementen van de lijst zijn kopieën: bouw een nieuwe lijst en zet die terug.
    updated = []
    for slot in materials:
        slot.set_editor_property("material_interface", instance)
        updated.append(slot)
    mesh.set_editor_property("materials", updated)
    save(mesh)
    assigned = [m.material_interface.get_path_name() if m.material_interface else None
                for m in mesh.get_editor_property("materials")]
    log("materiaal op de mesh", assigned)
    if any(path != instance.get_path_name() for path in assigned):
        raise RuntimeError(f"materiaal niet toegewezen: {assigned}")


# ---------------------------------------------------------------- retarget


def make_ik_rig(path, mesh):
    folder, name = path.rsplit("/", 1)
    rig = load(path) if exists(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, folder, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    controller = unreal.IKRigController.get_controller(rig)
    controller.set_skeletal_mesh(mesh)
    controller.apply_auto_generated_retarget_definition()
    try:
        controller.apply_auto_fbik()
    except Exception as error:  # alleen nodig voor IK-chains; de FK-retarget werkt zonder
        log("auto FBIK mislukt voor", name, repr(error))
    try:
        log("karakterisering", name, controller.get_characterization_report())
    except Exception:
        pass
    chains = controller.get_retarget_chains()
    log("ik rig", name, "root", controller.get_retarget_root(), "chains", len(chains),
        [str(c.get_editor_property("chain_name")) for c in chains])
    save(rig)
    return rig


def make_retargeter(source_rig, target_rig, source_mesh, target_mesh):
    folder, name = RETARGETER.rsplit("/", 1)
    retargeter = load(RETARGETER) if exists(RETARGETER) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, folder, unreal.IKRetargeter, unreal.IKRetargetFactory())
    controller = unreal.IKRetargeterController.get_controller(retargeter)
    controller.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, source_rig)
    controller.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, target_rig)
    try:
        controller.set_preview_mesh(unreal.RetargetSourceOrTarget.SOURCE, source_mesh)
        controller.set_preview_mesh(unreal.RetargetSourceOrTarget.TARGET, target_mesh)
    except Exception as error:  # alleen voor de preview in de editor
        log("preview mesh niet gezet", repr(error))
    if controller.get_num_retarget_ops() == 0:
        controller.add_default_ops()
    controller.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.TARGET, target_rig)
    controller.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.SOURCE, source_rig)
    controller.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    # De retargetpose van het doel draait zijn botten naar de pose van de bron (A-pose tegen T-pose).
    controller.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET)
    try:
        log("retargeter ops", [str(controller.get_op_name(i)) for i in range(controller.get_num_retarget_ops())])
        log("chain map", controller.get_chain_map())
    except Exception as error:
        log("retargeter niet volledig leesbaar", repr(error))
    save(retargeter)
    return retargeter


# ---------------------------------------------------------------- volg-Animation Blueprint


def dsl():
    return unreal.get_default_object(unreal.AnimBlueprintDslToolset)


def make_follower_abp(target_mesh, retargeter):
    folder, name = FOLLOWER_ABP.rsplit("/", 1)
    skeleton = target_mesh.get_editor_property("skeleton")
    old = load(FOLLOWER_ABP) if exists(FOLLOWER_ABP) else None
    old_skeleton = old.get_editor_property("target_skeleton") if old else None
    if old and (old_skeleton is None or old_skeleton.get_path_name() != skeleton.get_path_name()):
        # Een Animation Blueprint hoort bij één skelet: voor een nieuw model komt er een nieuwe.
        log("volg-ABP hoort bij een ander skelet: opnieuw maken")
        # Wissen lukt niet zolang BP_Level1Character hem gebruikt: zet hem opzij, remove_old_assets ruimt hem op.
        make_writable(FOLLOWER_ABP)
        if exists(OLD_FOLLOWER_ABP):
            make_writable(OLD_FOLLOWER_ABP)
            unreal.EditorAssetLibrary.delete_asset(OLD_FOLLOWER_ABP)
        if not unreal.EditorAssetLibrary.rename_asset(FOLLOWER_ABP, OLD_FOLLOWER_ABP):
            raise RuntimeError("De oude volg-ABP kon niet opzij")
        saved.append(OLD_FOLLOWER_ABP)
    if exists(FOLLOWER_ABP):
        abp = load(FOLLOWER_ABP)
    else:
        factory = unreal.AnimBlueprintFactory()
        factory.set_editor_property("target_skeleton", target_mesh.get_editor_property("skeleton"))
        factory.set_editor_property("preview_skeletal_mesh", target_mesh)
        factory.set_editor_property("parent_class", unreal.AnimInstance)
        abp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.AnimBlueprint, factory)
    abp_skeleton = abp.get_editor_property("target_skeleton")
    log("volg-ABP skelet", abp_skeleton.get_path_name() if abp_skeleton else None, "mesh skelet", skeleton.get_path_name())
    if abp_skeleton is None or abp_skeleton.get_path_name() != skeleton.get_path_name():
        raise RuntimeError("De volg-ABP hoort niet bij het skelet van %s" % target_mesh.get_path_name())
    asset_path = abp.get_path_name()
    log("schema", dsl().call_method("Schema", (asset_path, "RetargetPoseFromMesh")))
    text = (
        "(animgraph `AnimGraph`\n"
        "  (bind Volg (`RetargetPoseFromMesh`"
        f" :`IKRetargeterAsset` \"{retargeter.get_path_name()}\"))\n"
        "  (bind Uit (`Root` :`Result` Volg)))\n"
    )
    result = dsl().call_method("Write", (asset_path, text))
    log("dsl write", result)
    read_back = str(dsl().call_method("Read", (asset_path,)))
    log("dsl read", read_back)
    if "RetargetPoseFromMesh" not in read_back:
        raise RuntimeError("Het AnimGraph van de volg-ABP heeft geen Retarget Pose From Mesh")
    unreal.BlueprintEditorLibrary.compile_blueprint(abp)
    save(abp)
    return abp


# ---------------------------------------------------------------- personage


def make_character(target_mesh, follower_abp):
    parent = load(PLAYER_BLUEPRINT)
    folder, name = CHARACTER.rsplit("/", 1)
    if exists(CHARACTER):
        blueprint = load(CHARACTER)
    else:
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", parent.generated_class())
        blueprint = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Blueprint, factory)

    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
    by_name = {}
    for handle in handles:
        data = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(handle)
        by_name[str(unreal.SubobjectDataBlueprintFunctionLibrary.get_variable_name(data))] = handle
    log("componenten", sorted(by_name))

    if FOLLOWER_COMPONENT not in by_name:
        params = unreal.AddNewSubobjectParams()
        params.parent_handle = by_name["CharacterMesh0"] if "CharacterMesh0" in by_name else by_name["Mesh"]
        params.new_class = unreal.SkeletalMeshComponent
        params.blueprint_context = blueprint
        handle, reason = subsystem.add_new_subobject(params)
        if not unreal.SubobjectDataBlueprintFunctionLibrary.is_handle_valid(handle):
            raise RuntimeError(f"Component toevoegen mislukt: {reason}")
        subsystem.rename_subobject(handle, unreal.Text(FOLLOWER_COMPONENT))
        by_name[FOLLOWER_COMPONENT] = handle

    data = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(by_name[FOLLOWER_COMPONENT])
    follower = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
    follower.set_editor_property("skeletal_mesh_asset", target_mesh)
    follower.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
    follower.set_editor_property("anim_class", follower_abp.generated_class())
    follower.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
    follower.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
    follower.set_collision_profile_name("NoCollision")
    follower.set_editor_property("generate_overlap_events", False)

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    # De mannequin blijft animeren (montages, root motion, notifies, raakvensters) maar is niet te zien.
    cdo = unreal.get_default_object(blueprint.generated_class())
    driver = cdo.get_editor_property("mesh")
    driver.set_editor_property("hidden_in_game", True)
    driver.set_editor_property("visibility_based_anim_tick_option",
                               unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    driver.set_editor_property("cast_shadow", False)
    driver.modify()
    save(blueprint)
    log("personage", blueprint.get_path_name(), "driver", driver.get_editor_property("skeletal_mesh_asset"))
    return blueprint


def set_driver_mesh():
    """De speler animeert de mannelijke mannequin (Manny), niet Quinn uit de template: op Manny zijn de GASP-animaties
    geretarget en staan de poppen, en hij heeft de bouw van het personage."""
    player = load(PLAYER_BLUEPRINT)
    driver = unreal.get_default_object(player.generated_class()).get_editor_property("mesh")
    before = driver.get_editor_property("skeletal_mesh_asset")
    manny = load(DRIVER_MESH)
    if before != manny:
        driver.set_editor_property("skeletal_mesh_asset", manny)
        driver.modify()
        unreal.BlueprintEditorLibrary.compile_blueprint(player)
        save(player)
    log("mannequin van de speler", before.get_path_name() if before else None, "->", manny.get_path_name())
    return manny


def set_gamemode(character):
    gamemode = load(GAMEMODE_BLUEPRINT)
    cdo = unreal.get_default_object(gamemode.generated_class())
    before = cdo.get_editor_property("default_pawn_class")
    cdo.set_editor_property("default_pawn_class", character.generated_class())
    cdo.modify()
    save(gamemode)
    log("gamemode", "speler was", before, "is nu", character.generated_class())


def main():
    log("bron", SOURCE_DIR)
    mesh = import_mesh()
    textures = import_textures()
    master = build_master_material(textures)
    instance = build_material_instance(master, textures)
    assign_material(mesh, instance)

    driver_mesh = set_driver_mesh()

    source_rig = make_ik_rig(IK_SOURCE, driver_mesh)
    target_rig = make_ik_rig(IK_TARGET, mesh)
    retargeter = make_retargeter(source_rig, target_rig, driver_mesh, mesh)
    follower_abp = make_follower_abp(mesh, retargeter)
    character = make_character(mesh, follower_abp)
    if SET_GAMEMODE:
        set_gamemode(character)
    remove_old_assets()
    log("bewaard", saved)


def remove_old_assets():
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    options = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True,
                                                    include_hard_package_references=True)
    for path in OLD_ASSETS:
        if not exists(path):
            continue
        users = [str(u) for u in (registry.get_referencers(path, options) or []) if not str(u).startswith(
            tuple(p for p in OLD_ASSETS))]
        if users:
            log("niet verwijderd, nog in gebruik", path, users)
            continue
        make_writable(path)
        log("verwijderd", path, unreal.EditorAssetLibrary.delete_asset(path))


try:
    main()
    log("KLAAR")
except Exception as error:
    import traceback
    log("FOUT", repr(error))
    log(traceback.format_exc())
    raise
finally:
    write_report()
