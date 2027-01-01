"""An avatar's other bones out of the way while it has controls: its hair's, its clothes' and all else that isn't for its pose, as an avatar has hundreds.

Its own bone collections are hidden, and those that showed are marked, so that they show again when you ask for them or when its controls go. A bone in no
collection always shows in Blender, so those are put in one that's hidden. And the avatar's own bones in a part whose controls are off are what you turn
there: they're in a collection that shows, and so are those of its body that have no control.
"""
from __future__ import annotations

from . import gripping, posing, stepping
from .assembling import gather

AWAY = "hoard_put_away"          # on an armature: are its other bones hidden? And on each of its collections that showed before
OWN, OTHERS = posing.CONTROLS + ": Own Bones", posing.CONTROLS + ": Other Bones"   # those that are turned by themselves, and those in no collection of its own


def are_away(rig) -> bool:
    """Are its other bones hidden?"""
    return bool(rig.get(AWAY))


def _all(rig) -> list:
    """Its bone collections (from Blender 4.1 on one can be in another)."""
    return list(getattr(rig.data, "collections_all", rig.data.collections))


def put_away(rig) -> None:
    """Hide all its bones but its controls, and those of its own that you turn by themselves."""
    rig[AWAY] = True
    for there in _all(rig):
        held = getattr(there, "bones_recursive", there.bones)   # (from 4.1 on, with those in the collections in it)
        if there.is_visible and there.name not in (OWN, OTHERS) and not any(posing.PART in bone for bone in held):
            there[AWAY], there.is_visible = True, False
    loose = [bone.name for bone in rig.data.bones if posing.PART not in bone and not bone.collections]
    if loose:
        gather(rig, {OTHERS: loose})
        rig.data.collections[OTHERS].is_visible = False
    bones, its = rig.data.bones, _posed(rig)
    for bone in rig.pose.bones:
        by = [bones[c.subtarget] for c in posing._followed(bone) if c.subtarget in bones]
        if by or bone.name in its:   # (an eye's own shows too: it's what you turn when it isn't to look at the ball)
            turned_by_itself(rig, bone.name, not any(posing.HID in control for control in by))


def _posed(rig) -> set[str]:
    """Those of its own that are for its pose: its body's, its limbs', its fingers', its toes' and its tails'. One can have no control, as toes that are
    animated have none."""
    limbs = posing.limbs_of(rig)
    return {*posing.body_of(rig).values(), *(bone for those in limbs.values() for bone in those), *(bone for _, those in posing.tails_of(rig) for bone in those),
            *(bone for hand in gripping.fingers_of(rig).values() for those in hand.values() for bone in those),
            *(toe for limb, those in limbs.items() if limb.endswith("leg") for toe in stepping.toes_of(rig, limb, those[2]))}


def bring_back(rig) -> None:
    """Show those that showed before."""
    rig[AWAY] = False
    for there in _all(rig):
        if AWAY in there:
            there.is_visible = True
            del there[AWAY]
        elif there.name in (OWN, OTHERS):
            rig.data.collections.remove(there)


def turned_by_itself(rig, own: str, alone: bool) -> None:
    """Show one of its own bones, that no control turns now, or that one does again."""
    there = rig.data.collections.get(OWN)
    if not are_away(rig) or not alone and there is None:
        return
    if alone:
        gather(rig, {OWN: [own]})
        return
    there.unassign(rig.data.bones[own])
    if not there.bones:
        rig.data.collections.remove(there)


def again(rig) -> None:
    """Do so for bones it has got since (an outfit's, say)."""
    if are_away(rig):
        put_away(rig)


# ----------------------------------------------------------------------------- as what goes with its controls (posing._beside)

def lacking(rig, seen: tuple, limbs: dict) -> bool:
    """It's nothing that's added."""
    return False


def add(context, rig) -> None:
    """Once it has controls: unless you've asked to see them."""
    if rig.get(AWAY, True):
        put_away(rig)


def off(context, rig, limbs) -> None:
    """Nothing of it is a limb's."""


def show(rig, limb: str) -> None:
    """Each bone goes in and out as posing.py hides it or shows it."""


def steady(rig, limb: str, ik: bool | None) -> tuple[list, list]:
    """Nothing of it has to be turned as a limb goes from one to the other."""
    return [], []


def forget(rig) -> None:
    """All of them show again once its controls go."""
    bring_back(rig)
    del rig[AWAY]
