package app.hangar.prototype;

import android.view.View;
import android.widget.*;
import com.chaquo.python.PyException;
import com.chaquo.python.PyObject;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.json.JSONArray;

/** Non-combat resolution uses the same Python plan as the desktop dialog. */
final class AbilityForm {
    private final TabletActivity host;
    private final int actor;
    private final String name;
    private final PyObject plan;
    private final ConsoleForm form;
    private final List<CheckBox> targets = new ArrayList<>();
    private final TextView question, preview;
    private final RadioGroup range;
    private final EditText custom;
    private int dealer;
    private int near = -1;

    static void respond(TabletActivity host) {
        List<PyObject> units=host.match().callAttr("response_units").asList();
        if (units.isEmpty()) return;
        ConsoleForm form=new ConsoleForm(host);
        form.label("Attacking side first. Taking a defending Response passes any remaining attacking Responses.");
        android.app.AlertDialog picker=ConsoleSkin.dialog(host).setTitle("After combat damage")
                .setView(form.scroll).setNegativeButton("Cancel",null).create();
        for (PyObject unit:units) {
            int id=unit.get("id").toInt();
            String name=host.read("ability_names",id).asList().get(0).toString();
            if (units.size()==1) {
                new AbilityForm(host,id,name);
                return;
            }
            String label=host.playerName(unit.get("player").toInt())+" · "+unit.get("label")+" · "+name;
            form.button(form.row(),label,()->{
                picker.dismiss();
                new AbilityForm(host,id,name);
            });
        }
        picker.show();
    }

    private static void mines(TabletActivity host, int actor, String other) {
        ConsoleForm form=new ConsoleForm(host);
        form.player(host.owner());
        form.label(host.unit().get("mine_supply")+"/6 in supply · "+host.unit().get("mines_deployed")+" deployed");
        List<PyObject> choices=host.match().callAttr("mine_choices",actor).asList();
        for (PyObject choice:choices) {
            List<PyObject> parts=choice.asList();
            if (parts.get(0).toString().equals("Mine removed"))
                form.button(form.row(),parts.get(2).toString(),()->{
                    if (host.save("use_mines",actor,"Mine removed",1)) form.dismiss();
                });
        }
        for (String name:new String[]{"Mine Cluster","Mine Pack Thrusters"}) {
            if (host.match().get("active_id").toInt()!=actor) break;
            boolean used=host.match().callAttr("command_used",actor,name).toBoolean();
            form.section(name+(used ? " · Used" : ""));
            if (used) continue;
            form.label(name.equals("Mine Cluster") ? "Place in empty hexes within Range 3 and sight. Requires 1 Energy."
                    : "Move 1 toward or away from an allied mine in Range 3. Return mines here or adjacent.");
            LinearLayout row=null;
            int i=0;
            for (PyObject choice:choices) {
                List<PyObject> parts=choice.asList();
                if (!parts.get(0).toString().equals(name)) continue;
                if (i++%4==0) row=form.row();
                form.button(row,parts.get(2).toString(),()->{
                    if(host.save("use_mines",actor,name,parts.get(1).toInt())) form.dismiss();
                });
            }
        }
        form.show("Space Mines",other,()->{new AbilityForm(host,actor,other); return true;});
    }

    static void open(TabletActivity host) {
        int actor = host.selectedId();
        List<PyObject> abilities = host.read("ability_names", actor).asList();
        if (host.unit().get("card").get("number").toString().equals("DX01-U10") &&
                (host.match().get("active_id").toInt()==actor || !host.match().callAttr("mine_choices",actor).asList().isEmpty())) {
            mines(host,actor,abilities.get(0).toString());
            return;
        }
        PyObject command=host.match().callAttr("activation_command",actor);
        int offset=command==null ? 0 : 1;
        String[] names = new String[abilities.size()+offset];
        for (int i=0; i<abilities.size(); i++) names[i+offset]=abilities.get(i).toString();
        if(command!=null){
            String name=command.get("name").toString();
            boolean used=host.match().callAttr("command_used",actor,name).toBoolean();
            names[0]=used ? name+" · Used this activation" : command.get("label").toString();
        }
        if (names.length == 1) new AbilityForm(host, actor, names[0]);
        else ConsoleSkin.dialog(host).setTitle("Unit ability · "+host.unit().get("label"))
            .setItems(names, (d,i) -> {
                if(command!=null && i==0){
                    String name=command.get("name").toString();
                    if(host.match().callAttr("command_used",actor,name).toBoolean()) return;
                    String status=command.get("status").toString();
                    if (!status.isEmpty()) chooseStatusTarget(host,actor,command,status);
                    else if (host.save("use_command",actor,name) &&
                            (name.equals("Push Through") || name.equals("Federation Icon")))
                        Toast.makeText(host,command.get("effect").toString(),Toast.LENGTH_LONG).show();
                } else new AbilityForm(host, actor, names[i]);
            })
            .setNegativeButton("Cancel", null).show();
    }

