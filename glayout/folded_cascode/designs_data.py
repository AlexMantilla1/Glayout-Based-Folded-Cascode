"""Device parameters for the four folded-cascode OTA variants.

Every ``get_data_designN()`` returns a fresh configuration dictionary:

    {
      "bias": {                     # bias network, devices M1..M7
          "arrays":  [7 placement matrices],
          "devices": [7 device descriptors],
      },
      "core": {                     # amplifier core
          "par_bias":   {"devices": [m1, m2], "array": [...]},
          "bi_current": {"devices": [m1, m2], "array": [...]},
          "cascode":    {"devices": [m1, m2], "array": [...]},
      },
    }

Device descriptor keys
----------------------
type                "nfet" or "pfet".
name                Schematic label of the device(s) this block implements.
width, length       Channel dimensions in um.
fingers             Extra fingers sharing source/drain regions.
with_substrate_tap  Add a substrate tap ring around the block.
with_tie            Add a bulk tie ring.
with_dummy          Surround the placement with dummy devices.
width_route_mult    Integer multiplier for the routing metal thickness.
lvt                 Add the low-Vt implant layer.

Placement matrices
------------------
Each matrix entry selects the device that occupies that site: 0 is a dummy and
1, 2, 3, ... index the entries of the matching "devices" list. The matrix drives
matching-oriented placement -- interdigitation for a single row, common centroid
for the two-dimensional core arrays -- so its shape is as much part of the design
as the transistor dimensions. Two variants can share device sizes and still differ
in systematic-mismatch behaviour purely because of the matrix.

Dummy devices are added outside the matrix by the placement helpers when
``with_dummy`` is set; the matrix itself only describes active sites.

The four variants explore the same topology against different targets, trading
gain and offset against bandwidth and area.
"""


