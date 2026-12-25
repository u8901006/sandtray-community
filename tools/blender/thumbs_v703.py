"""Shelf pictures (256 px, transparent) for GLBs: blender -b --factory-startup -P thumbs_v703.py -- <jobs.json> <indir> <outdir> [part/parts]"""
import bpy, json, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
jobs, src, out = json.load(open(a[0], encoding='utf-8')), a[1], a[2]
k, n = (int(v) for v in a[3].split('/')) if len(a) > 3 else (0, 1)
for job in jobs[k::n]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=f'{src}/{job["id"]}.glb')
    turn = bpy.data.objects.new('turn', None)
    sc.collection.objects.link(turn)
    for o in list(bpy.data.objects):
        if o.type == 'ARMATURE' and o.animation_data:
            for t in list(o.animation_data.nla_tracks):
                o.animation_data.nla_tracks.remove(t)
            idle = next((x for x in bpy.data.actions if 'Idle' in x.name), None)
            if idle:
                o.animation_data.action = idle
                o.animation_data.action_slot = idle.slots[0]
        if o.parent is None and o is not turn:
            o.parent = turn
    for o in list(bpy.data.objects):  # the importer's bone-shape helper must not be framed or drawn
        if o.type == 'MESH' and o.name.startswith('Icosphere'):
            bpy.data.objects.remove(o)
    turn.rotation_euler = (0, 0, math.radians(job.get('turn', 22)))
    sc.frame_set(1)
    dep = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in sc.objects:
        if o.type == 'MESH':
            e = o.evaluated_get(dep)
            m = e.to_mesh()
            pts += [e.matrix_world @ v.co for v in m.vertices]
            e.to_mesh_clear()
    pitch = math.radians(job.get('pitch', 8))
    right, up, back = Vector((1, 0, 0)), Vector((0, math.sin(pitch), math.cos(pitch))), Vector((0, -math.cos(pitch), math.sin(pitch)))
    box = [(min(p.dot(d) for p in pts), max(p.dot(d) for p in pts)) for d in (right, up, back)]
    size = max(box[0][1] - box[0][0], box[1][1] - box[1][0])
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = size * 1.07
    cam.location = right * sum(box[0]) / 2 + up * sum(box[1]) / 2 + back * (box[2][1] + size * 2)
    cam.rotation_euler = (math.pi / 2 - pitch, 0, 0)
    cam.data.clip_end = size * 20
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = (.98, .95, .9, 1)
    bg.inputs[1].default_value = .72
    for rot, energy, color in (((.85, .1, -.6), 2.7, (1, .96, .9)), ((1.1, 0, 2.6), 1.6, (.85, .92, 1))):
        s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN'))
        s.data.energy, s.data.color, s.rotation_euler = energy * job.get('light', 1), color, rot
        s.data.angle = .3
        sc.collection.objects.link(s)
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = 48
    sc.view_settings.view_transform = 'Standard'
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = 256
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.compression = 90
    sc.render.filepath = f'{out}/{job["id"]}.png'
    bpy.ops.render.render(write_still=True)
    print('SHOT', job['id'], flush=True)