    private static void chooseStatusTarget(TabletActivity host, int actor, PyObject command, String status) {
        List<Integer> ids = new ArrayList<>();
        List<String> labels = new ArrayList<>();
        for (PyObject u : host.match().get("units").asList()) {
            if (u.get("player").toInt()==host.owner() || !u.get("operational").toBoolean()
                    || u.get("statuses").asList().stream().anyMatch(s->s.toString().equals(status))) continue;
            ids.add(u.get("id").toInt());
            labels.add(u.get("label").toString());
        }
        if (ids.isEmpty()) {
            Toast.makeText(host,"No eligible enemy units.",Toast.LENGTH_SHORT).show();
            return;
        }
        ConsoleSkin.dialog(host).setTitle(command.get("label").toString())
                .setItems(labels.toArray(new String[0]),(d,i)->host.save("use_command",actor,
                        command.get("name").toString(),ids.get(i))).setNegativeButton("Cancel",null).show();
    }

    private AbilityForm(TabletActivity host, int actor, String name) {
        this.host=host;
        this.actor=actor;
        this.name=name;
        plan=host.read("ability_plan",actor,name);
        PyObject ability=plan.get("ability");
        form=new ConsoleForm(host);
        form.player(host.read("unit",actor).get("player").toInt());
        if (plan.get("repair").toBoolean()) {
            question=null;
            range=null;
            custom=null;
            form.label(plan.get("description").toString());
            form.label(ability.get("hint")+" Check range on the table before applying.");
            form.section("Ally to repair");
            addTargets(false, true);
            preview=form.label("");
            form.show(name,"Apply repair",() -> host.save("ability_repair",actor,repairKey()));
            updateRepair();
            return;
        }
        boolean relay=ability.get("relay").toBoolean();
        boolean multi=ability.get("multiple").toBoolean();
        int amount=ability.get("amount").toInt();
        form.label(ability.get("hint").toString());
        form.label((amount==0 ? "" : amount+" damage · ")+ability.get("energy")+" Energy · No TL cost · No Fracture");
        custom=amount==0 ? form.number("Base damage",1,1,99) : null;

        dealer=actor;
        if (relay) {
            List<PyObject> allies=plan.get("dealers").asList();
            dealer=allies.size()==1 ? allies.get(0).get("id").toInt() : -1;
            form.label(allies.isEmpty() ? "No other deployed allied unit." : "DAMAGE DEALER");
            RadioGroup group=new RadioGroup(host);
            form.body.addView(group);
            for (PyObject ally:allies) {
                int id=ally.get("id").toInt();
                RadioButton choice=choice(group,ally.get("label").toString());
                choice.setChecked(dealer==id);
                choice.setOnClickListener(v -> selectDealer(id));
            }
        }
        question=form.label("");
        range=new RadioGroup(host);
        range.setOrientation(RadioGroup.HORIZONTAL);
        form.body.addView(range);
        choice(range,"No").setOnClickListener(v -> { near=0; update(); });
        choice(range,"Yes  +1 damage").setOnClickListener(v -> { near=1; update(); });

        form.section(multi ? "Targets" : "Target");
        addTargets(multi, false);
        preview=form.label("");
        if (custom!=null) custom.addTextChangedListener(new android.text.TextWatcher(){
            public void beforeTextChanged(CharSequence s,int st,int c,int a){}
            public void onTextChanged(CharSequence s,int st,int before,int count){update();}
            public void afterTextChanged(android.text.Editable s){}
        });
        selectDealer(dealer);
        form.show(name,"Apply damage",this::submit);
    }