def get_data_design1():
    """Design 1 -- wide input pair (15-column bias array), 24-finger M7 tail."""
    return {
        "bias": {
            "arrays": [
                [[1, 2]],
                [[1, 2]],
                [[2, 1, 3]],
                [[1, 2, 2, 1, 1, 2]],
                [[1, 2, 1, 2, 1]],
                [[1, 2, 3]],
                [[3, 2, 1, 1, 2, 3, 3, 2, 1, 1, 2, 3, 3, 2, 1, 1, 2, 3, 3, 2, 1, 1, 2, 3]],
            ],
            "devices": [
                {"type": "nfet", "name": "M1", "width": 0.9, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "nfet", "name": "M1", "width": 0.5, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "pfet", "name": "M1", "width": 0.67, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "pfet", "name": "M1", "width": 0.75, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "pfet", "name": "M1", "width": 0.75, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "nfet", "name": "M1", "width": 0.5, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "nfet", "name": "M1", "width": 0.7, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
            ],
        },
        "core": {
            "par_bias": {
                "devices": [
                    {"type": "nfet", "name": "M1_M2", "width": 10, "length": 0.5,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                    {"type": "nfet", "name": "M11", "width": 0.86, "length": 2,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                ],
                "array": [[[1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1],
                      [2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2]],
                     [[1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
                      [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
                      [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
                      [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
                      [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
                      [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
                      [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]]],
            },
            "bi_current": {
                "devices": [
                    {"type": "nfet", "name": "M9_M10", "width": 2, "length": 2,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                    {"type": "nfet", "name": "M7_M8", "width": 2.5, "length": 1,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                ],
                "array": [[[1, 2, 1], [2, 1, 2]], [[1, 2], [2, 1]]],
            },
            "cascode": {
                "devices": [
                    {"type": "pfet", "name": "M3_M4", "width": 2.5, "length": 0.4,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": True},
                    {"type": "pfet", "name": "M5_M6", "width": 4, "length": 0.6,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": True},
                ],
                "array": [[[1, 2], [2, 1], [2, 1], [1, 2]],
                     [[1, 2, 2, 1, 1, 2, 2, 1, 1, 2], [2, 1, 1, 2, 2, 1, 1, 2, 2, 1]]],
            },
        },
    }


def get_data_design2():
    """Design 2 -- widest variant: 60-finger M7 tail and 10-column cascode rows."""
    return {
        "bias": {
            "arrays": [
                [[1, 2]],
                [[1, 2]],
                [[2, 1, 3]],
                [[1, 2, 2, 1]],
                [[2, 1, 1, 2]],
                [[1, 2, 3]],
                [[3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2,
                  3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
                  2, 2, 2, 2, 2, 3, 3, 3, 3, 3]],
            ],
            "devices": [
                {"type": "nfet", "name": "M1", "width": 0.75, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "nfet", "name": "M1", "width": 0.6, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "pfet", "name": "M1", "width": 0.7, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "pfet", "name": "M1", "width": 1.9, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "pfet", "name": "M1", "width": 1.9, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "nfet", "name": "M1", "width": 0.5, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "nfet", "name": "M1", "width": 7.0, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
            ],
        },
        "core": {
            "par_bias": {
                "devices": [
                    {"type": "nfet", "name": "M1_M2", "width": 6.0, "length": 3.0,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                    {"type": "nfet", "name": "M11", "width": 2.0, "length": 2.0,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                ],
                "array": [[[1, 2, 2, 1, 1, 2, 2, 1], [2, 1, 1, 2, 2, 1, 1, 2]],
                     [[1, 1, 1, 1], [1, 1, 1, 1], [1, 1, 1, 1]]],
            },
            "bi_current": {
                "devices": [
                    {"type": "nfet", "name": "M9_M10", "width": 2.5, "length": 2.0,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                    {"type": "nfet", "name": "M7_M8", "width": 2.0, "length": 2.0,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                ],
                "array": [[[1, 2], [2, 1]], [[1, 2]]],
            },
            "cascode": {
                "devices": [
                    {"type": "pfet", "name": "M3_M4", "width": 2.0, "length": 2.0,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": True},
                    {"type": "pfet", "name": "M5_M6", "width": 8.0, "length": 0.8,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": True},
                ],
                "array": [[[1, 2]],
                     [[2, 1, 2, 1, 2, 1, 2, 1, 2, 1], [1, 2, 1, 2, 1, 2, 1, 2, 1, 2]]],
            },
        },
    }


def get_data_design3():
    """Design 3 -- reference variant; matches the values the generators had hard-coded."""
    return {
        "bias": {
            "arrays": [
                [[1, 2]],
                [[1, 2]],
                [[2, 1, 3]],
                [[1, 2]],
                [[2, 1]],
                [[1, 2, 3]],
                [[3, 3, 2, 2, 1, 1, 1, 1, 2, 2, 3, 3, 3, 3, 2, 2, 1, 1, 1, 1, 2, 2, 3, 3, 3,
                  3, 2, 2, 1, 1, 1, 1, 2, 2, 3, 3, 3, 3, 2, 2, 1, 1, 1, 1, 2, 2, 3, 3]],
            ],
            "devices": [
                {"type": "nfet", "name": "M1", "width": 1.0, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "nfet", "name": "M1", "width": 0.5, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "pfet", "name": "M1", "width": 1.0, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "pfet", "name": "M1", "width": 1.0, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "pfet", "name": "M1", "width": 1.0, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "nfet", "name": "M1", "width": 0.5, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "nfet", "name": "M1", "width": 2.0, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
            ],
        },
        "core": {
            "par_bias": {
                "devices": [
                    {"type": "nfet", "name": "M1_M2", "width": 2.0, "length": 4.0,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                    {"type": "nfet", "name": "M11", "width": 2.0, "length": 2.0,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                ],
                "array": [[[1, 2, 2, 1, 1, 2, 2, 1, 1, 2, 2, 1, 1, 2, 2, 1, 1, 2, 2, 1],
                      [2, 1, 1, 2, 2, 1, 1, 2, 2, 1, 1, 2, 2, 1, 1, 2, 2, 1, 1, 2],
                      [1, 2, 2, 1, 1, 2, 2, 1, 1, 2, 2, 1, 1, 2, 2, 1, 1, 2, 2, 1]],
                     [[1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]]],
            },
            "bi_current": {
                "devices": [
                    {"type": "nfet", "name": "M9_M10", "width": 2.0, "length": 2.0,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                    {"type": "nfet", "name": "M7_M8", "width": 2.0, "length": 2.0,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                ],
                "array": [[[1, 2], [2, 1]], [[1, 2], [2, 1]]],
            },
            "cascode": {
                "devices": [
                    {"type": "pfet", "name": "M3_M4", "width": 2.0, "length": 1.0,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": True},
                    {"type": "pfet", "name": "M5_M6", "width": 2.0, "length": 1.0,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": True},
                ],
                "array": [[[2, 1], [1, 2]], [[1, 2]]],
            },
        },
    }


def get_data_design4():
    """Design 4 -- most compact variant: 9-finger M7 tail."""
    return {
        "bias": {
            "arrays": [
                [[1, 2]],
                [[1, 2]],
                [[2, 1, 3]],
                [[1, 2]],
                [[1, 2]],
                [[1, 2, 3]],
                [[3, 2, 1, 2, 1, 3, 1, 2, 3]],
            ],
            "devices": [
                {"type": "nfet", "name": "M1", "width": 1, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "nfet", "name": "M1", "width": 0.7, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "pfet", "name": "M1", "width": 1, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "pfet", "name": "M1", "width": 1, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "pfet", "name": "M1", "width": 1, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "nfet", "name": "M1", "width": 0.6, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
                {"type": "nfet", "name": "M1", "width": 2, "length": 2,
                 "width_route_mult": 1, "fingers": 1, "with_substrate_tap": False,
                 "with_tie": True, "with_dummy": True, "lvt": False},
            ],
        },
        "core": {
            "par_bias": {
                "devices": [
                    {"type": "nfet", "name": "M1_M2", "width": 2, "length": 1.2,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                    {"type": "nfet", "name": "M11", "width": 2, "length": 2, "fingers": 1,
                     "with_substrate_tap": False, "with_tie": True, "with_dummy": True,
                     "width_route_mult": 1, "lvt": False},
                ],
                "array": [[[1, 2, 1, 2, 2, 1, 1, 2, 2, 1, 2, 1],
                      [2, 1, 2, 1, 1, 2, 2, 1, 1, 2, 1, 2],
                      [1, 2, 1, 2, 2, 1, 1, 2, 2, 1, 2, 1]],
                     [[1, 1, 1, 1, 1, 1, 1, 1],
                      [1, 1, 1, 1, 1, 1, 1, 1],
                      [1, 1, 1, 1, 1, 1, 1, 1],
                      [1, 1, 1, 1, 1, 1, 1, 1]]],
            },
            "bi_current": {
                "devices": [
                    {"type": "nfet", "name": "M9_M10", "width": 1.5, "length": 2,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                    {"type": "nfet", "name": "M7_M8", "width": 2, "length": 1.5,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": False},
                ],
                "array": [[[1, 2], [2, 1]], [[1, 2]]],
            },
            "cascode": {
                "devices": [
                    {"type": "pfet", "name": "M3_M4", "width": 2.5, "length": 0.5,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": True},
                    {"type": "pfet", "name": "M5_M6", "width": 2, "length": 0.5,
                     "fingers": 1, "with_substrate_tap": False, "with_tie": True,
                     "with_dummy": True, "width_route_mult": 1, "lvt": True},
                ],
                "array": [[[1, 2], [2, 1]], [[1, 2, 2, 1], [2, 1, 1, 2]]],
            },
        },
    }


_DESIGNS = {
    1: get_data_design1,
    2: get_data_design2,
    3: get_data_design3,
    4: get_data_design4,
}


def get_design(number):
    """Return the configuration for the requested design (1..4).

    A fresh dictionary is built on every call, so callers may mutate the
    placement matrices without affecting later runs.
    """
    if number not in _DESIGNS:
        raise ValueError(
            "unknown design %s; available: %s" % (number, sorted(_DESIGNS))
        )
    return _DESIGNS[number]()
