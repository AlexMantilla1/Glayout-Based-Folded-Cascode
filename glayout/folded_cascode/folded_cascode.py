"""Top-level generator for the folded-cascode OTA.

Places the bias network and the amplifier core side by side, routes the four bias
voltages between them, and spans a single power mesh and one PR boundary over the
assembled pair.

Run it directly to build any of the four design variants:

    python folded_cascode.py -d 2

The sub-blocks are deliberately generated without rails, boundary or pin labels.
Those belong to this level, which is the only place that knows which nets leave
the amplifier and which are internal to it -- see add_top_level_pins().
"""

from glayout import MappedPDK, sky130, gf180
from glayout import via_stack

# from glayout.spice.netlist import Netlist
from glayout.routing import c_route, L_route, straight_route

from gdsfactory.component import Component
from gdsfactory.components.rectangle import rectangle

from glayout.util.comp_utils import (
    align_comp_to_port,
    evaluate_bbox,
    movex,
    movey,
    prec_ref_center,
)

from glayout.util.port_utils import (
    add_ports_perimeter,
    print_ports,
    rename_ports_by_list,
    rename_ports_by_orientation,
)
from glayout.util.snap_to_grid import component_snap_to_grid
from glayout.placement.common_centroid_ab_ba import common_centroid_ab_ba
from typing import Optional, Union, Literal

# Import custom functions (Matrix generator)
from custom_utils import macro_two_transistor_placement_Onchip
from custom_utils import pin_label_creation
from custom_utils import center_component_with_ports
from custom_utils import filtrar_puertos
from custom_utils import interdigitado_placement_Onchip
from custom_utils import interdigitado_cascode_placement_Onchip
from custom_utils import Boundary_layer
from custom_utils import power_rails_placement
from folded_cascode_bias_180 import generator_bias
from folded_cascode_core import generator_core
import gdsfactory as gf


from designs_data import get_design


# Numerical functions
from decimal import Decimal
from typing import Literal, Optional, Union


# Nets that reach the top level, grouped as (source prefix in the assembled OTA,
# local prefix, label). A label is what makes the extractor treat a net as a port
# of this cell, so ``None`` is a deliberate choice, not an omission.
#
# VbiasN1, VbiasN2, VbiasP1 and VbiasP2 are driven by the bias network and
# consumed by the core: at this level they are internal nodes of the amplifier,
# even though each sub-block sees them as its own I/O. They are still exported as
# ports, so the block can be probed or reused, but labelling them would present
# the extractor with pins the schematic does not have and LVS would fail on a
# port mismatch. This is the same reason the sub-blocks are built with
# with_labels=False: naming the external nets is this level's decision to make.
_BIAS_NETS = (
    ("Bias_VREF_", "VREF_", "Vref"),
    ("Bias_VBIASN1_", "VBIASN1_", None),
    ("Bias_VBIASN2_", "VBIASN2_", None),
    ("Bias_VBIASP1_", "VBIASP1_", None),
    ("Bias_VBIASP2_", "VBIASP2_", None),
)

# Core_P_VbiasP1_ is absent on purpose: that node stays inside the cascode branch
# and is never brought out of the core in the first place.
_CORE_NETS = (
    ("Core_P_V+_", "P_V+_", "V+"),
    ("Core_P_V-_", "P_V-_", "V-"),
    ("Core_P_VbiasN1_", "P_VbiasN1_", None),
    ("Core_P_Vout_", "P_Vout_", "Vout"),
    ("Core_P_VbiasP2_", "P_VbiasP2_", None),
    ("Core_P_VbiasN2_", "P_VbiasN2_", None),
    ("Core_P_Vcomn_", "P_Vcomn_", "Vcomn"),
)

# Supply pins land on met4, where the horizontal rails run.
_SUPPLY_NETS = (
    ("VDD_2_", "VDD_P_", "VDD"),
    ("VSS_1_", "VSS_P_", "VSS"),
)


