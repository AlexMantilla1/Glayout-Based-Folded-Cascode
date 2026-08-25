"""Strip the gdsfactory PCell context information from the generated layout.

Magic and netgen do not consume the context records that gdsfactory embeds, so
the layout is rewritten without them. The result is the file CACE verifies.
"""
import klayout.db as db

layout = db.Layout()
layout.read("error_amplifier_N_input_core_v4_pcells.gds")

options = db.SaveLayoutOptions()
options.write_context_info = False

layout.write("error_amplifier_N_input_core_v4.gds", options)
