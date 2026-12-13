"""Tabletop confirmation and previews for unit abilities."""
import tkinter as tk
from tkinter import ttk

from .abilities import DirectDamage, RepairPlan, ability_options, ability_plan
from .dialogs import Dialog, ask_emergency_escape
from .match import ZEONG_HEAD
from .theme import panel_heading
from .touch_actions import AttackLineup, Stepper, TouchBody, touch_styles
from .touch_scores import TouchLineup


class AbilityDialog(TouchBody, Dialog):
    def __init__(self, app):
        super().__init__(app.root, "Unit Ability")
        touch_styles(app.root)
        self.app, self.revision = app, app.revision
        self.actor = app.selected_unit()
        panel = self.touch_body("Unit Ability", height=490)
        panel_heading(panel, f"P{self.actor.player + 1}", self.actor.label).pack(fill="x", pady=(0, 8))
        self.options = ability_options(self.actor)
        self.name = tk.StringVar(self.window, self.options[0].name)
        self.amount = tk.StringVar(self.window, "1")
        self.near = tk.IntVar(self.window, -1)
        if len(self.options) > 1:
            bar = ttk.Frame(panel, style="PanelFill.TFrame")
            bar.pack(fill="x", pady=(0, 6))
            for a in self.options:
                ttk.Radiobutton(bar, text=a.name, value=a.name, variable=self.name, command=self.rebuild,
                                style="TouchActionChoice.TRadiobutton").pack(side="left", expand=True,
                                                                           fill="x", padx=3, ipady=5)
        self.fields = ttk.Frame(panel, style="PanelFill.TFrame")
        self.fields.pack(fill="x")
        self.preview = self.label(panel)
        self.confirm = self.buttons("Apply Damage", self.apply)
        self.rebuild()
        self.amount.trace_add("write", self.update_preview)
        self.show((980, 710))

    @staticmethod
    def label(parent, text=""):
        label = ttk.Label(parent, text=text, style="TouchScore.PanelMuted.TLabel", wraplength=840)
        label.pack(fill="x", pady=5)
        return label

    def rebuild(self):
        for child in self.fields.winfo_children():
            child.destroy()
        self.plan = ability_plan(self.app.match, self.actor.id, self.name.get(), self.app.remote_weapons)
        a = self.plan.ability
        self.confirm.configure(text="Apply Repair" if self.plan.repair else "Apply Damage")
        if self.plan.repair:
            self.label(self.fields, self.plan.description)
            self.label(self.fields, a.hint + " Check range on the table before applying.")
            self.attach_targets()
            return
        cost = f"Spend {a.energy} Energy" if a.energy else "No Energy cost"
        amount = f"{a.amount} damage" if a.amount else "Other ability"
        self.label(self.fields, f"{amount}  ·  {cost}  ·  No TL cost  ·  Fracture does not trigger")
        self.label(self.fields, a.hint)
        if not a.amount:
            Stepper(self.fields, self.amount, 1, 99).pack(anchor="w", pady=4)
        self.dealer = None
        if a.relay:
            self.label(self.fields, "DAMAGE DEALER")
            self.dealer = TouchLineup(self.fields, self.app)
            self.dealer.set_options([(u, None) for u in self.plan.dealers])
            self.dealer.pack(fill="x")
            self.dealer.bind("<<UnitSelected>>", self.dealer_changed)
            if len(self.plan.dealers) == 1:
                self.dealer.current(0)
        self.range_row = ttk.Frame(self.fields, style="PanelFill.TFrame")
        self.range_row.pack(fill="x")
        self.label(self.fields, "TARGETS" if a.multiple else "TARGET")
        self.attach_targets()

    def attach_targets(self):
        targets = self.plan.targets
        self.keys = list(targets)
        self.targets = AttackLineup(self.fields, self.app, None)
        self.targets.limit = max(2, len(self.keys)) if self.plan.ability.multiple else 1
        self.targets.set_options(targets.values())
        if self.plan.repair:
            # HP is already on the portraits. Leave room for the repair preview.
            self.targets.detail.pack_forget()
            for button, (unit, _) in zip(self.targets.buttons, targets.values()):
                button.configure(text=f"{button.cget('text')} · HP {unit.hp}/{unit.card.hp}")
        self.targets.pack(fill="x")
        self.targets.on_change = self.update_preview
        if self.plan.repair:
            self.update_preview()
        else:
            self.dealer_changed()
        if len(self.keys) == 1:
            self.targets.current(0)

    def dealer_id(self):
        if self.dealer is None:
            return self.actor.id
        index = self.dealer.current()
        return self.plan.dealers[index].id if index >= 0 else None

    def dealer_changed(self, *_):
        self.near.set(-1)
        for child in self.range_row.winfo_children():
            child.destroy()
        uid = self.dealer_id()
        if uid and self.plan.judgement(uid):
            self.label(self.range_row, self.plan.judgement(uid))
            if self.plan.needs_range(uid):
                for text, value in (("No", 0), ("Yes  +1 damage", 1)):
                    ttk.Radiobutton(self.range_row, text=text, value=value, variable=self.near,
                                    style="TouchActionChoice.TRadiobutton", command=self.update_preview).pack(
                                        side="left", expand=True, fill="x", ipady=5, padx=3)
        self.update_preview()

    def arguments(self):
        return (self.dealer_id(), [self.keys[i] for i in self.targets.selected], self.near.get(), self.amount.get())

    def repair_key(self):
        return self.keys[self.targets.current()] if self.targets.current() >= 0 else ""

    def update_preview(self, *_):
        try:
            if self.plan.repair:
                text = self.plan.preview(self.repair_key())
            else:
                text = "\n".join(row.summary for row in self.plan.preview(*self.arguments()))
        except ValueError as error:
            self.preview.configure(text=str(error))
            self.confirm.state(["disabled"])
            return
        self.preview.configure(text=text)
        self.confirm.state(["!disabled"])

    def apply(self):
        if self.app.revision != self.revision:
            self.error("The match changed. Reopen Unit Ability.")
            return
        if self.plan.repair:
            key = self.repair_key()
            if self.app.edit(lambda match: RepairPlan(match, self.actor.id).apply(key), self.window):
                self.cancel()
                self.app.announce(f"●  Saved · {self.plan.ability.name}")
            return
        args = self.arguments()
        try:
            rows = self.plan.preview(*args)
        except ValueError as error:
            self.error(str(error))
            return
        form = None
        for row in rows:
            if row.can_escape:
                answer = ask_emergency_escape(self.window, self.app, self.app.match.unit(row.unit_id))
                if answer is None:
                    return
                if answer:
                    form = self.app.unit_forms[ZEONG_HEAD]
        def commit(match):
            plan = DirectDamage(match, self.actor.id, self.name.get(), self.app.remote_weapons)
            plan.apply(*args, escape_form=form)
        if not self.app.edit(commit, self.window):
            return
        self.cancel()
        self.app.announce(f"●  Saved · {self.plan.ability.name} · {sum(r.damage for r in rows)} damage")
        if any(r.lethal and r.unit_id and not r.remote and not (form and r.can_escape) for r in rows):
            self.app.deployment.play_defeat()
        elif any(r.unit_id == 0 and r.lethal for r in rows):
            self.app.deployment.play_garrison(rescue=False, side=self.actor.player, points=2)
