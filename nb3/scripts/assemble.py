"""Build the configured NB3 assembly as a common list of Part objects."""

from assembly_config import AssemblyConfig, AssemblyConfigError, load_assembly_config
from assembly_loader import Part, build_configured_parts, place_subassembly
from layout import Layout, LayoutError, load_named_layout
from subassemblies.body_io import build_body_io
from subassemblies.caster import build_caster
from subassemblies.cortex_assembly import build_cortex_assembly
from subassemblies.drive import build_drive
from subassemblies.electronics_stack import (
    build_charger,
    build_compute_stack,
    build_pi_rear_screws,
)
from subassemblies.nano import build_nano
from subassemblies.speaker import build_speaker


# Each builder runs only if assembly.toml has its [subassemblies.<name>] block,
# so optional hardware (the charger, say) is switched by commenting that block out.
GENERATED_BUILDERS = (
    ("body_io", build_body_io),
    ("compute_stack", build_compute_stack),
    ("pi_rear_screws", build_pi_rear_screws),
    ("charger", build_charger),
    ("cortex_assembly", build_cortex_assembly),
    ("speaker", build_speaker),
    ("nano", build_nano),
    ("caster", build_caster),
    ("drive", build_drive),
)


def build_all(config: AssemblyConfig | None = None) -> list[Part]:
    """Build the generated subassemblies and STEP instances listed in assembly.toml."""

    config = config or load_assembly_config()
    # A block must match a builder, or be the parent of a STEP instance.
    known = {name for name, _ in GENERATED_BUILDERS}
    known |= {instance.subassembly for instance in config.instances.values()}
    unknown = sorted(set(config.subassemblies) - known)
    if unknown:
        raise AssemblyConfigError(
            "Subassembly block(s) match no builder: " + ", ".join(unknown)
        )
    parts = []
    for name, builder in GENERATED_BUILDERS:
        if name in config.subassemblies:
            parts.extend(place_subassembly(builder(), config.subassemblies[name]))

    procedural_names = {part.name for part in parts}
    configured = build_configured_parts(config)
    duplicate_names = sorted(
        part.name for part in configured if part.name in procedural_names
    )
    if duplicate_names:
        raise AssemblyConfigError(
            "Configured instance name(s) duplicate procedural parts: "
            + ", ".join(duplicate_names)
        )
    parts.extend(configured)
    return parts


def load_assembly(
    layout_name: str = "exploded",
) -> tuple[AssemblyConfig, list[Part], Layout]:
    """Load assembly.toml, build every part and load the layout.

    Shared by every command. A mistake in either TOML file stops with a short message.
    """

    try:
        config = load_assembly_config()
        parts = build_all(config)
        layout = load_named_layout(
            layout_name, (part.group for part in parts), config.colors
        )
    except AssemblyConfigError as exc:
        raise SystemExit(f"Assembly configuration error: {exc}") from exc
    except LayoutError as exc:
        raise SystemExit(f"Layout error: {exc}") from exc
    return config, parts, layout
