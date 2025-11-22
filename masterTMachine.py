import bpy

def find_range_for_bone(pose_bone, action, current_frame):
    """Devuelve el rango más pequeño (left, right) para un hueso."""
    bone_name = pose_bone.name

    channels = [
        ("location", 0, "Loc X"),
        ("location", 1, "Loc Y"),
        ("location", 2, "Loc Z"),
        ("rotation_euler", 0, "Rot X"),
        ("rotation_euler", 1, "Rot Y"),
        ("rotation_euler", 2, "Rot Z"),
    ]

    range_data = []

    for channel_name, axis, label in channels:
        for fcurve in action.fcurves:

            path = fcurve.data_path

            if f'pose.bones["{bone_name}"].{channel_name}' in path and fcurve.array_index == axis:
                left = None
                right = None

                for k in fcurve.keyframe_points:
                    frame = k.co.x

                    if frame < current_frame:
                        if left is None or frame > left:
                            left = frame
                    elif frame > current_frame:
                        if right is None or frame < right:
                            right = frame

                if left is not None and right is not None:
                    clean_path = path.split('"]')[1].lstrip(".")
                    range_data.append((right - left, left, right, fcurve, label, axis, channel_name, clean_path))

    if not range_data:
        return None, None

    range_data.sort(key=lambda x: x[0])
    _, left, right, _, _, _, _, _ = range_data[0]
    return left, right


def get_affected_curves_for_bone(pose_bone, action, left, right, current_frame):
    """Devuelve las curvas del hueso cuyo rango coincide EXACTAMENTE con (left,right)."""
    bone_name = pose_bone.name

    channels = [
        ("location", 0, "Loc X"),
        ("location", 1, "Loc Y"),
        ("location", 2, "Loc Z"),
        ("rotation_euler", 0, "Rot X"),
        ("rotation_euler", 1, "Rot Y"),
        ("rotation_euler", 2, "Rot Z"),
    ]

    affected = []

    for channel_name, axis, label in channels:
        for fcurve in action.fcurves:

            path = fcurve.data_path

            if f'pose.bones["{bone_name}"].{channel_name}' in path and fcurve.array_index == axis:

                left2 = None
                right2 = None

                for k in fcurve.keyframe_points:
                    frame = k.co.x

                    if frame < current_frame:
                        if left2 is None or frame > left2:
                            left2 = frame
                    elif frame > current_frame:
                        if right2 is None or frame < right2:
                            right2 = frame

                # Coincidencia exacta
                if left2 == left and right2 == right:
                    clean_path = path.split('"]')[1].lstrip(".")
                    affected.append((fcurve, label, axis, channel_name, clean_path))

    return affected


def run_tween_machine(scale=0):
    obj = bpy.context.object
    current_frame = bpy.context.scene.frame_current

    if obj is None or obj.type != 'ARMATURE' or obj.animation_data is None:
        return

    action = obj.animation_data.action

    # Obtener huesos seleccionados
    bones = [b for b in obj.pose.bones if b.bone.select]
    if not bones:
        return

    # ==============================
    # PART 1: usar el PRIMER HUESO para encontrar el rango principal
    # ==============================
    main_bone = bones[0]
    left, right = find_range_for_bone(main_bone, action, current_frame)

    if left is None:
        return

    # Factor tween
    t = (scale + 100) / 200

    # ==============================
    # PART 2: aplicar a cada hueso seleccionado
    # ==============================
    for pose_bone in bones:

        # Curvas afectadas para este hueso
        affected = get_affected_curves_for_bone(pose_bone, action, left, right, current_frame)

        if not affected:
            continue

        for _, label, axis, channel_name, _ in affected:
            print(f"   → {channel_name} {label} axis {axis}")

        # Aplicar tween
        for fcurve, label, axis, channel_name, clean_path in affected:

            left_value = fcurve.evaluate(left)
            right_value = fcurve.evaluate(right)
            new_value = left_value * (1 - t) + right_value * t

            attr = getattr(pose_bone, clean_path)
            attr[axis] = new_value

            pose_bone.keyframe_insert(data_path=clean_path, index=axis)


# Ejecutar
run_tween_machine(scale=0)
