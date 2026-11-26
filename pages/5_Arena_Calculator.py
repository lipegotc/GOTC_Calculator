import streamlit as st

from calculator import (
    ARENA_DRAGON_LEVELS,
    calc_arena_damage,
    calc_arena_dragon_attack,
    calc_arena_troop_attack,
    get_arena_dragon_attack_base,
)
from localized_numbers import LocalizedNumbers
from models import TroopType


st.set_page_config(page_title="Arena Calculator", layout="wide")
st.header("Arena Damage Calculator")
st.info("The Arena Calculator is still under testing and will be updated soon.")
st.write("Estimate damage against each Arena weakness for a Tier 11 or Tier 12 march.")

numbers = LocalizedNumbers()


def attack_buff(label: str, key: str, *, disabled: bool = False) -> float:
    return numbers.input(label, value=0, key=key, disabled=disabled)


troop_names = {
    TroopType.INFANTRY: "Infantry",
    TroopType.RANGED: "Ranged",
    TroopType.CAVALRY: "Cavalry",
}

original_stats, changes = st.columns([2, 1])

with original_stats:
    with st.container(border=True):
        troop_type = st.selectbox(
            "Attacking troop", tuple(troop_names), format_func=troop_names.__getitem__
        )
        troop_tier = st.selectbox("Troop tier", (12, 11))
        march_size = numbers.input("March size", key="arena_march_size", min_value=1, whole=True, value=100_000)

    troop_attack_label = f"{troop_names[troop_type]} Attack"
    dragon_troop_attack_label = f"Dragon: {troop_attack_label}"

    st.caption("Enter percentage buffs as shown in-game. For 150%, enter 150.")

    with st.container(border=True):
        st.subheader("Stats from Profile Stats Panel")
        report_attack = st.checkbox(
            "Entered attack stats already include Dragon and Marcher buffs",
            help="Enable this when the attack values you enter already include those buffs, "
            "such as totals copied from a battle report. Enter the Arena bonuses separately.",
        )
        left, right = st.columns(2)
        with left:
            profile_type_attack = attack_buff(troop_attack_label, "profile_type_attack")
            profile_creature_attack = attack_buff("Attack vs Creatures", "profile_creature_attack")
        with right:
            arena_attack = attack_buff("Troop Attack in the Arena", "arena_attack")
            arena_type_attack = attack_buff(f"{troop_attack_label} in the Arena", "arena_type_attack")

    with st.container(border=True):
        st.subheader("Dragon Stats from Dragon Pit Stats Panel")
        dragon_attack_mode = st.radio(
            "Dragon Attack input", ("Total attack", "Percentage buff"), horizontal=True
        )
        dragon_attack_base = None
        if dragon_attack_mode == "Percentage buff":
            dragon_level = st.selectbox("Dragon level", ARENA_DRAGON_LEVELS, index=4)
            dragon_attack_base = get_arena_dragon_attack_base(dragon_level)
        left, right = st.columns(2)
        with left:
            dragon_type_attack = attack_buff(dragon_troop_attack_label, "dragon_type_attack", disabled=report_attack)
        with right:
            if dragon_attack_mode == "Total attack":
                dragon_attack = numbers.input(
                    "Total Dragon Attack",
                    key="arena_total_dragon_attack",
                    min_value=0.0,
                    value=0.0,
                    help="Enter 0 for a troop-only march.",
                )
            else:
                if dragon_attack_base is None:
                    dragon_attack_base = numbers.input(
                        f"Dragon AttackBase at level {dragon_level}",
                        min_value=1,
                        whole=True,
                        value=None,
                        key=f"arena_dragon_attack_base_{dragon_level}",
                        help="Enter AttackBase from DragonHeroTroopTable.json for this level.",
                    )
                dragon_attack_buff = numbers.input(
                    "Dragon Attack buff (%)", key="arena_dragon_attack_buff", min_value=0, value=0
                )

    with st.container(border=True):
        st.subheader("Marcher Hero Stats Panel")
        left, right = st.columns(2)
        with left:
            hero_troop_attack = attack_buff("Troop Attack", "hero_troop_attack", disabled=report_attack)
            hero_type_attack = attack_buff(troop_attack_label, "hero_type_attack", disabled=report_attack)
            hero_creature_attack = attack_buff("Attack vs Creatures", "hero_creature_attack", disabled=report_attack)
        with right:
            hero_dragon_type_attack = attack_buff(dragon_troop_attack_label, "hero_dragon_type_attack", disabled=report_attack)
            hero_dragon_troop_attack = attack_buff("Dragon: Troop Attack", "hero_dragon_troop_attack", disabled=report_attack)

