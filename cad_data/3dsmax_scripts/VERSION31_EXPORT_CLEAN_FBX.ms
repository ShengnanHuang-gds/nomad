/* VERSION31_EXPORT_CLEAN_FBX.ms
   Non-destructive clean FBX exporter for VERSION31 (visible 3D geometry only, optional XY centering, m or mm).
*/
(
    local outPath = getSaveFileName caption:"保存清理后的 FBX 模型" filename:"VERSION31_CLEAN.fbx" types:"Autodesk FBX (*.fbx)|*.fbx|"
    if outPath != undefined do
    (
        local centerXY = queryBox (
            "是否将导出的模型在 XY 平面归零到原点 (0,0) 附近（地面仍保持 Z=0）？\n\n" +
            "- 选【是】（推荐给 Gazebo / Blender / Unity）：避免 300m-500m 大坐标抖动。\n" +
            "- 选【否】：保持原始 CAD 世界坐标。\n\n无论选哪种，都不会改动当前 .max 场景。"
        ) title:"导出坐标选择"
        local exportMeters = queryBox (
            "导出 FBX 单位选择：\n\n- 选【是】：Meters（米，适合 Gazebo / ROS / Blender）\n- 选【否】：Millimeters（毫米，适合建筑软件）"
        ) title:"导出单位选择"
        local visGeom = for obj in geometry where (isValidNode obj and not obj.isHiddenInVpt) collect obj
        if visGeom.count == 0 then (messageBox "当前没有可见的 3D 几何体可导出。" title:"导出中止")
        else
        (
            local clones = #(); local offsetXY = [0.0, 0.0, 0.0]; local ok = false; local err = ""
            try
            (
                local minX = 1e12; local maxX = -1e12; local minY = 1e12; local maxY = -1e12
                for obj in visGeom do
                (
                    local b = nodeGetBoundingBox obj (matrix3 1)
                    if b[1].x < minX do minX = b[1].x; if b[2].x > maxX do maxX = b[2].x
                    if b[1].y < minY do minY = b[1].y; if b[2].y > maxY do maxY = b[2].y
                )
                if centerXY do offsetXY = [(minX + maxX) * 0.5, (minY + maxY) * 0.5, 0.0]
                with redraw off
                (
                    for obj in visGeom do
                    (
                        local m = snapshot obj; m.name = obj.name; m.material = obj.material; m.wirecolor = obj.wirecolor
                        if centerXY do in coordsys world (move m (-offsetXY))
                        append clones m
                    )
                )
                select clones
                try (FBXExporterSetParam "SmoothingGroups" true) catch ()
                try (FBXExporterSetParam "Triangulate" true) catch ()
                try (FBXExporterSetParam "UpAxis" "Z") catch ()
                try (FBXExporterSetParam "ConvertUnit" (if exportMeters then "m" else "mm")) catch ()
                try (FBXExporterSetParam "ASCII" false) catch ()
                exportFile outPath #noPrompt selectedOnly:true using:FBXEXP
                ok = true
            )
            catch (err = getCurrentException() as string)
            with redraw off (for c in clones where isValidNode c do (try (delete c) catch ()))
            clearSelection(); redrawViews()
            if ok then
            (
                format "=== VERSION31_EXPORT_CLEAN_FBX: file=%, meshes=%, offset=%, unit=% ===\n" outPath visGeom.count offsetXY (if exportMeters then "m" else "mm")
                messageBox ("干净 FBX 导出成功！\n路径：" + outPath + "\n导出网格：" + (visGeom.count as string) + " 个\nXY 偏移：" + (offsetXY as string) + "\n原场景未被改动。") title:"导出完成"
            )
            else (messageBox ("导出失败：" + err) title:"导出失败")
        )
    )
)
