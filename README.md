# FurSky Reborn
Newest releases of the Hypixel SkyBlock resource pack, FurSky Reborn. If you would like to make a contribution to the pack please post it within our Discord [discord.gg/fsr](https://discord.gg/fsr) in our [#pack-submissions](https://discord.com/channels/771187253937438762/934123683625177140) channel.

![GitHub all releases](https://img.shields.io/github/downloads/furfsky/reborn/total)

## Heritage textures

Enable the pack in Minecraft with [Catharsis](https://modrinth.com/mod/catharsis) installed. Open **Legacy** in the pack settings to choose textures from FurfSky Reborn FULL 1.7.3. All Legacy options start disabled. When using this checkout directly, `catharsis/` is the resource pack root.

For classic container screens, select **GUI → Color → LEGACY**. Enable **Vanilla GUI → GUI** for crafting, trading and other vanilla screens. The same color setting controls the SkyBlock menu background when **Passive Filler** is on.

| Legacy section | What to check |
| --- | --- |
| Weapons, tools, accessories, items and pets | Enable the corresponding category under **Items**. Pets and runes use the general Items switch. Farming and axe reverts take priority for shared items. Use **Voidgloom → Set 2** for the katana line. |
| Armor | Icon, worn model, helmet and equipment settings still apply. The dye modes work independently for icons and worn armor. |
| Blocks | Mithril follows the Mithril setting. Crystal Hollows stone and ores apply only on that island. |
| SkyBlock GUI | Enable the SkyBlock GUI. Menu icons, progress bars and the menu star can be changed separately. Menu icons work even when the general Items switch is off. |
| Vanilla GUI and Vanilla | The changes can appear outside SkyBlock. The GUI and HUD options respect the related visibility settings. |
| Mods | [Apec](https://modrinth.com/mod/apec) and [SkyBlockAddons](https://modrinth.com/mod/skyblockaddons-unofficial) have matching 26.x resources. Enable each separately if you use it. |

**Fungi Cutter** lets you choose red or brown for all three tiers. Turn off **Farming** to see this choice. Menu items without a stable ID use the English name, lore or menu title, so a server-side rename can affect matching.

The original archive has worn textures for the Flaming Chestplate and Moogma Leggings. The pack already uses both. Their 1.7.3 inventory rules point to missing icon files, so the inventory icons keep their current appearance.

### Checking changes

Run `python3 tools/check_legacy.py` from the repository root to check the switch defaults, overlay activation and active resource references. To check vanilla references as well, pass the paths to one or more Minecraft client JARs as arguments.