    private void addTargets(boolean multi, boolean repair) {
        for (Map.Entry<PyObject,PyObject> entry:plan.get("targets").asMap().entrySet()) {
            List<PyObject> pair=entry.getValue().asList();
            PyObject unit=pair.get(0), system=pair.get(1);
            CheckBox target=new CheckBox(host);
            target.setTag(entry.getKey().toString());
            target.setTypeface(ConsoleSkin.font(host));
            target.setMinHeight(host.dp(52));
            target.setText(unit.get("label").toString()+(system==null ? "" : " · "+system.get("name")));
            if (repair) target.append(" · HP "+unit.get("hp")+"/"+unit.get("card").get("hp"));
            if (unit.get("id").toInt()!=0) {
                target.setTextColor(ConsoleSkin.TEAM[unit.get("player").toInt()]);
                android.graphics.drawable.Drawable portrait=ConsoleSkin.portrait(host,unit);
                portrait.setBounds(0,0,host.dp(46),host.dp(36));
                target.setCompoundDrawables(portrait,null,null,null);
                target.setCompoundDrawablePadding(host.dp(10));
            }
            BridgeDialog.selectable(target);
            target.setOnClickListener(v -> {
                if (!multi) for (CheckBox b:targets) b.setChecked(b==target);
                if (repair) updateRepair(); else update();
            });
            targets.add(target);
            form.body.addView(target);
        }
        if (targets.size()==1) targets.get(0).setChecked(true);
    }

    private String repairKey() {
        for (CheckBox b:targets) if (b.isChecked()) return b.getTag().toString();
        return "";
    }

    private void updateRepair() {
        try {
            preview.setText(plan.callAttr("preview",repairKey()).toString());
            form.enableSubmit(true);
        } catch (PyException e) {
            preview.setText(e.getMessage().replace("ValueError: ",""));
            form.enableSubmit(false);
        }
    }

    private RadioButton choice(RadioGroup group,String label) {
        RadioButton button=new RadioButton(host);
        button.setId(View.generateViewId());
        button.setMinHeight(host.dp(48));
        button.setText(label);
        group.addView(button);
        return button;
    }

    private void selectDealer(int id) {
        dealer=id;
        near=-1;
        range.clearCheck();
        String note=id<0 ? "" : plan.callAttr("judgement",id).toString();
        question.setText(note);
        question.setVisibility(note.isEmpty() ? View.GONE : View.VISIBLE);
        range.setVisibility(id>=0 && plan.callAttr("needs_range",id).toBoolean() ? View.VISIBLE : View.GONE);
        update();
    }

    private String keys() {
        JSONArray keys=new JSONArray();
        for (CheckBox b:targets) if (b.isChecked()) keys.put(b.getTag());
        return keys.toString();
    }

    private List<PyObject> results(String keys,int amount) {
        try {
            return host.read("ability_preview",actor,name,dealer,keys,near,amount).asList();
        } catch (PyException e) {
            throw new IllegalArgumentException(e.getMessage().replace("ValueError: ",""));
        }
    }

    private void update() {
        try {
            int amount=custom==null ? 0 : Integer.parseInt(custom.getText().toString());
            StringBuilder text=new StringBuilder();
            for (PyObject r:results(keys(),amount)) text.append(r.get("summary")).append("\n");
            preview.setText(text.toString().trim());
        } catch (NumberFormatException e) { preview.setText("Enter damage from 1 to 99."); }
        catch (IllegalArgumentException e) { preview.setText(e.getMessage()); }
    }

    private boolean submit() {
        String keys=keys();
        int amount=custom==null ? 0 : form.value(custom,1,99);
        List<PyObject> rows=results(keys,amount);
        for (PyObject row:rows) if (row.get("can_escape").toBoolean()) {
            host.askEscape(row.get("unit_id").toInt(),escape -> {
                if (apply(keys,amount,rows,escape)) form.dismiss();
            });
            return false;
        }
        return apply(keys,amount,rows,false);
    }

    private boolean apply(String keys,int amount,List<PyObject> rows,boolean escape) {
        if (!host.save("ability_damage",actor,name,dealer,keys,near,amount,escape)) return false;
        for (PyObject row:rows) if (row.get("lethal").toBoolean() && !row.get("remote").toBoolean()) {
            int uid=row.get("unit_id").toInt();
            if (uid==0) host.garrisonDefeated(actor);
            else if (escape && row.get("can_escape").toBoolean()) host.escaped(uid);
            else host.unitDefeated(uid);
            break;
        }
        return true;
    }
}
