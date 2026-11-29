# VERSION31 3ds Max 清理与 DQ-1F 补漏工具集

基于 `DQ-1F_t3_t3.dxf` 对 `VERSION31.fbx` 逐图层比对后生成的 3ds Max 脚本与封闭网格补丁。

## 文件清单
- `VERSION31_CLEANUP_SAFE.ms`：无损清理测试块、零厚度/飞远 `Layer:*` 拉伸、重复重叠体、残留 2D 线与空图块，并修正毫米单位。
- `DQ1F_PATCH_MISSING_WALLS_AND_CURTAINWALL.ms`：在原坐标系（`Z = 0..2800 mm`）补建 5 组封闭实体：缺失的 38% 墙体、内衬墙、无重叠砌块墙、外幕墙竖梃、外幕墙半透明玻璃。
- `VERSION31_EXPORT_CLEAN_FBX.ms`：仅导出可见 3D 网格，可选 XY 归零到原点并按米或毫米导出，不改动原场景。
- `DQ1F_PATCH_MISSING_SOLIDS.obj`：与补漏脚本一致的封闭三角网格（0 开放边、0 非流形边、法线一致朝外），备用给 Blender / Gazebo 导入。

## 在 3ds Max 中的执行顺序（操作前请先 Save As 备份）
1. `Scripting -> Run Script...` 运行 `VERSION31_CLEANUP_SAFE.ms`（2D 线清理和单位改毫米选“是”，处理方式默认选“否”即先无损移入隐藏隔离层 `V31_CLEANUP_QUARANTINE`）。
2. 运行 `DQ1F_PATCH_MISSING_WALLS_AND_CURTAINWALL.ms`（在 `DQ1F_PATCH_SOLIDS` 图层补建 5 组封闭实体，支持 `Ctrl+Z` 撤回）。
3. （可选）运行 `VERSION31_EXPORT_CLEAN_FBX.ms` 导出干净 FBX 给 Gazebo / Blender / Unity。