with changes:
    with st.container(border=True):
        st.subheader("Changes")
        st.caption("Enter +50 or 50 to add, and -50 to subtract. Leave inputs at 0 for no change.")
        st.caption("March size changes are troop counts. Buff changes are percentage points.")
        march_change = numbers.input(
            "March size change", key="arena_march_change", whole=True, value=0
        )
        type_attack_change = attack_buff(f"{troop_attack_label} change", "arena_type_attack_change")
        creature_attack_change = attack_buff("Attack vs Creatures change", "arena_creature_attack_change")
        arena_attack_change = attack_buff("Troop Attack in the Arena change", "arena_attack_change")
        arena_type_attack_change = attack_buff(
            f"{troop_attack_label} in the Arena change", "arena_type_buff_change"
        )
        dragon_change_label = (
            "Total Dragon Attack change" if dragon_attack_mode == "Total attack"
            else "Dragon Attack buff change (percentage points)"
        )
        dragon_change = attack_buff(dragon_change_label, f"arena_dragon_change_{dragon_attack_mode}")

submitted = st.button("Calculate Arena Damage")

if submitted and not numbers.has_errors:
    try:
        if dragon_attack_mode == "Percentage buff":
            if dragon_attack_base is None:
                raise ValueError(f"Enter Dragon AttackBase for level {dragon_level}.")
            dragon_attack = calc_arena_dragon_attack(dragon_attack_base, dragon_attack_buff)
            changed_dragon_attack = calc_arena_dragon_attack(
                dragon_attack_base, dragon_attack_buff + dragon_change
            )
        else:
            changed_dragon_attack = dragon_attack + dragon_change
        troop_attack_buff = profile_type_attack + profile_creature_attack
        dragon_troop_attack_buff = 0.0
        if not report_attack:
            troop_attack_buff += hero_troop_attack + hero_type_attack + hero_creature_attack
            dragon_troop_attack_buff = (
                dragon_type_attack + hero_dragon_type_attack + hero_dragon_troop_attack
            )
        troop_attack = calc_arena_troop_attack(
            troop_type,
            troop_attack_buff,
            dragon_troop_attack_buff,
            arena_attack,
            arena_type_attack,
            troop_tier=troop_tier,
        )
        changed_troop_attack = calc_arena_troop_attack(
            troop_type,
            troop_attack_buff + type_attack_change + creature_attack_change,
            dragon_troop_attack_buff,
            arena_attack + arena_attack_change,
            arena_type_attack + arena_type_attack_change,
            troop_tier=troop_tier,
        )
        original_damage = calc_arena_damage(
            troop_type, march_size, troop_attack, dragon_attack, troop_tier=troop_tier
        )
        changed_damage = calc_arena_damage(
            troop_type, march_size + march_change, changed_troop_attack,
            changed_dragon_attack, troop_tier=troop_tier,
        )
    except ValueError as exc:
        st.error(str(exc))
    else:
        st.metric("Total Troop Attack used", numbers.format(round(troop_attack, 5)))
        st.metric("Total Dragon Attack used", numbers.format(round(dragon_attack, 2)))
        st.table([
            {
                "Arena weakness": label,
                "Original damage": numbers.format(original_damage[weakness]),
                "Damage with changes": numbers.format(changed_damage[weakness]),
            }
            for weakness, label in (
                (TroopType.INFANTRY, "Weak Infantry"),
                (TroopType.RANGED, "Weak Ranged"),
                (TroopType.CAVALRY, "Weak Cavalry"),
            )
        ])
