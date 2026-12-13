"""Check rounded Match Console surfaces without depending on desktop screenshots."""
import tkinter as tk
import unittest
from tkinter import ttk

from PIL import ImageTk

from companion.card_panel import install_card_styles
from companion.theme import HANGARS, PANEL, RAIL, setup_theme, surface_face
from companion.vp_display import vp_display
from companion.workspace import Workspace, workspace_art


class SurfaceCornerTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        self.addCleanup(self.root.destroy)
        setup_theme(self.root)

    def test_alpha_and_parent_color_survive_button_states(self):
        install_card_styles(self.root, "Consolas")
        theme = ttk.Style(self.root)
        for name, color in (("Compact.TButton", PANEL), ("Footer.Compact.TButton", RAIL),
                            ("Rail.Compact.TButton", RAIL), ("Header.Card.Service.TButton", "#2E2B28")):
            for state in ((), ("active",), ("pressed",), ("disabled",)):
                self.assertEqual(theme.lookup(name, "background", state), color, (name, state))
        bezel = surface_face(self.root, HANGARS[0], "#668877", tile=(96, 52), radius=5, depth=3, lip=3)
        for image in (ImageTk.getimage(bezel), vp_display("07", 80, 72, 0)):
            alpha = image.getchannel("A")
            for x in (0, image.width - 1):
                for y in (0, image.height - 1):
                    self.assertLessEqual(alpha.getpixel((x, y)), 3)
            self.assertEqual(alpha.getpixel((image.width // 2, image.height // 2)), 255)

    def test_workspace_underlay_tracks_geometry_and_reuses_slots(self):
        root = self.root
        root.geometry("480x320")
        workspace = Workspace(root)
        layer = workspace.layer(root)
        layer.pack(fill="both", expand=True, padx=12, pady=8)
        root.update()
        workspace.paint()
        wallpaper = workspace_art(workspace.size)
        for kind in ("Hangar0.TFrame", "Hangar1.TFrame"):
            frame = ttk.Frame(layer, style=kind)
            for x, y, w, h in ((20, 16, 200, 110), (140, 130, 225, 95)):
                frame.place(x=x, y=y, width=w, height=h)
                root.update()
                backing = workspace.bezels[frame]
                self.assertEqual((backing.width(), backing.height()), (w, h))
                for dx in (0, w - 1):
                    for dy in (0, h - 1):
                        self.assertEqual(backing.get(dx, dy), wallpaper.getpixel((12+x+dx, 8+y+dy)))
            frame.destroy()
            self.assertFalse(workspace.bezels)
        self.assertEqual(len(root.wallpaper_slots), 1)
