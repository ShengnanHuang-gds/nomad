/* DQ1F_PATCH_MISSING_WALLS_AND_CURTAINWALL.ms
   Watertight solid patch for VERSION31.max generated from DQ-1F_t3_t3.dxf vs VERSION31.fbx.
   Creates 5 extruded closed solids (Z = 0..2800 mm) on layer "DQ1F_PATCH_SOLIDS".
   Idempotent guard against existing DQ1F_PATCH_* objects; wrapped in a single Ctrl+Z undo block.
*/
(
    local patchLayerName = "DQ1F_PATCH_SOLIDS"
    local extrudeHeight = 2800.0
    local existingPatch = for obj in objects where (isValidNode obj and matchPattern obj.name pattern:"DQ1F_PATCH_*" ignoreCase:true) collect obj
    local proceed = true
    if existingPatch.count > 0 then
    (
        proceed = queryBox (
            "场景中已存在 " + (existingPatch.count as string) + " 个 DQ1F_PATCH_* 补漏物体。\n\n" +
            "选【是】将先删除旧的 DQ1F_PATCH_* 物体并重新生成；\n" +
            "选【否】取消本次操作，不做任何修改。"
        ) title:"DQ1F 补漏已存在"
    )
    else
    (
        proceed = queryBox (
            "将在原坐标系 (Z = 0..2800 mm) 新建图层 [" + patchLayerName + "] 并补建 5 组封闭实体：\n\n" +
            "1. DQ1F_PATCH_WALL_MISSING_001：131 个轮廓（61.25 m²）\n" +
            "2. DQ1F_PATCH_LINING_WALLS_001：39 个轮廓（10.02 m²）\n" +
            "3. DQ1F_PATCH_MASONRY_DIFF_001：14 个轮廓（8.90 m²）\n" +
            "4. DQ1F_PATCH_CURTAINWALL_MULLIONS_001：256 个轮廓（2.98 m²）\n" +
            "5. DQ1F_PATCH_CURTAINWALL_GLASS_001：16 个轮廓（25.38 m²）\n" +
            "\n支持一键 Ctrl+Z 撤销。是否继续？"
        ) title:"DQ1F 墙体与幕墙补漏"
    )
    if proceed do
    (
        local created = #()
        undo "DQ1F Patch Missing Walls and Curtain Wall" on
        (
            with redraw off
            (
                if existingPatch.count > 0 do
                (
                    for obj in existingPatch where isValidNode obj do (try (delete obj) catch ())
                )
                local pLayer = LayerManager.getLayerFromName patchLayerName
                if pLayer == undefined do pLayer = LayerManager.newLayerFromName patchLayerName
                pLayer.on = true
                pLayer.isFrozen = false
                local matGlass = standardMaterial name:"DQ1F_PATCH_CurtainGlass" diffuse:(color 105 185 215) opacity:35 twoSided:true
                local sh = undefined
                local k = 0
                -- DQ1F_PATCH_WALL_MISSING_001: 131 polygons (61.25 m^2)
                sh = splineShape name:"DQ1F_PATCH_WALL_MISSING_001"
                sh.wirecolor = (color 215 165 145)
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [330058.278, 444853.745, 0.0]
                addKnot sh k #corner #line [329823.204, 444524.872, 0.0]
                addKnot sh k #corner #line [330504.767, 444041.469, 0.0]
                addKnot sh k #corner #line [330620.048, 444204.006, 0.0]
                addKnot sh k #corner #line [330632.157, 444195.632, 0.0]
                addKnot sh k #corner #line [330518.710, 444031.581, 0.0]
                addKnot sh k #corner #line [331359.387, 443450.225, 0.0]
                addKnot sh k #corner #line [331472.835, 443614.277, 0.0]
                addKnot sh k #corner #line [331483.075, 443607.374, 0.0]
                addKnot sh k #corner #line [331371.497, 443441.851, 0.0]
                addKnot sh k #corner #line [332220.995, 442869.206, 0.0]
                addKnot sh k #corner #line [332254.178, 442918.432, 0.0]
                addKnot sh k #corner #line [332263.871, 442911.981, 0.0]
                addKnot sh k #corner #line [332231.235, 442862.303, 0.0]
                addKnot sh k #corner #line [333097.804, 442293.018, 0.0]
                addKnot sh k #corner #line [333971.081, 441734.077, 0.0]
                addKnot sh k #corner #line [334850.941, 441185.559, 0.0]
                addKnot sh k #corner #line [335737.262, 440647.542, 0.0]
                addKnot sh k #corner #line [336629.916, 440120.101, 0.0]
                addKnot sh k #corner #line [336922.859, 439951.677, 0.0]
                addKnot sh k #corner #line [337122.161, 440303.147, 0.0]
                addKnot sh k #corner #line [335967.622, 440975.827, 0.0]
                addKnot sh k #corner #line [335867.026, 440803.171, 0.0]
                addKnot sh k #corner #line [335838.599, 440819.968, 0.0]
                addKnot sh k #corner #line [335943.483, 440990.659, 0.0]
                addKnot sh k #corner #line [335164.478, 441469.328, 0.0]
                addKnot sh k #corner #line [335155.470, 441465.545, 0.0]
                addKnot sh k #corner #line [335070.079, 441517.952, 0.0]
                addKnot sh k #corner #line [335069.215, 441527.864, 0.0]
                addKnot sh k #corner #line [334230.996, 442042.918, 0.0]
                addKnot sh k #corner #line [332600.479, 443098.212, 0.0]
                addKnot sh k #corner #line [332594.738, 443098.302, 0.0]
                addKnot sh k #corner #line [330835.108, 444297.665, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [334447.595, 434163.377, 0.0]
                addKnot sh k #corner #line [334273.619, 434262.031, 0.0]
                addKnot sh k #corner #line [332226.648, 430652.194, 0.0]
                addKnot sh k #corner #line [332400.623, 430553.540, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [315806.466, 424917.824, 0.0]
                addKnot sh k #corner #line [319818.965, 430531.603, 0.0]
                addKnot sh k #corner #line [320794.930, 429842.306, 0.0]
                addKnot sh k #corner #line [321778.740, 429164.240, 0.0]
                addKnot sh k #corner #line [322770.260, 428497.498, 0.0]
                addKnot sh k #corner #line [323769.359, 427842.169, 0.0]
                addKnot sh k #corner #line [324775.906, 427198.337, 0.0]
                addKnot sh k #corner #line [325789.769, 426566.088, 0.0]
                addKnot sh k #corner #line [326810.814, 425945.505, 0.0]
                addKnot sh k #corner #line [327838.907, 425336.670, 0.0]
                addKnot sh k #corner #line [328873.914, 424739.662, 0.0]
                addKnot sh k #corner #line [328135.743, 423437.893, 0.0]
                addKnot sh k #corner #line [328309.718, 423339.240, 0.0]
                addKnot sh k #corner #line [330476.762, 427160.813, 0.0]
                addKnot sh k #corner #line [330302.786, 427259.467, 0.0]
                addKnot sh k #corner #line [328972.568, 424913.638, 0.0]
                addKnot sh k #corner #line [327939.581, 425509.485, 0.0]
                addKnot sh k #corner #line [326913.493, 426117.136, 0.0]
                addKnot sh k #corner #line [325894.440, 426736.512, 0.0]
                addKnot sh k #corner #line [324882.554, 427367.530, 0.0]
                addKnot sh k #corner #line [323877.970, 428010.108, 0.0]
                addKnot sh k #corner #line [322880.819, 428664.161, 0.0]
                addKnot sh k #corner #line [321891.233, 429329.604, 0.0]
                addKnot sh k #corner #line [320909.341, 430006.349, 0.0]
                addKnot sh k #corner #line [319935.263, 430694.314, 0.0]
                addKnot sh k #corner #line [324760.462, 437445.154, 0.0]
                addKnot sh k #corner #line [324272.345, 437794.055, 0.0]
                addKnot sh k #corner #line [315318.247, 425266.787, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [329542.060, 444475.422, 0.0]
                addKnot sh k #corner #line [328060.589, 442402.734, 0.0]
                addKnot sh k #corner #line [328221.669, 442287.601, 0.0]
                addKnot sh k #corner #line [329703.118, 444360.310, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [327548.562, 446709.004, 0.0]
                addKnot sh k #corner #line [327428.452, 446549.257, 0.0]
                addKnot sh k #corner #line [328189.269, 445969.605, 0.0]
                addKnot sh k #corner #line [328978.513, 445382.249, 0.0]
                addKnot sh k #corner #line [329449.135, 445040.193, 0.0]
                addKnot sh k #corner #line [329567.156, 445205.306, 0.0]
                addKnot sh k #corner #line [329177.710, 445484.083, 0.0]
                addKnot sh k #corner #line [327658.743, 446626.161, 0.0]
                addKnot sh k #corner #line [327652.312, 446626.665, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [329376.057, 444594.069, 0.0]
                addKnot sh k #corner #line [329207.729, 444714.377, 0.0]
                addKnot sh k #corner #line [327726.275, 442641.693, 0.0]
                addKnot sh k #corner #line [327894.573, 442521.399, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [324948.993, 438052.830, 0.0]
                addKnot sh k #corner #line [325111.701, 437936.529, 0.0]
                addKnot sh k #corner #line [328105.370, 442124.890, 0.0]
                addKnot sh k #corner #line [327942.659, 442241.189, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [327162.676, 442868.792, 0.0]
                addKnot sh k #corner #line [327134.420, 442828.393, 0.0]
                addKnot sh k #corner #line [327582.280, 442501.326, 0.0]
                addKnot sh k #corner #line [327694.086, 442654.463, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [323160.798, 450328.814, 0.0]
                addKnot sh k #corner #line [323026.232, 450177.018, 0.0]
                addKnot sh k #corner #line [323597.476, 449677.254, 0.0]
                addKnot sh k #corner #line [324345.182, 449037.856, 0.0]
                addKnot sh k #corner #line [325100.054, 448406.935, 0.0]
                addKnot sh k #corner #line [325861.996, 447784.571, 0.0]
                addKnot sh k #corner #line [326630.911, 447170.842, 0.0]
                addKnot sh k #corner #line [327406.702, 446565.828, 0.0]
                addKnot sh k #corner #line [327530.776, 446723.040, 0.0]
                addKnot sh k #corner #line [325948.557, 447971.754, 0.0]
                addKnot sh k #corner #line [325285.922, 448520.391, 0.0]
                addKnot sh k #corner #line [325276.414, 448518.052, 0.0]
                addKnot sh k #corner #line [325199.175, 448581.872, 0.0]
                addKnot sh k #corner #line [325199.844, 448591.661, 0.0]
                addKnot sh k #corner #line [324378.573, 449271.641, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [319733.410, 457062.321, 0.0]
                addKnot sh k #corner #line [319872.911, 456919.003, 0.0]
                addKnot sh k #corner #line [324695.442, 461567.025, 0.0]
                addKnot sh k #corner #line [324556.650, 461711.028, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [324419.272, 438003.064, 0.0]
                addKnot sh k #corner #line [324013.524, 438296.617, 0.0]
                addKnot sh k #corner #line [323896.349, 438134.697, 0.0]
                addKnot sh k #corner #line [324303.010, 437840.412, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [317155.955, 443554.858, 0.0]
                addKnot sh k #corner #line [317710.603, 443068.077, 0.0]
                addKnot sh k #corner #line [318566.535, 442334.479, 0.0]
                addKnot sh k #corner #line [319431.018, 441610.978, 0.0]
                addKnot sh k #corner #line [320303.932, 440897.672, 0.0]
                addKnot sh k #corner #line [321185.158, 440194.660, 0.0]
                addKnot sh k #corner #line [322074.574, 439502.039, 0.0]
                addKnot sh k #corner #line [322972.057, 438819.904, 0.0]
                addKnot sh k #corner #line [323877.485, 438148.349, 0.0]
                addKnot sh k #corner #line [323996.702, 438309.085, 0.0]
                addKnot sh k #corner #line [323772.815, 438470.983, 0.0]
                addKnot sh k #corner #line [323770.638, 438476.635, 0.0]
                addKnot sh k #corner #line [323127.516, 438953.293, 0.0]
                addKnot sh k #corner #line [322249.121, 439620.121, 0.0]
                addKnot sh k #corner #line [321378.457, 440297.011, 0.0]
                addKnot sh k #corner #line [320515.639, 440983.873, 0.0]
                addKnot sh k #corner #line [319660.780, 441680.617, 0.0]
                addKnot sh k #corner #line [318813.995, 442387.151, 0.0]
                addKnot sh k #corner #line [317975.394, 443103.381, 0.0]
                addKnot sh k #corner #line [317288.241, 443704.073, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [323041.460, 445438.713, 0.0]
                addKnot sh k #corner #line [321776.744, 443890.666, 0.0]
                addKnot sh k #corner #line [321930.971, 443763.355, 0.0]
                addKnot sh k #corner #line [323479.812, 445661.393, 0.0]
                addKnot sh k #corner #line [323326.032, 445787.030, 0.0]
                addKnot sh k #corner #line [323168.171, 445593.808, 0.0]
                addKnot sh k #corner #line [323091.281, 445656.626, 0.0]
                addKnot sh k #corner #line [322963.212, 445503.003, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [322217.274, 454578.771, 0.0]
                addKnot sh k #corner #line [321934.434, 454572.833, 0.0]
                addKnot sh k #corner #line [321869.091, 454504.716, 0.0]
                addKnot sh k #corner #line [322013.420, 454366.264, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [320461.706, 447903.865, 0.0]
                addKnot sh k #corner #line [320612.570, 447772.560, 0.0]
                addKnot sh k #corner #line [321470.709, 448748.468, 0.0]
                addKnot sh k #corner #line [321320.516, 448880.537, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [320329.637, 447753.671, 0.0]
                addKnot sh k #corner #line [318388.573, 445546.222, 0.0]
                addKnot sh k #corner #line [318538.767, 445414.153, 0.0]
                addKnot sh k #corner #line [319025.561, 445970.790, 0.0]
                addKnot sh k #corner #line [320479.171, 447620.854, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [314326.832, 446633.113, 0.0]
                addKnot sh k #corner #line [314470.450, 446493.953, 0.0]
                addKnot sh k #corner #line [320354.272, 452628.342, 0.0]
                addKnot sh k #corner #line [320209.242, 452766.063, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [316205.228, 453660.408, 0.0]
                addKnot sh k #corner #line [316343.323, 453517.129, 0.0]
                addKnot sh k #corner #line [317926.570, 455044.655, 0.0]
                addKnot sh k #corner #line [317787.842, 455187.151, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [316199.320, 453378.337, 0.0]
                addKnot sh k #corner #line [316059.812, 453521.650, 0.0]
                addKnot sh k #corner #line [315916.485, 453383.509, 0.0]
                addKnot sh k #corner #line [316055.277, 453239.507, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [314604.480, 455369.172, 0.0]
                addKnot sh k #corner #line [314740.204, 455222.271, 0.0]
                addKnot sh k #corner #line [316066.166, 456434.926, 0.0]
                addKnot sh k #corner #line [315931.187, 456582.508, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [315412.475, 452897.737, 0.0]
                addKnot sh k #corner #line [315269.232, 452759.650, 0.0]
                addKnot sh k #corner #line [315407.304, 452614.981, 0.0]
                addKnot sh k #corner #line [315551.267, 452753.735, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [315123.783, 452619.491, 0.0]
                addKnot sh k #corner #line [313469.206, 451024.768, 0.0]
                addKnot sh k #corner #line [313607.269, 450880.081, 0.0]
                addKnot sh k #corner #line [315263.302, 452476.189, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [314456.926, 455234.169, 0.0]
                addKnot sh k #corner #line [314312.301, 455101.909, 0.0]
                addKnot sh k #corner #line [314447.273, 454954.319, 0.0]
                addKnot sh k #corner #line [314591.220, 455087.320, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [313869.533, 454696.994, 0.0]
                addKnot sh k #corner #line [313645.941, 454492.470, 0.0]
                addKnot sh k #corner #line [313779.481, 454344.988, 0.0]
                addKnot sh k #corner #line [314004.504, 454549.404, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [313644.493, 459814.978, 0.0]
                addKnot sh k #corner #line [311833.464, 458398.741, 0.0]
                addKnot sh k #corner #line [311955.799, 458240.699, 0.0]
                addKnot sh k #corner #line [313768.489, 459658.051, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [313323.747, 450884.590, 0.0]
                addKnot sh k #corner #line [311669.175, 449289.862, 0.0]
                addKnot sh k #corner #line [311806.449, 449145.994, 0.0]
                addKnot sh k #corner #line [313463.266, 450741.288, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [311800.334, 452804.649, 0.0]
                addKnot sh k #corner #line [311936.049, 452657.739, 0.0]
                addKnot sh k #corner #line [312388.596, 453071.615, 0.0]
                addKnot sh k #corner #line [312253.622, 453219.202, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [312024.530, 478958.233, 0.0]
                addKnot sh k #corner #line [306210.925, 475841.697, 0.0]
                addKnot sh k #corner #line [306304.510, 475664.982, 0.0]
                addKnot sh k #corner #line [312118.078, 478783.726, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [310863.644, 461194.937, 0.0]
                addKnot sh k #corner #line [310987.626, 461037.999, 0.0]
                addKnot sh k #corner #line [312010.036, 461839.248, 0.0]
                addKnot sh k #corner #line [311887.727, 461995.673, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [311168.826, 459212.110, 0.0]
                addKnot sh k #corner #line [311292.818, 459055.180, 0.0]
                addKnot sh k #corner #line [311998.057, 459606.611, 0.0]
                addKnot sh k #corner #line [311874.079, 459763.551, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [310891.746, 457662.590, 0.0]
                addKnot sh k #corner #line [311015.724, 457505.649, 0.0]
                addKnot sh k #corner #line [311798.173, 458117.450, 0.0]
                addKnot sh k #corner #line [311674.183, 458274.382, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [311652.747, 452669.674, 0.0]
                addKnot sh k #corner #line [311294.579, 452342.112, 0.0]
                addKnot sh k #corner #line [311429.554, 452194.526, 0.0]
                addKnot sh k #corner #line [311786.986, 452521.414, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [310784.867, 461133.340, 0.0]
                addKnot sh k #corner #line [310631.525, 461013.442, 0.0]
                addKnot sh k #corner #line [310754.718, 460855.887, 0.0]
                addKnot sh k #corner #line [310907.447, 460976.569, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [309956.945, 451118.756, 0.0]
                addKnot sh k #corner #line [310091.916, 450971.193, 0.0]
                addKnot sh k #corner #line [310617.828, 451452.164, 0.0]
                addKnot sh k #corner #line [310482.853, 451599.751, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [310282.054, 460486.308, 0.0]
                addKnot sh k #corner #line [310158.861, 460643.863, 0.0]
                addKnot sh k #corner #line [310075.870, 460578.972, 0.0]
                addKnot sh k #corner #line [310198.452, 460422.198, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [309130.554, 459839.825, 0.0]
                addKnot sh k #corner #line [309254.542, 459682.892, 0.0]
                addKnot sh k #corner #line [310040.891, 460299.012, 0.0]
                addKnot sh k #corner #line [309918.315, 460455.779, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [298362.910, 467153.859, 0.0]
                addKnot sh k #corner #line [305170.212, 471154.770, 0.0]
                addKnot sh k #corner #line [305068.870, 471327.194, 0.0]
                addKnot sh k #corner #line [298261.569, 467326.283, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [305103.961, 477537.176, 0.0]
                addKnot sh k #corner #line [305013.696, 477714.045, 0.0]
                addKnot sh k #corner #line [304657.269, 477534.831, 0.0]
                addKnot sh k #corner #line [304747.112, 477356.147, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [304039.331, 474387.650, 0.0]
                addKnot sh k #corner #line [303996.155, 474364.387, 0.0]
                addKnot sh k #corner #line [304037.274, 474132.328, 0.0]
                addKnot sh k #corner #line [304145.555, 474190.938, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303742.239, 474518.357, 0.0]
                addKnot sh k #corner #line [302773.638, 473999.116, 0.0]
                addKnot sh k #corner #line [302867.246, 473822.376, 0.0]
                addKnot sh k #corner #line [303835.841, 474341.614, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303613.869, 474759.391, 0.0]
                addKnot sh k #corner #line [303690.800, 474614.722, 0.0]
                addKnot sh k #corner #line [303768.731, 474656.235, 0.0]
                addKnot sh k #corner #line [303733.723, 474823.004, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303058.750, 476263.338, 0.0]
                addKnot sh k #corner #line [302880.413, 476172.795, 0.0]
                addKnot sh k #corner #line [302919.799, 476095.265, 0.0]
                addKnot sh k #corner #line [303098.091, 476185.897, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [302999.950, 476379.440, 0.0]
                addKnot sh k #corner #line [302821.477, 476289.164, 0.0]
                addKnot sh k #corner #line [302860.748, 476211.575, 0.0]
                addKnot sh k #corner #line [303039.175, 476301.940, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [301709.680, 476051.321, 0.0]
                addKnot sh k #corner #line [301800.418, 475873.086, 0.0]
                addKnot sh k #corner #line [302782.284, 476366.792, 0.0]
                addKnot sh k #corner #line [302692.437, 476545.475, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [301047.500, 514911.629, 0.0]
                addKnot sh k #corner #line [302645.313, 514924.022, 0.0]
                addKnot sh k #corner #line [302644.768, 515124.024, 0.0]
                addKnot sh k #corner #line [302844.697, 515125.574, 0.0]
                addKnot sh k #corner #line [302843.534, 515275.569, 0.0]
                addKnot sh k #corner #line [302644.837, 515274.028, 0.0]
                addKnot sh k #corner #line [302643.286, 515474.022, 0.0]
                addKnot sh k #corner #line [301045.563, 515461.630, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [296331.797, 511761.462, 0.0]
                addKnot sh k #corner #line [296342.187, 511561.729, 0.0]
                addKnot sh k #corner #line [302733.812, 511862.522, 0.0]
                addKnot sh k #corner #line [302724.725, 512062.316, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [301895.376, 473301.387, 0.0]
                addKnot sh k #corner #line [302085.992, 473405.856, 0.0]
                addKnot sh k #corner #line [302091.063, 473406.288, 0.0]
                addKnot sh k #corner #line [302690.976, 473727.883, 0.0]
                addKnot sh k #corner #line [302596.941, 473903.275, 0.0]
                addKnot sh k #corner #line [301800.884, 473477.657, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [301859.109, 502625.143, 0.0]
                addKnot sh k #corner #line [297371.772, 501878.663, 0.0]
                addKnot sh k #corner #line [297403.612, 501681.253, 0.0]
                addKnot sh k #corner #line [301892.901, 502428.015, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [299922.848, 475152.857, 0.0]
                addKnot sh k #corner #line [300013.588, 474974.624, 0.0]
                addKnot sh k #corner #line [301620.398, 475783.676, 0.0]
                addKnot sh k #corner #line [301530.997, 475961.474, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [301183.939, 473146.932, 0.0]
                addKnot sh k #corner #line [301010.526, 473052.833, 0.0]
                addKnot sh k #corner #line [301104.545, 472877.447, 0.0]
                addKnot sh k #corner #line [301278.432, 472970.662, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [300832.898, 472958.750, 0.0]
                addKnot sh k #corner #line [298631.299, 471778.511, 0.0]
                addKnot sh k #corner #line [298724.899, 471601.792, 0.0]
                addKnot sh k #corner #line [300928.275, 472782.954, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [300343.500, 515106.175, 0.0]
                addKnot sh k #corner #line [295642.234, 515069.711, 0.0]
                addKnot sh k #corner #line [295643.786, 514869.717, 0.0]
                addKnot sh k #corner #line [300343.500, 514906.169, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [299744.164, 475063.011, 0.0]
                addKnot sh k #corner #line [299131.457, 474754.926, 0.0]
                addKnot sh k #corner #line [299221.303, 474576.243, 0.0]
                addKnot sh k #corner #line [299833.103, 474883.872, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [296250.761, 470502.408, 0.0]
                addKnot sh k #corner #line [296346.127, 470326.606, 0.0]
                addKnot sh k #corner #line [298548.629, 471507.299, 0.0]
                addKnot sh k #corner #line [298453.244, 471683.091, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [297510.624, 473939.932, 0.0]
                addKnot sh k #corner #line [297601.363, 473761.698, 0.0]
                addKnot sh k #corner #line [298238.546, 474082.089, 0.0]
                addKnot sh k #corner #line [298148.700, 474260.772, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [297740.836, 467020.247, 0.0]
                addKnot sh k #corner #line [293950.158, 464792.293, 0.0]
                addKnot sh k #corner #line [294050.632, 464619.388, 0.0]
                addKnot sh k #corner #line [297842.170, 466847.819, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [297331.941, 473850.085, 0.0]
                addKnot sh k #corner #line [296719.624, 473542.197, 0.0]
                addKnot sh k #corner #line [296809.470, 473363.514, 0.0]
                addKnot sh k #corner #line [297420.891, 473670.952, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [288777.310, 541532.827, 0.0]
                addKnot sh k #corner #line [296326.907, 539395.489, 0.0]
                addKnot sh k #corner #line [296381.387, 539587.926, 0.0]
                addKnot sh k #corner #line [288831.794, 541725.263, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [296261.867, 509539.678, 0.0]
                addKnot sh k #corner #line [295862.321, 509510.505, 0.0]
                addKnot sh k #corner #line [295876.885, 509311.036, 0.0]
                addKnot sh k #corner #line [296276.674, 509340.227, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [294438.804, 536518.596, 0.0]
                addKnot sh k #corner #line [294392.875, 536323.938, 0.0]
                addKnot sh k #corner #line [295850.393, 535973.651, 0.0]
                addKnot sh k #corner #line [295896.024, 536167.211, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [295098.401, 472727.007, 0.0]
                addKnot sh k #corner #line [295189.138, 472548.771, 0.0]
                addKnot sh k #corner #line [295826.713, 472869.360, 0.0]
                addKnot sh k #corner #line [295736.867, 473048.043, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293311.558, 471828.555, 0.0]
                addKnot sh k #corner #line [293402.300, 471650.323, 0.0]
                addKnot sh k #corner #line [295009.106, 472459.389, 0.0]
                addKnot sh k #corner #line [294919.711, 472637.174, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [294837.446, 533277.495, 0.0]
                addKnot sh k #corner #line [293763.256, 533497.153, 0.0]
                addKnot sh k #corner #line [293722.204, 533301.414, 0.0]
                addKnot sh k #corner #line [294797.386, 533081.548, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293207.177, 469201.680, 0.0]
                addKnot sh k #corner #line [293252.100, 469112.338, 0.0]
                addKnot sh k #corner #line [294322.435, 469650.529, 0.0]
                addKnot sh k #corner #line [294276.611, 469739.417, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [292008.461, 537104.634, 0.0]
                addKnot sh k #corner #line [291962.539, 536909.975, 0.0]
                addKnot sh k #corner #line [294197.730, 536372.035, 0.0]
                addKnot sh k #corner #line [294244.376, 536565.479, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293647.875, 515054.113, 0.0]
                addKnot sh k #corner #line [293647.875, 514854.236, 0.0]
                addKnot sh k #corner #line [294145.499, 514858.096, 0.0]
                addKnot sh k #corner #line [294143.948, 515058.090, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [292479.298, 467386.068, 0.0]
                addKnot sh k #corner #line [292576.350, 467211.191, 0.0]
                addKnot sh k #corner #line [293890.641, 467932.068, 0.0]
                addKnot sh k #corner #line [293761.727, 468167.101, 0.0]
                addKnot sh k #corner #line [293585.806, 468072.149, 0.0]
                addKnot sh k #corner #line [293619.188, 468011.287, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293878.208, 464518.047, 0.0]
                addKnot sh k #corner #line [293776.010, 464689.968, 0.0]
                addKnot sh k #corner #line [290933.527, 463019.332, 0.0]
                addKnot sh k #corner #line [291034.869, 462846.908, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293862.562, 509454.050, 0.0]
                addKnot sh k #corner #line [293856.292, 509542.806, 0.0]
                addKnot sh k #corner #line [293656.779, 509528.787, 0.0]
                addKnot sh k #corner #line [293663.059, 509439.879, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293847.063, 509675.875, 0.0]
                addKnot sh k #corner #line [293647.528, 509662.161, 0.0]
                addKnot sh k #corner #line [293653.672, 509573.243, 0.0]
                addKnot sh k #corner #line [293853.197, 509587.110, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293749.273, 511333.055, 0.0]
                addKnot sh k #corner #line [293549.516, 511323.117, 0.0]
                addKnot sh k #corner #line [293557.594, 511162.721, 0.0]
                addKnot sh k #corner #line [293757.335, 511172.904, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293741.785, 522851.059, 0.0]
                addKnot sh k #corner #line [292250.745, 522996.091, 0.0]
                addKnot sh k #corner #line [292230.385, 522797.128, 0.0]
                addKnot sh k #corner #line [293723.428, 522651.901, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293724.623, 511864.558, 0.0]
                addKnot sh k #corner #line [293524.809, 511855.863, 0.0]
                addKnot sh k #corner #line [293528.772, 511765.449, 0.0]
                addKnot sh k #corner #line [293728.581, 511774.272, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293669.431, 509350.977, 0.0]
                addKnot sh k #corner #line [292573.373, 509270.590, 0.0]
                addKnot sh k #corner #line [292587.004, 509071.058, 0.0]
                addKnot sh k #corner #line [293684.059, 509151.513, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293565.332, 533537.631, 0.0]
                addKnot sh k #corner #line [293003.997, 533652.419, 0.0]
                addKnot sh k #corner #line [292963.928, 533456.474, 0.0]
                addKnot sh k #corner #line [293526.259, 533341.483, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [292436.108, 511578.125, 0.0]
                addKnot sh k #corner #line [292446.499, 511378.393, 0.0]
                addKnot sh k #corner #line [293544.295, 511430.056, 0.0]
                addKnot sh k #corner #line [293534.893, 511629.835, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [292371.219, 524315.660, 0.0]
                addKnot sh k #corner #line [292352.840, 524116.504, 0.0]
                addKnot sh k #corner #line [293442.649, 524010.505, 0.0]
                addKnot sh k #corner #line [293462.011, 524209.565, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [292150.117, 471244.554, 0.0]
                addKnot sh k #corner #line [292240.863, 471066.323, 0.0]
                addKnot sh k #corner #line [293311.618, 471605.833, 0.0]
                addKnot sh k #corner #line [293222.216, 471783.632, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [285198.000, 514988.807, 0.0]
                addKnot sh k #corner #line [285198.000, 514788.801, 0.0]
                addKnot sh k #corner #line [292943.875, 514848.878, 0.0]
                addKnot sh k #corner #line [292943.875, 515048.884, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [291272.717, 466883.120, 0.0]
                addKnot sh k #corner #line [291435.876, 466585.651, 0.0]
                addKnot sh k #corner #line [292399.644, 467115.408, 0.0]
                addKnot sh k #corner #line [292303.944, 467289.887, 0.0]
                addKnot sh k #corner #line [291515.047, 466857.185, 0.0]
                addKnot sh k #corner #line [291448.767, 466978.026, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [292371.911, 509255.821, 0.0]
                addKnot sh k #corner #line [290578.717, 509124.310, 0.0]
                addKnot sh k #corner #line [290592.360, 508924.777, 0.0]
                addKnot sh k #corner #line [292387.540, 509056.430, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [292245.684, 511369.937, 0.0]
                addKnot sh k #corner #line [292236.329, 511568.724, 0.0]
                addKnot sh k #corner #line [292037.194, 511559.352, 0.0]
                addKnot sh k #corner #line [292046.596, 511359.573, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [291176.855, 524431.829, 0.0]
                addKnot sh k #corner #line [291158.494, 524232.671, 0.0]
                addKnot sh k #corner #line [292152.894, 524136.965, 0.0]
                addKnot sh k #corner #line [292172.158, 524335.022, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [292049.660, 523015.650, 0.0]
                addKnot sh k #corner #line [291056.276, 523112.276, 0.0]
                addKnot sh k #corner #line [291035.930, 522913.311, 0.0]
                addKnot sh k #corner #line [292031.309, 522816.492, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [291926.299, 533872.799, 0.0]
                addKnot sh k #corner #line [291313.941, 533998.021, 0.0]
                addKnot sh k #corner #line [291272.889, 533802.277, 0.0]
                addKnot sh k #corner #line [291886.230, 533676.854, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [289092.049, 537807.880, 0.0]
                addKnot sh k #corner #line [289046.132, 537613.220, 0.0]
                addKnot sh k #corner #line [291767.379, 536958.037, 0.0]
                addKnot sh k #corner #line [291814.033, 537151.517, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [290438.318, 511484.108, 0.0]
                addKnot sh k #corner #line [290448.718, 511284.376, 0.0]
                addKnot sh k #corner #line [291347.370, 511326.667, 0.0]
                addKnot sh k #corner #line [291337.968, 511526.446, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [290555.578, 534153.100, 0.0]
                addKnot sh k #corner #line [290515.509, 533957.155, 0.0]
                addKnot sh k #corner #line [291076.944, 533842.346, 0.0]
                addKnot sh k #corner #line [291116.018, 534038.495, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [290750.454, 468280.739, 0.0]
                addKnot sh k #corner #line [290573.508, 468187.510, 0.0]
                addKnot sh k #corner #line [290651.112, 468040.467, 0.0]
                addKnot sh k #corner #line [290827.935, 468133.927, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [290392.895, 508910.149, 0.0]
                addKnot sh k #corner #line [290377.285, 509109.542, 0.0]
                addKnot sh k #corner #line [289694.727, 509059.485, 0.0]
                addKnot sh k #corner #line [289709.356, 508860.021, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [287741.301, 511357.185, 0.0]
                addKnot sh k #corner #line [287751.687, 511157.453, 0.0]
                addKnot sh k #corner #line [290247.893, 511275.937, 0.0]
                addKnot sh k #corner #line [290238.539, 511474.707, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [287416.426, 468640.478, 0.0]
                addKnot sh k #corner #line [289737.515, 469807.578, 0.0]
                addKnot sh k #corner #line [289648.552, 469986.706, 0.0]
                addKnot sh k #corner #line [287327.946, 468819.848, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [288988.017, 534473.652, 0.0]
                addKnot sh k #corner #line [288374.756, 534599.030, 0.0]
                addKnot sh k #corner #line [288333.711, 534403.313, 0.0]
                addKnot sh k #corner #line [288947.948, 534277.707, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [288897.622, 537854.763, 0.0]
                addKnot sh k #corner #line [288605.929, 537925.100, 0.0]
                addKnot sh k #corner #line [288559.046, 537730.673, 0.0]
                addKnot sh k #corner #line [288849.784, 537660.566, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [288597.674, 508979.031, 0.0]
                addKnot sh k #corner #line [287885.967, 508926.797, 0.0]
                addKnot sh k #corner #line [287899.589, 508727.298, 0.0]
                addKnot sh k #corner #line [288612.302, 508779.566, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [285750.975, 542597.600, 0.0]
                addKnot sh k #corner #line [285697.456, 542404.891, 0.0]
                addKnot sh k #corner #line [288196.186, 541697.484, 0.0]
                addKnot sh k #corner #line [288250.669, 541889.920, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [288176.867, 534639.526, 0.0]
                addKnot sh k #corner #line [286905.349, 534899.493, 0.0]
                addKnot sh k #corner #line [286865.288, 534703.593, 0.0]
                addKnot sh k #corner #line [288137.766, 534443.382, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [287633.581, 538158.413, 0.0]
                addKnot sh k #corner #line [287587.943, 537964.839, 0.0]
                addKnot sh k #corner #line [287878.551, 537894.763, 0.0]
                addKnot sh k #corner #line [287925.434, 538089.191, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [287002.419, 508862.040, 0.0]
                addKnot sh k #corner #line [287017.047, 508662.575, 0.0]
                addKnot sh k #corner #line [287700.125, 508712.670, 0.0]
                addKnot sh k #corner #line [287684.502, 508912.062, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [287645.720, 539045.753, 0.0]
                addKnot sh k #corner #line [284979.462, 539714.165, 0.0]
                addKnot sh k #corner #line [284929.878, 539520.412, 0.0]
                addKnot sh k #corner #line [287597.096, 538851.754, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [287541.522, 511347.784, 0.0]
                addKnot sh k #corner #line [285045.280, 511230.276, 0.0]
                addKnot sh k #corner #line [285053.686, 511030.483, 0.0]
                addKnot sh k #corner #line [287549.939, 511147.958, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [286175.072, 534842.277, 0.0]
                addKnot sh k #corner #line [286215.146, 535038.221, 0.0]
                addKnot sh k #corner #line [281611.735, 535979.450, 0.0]
                addKnot sh k #corner #line [281571.671, 535783.504, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [285905.365, 508781.585, 0.0]
                addKnot sh k #corner #line [285193.186, 508729.329, 0.0]
                addKnot sh k #corner #line [285206.820, 508529.819, 0.0]
                addKnot sh k #corner #line [285919.993, 508582.121, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [284259.589, 543019.821, 0.0]
                addKnot sh k #corner #line [284206.059, 542827.115, 0.0]
                addKnot sh k #corner #line [285504.326, 542460.589, 0.0]
                addKnot sh k #corner #line [285558.538, 542652.080, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [284991.722, 508714.580, 0.0]
                addKnot sh k #corner #line [283198.529, 508583.058, 0.0]
                addKnot sh k #corner #line [283212.172, 508383.537, 0.0]
                addKnot sh k #corner #line [285007.355, 508515.189, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [284783.527, 539763.290, 0.0]
                addKnot sh k #corner #line [283475.993, 540091.040, 0.0]
                addKnot sh k #corner #line [283426.403, 539897.326, 0.0]
                addKnot sh k #corner #line [284735.881, 539569.046, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [280145.430, 514949.618, 0.0]
                addKnot sh k #corner #line [280147.969, 514749.631, 0.0]
                addKnot sh k #corner #line [284494.000, 514783.339, 0.0]
                addKnot sh k #corner #line [284494.000, 514983.345, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [282912.531, 543401.182, 0.0]
                addKnot sh k #corner #line [282859.023, 543208.470, 0.0]
                addKnot sh k #corner #line [284012.948, 542882.840, 0.0]
                addKnot sh k #corner #line [284067.152, 543074.301, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [283280.066, 540140.200, 0.0]
                addKnot sh k #corner #line [282118.024, 540431.478, 0.0]
                addKnot sh k #corner #line [282068.425, 540237.764, 0.0]
                addKnot sh k #corner #line [283232.406, 539945.960, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [283096.816, 508575.614, 0.0]
                addKnot sh k #corner #line [281902.029, 508487.965, 0.0]
                addKnot sh k #corner #line [281915.653, 508288.454, 0.0]
                addKnot sh k #corner #line [283112.439, 508376.223, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [282961.533, 510771.601, 0.0]
                addKnot sh k #corner #line [281766.715, 510683.977, 0.0]
                addKnot sh k #corner #line [281774.029, 510584.245, 0.0]
                addKnot sh k #corner #line [282967.845, 510671.839, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [282720.094, 543455.662, 0.0]
                addKnot sh k #corner #line [280605.150, 544054.417, 0.0]
                addKnot sh k #corner #line [280550.671, 543861.979, 0.0]
                addKnot sh k #corner #line [282664.656, 543263.497, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [281341.072, 540626.296, 0.0]
                addKnot sh k #corner #line [281293.405, 540432.057, 0.0]
                addKnot sh k #corner #line [281874.428, 540286.398, 0.0]
                addKnot sh k #corner #line [281922.097, 540480.636, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [280210.812, 511968.539, 0.0]
                addKnot sh k #corner #line [280217.303, 511768.667, 0.0]
                addKnot sh k #corner #line [281516.488, 511817.314, 0.0]
                addKnot sh k #corner #line [281519.085, 511747.947, 0.0]
                addKnot sh k #corner #line [281718.801, 511756.775, 0.0]
                addKnot sh k #corner #line [281708.770, 512024.654, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279400.830, 541111.542, 0.0]
                addKnot sh k #corner #line [279353.442, 540918.396, 0.0]
                addKnot sh k #corner #line [281098.685, 540481.906, 0.0]
                addKnot sh k #corner #line [281147.075, 540674.930, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [280436.058, 536219.833, 0.0]
                addKnot sh k #corner #line [280338.593, 536238.768, 0.0]
                addKnot sh k #corner #line [280298.724, 536043.775, 0.0]
                addKnot sh k #corner #line [280395.995, 536023.887, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [280141.860, 536279.986, 0.0]
                addKnot sh k #corner #line [279995.818, 536309.846, 0.0]
                addKnot sh k #corner #line [279955.754, 536113.900, 0.0]
                addKnot sh k #corner #line [280102.777, 536083.839, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279123.459, 511589.789, 0.0]
                addKnot sh k #corner #line [279118.302, 511727.516, 0.0]
                addKnot sh k #corner #line [280017.443, 511761.184, 0.0]
                addKnot sh k #corner #line [280009.998, 511960.032, 0.0]
                addKnot sh k #corner #line [278910.961, 511919.893, 0.0]
                addKnot sh k #corner #line [278923.656, 511580.854, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279945.436, 514948.066, 0.0]
                addKnot sh k #corner #line [276748.250, 514923.269, 0.0]
                addKnot sh k #corner #line [276748.250, 514723.263, 0.0]
                addKnot sh k #corner #line [279946.001, 514748.065, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [278436.607, 525671.059, 0.0]
                addKnot sh k #corner #line [278418.245, 525471.901, 0.0]
                addKnot sh k #corner #line [279412.683, 525376.580, 0.0]
                addKnot sh k #corner #line [279431.909, 525574.247, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279308.535, 524254.960, 0.0]
                addKnot sh k #corner #line [278315.181, 524351.582, 0.0]
                addKnot sh k #corner #line [278294.814, 524152.619, 0.0]
                addKnot sh k #corner #line [279290.174, 524055.802, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279308.012, 508297.515, 0.0]
                addKnot sh k #corner #line [279298.468, 508430.637, 0.0]
                addKnot sh k #corner #line [279118.614, 508417.822, 0.0]
                addKnot sh k #corner #line [279110.544, 508283.271, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279296.912, 508452.474, 0.0]
                addKnot sh k #corner #line [279290.680, 508541.034, 0.0]
                addKnot sh k #corner #line [279125.306, 508529.396, 0.0]
                addKnot sh k #corner #line [279119.945, 508440.020, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279289.112, 508563.596, 0.0]
                addKnot sh k #corner #line [279279.918, 508696.743, 0.0]
                addKnot sh k #corner #line [279134.745, 508686.781, 0.0]
                addKnot sh k #corner #line [279126.680, 508552.308, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279136.049, 508708.524, 0.0]
                addKnot sh k #corner #line [279278.448, 508718.170, 0.0]
                addKnot sh k #corner #line [279272.448, 508806.746, 0.0]
                addKnot sh k #corner #line [279141.408, 508797.870, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279156.997, 510277.694, 0.0]
                addKnot sh k #corner #line [278984.367, 510268.544, 0.0]
                addKnot sh k #corner #line [278993.258, 510102.516, 0.0]
                addKnot sh k #corner #line [279145.971, 510110.778, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279107.534, 508283.053, 0.0]
                addKnot sh k #corner #line [276516.498, 508093.020, 0.0]
                addKnot sh k #corner #line [276530.113, 507893.497, 0.0]
                addKnot sh k #corner #line [279123.151, 508083.661, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [278237.546, 525690.422, 0.0]
                addKnot sh k #corner #line [277143.312, 525796.856, 0.0]
                addKnot sh k #corner #line [277123.948, 525597.796, 0.0]
                addKnot sh k #corner #line [278217.191, 525491.461, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [278114.097, 524371.141, 0.0]
                addKnot sh k #corner #line [276623.059, 524516.166, 0.0]
                addKnot sh k #corner #line [276602.702, 524317.209, 0.0]
                addKnot sh k #corner #line [278095.742, 524171.983, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268202.099, 529232.454, 0.0]
                addKnot sh k #corner #line [269213.288, 529106.613, 0.0]
                addKnot sh k #corner #line [269243.936, 529344.650, 0.0]
                addKnot sh k #corner #line [268231.738, 529470.617, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268951.505, 526734.340, 0.0]
                addKnot sh k #corner #line [267937.577, 526832.964, 0.0]
                addKnot sh k #corner #line [267914.342, 526594.091, 0.0]
                addKnot sh k #corner #line [268929.252, 526495.372, 0.0]
                close sh k
                updateShape sh
                addModifier sh (Extrude amount:extrudeHeight capStart:true capEnd:true)
                pLayer.addNode sh
                append created sh
                -- DQ1F_PATCH_LINING_WALLS_001: 39 polygons (10.02 m^2)
                sh = splineShape name:"DQ1F_PATCH_LINING_WALLS_001"
                sh.wirecolor = (color 220 195 150)
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [333262.963, 453920.691, 0.0]
                addKnot sh k #corner #line [333141.057, 453762.139, 0.0]
                addKnot sh k #corner #line [334024.778, 453092.938, 0.0]
                addKnot sh k #corner #line [334144.545, 453253.112, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [333058.637, 453825.553, 0.0]
                addKnot sh k #corner #line [333180.542, 453984.107, 0.0]
                addKnot sh k #corner #line [332951.668, 454161.106, 0.0]
                addKnot sh k #corner #line [332829.173, 454003.008, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [329077.386, 457372.687, 0.0]
                addKnot sh k #corner #line [328944.340, 457223.358, 0.0]
                addKnot sh k #corner #line [329528.622, 456711.288, 0.0]
                addKnot sh k #corner #line [329659.845, 456862.220, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [328532.480, 457859.546, 0.0]
                addKnot sh k #corner #line [328398.678, 457710.896, 0.0]
                addKnot sh k #corner #line [328866.507, 457292.336, 0.0]
                addKnot sh k #corner #line [328999.552, 457441.665, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [326726.443, 459269.028, 0.0]
                addKnot sh k #corner #line [327373.618, 458652.277, 0.0]
                addKnot sh k #corner #line [327511.595, 458797.061, 0.0]
                addKnot sh k #corner #line [326864.885, 459413.368, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [326651.148, 459340.783, 0.0]
                addKnot sh k #corner #line [326789.590, 459485.124, 0.0]
                addKnot sh k #corner #line [326433.255, 459824.707, 0.0]
                addKnot sh k #corner #line [326295.278, 459679.923, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [322854.853, 419922.568, 0.0]
                addKnot sh k #corner #line [321847.248, 420538.090, 0.0]
                addKnot sh k #corner #line [321742.404, 420367.774, 0.0]
                addKnot sh k #corner #line [322414.315, 419955.740, 0.0]
                addKnot sh k #corner #line [323089.321, 419548.136, 0.0]
                addKnot sh k #corner #line [323767.100, 419145.160, 0.0]
                addKnot sh k #corner #line [324788.603, 418549.585, 0.0]
                addKnot sh k #corner #line [324888.747, 418722.707, 0.0]
                addKnot sh k #corner #line [323868.722, 419317.419, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [323164.571, 463197.375, 0.0]
                addKnot sh k #corner #line [323090.097, 463279.039, 0.0]
                addKnot sh k #corner #line [322942.334, 463144.283, 0.0]
                addKnot sh k #corner #line [323015.422, 463064.064, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [322896.385, 463492.810, 0.0]
                addKnot sh k #corner #line [322748.009, 463358.673, 0.0]
                addKnot sh k #corner #line [322926.999, 463161.114, 0.0]
                addKnot sh k #corner #line [323075.083, 463295.574, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [322468.192, 463971.476, 0.0]
                addKnot sh k #corner #line [322318.685, 463838.658, 0.0]
                addKnot sh k #corner #line [322733.155, 463375.160, 0.0]
                addKnot sh k #corner #line [322881.794, 463508.950, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [322215.613, 463955.163, 0.0]
                addKnot sh k #corner #line [322303.763, 463855.471, 0.0]
                addKnot sh k #corner #line [322453.586, 463987.990, 0.0]
                addKnot sh k #corner #line [322365.421, 464087.668, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [317469.302, 470220.852, 0.0]
                addKnot sh k #corner #line [317307.069, 470103.890, 0.0]
                addKnot sh k #corner #line [317834.560, 469378.870, 0.0]
                addKnot sh k #corner #line [318497.868, 468491.346, 0.0]
                addKnot sh k #corner #line [318657.387, 468611.984, 0.0]
                addKnot sh k #corner #line [318124.245, 469323.264, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [315226.712, 424964.481, 0.0]
                addKnot sh k #corner #line [314419.085, 425552.704, 0.0]
                addKnot sh k #corner #line [314300.858, 425391.390, 0.0]
                addKnot sh k #corner #line [314839.414, 424997.913, 0.0]
                addKnot sh k #corner #line [315385.168, 424604.169, 0.0]
                addKnot sh k #corner #line [316196.572, 424027.873, 0.0]
                addKnot sh k #corner #line [316743.207, 423645.700, 0.0]
                addKnot sh k #corner #line [316857.560, 423809.783, 0.0]
                addKnot sh k #corner #line [316039.559, 424383.491, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [307284.086, 542132.827, 0.0]
                addKnot sh k #corner #line [307061.636, 541508.881, 0.0]
                addKnot sh k #corner #line [307250.163, 541442.118, 0.0]
                addKnot sh k #corner #line [307474.055, 542070.074, 0.0]
                addKnot sh k #corner #line [307703.318, 542696.090, 0.0]
                addKnot sh k #corner #line [308057.244, 543631.375, 0.0]
                addKnot sh k #corner #line [308299.858, 544252.339, 0.0]
                addKnot sh k #corner #line [308113.729, 544325.520, 0.0]
                addKnot sh k #corner #line [307870.648, 543703.360, 0.0]
                addKnot sh k #corner #line [307632.751, 543078.740, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [307609.050, 430981.115, 0.0]
                addKnot sh k #corner #line [307232.085, 431307.834, 0.0]
                addKnot sh k #corner #line [306557.402, 431900.244, 0.0]
                addKnot sh k #corner #line [306424.733, 431750.581, 0.0]
                addKnot sh k #corner #line [307100.758, 431156.992, 0.0]
                addKnot sh k #corner #line [307478.061, 430829.981, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [305001.238, 433303.166, 0.0]
                addKnot sh k #corner #line [304269.589, 433981.457, 0.0]
                addKnot sh k #corner #line [304133.291, 433835.092, 0.0]
                addKnot sh k #corner #line [304865.922, 433155.892, 0.0]
                addKnot sh k #corner #line [305234.667, 432818.600, 0.0]
                addKnot sh k #corner #line [305604.913, 432482.955, 0.0]
                addKnot sh k #corner #line [306272.076, 431885.914, 0.0]
                addKnot sh k #corner #line [306404.745, 432035.576, 0.0]
                addKnot sh k #corner #line [305738.910, 432631.430, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [302881.603, 518075.411, 0.0]
                addKnot sh k #corner #line [302681.690, 518081.300, 0.0]
                addKnot sh k #corner #line [302673.128, 517792.040, 0.0]
                addKnot sh k #corner #line [302873.082, 517786.149, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [302644.286, 515474.024, 0.0]
                addKnot sh k #corner #line [302843.429, 515474.531, 0.0]
                addKnot sh k #corner #line [302848.235, 516520.104, 0.0]
                addKnot sh k #corner #line [302857.850, 517142.304, 0.0]
                addKnot sh k #corner #line [302872.441, 517764.408, 0.0]
                addKnot sh k #corner #line [302672.544, 517769.496, 0.0]
                addKnot sh k #corner #line [302659.208, 517212.634, 0.0]
                addKnot sh k #corner #line [302649.595, 516633.142, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [298346.442, 439955.651, 0.0]
                addKnot sh k #corner #line [298198.853, 439820.677, 0.0]
                addKnot sh k #corner #line [299014.175, 438943.273, 0.0]
                addKnot sh k #corner #line [299160.144, 439079.995, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [297139.137, 441289.840, 0.0]
                addKnot sh k #corner #line [296989.954, 441156.632, 0.0]
                addKnot sh k #corner #line [297791.228, 440266.390, 0.0]
                addKnot sh k #corner #line [297938.816, 440401.364, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [291605.458, 448015.900, 0.0]
                addKnot sh k #corner #line [290917.123, 448932.452, 0.0]
                addKnot sh k #corner #line [290756.235, 448813.646, 0.0]
                addKnot sh k #corner #line [291446.177, 447894.947, 0.0]
                addKnot sh k #corner #line [291749.680, 447497.115, 0.0]
                addKnot sh k #corner #line [292361.726, 446705.887, 0.0]
                addKnot sh k #corner #line [292519.647, 446828.610, 0.0]
                addKnot sh k #corner #line [292213.151, 447223.012, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [290498.915, 449498.775, 0.0]
                addKnot sh k #corner #line [289825.194, 450426.678, 0.0]
                addKnot sh k #corner #line [289662.992, 450309.673, 0.0]
                addKnot sh k #corner #line [290338.028, 449379.967, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [285105.523, 457561.790, 0.0]
                addKnot sh k #corner #line [284933.074, 457460.439, 0.0]
                addKnot sh k #corner #line [285436.852, 456639.479, 0.0]
                addKnot sh k #corner #line [285777.259, 456093.431, 0.0]
                addKnot sh k #corner #line [286467.152, 455007.389, 0.0]
                addKnot sh k #corner #line [286635.514, 455115.343, 0.0]
                addKnot sh k #corner #line [285946.681, 456199.715, 0.0]
                addKnot sh k #corner #line [285606.871, 456744.804, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [284137.493, 458790.716, 0.0]
                addKnot sh k #corner #line [284211.557, 458664.911, 0.0]
                addKnot sh k #corner #line [284383.668, 458766.063, 0.0]
                addKnot sh k #corner #line [284309.604, 458891.868, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [283534.601, 460229.045, 0.0]
                addKnot sh k #corner #line [283360.957, 460129.808, 0.0]
                addKnot sh k #corner #line [283832.159, 459311.853, 0.0]
                addKnot sh k #corner #line [284004.584, 459413.195, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279010.748, 469044.960, 0.0]
                addKnot sh k #corner #line [278828.674, 468962.200, 0.0]
                addKnot sh k #corner #line [279312.690, 467920.041, 0.0]
                addKnot sh k #corner #line [279493.764, 468004.965, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [278253.443, 470733.617, 0.0]
                addKnot sh k #corner #line [278070.398, 470653.028, 0.0]
                addKnot sh k #corner #line [278537.355, 469603.088, 0.0]
                addKnot sh k #corner #line [278719.426, 469685.856, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [275482.369, 554166.596, 0.0]
                addKnot sh k #corner #line [275256.646, 553545.013, 0.0]
                addKnot sh k #corner #line [275444.735, 553477.025, 0.0]
                addKnot sh k #corner #line [275787.180, 554415.640, 0.0]
                addKnot sh k #corner #line [276020.127, 555039.669, 0.0]
                addKnot sh k #corner #line [276497.144, 556283.512, 0.0]
                addKnot sh k #corner #line [276310.727, 556355.960, 0.0]
                addKnot sh k #corner #line [275832.966, 555110.171, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [273154.048, 547093.918, 0.0]
                addKnot sh k #corner #line [272975.231, 546476.399, 0.0]
                addKnot sh k #corner #line [273167.669, 546421.917, 0.0]
                addKnot sh k #corner #line [273441.633, 547362.669, 0.0]
                addKnot sh k #corner #line [273632.594, 548000.799, 0.0]
                addKnot sh k #corner #line [273441.075, 548058.422, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [272610.442, 545173.539, 0.0]
                addKnot sh k #corner #line [272803.280, 545120.495, 0.0]
                addKnot sh k #corner #line [272975.897, 545744.511, 0.0]
                addKnot sh k #corner #line [272783.460, 545798.995, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [270984.470, 538409.556, 0.0]
                addKnot sh k #corner #line [271180.415, 538369.485, 0.0]
                addKnot sh k #corner #line [271419.283, 539491.028, 0.0]
                addKnot sh k #corner #line [271223.828, 539533.422, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [270622.454, 536592.189, 0.0]
                addKnot sh k #corner #line [270818.863, 536554.460, 0.0]
                addKnot sh k #corner #line [271039.390, 537679.754, 0.0]
                addKnot sh k #corner #line [270843.445, 537719.826, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269589.706, 502731.084, 0.0]
                addKnot sh k #corner #line [269390.968, 502708.638, 0.0]
                addKnot sh k #corner #line [269529.250, 501567.917, 0.0]
                addKnot sh k #corner #line [269727.705, 501592.729, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269523.268, 527942.251, 0.0]
                addKnot sh k #corner #line [269325.474, 527964.019, 0.0]
                addKnot sh k #corner #line [269206.283, 526822.092, 0.0]
                addKnot sh k #corner #line [269402.938, 526802.952, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269391.290, 504571.111, 0.0]
                addKnot sh k #corner #line [269192.301, 504551.031, 0.0]
                addKnot sh k #corner #line [269311.951, 503408.206, 0.0]
                addKnot sh k #corner #line [269510.688, 503430.652, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269033.802, 524975.852, 0.0]
                addKnot sh k #corner #line [269233.091, 524959.009, 0.0]
                addKnot sh k #corner #line [269334.774, 526102.240, 0.0]
                addKnot sh k #corner #line [269135.712, 526121.598, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268852.816, 514158.438, 0.0]
                addKnot sh k #corner #line [268652.800, 514158.438, 0.0]
                addKnot sh k #corner #line [268666.118, 513360.429, 0.0]
                addKnot sh k #corner #line [268866.080, 513364.344, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268643.200, 515712.406, 0.0]
                addKnot sh k #corner #line [268843.183, 515712.406, 0.0]
                addKnot sh k #corner #line [268846.666, 516508.626, 0.0]
                addKnot sh k #corner #line [268646.671, 516510.078, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268645.119, 515008.406, 0.0]
                addKnot sh k #corner #line [268646.044, 514862.438, 0.0]
                addKnot sh k #corner #line [268845.668, 514862.438, 0.0]
                addKnot sh k #corner #line [268844.855, 515008.406, 0.0]
                close sh k
                updateShape sh
                addModifier sh (Extrude amount:extrudeHeight capStart:true capEnd:true)
                pLayer.addNode sh
                append created sh
                -- DQ1F_PATCH_MASONRY_DIFF_001: 14 polygons (8.90 m^2)
                sh = splineShape name:"DQ1F_PATCH_MASONRY_DIFF_001"
                sh.wirecolor = (color 196 172 206)
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [322603.250, 435582.938, 0.0]
                addKnot sh k #corner #line [322721.250, 435744.938, 0.0]
                addKnot sh k #corner #line [322551.250, 435866.938, 0.0]
                addKnot sh k #corner #line [322431.250, 435706.938, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [321345.250, 436758.938, 0.0]
                addKnot sh k #corner #line [316515.250, 440626.938, 0.0]
                addKnot sh k #corner #line [316383.250, 440476.938, 0.0]
                addKnot sh k #corner #line [321225.250, 436598.938, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [317913.250, 469276.938, 0.0]
                addKnot sh k #corner #line [317795.250, 469436.938, 0.0]
                addKnot sh k #corner #line [316507.421, 468485.844, 0.0]
                addKnot sh k #corner #line [316625.609, 468325.790, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [316021.554, 468127.020, 0.0]
                addKnot sh k #corner #line [310554.760, 464089.658, 0.0]
                addKnot sh k #corner #line [310673.373, 463929.029, 0.0]
                addKnot sh k #corner #line [316139.777, 467966.919, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [314875.250, 442058.937, 0.0]
                addKnot sh k #corner #line [314741.250, 441908.938, 0.0]
                addKnot sh k #corner #line [314887.414, 441780.638, 0.0]
                addKnot sh k #corner #line [314921.645, 441799.878, 0.0]
                addKnot sh k #corner #line [314944.401, 441805.844, 0.0]
                addKnot sh k #corner #line [314967.884, 441807.257, 0.0]
                addKnot sh k #corner #line [314991.192, 441804.060, 0.0]
                addKnot sh k #corner #line [315013.428, 441796.378, 0.0]
                addKnot sh k #corner #line [315042.922, 441777.134, 0.0]
                addKnot sh k #corner #line [315192.578, 441644.447, 0.0]
                addKnot sh k #corner #line [315215.214, 441617.473, 0.0]
                addKnot sh k #corner #line [315229.046, 441585.089, 0.0]
                addKnot sh k #corner #line [315232.882, 441550.086, 0.0]
                addKnot sh k #corner #line [315226.392, 441515.475, 0.0]
                addKnot sh k #corner #line [315214.255, 441489.655, 0.0]
                addKnot sh k #corner #line [315249.250, 441458.938, 0.0]
                addKnot sh k #corner #line [315381.250, 441608.938, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [311845.250, 462058.938, 0.0]
                addKnot sh k #corner #line [312003.250, 462180.938, 0.0]
                addKnot sh k #corner #line [311805.250, 462434.938, 0.0]
                addKnot sh k #corner #line [311647.250, 462312.938, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [307740.257, 461812.047, 0.0]
                addKnot sh k #corner #line [307731.931, 461756.724, 0.0]
                addKnot sh k #corner #line [310267.873, 463629.708, 0.0]
                addKnot sh k #corner #line [310149.291, 463790.295, 0.0]
                addKnot sh k #corner #line [307673.979, 461962.872, 0.0]
                addKnot sh k #corner #line [307730.735, 461879.788, 0.0]
                addKnot sh k #corner #line [307740.425, 461846.610, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [308829.112, 470679.376, 0.0]
                addKnot sh k #corner #line [303593.250, 467394.938, 0.0]
                addKnot sh k #corner #line [303797.250, 467072.938, 0.0]
                addKnot sh k #corner #line [303965.250, 467180.938, 0.0]
                addKnot sh k #corner #line [303869.250, 467332.938, 0.0]
                addKnot sh k #corner #line [308996.640, 470549.332, 0.0]
                addKnot sh k #corner #line [308931.861, 470564.670, 0.0]
                addKnot sh k #corner #line [308899.868, 470581.087, 0.0]
                addKnot sh k #corner #line [308874.176, 470606.245, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [307389.250, 449198.938, 0.0]
                addKnot sh k #corner #line [307520.770, 449054.427, 0.0]
                addKnot sh k #corner #line [307564.416, 449074.085, 0.0]
                addKnot sh k #corner #line [307587.671, 449077.640, 0.0]
                addKnot sh k #corner #line [307611.172, 449076.591, 0.0]
                addKnot sh k #corner #line [307634.017, 449070.977, 0.0]
                addKnot sh k #corner #line [307655.328, 449061.013, 0.0]
                addKnot sh k #corner #line [307682.649, 449038.793, 0.0]
                addKnot sh k #corner #line [307817.618, 448891.200, 0.0]
                addKnot sh k #corner #line [307837.312, 448862.007, 0.0]
                addKnot sh k #corner #line [307847.684, 448828.355, 0.0]
                addKnot sh k #corner #line [307847.841, 448793.141, 0.0]
                addKnot sh k #corner #line [307837.770, 448759.398, 0.0]
                addKnot sh k #corner #line [307819.331, 448729.442, 0.0]
                addKnot sh k #corner #line [307849.250, 448696.938, 0.0]
                addKnot sh k #corner #line [307995.250, 448832.938, 0.0]
                addKnot sh k #corner #line [307539.250, 449330.938, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [300841.250, 457214.938, 0.0]
                addKnot sh k #corner #line [300956.252, 457057.822, 0.0]
                addKnot sh k #corner #line [300996.300, 457075.213, 0.0]
                addKnot sh k #corner #line [301031.351, 457078.593, 0.0]
                addKnot sh k #corner #line [301065.875, 457071.653, 0.0]
                addKnot sh k #corner #line [301087.119, 457061.552, 0.0]
                addKnot sh k #corner #line [301105.985, 457047.501, 0.0]
                addKnot sh k #corner #line [301121.747, 457030.040, 0.0]
                addKnot sh k #corner #line [301240.560, 456869.165, 0.0]
                addKnot sh k #corner #line [301252.613, 456848.963, 0.0]
                addKnot sh k #corner #line [301260.494, 456826.797, 0.0]
                addKnot sh k #corner #line [301263.898, 456803.520, 0.0]
                addKnot sh k #corner #line [301262.696, 456780.026, 0.0]
                addKnot sh k #corner #line [301256.934, 456757.218, 0.0]
                addKnot sh k #corner #line [301246.832, 456735.972, 0.0]
                addKnot sh k #corner #line [301218.539, 456702.923, 0.0]
                addKnot sh k #corner #line [301245.250, 456666.938, 0.0]
                addKnot sh k #corner #line [301403.250, 456788.938, 0.0]
                addKnot sh k #corner #line [301003.250, 457332.938, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [296853.911, 463286.420, 0.0]
                addKnot sh k #corner #line [296609.250, 463132.938, 0.0]
                addKnot sh k #corner #line [296715.250, 462964.938, 0.0]
                addKnot sh k #corner #line [296791.920, 463013.361, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [292103.250, 460306.938, 0.0]
                addKnot sh k #corner #line [291953.250, 460544.938, 0.0]
                addKnot sh k #corner #line [291783.250, 460440.938, 0.0]
                addKnot sh k #corner #line [291933.250, 460200.938, 0.0]
                addKnot sh k #corner #line [285833.250, 456374.938, 0.0]
                addKnot sh k #corner #line [285939.250, 456206.938, 0.0]
                addKnot sh k #corner #line [295445.250, 462166.938, 0.0]
                addKnot sh k #corner #line [295339.250, 462336.938, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [290897.420, 461893.838, 0.0]
                addKnot sh k #corner #line [291001.250, 461718.937, 0.0]
                addKnot sh k #corner #line [291171.250, 461824.938, 0.0]
                addKnot sh k #corner #line [291068.025, 461994.111, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279332.386, 469548.909, 0.0]
                addKnot sh k #corner #line [285344.117, 472281.693, 0.0]
                addKnot sh k #corner #line [285389.536, 472404.807, 0.0]
                addKnot sh k #corner #line [285345.060, 472502.654, 0.0]
                addKnot sh k #corner #line [279249.444, 469731.391, 0.0]
                close sh k
                updateShape sh
                addModifier sh (Extrude amount:extrudeHeight capStart:true capEnd:true)
                pLayer.addNode sh
                append created sh
                -- DQ1F_PATCH_CURTAINWALL_MULLIONS_001: 256 polygons (2.98 m^2)
                sh = splineShape name:"DQ1F_PATCH_CURTAINWALL_MULLIONS_001"
                sh.wirecolor = (color 72 82 92)
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269961.139, 496915.077, 0.0]
                addKnot sh k #corner #line [270065.298, 497061.879, 0.0]
                addKnot sh k #corner #line [270012.286, 497099.492, 0.0]
                addKnot sh k #corner #line [269908.127, 496952.690, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [271403.172, 497176.819, 0.0]
                addKnot sh k #corner #line [271373.019, 497354.275, 0.0]
                addKnot sh k #corner #line [271308.938, 497343.387, 0.0]
                addKnot sh k #corner #line [271339.091, 497165.930, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [272863.348, 497418.370, 0.0]
                addKnot sh k #corner #line [272833.195, 497595.826, 0.0]
                addKnot sh k #corner #line [272769.113, 497584.938, 0.0]
                addKnot sh k #corner #line [272799.266, 497407.481, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [274323.523, 497659.921, 0.0]
                addKnot sh k #corner #line [274293.370, 497837.378, 0.0]
                addKnot sh k #corner #line [274229.288, 497826.489, 0.0]
                addKnot sh k #corner #line [274259.441, 497649.033, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269696.562, 498402.875, 0.0]
                addKnot sh k #corner #line [269874.018, 498433.028, 0.0]
                addKnot sh k #corner #line [269863.130, 498497.110, 0.0]
                addKnot sh k #corner #line [269685.673, 498466.957, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269470.487, 499931.135, 0.0]
                addKnot sh k #corner #line [269647.943, 499961.288, 0.0]
                addKnot sh k #corner #line [269637.055, 500025.369, 0.0]
                addKnot sh k #corner #line [269459.598, 499995.216, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269265.457, 501462.360, 0.0]
                addKnot sh k #corner #line [269442.913, 501492.513, 0.0]
                addKnot sh k #corner #line [269432.025, 501556.594, 0.0]
                addKnot sh k #corner #line [269254.568, 501526.441, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269081.511, 502996.260, 0.0]
                addKnot sh k #corner #line [269258.967, 503026.414, 0.0]
                addKnot sh k #corner #line [269248.078, 503090.495, 0.0]
                addKnot sh k #corner #line [269070.622, 503060.342, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268924.378, 504457.697, 0.0]
                addKnot sh k #corner #line [269103.494, 504475.512, 0.0]
                addKnot sh k #corner #line [269097.061, 504540.193, 0.0]
                addKnot sh k #corner #line [268917.945, 504522.378, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268788.104, 505921.359, 0.0]
                addKnot sh k #corner #line [268967.220, 505939.174, 0.0]
                addKnot sh k #corner #line [268960.787, 506003.854, 0.0]
                addKnot sh k #corner #line [268781.671, 505986.039, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268671.001, 507386.678, 0.0]
                addKnot sh k #corner #line [268850.117, 507404.493, 0.0]
                addKnot sh k #corner #line [268843.684, 507469.174, 0.0]
                addKnot sh k #corner #line [268664.567, 507451.359, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268570.793, 508871.602, 0.0]
                addKnot sh k #corner #line [268750.467, 508882.429, 0.0]
                addKnot sh k #corner #line [268746.557, 508947.312, 0.0]
                addKnot sh k #corner #line [268566.883, 508936.484, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268491.398, 510359.952, 0.0]
                addKnot sh k #corner #line [268671.072, 510370.780, 0.0]
                addKnot sh k #corner #line [268667.162, 510435.662, 0.0]
                addKnot sh k #corner #line [268487.488, 510424.835, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268431.764, 511849.226, 0.0]
                addKnot sh k #corner #line [268611.438, 511860.054, 0.0]
                addKnot sh k #corner #line [268607.528, 511924.936, 0.0]
                addKnot sh k #corner #line [268427.854, 511914.108, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268391.900, 513339.160, 0.0]
                addKnot sh k #corner #line [268571.574, 513349.987, 0.0]
                addKnot sh k #corner #line [268567.664, 513414.870, 0.0]
                addKnot sh k #corner #line [268387.990, 513404.042, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268370.391, 514795.658, 0.0]
                addKnot sh k #corner #line [268550.386, 514797.003, 0.0]
                addKnot sh k #corner #line [268549.900, 514862.001, 0.0]
                addKnot sh k #corner #line [268369.905, 514860.656, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268368.972, 515010.670, 0.0]
                addKnot sh k #corner #line [268548.967, 515012.015, 0.0]
                addKnot sh k #corner #line [268548.481, 515077.013, 0.0]
                addKnot sh k #corner #line [268368.486, 515075.669, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268370.504, 516417.831, 0.0]
                addKnot sh k #corner #line [268550.499, 516419.176, 0.0]
                addKnot sh k #corner #line [268550.013, 516484.175, 0.0]
                addKnot sh k #corner #line [268370.018, 516482.830, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268390.223, 517856.140, 0.0]
                addKnot sh k #corner #line [268570.218, 517857.485, 0.0]
                addKnot sh k #corner #line [268569.732, 517922.483, 0.0]
                addKnot sh k #corner #line [268389.737, 517921.138, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268428.363, 519294.078, 0.0]
                addKnot sh k #corner #line [268608.358, 519295.423, 0.0]
                addKnot sh k #corner #line [268607.873, 519360.421, 0.0]
                addKnot sh k #corner #line [268427.878, 519359.076, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268484.919, 520731.410, 0.0]
                addKnot sh k #corner #line [268664.914, 520732.754, 0.0]
                addKnot sh k #corner #line [268664.428, 520797.753, 0.0]
                addKnot sh k #corner #line [268484.433, 520796.408, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268559.880, 522167.899, 0.0]
                addKnot sh k #corner #line [268739.875, 522169.244, 0.0]
                addKnot sh k #corner #line [268739.389, 522234.242, 0.0]
                addKnot sh k #corner #line [268559.394, 522232.897, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268653.234, 523603.310, 0.0]
                addKnot sh k #corner #line [268833.229, 523604.655, 0.0]
                addKnot sh k #corner #line [268832.743, 523669.653, 0.0]
                addKnot sh k #corner #line [268652.749, 523668.308, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268764.967, 525037.408, 0.0]
                addKnot sh k #corner #line [268944.962, 525038.753, 0.0]
                addKnot sh k #corner #line [268944.476, 525103.751, 0.0]
                addKnot sh k #corner #line [268764.481, 525102.406, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268888.429, 526434.019, 0.0]
                addKnot sh k #corner #line [269067.578, 526416.539, 0.0]
                addKnot sh k #corner #line [269073.890, 526481.232, 0.0]
                addKnot sh k #corner #line [268894.645, 526497.733, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269043.467, 527928.490, 0.0]
                addKnot sh k #corner #line [269077.041, 527925.214, 0.0]
                addKnot sh k #corner #line [269083.856, 527989.857, 0.0]
                addKnot sh k #corner #line [269049.779, 527993.182, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269387.463, 529327.540, 0.0]
                addKnot sh k #corner #line [269395.443, 529392.048, 0.0]
                addKnot sh k #corner #line [269216.805, 529414.146, 0.0]
                addKnot sh k #corner #line [269208.872, 529350.021, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269397.115, 530791.444, 0.0]
                addKnot sh k #corner #line [269576.264, 530773.964, 0.0]
                addKnot sh k #corner #line [269582.576, 530838.657, 0.0]
                addKnot sh k #corner #line [269403.427, 530856.137, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269604.837, 532252.852, 0.0]
                addKnot sh k #corner #line [269782.845, 532226.148, 0.0]
                addKnot sh k #corner #line [269792.488, 532290.429, 0.0]
                addKnot sh k #corner #line [269614.480, 532317.133, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269838.826, 533720.986, 0.0]
                addKnot sh k #corner #line [270017.976, 533703.506, 0.0]
                addKnot sh k #corner #line [270024.288, 533768.199, 0.0]
                addKnot sh k #corner #line [269845.139, 533785.679, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [270082.449, 535178.649, 0.0]
                addKnot sh k #corner #line [270259.690, 535147.254, 0.0]
                addKnot sh k #corner #line [270271.027, 535211.258, 0.0]
                addKnot sh k #corner #line [270093.786, 535242.652, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [270350.914, 536640.436, 0.0]
                addKnot sh k #corner #line [270527.717, 536606.662, 0.0]
                addKnot sh k #corner #line [270539.913, 536670.508, 0.0]
                addKnot sh k #corner #line [270363.110, 536704.281, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [270637.066, 538090.497, 0.0]
                addKnot sh k #corner #line [270813.408, 538054.390, 0.0]
                addKnot sh k #corner #line [270826.446, 538118.068, 0.0]
                addKnot sh k #corner #line [270650.105, 538154.175, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [270941.088, 539529.322, 0.0]
                addKnot sh k #corner #line [271117.430, 539493.215, 0.0]
                addKnot sh k #corner #line [271130.468, 539556.894, 0.0]
                addKnot sh k #corner #line [270954.127, 539593.001, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [271263.926, 540964.043, 0.0]
                addKnot sh k #corner #line [271440.267, 540927.936, 0.0]
                addKnot sh k #corner #line [271453.306, 540991.615, 0.0]
                addKnot sh k #corner #line [271276.964, 541027.722, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [271605.523, 542394.414, 0.0]
                addKnot sh k #corner #line [271781.864, 542358.307, 0.0]
                addKnot sh k #corner #line [271794.903, 542421.986, 0.0]
                addKnot sh k #corner #line [271618.562, 542458.093, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [271965.822, 543820.188, 0.0]
                addKnot sh k #corner #line [272142.163, 543784.081, 0.0]
                addKnot sh k #corner #line [272155.202, 543847.760, 0.0]
                addKnot sh k #corner #line [271978.861, 543883.867, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [272344.760, 545241.123, 0.0]
                addKnot sh k #corner #line [272521.102, 545205.016, 0.0]
                addKnot sh k #corner #line [272534.140, 545268.695, 0.0]
                addKnot sh k #corner #line [272357.799, 545304.802, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [272739.119, 546654.312, 0.0]
                addKnot sh k #corner #line [272912.082, 546604.475, 0.0]
                addKnot sh k #corner #line [272930.079, 546666.934, 0.0]
                addKnot sh k #corner #line [272757.116, 546716.771, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [273154.826, 548063.846, 0.0]
                addKnot sh k #corner #line [273327.789, 548014.009, 0.0]
                addKnot sh k #corner #line [273345.785, 548076.468, 0.0]
                addKnot sh k #corner #line [273172.822, 548126.305, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [273588.941, 549467.819, 0.0]
                addKnot sh k #corner #line [273761.905, 549417.982, 0.0]
                addKnot sh k #corner #line [273779.901, 549480.441, 0.0]
                addKnot sh k #corner #line [273606.938, 549530.278, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [274041.392, 550865.992, 0.0]
                addKnot sh k #corner #line [274214.355, 550816.155, 0.0]
                addKnot sh k #corner #line [274232.352, 550878.614, 0.0]
                addKnot sh k #corner #line [274059.389, 550928.451, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [274512.100, 552258.124, 0.0]
                addKnot sh k #corner #line [274685.063, 552208.287, 0.0]
                addKnot sh k #corner #line [274703.060, 552270.746, 0.0]
                addKnot sh k #corner #line [274530.097, 552320.583, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [282441.987, 461197.287, 0.0]
                addKnot sh k #corner #line [282603.869, 461275.989, 0.0]
                addKnot sh k #corner #line [282575.449, 461334.447, 0.0]
                addKnot sh k #corner #line [282413.566, 461255.744, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [281732.227, 462498.842, 0.0]
                addKnot sh k #corner #line [281894.109, 462577.545, 0.0]
                addKnot sh k #corner #line [281865.689, 462636.003, 0.0]
                addKnot sh k #corner #line [281703.807, 462557.300, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [281039.711, 463809.654, 0.0]
                addKnot sh k #corner #line [281201.593, 463888.357, 0.0]
                addKnot sh k #corner #line [281173.173, 463946.814, 0.0]
                addKnot sh k #corner #line [281011.290, 463868.112, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [280364.559, 465129.494, 0.0]
                addKnot sh k #corner #line [280526.441, 465208.196, 0.0]
                addKnot sh k #corner #line [280498.021, 465266.654, 0.0]
                addKnot sh k #corner #line [280336.139, 465187.951, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279706.889, 466458.131, 0.0]
                addKnot sh k #corner #line [279868.772, 466536.833, 0.0]
                addKnot sh k #corner #line [279840.351, 466595.291, 0.0]
                addKnot sh k #corner #line [279678.469, 466516.588, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279066.816, 467795.334, 0.0]
                addKnot sh k #corner #line [279228.699, 467874.037, 0.0]
                addKnot sh k #corner #line [279200.278, 467932.494, 0.0]
                addKnot sh k #corner #line [279038.396, 467853.792, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [278444.451, 469140.870, 0.0]
                addKnot sh k #corner #line [278606.334, 469219.573, 0.0]
                addKnot sh k #corner #line [278577.913, 469278.031, 0.0]
                addKnot sh k #corner #line [278416.031, 469199.328, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [277814.814, 470551.737, 0.0]
                addKnot sh k #corner #line [277976.696, 470630.440, 0.0]
                addKnot sh k #corner #line [277948.276, 470688.898, 0.0]
                addKnot sh k #corner #line [277786.393, 470610.195, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [277204.645, 471971.133, 0.0]
                addKnot sh k #corner #line [277366.528, 472049.836, 0.0]
                addKnot sh k #corner #line [277338.107, 472108.293, 0.0]
                addKnot sh k #corner #line [277176.225, 472029.591, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [276612.231, 473397.887, 0.0]
                addKnot sh k #corner #line [276779.051, 473465.497, 0.0]
                addKnot sh k #corner #line [276754.637, 473525.738, 0.0]
                addKnot sh k #corner #line [276587.817, 473458.128, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [276031.499, 474809.318, 0.0]
                addKnot sh k #corner #line [276201.618, 474750.502, 0.0]
                addKnot sh k #corner #line [276222.857, 474811.934, 0.0]
                addKnot sh k #corner #line [276052.738, 474870.750, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [277364.485, 475358.452, 0.0]
                addKnot sh k #corner #line [277432.095, 475191.632, 0.0]
                addKnot sh k #corner #line [277492.335, 475216.047, 0.0]
                addKnot sh k #corner #line [277424.726, 475382.867, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [278742.031, 475899.538, 0.0]
                addKnot sh k #corner #line [278809.641, 475732.718, 0.0]
                addKnot sh k #corner #line [278869.882, 475757.133, 0.0]
                addKnot sh k #corner #line [278802.272, 475923.952, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [280119.578, 476440.624, 0.0]
                addKnot sh k #corner #line [280187.188, 476273.804, 0.0]
                addKnot sh k #corner #line [280247.428, 476298.219, 0.0]
                addKnot sh k #corner #line [280179.818, 476465.038, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [281497.124, 476981.710, 0.0]
                addKnot sh k #corner #line [281564.734, 476814.890, 0.0]
                addKnot sh k #corner #line [281624.975, 476839.304, 0.0]
                addKnot sh k #corner #line [281557.365, 477006.124, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [282844.546, 477510.587, 0.0]
                addKnot sh k #corner #line [282912.156, 477343.767, 0.0]
                addKnot sh k #corner #line [282972.397, 477368.182, 0.0]
                addKnot sh k #corner #line [282904.787, 477535.001, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [282910.499, 477584.802, 0.0]
                addKnot sh k #corner #line [283077.318, 477652.412, 0.0]
                addKnot sh k #corner #line [283052.904, 477712.653, 0.0]
                addKnot sh k #corner #line [282886.084, 477645.043, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [282431.160, 478840.814, 0.0]
                addKnot sh k #corner #line [282599.758, 478903.857, 0.0]
                addKnot sh k #corner #line [282576.993, 478964.740, 0.0]
                addKnot sh k #corner #line [282408.394, 478901.697, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [281950.272, 480152.344, 0.0]
                addKnot sh k #corner #line [282118.871, 480215.387, 0.0]
                addKnot sh k #corner #line [282096.105, 480276.270, 0.0]
                addKnot sh k #corner #line [281927.507, 480213.226, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [281486.892, 481470.161, 0.0]
                addKnot sh k #corner #line [281655.491, 481533.204, 0.0]
                addKnot sh k #corner #line [281632.725, 481594.087, 0.0]
                addKnot sh k #corner #line [281464.127, 481531.043, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [281041.102, 482794.031, 0.0]
                addKnot sh k #corner #line [281209.701, 482857.074, 0.0]
                addKnot sh k #corner #line [281186.935, 482917.957, 0.0]
                addKnot sh k #corner #line [281018.336, 482854.914, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [280612.980, 484123.721, 0.0]
                addKnot sh k #corner #line [280781.579, 484186.764, 0.0]
                addKnot sh k #corner #line [280758.813, 484247.647, 0.0]
                addKnot sh k #corner #line [280590.214, 484184.604, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [280077.622, 485878.876, 0.0]
                addKnot sh k #corner #line [280246.221, 485941.919, 0.0]
                addKnot sh k #corner #line [280223.455, 486002.802, 0.0]
                addKnot sh k #corner #line [280054.856, 485939.759, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279562.774, 487680.257, 0.0]
                addKnot sh k #corner #line [279731.373, 487743.301, 0.0]
                addKnot sh k #corner #line [279708.607, 487804.184, 0.0]
                addKnot sh k #corner #line [279540.008, 487741.140, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [279079.388, 489479.781, 0.0]
                addKnot sh k #corner #line [279253.728, 489524.561, 0.0]
                addKnot sh k #corner #line [279237.558, 489587.518, 0.0]
                addKnot sh k #corner #line [279063.217, 489542.737, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [278637.488, 491260.539, 0.0]
                addKnot sh k #corner #line [278811.829, 491305.319, 0.0]
                addKnot sh k #corner #line [278795.659, 491368.276, 0.0]
                addKnot sh k #corner #line [278621.318, 491323.495, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [278323.181, 492618.508, 0.0]
                addKnot sh k #corner #line [278497.522, 492663.289, 0.0]
                addKnot sh k #corner #line [278481.351, 492726.245, 0.0]
                addKnot sh k #corner #line [278307.010, 492681.465, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [278026.908, 493980.526, 0.0]
                addKnot sh k #corner #line [278201.249, 494025.306, 0.0]
                addKnot sh k #corner #line [278185.078, 494088.262, 0.0]
                addKnot sh k #corner #line [278010.737, 494043.482, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [277748.721, 495346.352, 0.0]
                addKnot sh k #corner #line [277923.062, 495391.132, 0.0]
                addKnot sh k #corner #line [277906.891, 495454.089, 0.0]
                addKnot sh k #corner #line [277732.550, 495409.308, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [277488.669, 496715.747, 0.0]
                addKnot sh k #corner #line [277663.010, 496760.527, 0.0]
                addKnot sh k #corner #line [277646.840, 496823.484, 0.0]
                addKnot sh k #corner #line [277472.499, 496778.703, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [275783.698, 497901.473, 0.0]
                addKnot sh k #corner #line [275753.545, 498078.929, 0.0]
                addKnot sh k #corner #line [275689.464, 498068.040, 0.0]
                addKnot sh k #corner #line [275719.617, 497890.584, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [277250.250, 498053.972, 0.0]
                addKnot sh k #corner #line [277427.707, 498084.125, 0.0]
                addKnot sh k #corner #line [277416.818, 498148.207, 0.0]
                addKnot sh k #corner #line [277239.362, 498118.053, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [277191.909, 498134.603, 0.0]
                addKnot sh k #corner #line [277161.756, 498312.060, 0.0]
                addKnot sh k #corner #line [277097.675, 498301.171, 0.0]
                addKnot sh k #corner #line [277127.828, 498123.715, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [275000.985, 553643.977, 0.0]
                addKnot sh k #corner #line [275173.948, 553594.140, 0.0]
                addKnot sh k #corner #line [275191.945, 553656.599, 0.0]
                addKnot sh k #corner #line [275018.982, 553706.436, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [275507.963, 555023.315, 0.0]
                addKnot sh k #corner #line [275680.926, 554973.478, 0.0]
                addKnot sh k #corner #line [275698.923, 555035.936, 0.0]
                addKnot sh k #corner #line [275525.960, 555085.774, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [276056.300, 556463.202, 0.0]
                addKnot sh k #corner #line [276223.934, 556397.635, 0.0]
                addKnot sh k #corner #line [276247.611, 556458.169, 0.0]
                addKnot sh k #corner #line [276079.978, 556523.737, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [276628.514, 557898.318, 0.0]
                addKnot sh k #corner #line [276796.147, 557832.751, 0.0]
                addKnot sh k #corner #line [276819.824, 557893.285, 0.0]
                addKnot sh k #corner #line [276652.191, 557958.852, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [282640.196, 558655.841, 0.0]
                addKnot sh k #corner #line [282570.127, 558490.039, 0.0]
                addKnot sh k #corner #line [282630.000, 558464.737, 0.0]
                addKnot sh k #corner #line [282700.069, 558630.539, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [281425.675, 559185.333, 0.0]
                addKnot sh k #corner #line [281355.606, 559019.531, 0.0]
                addKnot sh k #corner #line [281415.479, 558994.228, 0.0]
                addKnot sh k #corner #line [281485.548, 559160.030, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [277220.416, 559325.426, 0.0]
                addKnot sh k #corner #line [277388.049, 559259.858, 0.0]
                addKnot sh k #corner #line [277411.726, 559320.392, 0.0]
                addKnot sh k #corner #line [277244.093, 559385.960, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [280211.153, 559714.824, 0.0]
                addKnot sh k #corner #line [280141.084, 559549.022, 0.0]
                addKnot sh k #corner #line [280200.957, 559523.720, 0.0]
                addKnot sh k #corner #line [280271.026, 559689.522, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [278996.631, 560244.316, 0.0]
                addKnot sh k #corner #line [278926.562, 560078.514, 0.0]
                addKnot sh k #corner #line [278986.435, 560053.211, 0.0]
                addKnot sh k #corner #line [279056.504, 560219.013, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [277803.763, 560740.228, 0.0]
                addKnot sh k #corner #line [277871.457, 560573.442, 0.0]
                addKnot sh k #corner #line [277931.685, 560597.886, 0.0]
                addKnot sh k #corner #line [277863.992, 560764.672, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [301893.306, 435603.465, 0.0]
                addKnot sh k #corner #line [302014.477, 435736.572, 0.0]
                addKnot sh k #corner #line [301966.410, 435780.328, 0.0]
                addKnot sh k #corner #line [301845.239, 435647.221, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [300852.606, 436641.648, 0.0]
                addKnot sh k #corner #line [300973.777, 436774.756, 0.0]
                addKnot sh k #corner #line [300925.710, 436818.512, 0.0]
                addKnot sh k #corner #line [300804.539, 436685.405, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [299825.286, 437690.705, 0.0]
                addKnot sh k #corner #line [299954.903, 437815.602, 0.0]
                addKnot sh k #corner #line [299909.802, 437862.408, 0.0]
                addKnot sh k #corner #line [299780.184, 437737.511, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [298812.119, 438755.775, 0.0]
                addKnot sh k #corner #line [298941.737, 438880.672, 0.0]
                addKnot sh k #corner #line [298896.635, 438927.479, 0.0]
                addKnot sh k #corner #line [298767.018, 438802.581, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [297811.658, 439834.206, 0.0]
                addKnot sh k #corner #line [297944.520, 439955.646, 0.0]
                addKnot sh k #corner #line [297900.666, 440003.624, 0.0]
                addKnot sh k #corner #line [297767.804, 439882.184, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [296826.719, 440925.433, 0.0]
                addKnot sh k #corner #line [296959.581, 441046.873, 0.0]
                addKnot sh k #corner #line [296915.727, 441094.851, 0.0]
                addKnot sh k #corner #line [296782.865, 440973.411, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [295856.148, 442029.459, 0.0]
                addKnot sh k #corner #line [295989.010, 442150.899, 0.0]
                addKnot sh k #corner #line [295945.156, 442198.877, 0.0]
                addKnot sh k #corner #line [295812.295, 442077.437, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [294900.112, 443146.095, 0.0]
                addKnot sh k #corner #line [295032.974, 443267.535, 0.0]
                addKnot sh k #corner #line [294989.120, 443315.513, 0.0]
                addKnot sh k #corner #line [294856.258, 443194.073, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293958.774, 444275.150, 0.0]
                addKnot sh k #corner #line [294091.635, 444396.590, 0.0]
                addKnot sh k #corner #line [294047.782, 444444.568, 0.0]
                addKnot sh k #corner #line [293914.920, 444323.128, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [293032.295, 445416.429, 0.0]
                addKnot sh k #corner #line [293165.157, 445537.869, 0.0]
                addKnot sh k #corner #line [293121.304, 445585.847, 0.0]
                addKnot sh k #corner #line [292988.442, 445464.407, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [292120.835, 446569.738, 0.0]
                addKnot sh k #corner #line [292253.697, 446691.179, 0.0]
                addKnot sh k #corner #line [292209.843, 446739.156, 0.0]
                addKnot sh k #corner #line [292076.981, 446617.716, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [291224.549, 447734.879, 0.0]
                addKnot sh k #corner #line [291357.411, 447856.320, 0.0]
                addKnot sh k #corner #line [291313.558, 447904.297, 0.0]
                addKnot sh k #corner #line [291180.696, 447782.857, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [290343.788, 448906.204, 0.0]
                addKnot sh k #corner #line [290488.619, 449013.087, 0.0]
                addKnot sh k #corner #line [290450.022, 449065.387, 0.0]
                addKnot sh k #corner #line [290305.191, 448958.504, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [289492.899, 450073.236, 0.0]
                addKnot sh k #corner #line [289637.730, 450180.119, 0.0]
                addKnot sh k #corner #line [289599.134, 450232.419, 0.0]
                addKnot sh k #corner #line [289454.302, 450125.536, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [288654.049, 451256.088, 0.0]
                addKnot sh k #corner #line [288798.880, 451362.970, 0.0]
                addKnot sh k #corner #line [288760.284, 451415.271, 0.0]
                addKnot sh k #corner #line [288615.453, 451308.388, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [287836.969, 452440.099, 0.0]
                addKnot sh k #corner #line [287981.800, 452546.982, 0.0]
                addKnot sh k #corner #line [287943.203, 452599.282, 0.0]
                addKnot sh k #corner #line [287798.372, 452492.399, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [287031.879, 453639.245, 0.0]
                addKnot sh k #corner #line [287176.710, 453746.128, 0.0]
                addKnot sh k #corner #line [287138.113, 453798.428, 0.0]
                addKnot sh k #corner #line [286993.282, 453691.545, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [286242.216, 454848.606, 0.0]
                addKnot sh k #corner #line [286387.047, 454955.489, 0.0]
                addKnot sh k #corner #line [286348.450, 455007.789, 0.0]
                addKnot sh k #corner #line [286203.619, 454900.906, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [285468.109, 456067.983, 0.0]
                addKnot sh k #corner #line [285612.940, 456174.866, 0.0]
                addKnot sh k #corner #line [285574.344, 456227.166, 0.0]
                addKnot sh k #corner #line [285429.512, 456120.283, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [284706.573, 457302.298, 0.0]
                addKnot sh k #corner #line [284851.405, 457409.181, 0.0]
                addKnot sh k #corner #line [284812.808, 457461.481, 0.0]
                addKnot sh k #corner #line [284667.977, 457354.598, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [284008.666, 458466.513, 0.0]
                addKnot sh k #corner #line [284163.848, 458557.719, 0.0]
                addKnot sh k #corner #line [284130.913, 458613.757, 0.0]
                addKnot sh k #corner #line [283975.731, 458522.551, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [283898.300, 458652.391, 0.0]
                addKnot sh k #corner #line [284053.482, 458743.597, 0.0]
                addKnot sh k #corner #line [284020.546, 458799.635, 0.0]
                addKnot sh k #corner #line [283865.364, 458708.429, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [283168.867, 459905.214, 0.0]
                addKnot sh k #corner #line [283330.749, 459983.917, 0.0]
                addKnot sh k #corner #line [283302.329, 460042.374, 0.0]
                addKnot sh k #corner #line [283140.446, 459963.671, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [302430.121, 502592.882, 0.0]
                addKnot sh k #corner #line [302255.039, 502551.091, 0.0]
                addKnot sh k #corner #line [302270.130, 502487.867, 0.0]
                addKnot sh k #corner #line [302445.212, 502529.658, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [302201.463, 503943.961, 0.0]
                addKnot sh k #corner #line [302026.382, 503902.170, 0.0]
                addKnot sh k #corner #line [302041.473, 503838.946, 0.0]
                addKnot sh k #corner #line [302216.554, 503880.737, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [301986.901, 505297.350, 0.0]
                addKnot sh k #corner #line [301811.819, 505255.559, 0.0]
                addKnot sh k #corner #line [301826.911, 505192.335, 0.0]
                addKnot sh k #corner #line [302001.992, 505234.126, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [301800.774, 506602.727, 0.0]
                addKnot sh k #corner #line [301621.587, 506585.634, 0.0]
                addKnot sh k #corner #line [301627.760, 506520.928, 0.0]
                addKnot sh k #corner #line [301806.946, 506538.020, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [301918.053, 506658.119, 0.0]
                addKnot sh k #corner #line [301900.960, 506837.305, 0.0]
                addKnot sh k #corner #line [301836.254, 506831.133, 0.0]
                addKnot sh k #corner #line [301853.347, 506651.946, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [302099.862, 550172.056, 0.0]
                addKnot sh k #corner #line [302029.793, 550006.254, 0.0]
                addKnot sh k #corner #line [302089.666, 549980.951, 0.0]
                addKnot sh k #corner #line [302159.735, 550146.753, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [300743.062, 550763.248, 0.0]
                addKnot sh k #corner #line [300672.993, 550597.446, 0.0]
                addKnot sh k #corner #line [300732.866, 550572.144, 0.0]
                addKnot sh k #corner #line [300802.935, 550737.946, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [299505.446, 551302.747, 0.0]
                addKnot sh k #corner #line [299435.377, 551136.945, 0.0]
                addKnot sh k #corner #line [299495.250, 551111.642, 0.0]
                addKnot sh k #corner #line [299565.319, 551277.444, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [298267.934, 551842.261, 0.0]
                addKnot sh k #corner #line [298197.865, 551676.459, 0.0]
                addKnot sh k #corner #line [298257.738, 551651.157, 0.0]
                addKnot sh k #corner #line [298327.807, 551816.959, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [296617.924, 552561.612, 0.0]
                addKnot sh k #corner #line [296547.855, 552395.810, 0.0]
                addKnot sh k #corner #line [296607.728, 552370.507, 0.0]
                addKnot sh k #corner #line [296677.797, 552536.309, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [295380.445, 553101.203, 0.0]
                addKnot sh k #corner #line [295310.376, 552935.401, 0.0]
                addKnot sh k #corner #line [295370.249, 552910.099, 0.0]
                addKnot sh k #corner #line [295440.318, 553075.901, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [294142.900, 553640.641, 0.0]
                addKnot sh k #corner #line [294072.831, 553474.839, 0.0]
                addKnot sh k #corner #line [294132.703, 553449.536, 0.0]
                addKnot sh k #corner #line [294202.772, 553615.338, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [292905.396, 554180.152, 0.0]
                addKnot sh k #corner #line [292835.327, 554014.350, 0.0]
                addKnot sh k #corner #line [292895.200, 553989.047, 0.0]
                addKnot sh k #corner #line [292965.269, 554154.849, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [291600.097, 554749.619, 0.0]
                addKnot sh k #corner #line [291530.028, 554583.817, 0.0]
                addKnot sh k #corner #line [291589.901, 554558.514, 0.0]
                addKnot sh k #corner #line [291659.970, 554724.317, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [290293.925, 555319.067, 0.0]
                addKnot sh k #corner #line [290223.856, 555153.265, 0.0]
                addKnot sh k #corner #line [290283.729, 555127.962, 0.0]
                addKnot sh k #corner #line [290353.798, 555293.764, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [288987.754, 555888.515, 0.0]
                addKnot sh k #corner #line [288917.685, 555722.713, 0.0]
                addKnot sh k #corner #line [288977.558, 555697.410, 0.0]
                addKnot sh k #corner #line [289047.627, 555863.212, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [287681.582, 556457.963, 0.0]
                addKnot sh k #corner #line [287611.513, 556292.161, 0.0]
                addKnot sh k #corner #line [287671.386, 556266.858, 0.0]
                addKnot sh k #corner #line [287741.455, 556432.660, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [286375.411, 557027.411, 0.0]
                addKnot sh k #corner #line [286305.342, 556861.609, 0.0]
                addKnot sh k #corner #line [286365.215, 556836.306, 0.0]
                addKnot sh k #corner #line [286435.284, 557002.108, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [285069.239, 557596.859, 0.0]
                addKnot sh k #corner #line [284999.170, 557431.056, 0.0]
                addKnot sh k #corner #line [285059.043, 557405.754, 0.0]
                addKnot sh k #corner #line [285129.112, 557571.556, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [283854.718, 558126.350, 0.0]
                addKnot sh k #corner #line [283784.649, 557960.548, 0.0]
                addKnot sh k #corner #line [283844.522, 557935.245, 0.0]
                addKnot sh k #corner #line [283914.591, 558101.047, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [307295.893, 430624.276, 0.0]
                addKnot sh k #corner #line [307408.099, 430765.023, 0.0]
                addKnot sh k #corner #line [307357.274, 430805.542, 0.0]
                addKnot sh k #corner #line [307245.068, 430664.794, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [306189.521, 431592.171, 0.0]
                addKnot sh k #corner #line [306297.727, 431727.901, 0.0]
                addKnot sh k #corner #line [306249.023, 431771.082, 0.0]
                addKnot sh k #corner #line [306138.695, 431632.690, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [305095.683, 432571.881, 0.0]
                addKnot sh k #corner #line [305216.854, 432704.989, 0.0]
                addKnot sh k #corner #line [305168.787, 432748.745, 0.0]
                addKnot sh k #corner #line [305047.616, 432615.637, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [304015.026, 433568.407, 0.0]
                addKnot sh k #corner #line [304136.197, 433701.514, 0.0]
                addKnot sh k #corner #line [304088.131, 433745.270, 0.0]
                addKnot sh k #corner #line [303966.960, 433612.163, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [302947.506, 434578.992, 0.0]
                addKnot sh k #corner #line [303068.677, 434712.100, 0.0]
                addKnot sh k #corner #line [303020.611, 434755.856, 0.0]
                addKnot sh k #corner #line [302899.440, 434622.748, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [307069.915, 485981.845, 0.0]
                addKnot sh k #corner #line [306899.266, 485924.581, 0.0]
                addKnot sh k #corner #line [306919.945, 485862.958, 0.0]
                addKnot sh k #corner #line [307090.593, 485920.222, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [306497.599, 487441.761, 0.0]
                addKnot sh k #corner #line [306326.951, 487384.497, 0.0]
                addKnot sh k #corner #line [306347.629, 487322.874, 0.0]
                addKnot sh k #corner #line [306518.278, 487380.138, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [305954.262, 488912.709, 0.0]
                addKnot sh k #corner #line [305783.614, 488855.445, 0.0]
                addKnot sh k #corner #line [305804.292, 488793.822, 0.0]
                addKnot sh k #corner #line [305974.941, 488851.086, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [305440.117, 490394.112, 0.0]
                addKnot sh k #corner #line [305269.469, 490336.848, 0.0]
                addKnot sh k #corner #line [305290.147, 490275.225, 0.0]
                addKnot sh k #corner #line [305460.795, 490332.489, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [304955.712, 491886.385, 0.0]
                addKnot sh k #corner #line [304784.007, 491832.372, 0.0]
                addKnot sh k #corner #line [304803.512, 491770.368, 0.0]
                addKnot sh k #corner #line [304975.217, 491824.381, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [304429.951, 493640.248, 0.0]
                addKnot sh k #corner #line [304254.869, 493598.456, 0.0]
                addKnot sh k #corner #line [304269.961, 493535.233, 0.0]
                addKnot sh k #corner #line [304445.042, 493577.024, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303933.819, 495436.736, 0.0]
                addKnot sh k #corner #line [303758.738, 495394.945, 0.0]
                addKnot sh k #corner #line [303773.829, 495331.721, 0.0]
                addKnot sh k #corner #line [303948.911, 495373.513, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303486.298, 497213.868, 0.0]
                addKnot sh k #corner #line [303311.216, 497172.077, 0.0]
                addKnot sh k #corner #line [303326.307, 497108.853, 0.0]
                addKnot sh k #corner #line [303501.389, 497150.644, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303200.451, 498554.763, 0.0]
                addKnot sh k #corner #line [303025.370, 498512.972, 0.0]
                addKnot sh k #corner #line [303040.461, 498449.748, 0.0]
                addKnot sh k #corner #line [303215.542, 498491.539, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [302929.620, 499898.240, 0.0]
                addKnot sh k #corner #line [302754.539, 499856.449, 0.0]
                addKnot sh k #corner #line [302769.630, 499793.225, 0.0]
                addKnot sh k #corner #line [302944.712, 499835.016, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [302672.848, 501244.259, 0.0]
                addKnot sh k #corner #line [302497.767, 501202.468, 0.0]
                addKnot sh k #corner #line [302512.858, 501139.244, 0.0]
                addKnot sh k #corner #line [302687.940, 501181.035, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303628.131, 506883.954, 0.0]
                addKnot sh k #corner #line [303490.384, 506999.824, 0.0]
                addKnot sh k #corner #line [303448.542, 506950.082, 0.0]
                addKnot sh k #corner #line [303586.289, 506834.212, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303486.057, 508095.792, 0.0]
                addKnot sh k #corner #line [303306.906, 508078.335, 0.0]
                addKnot sh k #corner #line [303313.210, 508013.641, 0.0]
                addKnot sh k #corner #line [303492.361, 508031.098, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303376.402, 509332.704, 0.0]
                addKnot sh k #corner #line [303196.592, 509324.423, 0.0]
                addKnot sh k #corner #line [303199.583, 509259.491, 0.0]
                addKnot sh k #corner #line [303379.392, 509267.773, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303274.609, 510730.636, 0.0]
                addKnot sh k #corner #line [303094.800, 510722.354, 0.0]
                addKnot sh k #corner #line [303097.791, 510657.423, 0.0]
                addKnot sh k #corner #line [303277.600, 510665.705, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303198.324, 512125.298, 0.0]
                addKnot sh k #corner #line [303018.515, 512117.016, 0.0]
                addKnot sh k #corner #line [303021.505, 512052.085, 0.0]
                addKnot sh k #corner #line [303201.315, 512060.367, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303137.934, 513921.702, 0.0]
                addKnot sh k #corner #line [302957.978, 513917.734, 0.0]
                addKnot sh k #corner #line [302959.411, 513852.750, 0.0]
                addKnot sh k #corner #line [303139.367, 513856.718, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303119.538, 515379.479, 0.0]
                addKnot sh k #corner #line [302939.581, 515375.511, 0.0]
                addKnot sh k #corner #line [302941.014, 515310.527, 0.0]
                addKnot sh k #corner #line [303120.970, 515314.495, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303127.953, 516836.887, 0.0]
                addKnot sh k #corner #line [302947.997, 516832.919, 0.0]
                addKnot sh k #corner #line [302949.430, 516767.934, 0.0]
                addKnot sh k #corner #line [303129.386, 516771.903, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303164.920, 518293.940, 0.0]
                addKnot sh k #corner #line [302985.021, 518299.980, 0.0]
                addKnot sh k #corner #line [302982.840, 518235.017, 0.0]
                addKnot sh k #corner #line [303162.739, 518228.977, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303228.132, 519750.001, 0.0]
                addKnot sh k #corner #line [303048.234, 519756.040, 0.0]
                addKnot sh k #corner #line [303046.053, 519691.077, 0.0]
                addKnot sh k #corner #line [303225.951, 519685.037, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303318.714, 521204.615, 0.0]
                addKnot sh k #corner #line [303138.816, 521210.654, 0.0]
                addKnot sh k #corner #line [303136.635, 521145.691, 0.0]
                addKnot sh k #corner #line [303316.533, 521139.651, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303438.355, 522657.112, 0.0]
                addKnot sh k #corner #line [303259.095, 522673.424, 0.0]
                addKnot sh k #corner #line [303253.205, 522608.692, 0.0]
                addKnot sh k #corner #line [303432.464, 522592.379, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303583.571, 524107.291, 0.0]
                addKnot sh k #corner #line [303404.311, 524123.604, 0.0]
                addKnot sh k #corner #line [303398.421, 524058.871, 0.0]
                addKnot sh k #corner #line [303577.680, 524042.558, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303756.031, 525554.483, 0.0]
                addKnot sh k #corner #line [303576.772, 525570.796, 0.0]
                addKnot sh k #corner #line [303570.881, 525506.063, 0.0]
                addKnot sh k #corner #line [303750.140, 525489.750, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303957.280, 526997.938, 0.0]
                addKnot sh k #corner #line [303779.225, 527024.333, 0.0]
                addKnot sh k #corner #line [303769.694, 526960.035, 0.0]
                addKnot sh k #corner #line [303947.748, 526933.641, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [304184.037, 528437.622, 0.0]
                addKnot sh k #corner #line [304005.982, 528464.016, 0.0]
                addKnot sh k #corner #line [303996.451, 528399.719, 0.0]
                addKnot sh k #corner #line [304174.505, 528373.324, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [304438.994, 529873.530, 0.0]
                addKnot sh k #corner #line [304262.031, 529906.457, 0.0]
                addKnot sh k #corner #line [304250.141, 529842.554, 0.0]
                addKnot sh k #corner #line [304427.104, 529809.627, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [304719.727, 531303.669, 0.0]
                addKnot sh k #corner #line [304542.764, 531336.596, 0.0]
                addKnot sh k #corner #line [304530.874, 531272.693, 0.0]
                addKnot sh k #corner #line [304707.836, 531239.766, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [305027.303, 532728.276, 0.0]
                addKnot sh k #corner #line [304850.340, 532761.202, 0.0]
                addKnot sh k #corner #line [304838.450, 532697.299, 0.0]
                addKnot sh k #corner #line [305015.413, 532664.372, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [305365.044, 534152.170, 0.0]
                addKnot sh k #corner #line [305190.913, 534197.757, 0.0]
                addKnot sh k #corner #line [305174.450, 534134.876, 0.0]
                addKnot sh k #corner #line [305348.582, 534089.289, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [305814.583, 535895.469, 0.0]
                addKnot sh k #corner #line [305640.452, 535941.056, 0.0]
                addKnot sh k #corner #line [305623.990, 535878.175, 0.0]
                addKnot sh k #corner #line [305798.121, 535832.588, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [306208.819, 537300.267, 0.0]
                addKnot sh k #corner #line [306034.688, 537345.855, 0.0]
                addKnot sh k #corner #line [306018.226, 537282.974, 0.0]
                addKnot sh k #corner #line [306192.357, 537237.386, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [306630.207, 538700.239, 0.0]
                addKnot sh k #corner #line [306456.076, 538745.827, 0.0]
                addKnot sh k #corner #line [306439.614, 538682.946, 0.0]
                addKnot sh k #corner #line [306613.745, 538637.358, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [307079.785, 540091.396, 0.0]
                addKnot sh k #corner #line [306908.980, 540148.191, 0.0]
                addKnot sh k #corner #line [306888.470, 540086.511, 0.0]
                addKnot sh k #corner #line [307059.275, 540029.716, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [306169.902, 548397.652, 0.0]
                addKnot sh k #corner #line [306099.833, 548231.850, 0.0]
                addKnot sh k #corner #line [306159.706, 548206.548, 0.0]
                addKnot sh k #corner #line [306229.775, 548372.350, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [304813.222, 548989.120, 0.0]
                addKnot sh k #corner #line [304743.153, 548823.318, 0.0]
                addKnot sh k #corner #line [304803.026, 548798.016, 0.0]
                addKnot sh k #corner #line [304873.095, 548963.818, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303456.542, 549580.588, 0.0]
                addKnot sh k #corner #line [303386.473, 549414.786, 0.0]
                addKnot sh k #corner #line [303446.346, 549389.483, 0.0]
                addKnot sh k #corner #line [303516.415, 549555.286, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [324242.015, 418547.386, 0.0]
                addKnot sh k #corner #line [324333.079, 418702.651, 0.0]
                addKnot sh k #corner #line [324277.011, 418735.535, 0.0]
                addKnot sh k #corner #line [324185.947, 418580.270, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [322943.866, 419313.770, 0.0]
                addKnot sh k #corner #line [323034.931, 419469.035, 0.0]
                addKnot sh k #corner #line [322978.863, 419501.920, 0.0]
                addKnot sh k #corner #line [322887.798, 419346.655, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [321656.122, 420097.512, 0.0]
                addKnot sh k #corner #line [321747.187, 420252.777, 0.0]
                addKnot sh k #corner #line [321691.119, 420285.661, 0.0]
                addKnot sh k #corner #line [321600.054, 420130.396, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [320379.015, 420898.469, 0.0]
                addKnot sh k #corner #line [320470.080, 421053.733, 0.0]
                addKnot sh k #corner #line [320414.012, 421086.618, 0.0]
                addKnot sh k #corner #line [320322.947, 420931.353, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [319112.974, 421714.466, 0.0]
                addKnot sh k #corner #line [319211.680, 421864.990, 0.0]
                addKnot sh k #corner #line [319157.324, 421900.633, 0.0]
                addKnot sh k #corner #line [319058.618, 421750.110, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [317857.828, 422549.418, 0.0]
                addKnot sh k #corner #line [317956.534, 422699.941, 0.0]
                addKnot sh k #corner #line [317902.179, 422735.585, 0.0]
                addKnot sh k #corner #line [317803.473, 422585.062, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [316614.004, 423401.143, 0.0]
                addKnot sh k #corner #line [316712.710, 423551.666, 0.0]
                addKnot sh k #corner #line [316658.354, 423587.310, 0.0]
                addKnot sh k #corner #line [316559.648, 423436.787, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [315381.725, 424269.488, 0.0]
                addKnot sh k #corner #line [315480.430, 424420.011, 0.0]
                addKnot sh k #corner #line [315426.075, 424455.655, 0.0]
                addKnot sh k #corner #line [315327.369, 424305.132, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [314191.456, 425129.963, 0.0]
                addKnot sh k #corner #line [314298.050, 425275.007, 0.0]
                addKnot sh k #corner #line [314245.673, 425313.499, 0.0]
                addKnot sh k #corner #line [314139.079, 425168.455, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [313012.554, 426008.069, 0.0]
                addKnot sh k #corner #line [313119.147, 426153.113, 0.0]
                addKnot sh k #corner #line [313066.770, 426191.605, 0.0]
                addKnot sh k #corner #line [312960.177, 426046.561, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [311845.246, 426901.532, 0.0]
                addKnot sh k #corner #line [311951.840, 427046.576, 0.0]
                addKnot sh k #corner #line [311899.463, 427085.068, 0.0]
                addKnot sh k #corner #line [311792.869, 426940.024, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [310689.690, 427808.630, 0.0]
                addKnot sh k #corner #line [310801.896, 427949.377, 0.0]
                addKnot sh k #corner #line [310751.070, 427989.896, 0.0]
                addKnot sh k #corner #line [310638.864, 427849.149, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [309546.171, 428732.343, 0.0]
                addKnot sh k #corner #line [309658.377, 428873.090, 0.0]
                addKnot sh k #corner #line [309607.551, 428913.609, 0.0]
                addKnot sh k #corner #line [309495.345, 428772.862, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [308414.841, 429670.945, 0.0]
                addKnot sh k #corner #line [308527.046, 429811.692, 0.0]
                addKnot sh k #corner #line [308476.221, 429852.211, 0.0]
                addKnot sh k #corner #line [308364.015, 429711.464, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [323593.311, 463138.250, 0.0]
                addKnot sh k #corner #line [323460.887, 463016.332, 0.0]
                addKnot sh k #corner #line [323504.913, 462968.512, 0.0]
                addKnot sh k #corner #line [323637.337, 463090.430, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [322603.906, 464236.285, 0.0]
                addKnot sh k #corner #line [322464.709, 464122.162, 0.0]
                addKnot sh k #corner #line [322505.920, 464071.897, 0.0]
                addKnot sh k #corner #line [322645.118, 464186.020, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [321636.392, 465349.103, 0.0]
                addKnot sh k #corner #line [321497.194, 465234.980, 0.0]
                addKnot sh k #corner #line [321538.406, 465184.714, 0.0]
                addKnot sh k #corner #line [321677.603, 465298.837, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [320690.225, 466480.127, 0.0]
                addKnot sh k #corner #line [320551.028, 466366.004, 0.0]
                addKnot sh k #corner #line [320592.239, 466315.738, 0.0]
                addKnot sh k #corner #line [320731.436, 466429.861, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [319766.725, 467629.746, 0.0]
                addKnot sh k #corner #line [319623.282, 467521.007, 0.0]
                addKnot sh k #corner #line [319662.549, 467469.208, 0.0]
                addKnot sh k #corner #line [319805.992, 467577.947, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [318864.273, 468795.949, 0.0]
                addKnot sh k #corner #line [318720.831, 468687.210, 0.0]
                addKnot sh k #corner #line [318760.097, 468635.411, 0.0]
                addKnot sh k #corner #line [318903.540, 468744.150, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [317984.799, 469982.575, 0.0]
                addKnot sh k #corner #line [317833.533, 469885.012, 0.0]
                addKnot sh k #corner #line [317868.764, 469830.388, 0.0]
                addKnot sh k #corner #line [318020.030, 469927.951, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [317127.370, 471182.267, 0.0]
                addKnot sh k #corner #line [316976.104, 471084.704, 0.0]
                addKnot sh k #corner #line [317011.335, 471030.081, 0.0]
                addKnot sh k #corner #line [317162.601, 471127.644, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [316292.922, 472398.057, 0.0]
                addKnot sh k #corner #line [316141.656, 472300.494, 0.0]
                addKnot sh k #corner #line [316176.887, 472245.870, 0.0]
                addKnot sh k #corner #line [316328.153, 472343.433, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [315481.757, 473629.502, 0.0]
                addKnot sh k #corner #line [315330.491, 473531.939, 0.0]
                addKnot sh k #corner #line [315365.722, 473477.315, 0.0]
                addKnot sh k #corner #line [315516.988, 473574.878, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [314694.756, 474877.545, 0.0]
                addKnot sh k #corner #line [314539.966, 474785.674, 0.0]
                addKnot sh k #corner #line [314573.142, 474729.778, 0.0]
                addKnot sh k #corner #line [314727.931, 474821.649, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [313935.307, 476132.212, 0.0]
                addKnot sh k #corner #line [313780.518, 476040.341, 0.0]
                addKnot sh k #corner #line [313813.693, 475984.445, 0.0]
                addKnot sh k #corner #line [313968.483, 476076.315, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [313826.367, 476317.567, 0.0]
                addKnot sh k #corner #line [313671.577, 476225.697, 0.0]
                addKnot sh k #corner #line [313704.753, 476169.801, 0.0]
                addKnot sh k #corner #line [313859.542, 476261.671, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [313388.516, 477070.614, 0.0]
                addKnot sh k #corner #line [313231.814, 476982.045, 0.0]
                addKnot sh k #corner #line [313263.797, 476925.458, 0.0]
                addKnot sh k #corner #line [313420.499, 477014.027, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [312653.643, 478378.367, 0.0]
                addKnot sh k #corner #line [312496.941, 478289.798, 0.0]
                addKnot sh k #corner #line [312528.924, 478233.212, 0.0]
                addKnot sh k #corner #line [312685.626, 478321.781, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [311957.419, 479681.248, 0.0]
                addKnot sh k #corner #line [311798.000, 479597.668, 0.0]
                addKnot sh k #corner #line [311828.182, 479540.100, 0.0]
                addKnot sh k #corner #line [311987.601, 479623.680, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [311284.045, 480997.109, 0.0]
                addKnot sh k #corner #line [311124.626, 480913.529, 0.0]
                addKnot sh k #corner #line [311154.808, 480855.961, 0.0]
                addKnot sh k #corner #line [311314.226, 480939.541, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [310635.845, 482325.551, 0.0]
                addKnot sh k #corner #line [310476.426, 482241.971, 0.0]
                addKnot sh k #corner #line [310506.608, 482184.403, 0.0]
                addKnot sh k #corner #line [310666.027, 482267.983, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [308438.084, 482891.412, 0.0]
                addKnot sh k #corner #line [308512.234, 482727.394, 0.0]
                addKnot sh k #corner #line [308571.463, 482754.171, 0.0]
                addKnot sh k #corner #line [308497.313, 482918.188, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [308361.320, 482954.379, 0.0]
                addKnot sh k #corner #line [308197.302, 482880.230, 0.0]
                addKnot sh k #corner #line [308224.079, 482821.001, 0.0]
                addKnot sh k #corner #line [308388.096, 482895.151, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [310006.294, 483629.583, 0.0]
                addKnot sh k #corner #line [309942.748, 483461.173, 0.0]
                addKnot sh k #corner #line [310003.562, 483438.226, 0.0]
                addKnot sh k #corner #line [310067.109, 483606.636, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [307762.419, 484320.094, 0.0]
                addKnot sh k #corner #line [307591.771, 484262.830, 0.0]
                addKnot sh k #corner #line [307612.449, 484201.207, 0.0]
                addKnot sh k #corner #line [307783.098, 484258.471, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [307554.163, 541474.266, 0.0]
                addKnot sh k #corner #line [307384.460, 541534.271, 0.0]
                addKnot sh k #corner #line [307362.791, 541472.989, 0.0]
                addKnot sh k #corner #line [307532.495, 541412.984, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [308054.066, 542848.161, 0.0]
                addKnot sh k #corner #line [307884.362, 542908.166, 0.0]
                addKnot sh k #corner #line [307862.693, 542846.884, 0.0]
                addKnot sh k #corner #line [308032.397, 542786.879, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [308579.796, 544212.381, 0.0]
                addKnot sh k #corner #line [308410.092, 544272.386, 0.0]
                addKnot sh k #corner #line [308388.424, 544211.104, 0.0]
                addKnot sh k #corner #line [308558.128, 544151.099, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [309131.167, 545566.441, 0.0]
                addKnot sh k #corner #line [308961.464, 545626.446, 0.0]
                addKnot sh k #corner #line [308939.795, 545565.164, 0.0]
                addKnot sh k #corner #line [309109.499, 545505.159, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [309677.285, 546894.242, 0.0]
                addKnot sh k #corner #line [309510.499, 546826.548, 0.0]
                addKnot sh k #corner #line [309534.944, 546766.320, 0.0]
                addKnot sh k #corner #line [309701.730, 546834.014, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [308603.672, 547336.609, 0.0]
                addKnot sh k #corner #line [308533.603, 547170.807, 0.0]
                addKnot sh k #corner #line [308593.476, 547145.504, 0.0]
                addKnot sh k #corner #line [308663.545, 547311.306, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [307526.582, 547806.185, 0.0]
                addKnot sh k #corner #line [307456.513, 547640.383, 0.0]
                addKnot sh k #corner #line [307516.386, 547615.080, 0.0]
                addKnot sh k #corner #line [307586.455, 547780.882, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [325533.253, 417834.764, 0.0]
                addKnot sh k #corner #line [325487.857, 418008.946, 0.0]
                addKnot sh k #corner #line [325424.958, 417992.553, 0.0]
                addKnot sh k #corner #line [325470.355, 417818.371, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [326245.994, 419139.330, 0.0]
                addKnot sh k #corner #line [326090.729, 419230.395, 0.0]
                addKnot sh k #corner #line [326057.845, 419174.327, 0.0]
                addKnot sh k #corner #line [326213.110, 419083.262, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [326985.897, 420444.146, 0.0]
                addKnot sh k #corner #line [326830.632, 420535.211, 0.0]
                addKnot sh k #corner #line [326797.747, 420479.143, 0.0]
                addKnot sh k #corner #line [326953.012, 420388.078, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [328022.033, 422271.370, 0.0]
                addKnot sh k #corner #line [327866.768, 422362.434, 0.0]
                addKnot sh k #corner #line [327833.884, 422306.367, 0.0]
                addKnot sh k #corner #line [327989.149, 422215.302, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [328739.832, 423537.206, 0.0]
                addKnot sh k #corner #line [328584.567, 423628.270, 0.0]
                addKnot sh k #corner #line [328551.682, 423572.202, 0.0]
                addKnot sh k #corner #line [328706.947, 423481.138, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [329457.630, 424803.041, 0.0]
                addKnot sh k #corner #line [329302.365, 424894.106, 0.0]
                addKnot sh k #corner #line [329269.481, 424838.038, 0.0]
                addKnot sh k #corner #line [329424.746, 424746.973, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [330175.429, 426068.877, 0.0]
                addKnot sh k #corner #line [330020.164, 426159.942, 0.0]
                addKnot sh k #corner #line [329987.279, 426103.874, 0.0]
                addKnot sh k #corner #line [330142.544, 426012.809, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [330893.227, 427334.713, 0.0]
                addKnot sh k #corner #line [330737.963, 427425.778, 0.0]
                addKnot sh k #corner #line [330705.078, 427369.710, 0.0]
                addKnot sh k #corner #line [330860.343, 427278.645, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [331611.026, 428600.549, 0.0]
                addKnot sh k #corner #line [331455.761, 428691.614, 0.0]
                addKnot sh k #corner #line [331422.877, 428635.546, 0.0]
                addKnot sh k #corner #line [331578.142, 428544.481, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [332272.896, 429767.754, 0.0]
                addKnot sh k #corner #line [332117.631, 429858.819, 0.0]
                addKnot sh k #corner #line [332084.746, 429802.751, 0.0]
                addKnot sh k #corner #line [332240.011, 429711.686, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [332934.765, 430934.959, 0.0]
                addKnot sh k #corner #line [332779.500, 431026.024, 0.0]
                addKnot sh k #corner #line [332746.616, 430969.956, 0.0]
                addKnot sh k #corner #line [332901.881, 430878.892, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [333596.635, 432102.165, 0.0]
                addKnot sh k #corner #line [333441.370, 432193.230, 0.0]
                addKnot sh k #corner #line [333408.485, 432137.162, 0.0]
                addKnot sh k #corner #line [333563.750, 432046.097, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [334258.504, 433269.370, 0.0]
                addKnot sh k #corner #line [334103.239, 433360.435, 0.0]
                addKnot sh k #corner #line [334070.355, 433304.367, 0.0]
                addKnot sh k #corner #line [334225.620, 433213.302, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [334920.374, 434436.575, 0.0]
                addKnot sh k #corner #line [334765.109, 434527.640, 0.0]
                addKnot sh k #corner #line [334732.224, 434471.572, 0.0]
                addKnot sh k #corner #line [334887.489, 434380.507, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [335953.654, 436258.911, 0.0]
                addKnot sh k #corner #line [335798.390, 436349.976, 0.0]
                addKnot sh k #corner #line [335765.505, 436293.908, 0.0]
                addKnot sh k #corner #line [335920.770, 436202.844, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [336616.941, 437423.183, 0.0]
                addKnot sh k #corner #line [336461.676, 437514.247, 0.0]
                addKnot sh k #corner #line [336428.791, 437458.180, 0.0]
                addKnot sh k #corner #line [336584.056, 437367.115, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [337280.250, 438587.494, 0.0]
                addKnot sh k #corner #line [337124.985, 438678.559, 0.0]
                addKnot sh k #corner #line [337092.100, 438622.491, 0.0]
                addKnot sh k #corner #line [337247.365, 438531.426, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [337938.451, 439754.268, 0.0]
                addKnot sh k #corner #line [337783.186, 439845.333, 0.0]
                addKnot sh k #corner #line [337750.302, 439789.265, 0.0]
                addKnot sh k #corner #line [337905.567, 439698.200, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [338586.042, 440900.971, 0.0]
                addKnot sh k #corner #line [338430.777, 440992.035, 0.0]
                addKnot sh k #corner #line [338397.892, 440935.968, 0.0]
                addKnot sh k #corner #line [338553.157, 440844.903, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [339235.639, 442046.533, 0.0]
                addKnot sh k #corner #line [339080.374, 442137.598, 0.0]
                addKnot sh k #corner #line [339047.489, 442081.530, 0.0]
                addKnot sh k #corner #line [339202.754, 441990.466, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [339884.853, 443191.444, 0.0]
                addKnot sh k #corner #line [339729.588, 443282.509, 0.0]
                addKnot sh k #corner #line [339696.704, 443226.441, 0.0]
                addKnot sh k #corner #line [339851.969, 443135.376, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [340624.756, 444496.260, 0.0]
                addKnot sh k #corner #line [340469.491, 444587.325, 0.0]
                addKnot sh k #corner #line [340436.606, 444531.257, 0.0]
                addKnot sh k #corner #line [340591.871, 444440.192, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [341307.115, 445699.599, 0.0]
                addKnot sh k #corner #line [341151.850, 445790.664, 0.0]
                addKnot sh k #corner #line [341118.966, 445734.596, 0.0]
                addKnot sh k #corner #line [341274.231, 445643.531, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [341989.475, 446902.940, 0.0]
                addKnot sh k #corner #line [341834.210, 446994.004, 0.0]
                addKnot sh k #corner #line [341801.326, 446937.936, 0.0]
                addKnot sh k #corner #line [341956.591, 446846.872, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [342635.137, 448088.450, 0.0]
                addKnot sh k #corner #line [342460.955, 448043.053, 0.0]
                addKnot sh k #corner #line [342477.348, 447980.155, 0.0]
                addKnot sh k #corner #line [342651.530, 448025.551, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [341394.550, 448774.615, 0.0]
                addKnot sh k #corner #line [341303.486, 448619.350, 0.0]
                addKnot sh k #corner #line [341359.554, 448586.466, 0.0]
                addKnot sh k #corner #line [341450.618, 448741.731, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [340168.566, 449511.069, 0.0]
                addKnot sh k #corner #line [340069.042, 449361.086, 0.0]
                addKnot sh k #corner #line [340123.202, 449325.146, 0.0]
                addKnot sh k #corner #line [340222.726, 449475.130, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [338955.421, 450268.454, 0.0]
                addKnot sh k #corner #line [338855.897, 450118.471, 0.0]
                addKnot sh k #corner #line [338910.057, 450082.531, 0.0]
                addKnot sh k #corner #line [339009.581, 450232.515, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [337756.458, 451048.096, 0.0]
                addKnot sh k #corner #line [337659.702, 450902.284, 0.0]
                addKnot sh k #corner #line [337713.863, 450866.346, 0.0]
                addKnot sh k #corner #line [337810.618, 451012.157, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [336568.973, 451854.251, 0.0]
                addKnot sh k #corner #line [336461.304, 451710.003, 0.0]
                addKnot sh k #corner #line [336513.394, 451671.122, 0.0]
                addKnot sh k #corner #line [336621.062, 451815.371, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [335399.595, 452677.603, 0.0]
                addKnot sh k #corner #line [335291.927, 452533.355, 0.0]
                addKnot sh k #corner #line [335344.016, 452494.475, 0.0]
                addKnot sh k #corner #line [335451.685, 452638.723, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [334245.609, 453522.393, 0.0]
                addKnot sh k #corner #line [334137.941, 453378.145, 0.0]
                addKnot sh k #corner #line [334190.031, 453339.265, 0.0]
                addKnot sh k #corner #line [334297.699, 453483.513, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [333107.779, 454388.890, 0.0]
                addKnot sh k #corner #line [332997.468, 454246.652, 0.0]
                addKnot sh k #corner #line [333048.832, 454206.818, 0.0]
                addKnot sh k #corner #line [333159.143, 454349.055, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [331986.950, 455277.229, 0.0]
                addKnot sh k #corner #line [331868.940, 455141.312, 0.0]
                addKnot sh k #corner #line [331918.021, 455098.697, 0.0]
                addKnot sh k #corner #line [332036.031, 455234.615, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [330881.478, 456184.579, 0.0]
                addKnot sh k #corner #line [330763.467, 456048.662, 0.0]
                addKnot sh k #corner #line [330812.549, 456006.047, 0.0]
                addKnot sh k #corner #line [330930.559, 456141.965, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [329792.937, 457112.174, 0.0]
                addKnot sh k #corner #line [329674.927, 456976.257, 0.0]
                addKnot sh k #corner #line [329724.008, 456933.642, 0.0]
                addKnot sh k #corner #line [329842.018, 457069.559, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [328722.526, 458060.651, 0.0]
                addKnot sh k #corner #line [328599.582, 457929.179, 0.0]
                addKnot sh k #corner #line [328647.058, 457884.783, 0.0]
                addKnot sh k #corner #line [328770.002, 458016.254, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [327668.954, 459027.780, 0.0]
                addKnot sh k #corner #line [327546.011, 458896.308, 0.0]
                addKnot sh k #corner #line [327593.487, 458851.912, 0.0]
                addKnot sh k #corner #line [327716.430, 458983.384, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [326634.847, 460015.724, 0.0]
                addKnot sh k #corner #line [326504.187, 459891.918, 0.0]
                addKnot sh k #corner #line [326548.895, 459844.735, 0.0]
                addKnot sh k #corner #line [326679.555, 459968.541, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [325617.679, 461021.071, 0.0]
                addKnot sh k #corner #line [325487.019, 460897.265, 0.0]
                addKnot sh k #corner #line [325531.727, 460850.082, 0.0]
                addKnot sh k #corner #line [325662.387, 460973.889, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [324619.397, 462044.849, 0.0]
                addKnot sh k #corner #line [324488.737, 461921.043, 0.0]
                addKnot sh k #corner #line [324533.445, 461873.860, 0.0]
                addKnot sh k #corner #line [324664.105, 461997.666, 0.0]
                close sh k
                updateShape sh
                addModifier sh (Extrude amount:extrudeHeight capStart:true capEnd:true)
                pLayer.addNode sh
                append created sh
                -- DQ1F_PATCH_CURTAINWALL_GLASS_001: 16 polygons (25.38 m^2)
                sh = splineShape name:"DQ1F_PATCH_CURTAINWALL_GLASS_001"
                sh.wirecolor = (color 105 185 215)
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [313976.983, 476156.798, 0.0]
                addKnot sh k #corner #line [313936.205, 476132.658, 0.0]
                addKnot sh k #corner #line [313969.473, 476076.457, 0.0]
                addKnot sh k #corner #line [313947.548, 476062.727, 0.0]
                addKnot sh k #corner #line [314675.162, 474867.079, 0.0]
                addKnot sh k #corner #line [314695.616, 474878.055, 0.0]
                addKnot sh k #corner #line [314728.902, 474821.888, 0.0]
                addKnot sh k #corner #line [314709.995, 474809.841, 0.0]
                addKnot sh k #corner #line [314869.531, 474547.683, 0.0]
                addKnot sh k #corner #line [315464.377, 473619.482, 0.0]
                addKnot sh k #corner #line [315482.404, 473630.265, 0.0]
                addKnot sh k #corner #line [315517.828, 473575.420, 0.0]
                addKnot sh k #corner #line [315500.528, 473563.072, 0.0]
                addKnot sh k #corner #line [315841.851, 473030.469, 0.0]
                addKnot sh k #corner #line [316275.123, 472387.767, 0.0]
                addKnot sh k #corner #line [316293.762, 472398.599, 0.0]
                addKnot sh k #corner #line [316329.115, 472343.708, 0.0]
                addKnot sh k #corner #line [316312.583, 472332.200, 0.0]
                addKnot sh k #corner #line [316849.162, 471536.256, 0.0]
                addKnot sh k #corner #line [317107.977, 471170.949, 0.0]
                addKnot sh k #corner #line [317128.210, 471182.809, 0.0]
                addKnot sh k #corner #line [317163.563, 471127.919, 0.0]
                addKnot sh k #corner #line [317146.746, 471116.228, 0.0]
                addKnot sh k #corner #line [317890.920, 470065.853, 0.0]
                addKnot sh k #corner #line [317962.630, 469969.466, 0.0]
                addKnot sh k #corner #line [317985.582, 469983.197, 0.0]
                addKnot sh k #corner #line [318020.992, 469928.226, 0.0]
                addKnot sh k #corner #line [318002.712, 469915.591, 0.0]
                addKnot sh k #corner #line [318845.407, 468782.902, 0.0]
                addKnot sh k #corner #line [318864.778, 468796.812, 0.0]
                addKnot sh k #corner #line [318904.337, 468744.754, 0.0]
                addKnot sh k #corner #line [318885.401, 468729.145, 0.0]
                addKnot sh k #corner #line [318966.564, 468620.053, 0.0]
                addKnot sh k #corner #line [319749.142, 467617.672, 0.0]
                addKnot sh k #corner #line [319767.522, 467630.350, 0.0]
                addKnot sh k #corner #line [319806.930, 467578.294, 0.0]
                addKnot sh k #corner #line [319790.377, 467564.855, 0.0]
                addKnot sh k #corner #line [320075.511, 467199.636, 0.0]
                addKnot sh k #corner #line [320674.295, 466468.360, 0.0]
                addKnot sh k #corner #line [320690.781, 466480.958, 0.0]
                addKnot sh k #corner #line [320732.209, 466430.495, 0.0]
                addKnot sh k #corner #line [320716.742, 466416.521, 0.0]
                addKnot sh k #corner #line [321217.163, 465805.371, 0.0]
                addKnot sh k #corner #line [321619.559, 465336.596, 0.0]
                addKnot sh k #corner #line [321637.165, 465349.737, 0.0]
                addKnot sh k #corner #line [321678.527, 465299.219, 0.0]
                addKnot sh k #corner #line [321663.210, 465285.744, 0.0]
                addKnot sh k #corner #line [322390.905, 464438.009, 0.0]
                addKnot sh k #corner #line [322585.089, 464222.150, 0.0]
                addKnot sh k #corner #line [322604.679, 464236.919, 0.0]
                addKnot sh k #corner #line [322646.042, 464186.402, 0.0]
                addKnot sh k #corner #line [322629.945, 464172.287, 0.0]
                addKnot sh k #corner #line [323574.505, 463122.296, 0.0]
                addKnot sh k #corner #line [323594.047, 463138.927, 0.0]
                addKnot sh k #corner #line [324067.681, 462625.836, 0.0]
                addKnot sh k #corner #line [324664.831, 461998.354, 0.0]
                addKnot sh k #corner #line [324647.085, 461980.161, 0.0]
                addKnot sh k #corner #line [325605.670, 461011.070, 0.0]
                addKnot sh k #corner #line [325618.405, 461021.759, 0.0]
                addKnot sh k #corner #line [325663.233, 460974.422, 0.0]
                addKnot sh k #corner #line [325652.798, 460963.425, 0.0]
                addKnot sh k #corner #line [326410.651, 460197.266, 0.0]
                addKnot sh k #corner #line [326617.900, 460001.044, 0.0]
                addKnot sh k #corner #line [326635.502, 460016.480, 0.0]
                addKnot sh k #corner #line [326680.449, 459968.988, 0.0]
                addKnot sh k #corner #line [326666.625, 459954.911, 0.0]
                addKnot sh k #corner #line [327657.380, 459016.868, 0.0]
                addKnot sh k #corner #line [327669.396, 459028.677, 0.0]
                addKnot sh k #corner #line [327717.113, 458984.114, 0.0]
                addKnot sh k #corner #line [327706.034, 458970.803, 0.0]
                addKnot sh k #corner #line [328256.083, 458450.018, 0.0]
                addKnot sh k #corner #line [328709.439, 458048.120, 0.0]
                addKnot sh k #corner #line [328723.209, 458061.381, 0.0]
                addKnot sh k #corner #line [328770.868, 458016.755, 0.0]
                addKnot sh k #corner #line [328759.593, 458003.659, 0.0]
                addKnot sh k #corner #line [329780.135, 457098.954, 0.0]
                addKnot sh k #corner #line [329793.345, 457113.087, 0.0]
                addKnot sh k #corner #line [329842.674, 457070.314, 0.0]
                addKnot sh k #corner #line [329830.273, 457054.507, 0.0]
                addKnot sh k #corner #line [330157.775, 456764.178, 0.0]
                addKnot sh k #corner #line [330870.218, 456173.135, 0.0]
                addKnot sh k #corner #line [330882.134, 456185.334, 0.0]
                addKnot sh k #corner #line [330931.349, 456142.578, 0.0]
                addKnot sh k #corner #line [330921.795, 456130.346, 0.0]
                addKnot sh k #corner #line [331970.769, 455260.118, 0.0]
                addKnot sh k #corner #line [331987.606, 455277.984, 0.0]
                addKnot sh k #corner #line [332036.878, 455235.147, 0.0]
                addKnot sh k #corner #line [332022.347, 455217.329, 0.0]
                addKnot sh k #corner #line [332113.685, 455141.554, 0.0]
                addKnot sh k #corner #line [333098.044, 454377.969, 0.0]
                addKnot sh k #corner #line [333108.226, 454389.785, 0.0]
                addKnot sh k #corner #line [333159.756, 454349.845, 0.0]
                addKnot sh k #corner #line [333150.984, 454336.903, 0.0]
                addKnot sh k #corner #line [334121.712, 453583.891, 0.0]
                addKnot sh k #corner #line [334231.106, 453504.634, 0.0]
                addKnot sh k #corner #line [334246.207, 453523.194, 0.0]
                addKnot sh k #corner #line [334298.504, 453484.106, 0.0]
                addKnot sh k #corner #line [334285.368, 453465.321, 0.0]
                addKnot sh k #corner #line [335389.315, 452665.502, 0.0]
                addKnot sh k #corner #line [335400.193, 452678.404, 0.0]
                addKnot sh k #corner #line [335452.428, 452639.392, 0.0]
                addKnot sh k #corner #line [335443.577, 452626.188, 0.0]
                addKnot sh k #corner #line [336179.701, 452092.860, 0.0]
                addKnot sh k #corner #line [336556.030, 451838.583, 0.0]
                addKnot sh k #corner #line [336569.571, 451855.052, 0.0]
                addKnot sh k #corner #line [336621.867, 451815.964, 0.0]
                addKnot sh k #corner #line [336611.607, 451801.031, 0.0]
                addKnot sh k #corner #line [337746.186, 451034.424, 0.0]
                addKnot sh k #corner #line [337756.745, 451049.054, 0.0]
                addKnot sh k #corner #line [337811.171, 451012.990, 0.0]
                addKnot sh k #corner #line [337801.702, 450996.913, 0.0]
                addKnot sh k #corner #line [338285.440, 450670.063, 0.0]
                addKnot sh k #corner #line [338945.313, 450255.030, 0.0]
                addKnot sh k #corner #line [338955.974, 450269.287, 0.0]
                addKnot sh k #corner #line [339010.286, 450233.224, 0.0]
                addKnot sh k #corner #line [339002.044, 450219.348, 0.0]
                addKnot sh k #corner #line [340155.820, 449493.670, 0.0]
                addKnot sh k #corner #line [340169.119, 449511.902, 0.0]
                addKnot sh k #corner #line [340223.497, 449475.767, 0.0]
                addKnot sh k #corner #line [340212.551, 449457.988, 0.0]
                addKnot sh k #corner #line [340436.669, 449317.027, 0.0]
                addKnot sh k #corner #line [341386.210, 448762.372, 0.0]
                addKnot sh k #corner #line [341395.056, 448775.478, 0.0]
                addKnot sh k #corner #line [341451.282, 448742.478, 0.0]
                addKnot sh k #corner #line [341444.063, 448728.578, 0.0]
                addKnot sh k #corner #line [342568.079, 448072.006, 0.0]
                addKnot sh k #corner #line [342635.990, 448088.972, 0.0]
                addKnot sh k #corner #line [342652.393, 448025.045, 0.0]
                addKnot sh k #corner #line [342586.574, 448007.589, 0.0]
                addKnot sh k #corner #line [341967.983, 446916.704, 0.0]
                addKnot sh k #corner #line [341990.338, 446902.434, 0.0]
                addKnot sh k #corner #line [341957.194, 446846.075, 0.0]
                addKnot sh k #corner #line [341934.931, 446858.417, 0.0]
                addKnot sh k #corner #line [341285.623, 445713.364, 0.0]
                addKnot sh k #corner #line [341307.978, 445699.093, 0.0]
                addKnot sh k #corner #line [341274.834, 445642.734, 0.0]
                addKnot sh k #corner #line [341252.570, 445655.076, 0.0]
                addKnot sh k #corner #line [340603.263, 444510.025, 0.0]
                addKnot sh k #corner #line [340625.619, 444495.754, 0.0]
                addKnot sh k #corner #line [339885.716, 443190.938, 0.0]
                addKnot sh k #corner #line [339852.572, 443134.579, 0.0]
                addKnot sh k #corner #line [339830.309, 443146.921, 0.0]
                addKnot sh k #corner #line [339214.137, 442060.304, 0.0]
                addKnot sh k #corner #line [339236.502, 442046.027, 0.0]
                addKnot sh k #corner #line [339203.357, 441989.668, 0.0]
                addKnot sh k #corner #line [339181.084, 442002.016, 0.0]
                addKnot sh k #corner #line [338564.540, 440914.741, 0.0]
                addKnot sh k #corner #line [338586.905, 440900.465, 0.0]
                addKnot sh k #corner #line [338553.760, 440844.105, 0.0]
                addKnot sh k #corner #line [338531.487, 440856.453, 0.0]
                addKnot sh k #corner #line [337914.958, 439769.206, 0.0]
                addKnot sh k #corner #line [337939.314, 439753.762, 0.0]
                addKnot sh k #corner #line [337906.170, 439697.403, 0.0]
                addKnot sh k #corner #line [337881.906, 439710.918, 0.0]
                addKnot sh k #corner #line [337254.188, 438603.939, 0.0]
                addKnot sh k #corner #line [337281.113, 438586.988, 0.0]
                addKnot sh k #corner #line [337247.968, 438530.628, 0.0]
                addKnot sh k #corner #line [337221.135, 438545.651, 0.0]
                addKnot sh k #corner #line [336593.191, 437438.272, 0.0]
                addKnot sh k #corner #line [336617.804, 437422.677, 0.0]
                addKnot sh k #corner #line [336584.659, 437366.317, 0.0]
                addKnot sh k #corner #line [336560.138, 437379.984, 0.0]
                addKnot sh k #corner #line [335932.216, 436272.644, 0.0]
                addKnot sh k #corner #line [335954.642, 436259.067, 0.0]
                addKnot sh k #corner #line [335937.781, 436229.872, 0.0]
                addKnot sh k #corner #line [335979.588, 436206.165, 0.0]
                addKnot sh k #corner #line [342697.840, 448053.785, 0.0]
                addKnot sh k #corner #line [342676.093, 448066.117, 0.0]
                addKnot sh k #corner #line [342688.696, 448087.707, 0.0]
                addKnot sh k #corner #line [340493.342, 449369.216, 0.0]
                addKnot sh k #corner #line [338341.551, 450721.827, 0.0]
                addKnot sh k #corner #line [336235.286, 452144.292, 0.0]
                addKnot sh k #corner #line [334176.812, 453635.078, 0.0]
                addKnot sh k #corner #line [332168.345, 455192.583, 0.0]
                addKnot sh k #corner #line [330212.047, 456815.129, 0.0]
                addKnot sh k #corner #line [328310.022, 458500.971, 0.0]
                addKnot sh k #corner #line [326464.319, 460248.295, 0.0]
                addKnot sh k #corner #line [324676.792, 462055.351, 0.0]
                addKnot sh k #corner #line [324446.641, 462296.820, 0.0]
                addKnot sh k #corner #line [323650.611, 463148.338, 0.0]
                addKnot sh k #corner #line [322553.836, 464364.968, 0.0]
                addKnot sh k #corner #line [321483.096, 465604.430, 0.0]
                addKnot sh k #corner #line [320438.797, 466866.251, 0.0]
                addKnot sh k #corner #line [319421.406, 468149.866, 0.0]
                addKnot sh k #corner #line [318431.378, 469454.702, 0.0]
                addKnot sh k #corner #line [317469.156, 470780.176, 0.0]
                addKnot sh k #corner #line [316535.169, 472125.694, 0.0]
                addKnot sh k #corner #line [315629.835, 473490.657, 0.0]
                addKnot sh k #corner #line [314753.417, 474874.676, 0.0]
                addKnot sh k #corner #line [314735.842, 474863.547, 0.0]
                addKnot sh k #corner #line [314003.939, 476066.243, 0.0]
                addKnot sh k #corner #line [314023.704, 476077.971, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [331589.524, 428614.319, 0.0]
                addKnot sh k #corner #line [331611.964, 428600.895, 0.0]
                addKnot sh k #corner #line [331592.593, 428567.144, 0.0]
                addKnot sh k #corner #line [331613.522, 428555.275, 0.0]
                addKnot sh k #corner #line [331635.666, 428545.671, 0.0]
                addKnot sh k #corner #line [334943.747, 434379.463, 0.0]
                addKnot sh k #corner #line [334901.941, 434403.170, 0.0]
                addKnot sh k #corner #line [334887.741, 434379.539, 0.0]
                addKnot sh k #corner #line [334865.819, 434392.057, 0.0]
                addKnot sh k #corner #line [334237.002, 433283.140, 0.0]
                addKnot sh k #corner #line [334259.367, 433268.864, 0.0]
                addKnot sh k #corner #line [334226.223, 433212.505, 0.0]
                addKnot sh k #corner #line [334203.950, 433224.852, 0.0]
                addKnot sh k #corner #line [333575.133, 432115.935, 0.0]
                addKnot sh k #corner #line [333597.498, 432101.659, 0.0]
                addKnot sh k #corner #line [333564.353, 432045.299, 0.0]
                addKnot sh k #corner #line [333542.080, 432057.647, 0.0]
                addKnot sh k #corner #line [332913.263, 430948.729, 0.0]
                addKnot sh k #corner #line [332935.628, 430934.453, 0.0]
                addKnot sh k #corner #line [332902.484, 430878.094, 0.0]
                addKnot sh k #corner #line [332880.211, 430890.442, 0.0]
                addKnot sh k #corner #line [332251.394, 429781.525, 0.0]
                addKnot sh k #corner #line [332273.759, 429767.248, 0.0]
                addKnot sh k #corner #line [332240.614, 429710.888, 0.0]
                addKnot sh k #corner #line [332218.341, 429723.236, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [328685.278, 423492.688, 0.0]
                addKnot sh k #corner #line [328000.531, 422285.140, 0.0]
                addKnot sh k #corner #line [328023.031, 422271.429, 0.0]
                addKnot sh k #corner #line [328004.899, 422240.180, 0.0]
                addKnot sh k #corner #line [328046.673, 422216.491, 0.0]
                addKnot sh k #corner #line [330919.160, 427282.115, 0.0]
                addKnot sh k #corner #line [330877.420, 427305.784, 0.0]
                addKnot sh k #corner #line [330860.689, 427277.707, 0.0]
                addKnot sh k #corner #line [330838.673, 427290.195, 0.0]
                addKnot sh k #corner #line [330153.927, 426082.648, 0.0]
                addKnot sh k #corner #line [330176.292, 426068.371, 0.0]
                addKnot sh k #corner #line [330143.147, 426012.011, 0.0]
                addKnot sh k #corner #line [330120.874, 426024.359, 0.0]
                addKnot sh k #corner #line [329436.128, 424816.811, 0.0]
                addKnot sh k #corner #line [329458.493, 424802.535, 0.0]
                addKnot sh k #corner #line [329425.349, 424746.176, 0.0]
                addKnot sh k #corner #line [329403.076, 424758.524, 0.0]
                addKnot sh k #corner #line [328718.330, 423550.976, 0.0]
                addKnot sh k #corner #line [328740.695, 423536.700, 0.0]
                addKnot sh k #corner #line [328707.550, 423480.340, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [317872.223, 422569.546, 0.0]
                addKnot sh k #corner #line [317857.837, 422548.418, 0.0]
                addKnot sh k #corner #line [317828.646, 422567.359, 0.0]
                addKnot sh k #corner #line [317801.984, 422527.475, 0.0]
                addKnot sh k #corner #line [318637.773, 421968.768, 0.0]
                addKnot sh k #corner #line [319478.622, 421417.503, 0.0]
                addKnot sh k #corner #line [320324.373, 420873.786, 0.0]
                addKnot sh k #corner #line [321181.606, 420333.553, 0.0]
                addKnot sh k #corner #line [322030.304, 419809.173, 0.0]
                addKnot sh k #corner #line [322890.349, 419288.361, 0.0]
                addKnot sh k #corner #line [323755.021, 418775.269, 0.0]
                addKnot sh k #corner #line [324624.251, 418269.937, 0.0]
                addKnot sh k #corner #line [325497.873, 417772.462, 0.0]
                addKnot sh k #corner #line [325510.243, 417794.186, 0.0]
                addKnot sh k #corner #line [325531.990, 417781.855, 0.0]
                addKnot sh k #corner #line [327011.046, 420390.165, 0.0]
                addKnot sh k #corner #line [326969.778, 420414.687, 0.0]
                addKnot sh k #corner #line [326953.358, 420387.140, 0.0]
                addKnot sh k #corner #line [326931.342, 420399.628, 0.0]
                addKnot sh k #corner #line [326224.493, 419153.100, 0.0]
                addKnot sh k #corner #line [326246.857, 419138.824, 0.0]
                addKnot sh k #corner #line [326213.713, 419082.465, 0.0]
                addKnot sh k #corner #line [326191.440, 419094.812, 0.0]
                addKnot sh k #corner #line [325516.224, 417904.070, 0.0]
                addKnot sh k #corner #line [325534.116, 417834.258, 0.0]
                addKnot sh k #corner #line [325470.121, 417817.399, 0.0]
                addKnot sh k #corner #line [325452.334, 417883.549, 0.0]
                addKnot sh k #corner #line [324256.159, 418569.525, 0.0]
                addKnot sh k #corner #line [324241.509, 418546.523, 0.0]
                addKnot sh k #corner #line [324185.150, 418579.667, 0.0]
                addKnot sh k #corner #line [324198.235, 418603.199, 0.0]
                addKnot sh k #corner #line [322957.291, 419334.684, 0.0]
                addKnot sh k #corner #line [322943.729, 419312.779, 0.0]
                addKnot sh k #corner #line [322887.292, 419345.792, 0.0]
                addKnot sh k #corner #line [322899.823, 419369.134, 0.0]
                addKnot sh k #corner #line [321669.819, 420118.889, 0.0]
                addKnot sh k #corner #line [321655.985, 420096.521, 0.0]
                addKnot sh k #corner #line [321599.548, 420129.533, 0.0]
                addKnot sh k #corner #line [321612.806, 420154.115, 0.0]
                addKnot sh k #corner #line [320392.002, 420918.634, 0.0]
                addKnot sh k #corner #line [320378.878, 420897.478, 0.0]
                addKnot sh k #corner #line [320322.441, 420930.490, 0.0]
                addKnot sh k #corner #line [320335.447, 420954.643, 0.0]
                addKnot sh k #corner #line [319128.141, 421735.772, 0.0]
                addKnot sh k #corner #line [319112.426, 421713.630, 0.0]
                addKnot sh k #corner #line [319057.791, 421749.547, 0.0]
                addKnot sh k #corner #line [319072.109, 421772.507, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [284030.550, 458478.215, 0.0]
                addKnot sh k #corner #line [284008.063, 458465.715, 0.0]
                addKnot sh k #corner #line [283974.833, 458522.113, 0.0]
                addKnot sh k #corner #line [283933.016, 458497.088, 0.0]
                addKnot sh k #corner #line [284589.749, 457399.712, 0.0]
                addKnot sh k #corner #line [285259.009, 456309.764, 0.0]
                addKnot sh k #corner #line [285940.637, 455227.507, 0.0]
                addKnot sh k #corner #line [286634.543, 454153.082, 0.0]
                addKnot sh k #corner #line [287340.639, 453086.628, 0.0]
                addKnot sh k #corner #line [288058.832, 452028.283, 0.0]
                addKnot sh k #corner #line [288789.030, 450978.184, 0.0]
                addKnot sh k #corner #line [289531.138, 449936.468, 0.0]
                addKnot sh k #corner #line [290285.060, 448903.269, 0.0]
                addKnot sh k #corner #line [291067.547, 447856.446, 0.0]
                addKnot sh k #corner #line [291862.162, 446818.796, 0.0]
                addKnot sh k #corner #line [292668.796, 445790.463, 0.0]
                addKnot sh k #corner #line [293487.341, 444771.585, 0.0]
                addKnot sh k #corner #line [294317.686, 443762.300, 0.0]
                addKnot sh k #corner #line [295159.717, 442762.744, 0.0]
                addKnot sh k #corner #line [296013.322, 441773.054, 0.0]
                addKnot sh k #corner #line [296878.385, 440793.362, 0.0]
                addKnot sh k #corner #line [297754.788, 439823.802, 0.0]
                addKnot sh k #corner #line [298642.412, 438864.505, 0.0]
                addKnot sh k #corner #line [299541.139, 437915.601, 0.0]
                addKnot sh k #corner #line [300450.845, 436977.217, 0.0]
                addKnot sh k #corner #line [301371.409, 436049.482, 0.0]
                addKnot sh k #corner #line [302302.704, 435132.521, 0.0]
                addKnot sh k #corner #line [303244.606, 434226.458, 0.0]
                addKnot sh k #corner #line [304196.986, 433331.415, 0.0]
                addKnot sh k #corner #line [305159.715, 432447.515, 0.0]
                addKnot sh k #corner #line [306132.664, 431574.876, 0.0]
                addKnot sh k #corner #line [307115.701, 430713.616, 0.0]
                addKnot sh k #corner #line [308108.692, 429863.853, 0.0]
                addKnot sh k #corner #line [309111.503, 429025.701, 0.0]
                addKnot sh k #corner #line [310123.999, 428199.274, 0.0]
                addKnot sh k #corner #line [311146.041, 427384.683, 0.0]
                addKnot sh k #corner #line [312177.493, 426582.040, 0.0]
                addKnot sh k #corner #line [313218.213, 425791.452, 0.0]
                addKnot sh k #corner #line [314268.062, 425013.026, 0.0]
                addKnot sh k #corner #line [315463.134, 424149.647, 0.0]
                addKnot sh k #corner #line [316558.195, 423379.204, 0.0]
                addKnot sh k #corner #line [316585.592, 423418.579, 0.0]
                addKnot sh k #corner #line [316558.694, 423436.488, 0.0]
                addKnot sh k #corner #line [316572.972, 423458.929, 0.0]
                addKnot sh k #corner #line [315395.570, 424288.778, 0.0]
                addKnot sh k #corner #line [315381.538, 424268.506, 0.0]
                addKnot sh k #corner #line [315326.821, 424304.296, 0.0]
                addKnot sh k #corner #line [315341.117, 424327.920, 0.0]
                addKnot sh k #corner #line [314207.475, 425150.071, 0.0]
                addKnot sh k #corner #line [314190.864, 425129.157, 0.0]
                addKnot sh k #corner #line [314138.224, 425167.937, 0.0]
                addKnot sh k #corner #line [314153.655, 425189.977, 0.0]
                addKnot sh k #corner #line [313028.698, 426028.348, 0.0]
                addKnot sh k #corner #line [313012.315, 426007.098, 0.0]
                addKnot sh k #corner #line [312959.585, 426045.755, 0.0]
                addKnot sh k #corner #line [312975.339, 426068.882, 0.0]
                addKnot sh k #corner #line [312222.598, 426640.705, 0.0]
                addKnot sh k #corner #line [311861.378, 426921.795, 0.0]
                addKnot sh k #corner #line [311845.007, 426900.561, 0.0]
                addKnot sh k #corner #line [311792.277, 426939.218, 0.0]
                addKnot sh k #corner #line [311808.482, 426962.957, 0.0]
                addKnot sh k #corner #line [311191.827, 427442.819, 0.0]
                addKnot sh k #corner #line [310707.243, 427829.043, 0.0]
                addKnot sh k #corner #line [310689.067, 427807.848, 0.0]
                addKnot sh k #corner #line [310637.989, 427848.665, 0.0]
                addKnot sh k #corner #line [310654.848, 427870.803, 0.0]
                addKnot sh k #corner #line [310170.457, 428256.873, 0.0]
                addKnot sh k #corner #line [309563.410, 428752.362, 0.0]
                addKnot sh k #corner #line [309545.894, 428731.382, 0.0]
                addKnot sh k #corner #line [309494.722, 428772.080, 0.0]
                addKnot sh k #corner #line [309511.501, 428794.732, 0.0]
                addKnot sh k #corner #line [309158.629, 429082.756, 0.0]
                addKnot sh k #corner #line [308431.622, 429690.390, 0.0]
                addKnot sh k #corner #line [308414.564, 429669.984, 0.0]
                addKnot sh k #corner #line [308363.392, 429710.682, 0.0]
                addKnot sh k #corner #line [308380.199, 429733.369, 0.0]
                addKnot sh k #corner #line [307312.072, 430642.966, 0.0]
                addKnot sh k #corner #line [307295.616, 430623.315, 0.0]
                addKnot sh k #corner #line [307244.445, 430664.012, 0.0]
                addKnot sh k #corner #line [307261.137, 430686.554, 0.0]
                addKnot sh k #corner #line [306204.953, 431609.925, 0.0]
                addKnot sh k #corner #line [306189.244, 431591.210, 0.0]
                addKnot sh k #corner #line [306137.998, 431631.973, 0.0]
                addKnot sh k #corner #line [306154.767, 431654.455, 0.0]
                addKnot sh k #corner #line [305113.716, 432590.205, 0.0]
                addKnot sh k #corner #line [305095.344, 432570.940, 0.0]
                addKnot sh k #corner #line [305046.943, 432614.898, 0.0]
                addKnot sh k #corner #line [305064.362, 432635.518, 0.0]
                addKnot sh k #corner #line [304033.202, 433586.888, 0.0]
                addKnot sh k #corner #line [304014.687, 433567.466, 0.0]
                addKnot sh k #corner #line [303966.287, 433611.424, 0.0]
                addKnot sh k #corner #line [303984.373, 433632.777, 0.0]
                addKnot sh k #corner #line [303295.596, 434280.087, 0.0]
                addKnot sh k #corner #line [302965.670, 434597.460, 0.0]
                addKnot sh k #corner #line [302947.167, 434578.051, 0.0]
                addKnot sh k #corner #line [302898.767, 434622.009, 0.0]
                addKnot sh k #corner #line [302917.366, 434643.926, 0.0]
                addKnot sh k #corner #line [302354.315, 435185.553, 0.0]
                addKnot sh k #corner #line [301911.302, 435621.748, 0.0]
                addKnot sh k #corner #line [301892.967, 435602.524, 0.0]
                addKnot sh k #corner #line [301844.566, 435646.482, 0.0]
                addKnot sh k #corner #line [301863.523, 435668.791, 0.0]
                addKnot sh k #corner #line [301423.634, 436101.910, 0.0]
                addKnot sh k #corner #line [300870.279, 436659.576, 0.0]
                addKnot sh k #corner #line [300852.267, 436640.707, 0.0]
                addKnot sh k #corner #line [300803.797, 436684.735, 0.0]
                addKnot sh k #corner #line [300823.025, 436707.198, 0.0]
                addKnot sh k #corner #line [300503.677, 437029.034, 0.0]
                addKnot sh k #corner #line [299845.081, 437708.391, 0.0]
                addKnot sh k #corner #line [299824.566, 437690.011, 0.0]
                addKnot sh k #corner #line [299779.253, 437737.146, 0.0]
                addKnot sh k #corner #line [299798.446, 437756.496, 0.0]
                addKnot sh k #corner #line [298831.208, 438772.780, 0.0]
                addKnot sh k #corner #line [298811.719, 438754.858, 0.0]
                addKnot sh k #corner #line [298766.298, 438801.887, 0.0]
                addKnot sh k #corner #line [298785.135, 438821.427, 0.0]
                addKnot sh k #corner #line [297830.932, 439850.468, 0.0]
                addKnot sh k #corner #line [297810.920, 439833.531, 0.0]
                addKnot sh k #corner #line [297766.864, 439881.843, 0.0]
                addKnot sh k #corner #line [297785.730, 439899.924, 0.0]
                addKnot sh k #corner #line [296846.067, 440941.763, 0.0]
                addKnot sh k #corner #line [296826.295, 440924.527, 0.0]
                addKnot sh k #corner #line [296782.127, 440972.736, 0.0]
                addKnot sh k #corner #line [296801.713, 440991.994, 0.0]
                addKnot sh k #corner #line [295875.672, 442045.950, 0.0]
                addKnot sh k #corner #line [295855.724, 442028.553, 0.0]
                addKnot sh k #corner #line [295811.557, 442076.762, 0.0]
                addKnot sh k #corner #line [295831.894, 442096.706, 0.0]
                addKnot sh k #corner #line [295216.035, 442810.749, 0.0]
                addKnot sh k #corner #line [294919.641, 443162.591, 0.0]
                addKnot sh k #corner #line [294899.688, 443145.189, 0.0]
                addKnot sh k #corner #line [294855.520, 443193.398, 0.0]
                addKnot sh k #corner #line [294876.440, 443213.875, 0.0]
                addKnot sh k #corner #line [294374.558, 443809.646, 0.0]
                addKnot sh k #corner #line [293978.138, 444291.495, 0.0]
                addKnot sh k #corner #line [293958.350, 444274.244, 0.0]
                addKnot sh k #corner #line [293914.119, 444322.529, 0.0]
                addKnot sh k #corner #line [293935.513, 444343.306, 0.0]
                addKnot sh k #corner #line [293544.760, 444818.267, 0.0]
                addKnot sh k #corner #line [293051.324, 445432.468, 0.0]
                addKnot sh k #corner #line [293031.871, 445415.523, 0.0]
                addKnot sh k #corner #line [292987.641, 445463.808, 0.0]
                addKnot sh k #corner #line [293009.277, 445484.806, 0.0]
                addKnot sh k #corner #line [292726.755, 445836.473, 0.0]
                addKnot sh k #corner #line [292139.357, 446585.313, 0.0]
                addKnot sh k #corner #line [292120.411, 446568.832, 0.0]
                addKnot sh k #corner #line [292076.180, 446617.117, 0.0]
                addKnot sh k #corner #line [292097.888, 446638.180, 0.0]
                addKnot sh k #corner #line [291242.393, 447749.834, 0.0]
                addKnot sh k #corner #line [291224.125, 447733.973, 0.0]
                addKnot sh k #corner #line [291179.895, 447782.258, 0.0]
                addKnot sh k #corner #line [291201.503, 447803.230, 0.0]
                addKnot sh k #corner #line [290364.666, 448920.369, 0.0]
                addKnot sh k #corner #line [290342.983, 448905.610, 0.0]
                addKnot sh k #corner #line [290304.220, 448958.263, 0.0]
                addKnot sh k #corner #line [290324.861, 448974.263, 0.0]
                addKnot sh k #corner #line [289514.232, 450087.737, 0.0]
                addKnot sh k #corner #line [289492.383, 450072.379, 0.0]
                addKnot sh k #corner #line [289453.497, 450124.942, 0.0]
                addKnot sh k #corner #line [289475.353, 450142.314, 0.0]
                addKnot sh k #corner #line [288675.682, 451270.810, 0.0]
                addKnot sh k #corner #line [288653.533, 451255.231, 0.0]
                addKnot sh k #corner #line [288614.648, 451307.794, 0.0]
                addKnot sh k #corner #line [288637.416, 451325.839, 0.0]
                addKnot sh k #corner #line [288119.828, 452070.184, 0.0]
                addKnot sh k #corner #line [287858.742, 452454.925, 0.0]
                addKnot sh k #corner #line [287836.453, 452439.242, 0.0]
                addKnot sh k #corner #line [287797.567, 452491.805, 0.0]
                addKnot sh k #corner #line [287821.091, 452510.408, 0.0]
                addKnot sh k #corner #line [287402.108, 453127.831, 0.0]
                addKnot sh k #corner #line [287053.675, 453654.087, 0.0]
                addKnot sh k #corner #line [287031.363, 453638.388, 0.0]
                addKnot sh k #corner #line [286992.423, 453691.033, 0.0]
                addKnot sh k #corner #line [287016.639, 453710.025, 0.0]
                addKnot sh k #corner #line [286696.477, 454193.583, 0.0]
                addKnot sh k #corner #line [286263.903, 454863.368, 0.0]
                addKnot sh k #corner #line [286241.700, 454847.749, 0.0]
                addKnot sh k #corner #line [286202.760, 454900.394, 0.0]
                addKnot sh k #corner #line [286227.483, 454919.760, 0.0]
                addKnot sh k #corner #line [286003.027, 455267.300, 0.0]
                addKnot sh k #corner #line [285489.556, 456082.567, 0.0]
                addKnot sh k #corner #line [285467.593, 456067.126, 0.0]
                addKnot sh k #corner #line [285428.653, 456119.771, 0.0]
                addKnot sh k #corner #line [285453.752, 456139.414, 0.0]
                addKnot sh k #corner #line [284727.624, 457316.591, 0.0]
                addKnot sh k #corner #line [284706.057, 457301.441, 0.0]
                addKnot sh k #corner #line [284667.118, 457354.086, 0.0]
                addKnot sh k #corner #line [284692.439, 457373.893, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [307774.491, 484287.264, 0.0]
                addKnot sh k #corner #line [307783.889, 484257.859, 0.0]
                addKnot sh k #corner #line [307762.151, 484250.387, 0.0]
                addKnot sh k #corner #line [308024.867, 483647.030, 0.0]
                addKnot sh k #corner #line [308338.166, 482945.009, 0.0]
                addKnot sh k #corner #line [308362.004, 482955.108, 0.0]
                addKnot sh k #corner #line [308389.007, 482895.563, 0.0]
                addKnot sh k #corner #line [308365.767, 482883.959, 0.0]
                addKnot sh k #corner #line [308375.264, 482862.952, 0.0]
                addKnot sh k #corner #line [308398.044, 482873.251, 0.0]
                addKnot sh k #corner #line [308408.389, 482850.492, 0.0]
                addKnot sh k #corner #line [308447.458, 482868.250, 0.0]
                addKnot sh k #corner #line [308437.672, 482892.323, 0.0]
                addKnot sh k #corner #line [308497.281, 482919.187, 0.0]
                addKnot sh k #corner #line [308508.452, 482895.976, 0.0]
                addKnot sh k #corner #line [309980.976, 483565.319, 0.0]
                addKnot sh k #corner #line [310005.882, 483630.494, 0.0]
                addKnot sh k #corner #line [310067.922, 483607.218, 0.0]
                addKnot sh k #corner #line [310043.986, 483542.524, 0.0]
                addKnot sh k #corner #line [310399.579, 482770.430, 0.0]
                addKnot sh k #corner #line [310615.459, 482315.992, 0.0]
                addKnot sh k #corner #line [310636.558, 482326.252, 0.0]
                addKnot sh k #corner #line [310666.913, 482268.447, 0.0]
                addKnot sh k #corner #line [310644.230, 482255.426, 0.0]
                addKnot sh k #corner #line [310795.157, 481937.717, 0.0]
                addKnot sh k #corner #line [311262.558, 480986.973, 0.0]
                addKnot sh k #corner #line [311284.686, 480997.877, 0.0]
                addKnot sh k #corner #line [311315.112, 480940.005, 0.0]
                addKnot sh k #corner #line [311292.741, 480927.148, 0.0]
                addKnot sh k #corner #line [311615.867, 480286.693, 0.0]
                addKnot sh k #corner #line [311935.735, 479671.009, 0.0]
                addKnot sh k #corner #line [311958.060, 479682.016, 0.0]
                addKnot sh k #corner #line [311988.487, 479624.144, 0.0]
                addKnot sh k #corner #line [311966.624, 479611.553, 0.0]
                addKnot sh k #corner #line [312040.885, 479468.615, 0.0]
                addKnot sh k #corner #line [312633.700, 478368.244, 0.0]
                addKnot sh k #corner #line [312654.333, 478379.091, 0.0]
                addKnot sh k #corner #line [312686.497, 478322.273, 0.0]
                addKnot sh k #corner #line [312665.995, 478309.537, 0.0]
                addKnot sh k #corner #line [312919.943, 477847.905, 0.0]
                addKnot sh k #corner #line [313366.154, 477059.123, 0.0]
                addKnot sh k #corner #line [313389.387, 477071.106, 0.0]
                addKnot sh k #corner #line [313421.492, 477014.148, 0.0]
                addKnot sh k #corner #line [313399.674, 477001.108, 0.0]
                addKnot sh k #corner #line [313804.144, 476305.540, 0.0]
                addKnot sh k #corner #line [313826.966, 476318.368, 0.0]
                addKnot sh k #corner #line [313860.408, 476262.170, 0.0]
                addKnot sh k #corner #line [313900.804, 476285.783, 0.0]
                addKnot sh k #corner #line [313436.519, 477084.479, 0.0]
                addKnot sh k #corner #line [312981.846, 477888.515, 0.0]
                addKnot sh k #corner #line [312536.775, 478697.905, 0.0]
                addKnot sh k #corner #line [312101.368, 479512.535, 0.0]
                addKnot sh k #corner #line [311675.687, 480332.290, 0.0]
                addKnot sh k #corner #line [311259.793, 481157.052, 0.0]
                addKnot sh k #corner #line [310853.745, 481986.706, 0.0]
                addKnot sh k #corner #line [310457.599, 482821.134, 0.0]
                addKnot sh k #corner #line [310071.351, 483660.353, 0.0]
                addKnot sh k #corner #line [310048.641, 483649.900, 0.0]
                addKnot sh k #corner #line [310038.296, 483672.660, 0.0]
                addKnot sh k #corner #line [308422.452, 482938.171, 0.0]
                addKnot sh k #corner #line [308088.289, 483686.625, 0.0]
                addKnot sh k #corner #line [307818.632, 484306.277, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [305791.342, 535902.587, 0.0]
                addKnot sh k #corner #line [305815.491, 535895.887, 0.0]
                addKnot sh k #corner #line [305807.253, 535863.521, 0.0]
                addKnot sh k #corner #line [305853.779, 535851.067, 0.0]
                addKnot sh k #corner #line [306203.438, 537102.500, 0.0]
                addKnot sh k #corner #line [306573.972, 538347.693, 0.0]
                addKnot sh k #corner #line [306965.333, 539586.498, 0.0]
                addKnot sh k #corner #line [307377.412, 540818.566, 0.0]
                addKnot sh k #corner #line [307810.093, 542043.551, 0.0]
                addKnot sh k #corner #line [308263.253, 543261.108, 0.0]
                addKnot sh k #corner #line [308736.766, 544470.896, 0.0]
                addKnot sh k #corner #line [309230.497, 545672.574, 0.0]
                addKnot sh k #corner #line [309744.393, 546865.997, 0.0]
                addKnot sh k #corner #line [309721.431, 546875.884, 0.0]
                addKnot sh k #corner #line [309731.422, 546898.801, 0.0]
                addKnot sh k #corner #line [298317.613, 551874.846, 0.0]
                addKnot sh k #corner #line [298298.288, 551830.519, 0.0]
                addKnot sh k #corner #line [298328.692, 551817.424, 0.0]
                addKnot sh k #corner #line [298318.987, 551793.520, 0.0]
                addKnot sh k #corner #line [299495.078, 551280.783, 0.0]
                addKnot sh k #corner #line [299505.453, 551303.747, 0.0]
                addKnot sh k #corner #line [299565.708, 551278.365, 0.0]
                addKnot sh k #corner #line [299556.500, 551254.006, 0.0]
                addKnot sh k #corner #line [300732.673, 550741.233, 0.0]
                addKnot sh k #corner #line [300743.069, 550764.248, 0.0]
                addKnot sh k #corner #line [300803.324, 550738.867, 0.0]
                addKnot sh k #corner #line [300794.093, 550714.456, 0.0]
                addKnot sh k #corner #line [302089.356, 550149.764, 0.0]
                addKnot sh k #corner #line [302099.869, 550173.056, 0.0]
                addKnot sh k #corner #line [302160.124, 550147.674, 0.0]
                addKnot sh k #corner #line [302150.777, 550122.986, 0.0]
                addKnot sh k #corner #line [303446.036, 549558.296, 0.0]
                addKnot sh k #corner #line [303456.549, 549581.588, 0.0]
                addKnot sh k #corner #line [303516.804, 549556.207, 0.0]
                addKnot sh k #corner #line [303507.456, 549531.519, 0.0]
                addKnot sh k #corner #line [304802.716, 548966.828, 0.0]
                addKnot sh k #corner #line [304813.229, 548990.120, 0.0]
                addKnot sh k #corner #line [304873.484, 548964.739, 0.0]
                addKnot sh k #corner #line [304864.136, 548940.051, 0.0]
                addKnot sh k #corner #line [306159.396, 548375.360, 0.0]
                addKnot sh k #corner #line [306169.909, 548398.652, 0.0]
                addKnot sh k #corner #line [306230.164, 548373.271, 0.0]
                addKnot sh k #corner #line [306220.816, 548348.583, 0.0]
                addKnot sh k #corner #line [307516.075, 547783.892, 0.0]
                addKnot sh k #corner #line [307526.589, 547807.185, 0.0]
                addKnot sh k #corner #line [307586.844, 547781.803, 0.0]
                addKnot sh k #corner #line [307577.496, 547757.115, 0.0]
                addKnot sh k #corner #line [308593.165, 547314.317, 0.0]
                addKnot sh k #corner #line [308603.679, 547337.609, 0.0]
                addKnot sh k #corner #line [308663.934, 547312.227, 0.0]
                addKnot sh k #corner #line [308654.587, 547287.539, 0.0]
                addKnot sh k #corner #line [309613.561, 546869.458, 0.0]
                addKnot sh k #corner #line [309678.170, 546894.707, 0.0]
                addKnot sh k #corner #line [309702.651, 546833.625, 0.0]
                addKnot sh k #corner #line [309638.311, 546807.195, 0.0]
                addKnot sh k #corner #line [309153.968, 545681.490, 0.0]
                addKnot sh k #corner #line [309110.210, 545574.912, 0.0]
                addKnot sh k #corner #line [309132.166, 545566.396, 0.0]
                addKnot sh k #corner #line [309110.442, 545504.826, 0.0]
                addKnot sh k #corner #line [309084.732, 545512.856, 0.0]
                addKnot sh k #corner #line [308661.080, 544480.980, 0.0]
                addKnot sh k #corner #line [308559.273, 544220.698, 0.0]
                addKnot sh k #corner #line [308580.795, 544212.336, 0.0]
                addKnot sh k #corner #line [308559.071, 544150.766, 0.0]
                addKnot sh k #corner #line [308534.854, 544158.268, 0.0]
                addKnot sh k #corner #line [308188.350, 543272.390, 0.0]
                addKnot sh k #corner #line [308033.632, 542856.447, 0.0]
                addKnot sh k #corner #line [308055.065, 542848.116, 0.0]
                addKnot sh k #corner #line [308033.340, 542786.546, 0.0]
                addKnot sh k #corner #line [308010.271, 542793.642, 0.0]
                addKnot sh k #corner #line [307735.912, 542056.058, 0.0]
                addKnot sh k #corner #line [307533.475, 541482.642, 0.0]
                addKnot sh k #corner #line [307555.106, 541473.933, 0.0]
                addKnot sh k #corner #line [307533.300, 541412.391, 0.0]
                addKnot sh k #corner #line [307511.171, 541419.463, 0.0]
                addKnot sh k #corner #line [307303.891, 540832.326, 0.0]
                addKnot sh k #corner #line [307058.859, 540099.408, 0.0]
                addKnot sh k #corner #line [307080.785, 540091.370, 0.0]
                addKnot sh k #corner #line [307060.224, 540029.400, 0.0]
                addKnot sh k #corner #line [307037.615, 540035.865, 0.0]
                addKnot sh k #corner #line [306892.408, 539601.535, 0.0]
                addKnot sh k #corner #line [306609.776, 538706.622, 0.0]
                addKnot sh k #corner #line [306631.206, 538700.277, 0.0]
                addKnot sh k #corner #line [306614.712, 538637.105, 0.0]
                addKnot sh k #corner #line [306589.573, 538642.653, 0.0]
                addKnot sh k #corner #line [306501.579, 538364.032, 0.0]
                addKnot sh k #corner #line [306187.096, 537306.988, 0.0]
                addKnot sh k #corner #line [306209.810, 537300.403, 0.0]
                addKnot sh k #corner #line [306193.324, 537237.133, 0.0]
                addKnot sh k #corner #line [306167.980, 537242.734, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [304951.514, 491896.515, 0.0]
                addKnot sh k #corner #line [304976.217, 491824.391, 0.0]
                addKnot sh k #corner #line [304951.798, 491815.966, 0.0]
                addKnot sh k #corner #line [305371.684, 490519.858, 0.0]
                addKnot sh k #corner #line [305416.563, 490387.263, 0.0]
                addKnot sh k #corner #line [305441.065, 490394.430, 0.0]
                addKnot sh k #corner #line [305461.793, 490332.420, 0.0]
                addKnot sh k #corner #line [305438.044, 490323.800, 0.0]
                addKnot sh k #corner #line [305595.264, 489859.302, 0.0]
                addKnot sh k #corner #line [305930.309, 488905.726, 0.0]
                addKnot sh k #corner #line [305955.210, 488913.027, 0.0]
                addKnot sh k #corner #line [305975.939, 488851.017, 0.0]
                addKnot sh k #corner #line [305952.906, 488842.637, 0.0]
                addKnot sh k #corner #line [306059.796, 488544.213, 0.0]
                addKnot sh k #corner #line [306472.868, 487434.517, 0.0]
                addKnot sh k #corner #line [306498.547, 487442.079, 0.0]
                addKnot sh k #corner #line [306519.276, 487380.069, 0.0]
                addKnot sh k #corner #line [306496.583, 487371.803, 0.0]
                addKnot sh k #corner #line [306799.754, 486587.396, 0.0]
                addKnot sh k #corner #line [307044.028, 485974.213, 0.0]
                addKnot sh k #corner #line [307070.446, 485982.692, 0.0]
                addKnot sh k #corner #line [307081.908, 485949.249, 0.0]
                addKnot sh k #corner #line [307126.505, 485967.128, 0.0]
                addKnot sh k #corner #line [306866.801, 486619.103, 0.0]
                addKnot sh k #corner #line [306612.918, 487273.249, 0.0]
                addKnot sh k #corner #line [306364.835, 487929.616, 0.0]
                addKnot sh k #corner #line [306122.571, 488588.153, 0.0]
                addKnot sh k #corner #line [305886.146, 489248.809, 0.0]
                addKnot sh k #corner #line [305655.577, 489911.532, 0.0]
                addKnot sh k #corner #line [305430.883, 490576.269, 0.0]
                addKnot sh k #corner #line [305212.082, 491242.969, 0.0]
                addKnot sh k #corner #line [304999.157, 491911.685, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303094.723, 515932.178, 0.0]
                addKnot sh k #corner #line [303094.584, 515379.929, 0.0]
                addKnot sh k #corner #line [303120.453, 515379.882, 0.0]
                addKnot sh k #corner #line [303121.970, 515314.517, 0.0]
                addKnot sh k #corner #line [303094.834, 515312.918, 0.0]
                addKnot sh k #corner #line [303102.751, 514472.811, 0.0]
                addKnot sh k #corner #line [303112.973, 513922.152, 0.0]
                addKnot sh k #corner #line [303138.693, 513922.353, 0.0]
                addKnot sh k #corner #line [303139.639, 513889.732, 0.0]
                addKnot sh k #corner #line [303187.632, 513890.770, 0.0]
                addKnot sh k #corner #line [303169.935, 516157.404, 0.0]
                addKnot sh k #corner #line [303218.535, 518423.220, 0.0]
                addKnot sh k #corner #line [303333.388, 520686.645, 0.0]
                addKnot sh k #corner #line [303514.396, 522945.742, 0.0]
                addKnot sh k #corner #line [303761.403, 525198.579, 0.0]
                addKnot sh k #corner #line [304074.199, 527443.226, 0.0]
                addKnot sh k #corner #line [304452.516, 529677.765, 0.0]
                addKnot sh k #corner #line [304896.029, 531900.281, 0.0]
                addKnot sh k #corner #line [305404.442, 534109.231, 0.0]
                addKnot sh k #corner #line [305357.801, 534120.553, 0.0]
                addKnot sh k #corner #line [305349.169, 534088.480, 0.0]
                addKnot sh k #corner #line [305324.717, 534094.503, 0.0]
                addKnot sh k #corner #line [305054.320, 532954.763, 0.0]
                addKnot sh k #corner #line [305004.227, 532733.587, 0.0]
                addKnot sh k #corner #line [305028.281, 532728.483, 0.0]
                addKnot sh k #corner #line [305016.396, 532664.189, 0.0]
                addKnot sh k #corner #line [304989.416, 532668.192, 0.0]
                addKnot sh k #corner #line [304965.627, 532563.157, 0.0]
                addKnot sh k #corner #line [304696.047, 531309.092, 0.0]
                addKnot sh k #corner #line [304720.705, 531303.876, 0.0]
                addKnot sh k #corner #line [304708.819, 531239.583, 0.0]
                addKnot sh k #corner #line [304682.602, 531243.444, 0.0]
                addKnot sh k #corner #line [304681.054, 531237.096, 0.0]
                addKnot sh k #corner #line [304552.650, 530598.592, 0.0]
                addKnot sh k #corner #line [304557.468, 530597.631, 0.0]
                addKnot sh k #corner #line [304418.460, 529878.368, 0.0]
                addKnot sh k #corner #line [304439.988, 529873.640, 0.0]
                addKnot sh k #corner #line [304428.087, 529809.444, 0.0]
                addKnot sh k #corner #line [304405.746, 529812.584, 0.0]
                addKnot sh k #corner #line [304335.500, 529449.114, 0.0]
                addKnot sh k #corner #line [304165.195, 528441.426, 0.0]
                addKnot sh k #corner #line [304185.026, 528437.769, 0.0]
                addKnot sh k #corner #line [304175.494, 528373.177, 0.0]
                addKnot sh k #corner #line [304154.028, 528375.349, 0.0]
                addKnot sh k #corner #line [304031.984, 527653.220, 0.0]
                addKnot sh k #corner #line [303937.578, 527001.870, 0.0]
                addKnot sh k #corner #line [303958.269, 526997.791, 0.0]
                addKnot sh k #corner #line [303948.652, 526933.214, 0.0]
                addKnot sh k #corner #line [303927.967, 526935.562, 0.0]
                addKnot sh k #corner #line [303770.727, 525850.693, 0.0]
                addKnot sh k #corner #line [303735.226, 525557.380, 0.0]
                addKnot sh k #corner #line [303757.010, 525554.685, 0.0]
                addKnot sh k #corner #line [303751.136, 525489.659, 0.0]
                addKnot sh k #corner #line [303727.172, 525490.836, 0.0]
                addKnot sh k #corner #line [303560.094, 524110.432, 0.0]
                addKnot sh k #corner #line [303584.526, 524107.588, 0.0]
                addKnot sh k #corner #line [303578.676, 524042.467, 0.0]
                addKnot sh k #corner #line [303551.875, 524042.528, 0.0]
                addKnot sh k #corner #line [303417.403, 522660.023, 0.0]
                addKnot sh k #corner #line [303439.334, 522657.314, 0.0]
                addKnot sh k #corner #line [303433.460, 522592.288, 0.0]
                addKnot sh k #corner #line [303410.916, 522593.336, 0.0]
                addKnot sh k #corner #line [303375.548, 522229.722, 0.0]
                addKnot sh k #corner #line [303300.212, 521206.237, 0.0]
                addKnot sh k #corner #line [303319.680, 521204.873, 0.0]
                addKnot sh k #corner #line [303317.532, 521139.617, 0.0]
                addKnot sh k #corner #line [303295.290, 521139.364, 0.0]
                addKnot sh k #corner #line [303241.844, 520413.275, 0.0]
                addKnot sh k #corner #line [303208.743, 519751.652, 0.0]
                addKnot sh k #corner #line [303229.098, 519750.259, 0.0]
                addKnot sh k #corner #line [303226.950, 519685.003, 0.0]
                addKnot sh k #corner #line [303205.395, 519684.727, 0.0]
                addKnot sh k #corner #line [303150.835, 518594.188, 0.0]
                addKnot sh k #corner #line [303142.923, 518295.679, 0.0]
                addKnot sh k #corner #line [303165.919, 518293.906, 0.0]
                addKnot sh k #corner #line [303163.686, 518228.655, 0.0]
                addKnot sh k #corner #line [303141.147, 518228.701, 0.0]
                addKnot sh k #corner #line [303104.267, 516837.365, 0.0]
                addKnot sh k #corner #line [303128.868, 516837.290, 0.0]
                addKnot sh k #corner #line [303130.386, 516771.925, 0.0]
                addKnot sh k #corner #line [303102.563, 516770.311, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [301791.484, 506646.119, 0.0]
                addKnot sh k #corner #line [301766.748, 506642.495, 0.0]
                addKnot sh k #corner #line [301772.818, 506601.065, 0.0]
                addKnot sh k #corner #line [301801.755, 506602.919, 0.0]
                addKnot sh k #corner #line [301807.902, 506537.727, 0.0]
                addKnot sh k #corner #line [301782.542, 506534.688, 0.0]
                addKnot sh k #corner #line [301966.792, 505293.578, 0.0]
                addKnot sh k #corner #line [301987.764, 505297.855, 0.0]
                addKnot sh k #corner #line [302002.983, 505234.262, 0.0]
                addKnot sh k #corner #line [301977.076, 505227.151, 0.0]
                addKnot sh k #corner #line [302085.238, 504528.508, 0.0]
                addKnot sh k #corner #line [302181.228, 503940.159, 0.0]
                addKnot sh k #corner #line [302202.326, 503944.466, 0.0]
                addKnot sh k #corner #line [302217.545, 503880.873, 0.0]
                addKnot sh k #corner #line [302192.045, 503873.859, 0.0]
                addKnot sh k #corner #line [302409.082, 502588.888, 0.0]
                addKnot sh k #corner #line [302430.984, 502593.387, 0.0]
                addKnot sh k #corner #line [302446.203, 502529.794, 0.0]
                addKnot sh k #corner #line [302420.432, 502522.715, 0.0]
                addKnot sh k #corner #line [302627.327, 501367.785, 0.0]
                addKnot sh k #corner #line [302651.359, 501240.158, 0.0]
                addKnot sh k #corner #line [302673.711, 501244.764, 0.0]
                addKnot sh k #corner #line [302688.913, 501181.267, 0.0]
                addKnot sh k #corner #line [302663.771, 501174.238, 0.0]
                addKnot sh k #corner #line [302825.132, 500317.263, 0.0]
                addKnot sh k #corner #line [302908.359, 499894.193, 0.0]
                addKnot sh k #corner #line [302930.483, 499898.745, 0.0]
                addKnot sh k #corner #line [302945.685, 499835.248, 0.0]
                addKnot sh k #corner #line [302921.302, 499828.400, 0.0]
                addKnot sh k #corner #line [303178.741, 498550.609, 0.0]
                addKnot sh k #corner #line [303201.314, 498555.268, 0.0]
                addKnot sh k #corner #line [303216.515, 498491.771, 0.0]
                addKnot sh k #corner #line [303192.214, 498484.943, 0.0]
                addKnot sh k #corner #line [303246.325, 498221.218, 0.0]
                addKnot sh k #corner #line [303462.550, 497209.228, 0.0]
                addKnot sh k #corner #line [303486.978, 497214.601, 0.0]
                addKnot sh k #corner #line [303495.085, 497181.363, 0.0]
                addKnot sh k #corner #line [303541.902, 497191.961, 0.0]
                addKnot sh k #corner #line [303319.225, 498234.120, 0.0]
                addKnot sh k #corner #line [303105.023, 499277.950, 0.0]
                addKnot sh k #corner #line [302899.292, 500323.483, 0.0]
                addKnot sh k #corner #line [302702.043, 501370.649, 0.0]
                addKnot sh k #corner #line [302513.290, 502419.380, 0.0]
                addKnot sh k #corner #line [302333.046, 503469.607, 0.0]
                addKnot sh k #corner #line [302161.322, 504521.261, 0.0]
                addKnot sh k #corner #line [301998.129, 505574.272, 0.0]
                addKnot sh k #corner #line [301847.214, 506603.102, 0.0]
                addKnot sh k #corner #line [303646.925, 506806.384, 0.0]
                addKnot sh k #corner #line [303644.119, 506831.226, 0.0]
                addKnot sh k #corner #line [303668.960, 506834.041, 0.0]
                addKnot sh k #corner #line [303536.025, 508087.865, 0.0]
                addKnot sh k #corner #line [303488.234, 508083.767, 0.0]
                addKnot sh k #corner #line [303493.284, 508030.714, 0.0]
                addKnot sh k #corner #line [303467.606, 508027.681, 0.0]
                addKnot sh k #corner #line [303584.527, 506921.939, 0.0]
                addKnot sh k #corner #line [303629.127, 506884.040, 0.0]
                addKnot sh k #corner #line [303586.914, 506833.431, 0.0]
                addKnot sh k #corner #line [303543.213, 506869.140, 0.0]
                addKnot sh k #corner #line [301916.456, 506685.394, 0.0]
                addKnot sh k #corner #line [301918.148, 506657.124, 0.0]
                addKnot sh k #corner #line [301853.054, 506650.990, 0.0]
                addKnot sh k #corner #line [301849.869, 506677.872, 0.0]
                addKnot sh k #corner #line [301788.678, 506670.961, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [303200.914, 512090.798, 0.0]
                addKnot sh k #corner #line [303201.908, 512059.562, 0.0]
                addKnot sh k #corner #line [303176.427, 512058.220, 0.0]
                addKnot sh k #corner #line [303208.968, 511410.323, 0.0]
                addKnot sh k #corner #line [303249.005, 510730.458, 0.0]
                addKnot sh k #corner #line [303275.608, 510730.682, 0.0]
                addKnot sh k #corner #line [303278.541, 510665.365, 0.0]
                addKnot sh k #corner #line [303253.335, 510663.586, 0.0]
                addKnot sh k #corner #line [303340.383, 509453.921, 0.0]
                addKnot sh k #corner #line [303350.190, 509332.498, 0.0]
                addKnot sh k #corner #line [303377.261, 509333.215, 0.0]
                addKnot sh k #corner #line [303379.611, 509284.761, 0.0]
                addKnot sh k #corner #line [303428.010, 509288.672, 0.0]
                addKnot sh k #corner #line [303379.026, 509916.631, 0.0]
                addKnot sh k #corner #line [303315.935, 510845.725, 0.0]
                addKnot sh k #corner #line [303248.878, 512092.806, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [277172.480, 559340.092, 0.0]
                addKnot sh k #corner #line [277218.524, 559320.599, 0.0]
                addKnot sh k #corner #line [277243.372, 559386.653, 0.0]
                addKnot sh k #corner #line [277268.636, 559377.434, 0.0]
                addKnot sh k #corner #line [277828.332, 560677.035, 0.0]
                addKnot sh k #corner #line [277802.842, 560740.617, 0.0]
                addKnot sh k #corner #line [277864.289, 560765.627, 0.0]
                addKnot sh k #corner #line [277891.659, 560699.164, 0.0]
                addKnot sh k #corner #line [278986.121, 560222.015, 0.0]
                addKnot sh k #corner #line [278996.638, 560245.316, 0.0]
                addKnot sh k #corner #line [279056.893, 560219.934, 0.0]
                addKnot sh k #corner #line [279047.542, 560195.237, 0.0]
                addKnot sh k #corner #line [280200.643, 559692.523, 0.0]
                addKnot sh k #corner #line [280211.160, 559715.824, 0.0]
                addKnot sh k #corner #line [280271.415, 559690.443, 0.0]
                addKnot sh k #corner #line [280262.064, 559665.746, 0.0]
                addKnot sh k #corner #line [281415.165, 559163.031, 0.0]
                addKnot sh k #corner #line [281425.682, 559186.333, 0.0]
                addKnot sh k #corner #line [281485.937, 559160.951, 0.0]
                addKnot sh k #corner #line [281476.586, 559136.254, 0.0]
                addKnot sh k #corner #line [282629.686, 558633.540, 0.0]
                addKnot sh k #corner #line [282640.203, 558656.841, 0.0]
                addKnot sh k #corner #line [282700.458, 558631.460, 0.0]
                addKnot sh k #corner #line [282691.107, 558606.763, 0.0]
                addKnot sh k #corner #line [283844.208, 558104.049, 0.0]
                addKnot sh k #corner #line [283854.725, 558127.350, 0.0]
                addKnot sh k #corner #line [283914.980, 558101.968, 0.0]
                addKnot sh k #corner #line [283905.629, 558077.271, 0.0]
                addKnot sh k #corner #line [285058.729, 557574.557, 0.0]
                addKnot sh k #corner #line [285069.246, 557597.859, 0.0]
                addKnot sh k #corner #line [285129.501, 557572.477, 0.0]
                addKnot sh k #corner #line [285120.150, 557547.780, 0.0]
                addKnot sh k #corner #line [286364.901, 557005.109, 0.0]
                addKnot sh k #corner #line [286375.418, 557028.411, 0.0]
                addKnot sh k #corner #line [286435.673, 557003.029, 0.0]
                addKnot sh k #corner #line [286426.322, 556978.332, 0.0]
                addKnot sh k #corner #line [287671.072, 556435.662, 0.0]
                addKnot sh k #corner #line [287681.589, 556458.963, 0.0]
                addKnot sh k #corner #line [287741.844, 556433.581, 0.0]
                addKnot sh k #corner #line [287732.493, 556408.884, 0.0]
                addKnot sh k #corner #line [288977.244, 555866.214, 0.0]
                addKnot sh k #corner #line [288987.761, 555889.515, 0.0]
                addKnot sh k #corner #line [289048.016, 555864.133, 0.0]
                addKnot sh k #corner #line [289038.665, 555839.436, 0.0]
                addKnot sh k #corner #line [290283.415, 555296.766, 0.0]
                addKnot sh k #corner #line [290293.932, 555320.067, 0.0]
                addKnot sh k #corner #line [290354.187, 555294.685, 0.0]
                addKnot sh k #corner #line [290344.836, 555269.988, 0.0]
                addKnot sh k #corner #line [291589.587, 554727.318, 0.0]
                addKnot sh k #corner #line [291600.104, 554750.619, 0.0]
                addKnot sh k #corner #line [291660.359, 554725.238, 0.0]
                addKnot sh k #corner #line [291651.008, 554700.540, 0.0]
                addKnot sh k #corner #line [292895.028, 554158.188, 0.0]
                addKnot sh k #corner #line [292905.403, 554181.152, 0.0]
                addKnot sh k #corner #line [292965.658, 554155.770, 0.0]
                addKnot sh k #corner #line [292956.449, 554131.411, 0.0]
                addKnot sh k #corner #line [294132.532, 553618.677, 0.0]
                addKnot sh k #corner #line [294142.907, 553641.641, 0.0]
                addKnot sh k #corner #line [294203.161, 553616.259, 0.0]
                addKnot sh k #corner #line [294193.953, 553591.900, 0.0]
                addKnot sh k #corner #line [295370.045, 553079.162, 0.0]
                addKnot sh k #corner #line [295380.452, 553102.203, 0.0]
                addKnot sh k #corner #line [295440.707, 553076.822, 0.0]
                addKnot sh k #corner #line [295431.466, 553052.385, 0.0]
                addKnot sh k #corner #line [296607.556, 552539.648, 0.0]
                addKnot sh k #corner #line [296617.641, 552562.571, 0.0]
                addKnot sh k #corner #line [296648.306, 552549.858, 0.0]
                addKnot sh k #corner #line [296667.603, 552594.197, 0.0]
                addKnot sh k #corner #line [277831.376, 560806.172, 0.0]
                addKnot sh k #corner #line [277821.386, 560783.255, 0.0]
                addKnot sh k #corner #line [277798.488, 560793.290, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268318.837, 515982.631, 0.0]
                addKnot sh k #corner #line [268319.981, 515010.353, 0.0]
                addKnot sh k #corner #line [268329.626, 514032.130, 0.0]
                addKnot sh k #corner #line [268344.451, 513204.037, 0.0]
                addKnot sh k #corner #line [268365.381, 512376.076, 0.0]
                addKnot sh k #corner #line [268392.416, 511548.292, 0.0]
                addKnot sh k #corner #line [268425.554, 510720.729, 0.0]
                addKnot sh k #corner #line [268464.793, 509893.434, 0.0]
                addKnot sh k #corner #line [268510.131, 509066.450, 0.0]
                addKnot sh k #corner #line [268561.565, 508239.822, 0.0]
                addKnot sh k #corner #line [268619.092, 507413.616, 0.0]
                addKnot sh k #corner #line [268695.048, 506436.328, 0.0]
                addKnot sh k #corner #line [268779.528, 505459.759, 0.0]
                addKnot sh k #corner #line [268922.219, 503996.380, 0.0]
                addKnot sh k #corner #line [269027.984, 503021.876, 0.0]
                addKnot sh k #corner #line [269190.485, 501657.989, 0.0]
                addKnot sh k #corner #line [269279.038, 500969.006, 0.0]
                addKnot sh k #corner #line [269465.478, 499616.123, 0.0]
                addKnot sh k #corner #line [269669.593, 498257.830, 0.0]
                addKnot sh k #corner #line [269890.290, 496902.210, 0.0]
                addKnot sh k #corner #line [269914.953, 496906.302, 0.0]
                addKnot sh k #corner #line [269919.033, 496881.637, 0.0]
                addKnot sh k #corner #line [277195.487, 498085.353, 0.0]
                addKnot sh k #corner #line [277613.944, 495773.535, 0.0]
                addKnot sh k #corner #line [278089.594, 493447.375, 0.0]
                addKnot sh k #corner #line [278617.756, 491132.572, 0.0]
                addKnot sh k #corner #line [279019.191, 489540.221, 0.0]
                addKnot sh k #corner #line [279013.643, 489538.797, 0.0]
                addKnot sh k #corner #line [279031.519, 489469.274, 0.0]
                addKnot sh k #corner #line [279036.738, 489470.618, 0.0]
                addKnot sh k #corner #line [279198.160, 488830.313, 0.0]
                addKnot sh k #corner #line [279501.804, 487731.395, 0.0]
                addKnot sh k #corner #line [279495.432, 487729.636, 0.0]
                addKnot sh k #corner #line [279506.051, 487691.176, 0.0]
                addKnot sh k #corner #line [279514.548, 487660.448, 0.0]
                addKnot sh k #corner #line [279520.921, 487662.210, 0.0]
                addKnot sh k #corner #line [279830.509, 486541.777, 0.0]
                addKnot sh k #corner #line [280014.305, 485930.804, 0.0]
                addKnot sh k #corner #line [280009.516, 485929.389, 0.0]
                addKnot sh k #corner #line [280029.867, 485860.552, 0.0]
                addKnot sh k #corner #line [280034.983, 485862.067, 0.0]
                addKnot sh k #corner #line [280514.479, 484268.134, 0.0]
                addKnot sh k #corner #line [281249.719, 482010.550, 0.0]
                addKnot sh k #corner #line [282035.854, 479770.180, 0.0]
                addKnot sh k #corner #line [282863.695, 477571.503, 0.0]
                addKnot sh k #corner #line [275998.905, 474875.084, 0.0]
                addKnot sh k #corner #line [276008.045, 474851.815, 0.0]
                addKnot sh k #corner #line [275984.779, 474842.666, 0.0]
                addKnot sh k #corner #line [276491.344, 473565.934, 0.0]
                addKnot sh k #corner #line [276750.486, 472929.880, 0.0]
                addKnot sh k #corner #line [277013.512, 472295.422, 0.0]
                addKnot sh k #corner #line [277551.179, 471031.390, 0.0]
                addKnot sh k #corner #line [278104.263, 469774.028, 0.0]
                addKnot sh k #corner #line [278386.576, 469147.874, 0.0]
                addKnot sh k #corner #line [278939.021, 467951.200, 0.0]
                addKnot sh k #corner #line [279505.485, 466761.059, 0.0]
                addKnot sh k #corner #line [280085.875, 465577.647, 0.0]
                addKnot sh k #corner #line [280680.113, 464401.128, 0.0]
                addKnot sh k #corner #line [281288.114, 463231.662, 0.0]
                addKnot sh k #corner #line [281909.797, 462069.411, 0.0]
                addKnot sh k #corner #line [282545.076, 460914.535, 0.0]
                addKnot sh k #corner #line [283193.862, 459767.193, 0.0]
                addKnot sh k #corner #line [283855.993, 458627.670, 0.0]
                addKnot sh k #corner #line [283897.502, 458651.789, 0.0]
                addKnot sh k #corner #line [283864.374, 458708.291, 0.0]
                addKnot sh k #corner #line [283886.694, 458722.125, 0.0]
                addKnot sh k #corner #line [283194.428, 459916.529, 0.0]
                addKnot sh k #corner #line [283168.015, 459904.691, 0.0]
                addKnot sh k #corner #line [283139.448, 459963.611, 0.0]
                addKnot sh k #corner #line [283161.386, 459974.963, 0.0]
                addKnot sh k #corner #line [282467.724, 461208.688, 0.0]
                addKnot sh k #corner #line [282441.135, 461196.764, 0.0]
                addKnot sh k #corner #line [282412.568, 461255.684, 0.0]
                addKnot sh k #corner #line [282435.390, 461267.466, 0.0]
                addKnot sh k #corner #line [281974.844, 462104.696, 0.0]
                addKnot sh k #corner #line [281757.928, 462510.225, 0.0]
                addKnot sh k #corner #line [281731.328, 462498.405, 0.0]
                addKnot sh k #corner #line [281702.809, 462557.240, 0.0]
                addKnot sh k #corner #line [281726.303, 462569.349, 0.0]
                addKnot sh k #corner #line [281353.571, 463266.182, 0.0]
                addKnot sh k #corner #line [281065.165, 463820.917, 0.0]
                addKnot sh k #corner #line [281038.812, 463809.217, 0.0]
                addKnot sh k #corner #line [281010.292, 463868.052, 0.0]
                addKnot sh k #corner #line [281034.248, 463880.385, 0.0]
                addKnot sh k #corner #line [280745.969, 464434.877, 0.0]
                addKnot sh k #corner #line [280389.555, 465140.535, 0.0]
                addKnot sh k #corner #line [280363.660, 465129.057, 0.0]
                addKnot sh k #corner #line [280335.141, 465187.891, 0.0]
                addKnot sh k #corner #line [280359.346, 465200.346, 0.0]
                addKnot sh k #corner #line [280152.124, 465610.622, 0.0]
                addKnot sh k #corner #line [279731.217, 466468.847, 0.0]
                addKnot sh k #corner #line [279706.225, 466457.383, 0.0]
                addKnot sh k #corner #line [279677.570, 466516.151, 0.0]
                addKnot sh k #corner #line [279701.715, 466529.001, 0.0]
                addKnot sh k #corner #line [279090.265, 467805.622, 0.0]
                addKnot sh k #corner #line [279066.152, 467794.586, 0.0]
                addKnot sh k #corner #line [279037.497, 467853.355, 0.0]
                addKnot sh k #corner #line [279061.469, 467866.121, 0.0]
                addKnot sh k #corner #line [278466.809, 469150.628, 0.0]
                addKnot sh k #corner #line [278443.787, 469140.122, 0.0]
                addKnot sh k #corner #line [278415.132, 469198.891, 0.0]
                addKnot sh k #corner #line [278439.012, 469211.613, 0.0]
                addKnot sh k #corner #line [277836.945, 470561.385, 0.0]
                addKnot sh k #corner #line [277814.150, 470550.989, 0.0]
                addKnot sh k #corner #line [277785.494, 470609.758, 0.0]
                addKnot sh k #corner #line [277810.133, 470622.848, 0.0]
                addKnot sh k #corner #line [277226.568, 471980.679, 0.0]
                addKnot sh k #corner #line [277203.981, 471970.385, 0.0]
                addKnot sh k #corner #line [277175.287, 472029.244, 0.0]
                addKnot sh k #corner #line [277200.494, 472042.502, 0.0]
                addKnot sh k #corner #line [276636.198, 473406.521, 0.0]
                addKnot sh k #corner #line [276611.304, 473397.511, 0.0]
                addKnot sh k #corner #line [276586.817, 473458.136, 0.0]
                addKnot sh k #corner #line [276610.918, 473468.570, 0.0]
                addKnot sh k #corner #line [276085.113, 474789.724, 0.0]
                addKnot sh k #corner #line [276030.501, 474809.258, 0.0]
                addKnot sh k #corner #line [276052.391, 474871.688, 0.0]
                addKnot sh k #corner #line [276127.322, 474846.022, 0.0]
                addKnot sh k #corner #line [277372.814, 475335.238, 0.0]
                addKnot sh k #corner #line [277363.783, 475359.164, 0.0]
                addKnot sh k #corner #line [277424.350, 475383.794, 0.0]
                addKnot sh k #corner #line [277435.180, 475359.735, 0.0]
                addKnot sh k #corner #line [278750.360, 475876.324, 0.0]
                addKnot sh k #corner #line [278741.329, 475900.250, 0.0]
                addKnot sh k #corner #line [278801.896, 475924.879, 0.0]
                addKnot sh k #corner #line [278812.726, 475900.820, 0.0]
                addKnot sh k #corner #line [280127.907, 476417.410, 0.0]
                addKnot sh k #corner #line [280118.876, 476441.336, 0.0]
                addKnot sh k #corner #line [280179.442, 476465.965, 0.0]
                addKnot sh k #corner #line [280190.272, 476441.906, 0.0]
                addKnot sh k #corner #line [281505.453, 476958.496, 0.0]
                addKnot sh k #corner #line [281496.422, 476982.422, 0.0]
                addKnot sh k #corner #line [281556.989, 477007.051, 0.0]
                addKnot sh k #corner #line [281567.819, 476982.992, 0.0]
                addKnot sh k #corner #line [282852.744, 477487.698, 0.0]
                addKnot sh k #corner #line [282843.844, 477511.299, 0.0]
                addKnot sh k #corner #line [282904.411, 477535.928, 0.0]
                addKnot sh k #corner #line [282915.109, 477512.194, 0.0]
                addKnot sh k #corner #line [282935.962, 477520.385, 0.0]
                addKnot sh k #corner #line [282926.822, 477543.655, 0.0]
                addKnot sh k #corner #line [282950.284, 477552.495, 0.0]
                addKnot sh k #corner #line [282934.807, 477593.575, 0.0]
                addKnot sh k #corner #line [282909.663, 477584.253, 0.0]
                addKnot sh k #corner #line [282885.157, 477644.667, 0.0]
                addKnot sh k #corner #line [282911.177, 477656.292, 0.0]
                addKnot sh k #corner #line [282461.084, 478850.936, 0.0]
                addKnot sh k #corner #line [282430.499, 478840.064, 0.0]
                addKnot sh k #corner #line [282407.457, 478901.347, 0.0]
                addKnot sh k #corner #line [282437.462, 478913.634, 0.0]
                addKnot sh k #corner #line [282111.805, 479777.997, 0.0]
                addKnot sh k #corner #line [281977.219, 480161.353, 0.0]
                addKnot sh k #corner #line [281949.541, 480151.662, 0.0]
                addKnot sh k #corner #line [281926.570, 480212.876, 0.0]
                addKnot sh k #corner #line [281955.021, 480224.582, 0.0]
                addKnot sh k #corner #line [281514.484, 481479.411, 0.0]
                addKnot sh k #corner #line [281486.161, 481469.479, 0.0]
                addKnot sh k #corner #line [281463.190, 481530.693, 0.0]
                addKnot sh k #corner #line [281492.285, 481542.640, 0.0]
                addKnot sh k #corner #line [281324.109, 482021.676, 0.0]
                addKnot sh k #corner #line [281069.382, 482803.538, 0.0]
                addKnot sh k #corner #line [281040.371, 482793.349, 0.0]
                addKnot sh k #corner #line [281017.399, 482854.564, 0.0]
                addKnot sh k #corner #line [281048.609, 482867.301, 0.0]
                addKnot sh k #corner #line [280636.729, 484131.534, 0.0]
                addKnot sh k #corner #line [280612.249, 484123.039, 0.0]
                addKnot sh k #corner #line [280589.248, 484184.347, 0.0]
                addKnot sh k #corner #line [280615.955, 484195.297, 0.0]
                addKnot sh k #corner #line [280104.511, 485887.863, 0.0]
                addKnot sh k #corner #line [280076.891, 485878.194, 0.0]
                addKnot sh k #corner #line [280053.890, 485939.502, 0.0]
                addKnot sh k #corner #line [280085.165, 485952.160, 0.0]
                addKnot sh k #corner #line [279902.355, 486559.731, 0.0]
                addKnot sh k #corner #line [279590.199, 487689.444, 0.0]
                addKnot sh k #corner #line [279562.043, 487679.575, 0.0]
                addKnot sh k #corner #line [279539.042, 487740.883, 0.0]
                addKnot sh k #corner #line [279572.284, 487754.277, 0.0]
                addKnot sh k #corner #line [279269.030, 488851.773, 0.0]
                addKnot sh k #corner #line [279109.079, 489486.375, 0.0]
                addKnot sh k #corner #line [279078.419, 489479.532, 0.0]
                addKnot sh k #corner #line [279062.246, 489542.974, 0.0]
                addKnot sh k #corner #line [279092.703, 489551.343, 0.0]
                addKnot sh k #corner #line [278663.105, 491266.086, 0.0]
                addKnot sh k #corner #line [278636.688, 491259.939, 0.0]
                addKnot sh k #corner #line [278620.349, 491323.246, 0.0]
                addKnot sh k #corner #line [278648.202, 491331.433, 0.0]
                addKnot sh k #corner #line [278353.150, 492625.173, 0.0]
                addKnot sh k #corner #line [278322.444, 492617.832, 0.0]
                addKnot sh k #corner #line [278306.041, 492681.216, 0.0]
                addKnot sh k #corner #line [278338.247, 492690.521, 0.0]
                addKnot sh k #corner #line [278159.111, 493475.993, 0.0]
                addKnot sh k #corner #line [278054.774, 493986.651, 0.0]
                addKnot sh k #corner #line [278026.108, 493979.926, 0.0]
                addKnot sh k #corner #line [278009.768, 494043.233, 0.0]
                addKnot sh k #corner #line [278041.345, 494052.376, 0.0]
                addKnot sh k #corner #line [277775.753, 495352.263, 0.0]
                addKnot sh k #corner #line [277747.921, 495345.752, 0.0]
                addKnot sh k #corner #line [277731.562, 495409.155, 0.0]
                addKnot sh k #corner #line [277762.324, 495417.988, 0.0]
                addKnot sh k #corner #line [277683.089, 495805.792, 0.0]
                addKnot sh k #corner #line [277517.424, 496722.100, 0.0]
                addKnot sh k #corner #line [277487.869, 496715.147, 0.0]
                addKnot sh k #corner #line [277471.511, 496778.550, 0.0]
                addKnot sh k #corner #line [277505.472, 496788.205, 0.0]
                addKnot sh k #corner #line [277276.018, 498057.336, 0.0]
                addKnot sh k #corner #line [277249.264, 498053.804, 0.0]
                addKnot sh k #corner #line [277238.370, 498118.179, 0.0]
                addKnot sh k #corner #line [277264.097, 498123.270, 0.0]
                addKnot sh k #corner #line [277259.976, 498146.066, 0.0]
                addKnot sh k #corner #line [277235.375, 498141.618, 0.0]
                addKnot sh k #corner #line [277231.295, 498166.283, 0.0]
                addKnot sh k #corner #line [277188.737, 498159.243, 0.0]
                addKnot sh k #corner #line [277192.266, 498133.669, 0.0]
                addKnot sh k #corner #line [277127.996, 498122.729, 0.0]
                addKnot sh k #corner #line [277122.635, 498148.308, 0.0]
                addKnot sh k #corner #line [275780.497, 497926.283, 0.0]
                addKnot sh k #corner #line [275784.230, 497900.626, 0.0]
                addKnot sh k #corner #line [275719.785, 497889.598, 0.0]
                addKnot sh k #corner #line [275714.395, 497915.348, 0.0]
                addKnot sh k #corner #line [274320.322, 497684.731, 0.0]
                addKnot sh k #corner #line [274324.055, 497659.074, 0.0]
                addKnot sh k #corner #line [274259.609, 497648.047, 0.0]
                addKnot sh k #corner #line [274254.219, 497673.796, 0.0]
                addKnot sh k #corner #line [272860.147, 497443.180, 0.0]
                addKnot sh k #corner #line [272863.880, 497417.523, 0.0]
                addKnot sh k #corner #line [272799.434, 497406.495, 0.0]
                addKnot sh k #corner #line [272794.044, 497432.245, 0.0]
                addKnot sh k #corner #line [271399.971, 497201.629, 0.0]
                addKnot sh k #corner #line [271403.704, 497175.972, 0.0]
                addKnot sh k #corner #line [271339.259, 497164.944, 0.0]
                addKnot sh k #corner #line [271333.869, 497190.694, 0.0]
                addKnot sh k #corner #line [270001.541, 496970.292, 0.0]
                addKnot sh k #corner #line [269961.307, 496914.091, 0.0]
                addKnot sh k #corner #line [269907.193, 496952.333, 0.0]
                addKnot sh k #corner #line [269947.843, 497010.394, 0.0]
                addKnot sh k #corner #line [269726.958, 498407.025, 0.0]
                addKnot sh k #corner #line [269695.772, 498402.263, 0.0]
                addKnot sh k #corner #line [269684.687, 498466.789, 0.0]
                addKnot sh k #corner #line [269716.491, 498473.208, 0.0]
                addKnot sh k #corner #line [269593.489, 499250.936, 0.0]
                addKnot sh k #corner #line [269499.866, 499935.113, 0.0]
                addKnot sh k #corner #line [269469.640, 499930.603, 0.0]
                addKnot sh k #corner #line [269458.612, 499995.048, 0.0]
                addKnot sh k #corner #line [269490.777, 500001.528, 0.0]
                addKnot sh k #corner #line [269290.435, 501465.590, 0.0]
                addKnot sh k #corner #line [269264.610, 501461.828, 0.0]
                addKnot sh k #corner #line [269253.582, 501526.273, 0.0]
                addKnot sh k #corner #line [269281.347, 501532.006, 0.0]
                addKnot sh k #corner #line [269110.730, 503000.211, 0.0]
                addKnot sh k #corner #line [269080.664, 502995.728, 0.0]
                addKnot sh k #corner #line [269069.624, 503060.272, 0.0]
                addKnot sh k #corner #line [269103.022, 503066.862, 0.0]
                addKnot sh k #corner #line [269007.011, 503897.085, 0.0]
                addKnot sh k #corner #line [268953.821, 504459.620, 0.0]
                addKnot sh k #corner #line [268923.383, 504457.598, 0.0]
                addKnot sh k #corner #line [268916.988, 504522.667, 0.0]
                addKnot sh k #corner #line [268947.514, 504526.324, 0.0]
                addKnot sh k #corner #line [268815.447, 505923.074, 0.0]
                addKnot sh k #corner #line [268787.223, 505920.887, 0.0]
                addKnot sh k #corner #line [268780.676, 505985.940, 0.0]
                addKnot sh k #corner #line [268809.140, 505989.776, 0.0]
                addKnot sh k #corner #line [268786.584, 506228.324, 0.0]
                addKnot sh k #corner #line [268701.247, 507388.681, 0.0]
                addKnot sh k #corner #line [268670.170, 507386.122, 0.0]
                addKnot sh k #corner #line [268663.572, 507451.260, 0.0]
                addKnot sh k #corner #line [268696.331, 507455.523, 0.0]
                addKnot sh k #corner #line [268614.835, 508563.654, 0.0]
                addKnot sh k #corner #line [268598.602, 508872.276, 0.0]
                addKnot sh k #corner #line [268569.795, 508871.542, 0.0]
                addKnot sh k #corner #line [268565.938, 508936.810, 0.0]
                addKnot sh k #corner #line [268595.083, 508939.185, 0.0]
                addKnot sh k #corner #line [268520.313, 510360.693, 0.0]
                addKnot sh k #corner #line [268490.499, 510359.514, 0.0]
                addKnot sh k #corner #line [268486.490, 510424.775, 0.0]
                addKnot sh k #corner #line [268516.793, 510427.603, 0.0]
                addKnot sh k #corner #line [268491.837, 510902.058, 0.0]
                addKnot sh k #corner #line [268461.787, 511850.033, 0.0]
                addKnot sh k #corner #line [268430.865, 511848.788, 0.0]
                addKnot sh k #corner #line [268426.856, 511914.048, 0.0]
                addKnot sh k #corner #line [268459.663, 511917.027, 0.0]
                addKnot sh k #corner #line [268416.593, 513339.646, 0.0]
                addKnot sh k #corner #line [268391.001, 513338.722, 0.0]
                addKnot sh k #corner #line [268386.992, 513403.982, 0.0]
                addKnot sh k #corner #line [268415.867, 513406.724, 0.0]
                addKnot sh k #corner #line [268400.835, 514794.885, 0.0]
                addKnot sh k #corner #line [268369.391, 514795.651, 0.0]
                addKnot sh k #corner #line [268368.978, 514861.032, 0.0]
                addKnot sh k #corner #line [268400.110, 514861.882, 0.0]
                addKnot sh k #corner #line [268398.507, 515009.891, 0.0]
                addKnot sh k #corner #line [268368.051, 515010.280, 0.0]
                addKnot sh k #corner #line [268367.486, 515075.662, 0.0]
                addKnot sh k #corner #line [268397.781, 515076.888, 0.0]
                addKnot sh k #corner #line [268392.290, 515584.019, 0.0]
                addKnot sh k #corner #line [268400.648, 516417.056, 0.0]
                addKnot sh k #corner #line [268369.583, 516417.441, 0.0]
                addKnot sh k #corner #line [268369.018, 516482.823, 0.0]
                addKnot sh k #corner #line [268401.320, 516484.064, 0.0]
                addKnot sh k #corner #line [268415.079, 517855.326, 0.0]
                addKnot sh k #corner #line [268389.302, 517855.750, 0.0]
                addKnot sh k #corner #line [268388.737, 517921.131, 0.0]
                addKnot sh k #corner #line [268415.751, 517922.332, 0.0]
                addKnot sh k #corner #line [268415.786, 517925.798, 0.0]
                addKnot sh k #corner #line [268341.797, 517927.019, 0.0]
                addKnot sh k #corner #line [268326.109, 516954.893, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268407.021, 520092.707, 0.0]
                addKnot sh k #corner #line [268377.968, 519289.992, 0.0]
                addKnot sh k #corner #line [268451.915, 519287.287, 0.0]
                addKnot sh k #corner #line [268452.227, 519293.256, 0.0]
                addKnot sh k #corner #line [268427.408, 519293.781, 0.0]
                addKnot sh k #corner #line [268426.882, 519359.167, 0.0]
                addKnot sh k #corner #line [268455.734, 519360.284, 0.0]
                addKnot sh k #corner #line [268527.430, 520730.727, 0.0]
                addKnot sh k #corner #line [268484.092, 520730.848, 0.0]
                addKnot sh k #corner #line [268483.437, 520796.499, 0.0]
                addKnot sh k #corner #line [268530.937, 520797.756, 0.0]
                addKnot sh k #corner #line [268602.582, 522167.218, 0.0]
                addKnot sh k #corner #line [268559.053, 522167.337, 0.0]
                addKnot sh k #corner #line [268558.398, 522232.988, 0.0]
                addKnot sh k #corner #line [268606.089, 522234.246, 0.0]
                addKnot sh k #corner #line [268677.671, 523602.493, 0.0]
                addKnot sh k #corner #line [268652.313, 523602.920, 0.0]
                addKnot sh k #corner #line [268651.753, 523668.399, 0.0]
                addKnot sh k #corner #line [268681.178, 523669.520, 0.0]
                addKnot sh k #corner #line [268805.703, 525036.712, 0.0]
                addKnot sh k #corner #line [268764.140, 525036.846, 0.0]
                addKnot sh k #corner #line [268763.485, 525102.497, 0.0]
                addKnot sh k #corner #line [268811.862, 525103.760, 0.0]
                addKnot sh k #corner #line [268933.558, 526428.611, 0.0]
                addKnot sh k #corner #line [268887.548, 526433.547, 0.0]
                addKnot sh k #corner #line [268893.650, 526497.830, 0.0]
                addKnot sh k #corner #line [268845.855, 526502.479, 0.0]
                addKnot sh k #corner #line [268701.839, 524903.297, 0.0]
                addKnot sh k #corner #line [268580.632, 523301.228, 0.0]
                addKnot sh k #corner #line [268482.353, 521697.588, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [268980.047, 527803.523, 0.0]
                addKnot sh k #corner #line [268870.676, 526743.207, 0.0]
                addKnot sh k #corner #line [268951.609, 526735.334, 0.0]
                addKnot sh k #corner #line [269030.309, 527481.897, 0.0]
                addKnot sh k #corner #line [269070.992, 527924.799, 0.0]
                addKnot sh k #corner #line [269042.510, 527928.199, 0.0]
                addKnot sh k #corner #line [269048.784, 527993.279, 0.0]
                addKnot sh k #corner #line [269077.121, 527991.519, 0.0]
                addKnot sh k #corner #line [269086.383, 528092.357, 0.0]
                addKnot sh k #corner #line [269164.377, 528684.645, 0.0]
                addKnot sh k #corner #line [269213.173, 529105.620, 0.0]
                addKnot sh k #corner #line [269131.028, 529115.842, 0.0]
                close sh k
                addNewSpline sh
                k = numSplines sh
                addKnot sh k #corner #line [269293.578, 530398.508, 0.0]
                addKnot sh k #corner #line [269161.453, 529355.923, 0.0]
                addKnot sh k #corner #line [269207.880, 529350.145, 0.0]
                addKnot sh k #corner #line [269216.048, 529414.799, 0.0]
                addKnot sh k #corner #line [269259.871, 529409.826, 0.0]
                addKnot sh k #corner #line [269441.109, 530786.147, 0.0]
                addKnot sh k #corner #line [269396.234, 530790.972, 0.0]
                addKnot sh k #corner #line [269402.432, 530856.234, 0.0]
                addKnot sh k #corner #line [269449.861, 530852.611, 0.0]
                addKnot sh k #corner #line [269633.548, 532247.534, 0.0]
                addKnot sh k #corner #line [269603.867, 532252.611, 0.0]
                addKnot sh k #corner #line [269613.491, 532317.281, 0.0]
                addKnot sh k #corner #line [269642.297, 532313.971, 0.0]
                addKnot sh k #corner #line [269662.728, 532469.131, 0.0]
                addKnot sh k #corner #line [269877.137, 533716.243, 0.0]
                addKnot sh k #corner #line [269837.902, 533720.602, 0.0]
                addKnot sh k #corner #line [269844.158, 533785.873, 0.0]
                addKnot sh k #corner #line [269888.520, 533782.451, 0.0]
                addKnot sh k #corner #line [270127.028, 535169.737, 0.0]
                addKnot sh k #corner #line [270081.533, 535178.247, 0.0]
                addKnot sh k #corner #line [270092.801, 535242.826, 0.0]
                addKnot sh k #corner #line [270138.380, 535235.769, 0.0]
                addKnot sh k #corner #line [270378.786, 536634.094, 0.0]
                addKnot sh k #corner #line [270349.932, 536640.624, 0.0]
                addKnot sh k #corner #line [270362.274, 536704.830, 0.0]
                addKnot sh k #corner #line [270390.140, 536700.136, 0.0]
                addKnot sh k #corner #line [270410.723, 536819.857, 0.0]
                addKnot sh k #corner #line [270678.964, 538080.897, 0.0]
                addKnot sh k #corner #line [270636.140, 538090.120, 0.0]
                addKnot sh k #corner #line [270649.125, 538154.376, 0.0]
                addKnot sh k #corner #line [270692.904, 538146.432, 0.0]
                addKnot sh k #corner #line [270984.937, 539519.323, 0.0]
                addKnot sh k #corner #line [270940.162, 539528.945, 0.0]
                addKnot sh k #corner #line [270953.147, 539593.202, 0.0]
                addKnot sh k #corner #line [270998.877, 539584.859, 0.0]
                addKnot sh k #corner #line [271290.858, 540957.508, 0.0]
                addKnot sh k #corner #line [271262.944, 540963.853, 0.0]
                addKnot sh k #corner #line [271275.984, 541027.923, 0.0]
                addKnot sh k #corner #line [271304.799, 541023.043, 0.0]
                addKnot sh k #corner #line [271329.211, 541137.808, 0.0]
                addKnot sh k #corner #line [271646.251, 542385.054, 0.0]
                addKnot sh k #corner #line [271604.597, 542394.037, 0.0]
                addKnot sh k #corner #line [271617.582, 542458.294, 0.0]
                addKnot sh k #corner #line [271662.775, 542450.061, 0.0]
                addKnot sh k #corner #line [272008.566, 543810.415, 0.0]
                addKnot sh k #corner #line [271964.896, 543819.811, 0.0]
                addKnot sh k #corner #line [271977.906, 543884.163, 0.0]
                addKnot sh k #corner #line [272025.090, 543875.422, 0.0]
                addKnot sh k #corner #line [272370.634, 545234.804, 0.0]
                addKnot sh k #corner #line [272343.778, 545240.933, 0.0]
                addKnot sh k #corner #line [272356.844, 545305.098, 0.0]
                addKnot sh k #corner #line [272387.158, 545299.811, 0.0]
                addKnot sh k #corner #line [272416.770, 545416.305, 0.0]
                addKnot sh k #corner #line [272780.045, 546641.479, 0.0]
                addKnot sh k #corner #line [272738.166, 546654.008, 0.0]
                addKnot sh k #corner #line [272756.155, 546717.048, 0.0]
                addKnot sh k #corner #line [272799.092, 546705.717, 0.0]
                addKnot sh k #corner #line [273197.808, 548050.421, 0.0]
                addKnot sh k #corner #line [273153.873, 548063.542, 0.0]
                addKnot sh k #corner #line [273171.861, 548126.582, 0.0]
                addKnot sh k #corner #line [273216.855, 548114.658, 0.0]
                addKnot sh k #corner #line [273615.501, 549459.126, 0.0]
                addKnot sh k #corner #line [273587.947, 549467.707, 0.0]
                addKnot sh k #corner #line [273605.977, 549530.555, 0.0]
                addKnot sh k #corner #line [273634.548, 549523.363, 0.0]
                addKnot sh k #corner #line [273671.720, 549648.730, 0.0]
                addKnot sh k #corner #line [274081.130, 550853.501, 0.0]
                addKnot sh k #corner #line [274040.439, 550865.688, 0.0]
                addKnot sh k #corner #line [274058.428, 550928.728, 0.0]
                addKnot sh k #corner #line [274102.711, 550917.009, 0.0]
                addKnot sh k #corner #line [274553.998, 552245.011, 0.0]
                addKnot sh k #corner #line [274511.147, 552257.820, 0.0]
                addKnot sh k #corner #line [274529.136, 552320.860, 0.0]
                addKnot sh k #corner #line [274575.580, 552308.518, 0.0]
                addKnot sh k #corner #line [275026.544, 553635.572, 0.0]
                addKnot sh k #corner #line [274999.991, 553643.865, 0.0]
                addKnot sh k #corner #line [275018.053, 553706.806, 0.0]
                addKnot sh k #corner #line [275048.126, 553699.079, 0.0]
                addKnot sh k #corner #line [275092.118, 553828.537, 0.0]
                addKnot sh k #corner #line [275546.609, 555011.139, 0.0]
                addKnot sh k #corner #line [275507.010, 555023.011, 0.0]
                addKnot sh k #corner #line [275525.031, 555086.144, 0.0]
                addKnot sh k #corner #line [275570.734, 555073.914, 0.0]
                addKnot sh k #corner #line [276097.978, 556445.826, 0.0]
                addKnot sh k #corner #line [276055.369, 556463.566, 0.0]
                addKnot sh k #corner #line [276079.406, 556524.557, 0.0]
                addKnot sh k #corner #line [276122.014, 556508.369, 0.0]
                addKnot sh k #corner #line [276652.215, 557887.974, 0.0]
                addKnot sh k #corner #line [276627.514, 557898.298, 0.0]
                addKnot sh k #corner #line [276651.354, 557959.398, 0.0]
                addKnot sh k #corner #line [276607.267, 557977.265, 0.0]
                addKnot sh k #corner #line [276219.193, 557011.105, 0.0]
                addKnot sh k #corner #line [275965.450, 556364.993, 0.0]
                addKnot sh k #corner #line [275469.951, 555068.087, 0.0]
                addKnot sh k #corner #line [275074.001, 553995.644, 0.0]
                addKnot sh k #corner #line [274688.972, 552919.184, 0.0]
                addKnot sh k #corner #line [274314.920, 551838.861, 0.0]
                addKnot sh k #corner #line [273951.882, 550754.787, 0.0]
                addKnot sh k #corner #line [273599.896, 549667.075, 0.0]
                addKnot sh k #corner #line [273259.000, 548575.836, 0.0]
                addKnot sh k #corner #line [272929.228, 547481.184, 0.0]
                addKnot sh k #corner #line [272610.614, 546383.232, 0.0]
                addKnot sh k #corner #line [272303.196, 545282.112, 0.0]
                addKnot sh k #corner #line [272090.325, 544493.123, 0.0]
                addKnot sh k #corner #line [271681.840, 542910.639, 0.0]
                addKnot sh k #corner #line [271296.424, 541322.379, 0.0]
                addKnot sh k #corner #line [270934.157, 539728.679, 0.0]
                addKnot sh k #corner #line [270595.112, 538129.850, 0.0]
                addKnot sh k #corner #line [270340.758, 536847.917, 0.0]
                addKnot sh k #corner #line [270101.332, 535563.084, 0.0]
                addKnot sh k #corner #line [269876.872, 534275.552, 0.0]
                addKnot sh k #corner #line [269667.408, 532985.495, 0.0]
                addKnot sh k #corner #line [269472.968, 531693.089, 0.0]
                close sh k
                updateShape sh
                addModifier sh (Extrude amount:extrudeHeight capStart:true capEnd:true)
                sh.material = matGlass
                pLayer.addNode sh
                append created sh
            )
        )
        clearSelection()
        redrawViews()
        format "=== DQ1F_PATCH_MISSING_WALLS_AND_CURTAINWALL: created=% objects on layer % ===\n" created.count patchLayerName
        messageBox (
            "补漏完成！已在图层 [" + patchLayerName + "] 创建 " + (created.count as string) + " 组封闭实体（Z = 0..2800 mm）：\n\n" +
            "1. DQ1F_PATCH_WALL_MISSING_001（131 个轮廓，61.25 m²）\n" +
            "2. DQ1F_PATCH_LINING_WALLS_001（39 个轮廓，10.02 m²）\n" +
            "3. DQ1F_PATCH_MASONRY_DIFF_001（14 个轮廓，8.90 m²）\n" +
            "4. DQ1F_PATCH_CURTAINWALL_MULLIONS_001（256 个轮廓，2.98 m²）\n" +
            "5. DQ1F_PATCH_CURTAINWALL_GLASS_001（16 个轮廓，25.38 m²）\n" +
            "\n如不满意可直接按 Ctrl+Z 一键撤销。"
        ) title:"DQ1F 补漏完成"
    )
)
