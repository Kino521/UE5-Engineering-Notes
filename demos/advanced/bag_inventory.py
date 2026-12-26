"""Run in Unreal Editor Python. Read-only asset inventory for lesson 103."""
import json
import unreal

ROOT = "/Game/BagLab/Items"


def collect(registry, root):
    registry.wait_for_completion()
    assets = registry.get_assets_by_path(
        root, recursive=True, include_only_on_disk_assets=True)
    if assets is None:
        raise RuntimeError("Registry returned no result for " + root)
    rows = sorted((str(a.package_name), str(a.asset_name)) for a in assets)
    if not rows:
        raise RuntimeError("Expected test assets under " + root)
    if len(set(rows)) != len(rows):
        raise RuntimeError("Duplicate package and asset name in inventory")
    return rows


if __name__ == "__main__":
    records = collect(unreal.AssetRegistryHelpers.get_asset_registry(), ROOT)
    for record in records:
        unreal.log("BAG103_ITEM " + json.dumps(record, ensure_ascii=False))
    unreal.log("BAG103_END count=" + str(len(records)))
