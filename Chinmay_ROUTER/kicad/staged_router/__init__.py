"""KiCad add-on: opens the staged router for the board that is open in the PCB editor."""
try:
    from .plugin import StagedRouter
    StagedRouter().register()
except Exception as e:  # KiCad hides errors of add-ons, so leave a trace
    import os, tempfile, traceback
    with open(os.path.join(tempfile.gettempdir(), "staged_router_error.txt"), "w") as f:
        f.write(traceback.format_exc())
