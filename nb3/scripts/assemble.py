"""Build the configured NB3 assembly as a common list of Part objects."""

from assembly_config import AssemblyConfig, load_assembly_config
from assembly_loader import Part, build_configured_parts, place_subassembly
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
        raise ValueError("Subassembly block(s) match no builder: " + ", ".join(unknown))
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
        raise ValueError(
            "Configured instance name(s) duplicate procedural parts: "
            + ", ".join(duplicate_names)
        )
    parts.extend(configured)
    return parts


if __name__ == "__main__":
    built = build_all()
    invalid = [part.name for part in built if not part.shape.isValid()]
    print("parts", len(built), "invalid", invalid)
    from collections import Counter
    print(Counter(part.kind for part in built))