def add_top_level_pins(pdk, ota, component):
    """Export the OTA ports and label the ones that are genuine I/O.

    Ports are exported for every net in the tables, labels only for the entries
    that carry one. Within each group the ports are exported first and the labels
    added afterwards: labels are written to the GDS in insertion order, so this
    ordering is what keeps successive runs byte-for-byte reproducible.
    """
    for nets, layer, verbose in (
        (_BIAS_NETS, "met2", True),
        (_CORE_NETS, "met2", True),
        (_SUPPLY_NETS, "met4", False),
    ):
        for source, local, _label in nets:
            filtrar_puertos(ota, component, source, local, verbose)
        for _source, local, label in nets:
            if label is not None:
                pin_label_creation(pdk, local[:-1], label, layer, component)


def OTA_Main(pdk: MappedPDK, design_info: dict, width_route: float = 1) -> Component:
    """Assemble the complete OTA: bias network on the left, core on the right.

    The two blocks are generated without their own power mesh or boundary and
    placed side by side, leaving room for the bias routing channel. The vertical
    offset is then adjusted so that none of the four bias outputs collides with
    the core VbiasN1 track before the inter-block routes are drawn. Finally a
    single power mesh (met4 horizontal, met5 vertical) and one PR boundary are
    laid over the assembled pair, and the external pins are labelled.

    design_info  A full designs_data entry, with its "bias" and "core" sections.
    width_route  Track width used when reserving the bias routing channel.
    """
    # Create the component
    OTA_MAIN = Component()
    # The sub-blocks are built without rails or boundary: this level spans a
    # single power mesh across bias and core together and draws one boundary
    # around the assembled OTA. Their cell names are left untouched so the
    # hierarchy keeps the names gdsfactory derived for them. Labels are
    # suppressed as well: this level labels the same nets, and two labels on
    # one net confuse LVS.
    Bias_circuit, bias_route_list = generator_bias(
        design_info["bias"], with_rails=False, with_boundary=False,
        with_labels=False,
    )
    Core_circuit, core_route_list = generator_core(
        design_info["core"], with_rails=False, with_boundary=False,
        with_labels=False,
    )
    Bias = OTA_MAIN << Bias_circuit
    Core = OTA_MAIN << Core_circuit

    Bias_size = evaluate_bbox(Bias)
    Core_size = evaluate_bbox(Core)

    min_separation_nwell = pdk.get_grule("nwell")["min_separation"]
    min_separation2 = pdk.get_grule("met2")["min_separation"]
    min_separation3 = pdk.get_grule("met3")["min_separation"]

    # Movement and Aux vias
    via_23 = via_stack(pdk, "met2", "met3")
    size_via23 = evaluate_bbox(via_23)

    Core_HMovement = (
        (Bias_size[0] + Core_size[0]) / 2 + 2 * size_via23[0] + 4 * min_separation3
    )
    Core_VMovement = (Core_size[1] / 2) - (Bias_size[1] / 2)

    Core.movex(pdk.snap_to_2xgrid(Core_HMovement))
    Core.movey(pdk.snap_to_2xgrid(Core_VMovement))

    # algin movement
    port_biasv1n_core = Core.ports["P_VbiasN1_E"].center[1]
    port_biasv1n_bias = Bias.ports["VBIASN1_E"].center[1]
    port_biasv2n_bias = Bias.ports["VBIASN2_E"].center[1]
    port_biasv1p_bias = Bias.ports["VBIASP1_E"].center[1]
    port_biasv2p_bias = Bias.ports["VBIASP2_E"].center[1]

    extra_move = 0
    unavailable_pos = [
        port_biasv1n_core - 0.25 - min_separation2 - width_route / 2,
        port_biasv1n_core + 0.25 + min_separation2 + width_route / 2,
    ]

    ports_check = [
        port_biasv1n_bias,
        port_biasv2n_bias,
        port_biasv1p_bias,
        port_biasv2p_bias,
    ]
    for port in ports_check:
        if unavailable_pos[0] < port < unavailable_pos[1]:
            extra_move -= round(width_route + 1 + 2 * min_separation2, 2)
            print(f"extra move {extra_move}")
            Core.movey(pdk.snap_to_2xgrid(extra_move))

    Core.movex(0.0001)
    Core.movey(0.0001)

    Bias.movex(0.001)
    Bias.movey(0.001)

    aux_N1 = OTA_MAIN << via_23
    aux_N1.movey(Bias.ports["VBIASN1_E"].center[1])
    aux_N1.movex(Bias.ports["VBIASN1_N"].center[0])

    aux_P2 = OTA_MAIN << via_23
    aux_P2.movey(Bias.ports["VBIASP2_E"].center[1])
    aux_P2.movex(Bias.ports["VBIASP2_N"].center[0] + size_via23[0] + min_separation3)
    OTA_MAIN << straight_route(
        pdk, Bias.ports["VBIASP2_E"], aux_P2.ports["bottom_met_W"]
    )

    aux_N2 = OTA_MAIN << via_23
    aux_N2.movey(Bias.ports["VBIASN2_E"].center[1])
    aux_N2.movex(
        Bias.ports["VBIASN2_N"].center[0] + 2 * size_via23[0] + 3 * min_separation3
    )
    OTA_MAIN << straight_route(
        pdk, Bias.ports["VBIASN2_E"], aux_N2.ports["bottom_met_W"]
    )

    OTA_MAIN.add_ports(Bias.get_ports_list(), prefix="Bias_")
    OTA_MAIN.add_ports(Core.get_ports_list(), prefix="Core_")

    # Routing

    OTA_MAIN << L_route(pdk, aux_N1.ports["top_met_S"], Core.ports["P_VbiasN1_E"])
    OTA_MAIN << L_route(pdk, aux_N2.ports["top_met_N"], Core.ports["P_VbiasN2_E"])
    OTA_MAIN << L_route(pdk, aux_P2.ports["top_met_N"], Core.ports["P_VbiasP2_E"])

    OTA_centered = center_component_with_ports(pdk, OTA_MAIN)
    boundary = Boundary_layer(pdk, OTA_centered)
    # Rails
    route_list_hor = list()
    route_list_ver = list()
    # bias
    for route in bias_route_list:
        new_name = "Bias_" + route[0]
        route[0] = new_name
        route_list_hor.append(route)

    # core
    for route in core_route_list:
        new_name = "Core_" + route[0]
        route[0] = new_name
        route_list_hor.append(route)

    power_rails_placement(
        pdk=pdk,
        component=OTA_centered,
        width=1.2,
        alignment=0,  # 0 horizontal
        route_list=route_list_hor,
        label=False,
        ports=True,
    )

    ports_VDD = [name for name in OTA_centered.ports if "VDD" in name and "W" in name]
    ports_VSS = [name for name in OTA_centered.ports if "VSS" in name and "W" in name]
    for i in range(len(ports_VDD)):
        route = []
        route.append(ports_VDD[i][0:-1])
        route.append("VDD")
        route_list_ver.append(route)

    for i in range(len(ports_VSS)):
        route = []
        route.append(ports_VSS[i][0:-1])
        route.append("VSS")
        route_list_ver.append(route)

    power_rails_placement(
        pdk=pdk,
        component=OTA_centered,
        width=1.2,
        alignment=1,  # 1 vertical
        route_list=route_list_ver,
        label=False,
        ports=False,
    )

    component = Component()
    component << OTA_centered

    add_top_level_pins(pdk, OTA_centered, component)

    return component_snap_to_grid(component)



if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Generate the complete folded-cascode OTA (bias network + core)."
    )
    parser.add_argument("-d", "--design", type=int, default=1, choices=(1, 2, 3, 4),
                        help="design variant to generate (default: 1)")
    parser.add_argument("-o", "--name", default=None,
                        help="cell name and GDS file stem")
    parser.add_argument("--show", action="store_true",
                        help="open the result in KLayout (requires the klive plugin)")
    args = parser.parse_args()

    design_info = get_design(args.design)
    cell_name = args.name or ("error_amplifier_N_input_v%d" % args.design)

    ota = OTA_Main(gf180, design_info, width_route=1)
    ota.name = cell_name
    ota.write_gds(cell_name + "_pcells.gds")
    if args.show:
        ota.show()
    print("wrote %s_pcells.gds (design %d)" % (cell_name, args.design))
