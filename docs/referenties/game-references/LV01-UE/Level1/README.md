# Level 1 | Unreal character
Use lo for gameplay and hi for close shots. Each directory is independent. Keep its texture files beside the FBX. Import into separate Unreal folders to avoid name collisions.

Import each FBX as a skeletal mesh with morph targets enabled. The FBX files are scaled to 180 cm. The Blender sources use normalized dimensions. Both skeletons share the same 87 bone names and parents, but Tripo fitted the two bind poses independently. Check the reference poses before sharing animations. No animation clips are included.

Build a material per mesh. Use basecolor.jpg in sRGB. Disable sRGB for metallic.jpg and roughness.jpg and use their red channels. Use Normal_DX.png as a normal map. This assumes the source uses OpenGL normals. If recesses look raised, try normal.png instead. The lo normal is resampled from 2K. OriginalNormal.jpg preserves each original.

In Blender select Armature and open Object Properties > Custom Properties. ShoulderLift, ElbowHinge, WristFlex and WristRoll run from 0 to 1. They drive existing right arm joints. Key these properties in Blender and bake animation when exporting clips. The sliders themselves do not travel via FBX. In Unreal animate upperarm_r, lowerarm_r and hand_r. Use PistonRetract_R and ShoulderPlateLift_R for secondary motion. These deform the surface. The mechanical components are not separate rigid bodies.

Select the mesh in Blender and use Object Data Properties > Shape Keys. The 12 facial shapes cover eyebrows, squint, smile, frown, jaw drop and pursing. Start at 0.25 and check the silhouette. No mouth cavity, lip sync, eye tracking or full blink rig. Test lighting, joint intersections and performance in your Unreal project before production.
