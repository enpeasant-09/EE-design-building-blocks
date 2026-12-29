"""Reads the open board as text and puts tracks back. Works in the PCB editor and without a window."""
import json
import os
import tempfile

import pcbnew


def read(board):
    path = board.GetFileName()
    d = tempfile.mkdtemp(prefix="staged_router_")
    tmp = os.path.join(d, "board.kicad_pcb")
    try:  # a copy, so the file of the person stays as it is and unsaved changes are included
        pcbnew.PCB_IO_MGR.Save(pcbnew.PCB_IO_MGR.KICAD_SEXP, tmp, board)
        with open(tmp, encoding="utf-8") as f:
            text = f.read()
    finally:
        for n in os.listdir(d):
            os.remove(os.path.join(d, n))
        os.rmdir(d)
    pro = os.path.splitext(path)[0] + ".kicad_pro"
    project = None
    if path and os.path.exists(pro):
        with open(pro, encoding="utf-8") as f:
            project = f.read()
        json.loads(project)
    return {"name": os.path.basename(path) or "board.kicad_pcb", "text": text, "project": project}


def _mm(v):
    return pcbnew.FromMM(float(v))


def _key_track(t):
    a, b = t.GetStart(), t.GetEnd()
    p = sorted([(a.x, a.y), (b.x, b.y)])
    return (t.GetNetname(), t.GetLayer(), t.GetWidth(), p[0], p[1])


def auto(m):
    """The tracks of the router in m, without the hand-made ones, for the next start."""
    n, l = m["nets"], m["layers"]
    return {"tracks": [[n[t["net"] - 1], l[t["l"]], t["w"], t["a"], t["b"]] for t in m["tracks"] if not t.get("hand")],
            "vias": [[n[v["net"] - 1], v["x"], v["y"]] for v in m["vias"] if not v.get("hand")]}


def apply(board, m, window=False):
    """m: {tracks, vias, moved, nets, layers}. Copper that did not change is not touched, so locks and groups survive."""
    nets = {i + 1: n for i, n in enumerate(m["nets"])}
    layer = [board.GetLayerID(n) for n in m["layers"]]
    want_t, want_v = {}, {}
    for t in m["tracks"]:
        a, b = pcbnew.VECTOR2I(_mm(t["a"][0]), _mm(t["a"][1])), pcbnew.VECTOR2I(_mm(t["b"][0]), _mm(t["b"][1]))
        p = sorted([(a.x, a.y), (b.x, b.y)])
        want_t[(nets[t["net"]], layer[t["l"]], _mm(t["w"]), p[0], p[1])] = (a, b)
    for v in m["vias"]:
        want_v[(nets[v["net"]], _mm(v["x"]), _mm(v["y"]))] = v
    missing = [n for n in {nets[t["net"]] for t in m["tracks"]} if board.FindNet(n) is None]
    if missing:
        raise ValueError("The board changed in KiCad: net %s is gone. Open the router again." % missing[0])
    gone = kept = added = 0
    for f in m.get("moved", []):
        fp = board.FindFootprintByReference(f["ref"])
        if fp:
            fp.SetPosition(pcbnew.VECTOR2I(_mm(f["x"]), _mm(f["y"])))
    for t in list(board.GetTracks()):
        if t.Type() == pcbnew.PCB_VIA_T:
            k = (t.GetNetname(), t.GetPosition().x, t.GetPosition().y)
            hit = want_v.pop(k, None)
        elif t.Type() == pcbnew.PCB_ARC_T:
            hit = None  # arcs come back as short straight tracks
        else:
            hit = want_t.pop(_key_track(t), None)
        if hit is None:
            board.Remove(t)  # not Delete: KiCad still needs the track for Undo
            gone += 1
        else:
            kept += 1
    for (net, l, w, _, _), (a, b) in want_t.items():
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(a)
        t.SetEnd(b)
        t.SetWidth(w)
        t.SetLayer(l)
        t.SetNet(board.FindNet(net))
        board.Add(t)
        added += 1
    for (net, x, y), v in want_v.items():
        t = pcbnew.PCB_VIA(board)
        t.SetPosition(pcbnew.VECTOR2I(x, y))
        t.SetWidth(_mm(v["d"]))
        t.SetDrill(_mm(v["h"]))
        t.SetNet(board.FindNet(net))
        board.Add(t)
        added += 1
    if window:  # the editor updates itself after the add-on. Pours are left to KiCad, or Undo loses track of them
        return {"text": "KiCad has the tracks: %d added, %d removed, %d as they were. Press B in KiCad to fill the pours, then save."
                % (added, gone, kept), "added": added, "removed": gone, "kept": kept}
    board.BuildConnectivity()
    if board.Zones():
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        board.BuildConnectivity()
    n = board.GetConnectivity().GetUnconnectedCount(True)
    return {"text": "KiCad has the tracks: %d added, %d removed, %d as they were. %d connections are open. Save in KiCad to keep them."
            % (added, gone, kept, n), "added": added, "removed": gone, "kept": kept, "open": n}
