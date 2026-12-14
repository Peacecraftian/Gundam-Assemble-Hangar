import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from companion.artwork import PhotoCache
from companion.catalog import load_tactics
from companion.tactics import TacticsScreen
from companion.theme import setup_theme
from companion.workspace import Workspace


class TacticsTouchTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root=tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        setup_theme(self.root)
        self.root.geometry('1366x688+0+0')
        self.root.columnconfigure(0,weight=1)
        self.root.rowconfigure(1,weight=1)
        tk.Frame(self.root,height=86).grid(row=0,column=0,sticky='ew')
        self.app=SimpleNamespace(workspace=Workspace(self.root),photos=PhotoCache(self.root),tactics=load_tactics())
        self.screen=TacticsScreen(self.root,self.app)
        self.screen.show()
        self.settle()

    def tearDown(self):
        self.root.destroy()

    def settle(self,ms=50):
        self.root.update()
        self.root.after(ms,self.root.quit);self.root.mainloop()

    def event(self,x,y,**kw):
        return SimpleNamespace(x=x,y=y,**kw)

    def test_two_deck_filters_private_selection_and_compact_paging(self):
        from companion.catalog import load_catalog
        from companion.match import Match
        self.screen.canvas.destroy()
        self.root.geometry('1020x595+0+0')
        self.app.root = self.root
        self.app.match = Match.new(['Blue', 'Red'], '', 3, [['DX01-U09'], ['DX01-U01']], load_catalog())
        def edit(action, parent, refresh):
            action(self.app.match)
            refresh()
        self.app.edit = edit
        s = self.screen = TacticsScreen(self.root, self.app)
        s.show()
        self.settle()
        panel = s.deck
        self.assertEqual(panel.view['limit'], 12)
        self.assertIn('DX01-T18', panel.library())
        s.pick('DX01-T18')
        self.settle()
        self.assertEqual(panel.view['unit_number'], 'DX01-U09')
        self.assertIsNotNone(panel.info.photo)
        panel.switch(1)
        self.assertNotIn('DX01-T18',panel.library())
        panel.filter(False)
        s.pick('DX01-T18')
        self.assertTrue(panel.primary.instate(['disabled']))
        self.assertIsNone(panel.info.photo)
        panel.switch(0)
        for card in panel.library()[:12]:
            s.pick(card)
            panel.primary.invoke()
        self.settle()
        self.assertGreater(panel.offset, 0)
        panel.footer.invoke()
        panel.footer.invoke()
        self.assertEqual(len(self.app.match.decks[0].hand), 3)
        self.assertEqual(panel.view['rows'], [])
        panel.toggle_hand()
        s.pick(panel.view['rows'][0])
        self.settle()
        faces = [key for row in panel.slots.winfo_children()
                 for key in row.winfo_children() if hasattr(key, 'photo')]
        self.assertEqual(len(faces), 3)
        for key in faces:
            self.assertLess(key.photo.width(), key.photo.height())
            self.assertLess(key.photo.height(), key.winfo_height())
        panel.switch(1)
        self.assertFalse(s.query.get())
        self.assertFalse(s.canvas.find_withtag('preview'))
        self.assertFalse(panel.reveal)
        self.assertFalse(self.app.match.decks[1].cards)

    def test_both_swipes_change_only_the_pressed_rail_and_never_select(self):
        s=self.screen
        with patch.object(s,'pick') as pick:
            for side,x in enumerate((20,s.width-20)):
                s.press_fan(self.event(x,400))
                s.drag_fan(self.event(x,225))
                self.assertEqual(s.offsets[side],3)
                s.release_fan(self.event(x,225))
                pick.assert_not_called()
            self.assertEqual(s.offsets,[3,3])
            # Reverse and clamp; dragging across the middle still owns its original rail.
            s.press_fan(self.event(20,200))
            s.release_fan(self.event(s.width-20,600))
            self.assertEqual(s.offsets,[0,3])
            pick.assert_not_called()

    def test_dx01_search_opens_signature_and_scenario_cards(self):
        s = self.screen
        for query, number in (("DX01-T01", "DX01-T01"), ("Three-Pronged Assault", "DX01-T17"),
                              ("Casval's Vengeance", "DX01-T34"), ("dx01-t36", "DX01-T36")):
            with self.subTest(query=query):
                s.query.set(query)
                self.settle(450)
                self.assertEqual(s.selected, number)
                self.assertIsNotNone(s.preview)
                self.assertTrue(s.canvas.find_withtag("preview"))
                s.clear()
                self.settle(450)
                self.assertIsNone(s.selected)
                self.assertIn(number, s.slots)

    def test_tap_waits_for_release_and_small_jitter_remains_a_tap(self):
        s=self.screen
        number=next(iter(s.slots))
        with patch.object(s,'card_at',return_value=number),patch.object(s,'pick') as pick:
            s.press_fan(self.event(20,200));pick.assert_not_called()
            s.release_fan(self.event(24,203));pick.assert_called_once_with(number)
            pick.reset_mock()
            s.press_fan(self.event(20,200));s.cancel_gesture()
            s.release_fan(self.event(20,200));pick.assert_not_called()
            s.press_fan(self.event(20,200));s.release_fan(self.event(70,200))
            pick.assert_not_called()

    def test_buttons_wheel_limits_and_return_animation_lock(self):
        s=self.screen
        self.assertTrue(s.rail_buttons[0][0].instate(['disabled']))
        s.rail_buttons[0][1].invoke();self.assertEqual(s.offsets,[1,0])
        s.scroll_fan(self.event(s.width-20,200,delta=-120));self.assertEqual(s.offsets,[1,1])
        s.scroll_fan(self.event(s.width/2,200,delta=-120));self.assertEqual(s.offsets,[1,1])
        s.move_fan(0,999)
        self.assertEqual(s.offsets[0],len(s.rails[0])-s.fan_count)
        self.assertTrue(s.rail_buttons[0][1].instate(['disabled']))
        before=s.offsets[:];s.returning=True;s.origin=(0,before[0]);s.move_fan(0,-1)
        self.assertEqual(s.offsets,before)
        s.returning=False

    def test_controls_results_and_keyboard_fit_both_sizes(self):
        s=self.screen
        for width,height in ((1366,688),(1920,1080)):
            with self.subTest(size=(width,height)):
                self.root.geometry(f'{width}x{height}+0+0');self.settle()
                s.query.set('a');self.settle()
                self.assertGreater(len(s.result_buttons),0)
                for button in [s.clear_button,*s.rail_buttons[0],*s.rail_buttons[1],*s.result_buttons]:
                    self.assertGreaterEqual(button.winfo_height(),48)
                    self.assertLessEqual(button.winfo_rooty()+button.winfo_height(),s.canvas.winfo_rooty()+s.height)
                    self.assertGreaterEqual(button.winfo_rootx(),s.canvas.winfo_rootx())
                    self.assertLessEqual(button.winfo_rootx()+button.winfo_width(),s.canvas.winfo_rootx()+s.width)
                self.assertTrue(s.entry.touch_keyboard_options['live'])
                with patch('companion.dialogs.monitor_bounds',return_value=(0,0,width,768 if width==1366 else 1080)):
                    s.entry.event_generate('<ButtonRelease-1>',x=10,y=10);self.settle()
                    keyboard=self.root.touch_keyboard
                    keyboard.clear();keyboard.insert('a')
                    self.assertTrue(s.matches)
                    keyboard.accept();self.settle()
                expected=s.matches[0]
                s.result_buttons[0].invoke();self.settle(450)
                self.assertEqual(s.selected,expected)
                s.clear();self.settle(450)
                self.assertIsNone(s.selected)

    def test_return_after_resize_and_scrolling_keeps_card_reachable(self):
        s=self.screen
        s.pick(s.rails[0][-1]);self.settle(450)
        s.move_fan(0,-999)
        s.clear()
        self.root.geometry('1020x595+0+0');self.settle(500)
        self.assertIsNone(s.selected)
        self.assertLessEqual(s.offsets[0],len(s.rails[0])-s.fan_count)

