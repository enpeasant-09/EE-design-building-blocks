import os
import queue
import webbrowser

import pcbnew

from . import board as bd
from .server import Server

HERE = os.path.dirname(os.path.abspath(__file__))
_mine = {}  # board file -> what the router laid last time, so that only the tracks of the person count as hand-made


class StagedRouter(pcbnew.ActionPlugin):
    def defaults(self):
        self.name = "Staged router"
        self.category = "Routing"
        self.description = "Routes the board stage by stage, with voltage drop, heat, impedance and crosstalk checks"
        self.show_toolbar_button = True
        self.icon_file_name = os.path.join(HERE, "icon.png")

    def Run(self):
        """The window stays open while the router works in the browser. Tracks are put on the board inside Run,
        so KiCad records them as one step that Undo takes back."""
        import wx
        b = pcbnew.GetBoard()
        name = b.GetFileName()
        data = bd.read(b)
        data.update(_mine.get(name, {}))
        dlg = wx.Dialog(None, title="Staged router", style=wx.CAPTION | wx.STAY_ON_TOP)
        box = wx.BoxSizer(wx.VERTICAL)
        box.Add(wx.StaticText(dlg, label="The router is open in your browser.\n\nPress Send to KiCad there at any stage. The tracks then come to this board,\n"
                                         "and you can work on them here. Start the router again to carry on."), 0, wx.ALL, 16)
        close = wx.Button(dlg, wx.ID_CANCEL, "Close without changes")
        box.Add(close, 0, wx.ALIGN_RIGHT | wx.ALL, 16)
        dlg.SetSizerAndFit(box)
        inbox, answer = queue.Queue(), queue.Queue()

        def send(m):  # called by the server's thread
            inbox.put(m)
            wx.CallAfter(lambda: dlg.IsModal() and dlg.EndModal(wx.ID_OK))
            ok, v = answer.get(timeout=300)
            if not ok:
                raise v
            return v
        server = Server(page=os.path.join(HERE, "autorouter.html"), read=lambda: data, apply=send)
        try:
            webbrowser.open(server.url)
            while dlg.ShowModal() == wx.ID_OK:
                m = inbox.get()
                try:
                    r = bd.apply(b, m, window=True)
                    _mine[name] = {"auto": bd.auto(m), "done": m.get("done")}
                    answer.put((True, r))
                    break
                except Exception as e:
                    answer.put((False, e))
        finally:
            dlg.Destroy()
            wx.CallLater(3000, server.close)  # the browser still has to get its answer
