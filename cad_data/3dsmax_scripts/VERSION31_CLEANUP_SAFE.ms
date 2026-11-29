/* VERSION31_CLEANUP_SAFE.ms
   Non-destructive cleanup & unit-fix script for VERSION31.max (3ds Max 2024-2027).
   Moves junk objects to hidden quarantine layer "V31_CLEANUP_QUARANTINE" by default
   (or deletes if chosen), wrapped in a single Ctrl+Z undo block.
*/
(
    local quarantineLayerName = "V31_CLEANUP_QUARANTINE"
    local exactJunkNames = #(
        "wall_TEST_01",
        "Layer:WALL",
        "Layer:WALL001",
        "Layer:DIM_ELEV",
        "Layer:DIM_ELEV001",
        "ZX1F_MISSING_PREFAB_001",
        "ZX1F_MISSING_MASONRY_001",
        "DQ1F3D_WALL_SOLID_001"
    )
    local junkPatterns = #("Layer:A-投影线*", "DQ1F3D_REVIEW_*")
    local protectedPatterns = #(
        "DQ1F3D_WALL_DOORFIX_*",
        "DQ1F3D_CONCRETE_COLUMNS_*",
        "DQ1F3D_GLASS_PARTITIONS_*",
        "DQ1F3D_MASONRY_SOLID_*",
        "DQ1F3D_PREFAB_SOLID_*",
        "DQ1F3D_STRUCT_COMPONENTS_*",
        "DQ1F_SLAB_*",
        "DQ1F_SAFE_DW_*",
        "DQ1F_FURNPREV_*",
        "DQ1F_PATCH_*",
        "JZ1F_*"
    )
    fn matchesAnyPattern nm pats =
    (
        for p in pats do (if (matchPattern nm pattern:p ignoreCase:true) do return true)
        false
    )
    fn inNameList nm lst =
    (
        for s in lst do (if (stricmp nm s) == 0 do return true)
        false
    )
    fn isStrayFarObject obj =
    (
        try (local b = nodeGetBoundingBox obj (matrix3 1); (b[2].x > 365000.0) or (b[1].x < 250000.0)) catch (false)
    )
    local proceed = queryBox (
        "将对 VERSION31 场景执行安全清理（支持一键 Ctrl+Z 撤销）：\n\n" +
        "1. 清理测试块 wall_TEST_01\n" +
        "2. 清理零厚度/飞远/破高层的 Layer:WALL*、Layer:A-投影线*、Layer:DIM_ELEV*\n" +
        "3. 清理重叠体 ZX1F_MISSING_PREFAB_001、ZX1F_MISSING_MASONRY_001、隐藏的 DQ1F3D_WALL_SOLID_001 及 DQ1F3D_REVIEW_*\n\n" +
        "默认先移入隐藏隔离层 [" + quarantineLayerName + "]，不永久删除原物体。\n" +
        "建议先另存一份 .max 备份。是否继续？"
    ) title:"VERSION31 安全清理"
    if proceed do
    (
        local clean2DAndBlocks = queryBox (
            "是否同时将残留的 2D CAD 线条（Layer:* / DQ1F3D_REF_*）和空图块（Block:*）也移入隔离层？\n\n" +
            "不会动到 JZ1F_LABEL_* 文字标签、墙体、柱子、楼板、门窗、家具和卫浴。\n" +
            "选【是】推荐（导出 FBX 更干净）；选【否】则仅清理 3D 脏网格。"
        ) title:"清理 2D 线与空图块？"
        local permanentDelete = queryBox (
            "处理方式选择：\n\n" +
            "选【否】（推荐，无损）：移入隐藏隔离层 [" + quarantineLayerName + "]，随时可恢复\n" +
            "选【是】：直接删除上述脏物体（仍可立即按 Ctrl+Z 撤销）"
        ) title:"隐藏隔离（否）还是直接删除（是）？"
        local fixUnits = queryBox (
            "是否将 3ds Max 显示单位与系统单位统一设为毫米（Millimeters, 1.0）？\n\n" +
            "当前 VERSION31.fbx 系统单位为英寸(2.54)，导出到 Gazebo/Blender 会放大 25.4 倍。\n" +
            "此操作仅修正单位元数据，不会缩放已有顶点坐标。"
        ) title:"修正单位为毫米？"
        local targetsMesh = #(); local targets2D = #(); local targetsBlocks = #(); local targetsStray = #(); local seen = #()
        for obj in objects do
        (
            if not (isValidNode obj) do continue
            local nm = obj.name
            if (matchesAnyPattern nm protectedPatterns) do continue
            local picked = false
            if (inNameList nm exactJunkNames) or (matchesAnyPattern nm junkPatterns) then
            (
                append targetsMesh obj; picked = true
            )
            else if clean2DAndBlocks then
            (
                if (superClassOf obj == shape) and ((matchPattern nm pattern:"Layer:*" ignoreCase:true) or (matchPattern nm pattern:"DQ1F3D_REF_*" ignoreCase:true)) then
                (
                    append targets2D obj; picked = true
                )
                else if (superClassOf obj == helper) and (matchPattern nm pattern:"Block:*" ignoreCase:true) then
                (
                    append targetsBlocks obj; picked = true
                )
            )
            if (not picked) and (superClassOf obj == geometryClass) and (matchPattern nm pattern:"Layer:*" ignoreCase:true) and (isStrayFarObject obj) do
            (
                append targetsStray obj; picked = true
            )
            if picked do append seen obj
        )
        undo "VERSION31 Safe Cleanup" on
        (
            with redraw off
            (
                if seen.count > 0 do
                (
                    if permanentDelete then
                    (
                        for obj in seen where isValidNode obj do (try (delete obj) catch (format "Could not delete %: %\n" obj.name (getCurrentException())))
                    )
                    else
                    (
                        local qLayer = LayerManager.getLayerFromName quarantineLayerName
                        if qLayer == undefined do qLayer = LayerManager.newLayerFromName quarantineLayerName
                        for obj in seen where isValidNode obj do (qLayer.addNode obj; obj.isHidden = true; obj.isFrozen = true)
                        qLayer.on = false; qLayer.isFrozen = true
                    )
                )
                if fixUnits do
                (
                    units.displayType = #metric; units.metricType = #millimeters
                    units.systemType = #millimeters; units.systemScale = 1.0
                )
            )
        )
        clearSelection(); redrawViews()
        local modeText = if permanentDelete then "已删除（可 Ctrl+Z 撤销）" else ("已移入隐藏隔离层 [" + quarantineLayerName + "]")
        local unitText = if fixUnits then "已设为 Millimeters (1.0)" else "保持不变"
        format "=== VERSION31_CLEANUP_SAFE: handled=% (mesh=%, stray=%, 2D=%, blocks=%), units=% ===\n" seen.count targetsMesh.count targetsStray.count targets2D.count targetsBlocks.count unitText
        messageBox (
            "清理完成！(" + modeText + ")\n\n" +
            "- 脏/重复 3D 网格：" + (targetsMesh.count as string) + " 个\n" +
            "- 主楼外飞远残片：" + (targetsStray.count as string) + " 个\n" +
            "- 残留 2D 线条：" + (targets2D.count as string) + " 个\n" +
            "- 空 CAD 图块：" + (targetsBlocks.count as string) + " 个\n" +
            "- 单位设置：" + unitText + "\n\n" +
            "下一步：运行 DQ1F_PATCH_MISSING_WALLS_AND_CURTAINWALL.ms 补齐漏掉的墙体、内衬墙、无重叠砌块墙和外幕墙。"
        ) title:"VERSION31 清理完成"
    )
)
